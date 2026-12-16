# -*- coding: utf-8 -*-
"""Put the standard titleblock family (.rfa) into models and switch sheets to it.
The .rfa is reloaded over any copy with the same name; titleblocks of the families you
tick (numbered copies such as "Name 2" are ticked for you) move to the matching standard
type. Other titleblocks are reported and left. Check only changes nothing."""
__title__ = "Titleblocks"
__author__ = "Digital Delivery"

import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import tbplan, tbrunner, titleblocks
from modelsetup import ui as ms_ui
from modelaudit import csvio, picker
from formadeploy import ui as fd_ui
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc


def stop(msg):
    forms.alert(msg, exitscript=True)


# 1. The standard family ------------------------------------------------------------
rfa = forms.pick_file(files_filter="Revit families (*.rfa)|*.rfa",
                      title="The standard titleblock family (.rfa)")
if not rfa:
    script.exit()
standard = tbplan.standard_name(rfa)
types, problem = titleblocks.rfa_info(app, rfa)
if problem:
    stop(u"{0}: {1}".format(os.path.basename(rfa), problem))
if not types:
    stop(u"{0} has no types.".format(os.path.basename(rfa)))

# 2. Which models? --------------------------------------------------------------------
source, targets = picker.choose_targets(
    doc, output, u"Load or update {0} in which models?".format(standard), "update",
    "Update these")

# 3. Which titleblock families get replaced? -------------------------------------------
SCAN = "Look in the picked models first (opens each read-only; slower, complete list)"
HERE = "Use the titleblocks in the model that's open (numbered copies found later are added)"
options = [SCAN, HERE] if (doc is not None and not doc.IsFamilyDocument and len(targets) > 1) \
    else [SCAN]
how = options[0] if len(options) == 1 else forms.CommandSwitchWindow.show(
    options, message=u"{0} is loaded or updated in every model; sheets using it update with it.\n\n"
                     u"Next: which OTHER titleblock families should move to it? "
                     u"Where should that list come from?".format(standard), title="Firm Tools")
if not how:
    script.exit()
stamp = time.strftime("%Y%m%d_%H%M%S")
log = Log(path=os.path.join(user_downloads_folder(), u"titleblocks_{0}_log.txt".format(stamp)),
          echo=output.print_md)
if how == SCAN:
    with forms.ProgressBar(title="Looking for titleblocks...", cancellable=True) as pb:
        def scan_progress(i, n, label):
            pb.title = u"{0} of {1}: {2}".format(i, n, label)
            pb.update_progress(i - 1, n)
        found, found_types = tbrunner.scan(app, targets, log, progress=scan_progress,
                                           cancelled=lambda: pb.cancelled)
    auto_copies = False   # the list is complete: only what's ticked
else:
    found_types = titleblocks.type_usage(doc)
    found = {}
    for (n, _t), c in found_types.items():
        use = found.setdefault(n, {"models": 1, "sheets": 0})
        use["sheets"] += c
    auto_copies = True    # other models may have copies this one doesn't

rows = tbplan.checklist(found, standard)
replace, exclude = [], []
if rows:
    ticked = fd_ui.pick_checked([r[0] for r in rows], [r[2] for r in rows],
                                u"{0} is loaded or updated in every model. Also move sheets "
                                u"from these families to it:".format(standard),
                                "Move these")
    if ticked is None:
        script.exit()
    replace = [r[1] for r in rows if r[0] in ticked]
    exclude = [r[1] for r in rows if r[0] not in ticked]
else:
    output.print_md(u"No other titleblock families found: {0} is only loaded or updated."
                    .format(standard))

# 4. Old types with no matching standard type: where do they go? ------------------------
type_map = {}
pairs = tbplan.unmatched(found_types, standard, types, replace, auto_copies, exclude)
if pairs:
    LEAVE = "Leave it (report only)"
    ONE_BY_ONE = "Ask me for each one"
    shown = u"\n".join(u"{0} : {1}   [{2} sheet(s)]".format(f, t, found_types[(f, t)])
                       for f, t in pairs[:15])
    if len(pairs) > 15:
        shown += u"\n... and {0} more".format(len(pairs) - 15)
    choice = forms.CommandSwitchWindow.show(
        [ONE_BY_ONE] + [u"All to: " + t for t in types] + [LEAVE],
        message=u"{0} titleblock type(s) have no type with the same name in {1}:\n{2}\n\n"
                u"Send them to:".format(len(pairs), standard, shown), title="Firm Tools")
    if not choice:
        script.exit()
    for f, t in pairs:
        if choice == ONE_BY_ONE:
            to = forms.CommandSwitchWindow.show(
                types + [LEAVE], message=u"{0} : {1}   ({2} sheet(s)) goes to:".format(
                    f, t, found_types[(f, t)]), title="Firm Tools")
            if not to:
                script.exit()
        else:
            to = choice[len(u"All to: "):] if choice.startswith(u"All to: ") else LEAVE
        if to != LEAVE:
            type_map[tbplan.type_key(f, t)] = to
            output.print_md(u"Type map: {0} : {1} -> {2}".format(f, t, to))

