# -*- coding: utf-8 -*-
"""Upgrade QA Compare (D92): what changed between two audit runs of the same models,
e.g. before and after a Revit upgrade. Pure Python: reads and writes the run's JSON
records; upgradecollect (Revit API) makes them.

A model record (one JSON file per model in an UpgradeQA_<date>_<time> run folder):
  {"format": 1, "label", "source", "revit": "2023", "read_at", "worksets_closed": bool,
   "counts": {category: n},              every model element, system families included
   "families": [element],                model family instances (loadable and in-place)
   "dimensions": [element], "tags": [element], "texts": [element],
   "sheets": [sheet], "schedules": [schedule], "spaces": [space],
   "links": linkcollect record or None,  (see linkcheck)
   "warnings": [{"guid", "text"}],
   "errors": {section: error text}}     sections that couldn't be read
Elements are matched by UniqueId ("uid"), which an upgrade keeps. Each element has
"uid", "id" and the fields listed in AREAS. Points are [x, y, z] in feet, internal
coordinates (an upgrade shouldn't move anything, so shared coordinates aren't needed).
  sheet:    {"uid", "number", "name", "viewports": [{"uid", "view", "origin", "center"}]}
            origin: the view-to-sheet transform's origin (compared); center: the outline's
            center, which follows the view's extents (only used for older runs)
  schedule: {"uid", "name", "rows": ["cell<TAB>cell...", ...]}  (body rows as shown)
  space:    {"uid", "id", "category", "number", "name", "area", "perimeter", "volume"}
"""
import datetime
import io
import json
import os
import re

from . import linkcheck
# IronPython's json.dumps fails on long ids and non-ASCII text (e.g. a section sign
# in a text note); the dashboard's writer handles both and already works in Revit.
from .dashboard import to_json
from .csvio import to_text

FORMAT = 1
RUN_PREFIX = u"UpgradeQA_"
COMPARE_PREFIX = u"UpgradeCompare_"
RUN_FILE = u"run.json"
LOG_FILE = u"upgrade_qa_log.txt"

# D92: nothing should move in an upgrade. Not zero: Revit stores floating point values.
POS_TOL = 0.001    # feet (about 1/64"): positions, lengths, dimension values
ANG_TOL = 0.001    # degrees: rotation, true north
AREA_TOL = 0.001   # square / cubic feet: rooms and areas (shown, Check only)

PROBLEM = linkcheck.PROBLEM
CHECK = linkcheck.CHECK

# Element areas: record key, label, category field (or a fixed name), type field, fields.
# Field kinds: exact, point, points, number, numbers, angle.
AREAS = [
    {"key": "families", "label": u"Family instances", "category": "category",
     "type": "type", "name": ("family", "type"),
     "fields": [("category", "exact"), ("family", "exact"), ("type", "exact"),
                ("level", "exact"), ("host", "exact"), ("facing_flipped", "exact"),
                ("hand_flipped", "exact"), ("mirrored", "exact"), ("point", "point"),
                ("curve", "points"), ("rotation", "angle")]},
    {"key": "dimensions", "label": u"Dimensions", "category": None, "fixed": u"Dimensions",
     "type": "type", "name": ("view",),
     "fields": [("type", "exact"), ("view", "exact"), ("refs", "exact"),
                ("overrides", "exact"), ("values", "numbers"), ("position", "point")]},
    {"key": "tags", "label": u"Tags", "category": "category", "type": "type",
     "name": ("view",),
     "fields": [("type", "exact"), ("view", "exact"), ("tagged", "exact"), ("text", "exact"),
                ("leader", "exact"), ("head", "point")]},
    {"key": "texts", "label": u"Text notes", "category": None, "fixed": u"Text Notes",
     "type": "type", "name": ("view",),
     "fields": [("type", "exact"), ("view", "exact"), ("text", "exact"),
                ("width", "number"), ("position", "point")]},
]
MOVE_KINDS = ("point", "points", "angle")


