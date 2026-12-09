# Build a pyRevit ribbon mockup extension (two layouts) with Tabler icons.
# usage: python3 build_mock.py <tabler outline svg dir> <out dir>
import io, os, re, sys, zipfile, shutil
import cairosvg

SVG, OUT = sys.argv[1], sys.argv[2]
COL = {"f": ("#185FA5", "#85B7EB"), "s": ("#3B6D11", "#97C459"), "r": ("#534AB7", "#AFA9EC")}

# (folder name, label, tooltip full name, icon, group)
B = {
 "Deploy to Folder": ("Deploy to Folder", "folder-up", "f"),
 "Deploy Models": ("Deploy Models", "cloud-upload", "f"),
 "Resume Job": ("Resume Job", "player-play", "f"),
 "Link Models": ("Link Models", "link", "f"),
 "Relink Active": ("Relink Active", "refresh", "f"),
 "Translation Copy": ("Translation Copy", "language", "f"),
 "Shared Parameters": ("Shared Params", "list-details", "s"),
 "Parameter Groups": ("Param Groups", "arrows-exchange", "s"),
 "Project Info": ("Project Info", "info-square", "s"),
 "SP File Editor": ("SP File Editor", "file-text", "s"),
 "View Templates": ("View Templates", "template", "s"),
 "Family Batch": ("Family Batch", "components", "s"),
 "Titleblocks": ("Titleblocks", "layout-board", "s"),
 "Linked Model Worksets": ("Link Worksets", "stack-2", "s"),
 "Upgrade Files": ("Upgrade Files", "arrow-big-up-lines", "s"),
 "Upgrade QA": ("Upgrade QA", "git-compare", "s"),
 "COBie Data": ("COBie Data", "database", "s"),
 "Standards Audit": ("Standards Audit", "clipboard-check", "r"),
 "Build Dashboard": ("Dashboard", "chart-bar", "r"),
 "Links and Coordinates": ("Links and Coords", "map-pin", "r"),
 "Warnings": ("Warnings", "alert-triangle", "r"),
 "Batch Export": ("Batch Export", "file-export", "r"),
}
GROUP_ICON = {"Deploy": ("cloud-upload", "f"), "Setup": ("adjustments", "s"), "Review": ("checklist", "r")}

def icon(folder, name, grp):
    src = io.open(os.path.join(SVG, name + ".svg"), encoding="utf-8").read()
    for fname, color in (("icon.png", COL[grp][0]), ("icon.dark.png", COL[grp][1])):
        svg = src.replace("currentColor", color).replace('stroke-width="2"', 'stroke-width="2.25"')
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=os.path.join(folder, fname),
                         output_width=96, output_height=96)

def yaml(folder, **kv):
    lines = []
    for k, v in kv.items():
        if isinstance(v, list):
            lines.append("{0}:".format(k)); lines += ['  - "{0}"'.format(x) for x in v]
        else:
            lines.append('{0}: "{1}"'.format(k, v.replace('"', "'")))
    io.open(os.path.join(folder, "bundle.yaml"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

SCRIPT = u'''# -*- coding: utf-8 -*-
"""Ribbon mockup button: does nothing but say which tool it stands for."""
from pyrevit import forms

forms.alert("Mockup only: {name}.\\n\\nThis button shows where the tool would sit. "
            "The working tool is still on its current tab.", title="Ribbon mockup")
'''

def button(parent, name, short_label=True):
    label, ic, grp = B[name]
    d = os.path.join(parent, name + ".pushbutton"); os.makedirs(d)
    io.open(os.path.join(d, "script.py.py"), "w", encoding="utf-8").write(SCRIPT.format(name=name))
    yaml(d, title=label if short_label else name, tooltip="{0} (mockup)".format(name))
    icon(d, ic, grp)

def stack(parent, sname, names):
    d = os.path.join(parent, sname + ".stack"); os.makedirs(d)
    for n in names: button(d, n)
    yaml(d, layout=names)
    return sname

root = os.path.join(OUT, "RibbonMockup.extension")
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(root)

# Option A: one tab, three panels, big + stacked buttons
A = os.path.join(root, "Mockup A.tab"); os.makedirs(A)
panels = {
 "Deploy": ("Deploy Models", [["Deploy to Folder", "Resume Job", "Translation Copy"], ["Link Models", "Relink Active"]]),
 "Setup": ("Shared Parameters", [["Parameter Groups", "Project Info", "SP File Editor"],
                                 ["COBie Data", "View Templates", "Linked Model Worksets"],
                                 ["Family Batch", "Titleblocks"],
                                 ["Upgrade Files", "Upgrade QA"]]),
 "Review": ("Standards Audit", [["Build Dashboard", "Links and Coordinates", "Warnings"], ["Batch Export"]]),
}
for pname, (big, stacks) in panels.items():
    p = os.path.join(A, pname + ".panel"); os.makedirs(p)
    button(p, big, short_label=False)
    layout = [big]
    for i, names in enumerate(stacks, 1):
        if len(names) == 1:
            button(p, names[0], short_label=False); layout.append(names[0])
        else:
            layout.append(stack(p, "{0}{1}".format(pname, i), names))
    yaml(p, layout=layout)
yaml(A, layout=["Deploy", "Setup", "Review"])

# Option B: one panel, three drop-downs
Bt = os.path.join(root, "Mockup B.tab"); os.makedirs(Bt)
p = os.path.join(Bt, "Firm Tools.panel"); os.makedirs(p)
groups = {
 "Deploy": ["Deploy Models", "Deploy to Folder", "Resume Job", "Link Models", "Relink Active", "Translation Copy"],
 "Setup": ["Shared Parameters", "Parameter Groups", "Project Info", "SP File Editor", "COBie Data", "View Templates",
           "Family Batch", "Titleblocks", "Linked Model Worksets", "Upgrade Files", "Upgrade QA"],
 "Review": ["Standards Audit", "Build Dashboard", "Links and Coordinates", "Warnings", "Batch Export"],
}
for g, names in groups.items():
    d = os.path.join(p, g + ".pulldown"); os.makedirs(d)
    for n in names: button(d, n, short_label=False)
    yaml(d, title=g, layout=names)
    icon(d, *GROUP_ICON[g])
yaml(p, layout=["Deploy", "Setup", "Review"])
yaml(Bt, layout=["Firm Tools"])

io.open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(u"""# Ribbon mockup

Two layout options as pyRevit tabs, for looking only. Every button just says which tool it
stands for; nothing touches a model. Icons: Tabler Icons (MIT), colored by group
(Deploy blue, Setup green, Review violet), with dark-theme versions.

- **Mockup A**: one tab, three panels (Deploy, Setup, Review); most-used tool large, the rest stacked.
  Chosen for the test period (D97) and built as the real `FirmToolsBeta.extension` tab (D99);
  remove this mockup's folder entry in pyRevit so its buttons don't sit next to the real ones.
- **Mockup B**: one panel, three drop-downs. The planned layout inside MBI Tools after testing (D97).

To see it: pyRevit tab > Settings > Custom Extension Directories > Add this `mockups\\ribbon`
folder (not the repo root) > Save Settings and Reload. To remove it, delete that entry and reload.
Rebuild with `python mockups/build_mock.py <tabler outline svg folder> mockups/ribbon`.
""")
print("built", sum(len(f) for _, _, f in os.walk(OUT)), "files")