# 5. Options ------------------------------------------------------------------------
FAMILY_VALUES = "Use the .rfa's values (overwrite the model's type parameter values)"
MODEL_VALUES = "Keep the model's type parameter values"
values = forms.CommandSwitchWindow.show(
    [FAMILY_VALUES, MODEL_VALUES],
    message=u"Where {0} is already in a model, whose type parameter values win?".format(standard),
    title="Firm Tools")
if not values:
    script.exit()
overwrite_values = values == FAMILY_VALUES

DELETE = "Delete them (only once nothing uses them)"
KEEP = "Keep them in the model"
answer = forms.CommandSwitchWindow.show(
    [KEEP, DELETE], message="The replaced titleblock families, once no sheet uses them:",
    title="Firm Tools")
if not answer:
    script.exit()
delete_old = answer == DELETE

CHANGE = "Update the models"
CHECK = "Check only (change nothing, just report)"
mode = forms.CommandSwitchWindow.show([CHECK, CHANGE], message="Update the models, or check first?",
                                      title="Firm Tools")
if not mode:
    script.exit()
check_only = mode == CHECK
if not check_only:
    steps = [u"1. Load {0} (or update it where it's already there; sheets using it update "
             u"too). Type values from {1}.".format(
                 standard, u"the .rfa" if overwrite_values else u"the model")]
    if replace or auto_copies:
        steps.append(u"{0}. Move sheets from {1} to it.".format(
            len(steps) + 1, (u", ".join(replace) or u"no picked families")
            + (u" and any numbered copies" if auto_copies else u"")))
    if delete_old:
        steps.append(u"{0}. Delete those families once no sheet uses them.".format(len(steps) + 1))
    question = (u"Update {0} model(s)? In each one:\n{1}\n\nEach model is opened, changed, "
                u"then synced with central (cloud and workshared models, everything "
                u"relinquished) or saved, and closed. Models already open in Revit are changed "
                u"and saved or synced too (with any other pending changes in them) and left "
                u"open. Models from another Revit version are skipped."
                ).format(len(targets), u"\n".join(steps))
    if not forms.alert(question, yes=True, no=True):
        script.exit()
open_unknown = ms_ui.ask_open_unknown(app, targets, check_only, output.print_md)

# 6. Run ----------------------------------------------------------------------------
output.print_md(u"## Titleblocks: {0} ({1})".format(
    standard, u"check only" if check_only else u"update"))
output.print_md(u"1. Load or update **{0}** (types: {1}).  \n2. Move sheets from: {2}{3}.".format(
    standard, u", ".join(types), u", ".join(replace) or u"(none picked)",
    u" + numbered copies" if auto_copies else u""))
with forms.ProgressBar(title="Titleblocks...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    report_rows = tbrunner.run(app, rfa, standard, types, targets, replace, auto_copies,
                               exclude, overwrite_values, delete_old, check_only, log,
                               progress=progress, cancelled=lambda: pb.cancelled,
                               open_unknown=open_unknown, type_map=type_map)

report = os.path.join(user_downloads_folder(), u"titleblocks_{0}.csv".format(stamp))
csvio.write_csv(report, tbplan.REPORT_HEADERS, report_rows)
problems = [r for r in report_rows if r[3] in (tbplan.NO_TYPE, tbplan.CHECKED_OUT,
                                               tbplan.NO_TITLEBLOCK, tbplan.NOT_PICKED, u"-")
            or r[5].startswith(u"failed") or r[6]]
verb = u"would be " if check_only else u""
output.print_md(u"## Sheets {0}changed".format(u"that " + verb if check_only else u""))
changed = tbplan.changed_by_model(report_rows)
if changed:
    output.print_table([[m, u, n] for m, u, n in changed],
                       columns=["Model", u"Sheets {0}updated with the family".format(verb),
                                u"Sheets {0}moved to it".format(verb)])
else:
    output.print_md("None.")
moved = [[r[0], r[1], r[2], r[4], r[5]] for r in report_rows if tbplan.is_moved(r)]
if moved:
    output.print_md(u"### Moved to {0}: check these sheets by eye".format(standard))
    output.print_table(moved, columns=["Model", "Sheet", "Before", "After", "Result"])
output.print_md("## Needs a look")
if problems:
    output.print_table(problems, columns=tbplan.REPORT_HEADERS)
else:
    output.print_md("Nothing.")
output.print_md(u"Full report (every sheet; filter Action for *{0}* and *{1}* to list every "
                u"affected sheet): `{2}`. Log: `{3}`.".format(
                    tbplan.UPDATED if not check_only else tbplan.WOULD_UPDATE, tbplan.SWAP,
                    report, log.path))
