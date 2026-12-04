# -*- coding: utf-8 -*-
"""Links & Coordinates: findings from what was read in each model. Pure Python.

linkcollect (Revit API) reads one model record per model checked:
  {"label", "source", "kind": "cloud"|"local", "key", "path", "workshared": bool,
   "site", "origin": [e, n, z], "angle": degrees, "pbp": [e, n, z] or None,
   "survey": [x, y, z] or None, "samples": [[e, n, z], ...], "links": [link record],
   "cloud_worksharing": None | WS_OK | WS_NOT_CHECKED | what's wrong (text)}
  cloud_worksharing is None for a model that isn't in the cloud. A cloud model opened
  detached can't show its central model, so it is WS_NOT_CHECKED (D85).
  origin / pbp / samples are shared coordinates (E/W, N/S, elevation); survey is the
  survey point's position in the model's own (internal) coordinates.
  samples are the shared coordinates of SAMPLE_POINTS (internal points).
A link record is one Revit link type in that model:
  {"name", "path", "where": "Cloud"|"Network"|"Local"|"", "key", "status",
   "attachment", "nested": bool, "file_exists": True/False/None,
   "file_version": "2023" or None, "instances": [instance record]}
An instance record is one placed copy of the link:
  {"id", "pinned", "workset", "samples", "link_samples"}
  samples: SAMPLE_POINTS of the link, placed by this copy, in the HOST's shared coordinates.
  link_samples: the same points in the LINK's own shared coordinates, when the link was
  loaded; otherwise the link's own model record (if it was checked in the same run) is used.
  A copy is placed by shared coordinates when the two agree.
Lengths are feet (Revit's internal unit).
"""
import math
import ntpath

from . import shared  # noqa: F401  (puts formadeploy on the path)
from .csvio import to_text
from formadeploy import config as fd_config
from formadeploy import linkplan, naming

# Three points, so a rotation shows up as well as a shift.
SAMPLE_POINTS = ((0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (0.0, 100.0, 0.0))
DIST_TOL = 0.01   # feet (about 3 mm)
ANGLE_TOL = 0.01  # degrees

PROBLEM = u"Problem"
CHECK = u"Check"

CLOUD, NETWORK, LOCAL = u"Cloud", u"Network", u"Local"

# Cloud worksharing of the model itself (was the Link Health button; D85).
WS_OK = u"OK"
WS_NOT_CHECKED = u"Not checked"

# Linked file states (Revit's LinkedFileStatus) that mean the link is broken.
BROKEN = ("NotFound", "Invalid")


# --- Small helpers ---------------------------------------------------------------
def model_key(kind, model_guid=None, path=None):
    """Same key for a model and for a link pointing at it: cloud by model GUID,
    local by normalised path. '' if neither is known."""
    if kind == "cloud" and model_guid:
        return u"cloud:" + to_text(model_guid).strip().lower()
    if path:
        return u"path:" + ntpath.normcase(ntpath.normpath(to_text(path)))
    return u""


def where(path, is_cloud):
    """Cloud / Network / Local / '' for a link path."""
    if is_cloud:
        return CLOUD
    path = to_text(path)
    if not path:
        return u""
    if path.startswith(u"\\\\") or path.startswith(u"//"):
        return NETWORK
    return LOCAL


def distance(a, b):
    return math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(a, b)))


def max_offset(points_a, points_b):
    """Largest distance between matching points, or None if either side is missing."""
    if not points_a or not points_b or len(points_a) != len(points_b):
        return None
    return max(distance(a, b) for a, b in zip(points_a, points_b))


def angle_diff(a, b):
    """Smallest difference between two angles in degrees (0..180)."""
    d = abs(float(a) - float(b)) % 360.0
    return 360.0 - d if d > 180.0 else d


def _components(disc):
    return fd_config.DISCIPLINE_COMPONENTS.get(disc, (disc,))


def expected_workset(link_name, host_label):
    """The standard workset for this link in this host (D44/D51), or None when there
    isn't one: unrecognised discipline, or the host's own discipline (left alone)."""
    disc = naming.discipline_of(link_name)
    if not disc:
        return None
    host_disc = naming.discipline_of(host_label)
    if host_disc and set(_components(disc)) & set(_components(host_disc)):
        return None
    return linkplan.link_workset(disc)


def default_reference(models):
    """Label of the model to compare coordinates against: the first ARCH model,
    else the first model. None if there are no models."""
    for m in models:
        if naming.discipline_of(m["label"]) == "ARCH":
            return m["label"]
    return models[0]["label"] if models else None


def index_models(models):
    return dict((m["key"], m) for m in models if m.get("key"))


