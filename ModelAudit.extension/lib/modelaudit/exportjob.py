# -*- coding: utf-8 -*-
"""Batch Export overnight jobs (step 2, D83). Pure Python: the job file, the files that
start it, the Windows Task Scheduler task, and the last-run status.

A job is a folder (one per job, under jobs_root()) holding:
  job.json          {"version", "name", "revit": "2023", "settings": exportplan settings,
                     "targets": [sources targets], "schedule": {"kind", "time", "day"}}
  run_export.py     the launcher `pyrevit run` executes in a new Revit (paths written in)
  run_export.bat    what Task Scheduler starts: pyrevit run <launcher> --revit=<year> --purge
  task.xml          the Task Scheduler task (imported with schtasks /Create /XML)
  last_run.json     the last run's result (written by exportjobrun)
  last_run_log.txt  the last run's log; last_run_cli.txt is pyRevit's own output
"""
import datetime
import io
import json
import os
import re

from . import exportplan
from .csvio import to_text

VERSION = 1
JOB_FILE = u"job.json"
LAUNCHER_FILE = u"run_export.py"
BATCH_FILE = u"run_export.bat"
TASK_XML_FILE = u"task.xml"
STATUS_FILE = u"last_run.json"
LOG_FILE = u"last_run_log.txt"
CLI_LOG_FILE = u"last_run_cli.txt"
CRASH_FILE = u"last_run_crash.txt"
TASK_PREFIX = u"Firm Scripts - Batch Export - "
JOBS_FOLDER_NAME = u"Batch Export jobs"

ONCE, DAILY, WEEKLY = u"once", u"daily", u"weekly"
KINDS = (ONCE, DAILY, WEEKLY)
DAYS = (u"Monday", u"Tuesday", u"Wednesday", u"Thursday", u"Friday", u"Saturday", u"Sunday")
DEFAULT_TIME = u"22:00"
TIME_LIMIT_HOURS = 12

_TIME = re.compile(r"^\s*(\d{1,2})(?::(\d{2}))?\s*$")


# --- The job ---------------------------------------------------------------------------
def clean_name(name):
    return exportplan.clean_filename(name)


def new_job(name, settings, targets, revit, schedule):
    return {"version": VERSION, "name": clean_name(name), "revit": to_text(revit),
            "settings": settings, "targets": list(targets), "schedule": schedule}


def new_schedule(kind=ONCE, time=DEFAULT_TIME, day=u""):
    return {"kind": kind, "time": time, "day": day}


def parse_time(text):
    """'22:00', '9:30', '7' -> (hour, minute) on a 24-hour clock, or None."""
    m = _TIME.match(to_text(text or u""))
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    if h > 23 or mi > 59:
        return None
    return h, mi


def target_problem(t):
    if t.get("kind") == "cloud":
        c = t.get("cloud") or {}
        return None if c.get("project_guid") and c.get("model_guid") else \
            u"{0}: no Forma ids".format(t.get("label"))
    if t.get("kind") == "local":
        return None if t.get("path") else u"{0}: never saved (no file to open)".format(
            t.get("label"))
    return u"{0}: unknown kind of model".format(t.get("label"))


def validate(job):
    problems = []
    if job.get("version") != VERSION:
        problems.append(u"Unknown job version: {0}".format(job.get("version")))
    if not job.get("name"):
        problems.append(u"The job has no name.")
    if not re.match(r"^\d{4}$", to_text(job.get("revit") or u"")):
        problems.append(u"Unknown Revit version: {0}".format(job.get("revit")))
    problems.extend(exportplan.validate(job.get("settings") or {}))
    targets = job.get("targets") or []
    if not targets:
        problems.append(u"No models picked.")
    problems.extend(p for p in (target_problem(t) for t in targets) if p)
    s = job.get("schedule") or {}
    if s.get("kind") not in KINDS:
        problems.append(u"Unknown schedule: {0}".format(s.get("kind")))
    if parse_time(s.get("time")) is None:
        problems.append(u"Time '{0}' isn't hh:mm (24-hour).".format(s.get("time")))
    if s.get("kind") == WEEKLY and s.get("day") not in DAYS:
        problems.append(u"Pick a day of the week.")
    return problems


