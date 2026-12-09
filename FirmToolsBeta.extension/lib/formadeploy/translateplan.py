# -*- coding: utf-8 -*-
"""Translation copies: which Forma cloud models to copy, and the run record.

Pure Python, no Revit; the Revit side is translator.py. See D90.

A run starts from the open host model (usually the G / sheets model). The
host and every cloud model it links, including links inside those links, are
copied with their names unchanged into one new Forma folder. The copies are
then relinked to each other, so text that comes through links (room names,
tags of linked elements) is the translated text, and every link keeps its
placement, so exports line up with the original set.

The link graph is a dict of model key -> node:
    {"key", "model_guid", "project_guid", "name", "links", "local_links", "problems"}
"links" is None until that model's own links have been read.
"""
import datetime
import io
import json
import os
import re

RECORD_VERSION = 1

PENDING = "pending"     # not copied yet
COPIED = "copied"       # copy is in the new folder, links not repointed yet
DONE = "done"           # copied and its links point at the copies
FAILED = "failed"       # see "error"; a copy may exist (then "copy" is set)
LEFT_OUT = "left out"   # unticked in the preview; links to it stay on the original


def model_key(guid):
    return (guid or "").strip().strip("{}").lower()


def clean_name(name):
    """Cloud model name as shown in Forma, without .rvt."""
    name = (name or "").strip()
    if name.lower().endswith(".rvt"):
        name = name[:-4]
    return name.strip()


# --- Link graph ------------------------------------------------------------

def add_model(graph, model_guid, project_guid, name):
    key = model_key(model_guid)
    node = graph.get(key)
    if node is None:
        node = {"key": key, "model_guid": key, "project_guid": model_key(project_guid),
                "name": clean_name(name), "links": None, "local_links": [], "problems": [],
                "unresolved": []}
        graph[key] = node
    elif not node["name"] and name:
        node["name"] = clean_name(name)
    return node


def set_links(graph, key, cloud_links, local_links=(), problems=(), by_name=()):
    """Record what one model links. cloud_links: (model_guid, project_guid, name) tuples.
    local_links: paths of Revit links that aren't cloud models. problems: text.
    by_name: names of cloud links whose model couldn't be identified (an unloaded link to
    an Autodesk Docs model carries no path); resolve_names() matches them later."""
    node = graph[key]
    keys = []
    for guid, project, name in cloud_links:
        child = add_model(graph, guid, project, name)
        if child["key"] != key and child["key"] not in keys:
            keys.append(child["key"])
    node["links"] = keys
    node["local_links"] = sorted(set(local_links))
    node["problems"] = list(problems)
    node["unresolved"] = _unique([clean_name(n) for n in by_name if clean_name(n)])


def resolve_names(graph, root):
    """Match links known only by name to models identified elsewhere in the set (same
    cloud model name). Unmatched names stay in node["unresolved"]. Returns how many matched."""
    matched = 0
    changed = True
    while changed:
        changed = False
        by_name = dict((graph[k]["name"].lower(), k) for k in reachable(graph, root)
                       if graph[k]["name"])
        for k in reachable(graph, root):
            node = graph[k]
            left = []
            for name in node.get("unresolved") or []:
                hit = by_name.get(name.lower())
                if hit is None:
                    left.append(name)
                    continue
                if hit != k and hit not in node["links"]:
                    node["links"].append(hit)
                    changed = True
                matched += 1
            node["unresolved"] = left
    return matched


_GUID_RE = re.compile(
    r"^\{?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\}?$")


def guids_from_info(info):
    """(model_guid, project_guid) from an external resource's reference information
    (a dict of text), or None. The key names aren't documented, so this looks for GUID
    values under keys that mention model and project (unverified)."""
    model = project = None
    for k in sorted(info):
        v = (info[k] or "").strip()
        if not _GUID_RE.match(v):
            continue
        low = k.lower()
        if "project" in low and project is None:
            project = model_key(v)
        elif "model" in low and model is None:
            model = model_key(v)
    if model and project:
        return model, project
    return None


def reachable(graph, root):
    """Keys of the root and everything it links, at any depth, root first."""
    seen, stack = [], [root]
    while stack:
        key = stack.pop()
        if key in seen or key not in graph:
            continue
        seen.append(key)
        for child in reversed(graph[key]["links"] or []):
            stack.append(child)
    return seen


def unscanned(graph, root):
    """Models in the set whose own links haven't been read yet."""
    return [k for k in reachable(graph, root) if graph[k]["links"] is None]


def linked_into(graph, root):
    """key -> names of the models in the set that link it."""
    keys = reachable(graph, root)
    out = dict((k, []) for k in keys)
    for k in keys:
        for child in graph[k]["links"] or []:
            if child in out and graph[k]["name"] not in out[child]:
                out[child].append(graph[k]["name"])
    return out


def copy_set(graph, root):
    """The models to copy: the open (host) model, every model it links, and every model
    loaded in its session (links attached inside its links, which show on its sheets).
    Reachable order, host first."""
    direct = set(graph[root]["links"] or [])
    return [k for k in reachable(graph, root)
            if k == root or k in direct or graph[k].get("loaded")]