def _link_samples(inst, link, by_key):
    if inst.get("link_samples"):
        return inst["link_samples"]
    other = by_key.get(link.get("key") or u"")
    return other.get("samples") if other else None


def placement(inst, link, by_key):
    """(text, offset in feet or None) for one placed copy."""
    off = max_offset(inst.get("samples"), _link_samples(inst, link, by_key))
    if off is None:
        return u"Not checked (link not loaded and not in this run)", None
    if off <= DIST_TOL:
        return u"Shared coordinates", off
    return u"Off by {0:.2f} ft".format(off), off


def same_spot_groups(instances):
    """Groups (lists) of 2+ copies placed at the same spot."""
    groups, used = [], set()
    for i, a in enumerate(instances):
        if i in used:
            continue
        group = [a]
        for j in range(i + 1, len(instances)):
            if j in used:
                continue
            off = max_offset(a.get("samples"), instances[j].get("samples"))
            if off is not None and off <= DIST_TOL:
                group.append(instances[j])
                used.add(j)
        if len(group) > 1:
            groups.append(group)
    return groups


def _finding(level, model, link, check, message, element_id=None):
    return {"level": level, "model": model, "link": link, "check": check,
            "message": message, "id": element_id}


def _fmt(value, digits=3):
    if value is None:
        return u""
    return u"{0:.{1}f}".format(float(value), digits)


# --- Checks ----------------------------------------------------------------------
def check_model_links(model, by_key, running_year=None, attachment=u"Overlay"):
    """Findings for the links in one model. Nested links are skipped: they're
    checked in the model that links them directly."""
    out = []
    label = model["label"]
    host_cloud = model.get("kind") == "cloud"
    host_path = to_text(model.get("path")).lower()
    for link in model.get("links", []):
        if link.get("nested"):
            continue
        name = link["name"]
        status = to_text(link.get("status"))
        path = to_text(link.get("path"))
        kind = link.get("where") or u""

        if status in BROKEN:
            out.append(_finding(PROBLEM, label, name, u"Not found",
                                u"Revit can't find the linked file ({0}): {1}".format(
                                    status, path or u"(no path)")))
        elif link.get("file_exists") is False:
            out.append(_finding(PROBLEM, label, name, u"Not found",
                                u"The linked file isn't there: {0}".format(path)))
        elif status == "Unloaded":
            out.append(_finding(CHECK, label, name, u"Unloaded",
                                u"Unloaded for everyone. Reload it or remove it."))

        if host_cloud and kind in (LOCAL, NETWORK):
            out.append(_finding(PROBLEM, label, name, u"Path",
                                u"A cloud model linking a {0} file: {1}. Link the Forma copy "
                                u"(Relink Active).".format(kind.lower(), path)))
        elif (not host_cloud and kind == LOCAL and path.lower().startswith(u"c:")
              and not host_path.startswith(u"c:")):
            out.append(_finding(PROBLEM, label, name, u"Path",
                                u"Linked from a C: drive, so it only works on one PC: "
                                u"{0}".format(path)))

        if attachment and link.get("attachment") and link["attachment"] != attachment:
            out.append(_finding(CHECK, label, name, u"Attachment",
                                u"{0}; the standard is {1}. An attached link brings its own "
                                u"links into every model that links this one.".format(
                                    link["attachment"], attachment)))

        version = link.get("file_version")
        if version and running_year:
            try:
                older = int(version) < int(running_year)
            except ValueError:
                older = False
            if older:
                out.append(_finding(CHECK, label, name, u"Version",
                                    u"Saved in Revit {0}: it's upgraded in memory every time it "
                                    u"loads, which is slow. Upgrade the file (Upgrade Files)."
                                    .format(version)))

        instances = link.get("instances") or []
        if not instances and status not in BROKEN:
            out.append(_finding(CHECK, label, name, u"No copies",
                                u"The link is in the model but no copy of it is placed. "
                                u"Place it or remove it."))
        for group in same_spot_groups(instances):
            out.append(_finding(PROBLEM, label, name, u"Duplicate",
                                u"{0} copies at the same spot (ids {1}). Delete the extras."
                                .format(len(group), u", ".join(to_text(i.get("id"))
                                                               for i in group)),
                                group[1].get("id")))

        expected = expected_workset(name, label) if model.get("workshared") else None
        for inst in instances:
            iid = inst.get("id")
            if inst.get("pinned") is False:
                out.append(_finding(CHECK, label, name, u"Not pinned",
                                    u"Not pinned, so it can be moved by accident.", iid))
            ws = to_text(inst.get("workset"))
            if expected and ws and ws.lower() != expected.lower():
                out.append(_finding(CHECK, label, name, u"Workset",
                                    u"On workset '{0}'; the standard is '{1}' "
                                    u"(Linked Model Worksets moves it).".format(ws, expected),
                                    iid))
            text, off = placement(inst, link, by_key)
            if off is not None and off > DIST_TOL:
                out.append(_finding(CHECK, label, name, u"Placement",
                                    u"Not placed by shared coordinates: {0} from where the "
                                    u"shared coordinates put it. Fine only if that's on purpose."
                                    .format(text[0].lower() + text[1:]), iid))
    return out


