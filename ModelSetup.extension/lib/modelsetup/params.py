# -*- coding: utf-8 -*-
"""Shared parameters in a Revit model: read what's bound, add, add categories.
Revit API. The decisions are made in spplan (pure); this only reads and applies.

Works on Revit 2022+ (ForgeTypeId groups) and falls back to
BuiltInParameterGroup on older versions. BuiltInParameterGroup was removed in
Revit 2025, so it's only looked up when ForgeTypeId groups aren't there:
importing it at the top stopped the button from starting in 2025+.
"""
import time

from System import Enum
from Autodesk.Revit import DB
from Autodesk.Revit.DB import (BuiltInCategory, Category, CategoryType,
                               FilteredElementCollector, InstanceBinding, LabelUtils,
                               SharedParameterElement, Transaction, TransactionStatus)

from . import shared, spplan  # noqa: F401
from formadeploy import revit_utils

try:  # Revit 2022+
    from Autodesk.Revit.DB import ForgeTypeId, ParameterUtils
    _FORGE_GROUPS = hasattr(ParameterUtils, "GetAllBuiltInGroups")
except ImportError:
    ForgeTypeId = ParameterUtils = None
    _FORGE_GROUPS = False


# --- categories ------------------------------------------------------------------

def bic_name(cat):
    """'OST_Doors' for a built-in category, else None."""
    try:
        bic = cat.BuiltInCategory  # Revit 2023+
        if str(bic) != "INVALID":
            return str(bic)
    except Exception:
        pass
    try:
        value = revit_utils.id_value(cat.Id)
        if value < 0:
            name = str(Enum.ToObject(BuiltInCategory, int(value)))
            if name.startswith("OST_"):
                return name
    except Exception:
        pass
    return None


def get_category(doc, name):
    bic = getattr(BuiltInCategory, name, None)
    if bic is None:
        return None
    try:
        return Category.GetCategory(doc, bic)
    except Exception:
        return None


def bindable_categories(doc):
    """[(bic name, label)] for every category that can take project parameters,
    sorted by label. Annotation categories are labelled so."""
    out = []
    for cat in doc.Settings.Categories:
        try:
            if not cat.AllowsBoundParameters:
                continue
            name = bic_name(cat)
            if not name:
                continue
            label = cat.Name
            if cat.CategoryType == CategoryType.Annotation:
                label += u" (annotation)"
            elif cat.CategoryType == CategoryType.AnalyticalModel:
                label += u" (analytical)"
            out.append((name, label))
        except Exception:
            pass
    return sorted(out, key=lambda c: c[1].lower())


def available_names(doc):
    return set(n for n, _ in bindable_categories(doc))


# --- Properties groups -----------------------------------------------------------

def parameter_groups():
    """[(group id, label)] sorted by label, "Other" first. The id is the
    ForgeTypeId string (2022+) or the BuiltInParameterGroup name."""
    out = []
    if _FORGE_GROUPS:
        for fid in ParameterUtils.GetAllBuiltInGroups():
            try:
                out.append((fid.TypeId, LabelUtils.GetLabelForGroup(fid)))
            except Exception:
                pass
    else:
        for g in Enum.GetValues(DB.BuiltInParameterGroup):
            if str(g) == "INVALID":
                continue
            try:
                out.append((str(g), LabelUtils.GetLabelFor(g)))
            except Exception:
                pass
    out = sorted(set(out), key=lambda g: g[1].lower())
    return [(u"", u"Other")] + [g for g in out if g[1]]


def _group_value(group_id):
    if _FORGE_GROUPS:
        return ForgeTypeId(group_id or u"")
    bipg = DB.BuiltInParameterGroup  # Revit 2021 and older only
    return getattr(bipg, group_id or "INVALID", bipg.INVALID)


def _definition_group(definition):
    try:
        return definition.GetGroupTypeId()
    except Exception:
        return definition.ParameterGroup


# --- shared parameter file -------------------------------------------------------

class SharedParameterFile(object):
    """with SharedParameterFile(app, path) as definitions:  -> {guid: ExternalDefinition}

    Revit can only open the shared parameter file set in its options. It's set
    for the whole block, and Revit's own setting is put back at the end. Use the
    definitions only INSIDE the block: switching the setting back before adding
    them may leave them unusable (2026-11-13 test: nothing was added).
    """

    def __init__(self, app, path):
        self.app = app
        self.path = path
        self.old = None

    def __enter__(self):
        self.old = self.app.SharedParametersFilename
        self.app.SharedParametersFilename = self.path
        sp_file = self.app.OpenSharedParameterFile()
        if sp_file is None:
            self._restore()
            raise ValueError(u"Revit couldn't open the shared parameter file:\n{0}".format(
                self.path))
        out = {}
        for group in sp_file.Groups:
            for d in group.Definitions:
                out[str(d.GUID).lower()] = d
        return out

    def _restore(self):
        try:
            self.app.SharedParametersFilename = self.old or u""
        except Exception:
            pass

    def __exit__(self, *exc):
        self._restore()
        return False


def load_definitions(app, sp_path):
    """GUIDs in the file, for checking a setup before a run. To add parameters,
    use the definitions inside a SharedParameterFile block instead."""
    with SharedParameterFile(app, sp_path) as definitions:
        return set(definitions.keys())


# --- what the model has ----------------------------------------------------------

def _bindings(doc):
    """[(definition, binding)] for every project/shared parameter bound in doc."""
    out = []
    it = doc.ParameterBindings.ForwardIterator()
    it.Reset()
    while it.MoveNext():
        out.append((it.Key, it.Current))
    return out