# --- Run folders and records --------------------------------------------------------
def safe_name(label):
    """A file name for a model label."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', u"_", to_text(label)).strip(u" .")
    return name or u"model"


def save_record(folder, record):
    """Write one model record; returns the file name."""
    base = safe_name(record["label"])
    name, i = base + u".json", 2
    while os.path.exists(os.path.join(folder, name)):
        name = u"{0}_{1}.json".format(base, i)
        i += 1
    with io.open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(to_json(record))
    return name


def save_run(folder, models, failures, now=None):
    """run.json: what's in the run. models: [{"label", "file", "revit"}]."""
    now = now or datetime.datetime.now()
    data = {"format": FORMAT, "created": now.strftime("%Y-%m-%d %H:%M:%S"),
            "models": models,
            "failures": [{"label": l, "error": e} for l, e, _ in failures]}
    with io.open(os.path.join(folder, RUN_FILE), "w", encoding="utf-8") as f:
        f.write(to_json(data))


def is_run(folder):
    return os.path.isfile(os.path.join(folder, RUN_FILE))


def find_runs(folder):
    """Run folders: the folder itself, or the run folders directly in it, oldest first
    (names end in the date and time)."""
    if is_run(folder):
        return [folder]
    out = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isdir(path) and is_run(path):
            out.append(path)
    return out


def _read_json(path):
    with io.open(path, "r", encoding="utf-8-sig") as f:
        return json.loads(f.read())


def load_run(folder):
    """(run info, [model records])."""
    info = _read_json(os.path.join(folder, RUN_FILE))
    records = []
    for m in info.get("models", []):
        path = os.path.join(folder, m["file"])
        if os.path.isfile(path):
            records.append(_read_json(path))
    return info, records


# --- Pairing models ------------------------------------------------------------------
_YEAR = re.compile(r"(?<=_)(19|20)\d\d(?=_|$)")


def model_key(label):
    """A model's name with the Revit year taken out, so PN123456_A_2023_ARCH and
    PN123456_A_2026_ARCH pair up. Lower case, no .rvt/.rte."""
    name = to_text(label).strip()
    if name.lower().endswith((u".rvt", u".rte")):
        name = name[:-4]
    return _YEAR.sub(u"", name).replace(u"__", u"_").strip(u"_").lower()


def pair_models(before, after):
    """([(before, after)], [before only], [after only]). A name that two models in one
    run share can't be paired; those go in the 'only' lists."""
    def index(records):
        out, dup = {}, set()
        for r in records:
            k = model_key(r["label"])
            if k in out:
                dup.add(k)
            out[k] = r
        return out, dup
    b, bdup = index(before)
    a, adup = index(after)
    bad = bdup | adup
    pairs = [(b[k], a[k]) for k in sorted(b) if k in a and k not in bad]
    paired = set(k for k in b if k in a and k not in bad)
    only_b = [r for r in before if model_key(r["label"]) not in paired]
    only_a = [r for r in after if model_key(r["label"]) not in paired]
    return pairs, only_b, only_a


# --- Comparing values ----------------------------------------------------------------
def _num(v):
    """A float, or None. IronPython's float(None) raises a .NET NullReferenceException
    (SystemError), not TypeError, so check None first and catch everything."""
    if v is None or v == u"" or isinstance(v, bool):
        return None
    try:
        return float(v)
    except Exception:
        return None


def point_moved(a, b, tol=POS_TOL):
    """Distance a point moved, if more than tol; else None. A point that appears or
    disappears counts as moved (distance None -> returns -1)."""
    if not a and not b:
        return None
    if not a or not b:
        return -1.0
    d = linkcheck.distance(a, b)
    return d if d > tol else None


def points_moved(a, b, tol=POS_TOL):
    if not a and not b:
        return None
    if not a or not b or len(a) != len(b):
        return -1.0
    d = linkcheck.max_offset(a, b)
    return d if d is not None and d > tol else None


