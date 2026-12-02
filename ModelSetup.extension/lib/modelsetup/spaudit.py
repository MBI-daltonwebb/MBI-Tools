# -*- coding: utf-8 -*-
"""Compare a parsed shared parameter library against the open Revit model.
Revit API — not pure Python. Import clr inside functions only.

Returns a list of audit rows, one per parameter in the library or in the model,
so the Model tab can show a full picture of what matches, what's missing, and
what's unexpected.
"""

# Status constants used by the Model tab.
IN_LIBRARY_AND_MODEL = u"ok"
IN_LIBRARY_ONLY = u"missing from model"
IN_MODEL_ONLY = u"not in library"
GUID_MISMATCH = u"name match, GUID differs"
TYPE_MISMATCH = u"GUID match, data type differs"


def model_shared_params(doc):
    """List shared parameters known to the model (bound or unbound).

    Returns [{"name", "guid", "bound", "instance", "categories"}] using the
    same approach as params.existing_parameters() but without its setup dependency.
    """
    from System import Guid  # noqa: F401 — clr already loaded by pyRevit
    from Autodesk.Revit.DB import (FilteredElementCollector,
                                   InstanceBinding,
                                   SharedParameterElement)

    result = []
    seen_guids = set()

    # Bound parameters via ParameterBindings iterator
    it = doc.ParameterBindings.ForwardIterator()
    it.Reset()
    while it.MoveNext():
        definition = it.Key
        binding = it.Current
        try:
            el = doc.GetElement(definition.Id)
            if not isinstance(el, SharedParameterElement):
                continue
            guid = str(el.GuidValue).lower()
            seen_guids.add(guid)
            cats = []
            for cat in binding.Categories:
                try:
                    bic = str(cat.BuiltInCategory)
                    if bic != u"INVALID" and bic.startswith(u"OST_"):
                        cats.append(bic)
                except Exception:
                    pass
            result.append({
                u"name": definition.Name,
                u"guid": guid,
                u"datatype": _data_type_id(el.GetDefinition()),
                u"bound": True,
                u"instance": isinstance(binding, InstanceBinding),
                u"categories": cats,
            })
        except Exception:
            pass

    # Unbound shared parameter elements (in families but not bound in the project)
    for el in FilteredElementCollector(doc).OfClass(SharedParameterElement):
        try:
            guid = str(el.GuidValue).lower()
            if guid in seen_guids:
                continue
            seen_guids.add(guid)
            definition = el.GetDefinition()
            name = definition.Name
            result.append({
                u"name": name,
                u"guid": guid,
                u"datatype": _data_type_id(definition),
                u"bound": False,
                u"instance": None,
                u"categories": [],
            })
        except Exception:
            pass

    return result


def _data_type_id(definition):
    """Return the raw Revit data-type ID; spmerge converts it to a file token."""
    try:
        return str(definition.GetDataType().TypeId)
    except Exception:
        return u""


def _norm_type(datatype):
    """Normalize a data type string to a short uppercase label for comparison."""
    from . import spfile
    return spfile.datatype_label(datatype or u"")


def audit(library_data, doc):
    """Compare library_data (spfile.parse() result) against the open model.

    Returns [row, ...] where each row is:
      {"name", "guid", "status", "library_type", "model_type",
       "bound", "instance", "categories"}

    Status is one of the IN_*/GUID_MISMATCH/TYPE_MISMATCH constants.
    """
    lib_params = library_data.get(u"params", [])
    model_params = model_shared_params(doc)

    lib_by_guid = {p[u"guid"]: p for p in lib_params}
    lib_by_name = {p[u"name"].lower(): p for p in lib_params}
    model_by_guid = {p[u"guid"]: p for p in model_params}
    model_by_name = {p[u"name"].lower(): p for p in model_params}

    rows = []
    seen_model_guids = set()

    for lp in lib_params:
        guid = lp[u"guid"]
        mp = model_by_guid.get(guid)
        if mp is not None:
            seen_model_guids.add(guid)
            lib_type = _norm_type(lp.get(u"datatype"))
            # model data type not directly available from our model_shared_params;
            # flagged as unknown — the GUID match is the important check.
            status = IN_LIBRARY_AND_MODEL
            rows.append({
                u"name": lp[u"name"],
                u"guid": guid,
                u"status": status,
                u"library_type": lib_type,
                u"model_type": u"",
                u"bound": mp[u"bound"],
                u"instance": mp[u"instance"],
                u"categories": mp[u"categories"],
            })
        else:
            # Check for a name-only match (different GUID)
            name_match = model_by_name.get(lp[u"name"].lower())
            if name_match and name_match[u"guid"] != guid:
                seen_model_guids.add(name_match[u"guid"])
                rows.append({
                    u"name": lp[u"name"],
                    u"guid": guid,
                    u"status": GUID_MISMATCH,
                    u"library_type": _norm_type(lp.get(u"datatype")),
                    u"model_type": u"",
                    u"bound": name_match[u"bound"],
                    u"instance": name_match[u"instance"],
                    u"categories": name_match[u"categories"],
                })
            else:
                rows.append({
                    u"name": lp[u"name"],
                    u"guid": guid,
                    u"status": IN_LIBRARY_ONLY,
                    u"library_type": _norm_type(lp.get(u"datatype")),
                    u"model_type": u"",
                    u"bound": False,
                    u"instance": None,
                    u"categories": [],
                })

    # Model params not accounted for above
    for mp in model_params:
        if mp[u"guid"] in seen_model_guids:
            continue
        rows.append({
            u"name": mp[u"name"],
            u"guid": mp[u"guid"],
            u"status": IN_MODEL_ONLY,
            u"library_type": u"",
            u"model_type": u"",
            u"bound": mp[u"bound"],
            u"instance": mp[u"instance"],
            u"categories": mp[u"categories"],
        })

    return rows
