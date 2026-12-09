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

# COBie Data button (COBie/PLAN.md, D88). Parameter names are to confirm in Revit
# against the COBie Extension's shared parameter file and the VA SEPS data.
COBIE_SYNC_COMMENT = "Model Setup: COBie data"
COBIE_REPORT_FILE = os.path.join(os.path.dirname(LAST_SETUP_FILE), "cobie_data_report.txt")
# Path of the crosswalk CSV used last on this PC (offered first next time).
COBIE_LAST_CROSSWALK_FILE = os.path.join(os.path.dirname(LAST_SETUP_FILE),
                                         "cobie_last_crosswalk.txt")
# Where the codes are read from (to confirm).
COBIE_ROOM_CODE_PARAM = u"Room Code"   # SEPS room code on Rooms
COBIE_JSN_PARAM = u"JSN"               # JSN on the component, or else on its type
# Which value is copied to components as the room GUID: a parameter on the architectural
# room (e.g. the SEPS room GUID), or "" for Revit's UniqueId of the room (to confirm).
COBIE_ROOM_GUID_SOURCE_PARAM = u""
# Room lookup through the architectural link stays OFF until a TESTING.md entry confirms
# links load when the runner opens a model and the point-in-room test finds rooms.
COBIE_ROOM_LOOKUP = False
# Rooms are extended (like dRofus) so elements just outside them still find them:
# up (above the ceiling / room upper limit, into the plenum), down (below the floor
# line) and out past the boundary (inside walls). Feet; to tune in Revit. A match that
# needed an extension is written and also listed in the exceptions CSV to check.
# Floors stop up/down growth where rooms are stacked (roomzone.limits). Out is 2 in:
# under half of a 6 in wall, so rooms on either side never overlap.
COBIE_ROOM_EXTEND_TOP_FT = 4.0
COBIE_ROOM_EXTEND_BOTTOM_FT = 1.0
COBIE_ROOM_EXTEND_SIDE_FT = 2.0 / 12
# Categories read as COBie components. Names Revit doesn't have (older versions) are skipped.
COBIE_COMPONENT_CATEGORIES = [
    "OST_MechanicalEquipment", "OST_PlumbingFixtures", "OST_PlumbingEquipment",
    "OST_ElectricalEquipment", "OST_ElectricalFixtures", "OST_LightingFixtures",
    "OST_SpecialityEquipment", "OST_MedicalEquipment", "OST_FoodServiceEquipment",
    "OST_FireAlarmDevices", "OST_CommunicationDevices", "OST_DataDevices",
    "OST_NurseCallDevices", "OST_SecurityDevices", "OST_TelephoneDevices",
    "OST_Sprinklers", "OST_DuctTerminal", "OST_MechanicalControlDevices",
]
