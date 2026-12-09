# -*- coding: utf-8 -*-
"""Upgrade QA audit run (D92): open each model with all worksets open, read everything
upgradecollect reads, write one JSON record per model to a new UpgradeQA_ run folder.
No UI here. Comparing two runs is pure: upgradereport.compare_folders."""
from . import runner, shared, upgradecollect, upgradeqa  # noqa: F401


def audit(app, uiapp, targets, out_root, log, progress=None, cancelled=None):
    """Returns (folder, [model summaries], failures). Records go to disk as each model is
    read, so a long run doesn't hold every model in memory."""
    folder = runner.new_logged_folder(out_root, log, upgradeqa.RUN_PREFIX, upgradeqa.LOG_FILE)
    models = []

    def read(doc, target, source):
        record = upgradecollect.collect(doc, target, source, log)
        name = upgradeqa.save_record(folder, record)
        models.append({"label": record["label"], "file": name, "revit": record["revit"]})
        return {"label": record["label"], "revit": record["revit"],
                "worksets_closed": bool(record.get("worksets_closed")),
                "errors": record.get("errors") or {},
                "families": len(record.get("families") or []),
                "dimensions": len(record.get("dimensions") or []),
                "tags": len(record.get("tags") or []),
                "schedules": len(record.get("schedules") or [])}

    # All worksets open (D92): elements on closed worksets don't load.
    summaries, failures = runner.read_models(app, uiapp, targets, log, read,
                                             close_worksets=False, progress=progress,
                                             cancelled=cancelled)
    upgradeqa.save_run(folder, models, failures)
    runner.write_errors(folder, failures)
    log.info(u"Finished: {0} model(s) read, {1} failed.".format(len(summaries), len(failures)))
    return folder, summaries, failures
