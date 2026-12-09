# How to use Model Audit

Model Audit checks the standards in a set of Revit models or templates and shows how they
compare: line styles, object styles, text and dimension types, view templates, view filters,
families, materials, project parameters and schedules.

It only reads models. It never saves or syncs anything.

> **Status:** still being tested at work. Anything not yet confirmed in Revit is listed under
> "Open checks (Model Audit)" in [TESTING.md](../TESTING.md).

---

## 1. One-time setup

1. Install pyRevit if you don't have it.
2. Get the repo onto your PC (clone it with GitHub Desktop, or `git clone`).
3. In Revit: **pyRevit** tab → **Settings** → **Custom Extension Directories** → **Add folder**
   → pick the folder that holds `FirmToolsBeta.extension` → **Save Settings and Reload**.
   The Model Audit buttons are on the **Firm Tools Beta** tab, **Review** panel.
4. A **Model Audit** tab appears with **Build Dashboard**, **Links and Coordinates**,
   **Standards Audit** and **Warnings** on the Standards panel, and **Batch Export** on the
   Export panel.

Model Audit uses the Deploy tools' code (same extension) for cloud models.

**Getting updates:** pull the repo (GitHub Desktop → Fetch → Pull, or `git pull`), then
**pyRevit → Reload**.

---

## 2. Audit some models (Standards Audit)

Close the models you want to audit first, or leave them open: either works. A model that's
already open is read as it is and left open.

### Step 1: choose where the models are

Click **Standards Audit**. You'll be asked where the models are:

| Choose | When | What you do next |
|---|---|---|
| **This open model only** | A quick check of the model or template you have open | Nothing: skips straight to Step 3. The model is read as it is now (unsaved changes included) and stays open. It must be saved at least once, and can't be a family. |
| **Local folder** | Templates or models on your PC or a network drive | Pick the folder, then tick: *Include subfolders*, *Include models (.rvt)*, *Include templates (.rte)*. |
| **Forma Deploy job file** | A project that was set up with Forma Deploy | Pick the timestamped `.json` file from Downloads (the picker opens there by default; you can browse elsewhere). Every model that job put on Forma is listed. |
| **Models linked in the open model** | Any cloud or local project | Open a model that links the others first (usually ARCH or the coordination model). You'll be asked whether to include the open model itself. |
| **Forma folder link** | Any Forma folder | Paste the folder's address bar from Forma Docs. **Needs the APS app from IT.** Until that's set up, the option says so and stops; use one of the other three. |

Revit's own backup files (`Model.0001.rvt`) and `_backup` folders are skipped automatically.

### Step 2: tick the models

A list of everything found appears, all ticked. Untick any you don't want, then click
**Audit these**. (Skipped for *This open model only*.)

### Step 3: choose where the results go

Pick a folder for the results. Next time you'll be offered the same folder again.
Each run makes a new folder inside it named `ModelAudit_<date>_<time>`, so old results are
never overwritten.

### Step 4: confirm and wait

Click **Yes** to start. A progress bar shows which model is being read; **Cancel** stops after the
current model. Each model is:

- opened (workshared models are opened **detached**, so the central model is never touched),
- read,
- closed without saving.

Pop-up messages that appear while a model opens are closed automatically and noted in the log.

When it finishes, the pyRevit window shows how many models were audited and how many failed,
and the **dashboard opens in your browser**.

---

## 3. Read the dashboard

The dashboard is one file, `dashboard.html`, in the run folder. Double-click it to open it
again later, or email it: it has everything inside it.

**At the top**
- **Inventory**: which list to look at (e.g. *Line Styles*, *View Templates*).
- **Baseline**: the model everything else is compared against, usually your firm template.
  It starts on the first template (`.rte`) in the dashboard, or on **None** if there isn't
  one. **None** compares the models with each other: a setting counts as different when it
  isn't the most common value among the models that have the record (a tie counts as
  different for every model in it).
- **Find an item**: search names and settings.
- **Building / Discipline**: show only one building's models, one discipline's, or both
  (e.g. Building C, or MECH across every building). Read from the model names
  (`PN######_NAME[_BUILDING]_YEAR_DISC`). A building is recognised when a project's models
  share a name and differ by the part before the year (`RIVERSIDE_A`, `RIVERSIDE_B`).
  Only shown when there's more than one building or discipline to pick from.
- **Models in comparison**: tick or untick models. The baseline, if any, is always included.
  Hover a model to see its building and discipline, whether it's local or cloud, and which
  run it came from.
