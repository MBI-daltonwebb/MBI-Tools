# -*- coding: utf-8 -*-
"""Project Information in Revit models: read, write, find the linked models,
and unload/reload links so their files can be opened and changed.
Revit API. What to write is decided in piplan (pure).

A model loaded as a link is a read-only copy inside the host: Revit refuses
transactions on it and hands back that copy when the file is opened. So links
being written are unloaded first (for this user only in a workshared host) and
loaded again afterwards (D67).
"""
from Autodesk.Revit.DB import (CheckoutStatus, ElementId, FilteredElementCollector,
                               ModelUpdatesStatus, OpenOptions, RevitLinkType, StorageType,
                               Transaction, WorksharingUtils)

from . import piplan, params as shared_params, shared  # noqa: F401
from formadeploy import config as fd_config
from formadeploy import revit_utils
from modelaudit import opener
from modelaudit.csvio import to_text

_WRITABLE_PROJECT_INFO = {
    piplan.key_for(piplan.BUILTIN, u"PROJECT_ISSUE_DATE"): u"IssueDate",
    piplan.key_for(piplan.BUILTIN, u"PROJECT_STATUS"): u"Status",
}

try:  # Revit 2022+
    from Autodesk.Revit.DB import SpecTypeId
    _YESNO_SPEC = SpecTypeId.Boolean.YesNo
except Exception:
    _YESNO_SPEC = None


# --- reading -----------------------------------------------------------------------

def _is_yesno(definition):
    try:
        return _YESNO_SPEC is not None and definition.GetDataType() == _YESNO_SPEC
    except Exception:
        return False


def _spec(p):
    st = p.StorageType
    if st == StorageType.String:
        return piplan.TEXT
    if st == StorageType.Integer:
        return piplan.YESNO if _is_yesno(p.Definition) else piplan.INTEGER
    if st == StorageType.Double:
        return piplan.NUMBER
    return piplan.OTHER


def _value(p, spec):
    try:
        if spec == piplan.TEXT:
            return to_text(p.AsString() or u"")
        if not p.HasValue:
            return u""
        if spec == piplan.YESNO:
            return u"Yes" if p.AsInteger() == 1 else u"No"
        if spec == piplan.INTEGER:
            return u"{0}".format(p.AsInteger())
        return to_text(p.AsValueString() or u"")
    except Exception:
        return u""


def _kind_and_key(p):
    d = p.Definition
    try:
        bip = str(d.BuiltInParameter)
        if bip and bip != "INVALID":
            return piplan.BUILTIN, piplan.key_for(piplan.BUILTIN, bip)
    except Exception:
        pass
    try:
        if p.IsShared:
            return piplan.SHARED, piplan.key_for(piplan.SHARED, str(p.GUID))
    except Exception:
        pass
    return piplan.PROJECT, piplan.key_for(piplan.PROJECT, to_text(d.Name))


def _params(doc):
    """[(param dict, Revit Parameter)] on the Project Information element.
    Element-id parameters (e.g. Energy Settings) are left out."""
    out, seen = [], set()
    pi = doc.ProjectInformation
    if pi is None:
        return out
    for p in pi.Parameters:
        try:
            spec = _spec(p)
            if spec == piplan.OTHER:
                continue
            kind, key = _kind_and_key(p)
            if key in seen:  # two project parameters with one name: first wins
                continue
            seen.add(key)
            param = {u"key": key, u"name": to_text(p.Definition.Name), u"kind": kind,
                     u"spec": spec, u"value": _value(p, spec),
                     u"readonly": bool(p.IsReadOnly) and
                     key not in _WRITABLE_PROJECT_INFO}
            if kind == piplan.SHARED:
                param[u"group"], param[u"group_label"] = \
                    shared_params.definition_group(p.Definition)
            out.append((param, p))
        except Exception:
            pass
    return out


def read(doc):
    """{key: param} (piplan format) for the model's Project Information."""
    return dict((d[u"key"], d) for d, _ in _params(doc))


# --- writing -----------------------------------------------------------------------

def ownership_problem(doc):
    """Why Project Information can't be changed in this workshared model, or None."""
    if not doc.IsWorkshared:
        return None
    pid = doc.ProjectInformation.Id
    try:
        if WorksharingUtils.GetCheckoutStatus(doc, pid) == CheckoutStatus.OwnedByOtherUser:
            owner = u"another user"
            try:
                owner = to_text(WorksharingUtils.GetWorksharingTooltipInfo(doc, pid).Owner)
            except Exception:
                pass
            return u"Project Information is being edited by {0}".format(owner)
    except Exception:
        pass
    try:
        if WorksharingUtils.GetModelUpdatesStatus(doc, pid) == \
                ModelUpdatesStatus.UpdatedInCentral:
            return (u"Project Information was changed in central since this model was "
                    u"opened; sync or reload latest first")
    except Exception:
        pass
    return None


