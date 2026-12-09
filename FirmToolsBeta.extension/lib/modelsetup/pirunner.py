# -*- coding: utf-8 -*-
"""Write Project Information values to the host model and its linked models.
No UI here; the Project Info button's window decides what to write (piplan).

Order (D67): the chosen links are unloaded from the host (for this user only
when the host is workshared), each linked model is opened (not detached, user
worksets closed), its values are re-read and only those that differ are set,
then it's synced and relinquished (or saved) and closed. The links are restored,
then the current host is synced/relinquished last (D70). A model
that's already open in Revit on its own is changed and saved or synced the same
way and left open. Models from another Revit version are skipped.
"""
import traceback

from . import piplan, params as shared_params, projinfo, runner, shared, spplan  # noqa: F401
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


def _change(doc, edits, log, definitions=None, add_missing_shared=False):
    """(actions, problem). problem means nothing was written."""
    current = projinfo.read(doc)
    actions = piplan.plan_model(current, edits)
    add_errors = {}
    ownership_checked = False
    if add_missing_shared and definitions is not None:
        missing_edits = dict(
            (key, edit) for key, edit in edits.items()
            if edit.get(u"kind") == piplan.SHARED and
            any(a[u"key"] == key and a[u"action"] == piplan.MISSING for a in actions))
        setup = piplan.shared_parameter_setup(missing_edits)
        if setup[u"parameters"]:
            shared_actions, bound = shared_params.check(doc, setup)
            needs_binding = any(a[u"action"] in (spplan.ADD, spplan.ADD_CATEGORIES)
                                for a in shared_actions)
            if piplan.to_set(actions) or needs_binding:
                problem = projinfo.ownership_problem(doc)
                ownership_checked = True
                if problem:
                    for a in actions:
                        if a[u"action"] == piplan.SET or a[u"key"] in missing_edits:
                            a[u"result"] = u"failed: " + problem
                    return actions, problem
            if needs_binding:
                shared_params.apply(doc, setup, shared_actions, definitions, bound)
            after = projinfo.read(doc)
            by_guid = dict((a[u"guid"], a) for a in shared_actions)
            added_keys = set(key for key, a in by_guid.items()
                             if a.get(u"result") in (u"added", u"categories added"))
            for key, edit in missing_edits.items():
                if key in after:
                    continue
                a = by_guid.get(key[5:].lower())
                if a is None:
                    add_errors[key] = u"Revit couldn't prepare the shared parameter"
                elif a[u"action"] == spplan.SKIP:
                    add_errors[key] = a[u"note"]
                elif a.get(u"result", u"").startswith(u"failed"):
                    add_errors[key] = a[u"result"][len(u"failed: "):]
                else:
                    # apply ran and reported success, but the parameter still isn't
                    # on the Project Information element (unexpected Revit state)
                    add_errors[key] = (u"Revit reported it was added but it doesn't appear "
                                       u"on Project Information")
                detail = a[u"action"] if a is not None else u"missing setup action"
                if a is not None and a.get(u"result"):
                    detail += u" -> " + a[u"result"]
                log.warn(u"  {0}: {1}".format(edit[u"name"], detail))
            actions = piplan.plan_model(after, edits)
            for a in actions:
                if a[u"key"] in add_errors and a[u"action"] == piplan.MISSING:
                    a[u"result"] = u"failed: " + add_errors[a[u"key"]]
                if a[u"key"].startswith(u"guid:") and \
                        a[u"key"][5:].lower() in added_keys:
                    a[u"binding_added"] = True
    if not piplan.to_set(actions):
        return actions, None
    if not ownership_checked:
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


