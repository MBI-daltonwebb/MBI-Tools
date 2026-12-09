# -*- coding: utf-8 -*-
"""Self-contained HTML report for the Warnings tool. Pure Python."""
import datetime
import io
import os

from . import csvio, warncheck


def escape(value):
    return (csvio.to_text(value)
            .replace(u"&", u"&amp;")
            .replace(u"<", u"&lt;")
            .replace(u">", u"&gt;")
            .replace(u'"', u"&quot;")
            .replace(u"'", u"&#39;"))


def _table(headers, rows, first_header=None):
    out = [u'<div class="table-wrap"><table>',
           u"<thead><tr>" +
           u"".join(u"<th>{0}</th>".format(escape(h)) for h in headers) +
           u"</tr></thead><tbody>"]
    for row in rows:
        out.append(u"<tr>")
        for i, value in enumerate(row):
            tag = u"th" if i == 0 and first_header else u"td"
            cls = u' class="label"' if tag == u"th" else u""
            out.append(u"<{0}{1}>{2}</{0}>".format(tag, cls, escape(value)))
        out.append(u"</tr>")
    out.append(u"</tbody></table></div>")
    return u"".join(out)


def _option_values(values):
    out = []
    seen = set()
    for value in values:
        key = csvio.to_text(value).lower()
        if key not in seen:
            seen.add(key)
            out.append(csvio.to_text(value))
    out.sort(key=lambda s: s.lower())
    return out


def _warning_table(records):
    headers = warncheck.WARNING_HEADERS
    out = [u'<div class="table-wrap warning-detail-wrap"><table id="warning-detail">',
           u"<thead><tr>" +
           u"".join(u"<th>{0}</th>".format(escape(h)) for h in headers) +
           u"</tr></thead><tbody>"]
    for m in records:
        for w in m.get("warnings", []):
            warning_type = warncheck.classify(w.get("text"))[0]
            model = m["label"]
            out.append(u'<tr data-model="{0}" data-type="{1}">'.format(
                escape(model), escape(warning_type)))
            row = [model, warning_type, warncheck._clean(w.get("text")),
                   csvio.to_text(w.get("severity")),
                   u"; ".join(csvio.to_text(i) for i in w.get("elements") or []),
                   u"; ".join(csvio.to_text(i) for i in w.get("additional") or []),
                   m.get("source") or u""]
            for i, value in enumerate(row):
                tag = u"th" if i == 0 else u"td"
                cls = u' class="label"' if tag == u"th" else u""
                out.append(u"<{0}{1}>{2}</{0}>".format(tag, cls, escape(value)))
            out.append(u"</tr>")
    out.append(u"</tbody></table></div>")
    return u"".join(out)


