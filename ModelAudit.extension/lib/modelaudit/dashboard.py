# -*- coding: utf-8 -*-
"""Audit run folder(s) of CSVs -> one self-contained dashboard.html. Pure Python.

Several runs can go into one dashboard (e.g. last month's local templates
against today's cloud project models). Each model is identified by its run
and SourceFile, so two models with the same title never get mixed up; the
names shown are made unique with [Local]/[Cloud] and, if needed, the run name.

Also reads run folders made by the old Dynamo script (same CSV files).
"""
import datetime
import io
import re
import os

from . import csvio, shared  # noqa: F401  (shared puts formadeploy on the path)
from .inventories import DASHBOARD_FILE, DOCUMENT_INFO_FILE, INVENTORIES
from formadeploy import naming

TEMPLATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "dashboard_template.html")
PLACEHOLDER = "/*AUDIT_DATA*/null"
UNIDENTIFIED = u"Unidentified record"
CLOUD_PREFIXES = (u"autodesk docs://", u"bim 360://", u"cloud://")


class DashboardError(Exception):
    pass


def is_run_folder(folder):
    return os.path.isfile(os.path.join(folder, DOCUMENT_INFO_FILE))


def find_runs(folder):
    """The folder itself if it's a run, else its run subfolders (newest name last)."""
    if is_run_folder(folder):
        return [folder]
    runs = []
    for name in sorted(os.listdir(folder), key=lambda s: s.lower()):
        sub = os.path.join(folder, name)
        if os.path.isdir(sub) and is_run_folder(sub):
            runs.append(sub)
    return runs


def source_kind(info):
    """'Cloud' or 'Local' for a document_info row (old runs have no Source column)."""
    src = (info.get(u"Source") or u"").strip()
    if src:
        return src
    path = (info.get(u"SourceFile") or u"").strip().lower()
    return u"Cloud" if path.startswith(CLOUD_PREFIXES) else u"Local"


def load_run(folder):
    """{"folder", "name", "documents": [info rows], "rows": {inventory id: [rows]}}"""
    if not is_run_folder(folder):
        raise DashboardError(u"{0} isn't an audit run folder (no {1}).".format(
            folder, DOCUMENT_INFO_FILE))
    run = {"folder": folder, "name": os.path.basename(os.path.normpath(folder)),
           "documents": csvio.read_dicts(os.path.join(folder, DOCUMENT_INFO_FILE)),
           "rows": {}}
    for inv in INVENTORIES:
        path = os.path.join(folder, inv.filename)
        run["rows"][inv.id] = csvio.read_dicts(path) if os.path.isfile(path) else []
    return run


def _unique_names(entries):
    """entries: dicts with "title", "source", "run". Sets entry["name"], unique."""
    def counts(key):
        c = {}
        for e in entries:
            k = key(e)
            c[k] = c.get(k, 0) + 1
        return c

    by_title = counts(lambda e: e["title"].lower())
    for e in entries:
        e["name"] = e["title"]
        if by_title[e["title"].lower()] > 1:
            e["name"] = u"{0} [{1}]".format(e["title"], e["source"])
    by_name = counts(lambda e: e["name"].lower())
    for e in entries:
        if by_name[e["name"].lower()] > 1:
            e["name"] = u"{0} ({1})".format(e["name"], e["run"])
    seen = {}
    for e in entries:
        k = e["name"].lower()
        seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1:
            e["name"] = u"{0} #{1}".format(e["name"], seen[k])


