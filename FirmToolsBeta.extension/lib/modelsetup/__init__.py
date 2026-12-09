# -*- coding: utf-8 -*-
"""Model Setup: put firm standards into models (local or Forma cloud).

Shared parameters: pick them from the shared parameter file, choose categories,
instance/type and group, save that as a reusable setup, add it to models.

Pure-Python modules (no Revit API, unit-tested): spfile, spsetup, spplan, config.
Revit modules: params, runner. Target picking is Model Audit's (modelaudit.picker),
cloud paths and opening/syncing are Forma Deploy's; both come in through shared.
"""
