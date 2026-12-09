# -*- coding: utf-8 -*-
"""Move selected shared parameters to one Properties palette group."""
import traceback

from Autodesk.Revit.DB import SubTransaction, Transaction, TransactionStatus

from . import params, shared, spgroup  # noqa: F401
from . import runner as parameter_runner
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text

HEADERS = ["Model", "Moved / would move", "Already in group", "Not bound", "Failed", "Saved"]


def _same_group(actual, wanted_id, wanted_label):
    return actual[2] == wanted_id or \
        (actual[3] or u"").strip().lower() == (wanted_label or u"").strip().lower()


def change_doc(doc, selected, target_id, target_label, check_only=False):
    """Plan or move selected parameters; their existing binding and categories are retained."""
    bound = params.bound_shared_parameters(doc)
    current = dict((guid, (item[2], item[3])) for guid, item in bound.items())
    actions = spgroup.plan(selected, current, target_id, target_label)
    todo = [a for a in actions if a["action"] == "move"]
    if check_only:
        for action in todo:
            action["result"] = u"would move"
        return actions
    if not todo:
        return actions

    transaction = Transaction(doc, "Move shared parameter groups")
    transaction.Start()
    try:
        for action in todo:
            sub = SubTransaction(doc)
            sub.Start()
            try:
                definition, binding = bound[action["guid"]][:2]
                params.move_binding_group(doc, definition, binding, target_id, target_label)
                actual = params.bound_shared_parameters(doc).get(action["guid"])
                if actual is None or not _same_group(actual, target_id, target_label):
                    raise Exception(u"Revit did not put the parameter in {0}".format(
                        target_label or u"Other"))
                if sub.Commit() != TransactionStatus.Committed:
                    raise Exception(u"Revit did not commit this parameter")
                action["result"] = u"moved"
            except Exception as ex:
                if sub.HasStarted() and not sub.HasEnded():
                    sub.RollBack()
                action["result"] = u"failed: {0}: {1}".format(type(ex).__name__, ex)

        moved = [a for a in todo if a.get("result") == u"moved"]
        if not moved:
            transaction.RollBack()
            return actions
        status = transaction.Commit()
        if status != TransactionStatus.Committed:
            for action in moved:
                action["result"] = u"failed: Revit undid the change ({0})".format(status)
    except Exception:
        if transaction.HasStarted() and not transaction.HasEnded():
            transaction.RollBack()
        raise
    return actions


def _row(label, actions, saved):
    def names(kind):
        return u", ".join(a["name"] for a in actions
                          if a.get("result") == kind) or u"-"

    return [label, names(u"moved") if any(a.get("result") == u"moved" for a in actions)
            else names(u"would move"), names(u"already"), names(u"missing"),
            u", ".join(a["name"] for a in actions
                       if a.get("result", u"").startswith(u"failed")) or u"-", saved]


def run(app, targets, selected, target_id, target_label, check_only, log, comment,
        progress=None, cancelled=None, open_unknown=False):
    """open_unknown: open cloud models whose name doesn't give their Revit
    version (runner.unknown_versions); they're skipped otherwise."""
    rows = []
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
                problem = parameter_runner._version_problem(app, target, open_unknown)
                if problem:
                    log.warn(u"  skipped: " + problem)
                    rows.append(_row(target["label"], [], u"not opened: " + problem))
                    continue
                try:
                    doc = parameter_runner._open(app, target)
                except Exception as ex:
                    message = u"couldn't open ({0}: {1})".format(
                        type(ex).__name__, to_text(ex))
                    log.error(u"  " + message)
                    rows.append(_row(target["label"], [], message))
                    continue

            linked_problem = parameter_runner._linked_document_problem(doc)
            if linked_problem:
                log.warn(u"  skipped: " + linked_problem)
                rows.append(_row(target["label"], [], u"not changed: " + linked_problem))
                continue
            try:
                actions = change_doc(doc, selected, target_id, target_label, check_only)
            except Exception as ex:
                log.error(u"  failed: {0}\n{1}".format(
                    to_text(ex), to_text(traceback.format_exc())))
                if opened_here and not doc.IsLinked:
                    try:
                        doc.Close(False)
                    except Exception as close_ex:
                        log.error(u"  couldn't close after failure ({0}: {1})".format(
                            type(close_ex).__name__, to_text(close_ex)))
                rows.append(_row(target["label"], [],
                                 u"failed, nothing saved: {0}".format(to_text(ex))))
                continue

            for action in actions:
                if action["action"] == "move":
                    result = action.get("result", u"would move" if check_only else u"not moved")
                    line = u"  {0}: {1} (from {2} to {3})".format(
                        action["name"], result,
                        action["current_group"] or u"Other", target_label or u"Other")
                    (log.error if result.startswith(u"failed") else log.info)(line)
                elif action["action"] == "already":
                    log.info(u"  {0}: already in {1}".format(
                        action["name"], target_label or u"Other"))
                else:
                    log.warn(u"  {0}: not bound as a project shared parameter".format(
                        action["name"]))

            moved = any(a.get("result") == u"moved" for a in actions)
            failed = any(a.get("result", u"").startswith(u"failed") for a in actions)
            if check_only:
                saved = u"check only"
            elif moved:
                workshared = doc.IsWorkshared
                local_central = revit_utils.is_local_central(doc) if workshared else False
                problem = (revit_utils.save_and_close(doc, comment) if opened_here else
                           revit_utils.save_and_relinquish(doc, comment))
                status = (u"saved and relinquished" if local_central else
                          u"synced" if workshared else u"saved")
                saved = problem or status
                if problem:
                    log.error(u"  " + problem)
            else:
                saved = u"no changes" if not failed else u"failed, no changes saved"

            if opened_here and (check_only or not moved):
                try:
                    doc.Close(False)
                except Exception as ex:
                    log.error(u"  couldn't close after processing ({0}: {1})".format(
                        type(ex).__name__, to_text(ex)))
                    saved = u"{0}; couldn't close ({1}: {2})".format(
                        saved, type(ex).__name__, to_text(ex))
            rows.append(_row(target["label"], actions, saved))
    return rows