def _models(runs):
    """[(run index, SourceFile) -> model entry], in run order."""
    entries, index = [], {}
    for ri, run in enumerate(runs):
        for info in run["documents"]:
            src = info.get(u"SourceFile") or info.get(u"Document") or u""
            if (ri, src) in index:
                continue
            e = {"title": info.get(u"Document") or os.path.basename(src) or u"(untitled)",
                 "source": source_kind(info), "run": run["name"],
                 "version": info.get(u"RevitVersionName", u""),
                 "auditTimestamp": info.get(u"AuditTimestamp", u""),
                 "template": src.strip().lower().endswith(u".rte")}
            index[(ri, src)] = e
            entries.append(e)
        # Rows from a model with no document_info row (shouldn't happen) still count.
        for rows in run["rows"].values():
            for r in rows:
                src = r.get(u"SourceFile") or r.get(u"Document") or u""
                if (ri, src) not in index:
                    e = {"title": r.get(u"Document") or src, "source": source_kind(r),
                         "run": run["name"], "version": u"", "auditTimestamp": u"",
                         "template": src.strip().lower().endswith(u".rte")}
                    index[(ri, src)] = e
                    entries.append(e)
    _unique_names(entries)
    return entries, index


def model_groups(titles):
    """{title: (building, discipline)} read from the firm's model names
    (PN######_NAME[_BUILDING]_YEAR_DISC); "" where a name doesn't say.

    Building names are free-form, so a building is found by comparing the
    names of one project: PN123456_RIVERSIDE_A_... and PN123456_RIVERSIDE_B_...
    share RIVERSIDE, so their buildings are A and B. A project with one name
    (or one model) has no buildings. Discipline: naming.discipline_of, so
    "Firm Mechanical 2025.rte" is MECH too."""
    parsed = dict((t, naming.parse(t)) for t in titles)
    by_pn = {}
    for t, p in parsed.items():
        if p is not None:
            by_pn.setdefault(p.pn, set()).add(p.name.upper())
    common = {}
    for pn, names in by_pn.items():
        split = [n.split("_") for n in names]
        prefix = []
        if len(split) > 1:
            for parts in zip(*split):
                if len(set(parts)) != 1:
                    break
                prefix.append(parts[0])
        common[pn] = len(prefix)
    out = {}
    for t, p in parsed.items():
        bldg = u""
        if p is not None and common[p.pn]:
            bldg = u"_".join(p.name.split("_")[common[p.pn]:])
        out[t] = (bldg, naming.discipline_of(t) or u"")
    return out


def _identity(inv, values):
    """(identity text, key dict, sort key). Records with a blank key field
    can't be matched reliably, so each distinct one stays on its own.
    Matching is case-sensitive on purpose: "Dash dot" in one template and
    "Dash Dot" in another is an inconsistency worth seeing."""
    key = [(k, values.get(k, u"")) for k in inv.keys]
    if any(not v.strip() for _, v in key):
        group = u"\u0000".join(values.get(c, u"") for c in inv.columns)
        return UNIDENTIFIED, {}, (1, group.lower(), group)
    text = u" | ".join(u"{0}: {1}".format(k, v) for k, v in key)
    return text, dict(key), (0, text.lower(), text)


def _category(inv, runs, index):
    items, totals = {}, {}
    for ri, run in enumerate(runs):
        for r in run["rows"].get(inv.id, []):
            model = index[(ri, r.get(u"SourceFile") or r.get(u"Document") or u"")]["name"]
            values = dict((c, r.get(c, u"")) for c in inv.columns)
            identity, key, sort_key = _identity(inv, values)
            item = items.get(sort_key)
            if item is None:
                item = items[sort_key] = {"key": key, "identity": identity, "records": {}}
            totals[model] = totals.get(model, 0) + 1
            records = item["records"].setdefault(model, [])
            for rec in records:
                if rec["values"] == values:
                    rec["count"] += 1
                    break
            else:
                records.append({"values": values, "count": 1})
    out = []
    for sort_key in sorted(items):
        item = items[sort_key]
        words = [item["identity"].lower()]
        seen = set()
        for records in item["records"].values():
            for rec in records:
                for c in inv.columns:
                    v = rec["values"].get(c, u"")
                    if v and (c, v) not in seen:
                        seen.add((c, v))
                        words.append(u"{0} {1}".format(c, v).lower())
        item["search"] = u" ".join(words)
        out.append(item)
    return {"id": inv.id, "label": inv.label, "columns": inv.columns,
            "keyColumns": inv.keys, "totals": totals, "items": out}


