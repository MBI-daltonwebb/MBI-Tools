# -*- coding: utf-8 -*-
"""Model Review (all-in-one): Standards Audit, Links and Coordinates and Warnings in one
pass, each model opened once. Lab tool (D102): it reuses FirmToolsBeta's lib/.

pyRevit puts every loaded extension's lib/ on the path. For anything else (tests, pyrevit
run) the FirmToolsBeta lib next to this extension is added here.
"""
import os
import sys

try:
    import modelaudit  # noqa: F401
except ImportError:
    _repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))))
    _lib = os.path.join(_repo, "FirmToolsBeta.extension", "lib")
    if _lib not in sys.path:
        sys.path.append(_lib)
    import modelaudit  # noqa: F401