- **Export findings** (top right): shows a report on the baseline and the ticked models,
  to download or copy. See [Export findings](#export-findings) below.
- **Export results** (top right): choose one inventory to download every record and exported
  setting for the ticked models as a CSV. This includes matching records and records beyond
  the on-screen 250-row limit; search and *Differences only* do not filter the file.

**The middle panels**
- **Inventory size**: how many records each list has. Click a bar to open that list.
- **Count comparison**: the same counts per model, side by side. Click a row to open that list.

**Record comparison (the bottom table)**
Each row is one record (e.g. one line style), matched across models by its name. Its status is:

| With a baseline | Without one | Meaning |
|---|---|---|
| Matches baseline | Same in all models | In every model, with the same settings |
| Differs from baseline | Settings differ | In every model, but at least one setting is different |
| Missing in model | Not in every model | At least one model doesn't have it (with a baseline: the baseline does) |
| Not in baseline | | Some models have it; the baseline doesn't |

- Click **Show fields** on a row to see every setting side by side. Green = same as the
  baseline (or the most common value), amber = different, *Not in model* = missing.
  The "(n differing)" count only counts models that have the record.
- Tick **Differences only** to hide everything that matches.
- `(x2)` after a value means that record appears twice in that model.
- Only the first 250 rows are shown; use search or *Differences only* to narrow it down.

**Things to know**
- Names are matched exactly, including capitals: "Dash dot" and "Dash Dot" are two different
  records. That's deliberate, because it's an inconsistency worth fixing.
- Records with a blank name (or blank type name) can't be matched, so they're listed as
  **Unidentified record**.
- If two models have the same name (e.g. a local copy and the cloud model), they're shown as
  `Name [Local]` and `Name [Cloud]`.

### Export findings

Click **Export findings** (top right of the dashboard). A panel opens with the report:

- **Download .md** saves `model_audit_findings_<date>_<time>.md`, usually to your
  Downloads folder.
- **Copy all** copies the text. Use it when nothing downloads: dashboards opened from a
  Teams, OneDrive or Outlook preview often can't download. Paste it into Copilot, or into
  Notepad and save it as `.md`. Better still, save the HTML to your PC and open it from
  there (double-click it, so it opens in Edge or Chrome).
- If the report can't be written, an error message appears instead. Copy its text into
  [TESTING.md](../TESTING.md).

It covers the baseline (or none) and the models ticked right now, so pick a building or
discipline first to report on just that. The search box and *Differences only* don't
change it. It's a Markdown text file: open it in any text editor, or give it to Copilot to
review (see the prompt below). Ask IT first if you're not sure model data may go to Copilot.

What's in it, top to bottom:

| Section | What it shows, per inventory (one row per CSV) |
|---|---|
| 1. Overview by inventory | **Records**: distinct records across the models. **In every model**, split into *same settings* and *settings differ*. **In some models**: 2 or more, not all. **In one model only**. The last three add up to Records. |
| 2. Across disciplines | **In every discipline**: at least one model of each discipline has it (and how many of those have *settings differ*). **In some disciplines**: more than one, not all. **ARCH only**, **MECH only**...: no other discipline's models have it. **Not in any discipline's models**: only in models with no discipline in the name (e.g. the template). |
| 3. Across buildings | The same, by building (A only, B only...). |
| 4. Against the baseline | Counts of Matches / Differs / Missing in model / Not in baseline. Only when there's a baseline. |
| 5. Models in this report | Each model's short label (`C/MECH`, `Baseline`) and full name. |
| 6. Clean-up candidates | Records whose **names** suggest a clean-up (below). Check each in the model first. |
| 7. Details by inventory | Every record that isn't the same everywhere: status, which models have it, and each differing setting with its values and which models have each value. No per-inventory record limit. |

Sections 2 and 3 need at least two disciplines (buildings) among the ticked models; models
without one in their name are left out of those counts.

Clean-up checks (section 6). Names are only compared with records of the same kind, e.g.
types of the same family:

| Check | Flags |
|---|---|
| Same settings, different name | In one model, records of the same kind that draw the same: e.g. `A-Detail-Fine = <Thin Lines>` (both black, weight 1, solid). Compared: line styles (colour, weight, pattern), line patterns (segments), fill patterns (target, solid-fill flag, grid count and geometry: angles, origins, offsets, shifts, solid-line flags and segments), text and dimension types and materials (every exported setting), view filters (categories and rules), project parameters (same shared GUID). Not checked: view templates, object styles, families, schedules, because the audit doesn't export enough of their settings to tell. Revit's own `<...>` line styles are listed for context but never on their own. One row per set of names, with the models that have that set. |
| Same name, different capitals or spaces | `A-Dash Dot` next to `A-Dash dot`. The spelling in fewer models is listed. |
| Copy | `Copy of ...`, `... Copy` |
| Numbered duplicate | Another record's name plus a number: `Diagonal up 2` when `Diagonal up` exists |
| Default or placeholder name | Names Revit makes up: `Line Style 1`, `New Material` |
| Imported | `Imported`, `.dwg` or `ACAD` in the name |
| In-place family | A family modelled in place |
| More than once in one model | The same record appears twice or more in one model |

**A prompt for Copilot** (attach the .md file):

> This is a Revit standards audit of our models. Using sections 1 to 3, summarise where the
> models agree and where they don't, by discipline and by building. Then list the clean-up
> work in priority order: things that affect printed drawings first (line styles, object
> styles, text and dimension types, view templates), then duplicates and junk names from
> section 6. For each item say which models to change and what to change it to. Don't
> suggest deleting anything that section 7 shows is in most models.

There's a sample in `examples/model_audit_4_buildings/` (`findings_vs_template.md` and
`findings_no_baseline.md`).

