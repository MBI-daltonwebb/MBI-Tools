# -*- coding: utf-8 -*-
"""Batch Export overnight: run one saved job in the Revit that `pyrevit run` started
(D74). Called by the job's run_export.py. No UI: everything goes to the job folder
(last_run.json, last_run_log.txt) and the export's own batch_export_report.csv."""
import datetime
import os
import traceback

from . import exportjob, exportrunner, shared  # noqa: F401
from .csvio import to_text
from formadeploy.log import Log


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def _apps(revit):
    """(app, uiapp) from pyRevit's __revit__, which is the UIApplication (or, in some
    pyRevit versions, the Application)."""
    if hasattr(revit, "Application") and hasattr(revit, "ActiveUIDocument"):
        return revit.Application, revit
    try:
        from Autodesk.Revit.UI import UIApplication
        return revit, UIApplication(revit)
    except Exception:
        return revit, None


def run_job(job_path, revit):
    folder = os.path.dirname(job_path)
    status_path = os.path.join(folder, exportjob.STATUS_FILE)
    status = exportjob.new_status(_now())
    exportjob.save(status_path, status)
    log_path = os.path.join(folder, exportjob.LOG_FILE)
    if os.path.exists(log_path):
        os.remove(log_path)
    log = Log(path=log_path, echo=None)
    try:
        job = exportjob.load(job_path)
        problems = exportjob.validate(job)
        if problems:
            raise Exception(u"; ".join(problems))
        app, uiapp = _apps(revit)
        log.info(u"Batch Export job '{0}' in Revit {1}: {2} model(s).".format(
            job["name"], to_text(app.VersionNumber), len(job["targets"])))
        settings = job["settings"]
        if not os.path.isdir(settings["out_folder"]):
            os.makedirs(settings["out_folder"])
        rows = exportrunner.run(app, uiapp, job["targets"], settings, log)
        status["exported"] = sum(1 for r in rows if r[4] == u"exported")
        status["problems"] = len(rows) - status["exported"]
    except Exception as ex:
        status["error"] = to_text(ex)
        log.error(u"{0}\n{1}".format(to_text(ex), to_text(traceback.format_exc())))
    status["finished"] = _now()
    exportjob.save(status_path, status)
    return status