def _never_set(m):
    return (m.get("origin") and max(abs(v) for v in m["origin"]) <= DIST_TOL
            and angle_diff(m.get("angle") or 0.0, 0.0) <= ANGLE_TOL)


def check_coordinates(models, reference_label):
    """Problems for models whose shared coordinates don't match the reference model's:
    every model of a project shares one set of coordinates (D78)."""
    ref = None
    for m in models:
        if m["label"] == reference_label:
            ref = m
    if ref is None or not ref.get("origin"):
        return []
    out = []
    ref_never = _never_set(ref)
    for m in models:
        if m is ref or not m.get("origin"):
            continue
        hint = u""
        if _never_set(m) and not ref_never:
            hint = u" Its shared coordinates look like they were never set (all zero)."
        if m.get("angle") is not None and ref.get("angle") is not None and \
                angle_diff(m["angle"], ref["angle"]) > ANGLE_TOL:
            out.append(_finding(PROBLEM, m["label"], u"", u"True north",
                                u"Angle to true north is {0}°; in {1} it's {2}°.{3}".format(
                                    _fmt(m["angle"], 2), reference_label,
                                    _fmt(ref["angle"], 2), hint)))
            hint = u""
        flat = distance(m["origin"][:2], ref["origin"][:2])
        if flat > DIST_TOL:
            out.append(_finding(PROBLEM, m["label"], u"", u"Origin",
                                u"Its internal origin is at E/W {0}, N/S {1} in shared "
                                u"coordinates; in {2} it's at E/W {3}, N/S {4} ({5} ft apart). "
                                u"The model or its coordinates moved; every model should share "
                                u"the reference's coordinates.{6}".format(
                                    _fmt(m["origin"][0], 2), _fmt(m["origin"][1], 2),
                                    reference_label, _fmt(ref["origin"][0], 2),
                                    _fmt(ref["origin"][1], 2), _fmt(flat, 2), hint)))
            hint = u""
        dz = abs(float(m["origin"][2]) - float(ref["origin"][2]))
        if dz > DIST_TOL:
            out.append(_finding(PROBLEM, m["label"], u"", u"Elevation",
                                u"Its internal origin is at elevation {0} in shared coordinates; "
                                u"in {1} it's {2} ({3} ft apart).{4}".format(
                                    _fmt(m["origin"][2], 2), reference_label,
                                    _fmt(ref["origin"][2], 2), _fmt(dz, 2), hint)))
    return out


def check_cloud_worksharing(model):
    """A Problem if a cloud model's worksharing isn't really set up (D85)."""
    state = model.get("cloud_worksharing")
    if not state or state in (WS_OK, WS_NOT_CHECKED):
        return []
    return [_finding(PROBLEM, model["label"], u"", u"Cloud worksharing",
                     u"Cloud worksharing problem: {0}. Fix it in Revit (Collaborate > "
                     u"Collaborate in Cloud), then check again.".format(to_text(state)))]


_LEVEL_ORDER = {PROBLEM: 0, CHECK: 1}


def check_all(models, reference_label, running_year=None, attachment=u"Overlay"):
    """Every finding, problems first, then by model and link."""
    by_key = index_models(models)
    out = check_coordinates(models, reference_label)
    for m in models:
        out.extend(check_cloud_worksharing(m))
        out.extend(check_model_links(m, by_key, running_year, attachment))
    out.sort(key=lambda f: (_LEVEL_ORDER.get(f["level"], 9), f["model"].lower(),
                            f["link"].lower(), f["check"]))
    return out


# --- CSV rows --------------------------------------------------------------------
FINDING_HEADERS = ["Level", "Model", "Link", "Check", "Message", "ElementId"]
LINK_HEADERS = ["Model", "Link", "Where", "Path", "Status", "Attachment", "Nested", "Copies",
                "ElementId", "Pinned", "Workset", "StandardWorkset", "Placement",
                "FileVersion"]
COORD_HEADERS = ["Model", "Reference", "Site", "OriginEW", "OriginNS", "OriginElev",
                 "TrueNorthDeg", "BasePointEW", "BasePointNS", "BasePointElev",
                 "SurveyInternalX", "SurveyInternalY", "SurveyInternalZ", "Source"]


