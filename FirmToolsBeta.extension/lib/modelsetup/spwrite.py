# -*- coding: utf-8 -*-
"""Write a Revit shared parameter file (.txt). Pure Python.

Inverse of spfile.parse(). Input is the same shape spfile.parse() returns:
  {"groups": {id: name}, "params": [...], "meta": ..., "extra_columns": [...]}

Everything that was read is written back: the columns the editor doesn't show
(datacategory, usermodifiable, hidewhennoeditable), the META row, and any
column this module doesn't know ("extra"). Names and descriptions are written
exactly as they are, except that tabs and line breaks (which would split the
row) become spaces.

Written the way Revit writes it: UTF-16 LE with BOM, CRLF, GUIDs lowercase
without braces, no blank lines. Group IDs are kept; a group name used by a
parameter but missing from groups gets the next free number.

Safety (the firm's file is used by every project):
- A file Revit couldn't load is never written: serialize() raises
  SharedParameterFileError listing every problem (see problems()).
- write() saves to a temporary file next to the real one, reads it back and
  checks it, and only then replaces the real file. A failed save leaves the
  real file as it was.
- write(backup=True) first copies the real file to _backups/ next to it,
  dated; the newest KEEP_BACKUPS are kept.
"""
import datetime
import hashlib
import io
import os
import re
import shutil

from . import spfile

_DEFAULT_META = {"header": [u"VERSION", u"MINVERSION"], "values": [u"2", u"1"]}
_PARAM_COLUMNS = [u"GUID", u"NAME", u"DATATYPE", u"DATACATEGORY", u"GROUP", u"VISIBLE",
                  u"DESCRIPTION", u"USERMODIFIABLE", u"HIDEWHENNOEDITABLE", u"HIDEWHENNOVALUE"]

# Characters Revit doesn't allow in parameter names.
PROHIBITED_NAME_CHARS = u"\\{}[]|;<>?`~"

BACKUP_FOLDER = u"_backups"
KEEP_BACKUPS = 10


class SharedParameterFileError(ValueError):
    """The data would make a file Revit can't load. .problems lists why."""

    def __init__(self, problems):
        ValueError.__init__(self, u"\n".join(problems))
        self.problems = problems


class SaveError(IOError):
    """Writing failed. The message says what state the real file is in."""


def clean(text):
    """Typed text for a cell: one line, no spaces at the ends. Tabs and line
    breaks would split the row (everything after them is lost), so they
    become spaces. For values read from a file, the writer uses _one_line()."""
    return _one_line(text).strip()


def _one_line(text):
    t = u"{0}".format(text if text is not None else u"")
    for ch in (u"\r\n", u"\r", u"\n", u"\t"):
        t = t.replace(ch, u" ")
    return t


def bad_name_chars(name):
    """The characters in name that Revit doesn't allow, in order, once each."""
    out = []
    for ch in name or u"":
        if ch in PROHIBITED_NAME_CHARS and ch not in out:
            out.append(ch)
    return out


def problems(data):
    """Why data can't be written as a shared parameter file (empty = fine)."""
    out = []
    names = {}
    for gid, gname in sorted((data.get(u"groups") or {}).items()):
        key = clean(gname).lower()
        if not key:
            out.append(u"Group ID {0} has no name.".format(gid))
        elif key in names:
            out.append(u"Two groups are named '{0}'.".format(clean(gname)))
        names[key] = gid
    seen = {}
    for i, p in enumerate(data.get(u"params") or [], 1):
        name = clean(p.get(u"name"))
        label = name or u"Parameter {0}".format(i)
        if not name:
            out.append(u"Parameter {0} has no name.".format(i))
        bad = bad_name_chars(name)
        if bad:
            out.append(u"{0}: Revit doesn't allow {1} in a name.".format(
                label, u" ".join(bad)))
        guid = spfile.norm_guid(p.get(u"guid"))
        if not guid:
            out.append(u"{0}: the GUID isn't valid ({1}).".format(label, p.get(u"guid") or u""))
        elif guid in seen:
            out.append(u"{0}: same GUID as {1}.".format(label, seen[guid]))
        else:
            seen[guid] = label
        if not clean(p.get(u"group")):
            out.append(u"{0} isn't in a group (Revit needs every parameter in one).".format(
                label))
        if not clean(p.get(u"datatype")):
            out.append(u"{0} has no data type.".format(label))
        elif spfile.is_family_type(p.get(u"datatype")) and not clean(p.get(u"datacategory")):
            out.append(u"{0} is a Family Type parameter with no category (make Family Type "
                       u"parameters in Revit's own editor).".format(label))
    return out