def number_changed(a, b, tol=POS_TOL):
    x, y = _num(a), _num(b)
    if x is None and y is None:
        return False
    if x is None or y is None:
        return True
    return abs(x - y) > tol


def numbers_changed(a, b, tol=POS_TOL):
    a, b = list(a or []), list(b or [])
    if len(a) != len(b):
        return True
    return any(number_changed(x, y, tol) for x, y in zip(a, b))


def angle_changed(a, b, tol=ANG_TOL):
    x, y = _num(a), _num(b)
    if x is None and y is None:
        return False
    if x is None or y is None:
        return True
    return linkcheck.angle_diff(x, y) > tol


def fmt(value):
    """Short text for a value in a finding."""
    if value is None or value == u"" or value == []:
        return u""
    if isinstance(value, bool):
        return u"Yes" if value else u"No"
    if isinstance(value, float):
        return u"{0:.4f}".format(value).rstrip(u"0").rstrip(u".")
    if isinstance(value, (list, tuple)):
        return u"(" + u", ".join(fmt(v) for v in value) + u")"
    return to_text(value)


def field_change(kind, a, b):
    """(moved, changed, distance) for one field."""
    if kind == "exact":
        return False, a != b, None
    if kind == "point":
        d = point_moved(a, b)
        return d is not None, False, d
    if kind == "points":
        d = points_moved(a, b)
        return d is not None, False, d
    if kind == "angle":
        return angle_changed(a, b), False, None
    if kind == "number":
        return False, number_changed(a, b), None
    if kind == "numbers":
        return False, numbers_changed(a, b), None
    raise ValueError(kind)


# --- Findings ------------------------------------------------------------------------
FINDING_HEADERS = ["Level", "Model", "Area", "Category", "Type", "Element", "ElementId",
                   "Check", "Before", "After", "Message"]
SUMMARY_HEADERS = ["Model", "Area", "Category", "Type", "Before", "After", "Missing", "New",
                   "Moved", "Changed"]
COUNT_HEADERS = ["Model", "Category", "Before", "After", "Difference"]


def finding(level, model, area, check, message, category=u"", type_=u"", element=u"",
            element_id=None, before=u"", after=u""):
    return {"level": level, "model": model, "area": area, "category": category,
            "type": type_, "element": element, "id": element_id, "check": check,
            "before": before, "after": after, "message": message}


def _category(area, el):
    return to_text(el.get(area["category"])) if area.get("category") else area["fixed"]


def _name(area, el):
    return u" : ".join(to_text(el.get(f)) for f in area["name"] if el.get(f) not in (None, u""))


def unstable_links(before, after):
    """Names (model_key) of links that weren't loaded the same way in both runs. Tags and
    dimensions on elements in such a link can read as moved or changed when they aren't."""
    def status(record):
        links = (record or {}).get("links") or {}
        return dict((model_key(l["name"]), (to_text(l["name"]), to_text(l.get("status"))))
                    for l in links.get("links") or [])
    b, a = status(before), status(after)
    out = {}
    for k in set(b) | set(a):
        bs = b.get(k, (u"", u""))[1]
        as_ = a.get(k, (u"", u""))[1]
        if bs != as_:
            out[k] = (a.get(k) or b.get(k))[0]
    return out


def link_instances(record):
    """{link instance element id (int): link name} from a record's links data."""
    out = {}
    links = (record or {}).get("links") or {}
    for l in links.get("links") or []:
        for i in l.get("instances") or []:
            try:
                out[int(i.get("id"))] = to_text(l["name"])
            except (TypeError, ValueError):
                pass
    return out


def _uid_element_id(uid):
    """The element id at the end of a UniqueId (its last part is the id in hex)."""
    try:
        return int(to_text(uid).rsplit(u"-", 1)[1], 16)
    except Exception:
        return None


def link_refs(el, instances=None):
    """Links an element references: its link_refs, or for runs made before those were
    recorded, the links its tagged elements are (tags on linked elements list the link)."""
    if el.get("link_refs") is not None:
        return list(el["link_refs"])
    out = []
    for uid in el.get("tagged") or []:
        name = (instances or {}).get(_uid_element_id(uid))
        if name:
            out.append(name)
    return out


