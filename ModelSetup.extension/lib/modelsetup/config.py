# -*- coding: utf-8 -*-
"""Model Setup settings. Change values here, not in the scripts."""
import os

# Comment on the sync with central after shared parameters are added.
SYNC_COMMENT = "Model Setup: shared parameters added"

# The last setup used on this PC, so it can be run again on other models.
LAST_SETUP_FILE = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                               "FirmScripts", "shared_params_last_setup.json")