def save(path, data):
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(to_text(json.dumps(data, indent=2, ensure_ascii=False)))


def load(path):
    with io.open(path, "r", encoding="utf-8-sig") as f:
        return json.loads(f.read())


def schedule_text(schedule):
    s = schedule or {}
    t = s.get("time") or u"?"
    if s.get("kind") == DAILY:
        return u"every night at {0}".format(t)
    if s.get("kind") == WEEKLY:
        return u"every {0} at {1}".format(s.get("day") or u"?", t)
    return u"once, at {0}".format(t)


def summary_lines(job):
    return ([u"Job: {0}".format(job.get("name")),
             u"When: {0}, in Revit {1}".format(schedule_text(job.get("schedule")),
                                               job.get("revit")),
             u"Models: {0}".format(len(job.get("targets") or []))] +
            exportplan.summary_lines(job.get("settings") or {}))


# --- Where jobs live -------------------------------------------------------------------
def jobs_root(env, override=u""):
    """override (config) wins; else %LOCALAPPDATA%\\FirmScripts\\Batch Export jobs."""
    if override:
        return override
    base = env.get("LOCALAPPDATA") or os.path.join(env.get("USERPROFILE") or u"~",
                                                   u"AppData", u"Local")
    return os.path.join(base, u"FirmScripts", JOBS_FOLDER_NAME)


def task_name(job_name):
    return TASK_PREFIX + clean_name(job_name)


# --- When ------------------------------------------------------------------------------
def next_start(schedule, now):
    """The first run after now (a datetime, to the minute)."""
    h, m = parse_time(schedule.get("time")) or (22, 0)
    start = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if schedule.get("kind") == WEEKLY:
        ahead = (DAYS.index(schedule.get("day")) - now.weekday()) % 7
        start += datetime.timedelta(days=ahead)
        if start <= now:
            start += datetime.timedelta(days=7)
    elif start <= now:
        start += datetime.timedelta(days=1)
    return start


# --- The files that start it -----------------------------------------------------------
def _py_text(s):
    """A Python string literal that reads the same in IronPython 2.7 and CPython 3."""
    return u"u" + to_text(json.dumps(to_text(s)))


def launcher_text(job_path, lib_paths):
    paths = u",\n         ".join(_py_text(p) for p in lib_paths)
    return u"""# -*- coding: utf-8 -*-
# Batch Export overnight launcher, written by the Batch Export button (D83).
# Task Scheduler runs run_export.bat, which runs:  pyrevit run <this file> --revit=<year>
import io
import os
import sys
import traceback

JOB = {job}
for _p in [{paths}]:
    if _p not in sys.path:
        sys.path.insert(0, _p)
try:
    import clr
    clr.AddReference("RevitAPI")
    clr.AddReference("RevitAPIUI")
except Exception:
    pass
try:
    from modelaudit import exportjobrun
    exportjobrun.run_job(JOB, __revit__)  # noqa: F821  (pyRevit provides __revit__)
except Exception:
    with io.open(os.path.join(os.path.dirname(JOB), {crash}), "w", encoding="utf-8") as _f:
        _f.write(u"" + traceback.format_exc())
""".format(job=_py_text(job_path), paths=paths, crash=_py_text(CRASH_FILE))


def batch_text(cli, launcher, revit, cli_log):
    """cli: full path to pyrevit.exe, or "" to rely on PATH."""
    return (u"@echo off\r\n"
            u"rem Batch Export overnight job, written by the Batch Export button (D83).\r\n"
            u"chcp 65001 >nul\r\n"
            u"\"{cli}\" run \"{launcher}\" --revit={revit} --purge > \"{log}\" 2>&1\r\n").format(
        cli=cli or u"pyrevit", launcher=launcher, revit=revit, log=cli_log)