def build_data(runs, now=None):
    """Loaded runs -> the DATA object the dashboard page reads."""
    if not runs:
        raise DashboardError("No audit runs to show.")
    entries, index = _models(runs)
    if not entries:
        raise DashboardError("The run(s) have no audited models.")
    now = now or datetime.datetime.now()
    groups = model_groups(set(e["title"] for e in entries))
    return {
        "models": [{"name": e["name"], "version": e["version"], "source": e["source"],
                    "run": e["run"], "auditTimestamp": e["auditTimestamp"],
                    "building": groups[e["title"]][0], "discipline": groups[e["title"]][1],
                    "template": e["template"]}
                   for e in entries],
        "categories": [_category(inv, runs, index) for inv in INVENTORIES],
        "generatedAt": now.strftime("%Y-%m-%d %H:%M"),
        "sourceFolder": u", ".join(r["name"] for r in runs),
    }


# Characters escaped in JSON strings: quote, backslash, control characters,
# everything outside printable ASCII (so the file is plain ASCII), and "/"
# (so "</script>" in a name can't end the page's script early).
_JSON_ESCAPE = re.compile(u'[^ -~]|["\\\\/]')
_JSON_SHORT = {u'"': u'\\"', u"\\": u"\\\\", u"/": u"\\/", u"\n": u"\\n", u"\r": u"\\r",
               u"\t": u"\\t", u"\b": u"\\b", u"\f": u"\\f"}


def _escape_char(match):
    ch = match.group(0)
    short = _JSON_SHORT.get(ch)
    if short:
        return short
    code = ord(ch)
    if code > 0xFFFF:  # CPython: write as a UTF-16 surrogate pair, as JSON needs
        code -= 0x10000
        return u"\\u{0:04x}\\u{1:04x}".format(0xD800 + (code >> 10), 0xDC00 + (code & 0x3FF))
    return u"\\u{0:04x}".format(code)


def _json_string(s):
    return u'"' + _JSON_ESCAPE.sub(_escape_char, csvio.to_text(s)) + u'"'


def to_json(value, out=None):
    """Compact JSON as ASCII text. Written here instead of json.dumps because
    IronPython 2.7's json crashes on non-ASCII text (e.g. an "e" with an accent
    in a family name): it tries to decode the already-unicode string."""
    top = out is None
    out = [] if top else out
    if value is None:
        out.append(u"null")
    elif value is True:
        out.append(u"true")
    elif value is False:
        out.append(u"false")
    elif isinstance(value, dict):
        out.append(u"{")
        for i, (k, v) in enumerate(value.items()):
            if i:
                out.append(u",")
            out.append(_json_string(k))
            out.append(u":")
            to_json(v, out)
        out.append(u"}")
    elif isinstance(value, (list, tuple)):
        out.append(u"[")
        for i, v in enumerate(value):
            if i:
                out.append(u",")
            to_json(v, out)
        out.append(u"]")
    elif isinstance(value, (int, float)) or type(value).__name__ == "long":
        out.append(csvio.to_text(repr(value)).rstrip(u"L"))
    else:
        out.append(_json_string(value))
    return u"".join(out) if top else None


def render_html(data, template_text):
    if PLACEHOLDER not in template_text:
        raise DashboardError("The dashboard template has no data placeholder.")
    return template_text.replace(PLACEHOLDER, to_json(data), 1)


def write_dashboard(run_folders, out_path=None):
    """Build the dashboard for these run folders. Default output: dashboard.html
    in the (first) run folder. Returns the path written."""
    runs = [load_run(f) for f in run_folders]
    data = build_data(runs)
    with io.open(TEMPLATE_FILE, "r", encoding="utf-8") as f:
        template = f.read()
    html = render_html(data, template)
    out_path = out_path or os.path.join(run_folders[0], DASHBOARD_FILE)
    with io.open(out_path, "w", encoding="utf-8") as f:
        f.write(csvio.to_text(html))
    return out_path
