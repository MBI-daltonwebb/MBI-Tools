# -*- coding: utf-8 -*-
"""Batch Export run: open each model read-only (all worksets), export it, close it.
No UI here."""
import os

from . import config, csvio, exporter, exportplan, runner, shared  # noqa: F401

REPORT_FILE = "batch_export_report.csv"


def run(app, uiapp, targets, settings, log, progress=None, cancelled=None):
    """Returns report rows (exportplan.REPORT_HEADERS); also written to the output folder."""
    def read(doc, target, source):
        return exporter.export_model(doc, target, settings, log)

    results, failures = runner.read_models(app, uiapp, targets, log, read,
                                           close_worksets=config.EXPORT_CLOSE_WORKSETS,
                                           progress=progress, cancelled=cancelled)
    rows = [r for model_rows in results for r in model_rows]
    rows.extend([label, u"", u"", u"", u"failed: couldn't open or read: " + err]
                for label, err, _ in failures)
    csvio.write_csv(os.path.join(settings["out_folder"], REPORT_FILE),
                    exportplan.REPORT_HEADERS, rows)
    ok = sum(1 for r in rows if r[4] == u"exported")
    log.info(u"Finished: {0} file(s) exported, {1} problem(s).".format(ok, len(rows) - ok))
    return rows
