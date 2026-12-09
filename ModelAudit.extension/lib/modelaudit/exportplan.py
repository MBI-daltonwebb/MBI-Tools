# -*- coding: utf-8 -*-
"""Batch Export: settings, file names from a pattern, and the report. Pure Python.

Settings (saved as .json so the same export can be run again, later overnight):
  {"version": 1, "formats": ["PDF", "DWG", "IFC", "NWC"], "sheet_set": name or "" (all
   sheets), "pattern": "{Sheet Number} - {Sheet Name}", "combine_pdf": bool,
   "pdf_setup": name or "" (Revit's default PDF options), "dwg_setup": name or "" (Revit's
   default), "subfolder_per_model": bool, "out_folder": path}
Pattern tokens are parameter names in braces: the sheet's own parameters first, then
Project Information's. Also {Model} (the model's name), {Date} (yyyy-mm-dd) and {Format}.
PDF and DWG are one file per sheet (or one combined PDF per model); IFC and NWC are one
file per model, named "{Model}" (no sheet tokens).
"""
import io
import json
import re

from .csvio import to_text

VERSION = 1
PDF, DWG, IFC, NWC = u"PDF", u"DWG", u"IFC", u"NWC"
FORMATS = (PDF, DWG, IFC, NWC)
SHEET_FORMATS = (PDF, DWG)
DEFAULT_PATTERN = u"{Sheet Number} - {Sheet Name}"
MAX_NAME = 150

REPORT_HEADERS = ["Model", "Format", "Sheet", "File", "Result"]

_TOKEN = re.compile(r"\{([^{}]+)\}")
_ILLEGAL = re.compile(u'[\\\\/:*?"<>|\x00-\x1f]')


def new_settings():
    return {"version": VERSION, "formats": [PDF], "sheet_set": u"", "pattern": DEFAULT_PATTERN,
            "combine_pdf": False, "pdf_setup": u"", "dwg_setup": u"", "subfolder_per_model": True,
            "out_folder": u""}


def validate(settings):
    problems = []
    if settings.get("version") != VERSION:
        problems.append(u"Unknown settings version: {0}".format(settings.get("version")))
    formats = settings.get("formats") or []
    if not formats:
        problems.append(u"No format picked.")
    for f in formats:
        if f not in FORMATS:
            problems.append(u"Unknown format: {0}".format(f))
    if any(f in SHEET_FORMATS for f in formats) and not tokens(settings.get("pattern")):
        problems.append(u"The file name pattern has no {Parameter} in it, so every sheet "
                        u"would get the same name.")
    if not settings.get("out_folder"):
        problems.append(u"No output folder.")
    return problems


def save(path, settings):
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(to_text(json.dumps(settings, indent=2, ensure_ascii=False)))


def load(path):
    with io.open(path, "r", encoding="utf-8-sig") as f:
        loaded = json.loads(f.read())
    out = new_settings()
    out.update(loaded)
    return out


def summary_lines(settings):
    out = [u"Formats: {0}".format(u", ".join(settings.get("formats") or []))]
    if any(f in SHEET_FORMATS for f in settings.get("formats") or []):
        out.append(u"Sheets: {0}".format(
            u"sheet set '{0}'".format(settings["sheet_set"]) if settings.get("sheet_set")
            else u"every sheet"))
        out.append(u"File names: {0}".format(settings.get("pattern")))
    if PDF in (settings.get("formats") or []):
        if settings.get("combine_pdf"):
            out.append(u"PDF: one combined file per model")
        out.append(u"PDF setup: {0}".format(settings.get("pdf_setup") or u"Revit's default"))
    if DWG in (settings.get("formats") or []):
        out.append(u"DWG setup: {0}".format(settings.get("dwg_setup") or u"Revit's default"))
    out.append(u"Into: {0}{1}".format(settings.get("out_folder"),
                                      u" (a folder per model)"
                                      if settings.get("subfolder_per_model") else u""))
    return out


# --- Names ---------------------------------------------------------------------------
def tokens(pattern):
    """Parameter names used in a pattern, in order, without repeats."""
    out = []
    for t in _TOKEN.findall(to_text(pattern)):
        t = t.strip()
        if t and t not in out:
            out.append(t)
    return out


def clean_filename(name):
    """Safe as a Windows file name: illegal characters become '-', no trailing dots or
    spaces, at most MAX_NAME characters. Never empty."""
    s = _ILLEGAL.sub(u"-", to_text(name))
    s = re.sub(u"\\s+", u" ", s).strip().rstrip(u". ")
    if len(s) > MAX_NAME:
        s = s[:MAX_NAME].rstrip(u". ")
    return s or u"unnamed"


def fill(pattern, values):
    """(file name, [tokens with no value]). values: {token: text}; a token is looked up
    exactly, then ignoring case."""
    missing = []
    lower = dict((k.lower(), v) for k, v in values.items())

    def sub(m):
        key = m.group(1).strip()
        value = values.get(key)
        if value is None:
            value = lower.get(key.lower())
        if value is None or to_text(value) == u"":
            missing.append(key)
            return u""
        return to_text(value)

    return clean_filename(_TOKEN.sub(sub, to_text(pattern))), missing


def unique(names):
    """Same order; repeats (ignoring case) get ' (2)', ' (3)'..."""
    seen, out = {}, []
    for n in names:
        k = n.lower()
        seen[k] = seen.get(k, 0) + 1
        if seen[k] == 1:
            out.append(n)
            continue
        i = seen[k]
        while (u"{0} ({1})".format(n, i)).lower() in seen:
            i += 1
        candidate = u"{0} ({1})".format(n, i)
        seen[candidate.lower()] = 1
        out.append(candidate)
    return out


def sheet_names(settings, sheets, common):
    """sheets: [{"id", "label", "values": {param: text}}]; common: model-level values
    ({Model}, {Date}, Project Information). Returns [{"id", "label", "name", "missing"}]."""
    out = []
    for s in sheets:
        values = dict(common)
        values.update(s.get("values") or {})
        name, missing = fill(settings.get("pattern") or DEFAULT_PATTERN, values)
        out.append({"id": s["id"], "label": s.get("label") or u"", "name": name,
                    "missing": missing})
    for item, name in zip(out, unique([o["name"] for o in out])):
        item["name"] = name
    return out


def model_file_name(model_label, suffix=u""):
    base = re.sub(u"\\.(rvt|rte)$", u"", to_text(model_label), flags=re.IGNORECASE)
    base = base.replace(u"\\", u"/").split(u"/")[-1]
    return clean_filename(base + suffix)
