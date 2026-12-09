# Tool guides

Detailed walkthroughs for every button, published to Word (firm template) and OneNote.
Plan: [GUIDES.PLAN.md](../GUIDES.PLAN.md). The files here are the source; Word and OneNote
are published copies, so edits go here and get rebuilt.

- `<slug>/guide.md`: the walkthrough (front matter: `button`, `status`, `tested_in`, `updated`)
- `<slug>/shots.md`: screenshots to take during the Revit test run; `<slug>/img/`: the screenshots
- `common/`: sections shared by several guides, pulled in with `{{common:<name>}}`
- `_template/`: `guide_template.md`, `shots_template.md`, and the firm Word template
  (`KB Article or SOP_V2.docx`). Guides use the template's sections; the build fills its header
  (tool name, Created/Revised from `created`/`updated`) and copies its formatting
- `build/`: generated `.docx` and `.html` (git-ignored)

Commands (CPython 3 with `python-docx`):
```
python tools/build_guides.py --check                 buttons without a guide
python tools/build_guides.py --new "Deploy Models"   start a guide
python tools/build_guides.py                         build all guides
python tools/build_guides.py deploy-models           build one
```
The "Where it is" section comes from the button's folder, so a moved button only needs a rebuild.
A guide stays **Draft** until its tool has a passing TESTING.md entry.
