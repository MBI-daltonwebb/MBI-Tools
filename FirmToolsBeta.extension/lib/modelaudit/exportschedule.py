# -*- coding: utf-8 -*-
"""Batch Export overnight jobs: write a job folder and register it with Windows Task
Scheduler (schtasks.exe), list jobs, run one now, remove one (D83). Uses .NET for the
process; no Revit API, no UI."""
import datetime
import io
import os
import shutil

from . import config, exportjob, shared  # noqa: F401
from .csvio import to_text


def _env():
    return dict((k, to_text(v)) for k, v in os.environ.items())


def jobs_root():
    return exportjob.jobs_root(_env(), getattr(config, "EXPORT_JOBS_FOLDER", u""))


def _schtasks(args):
    """(exit code, output text)."""
    from System.Diagnostics import Process, ProcessStartInfo
    psi = ProcessStartInfo(u"schtasks.exe", exportjob.quote_args(args))
    psi.UseShellExecute = False
    psi.CreateNoWindow = True
    psi.RedirectStandardOutput = True
    psi.RedirectStandardError = True
    p = Process.Start(psi)
    out = p.StandardOutput.ReadToEnd()
    err = p.StandardError.ReadToEnd()
    p.WaitForExit()
    return p.ExitCode, to_text(out) + to_text(err)


def find_cli():
    home = u""
    try:
        from pyrevit import HOME_DIR
        home = to_text(HOME_DIR)
    except Exception:
        pass
    return exportjob.find_cli(exportjob.cli_candidates(_env(), home), os.path.isfile)


def lib_paths():
    """The extension's lib folder (holds modelaudit and formadeploy, D99), so the launcher can import them."""
    import formadeploy
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fd = os.path.dirname(os.path.dirname(os.path.abspath(formadeploy.__file__)))
    return [here] if os.path.normcase(here) == os.path.normcase(fd) else [here, fd]


def _user():
    env = _env()
    if env.get("USERNAME"):
        return (env["USERDOMAIN"] + u"\\" if env.get("USERDOMAIN") else u"") + env["USERNAME"]
    return u""


def schedule(job):
    """Write the job folder and create (or replace) its task.
    Returns (folder, task name, cli path or "" if pyrevit.exe wasn't found).
    Raises with schtasks' message if the task couldn't be created."""
    folder = os.path.join(jobs_root(), job["name"])
    if not os.path.isdir(folder):
        os.makedirs(folder)
    job_path = os.path.join(folder, exportjob.JOB_FILE)
    launcher = os.path.join(folder, exportjob.LAUNCHER_FILE)
    batch = os.path.join(folder, exportjob.BATCH_FILE)
    xml_path = os.path.join(folder, exportjob.TASK_XML_FILE)
    cli = find_cli()
    exportjob.save(job_path, job)
    with io.open(launcher, "w", encoding="utf-8") as f:
        f.write(exportjob.launcher_text(job_path, lib_paths()))
    with io.open(batch, "w", encoding="utf-8", newline=u"") as f:
        f.write(exportjob.batch_text(cli, launcher, job["revit"],
                                     os.path.join(folder, exportjob.CLI_LOG_FILE)))
    with io.open(xml_path, "w", encoding="utf-16") as f:
        f.write(exportjob.task_xml(job, batch, datetime.datetime.now(), _user()))
    name = exportjob.task_name(job["name"])
    code, out = _schtasks(exportjob.create_args(name, xml_path))
    if code != 0:
        raise Exception(u"Task Scheduler said: {0}".format(out.strip()))
    return folder, name, cli


def list_jobs():
    """[{"folder", "job", "status", "next_run", "task_status"}], by name."""
    root = jobs_root()
    out = []
    if not os.path.isdir(root):
        return out
    for name in sorted(os.listdir(root), key=lambda n: n.lower()):
        folder = os.path.join(root, name)
        job_path = os.path.join(folder, exportjob.JOB_FILE)
        if not os.path.isfile(job_path):
            continue
        try:
            job = exportjob.load(job_path)
        except Exception:
            continue
        status = None
        status_path = os.path.join(folder, exportjob.STATUS_FILE)
        if os.path.isfile(status_path):
            try:
                status = exportjob.load(status_path)
            except Exception:
                pass
        next_run, task_status = task_info(job["name"])
        out.append({"folder": folder, "job": job, "status": status, "next_run": next_run,
                    "task_status": task_status})
    return out


def task_info(job_name):
    """(next run, status) as Task Scheduler shows them; ("", "") if there's no task."""
    try:
        code, out = _schtasks([u"/Query", u"/TN", exportjob.task_name(job_name),
                               u"/FO", u"CSV", u"/NH"])
    except Exception:
        return u"", u""
    return exportjob.parse_query_csv(out) if code == 0 else (u"", u"")


def run_now(job_name):
    code, out = _schtasks([u"/Run", u"/TN", exportjob.task_name(job_name)])
    if code != 0:
        raise Exception(u"Task Scheduler said: {0}".format(out.strip()))


def remove(job_name, folder):
    """Delete the task (if there is one) and the job folder. The exported files stay."""
    _schtasks([u"/Delete", u"/TN", exportjob.task_name(job_name), u"/F"])
    if os.path.isdir(folder):
        shutil.rmtree(folder)
