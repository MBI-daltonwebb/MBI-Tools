# -*- coding: utf-8 -*-
"""Bring in Forma Deploy's lib (opening, syncing, cloud paths) and Model Audit's
(picking models: local folder, Forma folder, job file, linked models) instead of
copying them. All extensions live side by side in the repo, so if pyRevit hasn't
put them on the path, add ../../<Extension>.extension/lib.
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
for _ext in ("FormaDeploy.extension", "ModelAudit.extension"):
    _lib = os.path.normpath(os.path.join(_here, "..", "..", "..", _ext, "lib"))
    if os.path.isdir(_lib) and _lib not in sys.path:
        sys.path.append(_lib)

import formadeploy  # noqa: F401,E402
import modelaudit  # noqa: F401,E402
