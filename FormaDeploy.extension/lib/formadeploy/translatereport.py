# -*- coding: utf-8 -*-
"""Self-contained HTML report for Translation Copy (D91). Pure Python, no Revit.

Opens in the browser when step 2 finishes, so the team doesn't miss the links to review.
Same look as the Links and Coordinates report (modelaudit/linkreport.py).
"""
import datetime
import io

from . import translateplan as tp


def _text(value):
    if value is None:
        return u""
    try:
        return value if isinstance(value, type(u"")) else u"{0}".format(value)
    except Exception:
        return u"{0}".format(str(value).decode("utf-8", "replace"))


def escape(value):
    return (_text(value).replace(u"&", u"&amp;").replace(u"<", u"&lt;")
            .replace(u">", u"&gt;").replace(u'"', u"&quot;").replace(u"'", u"&#39;"))


FIX = (tp.RELINK_FAILED, tp.NOT_IDENTIFIED)
ON_ORIGINAL = (tp.ON_ORIGINAL_LEFT_OUT, tp.ON_ORIGINAL_LOCAL)


def _by_link(rows):
    return sorted(rows, key=lambda r: (r[0].lower(), r[1].lower()))


def outside_models(rows):
    """One row per model that isn't in the copy set:
    [model, linked in (copies), loaded in the original, what to do]. Loaded lists the copies
    whose original had it loaded; those are the ones to reload."""
    groups = {}
    for r in rows:
        if r[2] != tp.UNLOADED_OUTSIDE:
            continue
        g = groups.setdefault(r[1].lower(), {"name": r[1], "in": [], "yes": [], "unknown": []})
        g["in"].append(r[0])
        if r[3] == "Yes":
            g["yes"].append(r[0])
        elif r[3] != "No":
            g["unknown"].append(r[0])
    out = []
    for key in sorted(groups):
        g = groups[key]
        if g["yes"]:
            loaded = u"Yes, in " + u", ".join(sorted(g["yes"]))
            todo = (u"Reload it in " + u", ".join(sorted(g["yes"])) + u" if those sheets "
                    u"need it (from the original, or a translated copy if one is made).")
        elif g["unknown"]:
            loaded = u"Not known"
            todo = u"Check the original; reload it in the copy if its sheets show it."
        else:
            loaded = u"No"
            todo = u"Nothing to do: it was unloaded in the original too."
        out.append([g["name"], u", ".join(sorted(g["in"])), loaded, todo])
    return out


def sections(record):
    rows = tp.report_rows(record)
    return {
        "outside": outside_models(rows),
        "fix": _by_link([r for r in rows if r[2] in FIX]),
        "original": _by_link([r for r in rows if r[2] in ON_ORIGINAL]),
        "kept": _by_link([r for r in rows if r[2] == tp.KEPT_UNLOADED]),
    }


def counts(record):
    sec = sections(record)
    models = record["models"]
    return {
        "copies": sum(1 for m in models if m.get("copy")),
        "done": sum(1 for m in models if m["status"] == tp.DONE),
        "failed": sum(1 for m in models if m["status"] == tp.FAILED),
        "outside": len(sec["outside"]),
        "reload": sum(1 for r in sec["outside"] if r[2].startswith(u"Yes")),
        "fix": len(sec["fix"]),
    }


def _table(headers, rows, row_classes=None, filterable=False):
    cls = u' class="filterable"' if filterable else u""
    out = [u'<div class="table-wrap"><table{0}><thead><tr>'.format(cls)]
    out.extend(u"<th>{0}</th>".format(escape(h)) for h in headers)
    out.append(u"</tr></thead><tbody>")
    for i, row in enumerate(rows):
        rc = (row_classes or {}).get(i, u"")
        out.append(u'<tr data-copy="{0}"{1}>'.format(
            escape(row[0]), u' class="{0}"'.format(rc) if rc else u""))
        out.extend(u"<td>{0}</td>".format(escape(v)) for v in row)
        out.append(u"</tr>")
    out.append(u"</tbody></table></div>")
    return u"".join(out)


