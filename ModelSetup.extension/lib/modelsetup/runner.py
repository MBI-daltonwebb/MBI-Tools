# -*- coding: utf-8 -*-
"""Add a shared parameter setup to a list of models. No UI here.

Each model is opened (cloud and workshared models NOT detached: the change has
to reach the central), changed, then synced with central (and everything
relinquished) or saved, and closed. A model that's already open in Revit is
changed, then saved or synced (with any other pending changes in it) and left
open (D35).

Models from another Revit version are skipped: opening them here would
upgrade them, and saving would make that permanent. A cloud model's version
comes from its name; when the name doesn't say, it's skipped unless the
caller says to open it anyway.
"""
import traceback

from Autodesk.Revit.DB import BasicFileInfo

from . import params, shared, spplan  # noqa: F401
from formadeploy import naming, revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text

# Report columns
HEADERS = ["Model", "Added", "Categories added", "Already there", "Skipped", "Failed", "Saved"]

# "Saved" column values that mean the model went fine. Anything else is a problem.
SAVED = u"saved"
SYNCED = u"synced"
SAVED_RELINQUISHED = u"saved and relinquished"
CHECK_ONLY = u"check only"
NO_CHANGES = u"no changes"
SAVED_OK = (SAVED, SYNCED, SAVED_RELINQUISHED, CHECK_ONLY, NO_CHANGES)


def save_status(workshared, local_central):
    """Read workshared before saving: save_and_close closes the doc."""
    return SAVED_RELINQUISHED if local_central else SYNCED if workshared else SAVED


def name_year(target):
    """Revit year in a cloud model's name, or None if the name doesn't follow
    the firm format."""
    parsed = naming.parse(target["label"])
    return parsed.year if parsed is not None else None


def unknown_versions(targets):
    """Cloud targets whose Revit version can't be read from their name."""
    return [t for t in targets if t["kind"] != "local" and name_year(t) is None]


def _version_problem(app, target, open_unknown=False):
    """Why the target can't be changed in this Revit version, or None.
    open_unknown: open a cloud model whose name doesn't give its version."""
    here = str(app.VersionNumber)
    if target["kind"] == "local":
        try:
            info = BasicFileInfo.Extract(target["path"])
        except Exception as ex:
            return u"couldn't read the file ({0})".format(to_text(ex))
        raw = str(getattr(info, "Format", "") or getattr(info, "SavedInVersion", "") or "")
        if raw and here not in raw:
            return u"saved in Revit {0}; this is Revit {1}. Upgrade it first.".format(raw, here)
        return None
    year = name_year(target)
    if year is None:
        if open_unknown:
            return None
        return (u"its name doesn't give its Revit version, so it wasn't opened (an older "
                u"model would be upgraded when synced).")
    if year != here:
        return u"its name says Revit {0}; this is Revit {1}.".format(year, here)
    return None


def _workshared(target):
    if target["kind"] != "local" or not target["path"].lower().endswith(".rvt"):
        return False
    try:
        return bool(BasicFileInfo.Extract(target["path"]).IsWorkshared)
    except Exception:
        return False


def _open(app, target):
    if target["kind"] == "cloud":
        return revit_utils.open_cloud(app, target["cloud"], target["cloud"].get("region"))
    return revit_utils.open_local(app, target["path"], _workshared(target))


def _linked_document_problem(doc):
    """Linked documents are read-only and cannot be transacted or closed."""
    if not doc.IsLinked:
        return None
    return (u"Revit has this model open as a link, so it cannot be changed while linked. "
            u"Close the host model, then run Shared Parameters on the model from a local "
            u"folder or Forma job file.")


def change_doc(doc, setup, definitions, check_only, notes=None):
    """Plan and (unless check_only) apply the setup in an open doc.
    definitions must come from an open params.SharedParameterFile block.
    Returns the actions, each with "result" where something was tried."""
    actions, bound = params.check(doc, setup)
    if not check_only:
        params.apply(doc, setup, actions, definitions, bound, notes=notes)
    return actions


def _row(label, actions, saved):
    def names(pred):
        return u", ".join(a["name"] for a in actions if pred(a)) or u"-"

    def went(kind, result):
        # Applied: what Revit did. Check only: what would be done.
        return lambda a: (a["result"] == result) if "result" in a else a["action"] == kind

    return [label,
            names(went(spplan.ADD, u"added")),
            names(went(spplan.ADD_CATEGORIES, u"categories added")),
            names(lambda a: a["action"] == spplan.OK),
            names(lambda a: a["action"] == spplan.SKIP),
            names(lambda a: a.get("result", u"").startswith(u"failed")),
            saved]


