# -*- coding: utf-8 -*-
"""Model Review summary: one row per model across the checks, and review.html.
Pure Python (no Revit), unit-tested."""
import datetime
import io
import os

from modelaudit import csvio, linkcheck
from modelaudit.csvio import to_text

from . import plan

HEADERS = ["Model", "Opened", "Standards items", "Link problems", "Link checks",
           "Warnings", "Warning types", "Notes"]
NOT_RUN = u"-"
FAILED = u"Failed"


def new_model(label):
    """The per-model record the runner fills in."""
    return {"label": label, "opened": False, "error": u"", "standards": None,
            "check_errors": {}}


def _link_counts(findings):
    out = {}
    for f in findings or []:
        p, c = out.get(f["model"], (0, 0))
        if f["level"] == linkcheck.PROBLEM:
            p += 1
        else:
            c += 1
        out[f["model"]] = (p, c)
    return out


def _warning_counts(records):
    out = {}
    for r in records or []:
        ws = r.get("warnings", [])
        types = set(w.get("guid") or w.get("text") for w in ws)
        out[r["label"]] = (len(ws), len(types))
    return out


def model_rows(models, checks, findings=None, warn_records=None):
    """Rows under HEADERS. A check not chosen shows '-', one that failed on that model
    shows 'Failed' (the reason is in Notes)."""
    links = _link_counts(findings)
    warns = _warning_counts(warn_records)
    rows = []
    for m in models:
        label = m["label"]
        if not m.get("opened"):
            rows.append([label, u"No", NOT_RUN, NOT_RUN, NOT_RUN, NOT_RUN, NOT_RUN,
                         u"Couldn't open: {0}".format(m.get("error") or u"unknown error")])
            continue
        errs = m.get("check_errors") or {}

        def cells(check, values):
            if check not in checks:
                return [NOT_RUN] * len(values)
            if check in errs:
                return [FAILED] * len(values)
            return list(values)

        row = [label, u"Yes"]
        row += cells(plan.STANDARDS, [m.get("standards") or 0])
        row += cells(plan.LINKS, links.get(label, (0, 0)))
        row += cells(plan.WARNINGS, warns.get(label, (0, 0)))
        notes = [u"{0}: {1}".format(plan.SHORT[c], errs[c]) for c in checks if c in errs]
        row.append(u"; ".join(notes))
        rows.append(row)
    return rows


def totals(models, checks, findings=None, warn_records=None):
    opened = sum(1 for m in models if m.get("opened"))
    problems, to_check = linkcheck.summary(findings or [])
    return {"models": len(models), "opened": opened, "failed": len(models) - opened,
            "link_problems": problems if plan.LINKS in checks else None,
            "link_checks": to_check if plan.LINKS in checks else None,
            "warnings": (sum(len(r.get("warnings", [])) for r in warn_records or [])
                         if plan.WARNINGS in checks else None)}


def escape(value):
    return (to_text(value).replace(u"&", u"&amp;").replace(u"<", u"&lt;")
            .replace(u">", u"&gt;").replace(u'"', u"&quot;").replace(u"'", u"&#39;"))


def _metric(value, label):
    shown = NOT_RUN if value is None else value
    return u'<div class="metric"><strong>{0}</strong><span>{1}</span></div>'.format(
        escape(shown), escape(label))


def _cell(i, value):
    text = to_text(value)
    cls = u""
    if i >= 2 and text == FAILED:
        cls = u' class="bad"'
    elif i in (3, 5) and text not in (u"", u"0", NOT_RUN):
        cls = u' class="warn"'
    elif i == 1 and text == u"No":
        cls = u' class="bad"'
    return u"<td{0}>{1}</td>".format(cls, escape(text))


