# Tool Guides: Plan

Status: proposal (2026-12-07). Nothing here is settled until it gets a DECISIONS entry.

## Goal
A detailed, step-by-step walkthrough for every button, published two ways:
- **Word**: one `.docx` per tool, built on the firm Word template.
- **OneNote**: one notebook, one section per tab, one page per tool.

The repo stays the source. Word and OneNote are published copies. Edits made in OneNote or
Word don't come back to the repo, so every change goes into the repo and gets published again.

## Order
1. Reorganize the tools (below). Guides show tab, panel, button names and icons, so the layout
   has to settle first or every screenshot has to be retaken.
2. Set up the guide framework (source files, build script, template).
3. Pilot one guide end to end (Word + OneNote), adjust the format.
4. Write the rest, in the order tools pass their TESTING.md checks.
5. Keep up: a guide changes in the same commit as its button.

---

## Part 1: Reorganization (proposal)

Done 2026-12-09: one extension `FirmToolsBeta.extension`, tab **Firm Tools Beta**, panels Deploy /
Setup / Review (D97, D99). The text below is the original proposal.

### What's wrong with the current layout (20 buttons, 3 tabs)
- **Forma Deploy** mixes cloud work with Upgrade Files (local files, nothing to do with Forma).
- **Model Audit** is described as "read-only", but it holds Batch Export (output, D82 provisional)
  and Links and Coordinates now pins links (D87).
- **SP File Editor** placement is provisional (D63); final layout is an open `[you]` task.
- Upgrade QA (D92) is built (Standards panel for now) and the COBie tools are coming; none has a final home yet.
- Code: `modelaudit/shared.py` and `modelsetup/shared.py` patch `sys.path` to reach the other
  extensions' libs. Moving a button between extensions means more of that.
- 7 buttons borrow another button's icon (Titleblocks, Project Info, Translation Copy,
  Links and Coordinates, Warnings, Batch Export, View Templates).
- HOWTO section 1 says Model Audit has 2 buttons and Model Setup 4 (now 5 and 8).

### Layout: settled in D97 (2026-12-09)
Test period: Mockup A (one tab, three panels below, large + stacked buttons). After testing,
in MBI Tools: Mockup B (one panel, three drop-downs). See `mockups/ribbon`. The table below is
the original proposal; D97 and the mockup are current (Create Models retired per D95;
Deploy to Folder and COBie Data added; the first panel is named Deploy, not Forma).

### Proposed layout: by what the user is trying to do
| Tab | Panel | Buttons |
|---|---|---|
| **Forma** (get models onto and around the cloud) | Deploy | Deploy Models, Deploy to Folder, Resume Job |
| | Links | Link Models, Relink Active |
| | Copies | Translation Copy |
| **Setup** (put standards into models and files) | Parameters | Shared Parameters, Parameter Groups, Project Info, SP File Editor |
| | Views | View Templates |
| | Families | Family Batch, Titleblocks |
| | Worksets | Linked Model Worksets |
| | Upgrade | Upgrade Files, Upgrade QA (D92) |
| **Review** (check, report, output) | Standards | Standards Audit, Build Dashboard |
| | Coordination | Links and Coordinates, Warnings |
| | Output | Batch Export |

COBie buttons go on Setup (write values) and Review (readiness audit) when they exist.

Tradeoffs:
- Upgrade Files + Upgrade QA Compare sit together on Setup because they're one workflow
  (upgrade, then compare), even though Compare only reads.
- Batch Export on Review is a compromise: a whole "Output" tab for one button is overkill.
- 2026-12-08 (Dalton): the firm already has an internal **MBI Tools** extension. These tools go to
  testers first and get adjusted before any of them join it. No "MBI" naming (Dalton,
  2026-12-08): panels are Deploy, Setup, Review (D97). Keep tabs/panels shaped so a
  finished panel can later move into MBI Tools whole.

### Code side (recommended): one extension, one lib
Merge the three into one extension (folder name TBD, no "MBI") with three `.tab` folders and one `lib/` holding
`formadeploy/`, `modelaudit/`, `modelsetup/` and a new `common/` (picker, opener, csvio,
HTML reports, revit_utils). Removes both `shared.py` files and settles the Catalog
"common lib" question. Use `git mv` so history follows the files.

Tradeoff: a big move that touches every button and the tests' import paths; every button has
to be load-tested in Revit afterward (D18 `script.py.py` name kept). The lighter option is to
keep three extensions and only move panels, which keeps the `shared.py` workarounds.

### Also part of the reorganization
- Button names: settle them now (they become guide titles and file names).
- Give the 7 buttons with borrowed icons their own icons (`tools/make_icons.py`).
- Fix HOWTO section 1 counts and section 2 table to the new layout.
- Remove the stale `.claude/worktrees/recursing-noyce-e546fe/` copy (still has Link Health).
- One DECISIONS entry that records the layout and replaces D63 and D82's placement notes.

---

## Part 2: Guide framework

### Source files in the repo
```
guides/
  _template/
    guide_template.md        section skeleton every guide follows
    MBI_template.dotx        the firm Word template (Dalton to add)
  <tool-slug>/
    guide.md                 the walkthrough
    shots.md                 shot list: which screenshot, which step, what to show
    img/01-ribbon.png ...    screenshots, named by step
  common/
    picking-models.md        the shared picker (open, folder, Forma, job file, linked), written once
    setup.md                 pyRevit install + custom extension folder
build/                        generated .docx and .html (git-ignored)
tools/build_guides.py         guide.md -> .docx (template styles) and -> OneNote-ready .html
```