def _section(title, note, body, empty, count=None):
    head = escape(title) + (u' <span class="badge">{0}</span>'.format(count)
                            if count is not None else u"")
    return (u'<section><h2>{0}</h2>{1}{2}</section>'.format(
        head, u'<p class="note">{0}</p>'.format(note) if note else u"",
        body if body else u'<p class="empty">{0}</p>'.format(empty)))


def build_html(record, now=None):
    now = now or datetime.datetime.now()
    c = counts(record)
    sec = sections(record)
    host = u""
    for m in record["models"]:
        if m["key"] == record.get("host"):
            host = m["name"]
    link_cols = [u"Copy", u"Link", u"Outcome", u"Loaded in the original", u"What to do"]

    outside_html = _section(
        u"Not copied: models outside the copy set",
        u"Linked inside models of the set, but not in the host model, so they weren't copied. "
        u"Every link to them is <strong>unloaded</strong> in the copies. Highlighted rows were "
        u"loaded in the original: reload them where those sheets need them.",
        _table([u"Model", u"Linked in", u"Loaded in the original", u"What to do"],
               sec["outside"],
               dict((i, u"act") for i, r in enumerate(sec["outside"])
                    if r[2].startswith(u"Yes"))) if sec["outside"] else u"",
        u"None: every linked model is in the copy set.", len(sec["outside"]))
    fix_html = _section(
        u"Links to fix", u"Fix these, then run step 2 again on the same record.",
        _table(link_cols, sec["fix"], dict((i, u"warn") for i in range(len(sec["fix"]))),
               filterable=True) if sec["fix"] else u"",
        u"None.", len(sec["fix"]))
    original_html = _section(
        u"Still pointing at the original",
        u"Models you left out of the copy set, and links that aren't cloud models.",
        _table(link_cols, sec["original"], filterable=True) if sec["original"] else u"",
        u"None.", len(sec["original"]))
    kept_html = (
        u'<section><details><summary><h2>Unloaded in the original too '
        u'<span class="badge">{0}</span></h2></summary><p class="note">These links point at the '
        u'copies and stay unloaded, as in the original. Nothing to do.</p>{1}</details>'
        u'</section>'.format(len(sec["kept"]), _table(link_cols, sec["kept"], filterable=True))
        if sec["kept"] else u"")
    copies = sorted(set(r[0] for k in ("fix", "original", "kept") for r in sec[k]),
                    key=lambda v: v.lower())
    filter_html = (
        u'<div class="filters"><label class="filter">Show links in copy<select id="copy-filter">'
        u'<option value="">All copies</option>{0}</select></label></div>'.format(
            u"".join(u'<option value="{0}">{0}</option>'.format(escape(v)) for v in copies))
        if copies else u"")
    copies_html = _section(u"Copies", None, _table(
        [u"Model", u"Status", u"Copy model GUID", u"Note"], tp.summary_rows(record)), u"")
    callout = u""
    if c["reload"] or c["fix"]:
        bits = []
        if c["reload"]:
            bits.append(u"{0} model(s) outside the copy set were loaded in the original and "
                        u"are now unloaded".format(c["reload"]))
        if c["fix"]:
            bits.append(u"{0} link(s) need fixing".format(c["fix"]))
        callout = u'<div class="callout"><strong>To do:</strong> {0}.</div>'.format(
            u"; ".join(bits))

    return u"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Translation Copy: links to review</title>
  <style>
    :root {{ --ink:#172a3a; --muted:#647789; --line:#dce5eb; --paper:#fff; --canvas:#f2f6f8; --navy:#102b40; --teal:#087e83; --act:#fff4d6; --actline:#e0a800; --warn:#fde8e8; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--canvas); color:var(--ink); font:14px/1.5 "Segoe UI",Arial,sans-serif; }}
    header {{ padding:28px clamp(20px,4vw,56px); background:var(--navy); color:white; }}
    header p {{ margin:4px 0 0; color:#c1d0d9; }}
    h1 {{ margin:0; font-size:clamp(24px,3vw,34px); }}
    main {{ max-width:1600px; margin:auto; padding:24px clamp(16px,3vw,40px) 54px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:18px; }}
    .metric {{ padding:16px; border:1px solid var(--line); border-radius:12px; background:var(--paper); }}
    .metric strong {{ display:block; font-size:28px; color:var(--teal); }}
    .metric.act strong {{ color:#a06b00; }}
    .metric span {{ color:var(--muted); font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    .callout {{ padding:14px 18px; border:1px solid var(--actline); border-radius:12px; background:var(--act); margin-bottom:18px; }}
    section {{ margin-top:18px; border:1px solid var(--line); border-radius:12px; background:var(--paper); overflow:hidden; }}
    section h2 {{ display:inline-block; margin:0; padding:14px 18px; font-size:18px; }}
    section > h2 {{ display:block; border-bottom:1px solid var(--line); }}
    details > summary {{ cursor:pointer; border-bottom:1px solid var(--line); list-style-position:inside; padding-left:18px; }}
    details > summary h2 {{ padding-left:6px; }}
    .badge {{ display:inline-block; min-width:24px; padding:0 8px; border-radius:12px; background:#e7eef2; color:var(--muted); font-size:13px; text-align:center; }}
    p.note {{ margin:0; padding:10px 18px; color:var(--muted); border-bottom:1px solid var(--line); }}
    .table-wrap {{ overflow:auto; max-height:70vh; }}
    table {{ width:100%; border-collapse:collapse; }}
    td:nth-child(-n+3) {{ min-width:150px; }}
    th,td {{ padding:9px 12px; border-bottom:1px solid #edf1f3; text-align:left; vertical-align:top; overflow-wrap:anywhere; }}
    th {{ background:#f8fafb; color:#4a5d6d; font-size:12px; }}
    thead th {{ position:sticky; top:0; z-index:2; box-shadow:0 1px 0 var(--line); }}
    tr.act td {{ background:var(--act); }}
    tr.act td:first-child {{ box-shadow:inset 4px 0 0 var(--actline); }}
    tr.warn td {{ background:var(--warn); }}
    tbody tr[hidden] {{ display:none; }}
    .empty {{ margin:18px; color:var(--muted); }}
    .filters {{ display:flex; align-items:end; gap:12px; margin:18px 0 0; }}
    .filter {{ display:grid; gap:5px; color:var(--muted); font-size:12px; font-weight:700; }}
    select {{ min-height:38px; min-width:260px; padding:8px 10px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; }}
  </style>
</head>
<body>
  <header>
    <h1>Translation Copy: links to review</h1>
    <p>Host model: {host} · Target folder: {target} · Generated {generated}</p>
  </header>
  <main>
    <div class="metrics">
      <div class="metric"><strong>{copies}</strong><span>Copies made</span></div>
      <div class="metric"><strong>{done}</strong><span>Done</span></div>
      <div class="metric"><strong>{failed}</strong><span>Failed</span></div>
      <div class="metric"><strong>{outside}</strong><span>Not copied</span></div>
      <div class="metric act"><strong>{reload}</strong><span>To reload</span></div>
      <div class="metric"><strong>{fix}</strong><span>Links to fix</span></div>
    </div>
    {callout}
    {outside_html}
    {filter_html}
    {fix_html}
    {original_html}
    {kept_html}
    {copies_html}
  </main>
  <script>
    (function () {{
      var select = document.getElementById("copy-filter");
      if (!select) return;
      select.addEventListener("change", function () {{
        var tables = document.querySelectorAll("table.filterable");
        for (var t = 0; t < tables.length; t++) {{
          var rows = tables[t].tBodies[0].rows;
          for (var i = 0; i < rows.length; i++) {{
            rows[i].hidden = !!(select.value && rows[i].getAttribute("data-copy") !== select.value);
          }}
        }}
      }});
    }})();
  </script>
</body>
</html>
""".format(
        host=escape(host), target=escape(record["target"].get("label")),
        generated=escape(now.strftime("%Y-%m-%d %H:%M")),
        copies=c["copies"], done=c["done"], failed=c["failed"], outside=c["outside"],
        reload=c["reload"], fix=c["fix"], callout=callout, outside_html=outside_html,
        filter_html=filter_html, fix_html=fix_html, original_html=original_html,
        kept_html=kept_html, copies_html=copies_html)


def html_path_for(path):
    return path[:-5] + "_links_report.html" if path.lower().endswith(".json") \
        else path + "_links_report.html"


def write_html(record, path, now=None):
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(build_html(record, now))
    return path
