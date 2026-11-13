# -*- coding: utf-8 -*-
"""CSV read/write that behaves the same in IronPython 2.7 and CPython 3.

Files are UTF-8 with a BOM (so Excel opens them correctly), the same as the
Dynamo version. The csv module is avoided because IronPython's doesn't handle
unicode. Pure Python.
"""
import io
import os

try:
    _TEXT = unicode  # noqa: F821  (IronPython 2.7)
except NameError:
    _TEXT = str


def to_text(value):
    """Any value -> text. None -> ''. Never raises."""
    if value is None:
        return u""
    if isinstance(value, _TEXT):
        return value
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except Exception:
            return value.decode("latin-1")
    try:
        return _TEXT(value)
    except Exception:
        try:
            return _TEXT(repr(value))
        except Exception:
            return u""


def escape(value):
    s = to_text(value)
    if any(ch in s for ch in (u",", u"\n", u"\r", u'"')):
        s = u'"' + s.replace(u'"', u'""') + u'"'
    return s


def write_csv(path, headers, rows):
    folder = os.path.dirname(path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder)
    with io.open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(u",".join(escape(h) for h in headers) + u"\r\n")
        for row in rows:
            f.write(u",".join(escape(v) for v in row) + u"\r\n")


def parse(text):
    """CSV text -> list of rows (lists of text). Handles quotes, "" and
    line breaks inside quoted values."""
    rows, row, field = [], [], []
    i, n, quoted = 0, len(text), False
    while i < n:
        ch = text[i]
        if quoted:
            if ch == u'"':
                if i + 1 < n and text[i + 1] == u'"':
                    field.append(u'"')
                    i += 1
                else:
                    quoted = False
            else:
                field.append(ch)
        elif ch == u'"':
            quoted = True
        elif ch == u",":
            row.append(u"".join(field))
            field = []
        elif ch in (u"\r", u"\n"):
            if ch == u"\r" and i + 1 < n and text[i + 1] == u"\n":
                i += 1
            row.append(u"".join(field))
            rows.append(row)
            row, field = [], []
        else:
            field.append(ch)
        i += 1
    if field or row:
        row.append(u"".join(field))
        rows.append(row)
    return rows


def read_dicts(path):
    """CSV file -> list of {header: value}. Missing cells come back as ''."""
    with io.open(path, "r", encoding="utf-8-sig") as f:
        rows = parse(f.read())
    if not rows:
        return []
    headers = rows[0]
    out = []
    for r in rows[1:]:
        if len(r) == 1 and r[0] == u"":
            continue  # blank line
        out.append(dict((h, r[i] if i < len(r) else u"") for i, h in enumerate(headers)))
    return out
