# -*- coding: utf-8 -*-
"""Which copy of Firm Tools Beta this Revit is running, whether a newer one was published,
and a Reload that picks it up (D100). Reload is only needed for ribbon changes (new, moved or
renamed buttons, icons, tooltips); code fixes are used on the next click without it."""
__title__ = "About /\nUpdate"
__author__ = "Digital Delivery"

import os

from pyrevit import forms

from firmtools import publish, version

RELOAD = "Reload now"
LATER = "Not now"
OK = "OK"
RELOAD_ANYWAY = "Reload anyway"


def _loaded_stamp():
    try:
        from pyrevit.coreutils import envvars
        value = envvars.get_pyrevit_env_var(version.ENV_LOADED)
    except Exception:
        return u""
    return u"" if (not value or value == u"dev") else value


def _reload():
    try:
        from pyrevit.loader import sessionmgr
        sessionmgr.reload_pyrevit()
    except Exception as ex:
        forms.alert(u"Couldn't reload from here ({0}).\n\nUse the pyRevit tab > Reload instead."
                    .format(ex), title="Firm Tools Beta")


def _files(top):
    out = []
    for dirpath, dirnames, filenames in os.walk(top):
        for name in filenames:
            out.append(os.path.relpath(os.path.join(dirpath, name), top))
    return out


root = version.extension_root(__file__) or os.path.dirname(os.path.abspath(__file__))
info = version.read(root)
code, message = version.status(_loaded_stamp(), info)
try:
    path_warning = publish.path_problem(root, _files(root))
except Exception:
    path_warning = None

lines = [message] + version.details(info)
if path_warning:
    lines += [u"", path_warning, u"Missing buttons (often every small stacked one) are the sign."]
lines += [u"", u"Loaded from:", root, u"",
          u"Reload is only needed when buttons are added, moved or renamed. "
          u"It takes a few seconds and closes any open pyRevit windows."]
text = u"\n".join(lines)

# Warning icon only when something needs doing (a newer copy, or unknown which is loaded).
if code in (version.CURRENT, version.DEV) and not path_warning:
    choice = forms.alert(text, title="Firm Tools Beta", options=[OK, RELOAD_ANYWAY], warn_icon=False)
    if choice == RELOAD_ANYWAY:
        _reload()
else:
    choice = forms.alert(text, title="Firm Tools Beta", options=[RELOAD, LATER])
    if choice == RELOAD:
        _reload()
