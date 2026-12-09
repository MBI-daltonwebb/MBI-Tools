# -*- coding: utf-8 -*-
"""Parse and build model names. Pure Python (no Revit API); unit-tested.

Format:  PN{6 digits or ######}_{NAME}[_{BUILDING}]_{YEAR}_{DISC}
  PN123456_SANDBOX_2025_ARCH          single building
  PN123456_SANDBOX_LIBRARY_2025_ARCH  multi-building

Building names are free-form (LIBRARY, GYM, NORTH-TOWER), so they can't be
recognised from the name alone. The job's building list is passed in, and
the word before the year counts as a building only if it's on that list.
Without a list, everything between PN and the year is the project name.
Anything after the discipline code (_Central, _jsmith, ...) is ignored.
"""
import ntpath
import re

from . import config

_EXT_RE = re.compile(r"(\.\d{4})?\.rvt$", re.IGNORECASE)
_BACKUP_RE = re.compile(r"\.\d{4}\.rvt$", re.IGNORECASE)
_PREFIX_RE = re.compile(
    r"^PN(?P<pn>(?:\d{6}|#{6}))_(?P<rest>.+)_(?P<year>\d{4})$", re.IGNORECASE)
_YEAR_DISC_RE = re.compile(
    r"(?:^|[^A-Za-z0-9])20\d{2}[^A-Za-z0-9]+([A-Z]+)$", re.IGNORECASE)
_BUILDING_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]*$")
_ILLEGAL_CHARS = set('\\/:*?"<>|')


class InvalidNameError(ValueError):
    pass


class ParsedName(object):
    def __init__(self, pn, name, bldg, year, disc, junk, source, code=None):
        self.pn = pn
        self.code = code or disc  # the word as written: "ARCH", "A", "ARCHITECTURAL"...
        self.name = name
        self.bldg = bldg        # "" when there's no building
        self.year = year
        self.disc = disc
        self.junk = junk
        self.source = source

    @property
    def key(self):
        return model_key(self.bldg, self.disc)

    def __repr__(self):
        return "ParsedName(pn={0}, name={1}, bldg={2}, year={3}, disc={4}, junk={5})".format(
            self.pn, self.name, self.bldg, self.year, self.disc, self.junk)


def model_key(bldg, disc):
    """'LIBRARY/ARCH', or just 'ARCH' with no building. Unique per deployment."""
    return "{0}/{1}".format(bldg, disc) if bldg else disc


def base_name(path_or_name):
    """'C:\\x\\PN.._ARCH.rvt' or 'Autodesk Docs://P/PN.._ARCH.rvt' -> 'PN.._ARCH'."""
    return _EXT_RE.sub("", ntpath.basename(path_or_name.strip()))


def is_backup_file(filename):
    """Revit backups look like Model.0001.rvt."""
    return bool(_BACKUP_RE.search(filename))


def normalize_discipline(token, letters=True):
    """Discipline code for a word, or None. letters=False ignores one-letter
    aliases (A, M, ...), which are only safe in the strict PN_..._YEAR_X format."""
    t = token.strip().upper()
    if t in config.DISCIPLINES:
        return t
    if len(t) == 1 and not letters:
        return None
    return config.DISCIPLINE_ALIASES.get(t)


def _year_discipline_code(text):
    """Discipline token only when it follows a year at the end of a filename."""
    stem = re.sub(r"\.(rte|rvt)$", "", ntpath.basename((text or "").strip()),
                  flags=re.IGNORECASE)
    match = _YEAR_DISC_RE.search(stem)
    return match.group(1).upper() if match else None


def discipline_suffix(text):
    """Discipline at the end of a template-style name such as Template-2023-A."""
    code = _year_discipline_code(text)
    return normalize_discipline(code) if code else None


def discipline_in(text):
    """Discipline in a free-form name. A final YEAR-DISC suffix takes precedence."""
    stem = re.sub(r"\.(rte|rvt)$", "", ntpath.basename((text or "").strip()), flags=re.IGNORECASE)
    disc = discipline_suffix(text)
    if disc:
        return disc
    for token in reversed(re.split(r"[^A-Za-z0-9]+", stem)):
        disc = normalize_discipline(token, letters=False) if token else None
        if disc:
            return disc
    return None


def discipline_of(path_or_name):
    """Discipline of a model: from the firm format if it parses (one-letter
    codes included), else from any recognised word in the name."""
    parsed = parse(path_or_name)
    return parsed.disc if parsed else discipline_in(path_or_name)


def clean_building(text):
    """' North Tower ' -> 'NORTH-TOWER'."""
    return re.sub(r"\s+", "-", (text or "").strip()).upper()


def _building_set(buildings):
    return set(clean_building(b) for b in (buildings or ()) if b)