### Export results

Click **Export results**, choose one inventory (for example, *Line Styles*), then click
**Download .csv**. The file contains every record in that inventory for the models currently
selected, including all exported settings and duplicate counts. It is not limited to records
that differ, the current search, or the first 250 rows shown in the dashboard. Each duplicate
occurrence is included as its own CSV row, with its occurrence number and total count. Choose a
single inventory per file to keep exports manageable.

---

## 4. Compare different runs (Build Dashboard)

Use this to compare things that weren't audited together, for example your templates (one run)
against a project's cloud models (another run), or this month against last month.

1. Click **Build Dashboard**.
2. Pick either one run folder, or the folder that holds several runs.
3. If there are several runs, tick the ones to include (the newest is ticked for you).
4. The dashboard is built and opens in your browser.
   - One run: saved as `dashboard.html` in that run folder.
   - Several runs: saved as `dashboard_<date>_<time>.html` in the folder you picked.

It also works with the folders made by the old Dynamo "File review" script.

---

## 5. What's in a run folder

| File | What it is |
|---|---|
| `dashboard.html` | The dashboard |
| `run_manifest.csv` | One row per model: SUCCESS or FAILED, how many records of each kind, and the error if it failed |
| `document_info.csv` | One row per model: name, path, Revit version, local or cloud |
| `line_styles.csv`, `view_templates.csv`, ... | One file per list, every model's records together. Open them in Excel. |
| `errors.log` | Full details of any model that failed |
| `audit_log.txt` | Everything that happened during the run |

---

## 6. If something goes wrong

| What you see | What to do |
|---|---|
| "Needs the APS app from IT" / "Couldn't list the models in that folder" | The Forma folder link option can't work until IT adds the APS app. Use the job file or linked-models option instead. |
| "...has no linked models that can be opened" | The pyRevit window lists each link and why it was skipped (e.g. *file not found*). Make sure the links are loaded (Manage Links → Reload), then try again. |
| A model shows FAILED in `run_manifest.csv` | Look it up in `errors.log`. The other models still ran. |
| The run seems stuck on one model | Large or older-version models can take several minutes to open (older versions are upgraded in memory, never saved). |
| Building the dashboard is slow | Normal for many models: pyRevit's Python is slow at writing large files. |
| A red pyRevit error window | Copy the whole error text into a new entry in [TESTING.md](../TESTING.md) (there's a template at the bottom), push it, and it'll be fixed from there. |

---

## 7. Settings

In `FirmToolsBeta.extension/lib/modelaudit/config.py`:

| Setting | Default | What it does |
|---|---|---|
| `CLOSE_WORKSETS` | `True` | Opens models with user worksets closed: faster, and links on those worksets don't load. Set to `False` if the counts look lower than expected. |
| `DISMISS_DIALOGS` | `True` | Closes pop-ups automatically while models open. |
| `LINK_CHECK_CLOSE_WORKSETS` | `True` | Links and Coordinates opens models with user worksets closed, so links don't load. Set to `False` if it says "no copies" for links that are placed. |
| `WARNINGS_CLOSE_WORKSETS` | `True` | Warnings opens models with user worksets closed. Set to `False` if the counts are lower than Manage > Warnings shows. |
| `EXPORT_CLOSE_WORKSETS` | `False` | Batch Export opens models with every workset open, so everything prints. |
| `EXPORT_JOBS_FOLDER` | `""` | Where scheduled Batch Export jobs are kept. Empty = `%LOCALAPPDATA%\FirmScripts\Batch Export jobs`. |
| `LINK_ATTACHMENT` | `"Overlay"` | The standard link type; links of the other type are reported. `""` turns that check off. |

The Forma region and the APS credentials file come from Forma Deploy's
`FirmToolsBeta.extension/lib/formadeploy/config.py`.

---

## 8. Check links and coordinates (Links and Coordinates)

1. Click **Links and Coordinates** and pick the models, the same way as Standards Audit.
   Pick all of a project's models together if you can: a link's placement can only be checked
   when the linked model is in the same run (or loaded in the open model).
2. Pick the **reference** model. Every model's shared coordinates (true north, where its
   internal origin sits, elevation) are compared with it. The ARCH model is suggested.