def rename_group(data, old, new):
    """Rename group old to new in data: same group ID, and every parameter in it
    follows. Models don't store the file's groups, so this is safe for them.
    Returns None if done, or why not (nothing is changed then)."""
    new = clean(new)
    if not new:
        return u"The group name can't be blank."
    groups = data.get(u"groups") or {}
    gids = [gid for gid, name in groups.items() if name == old]
    if not gids:
        return u"There's no group named '{0}'.".format(old)
    for gid, name in groups.items():
        if name != old and name.lower() == new.lower():
            return u"A group named '{0}' already exists.".format(name)
    for gid in gids:
        groups[gid] = new
    for p in data.get(u"params") or []:
        if p.get(u"group") == old:
            p[u"group"] = new
    return None


def _sort_key(gid):
    s = u"{0}".format(gid)
    return (0, int(s), s) if s.isdigit() else (1, 0, s)


def _group_ids(groups, params):
    """(name -> id, [(id, name)] in ID order). Keeps the IDs in groups; a group
    name only used by a parameter gets the next free number."""
    ordered = [(u"{0}".format(gid), clean(name))
               for gid, name in sorted(groups.items(), key=lambda kv: _sort_key(kv[0]))]
    name_to_id = {}
    for gid, name in ordered:
        name_to_id.setdefault(name, gid)
    used = set(gid for gid, _ in ordered)
    n = 1
    for p in params:
        name = clean(p.get(u"group"))
        if name and name not in name_to_id:
            while u"{0}".format(n) in used:
                n += 1
            gid = u"{0}".format(n)
            used.add(gid)
            name_to_id[name] = gid
            ordered.append((gid, name))
    return name_to_id, ordered


def serialize(data):
    """{"groups": {id: name}, "params": [...]} -> unicode text of a .txt file.
    Raises SharedParameterFileError if Revit couldn't load the result."""
    found = problems(data)
    if found:
        raise SharedParameterFileError(found)
    params = data.get(u"params") or []
    name_to_id, ordered = _group_ids(data.get(u"groups") or {}, params)
    meta = data.get(u"meta") or _DEFAULT_META
    extra = [c for c in (data.get(u"extra_columns") or [])
             if c.upper() not in spfile.KNOWN_PARAM_COLUMNS]

    lines = [
        u"# This is a Revit shared parameter file.",
        u"# Do not edit manually.",
        u"\t".join([u"*META"] + [_one_line(c) for c in meta.get(u"header") or []]),
        u"\t".join([u"META"] + [_one_line(c) for c in meta.get(u"values") or []]),
        u"*GROUP\tID\tNAME",
    ]
    for gid, name in ordered:
        lines.append(u"GROUP\t{0}\t{1}".format(gid, name))
    lines.append(u"\t".join([u"*PARAM"] + _PARAM_COLUMNS + [_one_line(c) for c in extra]))
    for p in params:
        values = p.get(u"extra") or {}
        lines.append(u"\t".join([
            u"PARAM",
            spfile.norm_guid(p.get(u"guid")),
            _one_line(p.get(u"name")),
            clean(p.get(u"datatype")),
            clean(p.get(u"datacategory")),
            name_to_id[clean(p.get(u"group"))],
            u"1" if p.get(u"visible", True) else u"0",
            _one_line(p.get(u"description")),
            clean(p.get(u"usermodifiable")) or u"1",
            clean(p.get(u"hidewhennoeditable")) or u"0",
            clean(p.get(u"hidewhennovalue")) or u"0",
        ] + [_one_line(values.get(c, u"")) for c in extra]))
    lines.append(u"")
    return u"\r\n".join(lines)


def encode(data):
    """Bytes of the file: UTF-16 LE with BOM, what Revit writes."""
    return b"\xff\xfe" + serialize(data).encode("utf-16-le")


# --- backups ---------------------------------------------------------------------

def backup_dir(path):
    return os.path.join(os.path.dirname(os.path.abspath(path)), BACKUP_FOLDER)


def backup_path(path, when):
    """'S:\\Std\\Firm.txt' -> 'S:\\Std\\_backups\\Firm.txt.2026-11-30_171500.bak'
    (.bak, so it isn't picked as a shared parameter file by mistake)."""
    return os.path.join(backup_dir(path), u"{0}.{1}.bak".format(
        os.path.basename(path), when.strftime(u"%Y-%m-%d_%H%M%S")))


_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}(-\d+)?\.bak$")


