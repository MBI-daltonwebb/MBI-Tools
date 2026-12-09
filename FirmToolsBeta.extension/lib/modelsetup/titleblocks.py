# -*- coding: utf-8 -*-
"""Titleblocks: read the titleblocks on sheets, (re)load the standard titleblock family,
and switch titleblocks to it. Revit API.

Loading uses Document.LoadFamily with load options that always say "overwrite", so an
older copy with the same family name is replaced in place (every sheet using it updates
at once). Whether the model's type parameter values are kept or taken from the .rfa is
the user's choice. Swapping uses FamilyInstance.ChangeTypeId; values stored on the sheet
(number, name, drawn by...) stay with the sheet. Load, swaps and deletes happen in one
transaction, so a failure leaves the model as it was.
"""
import traceback

from Autodesk.Revit.DB import (BuiltInCategory, CheckoutStatus, FamilyInstance,
                               FamilySource, FamilySymbol, FilteredElementCollector,
                               IFamilyLoadOptions, SubTransaction, Transaction,
                               TransactionStatus, ViewSheet, WorksharingUtils)

from . import shared, tbplan  # noqa: F401
from formadeploy.revit_utils import element_name, id_value
from modelaudit.csvio import to_text
from modelaudit.linkpin import _element_id


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


_OST_TITLEBLOCKS = -2000280


# --- Reading ------------------------------------------------------------------------
def sheet_label(sheet):
    return u"{0} - {1}".format(to_text(_try(lambda: sheet.SheetNumber, u"")),
                               to_text(_try(lambda: sheet.Name, u"")))


def _owner(doc, eid):
    if not doc.IsWorkshared:
        return u""
    try:
        if WorksharingUtils.GetCheckoutStatus(doc, eid) != CheckoutStatus.OwnedByOtherUser:
            return u""
    except Exception:
        return u""
    return to_text(_try(lambda: WorksharingUtils.GetWorksharingTooltipInfo(doc, eid).Owner,
                        u"")) or u"another user"


def instances(doc):
    """Every titleblock placed on a sheet, as tbplan titleblocks."""
    out = []
    for inst in (FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks)
                 .WhereElementIsNotElementType()):
        if not isinstance(inst, FamilyInstance):
            continue
        sheet = doc.GetElement(inst.OwnerViewId)
        if not isinstance(sheet, ViewSheet):
            continue
        sym = inst.Symbol
        out.append({"id": id_value(inst.Id), "sheet": sheet_label(sheet),
                    "family": to_text(sym.Family.Name), "type": to_text(element_name(sym)),
                    "owner": _owner(doc, inst.Id)})
    return out


def sheets(doc, titleblocks=None):
    """Every real sheet (placeholders left out), with how many titleblocks it has."""
    titleblocks = instances(doc) if titleblocks is None else titleblocks
    counts = {}
    for t in titleblocks:
        counts[t["sheet"]] = counts.get(t["sheet"], 0) + 1
    out = []
    for s in FilteredElementCollector(doc).OfClass(ViewSheet):
        if _try(lambda: s.IsPlaceholder, False) or _try(lambda: s.IsTemplate, False):
            continue
        label = sheet_label(s)
        out.append({"label": label, "count": counts.get(label, 0)})
    return out


def families(doc):
    """{family name: Family} for every titleblock family in the model."""
    out = {}
    for sym in (FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks)
                .WhereElementIsElementType()):
        if isinstance(sym, FamilySymbol):
            out[to_text(sym.Family.Name)] = sym.Family
    return out


def types_of(doc, family):
    """{type name: FamilySymbol}."""
    out = {}
    for sid in family.GetFamilySymbolIds():
        sym = doc.GetElement(sid)
        if sym is not None:
            out[to_text(element_name(sym))] = sym
    return out


def usage(doc):
    """{family name: titleblocks of it on sheets}, every titleblock family included."""
    out = dict((name, 0) for name in families(doc))
    for t in instances(doc):
        out[t["family"]] = out.get(t["family"], 0) + 1
    return out


def type_usage(doc):
    """{(family, type): titleblocks of it on sheets}, every titleblock type included."""
    out = {}
    for sym in (FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks)
                .WhereElementIsElementType()):
        if isinstance(sym, FamilySymbol):
            out[(to_text(sym.Family.Name), to_text(element_name(sym)))] = 0
    for t in instances(doc):
        k = (t["family"], t["type"])
        out[k] = out.get(k, 0) + 1
    return out