def _do_model(app, m, edits, log, comment, open_unknown, definitions,
              add_missing_shared):
    """One report row for a linked model (or another model open on its own)."""
    params = m.get(u"params")
    if not piplan.needs_model_open(params, edits, add_missing_shared):
        actions = piplan.plan_model(params, edits)
        _log_actions(log, actions)
        return piplan.report_row(m[u"label"], actions, runner.NO_CHANGES)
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
        actions, problem = _change(doc, edits, log, definitions, add_missing_shared)
    except Exception as ex:
        log.error(u"  failed: {0}\n{1}".format(to_text(ex), to_text(traceback.format_exc())))
        if opened_here:
            _close(doc, log)
        return piplan.report_row(m[u"label"], [], u"failed, nothing saved: " + to_text(ex))
    _log_actions(log, actions)
    changed = any(a.get(u"result") == u"set" or a.get(u"binding_added")
                  for a in actions)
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
        open_unknown=False, add_missing_shared=False, shared_parameter_path=None):
    """chosen: models from projinfo.models() to write to. Returns report rows
    (HEADERS), links first, host last. When requested, shared_parameter_path
    supplies definitions for shared parameters missing from a model."""
    if add_missing_shared:
        if not shared_parameter_path:
            raise ValueError(u"A shared parameter file is required to add missing parameters.")
        with shared_params.SharedParameterFile(app, shared_parameter_path) as definitions:
            return _run(app, host, chosen, edits, log, comment, progress, cancelled,
                        open_unknown, definitions, True)
    return _run(app, host, chosen, edits, log, comment, progress, cancelled,
                open_unknown, None, False)


def _run(app, host, chosen, edits, log, comment, progress, cancelled,
         open_unknown, definitions, add_missing_shared):
    links = [m for m in chosen if not m[u"host"]]
    hosts = [m for m in chosen if m[u"host"]]
    total = len(chosen)
    rows = []
    host_persist_attempted = False
    host_row = None
    cancelled_run = False
    with revit_utils.SuppressWarnings(app):
        type_ids = []
        for m in links:
            if not piplan.needs_model_open(m.get(u"params"), edits,
                                           add_missing_shared):
                continue
            for i in m[u"link_types"]:
                if i not in type_ids:
                    type_ids.append(i)
        state = projinfo.unload(host, type_ids, log) if type_ids else {}
        try:
            for i, m in enumerate(links, 1):
                if cancelled and cancelled():
                    log.warn(u"Cancelled; {0} model(s) not done.".format(total - i + 1))
                    cancelled_run = True
                    break
                if progress:
                    progress(i, total, m[u"label"])
                log.info(u"{0} of {1}: {2}".format(i, total, m[u"label"]))
                rows.append(_do_model(app, m, edits, log, comment, open_unknown,
                                      definitions, add_missing_shared))
        finally:
            if state:
                projinfo.restore(host, state, log)
        if not cancelled_run:
            for m in hosts:
                if cancelled and cancelled():
                    log.warn(u"Cancelled; the host wasn't changed.")
                    cancelled_run = True
                    break
                if progress:
                    progress(total, total, m[u"label"])
                log.info(u"{0} of {1}: {2} (host)".format(total, total, m[u"label"]))
                try:
                    actions, problem = _change(host, edits, log, definitions,
                                               add_missing_shared)
                except Exception as ex:
                    log.error(u"  failed: {0}\n{1}".format(to_text(ex),
                                                           to_text(traceback.format_exc())))
                    host_row = piplan.report_row(
                        m[u"label"], [], u"failed, nothing saved: " + to_text(ex))
                    rows.append(host_row)
                    continue
                _log_actions(log, actions)
                if problem:
                    saved = u"not changed: " + problem
                elif not any(a.get(u"result") == u"set" or a.get(u"binding_added")
                             for a in actions):
                    saved = runner.NO_CHANGES
                else:
                    host_persist_attempted = True
                    saved = _persist(host, comment, opened_here=False)
                    if saved not in SAVED_OK:
                        log.error(u"  " + saved)
                host_row = piplan.report_row(m[u"label"], actions, saved)
                rows.append(host_row)
        if host.IsWorkshared and not host_persist_attempted:
            log.info(u"Syncing the current model after Project Info.")
            saved = _persist(host, comment, opened_here=False)
            if saved not in SAVED_OK:
                log.error(u"  " + saved)
            if host_row is not None:
                host_row[5] = saved
            else:
                host_row = piplan.report_row(
                    to_text(host.Title), [], saved)
                rows.append(host_row)
    return rows
