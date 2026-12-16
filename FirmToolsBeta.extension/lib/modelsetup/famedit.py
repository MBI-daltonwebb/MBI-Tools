# -*- coding: utf-8 -*-
"""Family Batch: read a family's parameters and apply famplan actions. Revit API.

Purge: Revit 2024+ has Document.GetUnusedElements; Revit 2023 doesn't, so the
Performance Adviser rule behind Purge Unused is used instead (the usual workaround).
"""
from Autodesk.Revit.DB import StorageType, SubTransaction, Transaction

from . import famplan, params, shared  # noqa: F401
from formadeploy.revit_utils import id_value
from modelaudit.csvio import to_text

# Performance Adviser rule "Project contains unused families and types" (Purge Unused).
PURGE_RULE = "e8c63650-70b7-435a-9010-ec97660c1bda"
PURGE_PASSES = 5  # purging can free more (nested families' types), like clicking it again


def family_params(fdoc):
    out = []
    for p in fdoc.FamilyManager.Parameters:
        guid = u""
        try:
            if p.IsShared:
                guid = to_text(p.GUID).lower()
        except Exception:
            pass
        out.append({"name": to_text(p.Definition.Name), "guid": guid,
                    "instance": bool(p.IsInstance), "formula": to_text(p.Formula or u"")})
    return out


def _find(fdoc, name):
    for p in fdoc.FamilyManager.Parameters:
        if to_text(p.Definition.Name).lower() == name.lower():
            return p
    raise Exception(u"no parameter named {0}".format(name))


def _add(fdoc, rule, definitions):
    definition = definitions.get(rule["guid"].lower())
    if definition is None:
        raise Exception(u"not in the shared parameter file (GUID {0})".format(rule["guid"]))
    fm = fdoc.FamilyManager
    instance = bool(rule.get("instance"))
    errors = []
    for name, make in params._group_attempts(rule.get("group_id") or u"",
                                             rule.get("group_label") or u""):
        try:
            group = make()
            if group is None:
                continue
            fm.AddParameter(definition, group, instance)
            return u"added"
        except Exception as ex:
            errors.append(u"{0}: {1}".format(name, ex))
    raise Exception(u" | ".join(errors) or u"no Properties group could be used")


def _material_id(fdoc, name):
    from Autodesk.Revit.DB import FilteredElementCollector, Material
    for m in FilteredElementCollector(fdoc).OfClass(Material):
        if to_text(m.Name).lower() == name.strip().lower():
            return m.Id
    raise Exception(u"no material named {0} in this family".format(name))


def _is_number(p):
    """A Number parameter (no units). Revit 2022+ GetDataType; False if unknown."""
    try:
        from Autodesk.Revit.DB import SpecTypeId
        return p.Definition.GetDataType() == SpecTypeId.Number
    except Exception:
        return False


def _set_one(fdoc, p, text):
    """Set p on the family's current type from text typed as in Revit."""
    fm = fdoc.FamilyManager
    st = p.StorageType
    if st == StorageType.String:
        fm.Set(p, text)
    elif st == StorageType.Integer:
        fm.Set(p, famplan.int_value(text))
    elif st == StorageType.Double:
        try:
            fm.SetValueString(p, text)  # project units: "600 mm", "2' 6\""
        except Exception:
            if not _is_number(p):
                raise Exception(u"couldn't read {0} as a value; try it with units, "
                                u"e.g. 600 mm".format(text))
            fm.Set(p, float(text.strip()))
    elif st == StorageType.ElementId:
        fm.Set(p, _material_id(fdoc, text))
    else:
        raise Exception(u"this kind of parameter can't be set")


def set_value(fdoc, name, text):
    """Write text to the parameter in every type. Returns a result for the report."""
    fm = fdoc.FamilyManager
    p = _find(fdoc, name)
    if to_text(p.Formula or u"").strip():
        raise Exception(u"it has a formula")
    types = [t for t in fm.Types]
    current = fm.CurrentType
    if not types:
        if current is None:
            raise Exception(u"the family has no types")
        types = [current]
    try:
        for t in types:
            fm.CurrentType = t
            _set_one(fdoc, p, text)
    finally:
        if current is not None:
            try:
                fm.CurrentType = current
            except Exception:
                pass
    return u"set in {0} type(s)".format(len(types))