def finding_rows(findings):
    return [[f["level"], f["model"], f["link"], f["check"], f["message"],
             to_text(f.get("id"))] for f in findings]


def _yes(value):
    if value is None:
        return u""
    return u"Yes" if value else u"No"


def link_rows(models):
    by_key = index_models(models)
    rows = []
    for m in models:
        for link in m.get("links", []):
            expected = expected_workset(link["name"], m["label"]) if m.get("workshared") else None
            base = [m["label"], link["name"], link.get("where") or u"", link.get("path") or u"",
                    link.get("status") or u"", link.get("attachment") or u"",
                    u"Yes" if link.get("nested") else u"", len(link.get("instances") or [])]
            tail = [link.get("file_version") or u""]
            instances = link.get("instances") or []
            if not instances:
                rows.append(base + [u"", u"", u"", expected or u"", u""] + tail)
            for inst in instances:
                pinned = u"Yes (this run)" if inst.get("pinned_now") else _yes(inst.get("pinned"))
                rows.append(base + [to_text(inst.get("id")), pinned,
                                    inst.get("workset") or u"", expected or u"",
                                    placement(inst, link, by_key)[0]] + tail)
    return rows


def _xyz(values):
    return [_fmt(v) for v in values] if values else [u"", u"", u""]


def coordinate_rows(models, reference_label):
    rows = []
    for m in models:
        rows.append([m["label"], u"Yes" if m["label"] == reference_label else u"",
                     m.get("site") or u""] + _xyz(m.get("origin")) +
                    [_fmt(m.get("angle"), 4)] + _xyz(m.get("pbp")) + _xyz(m.get("survey")) +
                    [m.get("source") or u""])
    return rows


def summary(findings):
    """(problems, checks)."""
    problems = sum(1 for f in findings if f["level"] == PROBLEM)
    return problems, len(findings) - problems


# --- Pinning (D87) -----------------------------------------------------------------
# Only the open model can be changed: other models are opened detached and closed
# without saving, so a pin there would be thrown away.
PINNED_NOW = u"Pinned"
PIN_FAILED = u"Not pinned"
PIN_SKIPPED = u"Not changed"
PIN_HEADERS = ["Model", "Link", "ElementId", "Result", "Reason"]

WHY_READ_ONLY = (u"Opened read-only (detached); run Links and Coordinates on this model "
                 u"while it's open to pin it")
WHY_DECLINED = u"You chose not to pin"


def unpinned(model):
    """[(link name, instance id)] of every placed copy in the model that isn't pinned."""
    out = []
    for link in model.get("links", []):
        for inst in link.get("instances") or []:
            if inst.get("pinned") is False and inst.get("id") is not None:
                out.append((link["name"], inst["id"]))
    return out


def pin_results(models, pinnable_label=None, outcome=None, declined=False):
    """One result per unpinned copy: [{"model", "link", "id", "result", "reason"}].

    pinnable_label: the open model's label (the only one that can be pinned).
    outcome: {instance id: None (pinned) or why it wasn't} from the Revit side.
    declined: the user said no to pinning the open model."""
    outcome = outcome or {}
    rows = []
    for m in models:
        for name, iid in unpinned(m):
            if m["label"] != pinnable_label:
                result, reason = PIN_SKIPPED, WHY_READ_ONLY
            elif declined:
                result, reason = PIN_SKIPPED, WHY_DECLINED
            elif iid not in outcome:
                result, reason = PIN_FAILED, u"Not tried"
            elif outcome[iid] is None:
                result, reason = PINNED_NOW, u""
            else:
                result, reason = PIN_FAILED, to_text(outcome[iid])
            rows.append({"model": m["label"], "link": name, "id": iid,
                         "result": result, "reason": reason})
    return rows


def apply_pins(models, results):
    """Mark copies pinned by this run as pinned, so they drop out of the findings."""
    done = set((r["model"], r["id"]) for r in results if r["result"] == PINNED_NOW)
    for m in models:
        for link in m.get("links", []):
            for inst in link.get("instances") or []:
                if (m["label"], inst.get("id")) in done:
                    inst["pinned"] = True
                    inst["pinned_now"] = True


def pin_rows(results):
    return [[r["model"], r["link"], to_text(r["id"]), r["result"], r["reason"]]
            for r in results]


def pin_summary(results):
    """(pinned now, failed, not changed)."""
    count = lambda kind: sum(1 for r in results if r["result"] == kind)  # noqa: E731
    return count(PINNED_NOW), count(PIN_FAILED), count(PIN_SKIPPED)
