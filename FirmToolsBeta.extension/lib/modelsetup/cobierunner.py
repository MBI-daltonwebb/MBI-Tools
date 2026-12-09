# -*- coding: utf-8 -*-
"""COBie Data across a list of models. No UI here. Unverified until TESTING.md says so.

Same pattern as the Shared Parameters runner (D33, D35): each model is opened (not
detached, all worksets open so its links load), its elements are read, cobieplan
decides what to write, the values are written, then the model is synced with
central (everything relinquished) or saved, and closed. A model already open in
Revit is changed, then saved or synced and left open. Check only writes nothing.
Models from another Revit version are skipped (runner's rules), and a model that
Revit has open as a link is skipped (linked documents can't be changed).
"""
import traceback

from . import cobiedata, cobieplan, runner, shared  # noqa: F401
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text

HEADERS = cobieplan.SUMMARY_HEADERS
LINKED = (u"Revit has this model open as a link, so it can't be changed while linked. "
          u"Close the host model (or unload the link), then run again.")


def _skip_row(label, why):
    return [label, u"-", u"-", u"-", u"-", u"-", why]


def run(app, targets, table, check_only, log, comment, fields=None, overwrite=False,
        room_lookup=None, progress=None, cancelled=None, open_unknown=False):
    """Returns (summary rows, edit rows, exception rows), each with the model first.
    table: from cobieplan.crosswalk_from_rows. room_lookup: None = config."""
    rows, edit_rows, exception_rows = [], [], []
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
                problem = runner._version_problem(app, target, open_unknown)
                if problem:
                    log.warn(u"  skipped: " + problem)
                    rows.append(_skip_row(label, u"not opened: " + problem))
                    continue
                try:
                    doc = runner._open(app, target)
                except Exception as ex:
                    msg = u"couldn't open ({0}: {1})".format(type(ex).__name__, to_text(ex))
                    log.error(u"  " + msg)
                    rows.append(_skip_row(label, msg))
                    continue
            if doc.IsLinked:
                log.warn(u"  skipped: " + LINKED)
                rows.append(_skip_row(label, u"not changed: " + LINKED))
                continue
            results = {}
            try:
                notes = []
                elements = cobiedata.read(doc, fields, room_lookup, notes)
                for n in notes:
                    log.warn(u"  " + n)
                plan = cobieplan.plan(elements, table, fields, overwrite)
                log.info(u"  {0} element(s) read, {1} value(s) to write, {2} exception(s)".format(
                    len(elements), len(plan.edits), len(plan.exceptions)))
                if not check_only and plan.edits:
                    results, problems = cobiedata.write(doc, plan.edits, comment)
                    plan.exceptions.extend(problems)
            except Exception as ex:
                log.error(u"  failed: {0}\n{1}".format(to_text(ex),
                                                       to_text(traceback.format_exc())))
                if opened_here:
                    try:
                        doc.Close(False)
                    except Exception as close_ex:
                        log.error(u"  couldn't close after failure ({0}: {1})".format(
                            type(close_ex).__name__, to_text(close_ex)))
                rows.append(_skip_row(label, u"failed, nothing saved: " + to_text(ex)))
                continue
            changed = any(v == cobieplan.WRITTEN for v in results.values())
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
            rows.append(cobieplan.summary_row(label, plan, results, saved, check_only, fields))
            edit_rows.extend(cobieplan.edit_report_rows(label, plan, results, check_only))
            exception_rows.extend(cobieplan.exception_report_rows(label, plan))
    return rows, edit_rows, exception_rows