### Sections every guide has: the MBI Procedure template (2026-12-10; replaces the KB template)
Cover page (Document Status, Revision History, Review and Approval); 1 Purpose (with use it when /
use something else when); 2 Scope (who, limits, before you start, where it is); 3 Definitions;
4 Procedure Steps (4.1 box-and-wire diagram and 4.2 step chart, both from one steps table;
4.3 What You Get, 4.4 Check the Result, 4.5 Problems and Fixes); 5 Supporting Documents.

### Earlier: KB Article or SOP template (2026-12-07, replaced)
- **Summary**: what the guide covers, who it's for
- **Overview**: what the tool does; use it when / use something else when
- **Content / Details**: Before you start, Where it is (generated), Steps (one screenshot per
  dialog), What you get, Check the result, Problems and fixes (real TESTING.md errors)
- **Related Articles / Supporting Documents**, **Definitions & Acronyms**, **Revision History**,
  **Lessons Learned**
- Header band: tool name, Created / Revised; a status line (Draft / tested in) under it

Decision numbers and code names stay out of user guides.

### Relationship to HOWTO.md
Guides become the detailed source; HOWTO.md keeps setup, "Which tool do I need?", workflows,
naming, multi-building and troubleshooting, and links to each guide instead of repeating the
steps. Avoids two copies drifting. (Lighter option: leave HOWTO as is and treat guides as a
longer copy, but then every change is made twice.)

### Status rule
A guide's status goes in its Revision History row. Read the tool's dated TESTING.md entries (the
runs), not the "Open checks" lists: unticked open checks are details still to confirm, not proof
the tool hasn't been run. Untested = "not yet tested in Revit".

### Building the Word documents
`tools/build_guides.py` (CPython, runs at home, not in Revit) reads `guide.md`, fills the firm
template's own styles (Heading 1/2, List Number, Caption, a Note/Warning style if the
template has one), inserts screenshots at a set width with captions, and writes
`build/<Tool Name> - Guide.docx`. Needs `python-docx`.

### Getting it into OneNote (options)
| Option | How | Tradeoff |
|---|---|---|
| A. Power Automate (recommended) | Build writes one `.html` per guide to a SharePoint folder; a flow uses the OneNote connector to create the page in the right section | Outside the current Claude stack; needs a flow and a notebook on SharePoint. Updating an existing page is limited, so a changed guide replaces its page |
| B. Manual import | Open the `.docx`, copy into the OneNote page (or Insert > File Printout) | No setup; manual on every update; printouts aren't searchable/editable |
| D. Claude in the browser | Claude opens the notebook in OneNote on the web (built-in browser, your sign-in), creates the section and page, and enters the guide | No IT or flow setup; slower, and screenshots have to be uploaded per page; needs the desktop app open |
| C. Graph API from a script | Script posts HTML pages to the notebook | Needs an Azure app registration from IT (like the APS app); most control |

**Tried 2026-12-07 (Deploy Models): D works** through Claude in Chrome (already signed in to MBI):
Claude copies the built `.html` to the clipboard from the OneNote tab and pastes it into the page.
Headings, bold, numbered steps, nested bullets and shaded-header tables come through. Screenshots
would need to be added in OneNote. Updating a guide = clear the page and paste the new build.

No OneNote connector exists for Claude here (checked 2026-12-07: the Microsoft 365 connector
covers SharePoint, OneDrive, Outlook and Teams only). Try D on the pilot; if it's too slow for
20 guides, set up A.

### Screenshots
Claude can't run Revit, so screenshots come from your Revit test runs. For each guide Claude writes
`shots.md` (numbered list: dialog, what should be on screen, file name). Dalton takes them
during the TESTING.md run of that tool and drops them in `img/`; the build fills them in.
Missing shots show as a visible placeholder so drafts can still be reviewed.

---

## Part 3: How Claude helps, per guide
1. Draft `guide.md` from the button's `script.py.py`, its lib modules, HOWTO section,
   DECISIONS entries and TESTING.md (the code is the truth for prompts, options and outputs).
2. Write `shots.md`.
3. After the work test: fold in TESTING.md results, real error messages, screenshots.
4. Build the `.docx` and `.html`; Dalton reviews.
5. Unit test: every `.pushbutton` folder has a `guides/<slug>/guide.md` (fails when a button
   is added without one), like the planned CATALOG test.

### Pilot
Deploy Models: the most-used, most steps, uses the shared picker and multi-building. If a
simpler first run is better, Shared Parameters.

### Rough order after the pilot
Forma: Deploy to Folder, Resume Job, Link Models, Relink Active, Translation Copy.
Setup: Shared Parameters, Linked Model Worksets, Parameter Groups, Project Info, SP File Editor,
View Templates, Family Batch, Titleblocks, Upgrade Files.
Review: Standards Audit + Build Dashboard (one guide or two), Links and Coordinates, Warnings,
Batch Export (two parts: in Revit, overnight).

## Open questions (Dalton)
- Where is the firm Word template? Add it as `guides/_template/MBI_template.dotx`.
- Which OneNote notebook (team SharePoint, personal)? Who reads it?
- Audience: everyone on projects, or BIM leads first? (Changes how much Revit basics to explain.)
- Reorganization: proposed layout as is, or changes? One extension, or keep three?
