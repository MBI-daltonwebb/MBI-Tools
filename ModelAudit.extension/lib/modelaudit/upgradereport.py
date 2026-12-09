# -*- coding: utf-8 -*-
"""Upgrade QA Compare output (D92): CSVs and a self-contained HTML report. Pure Python."""
import datetime
import io
import os

from . import csvio, upgradeqa
from .linkreport import _table, escape

FINDINGS_FILE = u"upgrade_findings.csv"
SUMMARY_FILE = u"upgrade_summary.csv"
COUNTS_FILE = u"upgrade_counts.csv"
HTML_FILE = u"upgrade_qa.html"
MAX_HTML_ROWS = 5000   # every finding is in the CSV; the page stays usable


def new_compare_folder(out_root, now=None):
    now = now or datetime.datetime.now()
    base = os.path.join(out_root, upgradeqa.COMPARE_PREFIX + now.strftime("%Y%m%d_%H%M%S"))
    path, i = base, 2
    while os.path.exists(path):
        path = u"{0}_{1}".format(base, i)
        i += 1
    os.makedirs(path)
    return path


def _options(values):
    seen, out = set(), []
    for v in values:
        t = csvio.to_text(v)
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    out.sort(key=lambda t: t.lower())
    return u"".join(u'<option value="{0}">{0}</option>'.format(escape(t)) for t in out)


def _filtered(headers, rows, attributes, filters):
    """A table with a select per filter: filters = [(attribute, label, values)]."""
    bar = [u'<div class="filters">']
    for key, label, values in filters:
        bar.append(u'<label class="filter">{0}<select data-key="{1}"><option value="">All'
                   u'</option>{2}</select></label>'.format(escape(label), escape(key),
                                                         _options(values)))
    bar.append(u'<button type="button" class="clear-filters">Clear filters</button>'
               u'<span class="filter-count"></span></div>')
    return u"".join(bar) + _table(headers, rows, first_header=True, attributes=attributes)