def compare_elements(model, area, before, after, unstable=None, instances=None):
    """(findings, summary rows) for one element area of one model pair. unstable:
    unstable_links(); moves and changes of elements that reference those links are Check,
    not Problem, because the link wasn't loaded the same way in both runs."""
    unstable = unstable or {}
    out = []
    stats = {}

    def stat(el):
        k = (_category(area, el), to_text(el.get(area["type"])))
        if k not in stats:
            stats[k] = {"before": 0, "after": 0, "missing": 0, "new": 0, "moved": 0,
                        "changed": 0}
        return stats[k]

    def add(level, el, check, message, b=u"", a=u"", other=None):
        refs = link_refs(el, instances) + (link_refs(other, instances) if other else [])
        names = [unstable[model_key(n)] for n in refs if model_key(n) in unstable]
        if names and level == PROBLEM:
            level = CHECK
            message += (u" It references {0}, which wasn't loaded the same way in both runs: "
                        u"load the same links for both runs to check it.".format(
                            u", ".join(sorted(set(names)))))
        out.append(finding(level, model, area["label"], check, message, _category(area, el),
                           to_text(el.get(area["type"])), _name(area, el), el.get("id"), b, a))

    b_by = dict((e["uid"], e) for e in before or [] if e.get("uid"))
    a_by = dict((e["uid"], e) for e in after or [] if e.get("uid"))
    for e in before or []:
        stat(e)["before"] += 1
    for e in after or []:
        stat(e)["after"] += 1

    for uid in sorted(b_by):
        b = b_by[uid]
        a = a_by.get(uid)
        if a is None:
            stat(b)["missing"] += 1
            add(PROBLEM, b, u"Missing", u"In the earlier run but not the later one.")
            continue
        moved, changed = [], []
        for field, kind in area["fields"]:
            m, c, d = field_change(kind, b.get(field), a.get(field))
            if m:
                moved.append((field, d))
            if c:
                changed.append(field)
        if moved:
            stat(a)["moved"] += 1
            dists = [d for _, d in moved if d is not None and d >= 0]
            how = (u"Moved {0} ft".format(fmt(max(dists))) if dists else u"Moved or rotated")
            fields = u", ".join(f for f, _ in moved)
            add(PROBLEM, a, u"Moved", u"{0} ({1}).".format(how, fields),
                fmt(b.get(moved[0][0])), fmt(a.get(moved[0][0])), b)
        if changed:
            stat(a)["changed"] += 1
            for field in changed:
                add(PROBLEM, a, u"Changed: {0}".format(field),
                    u"{0} changed.".format(field), fmt(b.get(field)), fmt(a.get(field)), b)
    for uid in sorted(a_by):
        if uid not in b_by:
            stat(a_by[uid])["new"] += 1
            add(CHECK, a_by[uid], u"New", u"In the later run but not the earlier one.")

    rows = []
    for (cat, typ) in sorted(stats, key=lambda k: (k[0].lower(), k[1].lower())):
        s = stats[(cat, typ)]
        rows.append([model, area["label"], cat, typ, s["before"], s["after"], s["missing"],
                     s["new"], s["moved"], s["changed"]])
    return out, rows


def compare_counts(model, before, after):
    """(findings, count rows) for element counts per model category."""
    before, after = before or {}, after or {}
    out, rows = [], []
    for cat in sorted(set(before) | set(after), key=lambda c: c.lower()):
        b, a = int(before.get(cat, 0)), int(after.get(cat, 0))
        rows.append([model, cat, b, a, a - b])
        if a < b:
            out.append(finding(PROBLEM, model, u"Counts", u"Fewer elements",
                               u"{0} fewer {1} element(s).".format(b - a, cat), cat,
                               before=b, after=a))
        elif a > b:
            out.append(finding(CHECK, model, u"Counts", u"More elements",
                               u"{0} more {1} element(s).".format(a - b, cat), cat,
                               before=b, after=a))
    return out, rows


