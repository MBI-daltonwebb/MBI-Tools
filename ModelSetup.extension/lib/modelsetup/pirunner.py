# -*- coding: utf-8 -*-
"""Write Project Information values to the host model and its linked models.
No UI here; the Project Info button's window decides what to write (piplan).

Order (D67): the chosen links are unloaded from the host (for this user only
when the host is workshared), each linked model is opened (not detached, user
worksets closed), its values are re-read and only those that differ are set,
then it's synced and relinquished (or saved) and closed. The links are loaded
again, and the host is changed last and synced or saved, staying open (D35).
A model that's already open in Revit on its own is changed and saved or synced
the same way and left open. Models from another Revit version are skipped.
"""
import traceback

from . import piplan, projinfo, runner, shared  # noqa: F401
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text

HEADERS = piplan.HEADERS

SAVED_OK = runner.SAVED_OK
STILL_LINKED = (u"still loaded as a link in the host, so Revit won't let it be changed. "
                u"Unload it in Manage Links (or close the host), then run again.")


def _log_actions(log, actions):
    for a in actions:
        failed = a[u"action"] in (piplan.BAD, piplan.READONLY) or \
            a.get(u"result", u"").startswith(u"failed")
        (log.warn if failed else log.info)(u"  " + piplan.describe(a))


def _change(doc, edits, log):
    """(actions, problem). problem means nothing was written."""
    actions = piplan.plan_model(projinfo.read(doc), edits)
    if not piplan.to_set(actions):
        return actions, None
    problem = projinfo.ownership_problem(doc)
    if problem:
        for a in piplan.to_set(actions):
            a[u"result"] = u"failed: " + problem
        return actions, problem
    projinfo.write(doc, actions)
    return actions, None


def _persist(doc, comment, opened_here):
    """Saved status text (runner's words), or the problem."""
    workshared = doc.IsWorkshared
    local_central = revit_utils.is_local_central(doc) if workshared else False
    if opened_here:
        problem = revit_utils.save_and_close(doc, comment)
    else:
        problem = revit_utils.save_and_relinquish(doc, comment)
    return problem or runner.save_status(workshared, local_central)


def _close(doc, log):
    try:
        doc.Close(False)
    except Exception as ex:
        log.error(u"  couldn't close ({0}: {1})".format(type(ex).__name__, to_text(ex)))


def _do_model(app, m, edits, log, comment, open_unknown):
    """One report row for a linked model (or another model open on its own)."""
    target = m[u"target"]
    doc = opener.find_open(app, target)
    opened_here = doc is None
    if opened_here:
        problem = runner._version_problem(app, target, open_unknown)
        if problem:
            log.warn(u"  skipped: " + problem)
            return piplan.report_row(m[u"label"], [], u"not opened: " + problem)
        try:
            doc = projinfo.open_for_write(app, target)
        except Exception as ex:
            msg = u"couldn't open ({0}: {1})".format(type(ex).__name__, to_text(ex))
            log.error(u"  " + msg)
            return piplan.report_row(m[u"label"], [], msg)
    if doc.IsLinked:
        log.warn(u"  skipped: " + STILL_LINKED)
        return piplan.report_row(m[u"label"], [], u"not changed: " + STILL_LINKED)
    try:
        actions, problem = _change(doc, edits, log)
    except Exception as ex:
        log.error(u"  failed: {0}\n{1}".format(to_text(ex), to_text(traceback.format_exc())))
        if opened_here:
            _close(doc, log)
        return piplan.report_row(m[u"label"], [], u"failed, nothing saved: " + to_text(ex))
    _log_actions(log, actions)
    changed = any(a.get(u"result") == u"set" for a in actions)
    if problem:
        saved = u"not changed: " + problem
    elif not changed:
        saved = runner.NO_CHANGES
    else:
        saved = _persist(doc, comment, opened_here)
        if saved not in SAVED_OK:
            log.error(u"  " + saved)
    if opened_here and not changed:
        _close(doc, log)
    return piplan.report_row(m[u"label"], actions, saved)


def run(app, host, chosen, edits, log, comment, progress=None, cancelled=None,
        open_unknown=False):
    """chosen: models from projinfo.models() to write to. Returns report rows
    (HEADERS), links first, host last."""
    links = [m for m in chosen if not m[u"host"]]
    hosts = [m for m in chosen if m[u"host"]]
    total = len(chosen)
    rows = []
    with revit_utils.SuppressWarnings(app):
        type_ids = []
        for m in links:
            for i in m[u"link_types"]:
                if i not in type_ids:
                    type_ids.append(i)
        state = projinfo.unload(host, type_ids, log) if type_ids else {}
        try:
            for i, m in enumerate(links, 1):
                if cancelled and cancelled():
                    log.warn(u"Cancelled; {0} model(s) not done.".format(total - i + 1))
                    return rows
                if progress:
                    progress(i, total, m[u"label"])
                log.info(u"{0} of {1}: {2}".format(i, total, m[u"label"]))
                rows.append(_do_model(app, m, edits, log, comment, open_unknown))
        finally:
            if state:
                projinfo.restore(host, state, log)
        for m in hosts:
            if cancelled and cancelled():
                log.warn(u"Cancelled; the host wasn't changed.")
                break
            if progress:
                progress(total, total, m[u"label"])
            log.info(u"{0} of {1}: {2} (host)".format(total, total, m[u"label"]))
            try:
                actions, problem = _change(host, edits, log)
            except Exception as ex:
                log.error(u"  failed: {0}\n{1}".format(to_text(ex),
                                                       to_text(traceback.format_exc())))
                rows.append(piplan.report_row(m[u"label"], [],
                                              u"failed, nothing saved: " + to_text(ex)))
                continue
            _log_actions(log, actions)
            if problem:
                saved = u"not changed: " + problem
            elif not any(a.get(u"result") == u"set" for a in actions):
                saved = runner.NO_CHANGES
            else:
                saved = _persist(host, comment, opened_here=False)
                if saved not in SAVED_OK:
                    log.error(u"  " + saved)
            rows.append(piplan.report_row(m[u"label"], actions, saved))
    return rows
