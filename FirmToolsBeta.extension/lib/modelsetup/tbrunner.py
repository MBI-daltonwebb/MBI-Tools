# -*- coding: utf-8 -*-
"""Titleblocks run: find the titleblock families in a list of models, then put the
standard family into each and switch the picked families' titleblocks to it. No UI here.

Models are opened, changed, synced (and relinquished) or saved, and closed the same way
as Shared Parameters (modelsetup.runner, D35). Models from another Revit version are
skipped. "Check only" opens and plans, and changes nothing. The scan opens models
read-only (detached), like Model Audit.
"""
import traceback

from . import runner, shared, tbplan, titleblocks  # noqa: F401
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text


def scan(app, targets, log, progress=None, cancelled=None):
    """({family name: {"models": n, "sheets": n}}, {(family, type): sheets}) across the
    targets. Read-only."""
    found, found_types = {}, {}
    with revit_utils.SuppressWarnings(app):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                break
            if progress:
                progress(i, len(targets), target["label"])
            try:
                doc, opened_here = opener.open_for_audit(app, target)
            except Exception as ex:
                log.warn(u"  {0}: couldn't open to look ({1})".format(target["label"],
                                                                     to_text(ex)))
                continue
            try:
                fams = set()
                for (name, type_name), n in titleblocks.type_usage(doc).items():
                    use = found.setdefault(name, {"models": 0, "sheets": 0})
                    if name not in fams:
                        use["models"] += 1
                        fams.add(name)
                    use["sheets"] += n
                    found_types[(name, type_name)] = found_types.get((name, type_name), 0) + n
            except Exception as ex:
                log.warn(u"  {0}: couldn't read titleblocks ({1})".format(target["label"],
                                                                         to_text(ex)))
            finally:
                if opened_here:
                    try:
                        doc.Close(False)
                    except Exception as close_ex:
                        log.warn(u"  {0}: couldn't close after looking ({1})".format(
                            target["label"], to_text(close_ex)))
    return found, found_types


def _skip_rows(label, reason):
    return [[label, u"-", u"", u"-", u"", reason, u"", u"not changed"]]


def run(app, rfa_path, standard, standard_types, targets, replace, auto_copies, exclude,
        overwrite_values, delete_old, check_only, log, progress=None, cancelled=None,
        open_unknown=False, type_map=None):
    """Returns report rows (tbplan.REPORT_HEADERS)."""
    comment = u"Titleblocks: {0}".format(standard)
    rows = []
    with revit_utils.SuppressWarnings(app):
        for i, target in enumerate(targets, 1):
            label = target["label"]
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not done.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), label)
            log.info(u"{0} of {1}: {2}".format(i, len(targets), label))
            doc = opener.find_open(app, target)
            opened_here = doc is None
            if opened_here:
                problem = runner.version_problem(app, target, open_unknown)
                if problem:
                    log.warn(u"  skipped: " + problem)
                    rows.extend(_skip_rows(label, u"not opened: " + problem))
                    continue
                try:
                    doc = runner.open_target(app, target)
                except Exception as ex:
                    msg = u"couldn't open ({0}: {1})".format(type(ex).__name__, to_text(ex))
                    log.error(u"  " + msg)
                    rows.extend(_skip_rows(label, msg))
                    continue
            problem = runner.linked_document_problem(doc)
            if problem:
                log.warn(u"  skipped: " + problem)
                rows.extend(_skip_rows(label, u"not changed: " + problem))
                continue
            changed, reload_result, deleted = False, u"", []
            try:
                tbs = titleblocks.instances(doc)
                actions = tbplan.plan(standard, standard_types, tbs,
                                      titleblocks.sheets(doc, tbs), replace, auto_copies,
                                      exclude, type_map)
                picked = [f for f in titleblocks.families(doc)
                          if tbplan.wanted(f, standard, replace, auto_copies, exclude)]
                if check_only:
                    reload_result = (tbplan.FAMILY_WOULD_UPDATE
                                     if standard in titleblocks.families(doc)
                                     else tbplan.FAMILY_WOULD_ADD)
                else:
                    changed, reload_result, deleted = titleblocks.apply(
                        doc, rfa_path, standard, actions, overwrite_values, delete_old, picked,
                        comment)
                    if deleted:
                        reload_result += u"; deleted unused: " + u", ".join(deleted)
                tbplan.mark_family_update(actions, reload_result, check_only)
            except Exception as ex:
                log.error(u"  failed: {0}\n{1}".format(to_text(ex),
                                                       to_text(traceback.format_exc())))
                if opened_here:
                    try:
                        doc.Close(False)
                    except Exception as close_ex:
                        log.error(u"  couldn't close after failure ({0}: {1})".format(
                            type(close_ex).__name__, to_text(close_ex)))
                rows.extend(_skip_rows(label, u"failed, nothing saved: {0}".format(to_text(ex))))
                continue
            counts = tbplan.summary(actions)
            log.info(u"  1. {0}: {1}".format(standard, reload_result.split(u"\n")[0]))
            log.info(u"  2. sheets: " + u", ".join(u"{0} {1}".format(n, k) for k, n in sorted(counts.items())))
            for a in actions:
                if a["action"] in (tbplan.NO_TYPE, tbplan.CHECKED_OUT) or \
                        to_text(a.get("result", u"")).startswith(u"failed"):
                    log.warn(u"  {0}: {1} {2} {3}".format(a["sheet"], a["before"], a["action"],
                                                          a.get("result") or a.get("note") or u""))

            if check_only:
                saved = runner.CHECK_ONLY
            elif not changed:
                saved = runner.NO_CHANGES
            else:
                workshared = doc.IsWorkshared
                local_central = revit_utils.is_local_central(doc) if workshared else False
                if opened_here:
                    problem = revit_utils.save_and_close(doc, comment)
                else:
                    problem = revit_utils.save_and_relinquish(doc, comment)
                saved = problem or runner.save_status(workshared, local_central)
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
            rows.extend(tbplan.report_rows(label, actions, saved,
                                           reload_result.split(u"\n")[0]))
    return rows
