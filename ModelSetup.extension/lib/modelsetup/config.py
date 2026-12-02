# -*- coding: utf-8 -*-
"""Model Setup settings. Change values here, not in the scripts."""
import os

# Comment on the sync with central after shared parameters are added.
SYNC_COMMENT = "Model Setup: shared parameters added"

# The last setup used on this PC, so it can be run again on other models.
LAST_SETUP_FILE = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                               "FirmScripts", "shared_params_last_setup.json")

# Report of the last run (overwritten each run). The output panel was blank at work,
# so every result line also goes here and the run ends with a popup that opens it.
REPORT_FILE = os.path.join(os.path.dirname(LAST_SETUP_FILE), "shared_params_report.txt")

# Report for the separate tool that moves existing shared parameters between groups.
GROUP_REPORT_FILE = os.path.join(os.path.dirname(LAST_SETUP_FILE),
                                "shared_param_groups_report.txt")

# Project Info button: sync comment and report of the last write.
PROJECT_INFO_SYNC_COMMENT = "Model Setup: Project Information updated"
PROJECT_INFO_REPORT_FILE = os.path.join(os.path.dirname(LAST_SETUP_FILE),
                                        "project_info_report.txt")
