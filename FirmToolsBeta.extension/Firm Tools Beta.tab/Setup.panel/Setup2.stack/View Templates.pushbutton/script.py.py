# -*- coding: utf-8 -*-
"""Two jobs, picked first:
- Copy picked view templates from a template or model into other models. Shows what's
  new, what's already the same, and what differs; same-name templates that differ can be
  replaced, and the views using them switch to the new one.
- Add picked view filters from a template or model to other models and put them on
  their view templates, with the graphics of a source template (vfplan, viewfilters).
Check only changes nothing."""
__title__ = "View Templates"
__author__ = "Digital Delivery"

import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import vfplan, vfrunner, viewfilters, viewtemplates, vtplan, vtrunner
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


# 0. Which job? -------------------------------------------------------------------
TEMPLATES = "Copy view templates into models"
FILTERS = "Add view filters to view templates"
job = forms.CommandSwitchWindow.show([TEMPLATES, FILTERS], message="What do you want to do?",
                                     title="Firm Tools")
if not job:
    script.exit()
what = u"view templates" if job == TEMPLATES else u"view filters"

# 1. Where do they come from? -------------------------------------------------------
FILE = "A template or model file (.rte / .rvt)"
OPEN = "A model that's open in Revit"
open_docs = [d for d in app.Documents if not d.IsLinked and not d.IsFamilyDocument]
choice = forms.CommandSwitchWindow.show([FILE, OPEN] if open_docs else [FILE],
                                        message=u"Take the {0} from:".format(what),
                                        title="Firm Tools")
if not choice:
    script.exit()

source_doc, close_source = None, False
if choice == FILE:
    path = forms.pick_file(files_filter="Revit templates and models (*.rte;*.rvt)|*.rte;*.rvt",
                           title=u"Template or model to take the {0} from".format(what))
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
                                       title=u"Take the {0} from which open model?".format(what))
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


def copy_templates():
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
        message="If a model already has a template with the same name but different settings:",
        title="Firm Tools")
    if not answer:
        script.exit()
    replace = answer == REPLACE

    COPY = "Copy the templates"
    CHECK = "Check only (change nothing, just report)"
    mode = forms.CommandSwitchWindow.show([CHECK, COPY], message="Copy them, or check first?",
                                          title="Firm Tools")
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
    report = os.path.join(user_downloads_folder(), u"view_templates_{0}.csv".format(stamp))
    csvio.write_csv(report, vtplan.REPORT_HEADERS, rows)
    output.print_md("## Summary")
    output.print_table([r[:4] + r[5:] for r in rows],
                       columns=[h for i, h in enumerate(vtplan.REPORT_HEADERS) if i != 4])
    output.print_md(u"Report with the differences: `{0}`. Log: `{1}`.".format(report, log.path))


