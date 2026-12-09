# -*- coding: utf-8 -*-
"""The CSV files an audit run writes. One list, used by the exporter and the
dashboard, so the two can't drift apart. Pure Python.

Every inventory CSV starts with Document and SourceFile, then `columns`.
`keys` are the columns that identify a record when models are compared
(e.g. a dimension type is FamilyName + TypeName).
"""

TEXT_TYPE_PARAMS = [
    "Text Font", "Text Size", "Width Factor", "Background", "Bold", "Italic",
    "Underline", "Leader Arrowhead", "Show Border",
]

DIMENSION_TYPE_PARAMS = [
    "Text Font", "Text Size", "Tick Mark", "Witness Line Gap to Element",
    "Witness Line Extension", "Dimension Line Extension", "Centerline Symbol",
    "Alternate Units", "Units Format", "Rounding",
]

ROW_PREFIX = ["Document", "SourceFile"]


class Inventory(object):
    def __init__(self, id_, label, columns, keys):
        self.id = id_
        self.label = label
        self.columns = list(columns)
        self.keys = list(keys)

    @property
    def filename(self):
        return self.id + ".csv"

    @property
    def headers(self):
        return ROW_PREFIX + self.columns


INVENTORIES = [
    Inventory("dimension_types", "Dimension Types",
              ["FamilyName", "TypeName", "StyleType"] + DIMENSION_TYPE_PARAMS,
              ["FamilyName", "TypeName"]),
    Inventory("families", "Families",
              ["FamilyName", "Category", "TypeCount", "IsInPlace"],
              ["FamilyName", "Category"]),
    Inventory("family_types", "Family Types",
              ["FamilyName", "TypeName", "Category"],
              ["FamilyName", "TypeName", "Category"]),
    Inventory("fill_patterns", "Fill Patterns",
              ["FillPatternName", "Target", "IsSolidFill", "PatternGridCount",
               "PatternGridGeometry"],
              ["FillPatternName", "Target"]),
    Inventory("line_patterns", "Line Patterns",
              ["LinePatternName", "Segments"],
              ["LinePatternName"]),
    Inventory("line_styles", "Line Styles",
              ["LineStyleName", "ColorRGB", "ProjectionWeight", "ProjectionPattern",
               "CutWeight", "CutPattern"],
              ["LineStyleName"]),
    Inventory("materials", "Materials",
              ["MaterialName", "MaterialClass", "SurfaceForegroundPattern",
               "SurfaceForegroundColorRGB", "CutForegroundPattern", "CutForegroundColorRGB",
               "Transparency"],
              ["MaterialName"]),
    Inventory("object_styles", "Object Styles",
              ["ParentPath", "CategoryName", "CategoryType", "ColorRGB", "ProjectionWeight",
               "ProjectionPattern", "CutWeight", "CutPattern", "Material"],
              ["ParentPath", "CategoryName"]),
    Inventory("project_parameters", "Project Parameters",
              ["ParameterName", "BindingType", "Categories", "SharedGUID", "Visible"],
              ["ParameterName"]),
    Inventory("schedules", "Schedules",
              ["ScheduleName", "Category", "FieldCount", "IsTemplate"],
              ["ScheduleName", "Category"]),
    Inventory("text_note_types", "Text Note Types",
              ["FamilyName", "TypeName"] + TEXT_TYPE_PARAMS,
              ["FamilyName", "TypeName"]),
    Inventory("view_filters", "View Filters",
              ["FilterName", "Categories", "FilterRulesText"],
              ["FilterName"]),
    Inventory("view_templates", "View Templates",
              ["ViewTemplateName", "ViewType", "Scale", "DetailLevel", "AssignedFilters"],
              ["ViewTemplateName"]),
]

BY_ID = dict((inv.id, inv) for inv in INVENTORIES)

# One row per model. The last three columns are new (not in the Dynamo
# version); the dashboard reads columns by name, so old runs still load.
DOCUMENT_INFO_FILE = "document_info.csv"
DOCUMENT_INFO_HEADERS = ["Document", "SourceFile", "DocumentPath", "RevitVersionName",
                         "RevitVersionNumber", "IsFamilyDocument", "AuditTimestamp",
                         "Source", "CloudProjectGuid", "CloudModelGuid"]

MANIFEST_FILE = "run_manifest.csv"
# The per-inventory counts sit between Status and Error, in this order.
MANIFEST_COUNT_HEADERS = ["LineStyles", "LinePatterns", "ObjectStyles", "TextNoteTypes",
                          "DimensionTypes", "FillPatterns", "ViewTemplates", "ViewFilters",
                          "Families", "FamilyTypes", "Materials", "ProjectParameters",
                          "Schedules"]
MANIFEST_COUNT_IDS = ["line_styles", "line_patterns", "object_styles", "text_note_types",
                      "dimension_types", "fill_patterns", "view_templates", "view_filters",
                      "families", "family_types", "materials", "project_parameters",
                      "schedules"]
MANIFEST_HEADERS = ["FileName", "FilePath", "Status"] + MANIFEST_COUNT_HEADERS + ["Error"]

ERRORS_FILE = "errors.log"
LOG_FILE = "audit_log.txt"
RUN_FOLDER_PREFIX = "ModelAudit_"
DASHBOARD_FILE = "dashboard.html"