def outside(graph, root):
    """Models linked only inside other models of the set (not by the host, not loaded in its
    session). Not copied: links to them are unloaded in the copies and reported."""
    keep = set(copy_set(graph, root))
    return [k for k in reachable(graph, root) if k not in keep]


def review(graph, root):
    """(rows, notes, blocking, outside_rows) for the preview, for the copy set.
    rows: [model, linked into, links it has, note]; outside_rows: [model, linked into]."""
    keys = copy_set(graph, root)
    parents = linked_into(graph, root)
    root_project = graph[root]["project_guid"]
    rows, notes, blocking = [], [], []

    by_name = {}
    for k in keys:
        by_name.setdefault(graph[k]["name"].lower(), []).append(k)
    for name, ks in sorted(by_name.items()):
        if not name:
            blocking.append("{0} linked model(s) have no name; can't copy them with the same "
                            "name.".format(len(ks)))
        elif len(ks) > 1:
            blocking.append("{0} different cloud models are named {1}. One folder can't hold "
                            "both copies with the same name.".format(len(ks), graph[ks[0]]["name"]))

    for k in keys:
        node = graph[k]
        bits = []
        if k == root:
            bits.append("open model")
        if node["project_guid"] != root_project:
            bits.append("from another ACC project")
            notes.append("{0} is in another ACC project. Its copy still goes in the new "
                         "folder.".format(node["name"]))
        for path in node["local_links"]:
            bits.append("has a local link")
            notes.append("{0} links {1}, which isn't a cloud model. That link is left pointing "
                         "at the original file.".format(node["name"], path))
        for problem in node["problems"]:
            bits.append("link not read")
            notes.append("{0}: {1}".format(node["name"], problem))
        for name in node.get("unresolved") or []:
            bits.append("link not identified")
            notes.append("{0} links {1}, which couldn't be identified (not loaded). Step 2 "
                         "checks it again and lists it in the report.".format(
                             node["name"], name))
        rows.append([node["name"],
                     "(open model)" if k == root else ", ".join(parents[k]),
                     "not read" if node["links"] is None else str(len(node["links"])),
                     "; ".join(_unique(bits))])
    outside_rows = [[graph[k]["name"], ", ".join(parents[k])] for k in outside(graph, root)]
    return rows, notes, blocking, outside_rows


def _unique(items):
    out = []
    for it in items:
        if it not in out:
            out.append(it)
    return out


def left_out_notes(graph, root, ticked):
    """Ticked models that link an unticked one: those links stay on the original."""
    ticked = set(ticked)
    in_set = set(copy_set(graph, root))
    notes = []
    for k in copy_set(graph, root):
        if k not in ticked:
            continue
        for child in graph[k]["links"] or []:
            if child in in_set and child not in ticked:
                notes.append("{0} keeps its link to the ORIGINAL {1} (left out).".format(
                    graph[k]["name"], graph[child]["name"]))
    return notes


# --- Run record ------------------------------------------------------------

