# -*- coding: utf-8 -*-
"""Model Review: the checks, how models are opened, folder and file names.
Pure Python (no Revit), unit-tested."""
from modelaudit import config as ma_config

STANDARDS = "standards"
LINKS = "links"
WARNINGS = "warnings"

# (id, label in the checklist), in run order.
CHECKS = [
    (STANDARDS, u"Standards audit (styles, views, filters, families, materials, parameters, schedules)"),
    (LINKS, u"Links and coordinates"),
    (WARNINGS, u"Warnings"),
]
SHORT = {STANDARDS: u"Standards", LINKS: u"Links", WARNINGS: u"Warnings"}

# Each check's results go in a subfolder of the run folder, with the same files its own
# button writes, so Build Dashboard can still be pointed at Standards\.
FOLDERS = {STANDARDS: "Standards", LINKS: "Links", WARNINGS: "Warnings"}
# The report each subfolder opens with (names from dashboard.py, linkrunner.py, warnrunner.py).
REPORTS = {STANDARDS: "dashboard.html", LINKS: "links_and_coordinates.html",
           WARNINGS: "warnings.html"}

RUN_FOLDER_PREFIX = "ModelReview_"
LOG_FILE = "review_log.txt"
SUMMARY_FILE = "review.html"
SUMMARY_CSV = "review_summary.csv"


def check_ids(labels):
    """Checklist labels -> check ids, in run order."""
    picked = set(labels)
    return [cid for cid, label in CHECKS if label in picked]


def worksets_setting():
    """{check: open with user worksets closed?} from modelaudit/config.py."""
    return {STANDARDS: ma_config.CLOSE_WORKSETS,
            LINKS: ma_config.LINK_CHECK_CLOSE_WORKSETS,
            WARNINGS: ma_config.WARNINGS_CLOSE_WORKSETS}


def close_worksets(checks, setting=None):
    """Each model is opened once for every check, so user worksets are closed only if
    every chosen check is set to close them (otherwise one check would miss elements)."""
    setting = worksets_setting() if setting is None else setting
    return all(setting.get(c, True) for c in checks)


def report_paths(checks, written):
    """{check: report path relative to the run folder} for reports that were written.
    written: {check: True if its report exists}."""
    return dict((c, FOLDERS[c] + "/" + REPORTS[c]) for c in checks if written.get(c))
