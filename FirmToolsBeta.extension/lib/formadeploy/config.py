# -*- coding: utf-8 -*-
"""Firm-wide settings for Forma Deploy. Change values here, not in the scripts."""
import os

# --- Forma / ACC -----------------------------------------------------------
# Hub (account) ID. The "b." prefix is optional. TODO: set the real value.
HUB_ID = "b.f13b4bac-21c9-4e85-af79-56eaae91e9b6"

# Cloud region of the hub: "US" or "EMEA".
REGION = "US"

# --- Naming ----------------------------------------------------------------
# New cloud model names. {year} is always the running Revit version.
NAME_TEMPLATE = "PN{pn}_{name}_{year}_{disc}"
# Used when a model has a building code (multi-building projects).
NAME_TEMPLATE_BUILDING = "PN{pn}_{name}_{bldg}_{year}_{disc}"
# Building names are entered per job (e.g. LIBRARY, GYM, NORTH-TOWER). Only
# those exact names are treated as buildings when reading file names.
# Letters, digits and hyphens only; no underscores (they separate the parts).
BUILDING_MAX_LENGTH = 20

# Discipline codes. The last one of these in a file name is the matching key.
DISCIPLINES = ("ARCH", "ELECT", "INT", "MECH", "PLUM", "STRU", "FIRE", "TELE", "SITE",
               "GEN", "MP", "ET")

# Combined models satisfy both component disciplines for matching and duplicate
# checks, while remaining one model with their combined code/workset.
DISCIPLINE_COMPONENTS = {"MP": ("MECH", "PLUM"), "ET": ("ELECT", "TELE")}

# Other spellings found in old file names, mapped to a code above.
DISCIPLINE_ALIASES = {
    "ARCHITECTURAL": "ARCH",
    "ELEC": "ELECT",
    "ELECTRICAL": "ELECT",
    "FP": "FIRE",
    "INTR": "INT",
    "INTERIORS": "INT",
    "MECHANICAL": "MECH",
    "PLUM": "PLUM",
    "PLUMB": "PLUM",
    "PLUMBING": "PLUM",
    "STRUC": "STRU",
    "STRUCTURAL": "STRU",
    "FIRE PROTECTION": "FIRE",
    "TELECOM": "TELE",
    # One-letter codes on some older models (e.g. PN123456_SANDBOX_2024_A).
    # Only read when the letter sits right after the year, never in template names.
    "A": "ARCH",
    "E": "ELECT",
    "I": "INT",
    "M": "MECH",
    "P": "PLUM",
    "S": "STRU",
    "F": "FIRE",
    "G": "GEN",
    "T": "TELE",
}

# --- Worksets (Deploy / Link Models) --------------------------------------
# Preferred link worksets used by all models. A model doesn't get the link
# workset for its own discipline. Other, nonstandard codes keep the old fallback.
LEVELS_GRIDS_WORKSET = "Shared Levels and Grids"
LINK_WORKSET_PREFIX = "LINK_"
PREFERRED_LINK_WORKSETS = (
    ("ARCH", "Link_Architecture"),
    ("ELECT", "Link_Electrical"),
    ("FIRE", "Link_Fire"),
    ("GEN", "Link_General"),
    ("INT", "Link_Interiors"),
    ("MECH", "Link_Mechanical"),
    ("PLUM", "Link_Plumbing"),
    ("STRU", "Link_Structural"),
    ("TELE", "Link_Telecom"),
)
PREFERRED_LINK_WORKSET_BY_DISC = dict(PREFERRED_LINK_WORKSETS)
LINK_WORKSET_ALIASES = {"MP": "Link_Mechanical"}

# --- Upload behaviour ------------------------------------------------------
# Turn on cloud worksharing for models that aren't workshared yet.
ENABLE_CLOUD_WORKSHARING = True

# Whether SaveAsCloudModel wants ".rvt" on the name. Check on the first
# SANDBOX run and flip this if the cloud name comes out wrong.
CLOUD_NAME_WITH_EXTENSION = False

SYNC_COMMENT = "Forma Deploy: initial cloud setup"
TRANSLATION_SYNC_COMMENT = "Translation Copy: copied and relinked"

# --- Files -----------------------------------------------------------------
# Written into the source folder; lets a run be resumed.
# Legacy name for deployment jobs created before project-named files moved to Downloads.
JOB_FILENAME = "_forma_deploy_job.json"
LOG_FILENAME = "_forma_deploy_log.txt"

# Optional APS app credentials, needed only for the "folder path" option:
# {"client_id": "...", "client_secret": "..."}
APS_CREDENTIALS_FILE = os.path.join(
    os.environ.get("APPDATA", ""), "FormaDeploy", "aps_credentials.json")
