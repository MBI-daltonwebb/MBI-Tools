# -*- coding: utf-8 -*-
"""Make sure formadeploy can be imported. All packages share one lib folder in
FirmToolsBeta.extension (D99), which pyRevit puts on the path; the fallback adds
that folder for scripts run some other way (e.g. pyrevit run).
"""
import os
import sys

try:
    import formadeploy  # noqa: F401
except ImportError:
    _lib = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _lib not in sys.path:
        sys.path.append(_lib)
    import formadeploy  # noqa: F401