def _set(p, spec, text):
    if spec == piplan.TEXT:
        return p.Set(text)
    if spec == piplan.YESNO:
        return p.Set(piplan.yesno_int(text))
    if spec == piplan.INTEGER:
        return p.Set(int(text.strip()))
    return p.SetValueString(text.strip())


def _set_project_info(doc, key, p, spec, text):
    property_name = _WRITABLE_PROJECT_INFO.get(key)
    if property_name:
        setattr(doc.ProjectInformation, property_name, text)
        return True
    return _set(p, spec, text)


def write(doc, actions):
    """Set every SET action in one transaction. Each action gets "result":
    "set" or "failed: ...". Returns how many were set."""
    todo = piplan.to_set(actions)
    if not todo:
        return 0
    by_key = dict((d[u"key"], p) for d, p in _params(doc))
    done = 0
    t = Transaction(doc, u"Project Info")
    t.Start()
    try:
        for a in todo:
            p = by_key.get(a[u"key"])
            if p is None:
                a[u"result"] = u"failed: parameter not found"
                continue
            try:
                ok = _set_project_info(doc, a[u"key"], p, a[u"spec"], a[u"new"])
                a[u"result"] = u"set" if ok else u"failed: Revit didn't accept the value"
                done += 1 if ok else 0
            except Exception as ex:
                a[u"result"] = u"failed: {0}".format(to_text(ex))
        if done:
            t.Commit()
        else:
            t.RollBack()
    except Exception:
        if t.HasStarted() and not t.HasEnded():
            t.RollBack()
        raise
    if done:
        # Read back what Revit kept (a number may be rounded to project units).
        now = read(doc)
        for a in todo:
            if a.get(u"result") == u"set" and a[u"key"] in now:
                a[u"new"] = now[a[u"key"]][u"value"]
    return done


def open_for_write(app, target):
    """Open a model as it is (not detached). Workshared models open with user
    worksets closed: Project Information isn't on a user workset, and links
    and geometry on them don't need loading."""
    if target["kind"] == "cloud":
        c = target["cloud"]
        opts = OpenOptions()
        opts.SetOpenWorksetsConfiguration(revit_utils.closed_worksets())
        path = revit_utils.cloud_path(c.get("region") or fd_config.REGION,
                                      c["project_guid"], c["model_guid"])
        return app.OpenDocumentFile(path, opts)
    from Autodesk.Revit.DB import BasicFileInfo, ModelPathUtils
    opts = OpenOptions()
    opts.Audit = False
    try:
        if BasicFileInfo.Extract(target["path"]).IsWorkshared:
            opts.SetOpenWorksetsConfiguration(revit_utils.closed_worksets())
    except Exception:
        pass
    return app.OpenDocumentFile(
        ModelPathUtils.ConvertUserVisiblePathToModelPath(target["path"]), opts)


# --- linked models -----------------------------------------------------------------

def target_id(target):
    if target["kind"] == "cloud":
        return u"cloud:" + target["cloud"]["model_guid"].lower()
    return u"local:" + revit_utils.norm(target["path"])


def _linked_doc_for(app, target):
    """The read-only linked copy of target loaded in this session, or None."""
    for d in app.Documents:
        try:
            if not d.IsLinked:
                continue
            if target["kind"] == "cloud":
                if d.IsModelInCloud and str(d.GetCloudModelPath().GetModelGUID()).lower() \
                        == target["cloud"]["model_guid"].lower():
                    return d
            elif d.PathName and revit_utils.norm(d.PathName) == \
                    revit_utils.norm(target["path"]):
                return d
        except Exception:
            pass
    return None


def _root_id(lt):
    """The top-level link type a nested link comes through (itself if not nested)."""
    try:
        if lt.IsNestedLink:
            return revit_utils.id_value(lt.GetRootId())
    except Exception:
        pass
    return revit_utils.id_value(lt.Id)


