# -*- coding: utf-8 -*-
"""COBie Data: fill OmniClass categories (from SEPS room codes and JSNs, through the
approved crosswalk CSV) and, when the room lookup is on, each component's room from
the architectural link. Writes an edits CSV and an exceptions CSV to Downloads.
Logic: modelsetup.cobieplan (pure), cobiedata, cobierunner. Unverified until
TESTING.md says so; see COBie/PLAN.md."""
__title__ = "COBie Data"
__author__ = "Digital Delivery"

import io
import os
import time

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401  (puts formadeploy and modelaudit on the path)
from modelsetup import cobieplan, cobierunner, config
from modelsetup import ui as ms_ui
from modelaudit import picker
from modelaudit.csvio import read_dicts, write_csv
from modelaudit.ui import open_file
from formadeploy.log import Log, user_downloads_folder

output = script.get_output()
app = HOST_APP.app
doc = HOST_APP.doc
REPORT = config.COBIE_REPORT_FILE


def _start_report():
    folder = os.path.dirname(REPORT)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with io.open(REPORT, "w", encoding="utf-8") as f:
        f.write(u"COBie Data, {0}\n".format(time.strftime("%Y-%m-%d %H:%M")))


def say(text):
    """To the output panel and the report file (the panel can stay blank)."""
    text = text.replace(u"**", u"")
    print(text)
    try:
        with io.open(REPORT, "a", encoding="utf-8") as f:
            f.write(text + u"\n")
    except Exception:
        pass


def stop(msg):
    say(msg)
    forms.alert(msg, exitscript=True)


try:
    _start_report()
except Exception:
    pass


# 1. The crosswalk -----------------------------------------------------------------
def last_crosswalk():
    try:
        with io.open(config.COBIE_LAST_CROSSWALK_FILE, "r", encoding="utf-8") as f:
            path = f.read().strip()
        return path if os.path.isfile(path) else None
    except Exception:
        return None


def remember_crosswalk(path):
    try:
        folder = os.path.dirname(config.COBIE_LAST_CROSSWALK_FILE)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with io.open(config.COBIE_LAST_CROSSWALK_FILE, "w", encoding="utf-8") as f:
            f.write(path)
    except Exception:
        pass


last = last_crosswalk()
OTHER = "Choose a crosswalk CSV..."
path = None
if last:
    choice = forms.CommandSwitchWindow.show([last, OTHER], message="Which crosswalk CSV?",
                                            title="Firm Tools")
    if not choice:
        script.exit()
    if choice != OTHER:
        path = choice
if path is None:
    path = forms.pick_file(file_ext="csv", title="Crosswalk CSV (Source, Code, OmniClass, ...)")
    if not path:
        script.exit()
try:
    table, problems = cobieplan.crosswalk_from_rows(read_dicts(path))
except Exception as ex:
    stop(u"Couldn't read the crosswalk:\n{0}\n\n{1}".format(path, ex))
remember_crosswalk(path)
say(u"**Crosswalk:** `{0}`: {1} approved code(s)".format(path, len(table)))
for p in problems:
    say(u"- " + p)
if not table:
    stop(u"No approved rows in the crosswalk, so there's nothing to fill.\n\n"
         u"Fill Code and set Status to Approved for the rows to use.\n{0}".format(path))

if config.COBIE_ROOM_LOOKUP:
    say(u"Room lookup: on (rooms from this model and its loaded links).")
else:
    say(u"Room lookup: off until tested (config.COBIE_ROOM_LOOKUP). Only OmniClass "
        u"categories are filled.")

# 2. Which models, and how? ------------------------------------------------------------
source, targets = picker.choose_targets(doc, output, "Which models should get COBie data?",
                                        "fill", "Fill these")
WRITE = "Write the values"
CHECK = "Check only (change nothing, just report)"
mode = forms.CommandSwitchWindow.show([CHECK, WRITE], message="Write, or check first?",
                                      title="Firm Tools")
if not mode:
    script.exit()
check_only = mode == CHECK
overwrite = False
if not check_only:
    KEEP = "Keep values already filled in (safe)"
    REPLACE = "Replace them with the crosswalk's value"
    answer = forms.CommandSwitchWindow.show(
        [KEEP, REPLACE], message="A parameter already has a different value. Then:",
        title="Firm Tools")
    if not answer:
        script.exit()
    overwrite = answer == REPLACE
    if not forms.alert(
            u"Write COBie data to {0} model(s)?\n\nEach is opened, changed, then synced with "
            u"central (everything relinquished) or saved, and closed. Models already open in "
            u"Revit are changed and saved or synced too (with any other pending changes in "
            u"them) and left open. Elements someone else is editing are skipped and listed. "
            u"Models from another Revit version are skipped.".format(len(targets)),
            yes=True, no=True):
        script.exit()
open_unknown = ms_ui.ask_open_unknown(app, targets, check_only, say)

# 3. Run ---------------------------------------------------------------------------
log = Log(path=None, echo=say)
say(u"## COBie Data: {0}".format(u"check only" if check_only else u"write"))
started = time.time()
with forms.ProgressBar(title="COBie Data...", cancellable=True) as pb:
    def progress(i, n, label):
        pb.title = u"{0} of {1}: {2}".format(i, n, label)
        pb.update_progress(i - 1, n)

    rows, edit_rows, exception_rows = cobierunner.run(
        app, targets, table, check_only, log, config.COBIE_SYNC_COMMENT,
        overwrite=overwrite, progress=progress, cancelled=lambda: pb.cancelled,
        open_unknown=open_unknown)

stamp = time.strftime("%Y-%m-%d %H%M")
folder = user_downloads_folder()
edits_csv = os.path.join(folder, u"COBie Data edits {0}.csv".format(stamp))
exceptions_csv = os.path.join(folder, u"COBie Data exceptions {0}.csv".format(stamp))
write_csv(edits_csv, cobieplan.EDIT_REPORT_HEADERS, edit_rows)
write_csv(exceptions_csv, cobieplan.EXCEPTION_REPORT_HEADERS, exception_rows)

say(u"## Summary")
output.print_table(rows, columns=cobierunner.HEADERS)
for r in rows:
    say(u" | ".join(u"{0}".format(c) for c in r))
say(u"Edits: `{0}`".format(edits_csv))
say(u"Exceptions: `{0}`".format(exceptions_csv))
bad = [r for r in rows if r[-1] not in cobierunner.runner.SAVED_OK]
message = u"{0} model(s) done in {1:.0f} s, {2} with problems. {3} value(s) {4}, {5} " \
          u"exception(s).".format(len(rows), time.time() - started, len(bad), len(edit_rows),
                                  u"to write" if check_only else u"planned", len(exception_rows))
say(message)
if forms.alert(u"{0}\n\nOpen the exceptions CSV?".format(message), title="COBie Data",
               yes=True, no=True):
    open_file(exceptions_csv)