def _guid_of(doc, definition):
    try:
        el = doc.GetElement(definition.Id)
        if isinstance(el, SharedParameterElement):
            return str(el.GuidValue).lower()
    except Exception:
        pass
    return None


def existing_parameters(doc):
    """(existing, bound) where existing is the list spplan wants and bound is
    {guid: (definition, binding)} for shared parameters bound in doc."""
    existing, bound = [], {}
    for definition, binding in _bindings(doc):
        guid = _guid_of(doc, definition)
        cats = [n for n in (bic_name(c) for c in binding.Categories) if n]
        existing.append({"guid": guid, "name": definition.Name, "bound": True,
                         "instance": isinstance(binding, InstanceBinding), "categories": cats})
        if guid:
            bound[guid] = (definition, binding)
    for el in FilteredElementCollector(doc).OfClass(SharedParameterElement):
        try:
            guid = str(el.GuidValue).lower()
            if guid in bound:
                continue
            name = el.GetDefinition().Name or revit_utils.element_name(el)
            existing.append({"guid": guid, "name": name, "bound": False, "instance": None,
                             "categories": []})
        except Exception:
            pass
    return existing, bound


# --- changes ---------------------------------------------------------------------

def _binding(app, doc, cats, instance, keep=None):
    cs = app.Create.NewCategorySet()
    for c in (keep or []):
        cs.Insert(c)
    for name in cats:
        cat = get_category(doc, name)
        if cat is not None:
            cs.Insert(cat)
    if instance:
        return app.Create.NewInstanceBinding(cs)
    return app.Create.NewTypeBinding(cs)


FINISHING = u"Finishing: Revit is updating the model (can take minutes on a big model)"


class _FailureLog(object):
    """Collects the messages Revit raises while a transaction is committed."""

    def __init__(self, app):
        self.app = app
        self.messages = []
        self.handler = self._on_failures

    def _on_failures(self, sender, args):
        try:
            for m in args.GetFailuresAccessor().GetFailureMessages():
                self.messages.append(u"{0}: {1}".format(m.GetSeverity(), m.GetDescriptionText()))
        except Exception:
            pass

    def __enter__(self):
        self.app.FailuresProcessing += self.handler
        return self

    def __exit__(self, *exc):
        self.app.FailuresProcessing -= self.handler
        return False


def _verify(doc, todo):
    """After the commit, look in the model: a change only counts if the
    parameter is really bound there with its categories. Returns the count."""
    existing, _ = existing_parameters(doc)
    by_guid = dict((e["guid"], e) for e in existing if e.get("guid") and e.get("bound"))
    kept = 0
    for a in todo:
        if a.get("result") not in (u"added", u"categories added"):
            continue
        have = by_guid.get(a["guid"])
        if have is None:
            a["result"] = u"failed: Revit said it was added, but it isn't in the model"
        elif [c for c in a["categories"] if c not in have["categories"]]:
            a["result"] = u"failed: in the model, but some categories are missing"
        else:
            kept += 1
    return kept


def apply(doc, setup, actions, definitions, bound, progress=None, report=None, notes=None):
    """Make the ADD / ADD_CATEGORIES changes in one transaction. Each action
    gets "result": "added", "categories added" or "failed: ...", checked
    against the model after the commit.
    definitions must come from an open SharedParameterFile block.
    progress(i, n, text) is called before each parameter and before the commit;
    report(action, seconds) after each parameter; Revit's messages from the
    commit are added to notes (a list).
    Returns the number of changes that are really in the model."""
    app = doc.Application
    by_guid = dict((p["guid"], p) for p in setup["parameters"])
    todo = [a for a in actions if a["action"] in (spplan.ADD, spplan.ADD_CATEGORIES)]
    if not todo:
        return 0
    made = 0
    t = Transaction(doc, "Add shared parameters")
    t.Start()
    try:
        for i, a in enumerate(todo, 1):
            p = by_guid[a["guid"]]
            if progress:
                progress(i, len(todo) + 1, a["name"])
            started = time.time()
            try:
                if a["action"] == spplan.ADD:
                    definition = definitions.get(a["guid"])
                    if definition is None:
                        a["result"] = u"failed: not in the shared parameter file"
                        continue
                    ok = doc.ParameterBindings.Insert(
                        definition, _binding(app, doc, a["categories"], p["instance"]),
                        _group_value(p.get("group")))
                    a["result"] = u"added" if ok else u"failed: Revit didn't add it"
                else:
                    definition, old = bound[a["guid"]]
                    new = _binding(app, doc, a["categories"], p["instance"],
                                   keep=list(old.Categories))
                    ok = doc.ParameterBindings.ReInsert(definition, new,
                                                        _definition_group(definition))
                    a["result"] = u"categories added" if ok else \
                        u"failed: Revit didn't add the categories"
                if ok:
                    made += 1
            except Exception as ex:
                a["result"] = u"failed: {0}: {1}".format(type(ex).__name__, ex)
            if report:
                report(a, time.time() - started)
        if progress:
            progress(len(todo) + 1, len(todo) + 1, FINISHING)
        if not made:
            t.RollBack()
            return 0
        with _FailureLog(app) as failures:
            status = t.Commit()
        if notes is not None:
            notes.extend(failures.messages)
        if status != TransactionStatus.Committed:
            for a in todo:
                if a.get("result") in (u"added", u"categories added"):
                    a["result"] = u"failed: Revit undid the change ({0})".format(status)
            return 0
    except Exception:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        raise
    return _verify(doc, todo)


def check(doc, setup):
    """(actions, bound) for doc: what would change. Nothing is changed."""
    existing, bound = existing_parameters(doc)
    return spplan.plan_model(setup, existing, available_names(doc)), bound