def add_filters():
    # 2. Which filters? ---------------------------------------------------------------
    elements = viewfilters.filters(source_doc)
    if not elements:
        stop(u"{0} has no rule-based view filters.".format(source_label))
    rules = viewtemplates.filters(source_doc)
    names = sorted(elements, key=lambda n: n.lower())

    def label(n):
        cats = rules.get(n, u"").split(u" | ")[0]
        if len(cats) > 70:
            cats = cats[:67] + u"..."
        return u"{0}   [{1}]".format(n, cats) if cats else n
    labels = [label(n) for n in names]
    ticked = fd_ui.pick_checked(labels, False, u"View filters in {0} ({1})".format(
        source_label, len(names)), "Add these")
    if not ticked:
        script.exit()
    picked = [names[labels.index(l)] for l in ticked]
    source_filters = dict((n, elements[n]) for n in picked)

    # 3. With which graphics? -----------------------------------------------------------
    using = viewfilters.templates_using(source_doc, picked)
    FROM = u"Copy the graphics from a template in {0}".format(source_label)
    PLAIN = "No graphics: add them visible and on, with no overrides"
    choice = forms.CommandSwitchWindow.show(
        [FROM, PLAIN] if using else [PLAIN],
        message=u"Visibility and overrides for the filters on each template:" if using else
        u"No template in {0} uses these filters, so they're added visible and on, with no "
        u"overrides:".format(source_label), title="Firm Tools")
    if not choice:
        script.exit()
    graphics_view, graphics_label = None, u"no overrides"
    if choice == FROM:
        tnames = sorted(using, key=lambda n: n.lower())
        tlabels = [u"{0}   (uses {1} of {2}: {3})".format(
            t, len(using[t]), len(picked), u", ".join(using[t])) for t in tnames]
        pick = forms.SelectFromList.show(tlabels, multiselect=False, button_name="Use this one",
                                         title="Take the filter graphics from which template?")
        if not pick:
            script.exit()
        graphics_label = tnames[tlabels.index(pick)]
        graphics_view = viewtemplates.templates(source_doc)[graphics_label]
        output.print_md(u"Graphics from **{0}**. Filters it doesn't use are added visible and "
                        u"on, with no overrides.".format(graphics_label))

    # 4. Into which models? -------------------------------------------------------------
    source, targets = picker.choose_targets(doc, output,
                                            "Add the filters to which models?",
                                            "add them to", "Add to these")

    # 5. Which templates? ---------------------------------------------------------------
    EACH = "Pick them from each model's own templates as it opens"
    ALL_T = "Every view template in each model (that can take filters)"
    NAMED = u"Templates I pick now by name (from {0}{1})".format(
        source_label, u"" if doc is None or doc.Title == source_label
        else u" and {0}".format(doc.Title))
    which = forms.CommandSwitchWindow.show([EACH, ALL_T, NAMED],
                                           message="Put the filters on which view templates?",
                                           title="Firm Tools")
    if not which:
        script.exit()
    wanted, choose = None, None
    if which == EACH:
        # Ticked names are remembered (also between runs, so a real run after Check only
        # starts with the same ticks) and pre-ticked in the next model that has them.
        cfg = script.get_config()
        try:
            remembered = set(vfplan.key(n) for n in (cfg.get_option("vf_templates", []) or []))
        except Exception:
            remembered = set()

        def choose(label, names):
            names = sorted(names, key=lambda n: n.lower())
            if not names:
                output.print_md(u"{0} has no view templates that can take filters.".format(label))
                return None
            ticked = fd_ui.pick_checked(names, [vfplan.key(n) in remembered for n in names],
                                        u"{0}: add the filters to which templates? (close to "
                                        u"skip this model)".format(label), "These templates")
            if ticked:
                remembered.update(vfplan.key(n) for n in ticked)
                try:
                    cfg.set_option("vf_templates", sorted(remembered))
                    script.save_config()
                except Exception:
                    pass
            return ticked
    elif which == NAMED:
        pool = set(viewtemplates.templates(source_doc))
        if doc is not None and not doc.IsFamilyDocument:
            pool |= set(viewtemplates.templates(doc))
        pool = sorted(pool, key=lambda n: n.lower())
        if not pool:
            stop(u"No view templates to pick from in {0} or the open model.".format(
                source_label))
        wanted = fd_ui.pick_checked(pool, False, u"Templates to add the filters to (names from "
                                    u"{0} and the open model; matched by name in each model)"
                                    .format(source_label), "These templates")
        if not wanted:
            script.exit()

    UPDATE = "Update its graphics to match the source"
    LEAVE = "Leave it as it is (just report the difference)"
    answer = forms.CommandSwitchWindow.show(
        [LEAVE, UPDATE], message="If a template already has one of these filters:",
        title="Firm Tools")
    if not answer:
        script.exit()
    update_existing = answer == UPDATE

    APPLY = "Add the filters"
    CHECK = "Check only (change nothing, just report)"
    mode = forms.CommandSwitchWindow.show([CHECK, APPLY], message="Add them, or check first?",
                                          title="Firm Tools")
    if not mode:
        script.exit()
    check_only = mode == CHECK
    if not check_only:
        question = (u"Add {0} view filter(s) from {1} to {2} template(s) in {3} model(s)?\n\n"
                    u"Each model is opened, changed, then synced with central (cloud and "
                    u"workshared models, everything relinquished) or saved, and closed. Models "
                    u"already open in Revit are changed and saved or synced too (with any other "
                    u"pending changes in them) and left open. Models from another Revit version "
                    u"are skipped."
                    ).format(len(picked), source_label,
                             u"the picked" if choose else
                             u"every" if wanted is None else len(wanted), len(targets))
        if not forms.alert(question, yes=True, no=True):
            script.exit()
    open_unknown = ms_ui.ask_open_unknown(app, targets, check_only, output.print_md)

    # 6. Run --------------------------------------------------------------------------
    output.print_md(u"## View filters from {0} (graphics: {1}): {2}".format(
        source_label, graphics_label, u"check only" if check_only else u"add"))
    stamp = time.strftime("%Y%m%d_%H%M%S")
    log = Log(path=os.path.join(user_downloads_folder(),
                                u"view_filters_{0}_log.txt".format(stamp)),
              echo=output.print_md)
    if choose is not None:
        # A picker window per model: no progress bar, which could hide it.
        rows = vfrunner.run(app, source_doc, source_label, source_filters, graphics_view,
                            targets, wanted, update_existing, check_only, log,
                            open_unknown=open_unknown, choose=choose)
    else:
        with forms.ProgressBar(title="View filters...", cancellable=True) as pb:
            def progress(i, n, label):
                pb.title = u"{0} of {1}: {2}".format(i, n, label)
                pb.update_progress(i - 1, n)

            rows = vfrunner.run(app, source_doc, source_label, source_filters, graphics_view,
                                targets, wanted, update_existing, check_only, log,
                                progress=progress, cancelled=lambda: pb.cancelled,
                                open_unknown=open_unknown)
    report = os.path.join(user_downloads_folder(), u"view_filters_{0}.csv".format(stamp))
    csvio.write_csv(report, vfplan.REPORT_HEADERS, rows)
    output.print_md("## Summary")
    output.print_table([r[:5] + r[6:] for r in rows],
                       columns=[h for i, h in enumerate(vfplan.REPORT_HEADERS) if i != 5])
    output.print_md(u"Report with notes (rule and graphics differences): `{0}`. Log: `{1}`."
                    .format(report, log.path))


try:
    if job == TEMPLATES:
        copy_templates()
    else:
        add_filters()
finally:
    close_source_doc()
