# -*- coding: utf-8 -*-
"""Self-contained HTML report for the Links and Coordinates tool. Pure Python."""
import datetime
import io
import os

from . import csvio, linkcheck


def escape(value):
    return (csvio.to_text(value)
            .replace(u"&", u"&amp;")
            .replace(u"<", u"&lt;")
            .replace(u">", u"&gt;")
            .replace(u'"', u"&quot;")
            .replace(u"'", u"&#39;"))


def _options(values):
    seen = set()
    unique = []
    for value in values:
        key = csvio.to_text(value).lower()
        if key not in seen:
            seen.add(key)
            unique.append(csvio.to_text(value))
    unique.sort(key=lambda value: value.lower())
    return u"".join(u'<option value="{0}">{0}</option>'.format(escape(value))
                    for value in unique)


def _table(headers, rows, first_header=False, table_id=None, attributes=None):
    table_attr = u' id="{0}"'.format(escape(table_id)) if table_id else u""
    out = [u'<div class="table-wrap"><table{0}>'.format(table_attr),
           u"<thead><tr>" +
           u"".join(u"<th>{0}</th>".format(escape(header)) for header in headers) +
           u"</tr></thead><tbody>"]
    for index, row in enumerate(rows):
        attrs = attributes[index] if attributes else {}
        data_attrs = u"".join(u' data-{0}="{1}"'.format(key, escape(value))
                              for key, value in attrs.items())
        out.append(u"<tr{0}>".format(data_attrs))
        for column, value in enumerate(row):
            tag = u"th" if column == 0 and first_header else u"td"
            cls = u' class="label"' if tag == u"th" else u""
            out.append(u"<{0}{1}>{2}</{0}>".format(tag, cls, escape(value)))
        out.append(u"</tr>")
    out.append(u"</tbody></table></div>")
    return u"".join(out)


def _filtered_table(headers, rows, table_id, attributes, model_values, level_values=None):
    model_options = _options(model_values)
    filters = [
        u'<div class="filters"><label class="filter">Model'
        u'<select class="model-filter"><option value="">All models</option>{0}</select>'
        u"</label>".format(model_options)
    ]
    if level_values is not None:
        filters.append(
            u'<label class="filter">Level'
            u'<select class="level-filter"><option value="">All levels</option>{0}</select>'
            u"</label>".format(_options(level_values)))
    filters.append(u'<button type="button" class="clear-filters">Clear filters</button>')
    filters.append(u'<span class="filter-count"></span></div>')
    return (u"".join(filters) +
            _table(headers, rows, first_header=True, table_id=table_id,
                   attributes=attributes))