def build_record(graph, root, ticked, project_id, folder_urn, region, label="", now=None):
    ticked = set(ticked)
    if root not in ticked:
        raise ValueError("The open model itself must be copied.")
    models = []
    for k in copy_set(graph, root):
        node = graph[k]
        models.append({
            "key": k, "name": node["name"], "model_guid": node["model_guid"],
            "project_guid": node["project_guid"], "links": list(node["links"] or []),
            "status": PENDING if k in ticked else LEFT_OUT, "copy": None, "error": None})
    return {"version": RECORD_VERSION, "tool": "translation copy",
            "created": (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M:%S"),
            "host": root, "region": region,
            "target": {"project_id": model_key(project_id), "folder_urn": folder_urn,
                       "label": label or folder_urn},
            "models": models}


def to_copy(record):
    """Models still to copy. A model whose copy exists is never copied again."""
    return [m for m in record["models"] if m["status"] != LEFT_OUT and not m.get("copy")]


def to_relink(record):
    return [m for m in record["models"] if m.get("copy") and m["status"] != DONE]


def copy_for(record, model_guid):
    """The copy (dict with project_guid, model_guid) that replaces this source, or None."""
    key = model_key(model_guid)
    for m in record["models"]:
        if m["key"] == key:
            return m.get("copy")
    return None


def is_copy_guid(record, model_guid):
    """Whether this GUID is one of the copies the run made."""
    key = model_key(model_guid)
    return any((m.get("copy") or {}).get("model_guid") == key for m in record["models"])


def relink_again(record):
    """Send every finished copy back through the link pass (e.g. to fix loaded/unloaded
    links). Returns how many."""
    n = 0
    for m in record["models"]:
        if m["status"] == DONE:
            m["status"] = COPIED
            n += 1
    return n


def left_out(record):
    return [m for m in record["models"] if m["status"] == LEFT_OUT]


def include_left_out(record, keys):
    """Copy models that were left out in step 1, in a later step 2 run. They go back to
    pending, and every finished copy that links one of them goes back through the link pass,
    so its link moves from the original to the new copy. A model whose links weren't read
    (no "links" list) is rechecked too. Returns (added names, rechecked names)."""
    keys = set(model_key(k) for k in keys)
    added = []
    for m in record["models"]:
        if m["status"] == LEFT_OUT and m["key"] in keys:
            m["status"] = PENDING
            m["error"] = None
            added.append(m["name"])
    rechecked = []
    if added:
        for m in record["models"]:
            if m["status"] != DONE:
                continue
            links = m.get("links")
            if links is None or keys.intersection(links):
                m["status"] = COPIED
                rechecked.append(m["name"])
    return added, rechecked


def key_for_name(record, name):
    """Source key of the model in the record with this cloud name, or None."""
    name = clean_name(name).lower()
    for m in record["models"]:
        if m["name"].lower() == name:
            return m["key"]
    return None


def status_of(record, model_guid):
    """Status of a source model in the record, or None if it isn't in the set."""
    key = model_key(model_guid)
    for m in record["models"]:
        if m["key"] == key:
            return m["status"]
    return None


def is_finished(record):
    return all(m["status"] in (DONE, LEFT_OUT) for m in record["models"])


# --- Link report (one row per link a person should look at) ----------------

REPORT_COLUMNS = ["Copy", "Link", "Outcome", "Loaded in the original", "What to do"]
UNLOADED_OUTSIDE = "Unloaded: not in the copy set"
ON_ORIGINAL_LEFT_OUT = "Still on the original: left out"
ON_ORIGINAL_LOCAL = "Still on the original: local file"
NOT_IDENTIFIED = "Not identified"
KEPT_UNLOADED = "Unloaded, as in the original"
RELINK_FAILED = "Relink failed"

_TODO = {
    UNLOADED_OUTSIDE: "Linked in this model but not in the host model, so it wasn't copied. "
                      "If this model's sheets show it, reload it (from the original, or from "
                      "a translated copy if one is made).",
    ON_ORIGINAL_LEFT_OUT: "You left this model out of the copy set; the link still shows the "
                          "original. Repoint it if a translated copy is made later.",
    ON_ORIGINAL_LOCAL: "Not a cloud model; the link still points at the original file.",
    NOT_IDENTIFIED: "Couldn't tell which model this is; left as it was. Check it in Manage "
                    "Links.",
    KEPT_UNLOADED: "It was unloaded in the original too. Nothing to do.",
    RELINK_FAILED: "See the log. Fix it, then run step 2 again on the same record.",
}


def report_row(copy_name, link_name, outcome, loaded_in_original):
    """loaded_in_original: True, False or None (not known)."""
    loaded = {True: "Yes", False: "No"}.get(loaded_in_original, "Not known")
    return [copy_name, clean_name(link_name), outcome, loaded, _TODO.get(outcome, "")]


def loaded_in_original(model, link_name):
    """From the unloaded links recorded when the original was opened; None if not recorded."""
    unloaded = model.get("unloaded_links")
    if unloaded is None:
        return None
    return clean_name(link_name).lower() not in set(n.lower() for n in unloaded)


def report_rows(record):
    rows = []
    for m in record["models"]:
        rows.extend(m.get("report") or [])
    return rows


def report_path_for(path):
    return path[:-5] + "_links_report.csv" if path.lower().endswith(".json") \
        else path + "_links_report.csv"


def write_report(record, path):
    """CSV for Excel (UTF-8 with BOM). Returns the number of rows."""
    rows = report_rows(record)
    lines = [REPORT_COLUMNS] + rows

    def cell(v):
        v = u"{0}".format(v)
        if any(c in v for c in u',"\n\r'):
            v = u'"' + v.replace(u'"', u'""') + u'"'
        return v
    # One write: IronPython's utf-8-sig adds a BOM on every write() call.
    with io.open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(u"".join(u",".join(cell(v) for v in line) + u"\r\n" for line in lines))
    return len(rows)


def summary_rows(record):
    return [[m["name"], m["status"], (m.get("copy") or {}).get("model_guid", ""),
             m.get("error") or ""] for m in record["models"]]


def record_path(folder, host_name, now=None):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", clean_name(host_name)) or "model"
    name = re.sub(r"\s+", "_", name)[:60]
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%d_%H%M%S")
    base = os.path.join(folder, "{0}_translation_copy_{1}".format(name, stamp))
    path, n = base + ".json", 2
    while os.path.exists(path):
        path = "{0}_{1}.json".format(base, n)
        n += 1
    return path


def log_path_for(path):
    return path[:-5] + "_log.txt" if path.lower().endswith(".json") else path + "_log.txt"


def save(record, path):
    # ensure_ascii=False for IronPython (see manifest.save). Written as UTF-8.
    text = json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False)
    if not isinstance(text, type(u"")):
        text = text.decode("utf-8")
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    if os.path.exists(path):
        os.remove(path)
    os.rename(tmp, path)


def load(path):
    with io.open(path, "r", encoding="utf-8") as f:
        record = json.loads(f.read())
    if record.get("tool") != "translation copy":
        raise ValueError("That isn't a translation copy record.")
    if record.get("version") != RECORD_VERSION:
        raise ValueError("Record version {0} isn't supported (expected {1}).".format(
            record.get("version"), RECORD_VERSION))
    return record