def build_html(result, before_name, after_name, now=None):
    now = now or datetime.datetime.now()
    findings = result["findings"]
    problems, checks = upgradeqa.summary_counts(findings)
    shown = findings[:MAX_HTML_ROWS]
    rows = upgradeqa.finding_rows(shown)
    attrs = [{"model": f["model"], "area": f["area"], "level": f["level"]} for f in shown]
    models = [f["model"] for f in findings]
    if rows:
        findings_html = _filtered(upgradeqa.FINDING_HEADERS, rows, attrs, [
            ("model", u"Model", models), ("area", u"Area", [f["area"] for f in findings]),
            ("level", u"Level", [upgradeqa.PROBLEM, upgradeqa.CHECK])])
        if len(findings) > MAX_HTML_ROWS:
            findings_html = (u'<p class="note">Showing the first {0} of {1}; every finding is '
                             u'in {2}.</p>'.format(MAX_HTML_ROWS, len(findings),
                                                   escape(FINDINGS_FILE)) + findings_html)
    else:
        findings_html = u'<p class="empty">Nothing changed between the two runs.</p>'

    summary = result["summary"]
    summary_html = (_filtered(upgradeqa.SUMMARY_HEADERS, summary,
                              [{"model": r[0], "area": r[1]} for r in summary],
                              [("model", u"Model", [r[0] for r in summary]),
                               ("area", u"Area", [r[1] for r in summary])])
                    if summary else u'<p class="empty">No instances read.</p>')
    counts = result["counts"]
    counts_html = (_filtered(upgradeqa.COUNT_HEADERS, counts, [{"model": r[0]} for r in counts],
                             [("model", u"Model", [r[0] for r in counts])])
                   if counts else u'<p class="empty">No element counts read.</p>')
    pairs = [[b, a] for b, a in result["pairs"]]
    pairs += [[b, u"(not paired)"] for b in result["only_before"]]
    pairs += [[u"(not paired)", a] for a in result["only_after"]]
    pairs_html = (_table([u"Earlier run", u"Later run"], pairs, first_header=True)
                  if pairs else u'<p class="empty">No models.</p>')

    html = u"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Upgrade QA Compare</title>
  <style>
    :root {{ --ink:#172a3a; --muted:#647789; --line:#dce5eb; --paper:#fff; --canvas:#f2f6f8; --navy:#102b40; --teal:#087e83; --red:#b3261e; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--canvas); color:var(--ink); font:14px/1.5 "Segoe UI",Arial,sans-serif; }}
    header {{ padding:28px clamp(20px,4vw,56px); background:var(--navy); color:white; }}
    header p {{ margin:4px 0 0; color:#c1d0d9; }}
    h1 {{ margin:0; font-size:clamp(24px,3vw,34px); }}
    main {{ max-width:1600px; margin:auto; padding:24px clamp(16px,3vw,40px) 54px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:18px; }}
    .metric {{ padding:16px; border:1px solid var(--line); border-radius:12px; background:var(--paper); }}
    .metric strong {{ display:block; font-size:28px; color:var(--teal); }}
    .metric.bad strong {{ color:var(--red); }}
    .metric span {{ color:var(--muted); font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    section {{ margin-top:18px; border:1px solid var(--line); border-radius:12px; background:var(--paper); overflow:hidden; }}
    section h2 {{ margin:0; padding:14px 18px; border-bottom:1px solid var(--line); font-size:18px; }}
    .table-wrap {{ overflow:auto; max-height:70vh; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ padding:9px 12px; border-bottom:1px solid #edf1f3; text-align:left; vertical-align:top; overflow-wrap:anywhere; white-space:pre-wrap; }}
    th {{ background:#f8fafb; color:#4a5d6d; font-size:12px; }}
    th.label {{ min-width:160px; color:var(--ink); }}
    thead th {{ position:sticky; top:0; z-index:2; box-shadow:0 1px 0 var(--line); }}
    .empty,.note {{ margin:18px; color:var(--muted); }}
    .filters {{ display:flex; align-items:end; gap:12px; flex-wrap:wrap; padding:14px 18px; border-bottom:1px solid var(--line); }}
    .filter {{ display:grid; gap:5px; color:var(--muted); font-size:12px; font-weight:700; }}
    select {{ min-height:38px; min-width:200px; max-width:100%; padding:8px 10px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; }}
    .filter-count {{ margin-left:auto; color:var(--muted); font-weight:700; }}
    tbody tr[hidden] {{ display:none; }}
    button {{ min-height:38px; padding:8px 14px; border:1px solid #cbd7df; border-radius:7px; background:white; color:var(--ink); font:inherit; font-weight:700; cursor:pointer; }}
  </style>
</head>
<body>
  <header>
    <h1>Upgrade QA Compare</h1>
    <p>Earlier: {before} · Later: {after} · Generated {generated}</p>
  </header>
  <main>
    <div class="metrics">
      <div class="metric bad"><strong>{problems}</strong><span>Problems</span></div>
      <div class="metric"><strong>{checks}</strong><span>Checks</span></div>
      <div class="metric"><strong>{pairs}</strong><span>Models paired</span></div>
      <div class="metric"><strong>{unpaired}</strong><span>Not paired</span></div>
    </div>
    <section><h2>Findings</h2>{findings_html}</section>
    <section><h2>Instances by category and type</h2>{summary_html}</section>
    <section><h2>Element counts by category</h2>{counts_html}</section>
    <section><h2>Models</h2>{pairs_html}</section>
  </main>
  <script>
  (function () {{
    var bars = document.querySelectorAll(".filters");
    for (var i = 0; i < bars.length; i++) {{
      (function (bar) {{
        var table = bar.parentNode.querySelector("table");
        var selects = bar.querySelectorAll("select");
        var count = bar.querySelector(".filter-count");
        var rows = table.querySelectorAll("tbody tr");
        function apply() {{
          var visible = 0;
          for (var j = 0; j < rows.length; j++) {{
            var show = true;
            for (var k = 0; k < selects.length; k++) {{
              var v = selects[k].value;
              if (v && rows[j].getAttribute("data-" + selects[k].getAttribute("data-key")) !== v) show = false;
            }}
            rows[j].hidden = !show;
            if (show) visible++;
          }}
          count.textContent = visible + " of " + rows.length + " rows";
        }}
        for (var k = 0; k < selects.length; k++) selects[k].addEventListener("change", apply);
        bar.querySelector(".clear-filters").addEventListener("click", function () {{
          for (var k = 0; k < selects.length; k++) selects[k].value = "";
          apply();
        }});
        apply();
      }}(bars[i]));
    }}
  }}());
  </script>
</body>
</html>
"""
    return html.format(before=escape(before_name), after=escape(after_name),
                       generated=escape(now.strftime("%Y-%m-%d %H:%M")),
                       problems=escape(problems), checks=escape(checks),
                       pairs=escape(len(result["pairs"])),
                       unpaired=escape(len(result["only_before"]) + len(result["only_after"])),
                       findings_html=findings_html, summary_html=summary_html,
                       counts_html=counts_html, pairs_html=pairs_html)


def write_results(folder, result, before_name, after_name, now=None):
    """Write the CSVs and the HTML report; returns the report's path."""
    csvio.write_csv(os.path.join(folder, FINDINGS_FILE), upgradeqa.FINDING_HEADERS,
                    upgradeqa.finding_rows(result["findings"]))
    csvio.write_csv(os.path.join(folder, SUMMARY_FILE), upgradeqa.SUMMARY_HEADERS,
                    result["summary"])
    csvio.write_csv(os.path.join(folder, COUNTS_FILE), upgradeqa.COUNT_HEADERS,
                    result["counts"])
    path = os.path.join(folder, HTML_FILE)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(csvio.to_text(build_html(result, before_name, after_name, now)))
    return path


def compare_folders(before_folder, after_folder, out_root, running_year=None,
                    attachment=u"Overlay", now=None):
    """Load two run folders, compare, write the results to a new UpgradeCompare_ folder.
    Returns (folder, html path, result)."""
    _, before = upgradeqa.load_run(before_folder)
    _, after = upgradeqa.load_run(after_folder)
    result = upgradeqa.compare_runs(before, after, running_year, attachment)
    folder = new_compare_folder(out_root, now)
    html = write_results(folder, result, os.path.basename(before_folder),
                         os.path.basename(after_folder), now)
    return folder, html, result