def build_html(records, findings, reference, failures, now=None, pins=None):
    now = now or datetime.datetime.now()
    pins = pins or []
    model_values = [model["label"] for model in records]
    pin_rows = linkcheck.pin_rows(pins)
    pinned_now, pin_failed, pin_skipped = linkcheck.pin_summary(pins)
    pins_html = (_filtered_table(linkcheck.PIN_HEADERS, pin_rows, "pin-detail",
                                 [{"model": r["model"]} for r in pins], model_values)
                 if pin_rows else
                 u'<p class="empty">Every placed link copy was already pinned.</p>')
    finding_rows = linkcheck.finding_rows(findings)
    finding_attributes = [{"model": finding["model"], "level": finding["level"]}
                          for finding in findings]
    link_rows = linkcheck.link_rows(records)
    link_attributes = [{"model": row[0]} for row in link_rows]
    coordinate_rows = linkcheck.coordinate_rows(records, reference)
    problems, checks = linkcheck.summary(findings)
    link_count = sum(len(model.get("links", [])) for model in records)
    copy_count = sum(len(link.get("instances") or [])
                     for model in records for link in model.get("links", []))

    coordinates_html = (_table(linkcheck.COORD_HEADERS, coordinate_rows, first_header=True)
                        if coordinate_rows else u'<p class="empty">No model coordinates.</p>')
    findings_html = (_filtered_table(
        linkcheck.FINDING_HEADERS, finding_rows, "finding-detail", finding_attributes,
        model_values, [linkcheck.PROBLEM, linkcheck.CHECK])
        if finding_rows else u'<p class="empty">No link or coordinate findings.</p>')
    links_html = (_filtered_table(
        linkcheck.LINK_HEADERS, link_rows, "link-detail", link_attributes, model_values)
        if link_rows else u'<p class="empty">No links were found.</p>')
    failure_rows = [[label, error] for label, error, _ in failures]
    failures_html = (_table(["Model", "Error"], failure_rows, first_header=True)
                     if failure_rows else u'<p class="empty">No model failures.</p>')

    html = u"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Revit Links and Coordinates Report</title>
  <style>
    :root {{ --ink:#172a3a; --muted:#647789; --line:#dce5eb; --paper:#fff; --canvas:#f2f6f8; --navy:#102b40; --teal:#087e83; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--canvas); color:var(--ink); font:14px/1.5 "Segoe UI",Arial,sans-serif; }}
    header {{ padding:28px clamp(20px,4vw,56px); background:var(--navy); color:white; }}
    header p {{ margin:4px 0 0; color:#c1d0d9; }}
    h1 {{ margin:0; font-size:clamp(24px,3vw,34px); }}
    main {{ max-width:1600px; margin:auto; padding:24px clamp(16px,3vw,40px) 54px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:18px; }}
    .metric {{ padding:16px; border:1px solid var(--line); border-radius:12px; background:var(--paper); }}
    .metric strong {{ display:block; font-size:28px; color:var(--teal); }}
    .metric span {{ color:var(--muted); font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    section {{ margin-top:18px; border:1px solid var(--line); border-radius:12px; background:var(--paper); overflow:hidden; }}
    section h2 {{ margin:0; padding:14px 18px; border-bottom:1px solid var(--line); font-size:18px; }}
    .table-wrap {{ overflow:auto; max-height:70vh; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ padding:9px 12px; border-bottom:1px solid #edf1f3; text-align:left; vertical-align:top; overflow-wrap:anywhere; }}
    th {{ background:#f8fafb; color:#4a5d6d; font-size:12px; }}
    th.label {{ min-width:160px; color:var(--ink); }}
    thead th {{ position:sticky; top:0; z-index:2; box-shadow:0 1px 0 var(--line); }}
    tbody tr:last-child th,tbody tr:last-child td {{ border-bottom:none; }}
    .empty {{ margin:18px; color:var(--muted); }}
    .filters {{ display:flex; align-items:end; gap:12px; flex-wrap:wrap; padding:14px 18px; border-bottom:1px solid var(--line); }}
    .filter {{ display:grid; gap:5px; color:var(--muted); font-size:12px; font-weight:700; }}
    select {{ min-height:38px; min-width:220px; max-width:100%; padding:8px 10px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; }}
    .filter-count {{ margin-left:auto; color:var(--muted); font-weight:700; }}
    tbody tr[hidden] {{ display:none; }}
    button {{ min-height:38px; padding:8px 14px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; font-weight:700; cursor:pointer; }}
  </style>
</head>
<body>
  <header>
    <h1>Links and Coordinates</h1>
    <p>{model_count} model(s) read · {failure_count} failed · Reference: {reference} · Generated {generated}</p>
  </header>
  <main>
    <div class="metrics">
      <div class="metric"><strong>{problem_count}</strong><span>Problems</span></div>
      <div class="metric"><strong>{check_count}</strong><span>Checks</span></div>
      <div class="metric"><strong>{link_count}</strong><span>Link records</span></div>
      <div class="metric"><strong>{copy_count}</strong><span>Placed copies</span></div>
      <div class="metric"><strong>{pinned_now}</strong><span>Pinned this run</span></div>
      <div class="metric"><strong>{pin_left}</strong><span>Still not pinned</span></div>
      <div class="metric"><strong>{model_count}</strong><span>Models read</span></div>
      <div class="metric"><strong>{failure_count}</strong><span>Failed models</span></div>
    </div>
    <section><h2>Shared coordinates</h2>{coordinates_html}</section>
    <section><h2>Findings</h2>{findings_html}</section>
    <section><h2>Pinning</h2>{pins_html}</section>
    <section><h2>Links and placements</h2>{links_html}</section>
    <section><h2>Model failures</h2>{failures_html}</section>
  </main>
  <script>
  (function () {{
    var tables = document.querySelectorAll(".filters");
    for (var i = 0; i < tables.length; i++) {{
      (function (filters) {{
        var section = filters.parentNode;
        var table = section.querySelector("table");
        var modelFilter = filters.querySelector(".model-filter");
        var levelFilter = filters.querySelector(".level-filter");
        var clearButton = filters.querySelector(".clear-filters");
        var count = filters.querySelector(".filter-count");
        var rows = table.querySelectorAll("tbody tr");
        function applyFilters() {{
          var model = modelFilter.value;
          var level = levelFilter ? levelFilter.value : "";
          var visible = 0;
          for (var j = 0; j < rows.length; j++) {{
            var row = rows[j];
            var show = (!model || row.getAttribute("data-model") === model) &&
                       (!level || row.getAttribute("data-level") === level);
            row.hidden = !show;
            if (show) visible++;
          }}
          count.textContent = visible + " of " + rows.length + " rows";
        }}
        modelFilter.addEventListener("change", applyFilters);
        if (levelFilter) levelFilter.addEventListener("change", applyFilters);
        clearButton.addEventListener("click", function () {{
          modelFilter.value = "";
          if (levelFilter) levelFilter.value = "";
          applyFilters();
        }});
        applyFilters();
      }}(tables[i]));
    }}
  }}());
  </script>
</body>
</html>
"""
    return html.format(
        model_count=escape(len(records)),
        failure_count=escape(len(failures)),
        reference=escape(reference or u"none"),
        generated=escape(now.strftime("%Y-%m-%d %H:%M")),
        problem_count=escape(problems),
        check_count=escape(checks),
        link_count=escape(link_count),
        copy_count=escape(copy_count),
        coordinates_html=coordinates_html,
        findings_html=findings_html,
        links_html=links_html,
        failures_html=failures_html,
        pinned_now=escape(pinned_now),
        pin_left=escape(pin_failed + pin_skipped),
        pins_html=pins_html)


def write_report(folder, records, findings, reference, failures,
                 name="links_and_coordinates.html", now=None, pins=None):
    path = os.path.join(folder, name)
    with io.open(path, "w", encoding="utf-8") as report:
        report.write(csvio.to_text(build_html(records, findings, reference, failures,
                                              now=now, pins=pins)))
    return path
