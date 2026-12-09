# -*- coding: utf-8 -*-
"""Ribbon mockup button: does nothing but say which tool it stands for."""
from pyrevit import forms

forms.alert("Mockup only: Linked Model Worksets.\n\nThis button shows where the tool would sit. "
            "The working tool is still on its current tab.", title="Ribbon mockup")
