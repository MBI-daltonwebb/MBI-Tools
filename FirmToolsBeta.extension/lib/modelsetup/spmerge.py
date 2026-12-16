# -*- coding: utf-8 -*-
"""Merge shared parameter definitions recovered from a Revit model.

Pure Python so the merge rules can be tested without Revit.
"""
from copy import deepcopy

from . import spfile


MODEL_GROUP = u"Imported from Model"


def merge_model_params(data, model_params):
    """Return (new_data, added, already_present, skipped).

    Only parameters with a valid GUID, name and shared-file data type are
    imported. Existing GUIDs are never replaced. Model parameters go into a
    dedicated file group because the model does not retain the file's group.
    """
    result = deepcopy(data)
    existing = set(spfile.norm_guid(p.get(u"guid"))
                   for p in result.get(u"params", []))
    file_types = set(p.get(u"datatype") for p in result.get(u"params", [])
                     if p.get(u"datatype"))
    added, already_present, skipped = [], [], []

    for source in model_params:
        guid = spfile.norm_guid(source.get(u"guid"))
        name = u"{0}".format(source.get(u"name") or u"")
        datatype = u"{0}".format(source.get(u"datatype") or u"")
        if guid and guid in existing:
            already_present.append(name)
            continue
        if not guid or not name.strip() or not datatype.strip():
            skipped.append((name or u"(unnamed)", u"missing GUID, name, or data type"))
            continue
        file_datatype = spfile.shared_file_datatype(datatype, file_types)
        if file_datatype is None:
            skipped.append((name, u"unsupported shared parameter file data type: {0}".format(
                datatype)))
            continue

        datacategory = u"{0}".format(source.get(u"datacategory") or u"")
        if spfile.is_family_type(file_datatype) and not datacategory.strip():
            skipped.append((name, u"Family Type category isn't stored in the model"))
            continue

        existing.add(guid)
        added.append({
            u"guid": guid,
            u"name": name,
            u"datatype": file_datatype,
            u"group": MODEL_GROUP,
            u"description": u"{0}".format(source.get(u"description") or u""),
            u"datacategory": datacategory,
            u"visible": True,
            u"usermodifiable": u"1",
            u"hidewhennoeditable": u"0",
            u"hidewhennovalue": u"0",
            u"extra": {},
        })

    if added:
        groups = result.setdefault(u"groups", {})
        group_name = next((name for name in groups.values()
                           if name.lower() == MODEL_GROUP.lower()), None)
        if group_name is None:
            numeric_ids = [int(gid) for gid in groups if gid.isdigit()]
            group_id = str(max(numeric_ids) + 1 if numeric_ids else 1)
            groups[group_id] = MODEL_GROUP
            group_name = MODEL_GROUP
        for param in added:
            param[u"group"] = group_name
        result.setdefault(u"params", []).extend(added)

    return result, added, already_present, skipped
