# -*- coding: utf-8 -*-
"""Links & Coordinates run: open each model read-only, read its links and
coordinates, close it; then check and write the CSVs. No UI here.
"""
import io
import os
import traceback

from . import config, csvio, linkcheck, linkcollect, opener, runner, shared  # noqa: F401
from .csvio import to_text
from formadeploy import revit_utils

RUN_FOLDER_PREFIX = "LinkCheck_"
FINDINGS_FILE = "link_findings.csv"
LINKS_FILE = "links.csv"
COORDINATES_FILE = "coordinates.csv"
ERRORS_FILE = "errors.log"
LOG_FILE = "link_check_log.txt"


def collect(app, uiapp, targets, log, progress=None, cancelled=None):
    """Read every target. Returns (records, failures); failures are
    [(label, error text, traceback)]."""
    records, failures = [], []
    with revit_utils.SuppressWarnings(app), opener.DismissDialogs(uiapp, log):
        for i, target in enumerate(targets, 1):
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} model(s) not checked.".format(len(targets) - i + 1))
                break
            if progress:
                progress(i, len(targets), target["label"])
            log.info(u"Reading {0} of {1}: {2}".format(i, len(targets), target["label"]))
            doc, opened_here = None, False
            try:
                doc, opened_here = opener.open_for_audit(
                    app, target, close_worksets=config.LINK_CHECK_CLOSE_WORKSETS)
                src = opener.source_label(doc, target)
                records.append(linkcollect.collect(doc, target, src))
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


def new_folder(out_root, log):
    """A new LinkCheck_<date>_<time> folder; the log is kept there too."""
    folder = runner.new_run_folder(out_root, prefix=RUN_FOLDER_PREFIX)
    if getattr(log, "path", "") is None:
        log.path = os.path.join(folder, LOG_FILE)
    log.info(u"Run folder: {0}".format(folder))
    return folder


def write_results(folder, records, reference, running_year, failures, log):
    """Check the records and write the CSVs into folder. Returns the findings."""
    findings = linkcheck.check_all(records, reference, running_year, config.LINK_ATTACHMENT)
    csvio.write_csv(os.path.join(folder, FINDINGS_FILE), linkcheck.FINDING_HEADERS,
                    linkcheck.finding_rows(findings))
    csvio.write_csv(os.path.join(folder, LINKS_FILE), linkcheck.LINK_HEADERS,
                    linkcheck.link_rows(records))
    csvio.write_csv(os.path.join(folder, COORDINATES_FILE), linkcheck.COORD_HEADERS,
                    linkcheck.coordinate_rows(records, reference))
    with io.open(os.path.join(folder, ERRORS_FILE), "w", encoding="utf-8-sig") as f:
        f.write(u"\n".join(u"MODEL: {0}\n{1}\n".format(label, tb)
                           for label, _, tb in failures))
    problems, checks = linkcheck.summary(findings)
    log.info(u"Finished: {0} model(s) read, {1} failed; {2} problem(s), {3} to check.".format(
        len(records), len(failures), problems, checks))
    return findings
