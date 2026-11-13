# -*- coding: utf-8 -*-
"""Bring in Forma Deploy's lib (cloud paths, job files, APS calls) instead of
copying it. Both extensions live side by side in the repo, so if pyRevit
hasn't put formadeploy on the path, add ../../FormaDeploy.extension/lib.
"""
import os
import sys

try:
    import formadeploy  # noqa: F401
except ImportError:
    _here = os.path.dirname(os.path.abspath(__file__))
    _lib = os.path.normpath(os.path.join(_here, "..", "..", "..",
                                         "FormaDeploy.extension", "lib"))
    if _lib not in sys.path:
        sys.path.append(_lib)
    import formadeploy  # noqa: F401