def build_html(models, checks, rows, tot, reports, now=None):
    """reports: {check: relative path} (plan.report_paths)."""
    now = now or datetime.datetime.now()
    head = u"".join(u"<th>{0}</th>".format(escape(h)) for h in HEADERS)
    body = u"".join(
        u"<tr><th class=\"label\">{0}</th>{1}</tr>".format(
            escape(r[0]), u"".join(_cell(i, v) for i, v in enumerate(r) if i))
        for r in rows)
    table = (u'<div class="table-wrap"><table><thead><tr>{0}</tr></thead><tbody>{1}'
             u'</tbody></table></div>'.format(head, body)) if rows else \
        u'<p class="empty">No models were reviewed.</p>'
    cards = []
    for cid, label in plan.CHECKS:
        if cid not in checks:
            continue
        path = reports.get(cid)
        link = (u'<a href="{0}">Open the {1} report</a>'.format(escape(path), escape(
            plan.SHORT[cid].lower())) if path else u'<span class="muted">No report (no model '
                                                    u'was read)</span>')
        cards.append(u'<div class="card"><h3>{0}</h3><p>{1}</p>{2}</div>'.format(
            escape(plan.SHORT[cid]), escape(label), link))
    return u"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Model Review</title>
<style>
:root {{ --ink:#172a3a; --muted:#647789; --line:#dce5eb; --paper:#fff; --canvas:#f2f6f8; --navy:#102b40; --teal:#087e83; --bad:#b42318; --warn:#9a6700; }}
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
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:12px; }}
.card {{ padding:16px; border:1px solid var(--line); border-radius:12px; background:var(--paper); }}
.card h3 {{ margin:0 0 4px; font-size:16px; }}
.card p {{ margin:0 0 10px; color:var(--muted); }}
a {{ color:var(--teal); font-weight:700; }}
section {{ margin-top:18px; border:1px solid var(--line); border-radius:12px; background:var(--paper); overflow:hidden; }}
section h2 {{ margin:0; padding:14px 18px; border-bottom:1px solid var(--line); font-size:18px; }}
.table-wrap {{ overflow:auto; }}
table {{ width:100%; border-collapse:collapse; }}
th,td {{ padding:9px 12px; border-bottom:1px solid #edf1f3; text-align:left; vertical-align:top; overflow-wrap:anywhere; }}
th {{ background:#f8fafb; color:#4a5d6d; font-size:12px; }}
th.label {{ min-width:200px; color:var(--ink); }}
td.bad {{ color:var(--bad); font-weight:700; }}
td.warn {{ color:var(--warn); font-weight:700; }}
.muted,.empty {{ color:var(--muted); }}
.empty {{ margin:18px; }}
@media (max-width:800px) {{ .metrics {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
</style>
</head>
<body>
<header>
<h1>Model Review</h1>
<p>{models} model(s) · {failed} couldn't be opened · Generated {generated}</p>
</header>
<main>
<div class="metrics">{m1}{m2}{m3}{m4}</div>
<div class="cards">{cards}</div>
<section><h2>By model</h2>{table}</section>
</main>
</body>
</html>
""".format(models=tot["models"], failed=tot["failed"],
           generated=escape(now.strftime("%Y-%m-%d %H:%M")),
           m1=_metric(tot["opened"], u"Models reviewed"),
           m2=_metric(tot["failed"], u"Couldn't open"),
           m3=_metric(tot["link_problems"], u"Link problems"),
           m4=_metric(tot["warnings"], u"Warnings"),
           cards=u"".join(cards), table=table)


def write(folder, models, checks, findings=None, warn_records=None, reports=None, now=None):
    """Write review.html and review_summary.csv. Returns (html path, rows, totals)."""
    rows = model_rows(models, checks, findings, warn_records)
    tot = totals(models, checks, findings, warn_records)
    csvio.write_csv(os.path.join(folder, plan.SUMMARY_CSV), HEADERS, rows)
    path = os.path.join(folder, plan.SUMMARY_FILE)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(to_text(build_html(models, checks, rows, tot, reports or {}, now=now)))
    return path, rows, tot