def cli_candidates(env, pyrevit_home=u""):
    """Where pyrevit.exe usually is: the running pyRevit's bin, then PATH, then the
    usual install folders."""
    out = []
    if pyrevit_home:
        out.append(os.path.join(pyrevit_home, u"bin", u"pyrevit.exe"))
    for d in (env.get("PATH") or u"").split(u";"):
        if d.strip():
            out.append(os.path.join(d.strip().strip(u'"'), u"pyrevit.exe"))
    for base in (env.get("APPDATA"), env.get("ProgramFiles"), env.get("PROGRAMFILES")):
        if base:
            out.append(os.path.join(base, u"pyRevit-Master", u"bin", u"pyrevit.exe"))
            out.append(os.path.join(base, u"pyRevit CLI", u"pyrevit.exe"))
    seen, unique = set(), []
    for p in out:
        if p.lower() not in seen:
            seen.add(p.lower())
            unique.append(p)
    return unique


def find_cli(candidates, exists):
    for p in candidates:
        if exists(p):
            return p
    return u""


# --- Task Scheduler --------------------------------------------------------------------
def _xml(s):
    return (to_text(s).replace(u"&", u"&amp;").replace(u"<", u"&lt;").replace(u">", u"&gt;")
            .replace(u'"', u"&quot;"))


def task_xml(job, command, now, user=u""):
    """Task Scheduler XML: runs only while `user` is logged on (Revit and the Autodesk
    sign-in need the desktop), wakes the PC, doesn't start late if the PC was off."""
    s = job["schedule"]
    start = next_start(s, now).strftime("%Y-%m-%dT%H:%M:%S")
    if s["kind"] == DAILY:
        trigger = (u"<CalendarTrigger><StartBoundary>{0}</StartBoundary><Enabled>true</Enabled>"
                   u"<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>"
                   u"</CalendarTrigger>").format(start)
    elif s["kind"] == WEEKLY:
        trigger = (u"<CalendarTrigger><StartBoundary>{0}</StartBoundary><Enabled>true</Enabled>"
                   u"<ScheduleByWeek><DaysOfWeek><{1} /></DaysOfWeek>"
                   u"<WeeksInterval>1</WeeksInterval></ScheduleByWeek>"
                   u"</CalendarTrigger>").format(start, s["day"])
    else:
        trigger = (u"<TimeTrigger><StartBoundary>{0}</StartBoundary><Enabled>true</Enabled>"
                   u"</TimeTrigger>").format(start)
    user_id = u"<UserId>{0}</UserId>".format(_xml(user)) if user else u""
    return u"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{desc}</Description>
  </RegistrationInfo>
  <Triggers>
    {trigger}
  </Triggers>
  <Principals>
    <Principal id="Author">
      {user_id}<LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>false</StartWhenAvailable>
    <WakeToRun>true</WakeToRun>
    <ExecutionTimeLimit>PT{hours}H</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{command}</Command>
    </Exec>
  </Actions>
</Task>
""".format(desc=_xml(u"Batch Export '{0}' ({1}), set up with the Batch Export button.".format(
        job["name"], schedule_text(s))), trigger=trigger, user_id=user_id,
        hours=TIME_LIMIT_HOURS, command=_xml(command))


def quote_args(args):
    """One command line for schtasks.exe; arguments with spaces are quoted."""
    out = []
    for a in args:
        a = to_text(a)
        out.append(u'"{0}"'.format(a) if (u" " in a or not a) else a)
    return u" ".join(out)


def create_args(name, xml_path):
    return [u"/Create", u"/TN", name, u"/XML", xml_path, u"/F"]


def parse_query_csv(text):
    """schtasks /Query /TN <name> /FO CSV /NH -> (next run, status), or ("", "")."""
    import csv
    for line in to_text(text).splitlines():
        if not line.strip():
            continue
        try:
            row = next(csv.reader([line]))
        except Exception:
            continue
        if len(row) >= 3:
            return row[1], row[2]
    return u"", u""


# --- Last run --------------------------------------------------------------------------
def new_status(started):
    return {"started": started, "finished": u"", "exported": 0, "problems": 0, "error": u""}


def status_line(status):
    if not status:
        return u"not run yet"
    if status.get("error"):
        return u"{0}: failed: {1}".format(status.get("started"), status.get("error"))
    if not status.get("finished"):
        return u"{0}: started, didn't finish (Revit closed or still running?)".format(
            status.get("started"))
    return u"{0}: {1} file(s) exported, {2} problem(s)".format(
        status.get("started"), status.get("exported"), status.get("problems"))
