# -*- coding: utf-8 -*-
"""Plain run log: timestamped lines in a file, optionally echoed to the UI."""
import datetime
import io
import os
import re


def user_downloads_folder():
    """Return the current user's Downloads folder."""
    return os.path.join(os.path.expanduser("~"), "Downloads")


def deployment_paths(folder, project_name, now=None, tool="forma_deploy"):
    """Return unique, timestamped job and log paths for a deployment.
    tool goes in the file names (Deploy to Folder passes "folder_deploy")."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", (project_name or "").strip())
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"_+", "_", name).strip(" .")[:80].rstrip(" .")
    if not name or not name.strip("_"):
        raise ValueError("Enter a project name for the deployment files.")
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%d_%H%M%S_%f")
    prefix = "{0}_{1}_{2}".format(name, tool, stamp)
    suffix = 1
    while True:
        stem = prefix if suffix == 1 else "{0}_{1}".format(prefix, suffix)
        job_path = os.path.join(folder, stem + "_job.json")
        log_path = os.path.join(folder, stem + "_log.txt")
        if not os.path.exists(job_path) and not os.path.exists(log_path):
            return job_path, log_path
        suffix += 1


class Log(object):
    def __init__(self, path=None, echo=None):
        self.path = path
        self.echo = echo
        self.errors = 0
        self.warnings = 0

    def _write(self, level, msg):
        line = u"{0} [{1}] {2}".format(
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), level, msg)
        if self.path:
            with io.open(self.path, "a", encoding="utf-8") as f:
                f.write(line + u"\n")
        if self.echo:
            prefix = {"WARN": "**Warning:** ", "ERROR": "**Error:** "}.get(level, "")
            self.echo(prefix + msg)

    def info(self, msg):
        self._write("INFO", msg)

    def warn(self, msg):
        self.warnings += 1
        self._write("WARN", msg)

    def error(self, msg):
        self.errors += 1
        self._write("ERROR", msg)