3. Pick where results go and confirm. Each model is opened detached, read and closed without
   saving.
4. **Open model only:** if any link copies aren't pinned, they're listed and you're asked
   **Pin them now?** Yes pins them; copies owned by someone else are left (the owner is named).
   The model isn't saved: save or sync to keep the pins. Other models can't be pinned here
   (they're opened detached); their unpinned links are listed as *Not changed*.

The pyRevit window shows the coordinates of every model and the findings; the
`LinkCheck_<date>_<time>` folder opens with:

| File | What it is |
|---|---|
| `link_findings.csv` | One row per finding: Problem or Check, model, link, what it means, element id |
| `links.csv` | Every link in every model and each placed copy: where it points, status, Overlay/Attachment, pinned, workset and the standard one, placement, file version |
| `coordinates.csv` | Every model: site name, internal origin in shared coordinates, true north, project base point, survey point |
| `link_pinning.csv` | Every link copy that wasn't pinned: Pinned (this run), Not pinned (and why), or Not changed (and why) |
| `links_and_coordinates.html` | Summary, shared coordinates, findings, pinning, every link placement, and model failures; filter findings and links by model and findings by level |
| `errors.log`, `link_check_log.txt` | Models that couldn't be read; everything that happened |

The HTML report opens automatically when the run finishes.

**What's checked**

| Finding | Level | Fix with |
|---|---|---|
| Link not found / broken, or the file isn't there | Problem | Manage Links, **Relink Active** |
| Cloud model linking a local or network file | Problem | **Relink Active** |
| Shared model linking a file on someone's C: drive | Problem | Manage Links |
| Two copies of a link at the same spot | Problem | Delete the extra (element id given) |
| Cloud worksharing isn't really set up (open model only; detached copies can't show it) | Problem | Collaborate > Collaborate in Cloud, or redeploy with **Resume Job** |
| Unloaded for everyone | Check | Reload or remove |
| Attachment instead of Overlay | Check | Manage Links → Reference Type |
| Link saved in an older Revit (local links) | Check | **Upgrade Files** |
| In the model but no copy placed | Check | Place it or remove it |
| Not pinned | Check | Run on the open model and answer Yes to pin, or pin it by hand |
| Not on its standard `Link_...` workset (workshared models) | Check | **Linked Model Worksets** |
| Not placed by shared coordinates | Check | Only a problem if it wasn't on purpose |
| True north, origin or elevation differs from the reference | Problem | Every model shares the reference's coordinates: the model or its coordinates moved. Acquire or publish coordinates from the reference |

Lengths are in feet. Nested links are listed but not checked (they're checked in the model
that links them directly).

---

## 9. See warnings by type (Warnings)

1. Click **Warnings** and pick the models. Use **This open model only** while you're fixing
   them; use a folder, job file or linked models to compare a whole project.
2. Pick where results go (for several models, confirm).

The run creates a self-contained `warnings.html` report and opens it automatically.
Use the Model and Warning type filters in the Every warning section to narrow the detail
list. Clear filters returns the complete list.

