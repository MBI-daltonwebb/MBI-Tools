# -*- coding: utf-8 -*-
"""Runs when pyRevit loads (or reloads) this extension: records which published copy was
loaded, so About / Update can tell whether a newer one is on the share (D100).
Never stops pyRevit from loading: any problem here is ignored."""
try:
    import os
    import sys

    _root = os.path.dirname(os.path.abspath(__file__))
    _lib = os.path.join(_root, "lib")
    if _lib not in sys.path:
        sys.path.append(_lib)
    from pyrevit.coreutils import envvars
    from firmtools import version as _version

    envvars.set_pyrevit_env_var(_version.ENV_LOADED, _version.stamp(_version.read(_root)) or u"dev")
except Exception:
    pass