def _split_building(rest, buildings):
    """'SANDBOX_LIBRARY' + {'LIBRARY'} -> ('SANDBOX', 'LIBRARY')."""
    tokens = rest.split("_")
    if len(tokens) > 1 and tokens[-1].upper() in buildings:
        return "_".join(tokens[:-1]), tokens[-1].upper()
    return rest, ""


def parse(path_or_name, buildings=None):
    """Return a ParsedName, or None if the name doesn't follow the format.

    buildings: the job's building names. Without them, no building is read.
    """
    known = _building_set(buildings)
    tokens = base_name(path_or_name).split("_")
    # Scan from the end so trailing junk is skipped and a discipline word
    # inside the project name doesn't win.
    for i in range(len(tokens) - 1, 0, -1):
        disc = normalize_discipline(tokens[i])
        if disc is None:
            continue
        m = _PREFIX_RE.match("_".join(tokens[:i]))
        if m:
            name, bldg = _split_building(m.group("rest"), known)
            return ParsedName(m.group("pn"), name, bldg, m.group("year"),
                              disc, tokens[i + 1:], path_or_name, tokens[i].upper())
    return None


def clean_pn(text):
    """Accept six digits or '######', optionally prefixed with PN."""
    t = (text or "").strip().upper()
    return t[2:] if t.startswith("PN") else t


def validate_parts(pn, name, year, buildings=None):
    errors = []
    if not re.match(r"^(?:\d{6}|#{6})$", pn or ""):
        errors.append("Project number must be 6 digits or ###### (got '{0}').".format(pn))
    if not name or not name.strip():
        errors.append("Project name is required.")
    elif name != name.strip():
        errors.append("Project name can't start or end with whitespace.")
    elif any(c in _ILLEGAL_CHARS for c in name):
        errors.append("Project name can't contain any of \\ / : * ? \" < > |")
    elif "_" in name and name.split("_")[-1].upper() in _building_set(buildings):
        errors.append("Project name can't end with a building name ('{0}').".format(
            name.split("_")[-1]))
    if not re.match(r"^\d{4}$", str(year or "")):
        errors.append("Year must be 4 digits (got '{0}').".format(year))
    return errors


def validate_building(bldg):
    """None if OK, else the problem. Expects a cleaned (upper-case) name."""
    if not bldg:
        return None
    if "_" in bldg:
        return "Building '{0}' can't contain underscores; use a hyphen (e.g. NORTH-TOWER).".format(bldg)
    if not _BUILDING_RE.match(bldg):
        return "Building '{0}' can only use letters, numbers and hyphens.".format(bldg)
    if len(bldg) > config.BUILDING_MAX_LENGTH:
        return "Building '{0}' is longer than {1} characters.".format(bldg, config.BUILDING_MAX_LENGTH)
    # One-letter buildings (A, B, ...) are fine: a building sits before the year,
    # where a letter is never read as a discipline.
    if re.match(r"^\d{4}$", bldg) or normalize_discipline(bldg, letters=False):
        return "Building '{0}' would be confused with a year or discipline.".format(bldg)
    return None


def discipline_letter(disc):
    """One-letter code for a discipline (ARCH -> A), from config's aliases."""
    for alias, code in config.DISCIPLINE_ALIASES.items():
        if len(alias) == 1 and code == disc:
            return alias
    raise InvalidNameError("No one-letter code for '{0}' in config.py.".format(disc))


def uses_letters(parsed_names):
    """True if most parsed names or file paths end in a one-letter code."""
    codes = []
    for item in parsed_names:
        if isinstance(item, ParsedName):
            codes.append(item.code)
            continue
        if not item:
            continue
        parsed = parse(item)
        if parsed:
            codes.append(parsed.code)
        else:
            code = _year_discipline_code(item)
            if code and normalize_discipline(code):
                codes.append(code)
    return bool(codes) and sum(1 for code in codes if len(code) == 1) * 2 > len(codes)


def build_name(pn, name, year, disc, bldg="", letter=False):
    """New model name. letter=True uses one-letter codes where one exists."""
    bldg = clean_building(bldg)
    errors = validate_parts(pn, name, year, [bldg])
    if disc not in config.DISCIPLINES:
        errors.append("Unknown discipline '{0}'.".format(disc))
    bad_bldg = validate_building(bldg)
    if bad_bldg:
        errors.append(bad_bldg)
    if errors:
        raise InvalidNameError(" ".join(errors))
    template = config.NAME_TEMPLATE_BUILDING if bldg else config.NAME_TEMPLATE
    short_codes = [alias for alias, discipline in config.DISCIPLINE_ALIASES.items()
                   if len(alias) == 1 and discipline == disc]
    code = short_codes[0] if letter and short_codes else disc
    result = template.format(pn=pn, name=name, bldg=bldg, year=year, disc=code)
    parsed = parse(result, [bldg])
    if parsed is None or (parsed.pn, parsed.bldg, parsed.disc) != (pn, bldg, disc):
        raise InvalidNameError("'{0}' wouldn't parse back to the same model.".format(result))
    return result
