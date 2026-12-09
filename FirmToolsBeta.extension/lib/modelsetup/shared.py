# -*- coding: utf-8 -*-
"""Make sure formadeploy (opening, syncing, cloud paths) and modelaudit (picking
models) can be imported. All packages share one lib folder in FirmToolsBeta.extension
(D99), which pyRevit puts on the path; the fallback adds that folder otherwise.
"""
import os
import sys

_lib = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _lib not in sys.path:
    sys.path.append(_lib)

import formadeploy  # noqa: F401,E402
import modelaudit  # noqa: F401,E402
