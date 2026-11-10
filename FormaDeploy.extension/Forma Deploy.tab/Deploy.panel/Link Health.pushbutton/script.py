# -*- coding: utf-8 -*-
"""Check the active model: is cloud worksharing really set up, and do any links still point to local or network paths?"""
__title__ = "Link\nHealth"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from formadeploy import report

output = script.get_output()
doc = HOST_APP.doc

if doc is None or doc.IsFamilyDocument:
    forms.alert("Open a project model first.", exitscript=True)

output.print_md("## Link health: {0}".format(doc.Title))
output.print_md(report.worksharing_line(doc))

rows, problems = report.link_rows(doc)
if rows:
    output.print_table(rows, columns=["Link", "Location", "Status", "Type", "Nested", "Problem"])
else:
    output.print_md("No Revit links in this model.")
output.print_md("**{0} link(s) need attention.**".format(problems) if problems else "**All links OK.**")