def compare_sheets(model, before, after):
    out = []
    area = u"Sheets"
    b_by = dict((s["uid"], s) for s in before or [])
    a_by = dict((s["uid"], s) for s in after or [])
    for uid in sorted(b_by):
        b = b_by[uid]
        label = u"{0} - {1}".format(to_text(b.get("number")), to_text(b.get("name")))
        a = a_by.get(uid)
        if a is None:
            out.append(finding(PROBLEM, model, area, u"Missing", u"Sheet missing.",
                               u"Sheets", element=label))
            continue
        for field in ("number", "name"):
            if b.get(field) != a.get(field):
                out.append(finding(PROBLEM, model, area, u"Changed: " + field,
                                   u"Sheet {0} changed.".format(field), u"Sheets",
                                   element=label, before=fmt(b.get(field)),
                                   after=fmt(a.get(field))))
        bv = dict((v["uid"], v) for v in b.get("viewports") or [])
        av = dict((v["uid"], v) for v in a.get("viewports") or [])
        for vid in sorted(bv):
            v = bv[vid]
            w = av.get(vid)
            el = u"{0} on {1}".format(to_text(v.get("view")), label)
            if w is None:
                out.append(finding(PROBLEM, model, u"Viewports", u"Missing",
                                   u"Viewport no longer on the sheet.", u"Viewports",
                                   element=el))
                continue
            if v.get("view") != w.get("view"):
                out.append(finding(PROBLEM, model, u"Viewports", u"Changed: view",
                                   u"Viewport shows a different view.", u"Viewports",
                                   element=el, before=fmt(v.get("view")),
                                   after=fmt(w.get("view"))))
            # Compare where the view lands on the sheet (origin). Runs from before 2026-12-09
            # only have the box center, which shifts with the view's extents: Check, not Problem.
            key = u"origin" if v.get("origin") and w.get("origin") else u"center"
            d = point_moved(v.get(key), w.get(key))
            if d is not None:
                out.append(finding(PROBLEM if key == u"origin" else CHECK, model, u"Viewports",
                                   u"Moved", u"Viewport moved on the sheet{0}{1}.".format(
                                       u" {0} ft".format(fmt(d)) if d >= 0 else u"",
                                       u"" if key == u"origin" else
                                       u" (outline center only; may just be the view's "
                                       u"extents: audit again for an exact check)"),
                                   u"Viewports", element=el, before=fmt(v.get(key)),
                                   after=fmt(w.get(key))))
        for vid in sorted(av):
            if vid not in bv:
                out.append(finding(CHECK, model, u"Viewports", u"New",
                                   u"Viewport added to the sheet.", u"Viewports",
                                   element=u"{0} on {1}".format(
                                       to_text(av[vid].get("view")), label)))
    for uid in sorted(a_by):
        if uid not in b_by:
            s = a_by[uid]
            out.append(finding(CHECK, model, area, u"New", u"Sheet added.", u"Sheets",
                               element=u"{0} - {1}".format(to_text(s.get("number")),
                                                           to_text(s.get("name")))))
    return out