def _do(fdoc, action, rules, definitions):
    fm = fdoc.FamilyManager
    kind = action["kind"]
    if kind == famplan.ADD:
        rule = [a for a in rules["add"] if a["name"] == action["name"]][0]
        return _add(fdoc, rule, definitions)
    if kind == famplan.RENAME:
        fm.RenameParameter(_find(fdoc, action["name"]), action["value"])
        return u"renamed"
    if kind == famplan.FORMULA:
        fm.SetFormula(_find(fdoc, action["name"]), action["value"])
        return u"formula set"
    if kind == famplan.VALUE:
        return set_value(fdoc, action["name"], action["value"])
    if kind == famplan.REMOVE:
        fm.RemoveParameter(_find(fdoc, action["name"]))
        return u"removed"
    raise Exception(u"unknown change: {0}".format(kind))


def apply(fdoc, actions, rules, definitions):
    """Parameter changes in one transaction, each in a sub-transaction (a failure undoes
    only that one), then purge. Sets action["result"]. Returns the number of changes."""
    made = 0
    todo = [a for a in actions if a["do"] and a["kind"] != famplan.PURGE]
    if todo:
        t = Transaction(fdoc, u"Family Batch")
        t.Start()
        try:
            for a in todo:
                sub = SubTransaction(fdoc)
                sub.Start()
                try:
                    a["result"] = _do(fdoc, a, rules, definitions)
                    sub.Commit()
                    made += 1
                except Exception as ex:
                    sub.RollBack()
                    a["result"] = u"failed: {0}".format(to_text(ex))
            if made:
                t.Commit()
            else:
                t.RollBack()
        except Exception:
            if t.HasStarted() and not t.HasEnded():
                t.RollBack()
            raise
    for a in actions:
        if a["do"] and a["kind"] == famplan.PURGE:
            try:
                n = purge(fdoc)
                a["result"] = u"purged {0} element(s)".format(n) if n else u"nothing unused"
                if n:
                    made += 1
            except Exception as ex:
                a["result"] = u"failed: {0}".format(to_text(ex))
    return made


def _unused_ids(doc):
    """ElementIds Purge Unused would delete now."""
    from System.Collections.Generic import HashSet, List
    from Autodesk.Revit.DB import ElementId
    if hasattr(doc, "GetUnusedElements"):  # Revit 2024+
        return list(doc.GetUnusedElements(HashSet[ElementId]()))
    from Autodesk.Revit.DB import PerformanceAdviser, PerformanceAdviserRuleId
    adviser = PerformanceAdviser.GetPerformanceAdviser()
    rule = None
    for rid in adviser.GetAllRuleIds():
        if to_text(rid.Guid).lower() == PURGE_RULE:
            rule = rid
            break
    if rule is None:
        raise Exception(u"Revit's purge rule wasn't found")
    rules = List[PerformanceAdviserRuleId]()
    rules.Add(rule)
    out = []
    for failure in adviser.ExecuteRules(doc, rules):
        out.extend(failure.GetFailingElements())
    return out


def _delete(doc, ids):
    """Delete what can be deleted; returns how many went."""
    from System.Collections.Generic import List
    from Autodesk.Revit.DB import ElementId
    gone = 0
    t = Transaction(doc, u"Family Batch: purge")
    t.Start()
    try:
        try:
            batch = List[ElementId]()
            for i in ids:
                batch.Add(i)
            doc.Delete(batch)
            gone = len(ids)
        except Exception:
            for i in ids:
                sub = SubTransaction(doc)
                sub.Start()
                try:
                    doc.Delete(i)
                    sub.Commit()
                    gone += 1
                except Exception:
                    sub.RollBack()
        t.Commit()
    except Exception:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        raise
    return gone


def purge(doc):
    """Purge unused, repeated until nothing more goes. Returns elements deleted."""
    total, tried = 0, set()
    for _ in range(PURGE_PASSES):
        ids = [i for i in _unused_ids(doc) if id_value(i) not in tried]
        if not ids:
            break
        tried.update(id_value(i) for i in ids)
        total += _delete(doc, ids)
    return total
