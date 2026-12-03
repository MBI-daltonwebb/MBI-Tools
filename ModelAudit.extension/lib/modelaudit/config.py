# -*- coding: utf-8 -*-
"""Model Audit settings. Change values here, not in the scripts.
Hub, region and the APS credentials file are Forma Deploy's (formadeploy/config.py)."""

# Open models with their user worksets closed. Much faster, and links on
# those worksets don't load. Types, styles, templates and filters aren't on
# user worksets, so they should all still be read. UNVERIFIED: compare the
# counts against an all-worksets run (see TESTING.md); set False if they differ.
CLOSE_WORKSETS = True

# Dismiss Revit dialogs that pop up while a model opens, so a batch run
# doesn't stall. Safe because the audit never saves.
DISMISS_DIALOGS = True

# --- Links & Coordinates ---------------------------------------------------------
# Open models with their user worksets closed for the link check too, so their links
# don't load (much faster; links read as "InClosedWorkset"). The link types and
# placed copies should still be readable. UNVERIFIED: if the check reports "no copies"
# for links that are placed, set this False (links then load, which is slow).
LINK_CHECK_CLOSE_WORKSETS = True

# The firm's standard link type: Link Models and Deploy add links as Overlay.
# Links of the other type are reported. "" turns the check off.
LINK_ATTACHMENT = "Overlay"

# --- Warnings --------------------------------------------------------------------
# Open models with their user worksets closed for the Warnings button (faster).
# UNVERIFIED: Revit may only list warnings for elements it has loaded. If the counts are
# lower than Manage > Warnings shows in the model, set this False.
WARNINGS_CLOSE_WORKSETS = True

# --- Batch Export ----------------------------------------------------------------
# Exports need every workset open: elements on closed worksets don't print or export.
# Models are still opened detached (workshared) and never saved.
EXPORT_CLOSE_WORKSETS = False
# Overnight jobs (D74): each job is a folder here. Empty = %LOCALAPPDATA%\FirmScripts\Batch Export jobs.
EXPORT_JOBS_FOLDER = ""