def list_backups(path):
    """Backups of path (exactly '<name>.<date>.bak', so 'Firm.txt' never claims
    'Firm.txt.old's backups), newest first."""
    folder = backup_dir(path)
    if not os.path.isdir(folder):
        return []
    head = os.path.basename(path).lower() + u"."
    found = [f for f in os.listdir(folder)
             if f.lower().startswith(head) and _STAMP.match(f[len(head):])]
    return [os.path.join(folder, f) for f in sorted(found, key=_stamp_key, reverse=True)]


def _stamp_key(name):
    """Sort by date, then by the -n of a second backup in the same second."""
    stamp = name.rsplit(u".", 2)[-2]  # '2026-11-30_171500' or '2026-11-30_171500-2'
    parts = stamp.split(u"-")
    if len(parts) == 4:
        return (u"-".join(parts[:3]), int(parts[3]))
    return (stamp, 1)


def latest_backup(path):
    found = list_backups(path)
    return found[0] if found else None


def make_backup(path, now=None, keep=KEEP_BACKUPS):
    """Copy path into _backups/ (dated) and remove all but the newest keep.
    Returns the backup's path."""
    now = now or datetime.datetime.now()
    folder = backup_dir(path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    target = backup_path(path, now)
    n = 1
    while os.path.exists(target):  # two saves in one second
        n += 1
        target = backup_path(path, now)[:-4] + u"-{0}.bak".format(n)
    shutil.copyfile(path, target)
    for old in list_backups(path)[keep:]:
        try:
            os.remove(old)
        except OSError:
            pass
    return target


# --- writing ---------------------------------------------------------------------

def file_hash(path):
    """MD5 of the file's bytes, or None if it isn't there. Used to see whether
    someone else changed the file since it was opened."""
    if not path or not os.path.isfile(path):
        return None
    with io.open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _read_bytes(path):
    with io.open(path, "rb") as f:
        return f.read()


def _check(raw, text, where):
    """The bytes at where must be raw, and read back to the same text."""
    got = _read_bytes(where)
    if got != raw:
        raise SaveError(u"what was written to {0} doesn't match.".format(where))
    if serialize(spfile.parse(spfile.decode(got))) != text:
        raise SaveError(u"{0} doesn't read back the same.".format(where))


def _replace(src, dst):
    """Put src in dst's place in one step where the system allows it."""
    replace = getattr(os, "replace", None)  # Python 3
    if replace is not None:
        replace(src, dst)
        return
    try:
        import clr  # noqa: F401  (IronPython)
        from System.IO import File
    except ImportError:
        File = None
    if File is not None:
        if File.Exists(dst):
            File.Replace(src, dst, None)
        else:
            File.Move(src, dst)
        return
    os.rename(src, dst)  # Python 2 without .NET: fails if dst exists


def write(path, data, backup=False, now=None):
    """Save data to path. Returns the backup's path (backup=True and the file
    was there) or None.

    Nothing is touched if the data has problems (SharedParameterFileError).
    The file is written to <path>.saving next to it, read back and checked,
    then put in place of the real file. On any failure the real file is as it
    was (SaveError says so); if even the fallback copy fails, the message says
    where the checked copy and the backup are."""
    text = serialize(data)
    raw = b"\xff\xfe" + text.encode("utf-16-le")
    tmp = path + u".saving"
    before = _read_bytes(path) if os.path.isfile(path) else None
    try:
        with io.open(tmp, "wb") as f:
            f.write(raw)
        _check(raw, text, tmp)
    except Exception as ex:
        _remove_quietly(tmp)
        raise SaveError(u"Not saved, the file wasn't changed: couldn't write a checked "
                        u"copy next to it ({0}).".format(ex))
    saved = None
    if backup and os.path.isfile(path):
        try:
            saved = make_backup(path, now)
        except Exception as ex:
            _remove_quietly(tmp)
            raise SaveError(u"Not saved, the file wasn't changed: couldn't make the backup "
                            u"in {0} ({1}).".format(backup_dir(path), ex))
    try:
        _replace(tmp, path)
    except Exception as ex:
        # Some network folders refuse a one-step replace. The checked copy is
        # still there, so copy it over and check the result.
        try:
            shutil.copyfile(tmp, path)
            _check(raw, text, path)
        except Exception as ex2:
            try:
                untouched = before is not None and _read_bytes(path) == before
            except Exception:
                untouched = False
            state = (u"The file wasn't changed." if untouched else
                     u"The real file may be damaged.")
            raise SaveError(
                u"Not saved: Windows refused to replace the file ({0}; then {1}). {2} "
                u"Your version, checked, is in {3}{4}. Rename it to {5} to use it.".format(
                    ex, ex2, state, tmp,
                    u"; the file as it was is in {0}".format(saved) if saved else u"",
                    os.path.basename(path)))
        _remove_quietly(tmp)
    return saved


def _remove_quietly(path):
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