def rfa_info(app, rfa_path):
    """(type names, problem) read from the .rfa itself, opened and closed again."""
    fdoc = None
    try:
        fdoc = app.OpenDocumentFile(rfa_path)
        if not fdoc.IsFamilyDocument:
            return [], u"not a family file"
        cat = _try(lambda: fdoc.OwnerFamily.FamilyCategory)
        is_tb = _try(lambda: cat.BuiltInCategory == BuiltInCategory.OST_TitleBlocks)
        if is_tb is None:  # Category.BuiltInCategory is newer; fall back to the id
            is_tb = cat is not None and id_value(cat.Id) == _OST_TITLEBLOCKS
        if not is_tb:
            return [], u"not a titleblock family (category: {0})".format(
                to_text(_try(lambda: cat.Name, u"none")))
        names = sorted(to_text(t.Name) for t in fdoc.FamilyManager.Types if t.Name.strip())
        return names, None
    except Exception as ex:
        return [], u"couldn't open it ({0})".format(to_text(ex))
    finally:
        if fdoc is not None:
            _try(lambda: fdoc.Close(False))


# --- Loading ------------------------------------------------------------------------
_OPTIONS = {}


def _set_out(box, value):
    """IronPython passes an out bool as a reference with .Value; pythonnet expects it
    returned. True if it was set here."""
    if hasattr(box, "Value"):
        box.Value = value
        return True
    return False


def _load_options(overwrite_values):
    """Load options that always reload. Made on first use: subclassing a .NET interface
    differs between IronPython and pythonnet."""
    key = bool(overwrite_values)
    if key not in _OPTIONS:
        class AlwaysReload(IFamilyLoadOptions):
            __namespace__ = "FirmScripts.Titleblocks"  # pythonnet needs it; IronPython ignores it

            def OnFamilyFound(self, familyInUse, overwriteParameterValues):
                if _set_out(overwriteParameterValues, key):
                    return True
                return (True, key)

            def OnSharedFamilyFound(self, sharedFamily, familyInUse, source,
                                    overwriteParameterValues):
                a = _set_out(source, FamilySource.Family)
                b = _set_out(overwriteParameterValues, key)
                if a and b:
                    return True
                return (True, FamilySource.Family, key)
        _OPTIONS[key] = AlwaysReload()
    return _OPTIONS[key]


def _load(doc, rfa_path, overwrite_values):
    opts = _load_options(overwrite_values)
    try:
        res = doc.LoadFamily(rfa_path, opts)          # IronPython: out param returned
    except TypeError:
        res = doc.LoadFamily(rfa_path, opts, None)    # pythonnet: placeholder for out
    ok = res[0] if isinstance(res, tuple) else res
    return bool(ok)


# --- Changing -----------------------------------------------------------------------
def apply(doc, rfa_path, standard, actions, overwrite_values, delete_old, picked_families,
          comment):
    """Reload the standard family, then do the SWAP actions (setting each one's "result").
    Returns (changed, reload_result, deleted family names). One transaction."""
    t = Transaction(doc, comment[:60])
    t.Start()
    deleted = []
    try:
        was_there = standard in families(doc)
        loaded = _load(doc, rfa_path, overwrite_values)
        fam = families(doc).get(standard)
        if fam is None:
            raise Exception(u"the standard family isn't in the model after loading "
                            u"(is the .rfa named after the family?)")
        reload_result = (tbplan.FAMILY_SAME if not loaded else
                         tbplan.FAMILY_UPDATED if was_there else tbplan.FAMILY_ADDED)
        syms = types_of(doc, fam)
        for a in actions:
            if a["action"] not in tbplan.TODO:
                continue
            sym = syms.get(a["to_type"])
            if sym is None:
                a["result"] = u"failed: no type {0} after loading".format(a["to_type"])
                continue
            st = SubTransaction(doc)
            st.Start()
            try:
                if not sym.IsActive:
                    sym.Activate()
                doc.GetElement(_element_id(a["id"])).ChangeTypeId(sym.Id)
                st.Commit()
                a["result"] = u"done"
            except Exception as ex:
                st.RollBack()
                a["result"] = u"failed: {0}".format(to_text(ex))
        if delete_old:
            here = families(doc)
            for name in tbplan.families_to_delete(
                    [f for f in picked_families if f in here], actions, standard):
                if usage(doc).get(name):
                    continue
                try:
                    doc.Delete(here[name].Id)
                    deleted.append(name)
                except Exception:
                    pass
        status = t.Commit()
    except Exception as ex:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        for a in actions:
            if a["action"] in tbplan.TODO:
                a["result"] = u"failed, rolled back: {0}".format(to_text(ex))
        return False, u"failed: {0}\n{1}".format(to_text(ex), to_text(traceback.format_exc())), []
    if status != TransactionStatus.Committed:
        for a in actions:
            if a["action"] in tbplan.TODO:
                a["result"] = u"rolled back ({0})".format(to_text(status))
        return False, u"rolled back ({0})".format(to_text(status)), []
    swapped = any(a.get("result") == u"done" for a in actions)
    return (loaded or swapped or bool(deleted)), reload_result, deleted