def run(app, targets, setup, sp_path, check_only, log, comment,
        progress=None, cancelled=None, open_unknown=False):
    """Returns report rows (HEADERS). Details go to log, one line per parameter.
    The shared parameter file stays set in Revit for the whole run.
    open_unknown: open cloud models whose name doesn't give their Revit version
    (see unknown_versions); they're skipped otherwise."""
    with params.SharedParameterFile(app, sp_path) as definitions:
        return _run(app, targets, setup, definitions, check_only, log, comment,
                    progress, cancelled, open_unknown)


def _run(app, targets, setup, definitions, check_only, log, comment, progress, cancelled,
         open_unknown):
    rows = []
    label = setup.get("category_names", {}).get
    with revit_utils.SuppressWarnings(app):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not done.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), target["label"])
            log.info(u"{0} of {1}: {2}".format(i, len(targets), target["label"]))
            doc = opener.find_open(app, target)
            opened_here = doc is None
            if opened_here:
                problem = _version_problem(app, target, open_unknown)
                if problem:
                    log.warn(u"  skipped: " + problem)
                    rows.append([target["label"], u"-", u"-", u"-", u"-", u"-",
                                 u"not opened: " + problem])
                    continue
                try:
                    doc = _open(app, target)
                except Exception as ex:
                    msg = u"couldn't open ({0}: {1})".format(type(ex).__name__, to_text(ex))
                    log.error(u"  " + msg)
                    rows.append([target["label"], u"-", u"-", u"-", u"-", u"-", msg])
                    continue
            linked_problem = _linked_document_problem(doc)
            if linked_problem:
                log.warn(u"  skipped: " + linked_problem)
                rows.append([target["label"], u"-", u"-", u"-", u"-", u"-",
                             u"not changed: " + linked_problem])
                continue
            try:
                notes = []
                actions = change_doc(doc, setup, definitions, check_only, notes)
                for n in notes:
                    log.warn(u"  Revit: " + n)
            except Exception as ex:
                log.error(u"  failed: {0}\n{1}".format(to_text(ex),
                                                       to_text(traceback.format_exc())))
                if opened_here and not doc.IsLinked:
                    try:
                        doc.Close(False)
                    except Exception as close_ex:
                        log.error(u"  couldn't close after failure ({0}: {1})".format(
                            type(close_ex).__name__, to_text(close_ex)))
                rows.append([target["label"], u"-", u"-", u"-", u"-", u"-",
                             u"failed, nothing saved: {0}".format(to_text(ex))])
                continue
            for a in actions:
                line = spplan.describe_action(a, lambda c: label(c) or c.replace(u"OST_", u""))
                if a.get("result"):
                    line += u" -> " + a["result"]
                if "initialized" in a:
                    line += u" (set to No on {0} element(s))".format(a["initialized"])
                if a.get("group_note"):
                    line += u" (group: {0})".format(a["group_note"])
                (log.warn if a["action"] == spplan.SKIP or
                 a.get("result", u"").startswith(u"failed") else log.info)(u"  " + line)

            changed = any(a.get("result") in (u"added", u"categories added") for a in actions)
            if check_only:
                saved = CHECK_ONLY
            elif not changed:
                saved = NO_CHANGES
            else:
                workshared = doc.IsWorkshared
                local_central = revit_utils.is_local_central(doc) if workshared else False
                if opened_here:
                    problem = revit_utils.save_and_close(doc, comment)
                else:
                    problem = revit_utils.save_and_relinquish(doc, comment)
                saved = problem or save_status(workshared, local_central)
                if problem:
                    log.error(u"  " + problem)
            if opened_here and (check_only or not changed):
                try:
                    doc.Close(False)
                except Exception as ex:
                    log.error(u"  couldn't close after processing ({0}: {1})".format(
                        type(ex).__name__, to_text(ex)))
                    saved = u"{0}; couldn't close ({1}: {2})".format(
                        saved, type(ex).__name__, to_text(ex))
            rows.append(_row(target["label"], actions, saved))
    return rows

