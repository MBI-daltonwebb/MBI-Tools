# -*- coding: utf-8 -*-
"""pyRevit dialogs shared by the Model Setup buttons. UI only."""
from pyrevit import forms, script

from . import runner


def ask_open_unknown(app, targets, check_only, say=None):
    """Whether to open cloud models whose name doesn't give their Revit version.

    Adding could upgrade an older model when it syncs, so the user picks (skip is
    the safe choice). Check only saves nothing, so they're opened without asking.
    Exits the script if the window is closed."""
    unknown = runner.unknown_versions(targets)
    if not unknown or check_only:
        return True
    skip = u"Skip them (safe)"
    open_ = u"Open them anyway: I know they're Revit {0} models".format(app.VersionNumber)
    shown = u"\n".join(t["label"] for t in unknown[:15])
    if len(unknown) > 15:
        shown += u"\n... and {0} more".format(len(unknown) - 15)
    answer = forms.CommandSwitchWindow.show(
        [skip, open_],
        message=u"{0} cloud model(s) don't give their Revit version in their name:\n{1}\n\n"
                u"An older model would be upgraded when it syncs.".format(len(unknown), shown),
                title="Firm Tools")
    if not answer:
        script.exit()
    if say:
        say(u"Cloud models with no version in their name: {0} ({1}).".format(
            u"opened" if answer == open_ else u"skipped", len(unknown)))
    return answer == open_