The pyRevit window lists the warning types, most common first, with a count, how many models
have it, and what to do. Common types get a short name and advice (duplicate instances, walls
or floors overlapping, room separation lines over walls, slightly off axis, rooms not enclosed,
duplicate Mark/Number values, tags outside their room, joined elements that don't touch...);
others show Revit's own text.

For the open model, choose a warning type from the popup, then see every instance for that type
in a multi-select list labeled by category/name and Element ID. Tick individual instances or
use the list's existing select controls, then click **Select and zoom**. The popup returns to
the type list so you can address the next type.

| File | What it is |
|---|---|
| `warning_types.csv` | One row per warning type: name, Revit's text, what to do, total, how many models, then a count column per model |
| `warning_models.csv` | One row per model: number of warnings and types, the most common three |
| `warnings.csv` | Every warning: model, type, text, element ids (and the other elements involved) |

Nothing is fixed automatically yet; fixes for the safe types are planned (see TASKS.md).

---

## 10. Export many models (Batch Export)

On the **Export** panel. It runs in your Revit, model after model; leave Revit alone until it's
done. Nothing is saved in the models.

1. **Set up an export** (or **Load saved export settings** to repeat one):
   - **Formats**: PDF and DWG export sheets; IFC and NWC export the whole model.
   - **Sheets**: a sheet set from the open model's list (each model needs a set with the same
     name; a model without it is reported) or every sheet. Placeholder sheets are skipped.
   - **File names**: e.g. `{Project Number}_{Sheet Number} - {Sheet Name}`. Any sheet parameter
     or Project Information parameter in braces, plus `{Model}` and `{Date}`. Characters Windows
     doesn't allow become `-`; two sheets with the same name get ` (2)`. A parameter with no value
     is left out and noted in the log.
   - **PDF**: one per sheet, or one combined PDF per model.
   - **DWG**: one of the open model's DWG export setups, or Revit's default.
   - **Output folder**, and a folder per model or not.
   - Save the settings (`.json`) to use them again.
2. Pick the models (same choices as Standards Audit) and confirm.

Models open detached with **all worksets open** (`EXPORT_CLOSE_WORKSETS`), so links and
everything on the sheets load; this is slower than the audits. IFC and NWC files are named after
the model. NWC needs the Navisworks exporter installed on the PC.

`batch_export_report.csv` in the output folder lists every file exported and anything that
failed, with the reason. The pyRevit window shows only the problems.

### Overnight (scheduled) exports

After picking the models, **When?** offers **Export now, in this Revit** or **Schedule it**.
Scheduling asks for a name, **Once** / **Every night** / **Every week** (and the day) and a start
time (24-hour). It then:
- makes a job folder in `%LOCALAPPDATA%\FirmScripts\Batch Export jobs\<name>` (or
  `EXPORT_JOBS_FOLDER`): `job.json` (the settings and the models), `run_export.py` (what Revit
  runs), `run_export.bat` (what Windows runs) and `task.xml`;
- makes a Windows Task Scheduler task, **Firm Scripts - Batch Export - <name>**, under your login.

At the start time the task runs `pyrevit run run_export.py --revit=<your Revit version>`: a new
Revit starts with no model, opens each model exactly as **Export now** would, exports, and
closes. Results go to the output folder as usual; the job folder gets `last_run.json` (the
summary), `last_run_log.txt` and `last_run_cli.txt` (pyRevit's own output; look here if Revit
never started).

What it needs:
- The PC on, and you signed in to Windows (a locked screen is fine). The task wakes the PC from
  sleep but doesn't run late if the PC was off.
- For Forma models, Revit signed in to your Autodesk account (it uses your saved sign-in).
- The models' saved files: unsaved or unsynced changes aren't exported.
- One Revit license: a second Revit runs alongside yours if you leave Revit open.

**Scheduled exports** (the third choice when the button starts) lists this PC's jobs with their
schedule, next run and last result. Pick one to **run it now** (good for a first check), **open
its folder**, or **remove it** (the task and the folder; exported files stay). To change a job,
set it up again with the same name; it's replaced.

## 11. Check a Revit upgrade (Upgrade QA)

1. Before the upgrade: **Upgrade QA** → **Audit models** → pick the models → pick where runs go.
2. Upgrade the files (e.g. **Upgrade Files** on the Setup panel).
3. **Upgrade QA** → **Audit models** on the upgraded files, same run location. Say **Yes** to
   compare with an earlier run and pick the "before" run. (Or later: **Compare two audit runs**.)
4. `upgrade_qa.html` opens. Start with Level = Problem.

| Area | Problem | Check |
|---|---|---|
| Family instances, Dimensions, Tags, Text notes | Missing, moved (over 0.001 ft / 0.001°), changed type/view/text/value/host... | New |
| Counts | Fewer elements in a category | More elements |
| Sheets, Viewports, Schedules | Missing, renamed, viewport moved, schedule cells differ | New |
| Rooms and areas | Missing, number or name changed | Area, perimeter or volume changed (new room calculation) |
| Links, Coordinates | Link missing, path/attachment changed, copy moved, origin/base point/survey/true north moved | Link added, now loaded |
| Warnings | | New warning type, more of a type |
| Run | Worksets were closed, a section couldn't be read | Model not paired |

Models are opened with all worksets open, so a run takes longer than Standards Audit.
