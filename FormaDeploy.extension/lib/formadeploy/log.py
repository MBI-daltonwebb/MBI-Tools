# -*- coding: utf-8 -*-
"""Plain run log: timestamped lines in a file, optionally echoed to the UI."""
import datetime
import io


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
