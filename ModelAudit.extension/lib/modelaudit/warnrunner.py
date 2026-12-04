# -*- coding: utf-8 -*-
"""Warnings run: read the warnings of each model read-only, then write the CSVs.
No UI here."""
import os

from . import config, csvio, runner, shared, warncheck, warncollect, warnreport  # noqa: F401

RUN_FOLDER_PREFIX = "Warnings_"
WARNINGS_FILE = "warnings.csv"
TYPES_FILE = "warning_types.csv"
MODELS_FILE = "warning_models.csv"
HTML_FILE = "warnings.html"
LOG_FILE = "warnings_log.txt"


def collect(app, uiapp, targets, log, progress=None, cancelled=None):
    return runner.read_models(app, uiapp, targets, log, warncollect.collect,
                              close_worksets=config.WARNINGS_CLOSE_WORKSETS,
                              progress=progress, cancelled=cancelled)


def new_folder(out_root, log):
    return runner.new_logged_folder(out_root, log, RUN_FOLDER_PREFIX, LOG_FILE)


def write_results(folder, records, failures, log):
    """Write the HTML report and CSVs. Returns the warning types across all models."""
    csvio.write_csv(os.path.join(folder, WARNINGS_FILE), warncheck.WARNING_HEADERS,
                    warncheck.warning_rows(records))
    headers, rows = warncheck.type_matrix(records)
    csvio.write_csv(os.path.join(folder, TYPES_FILE), headers, rows)
    csvio.write_csv(os.path.join(folder, MODELS_FILE), warncheck.MODEL_HEADERS,
                    warncheck.model_rows(records))
    warnreport.write_report(folder, records, failures)
    runner.write_errors(folder, failures)
    groups = warncheck.group(records)
    log.info(u"Finished: {0} model(s) read, {1} failed; {2} warning(s) of {3} type(s).".format(
        len(records), len(failures), sum(g["count"] for g in groups), len(groups)))
    return groups
