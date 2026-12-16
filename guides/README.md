# Tool guides

Detailed walkthroughs for every button, published to Word (firm template) and OneNote.
Plan: [GUIDES.PLAN.md](../GUIDES.PLAN.md). The files here are the source; Word and OneNote
are published copies, so edits go here and get rebuilt.

- `<slug>/guide.md`: the walkthrough (front matter: `button`, `status`, `tested_in`, `updated`)
- `<slug>/shots.md`: screenshots to take during the Revit test run; `<slug>/img/`: the screenshots
- `common/`: sections shared by several guides, pulled in with `{{common:<name>}}`
- `_template/`: `guide_template.md`, `shots_template.md`, and the firm Word template
  (`MBI Procedure Template.docx`). Guides use its sections (Purpose, Scope, Definitions, Procedure
  Steps, Supporting Documents); the build fills its cover page from the front matter (`title`,
  `updated`, `status`, `department`, `owner`) and the guide's Revision History table, and copies its
  formatting. The Procedure Steps table (Step, Activity, Responsible, Description, Supporting
  Documents) becomes the box-and-wire diagram and the step chart; in a cell `<br>` starts a new
  line and `<br>- ` a bullet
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
