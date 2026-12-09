# -*- coding: utf-8 -*-
"""Model Audit: export a model's standards (styles, types, templates, filters,
families, parameters...) to CSV, then compare models in an HTML dashboard.

Pure-Python modules (no Revit API, unit-tested): inventories, csvio, dashboard,
sources, formafolder. Revit modules: collect, opener, runner.
Shared code from Forma Deploy (cloud paths, job files, APS) comes in through shared.
"""