def models(app, host):
    """(models, skipped). models: the host first, then every linked model:
    {"label", "target", "host": bool, "doc": a document to read values from or
    None, "link_types": [top-level link type id values to unload before
    writing]}. skipped: ["link name: reason"]."""
    out, skipped, by_id = [], [], {}
    host_target, reason = opener.current_target(host)
    if host_target is None:
        raise ValueError(reason)
    out.append({u"label": host_target["label"], u"target": host_target, u"host": True,
                u"doc": host, u"link_types": []})
    by_id[target_id(host_target)] = out[0]
    loaded = opener._loaded_link_docs(host)
    for lt in FilteredElementCollector(host).OfClass(RevitLinkType):
        name = u"?"
        try:
            name = to_text(revit_utils.element_name(lt)) or u"(unnamed link)"
            ldoc = loaded.get(revit_utils.id_value(lt.Id))
            target, reason = None, None
            if ldoc is not None:
                target = opener._target_from_doc(ldoc, name)
            if target is None:
                target, reason = opener._target_from_reference(host, lt, name)
            if target is None:
                skipped.append(u"{0}: {1}".format(name, reason or u"couldn't find its file"))
                continue
            tid = target_id(target)
            m = by_id.get(tid)
            if m is None:
                m = {u"label": target["label"], u"target": target, u"host": False,
                     u"doc": ldoc or _linked_doc_for(app, target), u"link_types": []}
                by_id[tid] = m
                out.append(m)
            elif m[u"host"]:
                continue  # the host linked into itself (or a link of it): nothing to unload
            root = _root_id(lt)
            if root not in m[u"link_types"]:
                m[u"link_types"].append(root)
        except Exception as ex:
            skipped.append(u"{0}: couldn't read the link ({1}: {2})".format(
                name, type(ex).__name__, to_text(ex)))
    result = [out[0]] + sorted(out[1:], key=lambda m: m[u"label"].lower())
    used = set()
    for m in result:  # labels name the grid columns, so they must differ
        label, n = m[u"label"], 2
        while label.lower() in used:
            label = u"{0} ({1})".format(m[u"label"], n)
            n += 1
        used.add(label.lower())
        m[u"label"] = label
    return result, skipped


def _loaded_type_ids(host, ids):
    out = []
    for i in ids:
        try:
            eid = ElementId(i)
        except Exception:
            eid = ElementId(int(i))  # api-ok: 2023 fallback
        try:
            if RevitLinkType.IsLoaded(host, eid):
                out.append(eid)
        except Exception:
            out.append(eid)
    return out


def unload(host, type_ids, log):
    """Unload the given (top-level) link types so their files can be opened.
    Workshared host: "unload for me" only, nothing changes for anyone else.
    Returns the state restore() needs."""
    ids = _loaded_type_ids(host, type_ids)
    state = {u"local": [], u"global": []}
    if not ids:
        return state
    if host.IsWorkshared:
        for eid in ids:
            name = u"link ID {0}".format(revit_utils.id_value(eid))
            try:
                lt = host.GetElement(eid)
                name = to_text(revit_utils.element_name(lt))
                lt.UnloadLocally(None)
                state[u"local"].append(eid)
            except Exception as ex:
                log.warn(u"Couldn't unload {0} for you only ({1}: {2}); it will be "
                         u"skipped if still loaded as a link.".format(
                             name, type(ex).__name__, to_text(ex)))
        if state[u"local"]:
            log.info(u"Unloaded {0} link(s) for you only, to change their files.".format(
                len(state[u"local"])))
        return state
    for eid in ids:
        lt = host.GetElement(eid)
        try:
            lt.Unload(None)
            state[u"global"].append(eid)
        except Exception as ex:
            log.warn(u"Couldn't unload {0} ({1}: {2}).".format(
                to_text(revit_utils.element_name(lt)), type(ex).__name__, to_text(ex)))
    if state[u"global"]:
        log.info(u"Unloaded {0} link(s) to change their files.".format(len(state[u"global"])))
    return state


def restore(host, state, log):
    """Load the links unload() unloaded again (they now show the new values)."""
    if state.get(u"local"):
        loaded = 0
        for eid in state[u"local"]:
            name = u"link ID {0}".format(revit_utils.id_value(eid))
            try:
                lt = host.GetElement(eid)
                name = to_text(revit_utils.element_name(lt))
                lt.RevertLocalUnloadStatus()
                loaded += 1
            except Exception as ex:
                log.warn(u"Couldn't reload {0} ({1}: {2}). Reload it in Manage Links.".format(
                    name, type(ex).__name__, to_text(ex)))
        if loaded:
            log.info(u"Links loaded again.")
    for eid in state.get(u"global", []):
        lt = host.GetElement(eid)
        try:
            lt.Load()
        except Exception as ex:
            log.warn(u"Couldn't load {0} again ({1}: {2}). Reload it in Manage Links.".format(
                to_text(revit_utils.element_name(lt)), type(ex).__name__, to_text(ex)))
    if state.get(u"global"):
        log.info(u"Links loaded again.")
