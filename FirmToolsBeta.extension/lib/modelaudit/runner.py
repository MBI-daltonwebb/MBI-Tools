# -*- coding: utf-8 -*-
"""Audit a list of targets into a new run folder: the CSVs, a run manifest,
errors.log, and dashboard.html. No UI here, so the buttons (or something
else later) can drive it.
"""
import datetime
import io
import os
import traceback

from . import collect, csvio, dashboard, opener, shared  # noqa: F401
from .csvio import to_text
from .inventories import (DOCUMENT_INFO_FILE, DOCUMENT_INFO_HEADERS, ERRORS_FILE, INVENTORIES,
                          LOG_FILE, MANIFEST_COUNT_IDS, MANIFEST_FILE, MANIFEST_HEADERS,
                          RUN_FOLDER_PREFIX)
from formadeploy import revit_utils


def new_run_folder(out_root, now=None, prefix=RUN_FOLDER_PREFIX):
    now = now or datetime.datetime.now()
    base = os.path.join(out_root, prefix + now.strftime("%Y%m%d_%H%M%S"))
    path, i = base, 2
    while os.path.exists(path):
        path = "{0}_{1}".format(base, i)
        i += 1
    os.makedirs(path)
    return path


def _document_row(doc, target, src):
    project_guid, model_guid = opener.cloud_ids(doc)
    return [to_text(doc.Title), src, to_text(doc.PathName),
            to_text(doc.Application.VersionName), to_text(doc.Application.VersionNumber),
            to_text(doc.IsFamilyDocument), datetime.datetime.now().isoformat(),
            u"Cloud" if target["kind"] == "cloud" else u"Local", project_guid, model_guid]


def new_logged_folder(out_root, log, prefix, log_file):
    """A new <prefix><date>_<time> folder; a log with no file yet is kept there too."""
    folder = new_run_folder(out_root, prefix=prefix)
    if getattr(log, "path", "") is None:
        log.path = os.path.join(folder, log_file)
    log.info(u"Run folder: {0}".format(folder))
    return folder


def read_models(app, uiapp, targets, log, read, close_worksets=None, progress=None,
                cancelled=None):
    """Open each target read-only (opener.open_for_audit), call read(doc, target, source)
    and close it again (unless it was already open). Used by the buttons that read
    something other than the standards inventories.
    Returns (records, failures); failures are [(label, error text, traceback)]."""
    records, failures = [], []
    with revit_utils.SuppressWarnings(app), opener.DismissDialogs(uiapp, log):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not read.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), target["label"])
            log.info(u"Reading {0} of {1}: {2}".format(i, len(targets), target["label"]))
            doc, opened_here = None, False
            try:
                doc, opened_here = opener.open_for_audit(app, target,
                                                         close_worksets=close_worksets)
                records.append(read(doc, target, opener.source_label(doc, target)))
                if not opened_here:
                    log.info(u"{0} was already open; read it and left it open.".format(
                        target["label"]))
            except Exception as ex:
                failures.append((target["label"], to_text(ex), to_text(traceback.format_exc())))
                log.error(u"{0}: {1}".format(target["label"], to_text(ex)))
            finally:
                if doc is not None and opened_here:
                    try:
                        doc.Close(False)
                    except Exception as ex:
                        log.warn(u"Couldn't close {0}: {1}".format(target["label"], to_text(ex)))
    return records, failures


def write_errors(folder, failures, name=ERRORS_FILE):
    with io.open(os.path.join(folder, name), "w", encoding="utf-8-sig") as f:
        f.write(u"\n".join(u"MODEL: {0}\n{1}\n".format(label, tb) for label, _, tb in failures))


def run(app, uiapp, targets, out_root, log, progress=None, cancelled=None):
    """Audit every target. progress(i, n, label) is called before each model;
    cancelled() -> True stops after the current model.
    Returns {"folder", "dashboard", "ok", "failed", "skipped"}."""
    folder = new_run_folder(out_root)
    if getattr(log, "path", "") is None:
        log.path = os.path.join(folder, LOG_FILE)  # keep a copy of the log with the results
    log.info(u"Run folder: {0}".format(folder))
    tables = dict((inv.id, []) for inv in INVENTORIES)
    doc_rows, manifest_rows, errors = [], [], []
    ok = failed = 0

    with revit_utils.SuppressWarnings(app), opener.DismissDialogs(uiapp, log):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not audited.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), target["label"])
            log.info(u"Auditing {0} of {1}: {2}".format(i, len(targets), target["label"]))
            doc, opened_here, src = None, False, target.get("path") or target["label"]
            try:
                doc, opened_here = opener.open_for_audit(app, target)
                src = opener.source_label(doc, target)
                rows = collect.collect_all(doc, src, log)
                for inv_id, inv_rows in rows.items():
                    tables[inv_id].extend(inv_rows)
                doc_rows.append(_document_row(doc, target, src))
                manifest_rows.append([target["label"], src, u"SUCCESS"] +
                                     [len(rows.get(k, [])) for k in MANIFEST_COUNT_IDS] + [u""])
                ok += 1
                if not opened_here:
                    log.info(u"{0} was already open; audited it and left it open.".format(
                        target["label"]))
            except Exception as ex:
                failed += 1
                errors.append(u"MODEL: {0}\n{1}\n".format(src, to_text(traceback.format_exc())))
                manifest_rows.append([target["label"], src, u"FAILED"] +
                                     [0] * len(MANIFEST_COUNT_IDS) + [to_text(ex)])
                log.error(u"{0}: {1}".format(target["label"], to_text(ex)))
            finally:
                if doc is not None and opened_here:
                    try:
                        doc.Close(False)
                    except Exception as ex:
                        log.warn(u"Couldn't close {0}: {1}".format(target["label"], to_text(ex)))

    csvio.write_csv(os.path.join(folder, MANIFEST_FILE), MANIFEST_HEADERS, manifest_rows)
    csvio.write_csv(os.path.join(folder, DOCUMENT_INFO_FILE), DOCUMENT_INFO_HEADERS, doc_rows)
    for inv in INVENTORIES:
        csvio.write_csv(os.path.join(folder, inv.filename), inv.headers, tables[inv.id])
    with io.open(os.path.join(folder, ERRORS_FILE), "w", encoding="utf-8-sig") as f:
        f.write(u"\n".join(errors))

    html = None
    if ok:
        try:
            html = dashboard.write_dashboard([folder])
        except Exception as ex:
            log.error(u"Dashboard not built: {0}".format(to_text(ex)))
    log.info(u"Finished: {0} audited, {1} failed.".format(ok, failed))
    return {"folder": folder, "dashboard": html, "ok": ok, "failed": failed,
            "skipped": len(targets) - ok - failed}