def build_html(records, failures, now=None):
    now = now or datetime.datetime.now()
    groups = warncheck.group(records)
    total = sum(len(m.get("warnings", [])) for m in records)
    model_rows = warncheck.model_rows(records)
    type_headers, type_rows = warncheck.type_matrix(records)

    model_table = _table(["Model", "Warnings", "Types", "Most common", "Source"],
                         model_rows, first_header=True)
    type_table = _table(type_headers, type_rows, first_header=True)
    warning_table = _warning_table(records)
    model_values = _option_values([m["label"] for m in records])
    type_values = _option_values([warncheck.classify(w.get("text"))[0]
                                  for m in records for w in m.get("warnings", [])])
    model_options = u"".join(u'<option value="{0}">{0}</option>'.format(escape(v))
                             for v in model_values)
    type_options = u"".join(u'<option value="{0}">{0}</option>'.format(escape(v))
                            for v in type_values)

    failure_rows = [[label, err] for label, err, _ in failures]
    failures_html = (_table(["Model", "Error"], failure_rows, first_header=True)
                     if failure_rows else u'<p class="empty">No model failures.</p>')

    html = u"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Revit Warnings Report</title>
  <style>
    :root {{ --ink:#172a3a; --muted:#647789; --line:#dce5eb; --paper:#fff; --canvas:#f2f6f8; --navy:#102b40; --teal:#087e83; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--canvas); color:var(--ink); font:14px/1.5 "Segoe UI",Arial,sans-serif; }}
    header {{ padding:28px clamp(20px,4vw,56px); background:var(--navy); color:white; }}
    header p {{ margin:4px 0 0; color:#c1d0d9; }}
    h1 {{ margin:0; font-size:clamp(24px,3vw,34px); }}
    main {{ max-width:1540px; margin:auto; padding:24px clamp(16px,3vw,40px) 54px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-bottom:18px; }}
    .metric {{ padding:16px; border:1px solid var(--line); border-radius:12px; background:var(--paper); }}
    .metric strong {{ display:block; font-size:28px; color:var(--teal); }}
    .metric span {{ color:var(--muted); font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    section {{ margin-top:18px; border:1px solid var(--line); border-radius:12px; background:var(--paper); overflow:hidden; }}
    section h2 {{ margin:0; padding:14px 18px; border-bottom:1px solid var(--line); font-size:18px; }}
    .table-wrap {{ overflow:auto; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ padding:9px 12px; border-bottom:1px solid #edf1f3; text-align:left; vertical-align:top; overflow-wrap:anywhere; }}
    th {{ background:#f8fafb; color:#4a5d6d; font-size:12px; }}
    th.label {{ min-width:160px; color:var(--ink); }}
    .warning-detail-wrap {{ max-height:70vh; }}
    #warning-detail {{ table-layout:fixed; min-width:1180px; }}
    #warning-detail th:nth-child(1),#warning-detail td:nth-child(1) {{ width:14%; }}
    #warning-detail th:nth-child(2),#warning-detail td:nth-child(2) {{ width:17%; }}
    #warning-detail th:nth-child(3),#warning-detail td:nth-child(3) {{ width:29%; }}
    #warning-detail th:nth-child(4),#warning-detail td:nth-child(4) {{ width:8%; }}
    #warning-detail th:nth-child(5),#warning-detail td:nth-child(5) {{ width:12%; }}
    #warning-detail th:nth-child(6),#warning-detail td:nth-child(6) {{ width:12%; }}
    #warning-detail th:nth-child(7),#warning-detail td:nth-child(7) {{ width:8%; }}
    #warning-detail thead th {{ position:sticky; top:0; z-index:2; box-shadow:0 1px 0 var(--line); }}
    tbody tr:last-child th,tbody tr:last-child td {{ border-bottom:none; }}
    .empty {{ margin:18px; color:var(--muted); }}
    .filters {{ display:flex; align-items:end; gap:12px; flex-wrap:wrap; padding:14px 18px; border-bottom:1px solid var(--line); }}
    .filter {{ display:grid; gap:5px; color:var(--muted); font-size:12px; font-weight:700; }}
    select {{ min-height:38px; min-width:220px; max-width:100%; padding:8px 10px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; }}
    .filter-count {{ margin-left:auto; color:var(--muted); font-weight:700; }}
    #warning-detail tbody tr[hidden] {{ display:none; }}
    button {{ min-height:38px; padding:8px 14px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; font-weight:700; cursor:pointer; }}
    @media (max-width:800px) {{ .metrics {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
  </style>
</head>
<body>
  <header>
    <h1>Revit Warnings</h1>
    <p>{folder_count} model(s) read · {failure_count} failed · Generated {generated}</p>
  </header>
  <main>
    <div class="metrics">
      <div class="metric"><strong>{total}</strong><span>Total warnings</span></div>
      <div class="metric"><strong>{types}</strong><span>Warning types</span></div>
      <div class="metric"><strong>{models}</strong><span>Models read</span></div>
      <div class="metric"><strong>{failures}</strong><span>Failed models</span></div>
    </div>
    <section><h2>Warnings by type</h2>{type_table}</section>
    <section><h2>Warnings by model</h2>{model_table}</section>
    <section>
      <h2>Every warning</h2>
      <div class="filters">
        <label class="filter">Model
          <select id="model-filter"><option value="">All models</option>{model_options}</select>
        </label>
        <label class="filter">Warning type
          <select id="type-filter"><option value="">All warning types</option>{type_options}</select>
        </label>
        <button type="button" id="clear-filters">Clear filters</button>
        <span class="filter-count" id="filter-count"></span>
      </div>
      {warning_table}
    </section>
    <section><h2>Model failures</h2>{failures_html}</section>
  </main>
</body>
<script>
(function () {{
  var modelFilter = document.getElementById("model-filter");
  var typeFilter = document.getElementById("type-filter");
  var clearButton = document.getElementById("clear-filters");
  var count = document.getElementById("filter-count");
  var rows = document.querySelectorAll("#warning-detail tbody tr");

  function applyFilters() {{
    var model = modelFilter.value;
    var type = typeFilter.value;
    var visible = 0;
    for (var i = 0; i < rows.length; i++) {{
      var row = rows[i];
      var show = (!model || row.getAttribute("data-model") === model) &&
                 (!type || row.getAttribute("data-type") === type);
      row.hidden = !show;
      if (show) visible++;
    }}
    count.textContent = visible + " of " + rows.length + " warnings";
  }}

  modelFilter.addEventListener("change", applyFilters);
  typeFilter.addEventListener("change", applyFilters);
  clearButton.addEventListener("click", function () {{
    modelFilter.value = "";
    typeFilter.value = "";
    applyFilters();
  }});
  applyFilters();
}}());
</script>
</html>
"""
    return html.format(
        folder_count=len(records),
        failure_count=len(failures),
        generated=escape(now.strftime("%Y-%m-%d %H:%M")),
        total=escape(total),
        types=escape(len(groups)),
        models=escape(len(records)),
        failures=escape(len(failures)),
        type_table=type_table,
        model_table=model_table,
        warning_table=warning_table,
        failures_html=failures_html,
        model_options=model_options,
        type_options=type_options)


def write_report(folder, records, failures, name="warnings.html", now=None):
    path = os.path.join(folder, name)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(csvio.to_text(build_html(records, failures, now=now)))
    return path
