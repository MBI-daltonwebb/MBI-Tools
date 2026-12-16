# -*- coding: utf-8 -*-
"""View Templates, filters mode run: add picked view filters from a source document to
a list of models and put them on their view templates. No UI here.

Same loop as vtrunner (open, change, sync and relinquish or save, close; other Revit
versions skipped; Check only changes nothing). Copied, not shared, until CATALOG.md
gap 1 (D104).
"""
import traceback

from . import runner, shared, vfplan, viewfilters, viewtemplates  # noqa: F401
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text


def _same_doc(a, b):
    try:
        return a.Equals(b)
    except Exception:
        return a is b


def _skip_rows(label, reason):
    return [[label, u"-", u"-", u"-", reason, u"", u"not changed"]]


def run(app, source_doc, source_label, source_filters, graphics_view, targets, wanted,
        update_existing, check_only, log, progress=None, cancelled=None, open_unknown=False,
        choose=None):
    """source_filters: {name: ParameterFilterElement} picked in source_doc.
    graphics_view: the source template whose filter graphics to use, or None.
    wanted: template names to change in each model, or None for all.
    choose: optional callback(model label, [template names that can take filters]) ->
    the names to change in that model, or None to skip it. Overrides wanted.
    Returns report rows (vfplan.REPORT_HEADERS)."""
    all_rules = viewtemplates.filters(source_doc)
    picked = dict((n, all_rules.get(n, u"")) for n in source_filters)
    texts, objs = viewfilters.source_graphics(source_doc, graphics_view, list(source_filters))
    comment = u"View filters from {0}".format(source_label)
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
                    info = viewfilters.templates_info(doc)
                    usable = sorted((n for n, t in info.items() if t["can_filter"]),
                                    key=lambda n: n.lower())
                    log.info(u"  opened as {0}{1}: {2} view template(s), {3} can take filters"
                             .format(to_text(doc.Title),
                                     u" (a linked copy)" if getattr(doc, "IsLinked", False) else u"",
                                     len(info), len(usable)))
                    these = wanted
                    if choose is not None:
                        these = choose(label, [n for n, t in info.items() if t["can_filter"]])
                        if not these:
                            log.warn(u"  skipped: no templates picked")
                            if opened_here:
                                try:
                                    doc.Close(False)
                                except Exception as close_ex:
                                    log.error(u"  couldn't close ({0}: {1})".format(
                                        type(close_ex).__name__, to_text(close_ex)))
                            rows.extend(_skip_rows(label, u"skipped: no templates picked"))
                            continue
                    p = vfplan.plan(picked, viewtemplates.filters(doc), info, these, texts,
                                    update_existing)
                    if any(a["action"] == vfplan.NO_TEMPLATE for a in p["templates"]):
                        log.warn(u"  its templates: " + (u", ".join(usable[:25]) or u"(none)") +
                                 (u", ... {0} more".format(len(usable) - 25) if len(usable) > 25
                                  else u""))
                    changed = False
                    if not check_only:
                        changed = viewfilters.apply(source_doc, source_filters, objs, doc, p,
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
                for fa in p["filters"]:
                    line = u"  filter {0}: {1}".format(fa["filter"], vfplan.describe_filter(fa))
                    if fa.get("result"):
                        line += u" -> " + fa["result"]
                    bad = fa["action"] == vfplan.DIFFERENT or \
                        fa.get("result", u"").startswith(u"failed")
                    (log.warn if bad else log.info)(line)
                for a in p["templates"]:
                    line = u"  {0} / {1}: {2}".format(a["template"], a["filter"],
                                                       vfplan.describe_template(a))
                    if a.get("result"):
                        line += u" -> " + a["result"]
                    if a.get("note"):
                        line += u" ({0})".format(a["note"])
                    bad = a["action"] == vfplan.NO_TEMPLATE or \
                        a.get("result", u"").startswith((u"failed", u"not done"))
                    (log.warn if bad else log.info)(line)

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
                rows.extend(vfplan.report_rows(label, p, saved))
            finally:
                runner.reload_links(unloaded, log)
    return rows