def compare_schedules(model, before, after):
    out = []
    b_by = dict((s["uid"], s) for s in before or [])
    a_by = dict((s["uid"], s) for s in after or [])
    for uid in sorted(b_by):
        b = b_by[uid]
        a = a_by.get(uid)
        name = to_text(b.get("name"))
        if a is None:
            out.append(finding(PROBLEM, model, u"Schedules", u"Missing", u"Schedule missing.",
                               u"Schedules", element=name))
            continue
        if b.get("name") != a.get("name"):
            out.append(finding(PROBLEM, model, u"Schedules", u"Changed: name",
                               u"Schedule renamed.", u"Schedules", element=name,
                               before=name, after=fmt(a.get("name"))))
        br, ar = list(b.get("rows") or []), list(a.get("rows") or [])
        if br != ar:
            differ = [i for i in range(max(len(br), len(ar)))
                      if i >= len(br) or i >= len(ar) or br[i] != ar[i]]
            first = differ[0]
            out.append(finding(
                PROBLEM, model, u"Schedules", u"Changed: values",
                u"{0} row(s) differ ({1} rows before, {2} after); first at row {3}.".format(
                    len(differ), len(br), len(ar), first + 1), u"Schedules", element=name,
                before=br[first] if first < len(br) else u"",
                after=ar[first] if first < len(ar) else u""))
    for uid in sorted(a_by):
        if uid not in b_by:
            out.append(finding(CHECK, model, u"Schedules", u"New", u"Schedule added.",
                               u"Schedules", element=to_text(a_by[uid].get("name"))))
    return out


def compare_spaces(model, before, after):
    """Rooms, areas and spaces. Value changes are Check: Revit's room calculation
    changed to be more accurate, so differences are expected (D92)."""
    out = []
    b_by = dict((s["uid"], s) for s in before or [])
    a_by = dict((s["uid"], s) for s in after or [])
    for uid in sorted(b_by):
        b = b_by[uid]
        a = a_by.get(uid)
        cat = to_text(b.get("category"))
        el = u"{0} {1}".format(to_text(b.get("number")), to_text(b.get("name"))).strip()
        if a is None:
            out.append(finding(PROBLEM, model, u"Rooms and areas", u"Missing",
                               u"Missing.", cat, element=el, element_id=b.get("id")))
            continue
        for field in ("number", "name"):
            if b.get(field) != a.get(field):
                out.append(finding(PROBLEM, model, u"Rooms and areas", u"Changed: " + field,
                                   u"{0} changed.".format(field), cat, element=el,
                                   element_id=a.get("id"), before=fmt(b.get(field)),
                                   after=fmt(a.get(field))))
        for field in ("area", "perimeter", "volume"):
            x, y = _num(b.get(field)), _num(a.get(field))
            if number_changed(x, y, AREA_TOL):
                diff = u"" if x is None or y is None else u" by {0}".format(fmt(y - x))
                out.append(finding(CHECK, model, u"Rooms and areas", u"Changed: " + field,
                                   u"{0} changed{1} (new room calculation; check it's "
                                   u"expected).".format(field, diff), cat, element=el,
                                   element_id=a.get("id"), before=fmt(x), after=fmt(y)))
    for uid in sorted(a_by):
        if uid not in b_by:
            s = a_by[uid]
            out.append(finding(CHECK, model, u"Rooms and areas", u"New", u"Added.",
                               to_text(s.get("category")),
                               element=u"{0} {1}".format(to_text(s.get("number")),
                                                         to_text(s.get("name"))).strip(),
                               element_id=s.get("id")))
    return out


