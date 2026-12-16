# -*- coding: utf-8 -*-
"""Model Review run: open each model once (read-only, detached), run every chosen check
on it, close it; then write each check's usual results into a subfolder and a summary.
Revit API; no UI. The checks themselves are the Review panel's (modelaudit)."""
import io
import os
import traceback

from . import plan, summary
from modelaudit import shared  # noqa: F401  (puts formadeploy on the path)
from modelaudit import (collect, csvio, dashboard, linkcheck, linkcollect, linkrunner, opener,
                        warncollect, warnrunner)
from modelaudit import runner as ma_runner
from modelaudit.csvio import to_text
from modelaudit.inventories import (DOCUMENT_INFO_FILE, DOCUMENT_INFO_HEADERS, ERRORS_FILE,
                                    INVENTORIES, MANIFEST_COUNT_IDS, MANIFEST_FILE,
                                    MANIFEST_HEADERS)
from formadeploy import revit_utils


class _Run(object):
    """Everything collected across the models."""

    def __init__(self):
        self.models = []
        self.tables = dict((inv.id, []) for inv in INVENTORIES)
        self.doc_rows, self.manifest_rows, self.std_errors = [], [], []
        self.link_records, self.link_failures = [], []
        self.warn_records, self.warn_failures = [], []


def _fail_check(run, m, check, src, ex):
    err, tb = to_text(ex), to_text(traceback.format_exc())
    m["check_errors"][check] = err
    if check == plan.STANDARDS:
        run.manifest_rows.append([m["label"], src, u"FAILED"] +
                                 [0] * len(MANIFEST_COUNT_IDS) + [err])
        run.std_errors.append(u"MODEL: {0}\n{1}\n".format(src, tb))
    elif check == plan.LINKS:
        run.link_failures.append((m["label"], err, tb))
    elif check == plan.WARNINGS:
        run.warn_failures.append((m["label"], err, tb))


def _read(run, doc, target, src, checks, m, log):
    for check in checks:
        try:
            if check == plan.STANDARDS:
                rows = collect.collect_all(doc, src, log)
                for inv_id, inv_rows in rows.items():
                    run.tables[inv_id].extend(inv_rows)
                run.doc_rows.append(ma_runner._document_row(doc, target, src))
                run.manifest_rows.append([target["label"], src, u"SUCCESS"] +
                                         [len(rows.get(k, [])) for k in MANIFEST_COUNT_IDS] +
                                         [u""])
                m["standards"] = sum(len(v) for v in rows.values())
            elif check == plan.LINKS:
                run.link_records.append(linkcollect.collect(doc, target, src))
            elif check == plan.WARNINGS:
                run.warn_records.append(warncollect.collect(doc, target, src))
        except Exception as ex:
            _fail_check(run, m, check, src, ex)
            log.error(u"{0}: {1} failed: {2}".format(target["label"], plan.SHORT[check],
                                                      to_text(ex)))


def _review_one(app, run, target, checks, close, log):
    m = summary.new_model(target["label"])
    run.models.append(m)
    src = target.get("path") or target["label"]
    doc, opened_here = None, False
    try:
        doc, opened_here = opener.open_for_audit(app, target, close_worksets=close)
    except Exception as ex:
        m["error"] = to_text(ex)
        log.error(u"{0}: couldn't open: {1}".format(target["label"], m["error"]))
        for check in checks:
            _fail_check(run, m, check, src, ex)
        m["check_errors"] = {}
        return
    try:
        m["opened"] = True
        src = opener.source_label(doc, target)
        _read(run, doc, target, src, checks, m, log)
        if not opened_here:
            log.info(u"{0} was already open; read it and left it open.".format(target["label"]))
    finally:
        if opened_here:
            try:
                doc.Close(False)
            except Exception as ex:
                log.warn(u"Couldn't close {0}: {1}".format(target["label"], to_text(ex)))


def _write_standards(folder, run, log):
    csvio.write_csv(os.path.join(folder, MANIFEST_FILE), MANIFEST_HEADERS, run.manifest_rows)
    csvio.write_csv(os.path.join(folder, DOCUMENT_INFO_FILE), DOCUMENT_INFO_HEADERS,
                    run.doc_rows)
    for inv in INVENTORIES:
        csvio.write_csv(os.path.join(folder, inv.filename), inv.headers, run.tables[inv.id])
    with io.open(os.path.join(folder, ERRORS_FILE), "w", encoding="utf-8-sig") as f:
        f.write(u"\n".join(run.std_errors))
    if not run.doc_rows:
        return False
    try:
        dashboard.write_dashboard([folder])
        return True
    except Exception as ex:
        log.error(u"Standards dashboard not built: {0}".format(to_text(ex)))
        return False


def run(app, uiapp, targets, checks, out_root, log, reference=None, progress=None,
        cancelled=None):
    """Review every target with the chosen checks (plan ids). progress(i, n, label) is
    called before each model; cancelled() -> True stops after the current model.
    reference: label of the model whose coordinates the others are compared to (Links).
    Returns {"folder", "summary", "rows", "totals", "reports", "findings"}."""
    folder = ma_runner.new_logged_folder(out_root, log, plan.RUN_FOLDER_PREFIX, plan.LOG_FILE)
    close = plan.close_worksets(checks)
    log.info(u"Checks: {0}. User worksets {1}.".format(
        u", ".join(plan.SHORT[c] for c in checks), u"closed" if close else u"open"))
    r = _Run()

    with revit_utils.SuppressWarnings(app), opener.DismissDialogs(uiapp, log):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not reviewed.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), target["label"])
            log.info(u"Reviewing {0} of {1}: {2}".format(i, len(targets), target["label"]))
            _review_one(app, r, target, checks, close, log)

    written, findings = {}, []
    if plan.STANDARDS in checks:
        written[plan.STANDARDS] = _write_standards(
            os.path.join(folder, plan.FOLDERS[plan.STANDARDS]), r, log)
    if plan.LINKS in checks:
        sub = os.path.join(folder, plan.FOLDERS[plan.LINKS])
        os.makedirs(sub)
        labels = [rec["label"] for rec in r.link_records]
        if reference not in labels:
            reference = linkcheck.default_reference(r.link_records)
        # Nothing is pinned here (models are read-only); unpinned copies are listed.
        pins = linkcheck.pin_results(r.link_records, None)
        findings = linkrunner.write_results(sub, r.link_records, reference, app.VersionNumber,
                                            r.link_failures, log, pins=pins)
        written[plan.LINKS] = bool(r.link_records)
    if plan.WARNINGS in checks:
        sub = os.path.join(folder, plan.FOLDERS[plan.WARNINGS])
        os.makedirs(sub)
        warnrunner.write_results(sub, r.warn_records, r.warn_failures, log)
        written[plan.WARNINGS] = bool(r.warn_records)

    reports = plan.report_paths(checks, written)
    path, rows, tot = summary.write(folder, r.models, checks, findings, r.warn_records, reports)
    log.info(u"Finished: {0} reviewed, {1} couldn't be opened.".format(tot["opened"],
                                                                        tot["failed"]))
    return {"folder": folder, "summary": path, "rows": rows, "totals": tot,
            "reports": reports, "findings": findings}
