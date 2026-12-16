# -*- coding: utf-8 -*-
"""View Templates run: copy picked templates from a source document into a list of
models. No UI here.

Models are opened, changed, synced (and relinquished) or saved, and closed the same way
as Shared Parameters (modelsetup.runner, D35). Models from another Revit version are
skipped. "Check only" opens and compares, and changes nothing.
"""
import traceback

from . import runner, shared, viewtemplates, vtplan  # noqa: F401
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text


def _same_doc(a, b):
    try:
        return a.Equals(b)
    except Exception:
        return a is b


def _skip_rows(label, reason):
    return [[label, u"-", u"-", reason, u"", u"", u"not changed"]]


def run(app, source_doc, source_label, source_views, targets, replace, check_only, log,
        progress=None, cancelled=None, open_unknown=False):
    """source_views: {name: View} picked in source_doc. Returns report rows
    (vtplan.REPORT_HEADERS)."""
    selected = viewtemplates.signatures(source_doc, source_views)
    keys = set(n.strip().lower() for n in selected)
    source_filters = viewtemplates.filters(source_doc)
    comment = u"View Templates from {0}".format(source_label)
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
            unloaded = []   # links unloaded to open this model (Open and Unload)
            try:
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
                        if doc.IsLinked:
                            # A local file loaded as a link comes back as the link (cloud
                            # models open on their own): Revit's Open (and Unload), D106.
                            unloaded = runner.unload_links_to(app, target, log)
                            if unloaded:
                                doc = runner.open_target(app, target)
                    except Exception as ex:
                        msg = u"couldn't open ({0}: {1})".format(type(ex).__name__, to_text(ex))
                        log.error(u"  " + msg)
                        rows.extend(_skip_rows(label, msg))
                        continue
                if _same_doc(doc, source_doc):
                    log.warn(u"  skipped: it's the source")
                    rows.extend(_skip_rows(label, u"skipped: it's the source"))
                    continue
                problem = runner.linked_document_problem(doc)
                if problem:
                    log.warn(u"  skipped: " + problem)
                    rows.extend(_skip_rows(label, u"not changed: " + problem))
                    continue
                try:
                    here = viewtemplates.templates(doc)
                    here_sigs = dict((n, viewtemplates.signature(doc, v) if n.strip().lower() in keys
                                      else {}) for n, v in here.items())
                    actions = vtplan.plan(selected, here_sigs, source_filters,
                                          viewtemplates.filters(doc), replace)
                    changed = False
                    if not check_only:
                        changed = viewtemplates.apply(source_doc, source_views, doc, actions,
                                                      source_label)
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
                for a in actions:
                    line = u"  {0}: {1}".format(a["name"], vtplan.describe(a))
                    if a.get("result"):
                        line += u" -> " + a["result"]
                    failed = a.get("result", u"").startswith(u"failed")
                    (log.warn if failed else log.info)(line)
                    for d in vtplan.differences_text(a, 10):
                        log.info(u"      " + d)
                    if a.get("filter_conflicts"):
                        log.warn(u"      check these filters (the model's own were kept): " +
                                 u", ".join(a["filter_conflicts"]))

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
                rows.extend(vtplan.report_rows(label, actions, saved))
            finally:
                runner.reload_links(unloaded, log)
    return rows
