# -*- coding: utf-8 -*-
"""pyRevit UI helpers for the Model Audit buttons."""
import os

from . import shared  # noqa: F401
from formadeploy import ui as fd_ui


def unique_labels(labels):
    """Make repeated labels unique: 'A', 'A (2)', ..."""
    seen, out = {}, []
    for label in labels:
        n = seen.get(label.lower(), 0) + 1
        seen[label.lower()] = n
        out.append(label if n == 1 else u"{0} ({1})".format(label, n))
    return out


def pick_targets(targets, title, checked=True, button="Audit these"):
    """Checklist of targets (ticked boxes only, see formadeploy.ui). None if closed."""
    labels = unique_labels([t["label"] for t in targets])
    by_label = dict(zip(labels, targets))
    picked = fd_ui.pick_checked(labels, checked, title, button)
    if picked is None:
        return None
    return [by_label[l] for l in picked]


def pick_options(options, defaults, title):
    """Checklist of yes/no settings -> {option: bool}, or None if closed."""
    picked = fd_ui.pick_checked(options, defaults, title, "OK")
    if picked is None:
        return None
    return dict((o, o in picked) for o in options)


def open_file(path):
    """Open a file with its default app (the browser for dashboard.html)."""
    try:
        os.startfile(path)
        return
    except Exception:
        pass
    from System.Diagnostics import Process, ProcessStartInfo
    info = ProcessStartInfo(path)
    info.UseShellExecute = True
    Process.Start(info)