def compare_links(model, before, after):
    """Links (by name, Revit year ignored) and shared coordinates of one model pair."""
    out = []
    if not before or not after:
        return out
    area = u"Coordinates"
    for field, label in (("origin", u"Internal origin"), ("pbp", u"Project base point"),
                         ("survey", u"Survey point")):
        d = point_moved(before.get(field), after.get(field))
        if d is not None:
            out.append(finding(PROBLEM, model, area, u"Moved", u"{0} moved{1}.".format(
                label, u" {0} ft".format(fmt(d)) if d >= 0 else u""), label,
                before=fmt(before.get(field)), after=fmt(after.get(field))))
    if angle_changed(before.get("angle"), after.get("angle")):
        out.append(finding(PROBLEM, model, area, u"Changed: true north",
                           u"True north changed.", u"True north",
                           before=fmt(before.get("angle")), after=fmt(after.get("angle"))))
    if before.get("site") != after.get("site"):
        out.append(finding(PROBLEM, model, area, u"Changed: site", u"Active site changed.",
                           u"Site", before=fmt(before.get("site")),
                           after=fmt(after.get("site"))))

    area = u"Links"
    bl = dict((model_key(l["name"]), l) for l in before.get("links") or [])
    al = dict((model_key(l["name"]), l) for l in after.get("links") or [])
    for k in sorted(bl):
        b = bl[k]
        a = al.get(k)
        name = to_text(b["name"])
        if a is None:
            out.append(finding(PROBLEM, model, area, u"Missing", u"Link missing.", u"Links",
                               element=name))
            continue
        bs, as_ = to_text(b.get("status")), to_text(a.get("status"))
        if bs != as_:
            level = CHECK if as_ == u"Loaded" else PROBLEM
            out.append(finding(level, model, area, u"Changed: status",
                               u"Link status changed.", u"Links", element=name,
                               before=bs, after=as_))
        for field in ("where", "attachment", "nested"):
            # An unloaded link reports no path, so "where" is blank: the status finding
            # above already covers it.
            if field == "where" and not (b.get(field) and a.get(field)):
                continue
            if b.get(field) != a.get(field):
                out.append(finding(PROBLEM, model, area, u"Changed: " + field,
                                   u"Link {0} changed.".format(field), u"Links",
                                   element=name, before=fmt(b.get(field)),
                                   after=fmt(a.get(field))))
        if (b.get("path") and a.get("path") and
                model_key(b.get("path")) != model_key(a.get("path"))):
            out.append(finding(PROBLEM, model, area, u"Changed: path",
                               u"Link points somewhere else (Revit year ignored).", u"Links",
                               element=name, before=fmt(b.get("path")),
                               after=fmt(a.get("path"))))
        bi = dict((i.get("id"), i) for i in b.get("instances") or [])
        ai = dict((i.get("id"), i) for i in a.get("instances") or [])
        if len(bi) != len(ai):
            out.append(finding(PROBLEM, model, area, u"Changed: copies",
                               u"Number of placed copies changed.", u"Links", element=name,
                               before=len(bi), after=len(ai)))
        for iid in sorted(bi, key=to_text):
            if iid in ai:
                d = points_moved(bi[iid].get("samples"), ai[iid].get("samples"))
                if d is not None:
                    out.append(finding(PROBLEM, model, area, u"Moved",
                                       u"Placed copy moved{0}.".format(
                                           u" {0} ft".format(fmt(d)) if d >= 0 else u""),
                                       u"Links", element=name, element_id=iid))
    for k in sorted(al):
        if k not in bl:
            out.append(finding(CHECK, model, area, u"New", u"Link added.", u"Links",
                               element=to_text(al[k]["name"])))
    return out


def warning_counts(warnings):
    """{key: (short type, count)} using the Warnings tool's grouping (D79)."""
    from . import warncheck
    groups = warncheck.group([{"label": u"x", "warnings": warnings or []}])
    return dict((g["key"], (g["type"], g["count"])) for g in groups)


def compare_warnings(model, before, after):
    out = []
    b, a = warning_counts(before), warning_counts(after)
    for k in sorted(a, key=lambda k: a[k][0].lower()):
        name, n = a[k]
        m = b.get(k, (name, 0))[1]
        if m == 0:
            out.append(finding(CHECK, model, u"Warnings", u"New type",
                               u"New warning type: {0}.".format(name), u"Warnings", name,
                               before=0, after=n))
        elif n > m:
            out.append(finding(CHECK, model, u"Warnings", u"More",
                               u"{0} more '{1}' warning(s).".format(n - m, name),
                               u"Warnings", name, before=m, after=n))
    return out


_LEVEL_ORDER = {PROBLEM: 0, CHECK: 1}


