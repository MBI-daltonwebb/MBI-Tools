# -*- coding: utf-8 -*-
"""Copy picked view templates from a template or model into other models. Shows what's
new, what's already the same, and what differs; same-name templates that differ can be
replaced, and the views using them switch to the new one. Check only changes nothing."""
__title__ = "View\nTemplates"
__author__ = "Digital Delivery"

import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import viewtemplates, vtplan, vtrunner
from modelsetup import ui as ms_ui
from modelaudit import csvio, opener, picker, sources
from modelaudit.ui import unique_labels
from formadeploy import ui as fd_ui
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc


def stop(msg):
    forms.alert(msg, exitscript=True)


# 1. Where do the templates come from? ---------------------------------------------
FILE = "A template or model file (.rte / .rvt)"
OPEN = "A model that's open in Revit"
open_docs = [d for d in app.Documents if not d.IsLinked and not d.IsFamilyDocument]
choice = forms.CommandSwitchWindow.show([FILE, OPEN] if open_docs else [FILE],
                                        message="Copy view templates from:")
if not choice:
    script.exit()

source_doc, close_source = None, False
if choice == FILE:
    path = forms.pick_file(files_filter="Revit templates and models (*.rte;*.rvt)|*.rte;*.rvt",
                           title="Template or model to copy view templates from")
    if not path:
        script.exit()
    try:
        # Read-only: workshared files open detached, so nothing reaches their central.
        source_doc, close_source = opener.open_for_audit(app, sources.local_target(path))
    except Exception as ex:
        stop(u"Couldn't open {0}:\n{1}".format(path, ex))
    source_label = os.path.basename(path)
else:
    titles = unique_labels([d.Title for d in open_docs])
    picked = forms.SelectFromList.show(titles, multiselect=False, button_name="Use this one",
                                       title="Copy view templates from which open model?")
    if not picked:
        script.exit()
    source_doc = open_docs[titles.index(picked)]
    source_label = source_doc.Title


def close_source_doc():
    if close_source and source_doc is not None:
        try:
            source_doc.Close(False)
        except Exception:
            pass


try:
    # 2. Which templates? --------------------------------------------------------------
    views = viewtemplates.templates(source_doc)
    if not views:
        stop(u"{0} has no view templates.".format(source_label))
    names = sorted(views, key=lambda n: n.lower())
    labels = [u"{0}   [{1}]".format(n, views[n].ViewType) for n in names]
    ticked = fd_ui.pick_checked(labels, False, u"View templates in {0} ({1})".format(
        source_label, len(names)), "Copy these")
    if not ticked:
        script.exit()
    source_views = dict((names[labels.index(l)], views[names[labels.index(l)]]) for l in ticked)

    # 3. Into which models? -------------------------------------------------------------
    source, targets = picker.choose_targets(doc, output,
                                            "Copy the templates into which models?",
                                            "copy them into", "Copy into these")

    # 4. Same name, different settings? Check first? -----------------------------------
    REPLACE = "Replace them (views using them switch to the new one)"
    KEEP = "Leave them as they are (just report the differences)"
    answer = forms.CommandSwitchWindow.show(
        [REPLACE, KEEP],
        message="If a model already has a template with the same name but different settings:")
    if not answer:
        script.exit()
    replace = answer == REPLACE

    COPY = "Copy the templates"
    CHECK = "Check only (change nothing, just report)"
    mode = forms.CommandSwitchWindow.show([CHECK, COPY], message="Copy them, or check first?")
    if not mode:
        script.exit()
    check_only = mode == CHECK
    if not check_only:
        question = (u"Copy {0} view template(s) from {1} into {2} model(s)?\n\nEach model is "
                    u"opened, changed, then synced with central (cloud and workshared models, "
                    u"everything relinquished) or saved, and closed. Models already open in Revit "
                    u"are changed and saved or synced too (with any other pending changes in "
                    u"them) and left open. Models from another Revit version are skipped."
                    ).format(len(source_views), source_label, len(targets))
        if not forms.alert(question, yes=True, no=True):
            script.exit()
    open_unknown = ms_ui.ask_open_unknown(app, targets, check_only, output.print_md)

    # 5. Run --------------------------------------------------------------------------
    output.print_md(u"## View Templates from {0}: {1}".format(
        source_label, u"check only" if check_only else u"copy"))
    stamp = time.strftime("%Y%m%d_%H%M%S")
    log = Log(path=os.path.join(user_downloads_folder(),
                                u"view_templates_{0}_log.txt".format(stamp)),
              echo=output.print_md)
    with forms.ProgressBar(title="View templates...", cancellable=True) as pb:
        def progress(i, n, label):
            pb.title = u"{0} of {1}: {2}".format(i, n, label)
            pb.update_progress(i - 1, n)

        rows = vtrunner.run(app, source_doc, source_label, source_views, targets, replace,
                            check_only, log, progress=progress,
                            cancelled=lambda: pb.cancelled, open_unknown=open_unknown)
finally:
    close_source_doc()

report = os.path.join(user_downloads_folder(), u"view_templates_{0}.csv".format(stamp))
csvio.write_csv(report, vtplan.REPORT_HEADERS, rows)
output.print_md("## Summary")
output.print_table([r[:4] + r[5:] for r in rows],
                   columns=[h for i, h in enumerate(vtplan.REPORT_HEADERS) if i != 4])
output.print_md(u"Report with the differences: `{0}`. Log: `{1}`.".format(report, log.path))
