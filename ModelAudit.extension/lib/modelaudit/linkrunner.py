# -*- coding: utf-8 -*-
"""Links & Coordinates run: open each model read-only, read its links and
coordinates, close it; then check and write the CSVs. No UI here.
"""
import os

from . import config, csvio, linkcheck, linkcollect, linkreport, runner, shared  # noqa: F401

RUN_FOLDER_PREFIX = "LinkCheck_"
FINDINGS_FILE = "link_findings.csv"
LINKS_FILE = "links.csv"
COORDINATES_FILE = "coordinates.csv"
HTML_FILE = "links_and_coordinates.html"
PINS_FILE = "link_pinning.csv"
LOG_FILE = "link_check_log.txt"


def collect(app, uiapp, targets, log, progress=None, cancelled=None):
    """Read every target. Returns (records, failures); see runner.read_models."""
    return runner.read_models(app, uiapp, targets, log, linkcollect.collect,
                              close_worksets=config.LINK_CHECK_CLOSE_WORKSETS,
                              progress=progress, cancelled=cancelled)


def new_folder(out_root, log):
    """A new LinkCheck_<date>_<time> folder; the log is kept there too."""
    return runner.new_logged_folder(out_root, log, RUN_FOLDER_PREFIX, LOG_FILE)


def write_results(folder, records, reference, running_year, failures, log, pins=None):
    """Check the records and write the report and CSVs. Returns the findings.
    pins: linkcheck.pin_results (copies pinned this run are already marked in records)."""
    pins = pins or []
    findings = linkcheck.check_all(records, reference, running_year, config.LINK_ATTACHMENT)
    csvio.write_csv(os.path.join(folder, FINDINGS_FILE), linkcheck.FINDING_HEADERS,
                    linkcheck.finding_rows(findings))
    csvio.write_csv(os.path.join(folder, LINKS_FILE), linkcheck.LINK_HEADERS,
                    linkcheck.link_rows(records))
    csvio.write_csv(os.path.join(folder, COORDINATES_FILE), linkcheck.COORD_HEADERS,
                    linkcheck.coordinate_rows(records, reference))
    csvio.write_csv(os.path.join(folder, PINS_FILE), linkcheck.PIN_HEADERS,
                    linkcheck.pin_rows(pins))
    linkreport.write_report(folder, records, findings, reference, failures, name=HTML_FILE,
                            pins=pins)
    runner.write_errors(folder, failures)
    problems, checks = linkcheck.summary(findings)
    log.info(u"Finished: {0} model(s) read, {1} failed; {2} problem(s), {3} to check.".format(
        len(records), len(failures), problems, checks))
    if pins:
        log.info(u"Pinning: {0} pinned, {1} couldn't be pinned, {2} not changed.".format(
            *linkcheck.pin_summary(pins)))
    return findings