def compare_pair(before, after):
    """(findings, summary rows, count rows) for one model pair. The model is shown by
    its later name."""
    model = to_text(after["label"])
    findings, summary = [], []
    for r, when in ((before, u"earlier"), (after, u"later")):
        if r.get("worksets_closed"):
            findings.append(finding(
                PROBLEM, model, u"Run", u"Worksets closed",
                u"In the {0} run the model was already open with worksets closed; elements "
                u"on them read as missing. Close it and run again.".format(when)))
        for section in sorted(r.get("errors") or {}):
            findings.append(finding(
                PROBLEM, model, u"Run", u"Not read",
                u"In the {0} run '{1}' couldn't be read: {2}".format(
                    when, section, to_text(r["errors"][section]))))
    unstable = unstable_links(before, after)
    instances = link_instances(before)
    instances.update(link_instances(after))
    changed = sorted(n for k, n in unstable.items())
    if changed:
        findings.append(finding(
            CHECK, model, u"Run", u"Links loaded differently",
            u"Not loaded the same way in both runs: {0}. Tags and dimensions on elements in "
            u"these links are Check, not Problem. For a full check, have the same links loaded "
            u"in both runs (audit the whole set, or open the models the same way).".format(
                u", ".join(changed))))
    f, counts = compare_counts(model, before.get("counts"), after.get("counts"))
    findings.extend(f)
    for area in AREAS:
        f, rows = compare_elements(model, area, before.get(area["key"]),
                                   after.get(area["key"]), unstable, instances)
        findings.extend(f)
        summary.extend(rows)
    findings.extend(compare_sheets(model, before.get("sheets"), after.get("sheets")))
    findings.extend(compare_schedules(model, before.get("schedules"), after.get("schedules")))
    findings.extend(compare_spaces(model, before.get("spaces"), after.get("spaces")))
    findings.extend(compare_links(model, before.get("links"), after.get("links")))
    findings.extend(compare_warnings(model, before.get("warnings"), after.get("warnings")))
    return findings, summary, counts


def link_check_findings(after, running_year=None, attachment=u"Overlay"):
    """The usual Links and Coordinates findings on the later run (D92)."""
    records = [r["links"] for r in after if r.get("links")]
    if not records:
        return []
    reference = linkcheck.default_reference(records)
    out = []
    for f in linkcheck.check_all(records, reference, running_year, attachment):
        out.append(finding(f["level"], f["model"], u"Links and Coordinates (later run)",
                           f["check"], f["message"], u"Links", element=f["link"],
                           element_id=f.get("id")))
    return out


def compare_runs(before, after, running_year=None, attachment=u"Overlay"):
    """Everything for two runs' records. Returns a dict:
    findings, summary, counts, pairs [(before label, after label)], only_before,
    only_after (labels)."""
    pairs, only_b, only_a = pair_models(before, after)
    findings, summary, counts = [], [], []
    for b, a in pairs:
        f, s, c = compare_pair(b, a)
        findings.extend(f)
        summary.extend(s)
        counts.extend(c)
    for r in only_b:
        findings.append(finding(CHECK, to_text(r["label"]), u"Run", u"Not paired",
                                u"Only in the earlier run (or its name matches two models)."))
    for r in only_a:
        findings.append(finding(CHECK, to_text(r["label"]), u"Run", u"Not paired",
                                u"Only in the later run (or its name matches two models)."))
    findings.extend(link_check_findings(after, running_year, attachment))
    findings.sort(key=lambda f: (_LEVEL_ORDER.get(f["level"], 9), f["model"].lower(),
                                 f["area"], f["category"].lower(), f["type"].lower(),
                                 f["check"]))
    return {"findings": findings, "summary": summary, "counts": counts,
            "pairs": [(b["label"], a["label"]) for b, a in pairs],
            "only_before": [r["label"] for r in only_b],
            "only_after": [r["label"] for r in only_a]}


def summary_counts(findings):
    problems = sum(1 for f in findings if f["level"] == PROBLEM)
    return problems, len(findings) - problems


def finding_rows(findings):
    return [[f["level"], f["model"], f["area"], f["category"], f["type"], f["element"],
             to_text(f.get("id")) if f.get("id") is not None else u"", f["check"],
             fmt(f["before"]), fmt(f["after"]), f["message"]] for f in findings]
