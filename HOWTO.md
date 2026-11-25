# How to use the firm's Revit tools

One guide for every button in this repo. Three pyRevit tabs:

- **Forma Deploy**: set up a project's Revit models on Forma (create, link, upload, relink, check),
  and upgrade local templates/models to a newer Revit version.
- **Model Audit**: compare the standards in models and templates (read-only).
- **Model Setup**: put firm standards into models, including shared parameters and linked-model
  worksets, and move existing shared parameters between Properties groups.

> **Status:** these tools are still being tested at work. If something doesn't behave as
> described here, note it in [TESTING.md](TESTING.md) with the exact error text.

---

## 1. Setup (once per computer)

1. Install **pyRevit**.
2. Get this repo onto your computer (clone it, or download the ZIP from GitHub and unzip it).
3. In Revit: **pyRevit tab → Settings → Custom Extension Directories → Add**, pick the repo
   folder (the one that contains `FormaDeploy.extension`, `ModelAudit.extension` and
   `ModelSetup.extension`), then
   **Save Settings and Reload**.
4. You should now see a **Forma Deploy** tab (7 buttons), a **Model Audit** tab (2 buttons)
   and a **Model Setup** tab (3 buttons).

Optional, for "Project ID + folder path" and ACC folder options in Link Models / Model Audit:
an APS app added to the ACC account (**Account Admin → Custom Integrations**) and a file at
`%APPDATA%\FormaDeploy\aps_credentials.json`:
```json
{"client_id": "...", "client_secret": "..."}
```
Never put this file in the repo. Without it, use **Paste Forma folder link**, which needs no setup.
That no-credentials option is for choosing an existing deployment folder; listing models directly
from an ACC folder in **Link Models** or **Model Audit** needs the APS app.

To get updates later: pull the repo (or download it again), then **pyRevit → Reload**.

---

## 2. Which tool do I need?

| I want to... | Use |
|---|---|
| Start a new project from our discipline templates | **Create Models**, then **Deploy Models** |
| Move an existing set of local models to Forma | **Deploy Models** |
| Link models that were never linked to each other | **Link Models** |
| Finish a Deploy run that stopped or had errors | **Resume Job** |
| Repoint the links in the model I have open to their Forma copies | **Relink Active** |
| Check a model is really workshared in the cloud and has no local links left | **Link Health** |
| Upgrade our templates or standard models to a newer Revit version | **Upgrade Files** |
| Compare standards (line styles, filters, templates...) across models/templates | **Standards Audit**, **Build Dashboard** |
| Add shared parameters to a model, our templates, or a project's Forma models | **Shared Parameters** |
| Move existing shared parameters to a different Properties group | **Parameter Groups** |
| Create link worksets and organize existing linked model instances | **Linked Model Worksets** |

---

## 3. Common workflows

### A. New project from templates
1. Create the project's folders in Forma/ACC (one per building if it has several).
2. **Create Models**: pick the templates folder, tick the disciplines this project needs,
   enter the project number and name. New workshared models are saved to a folder you pick
   and linked to each other.
3. **Deploy Models** on that folder: they're uploaded to Forma with their final names. The
   source links are removed from the detached upload copies, then the selected cloud models
   are linked within each building.
4. **Link Health** on one or two of the cloud models to confirm.

### B. Existing local project to Forma
1. Create the Forma folder(s) in ACC and keep the page open: you'll paste the address.
2. Close the models in Revit.
3. **Deploy Models** on the folder of local models.
4. If it reports errors, fix the cause and run **Resume Job** (it skips what's already done).
5. **Link Health** to confirm.

### C. Multi-building project
Same as A or B. When Deploy asks **"Is this a multi-building project?"**, say **Yes**, enter
the building names, tick each building's models, and paste each building's Forma folder link.
See [Multi-building](#multi-building) below.

### D. Standards check
**Standards Audit** on the templates, then on a project's models. Then **Build Dashboard**
and tick both runs to see them side by side.

---

## 4. Forma Deploy tab

### Deploy Models
Uploads local models to Forma as workshared cloud models with new names, then relinks them.

**Before you start:** close the models; create the Forma folder(s) in ACC; know the new
project number and name. Enter the project name at the start; it is used in the model names
and to label unique timestamped job and log files in your Downloads folder. Run it in the
Revit version the project will use: that version becomes the year in the names, and older
models are upgraded.

For workshared source models, Deploy opens a detached copy with all user worksets closed while
upgrading and uploading it. It then opens all worksets in each cloud model to relink: Revit
requires the workset containing each link type to be open. The final sync relinquishes ownership.

1. **Pick the folder** of local models. Subfolders one level down are included (handy for
   one subfolder per building). Folders starting with `_`, or named backup/archive, are skipped.
2. **Tick the models to deploy.** Untick disciplines the project doesn't need. In addition
   to standard `PN..._YEAR_DISC` names, source files named like
   `MBI Project Template-2023-A.rvt`, `...-2023-MP.rvt`, `...-2024-G.rvt`, and
   `...-2023-ET.rvt` are recognized.
   For these non-standard names, links are matched by exact source path.
   For an ET source, choose one combined ET model or separate ELECT and TELE models. For an MP
   source, choose combined MP, MECH only, PLUM only, or both separate MECH and PLUM models.
   Links to a source split into two outputs may be ambiguous and are called out in the preview;
   verify those links before relying on them.
3. **Linked models outside the folder** (only if there are any): tick the ones to deploy too.
   Unticked ones will not be linked in the cloud copy.
4. **Project number** (6 digits, or enter `######` if there is no project number).
5. **Name ending:** full code (`..._2025_ARCH`) or one letter (`..._2025_A`).
6. **Multi-building?** Yes or No (see [Multi-building](#multi-building)).
7. **Forma folder:** choose **Paste Forma folder link**, open the folder in Forma Docs and
   paste the whole address bar. (Or **Project ID + folder path** if the APS app is set up.)
8. **Check the preview** in the output window: current name → new cloud name, building,
   links, warnings. Anything marked **Blocked** must be fixed first; nothing has been uploaded.
9. **Confirm.** Don't use Revit until it finishes. Every model is uploaded first. Before saving
   each detached source as a cloud model, Deploy removes all existing Revit links without opening
   their models. It then adds links between the selected models in the same building.
10. **Result table** at the end. On errors, fix the cause and use **Resume Job**.

Deploy rebuilds links between all selected models in each building; you do **not** need to
preload local models into templates. The preview shows how many source links will be removed
and how many same-building links will be added. Cross-building links and links to unticked,
missing, or outside-job models are not preserved. When there is more than one model in a building,
choose how new links are placed: **Origin to origin** or **Shared coordinates**. New links are
Overlay and go on the preferred `Link_...` workset; Deploy creates missing worksets.
Cloud copies retain only the standard `Link_...` worksets needed for other selected models in
that building; the source files and templates keep their existing worksets. A combined MP link
uses `Link_Mechanical`.

The timestamped deployment job `.json` and log `.txt` are saved in Downloads, not in the source
models folder. The job file stores the log path so **Resume Job** and job-file **Link Models**
continue the same log. Their file pickers open in Downloads by default; you can browse to older
jobs elsewhere.

After each upload the tool checks the model is properly workshared in the cloud. If it can't
be fixed automatically, the model is marked **needs attention** and isn't relinked.

### Resume Job
Continues a Deploy run that stopped or had errors.
1. Pick the timestamped deployment job `.json` in Downloads. The picker opens there by default;
   you can browse to an older job in another folder.
2. Read the current state in the output window.
3. If some models are flagged **needs attention** and you've fixed them, say Yes to retry them.
4. It uploads what isn't uploaded yet, then adds any missing same-building links. Completed
   models are skipped. Older job files created before this link behavior retain their original
   relink behavior.

Deploy writes the job file only after you confirm the preview. If it stopped at the preview,
run Deploy Models again. Each confirmed run gets new files and no longer blocks another run
from the same source folder.

### Create Models
Makes workshared models from the team's discipline templates (`.rte`). Templates are only
the starting point; they're never deployed or linked themselves.
1. Pick the templates folder and tick the disciplines this project needs.
2. If a template's discipline can't be read from its file name (e.g. `Firm Mechanical 2025.rte`
   → MECH), pick it from the list.
   For an `MP` template, choose combined MP, MECH only, PLUM only, or separate `_MECH` and
   `_PLUM` models made from that same template. For an `ET` template, choose one combined ET
   model or separate ELECT and TELE models. Combined models represent both disciplines and
   can't be selected alongside either separate discipline for the same building.
3. Project number, project name, and the name ending (full code or one letter).
4. Pick the folder to save the new models in. Existing files are never overwritten.
5. Check the preview (template → new model → worksets), pick how links are placed
   (origin to origin, or shared coordinates), confirm.
6. Each model gets `Shared Levels and Grids`, its own discipline (e.g. `MECH`, the default
   workset), and the preferred link worksets for the other disciplines:
   `Link_Architecture`, `Link_Electrical`, `Link_Fire`, `Link_General`, `Link_Interiors`,
   `Link_Mechanical`, `Link_Plumbing`, `Link_Structural`, and `Link_Telecom`. The workset for
   the model's own discipline is omitted. Links go on the matching workset.
7. Next: **Deploy Models** on that output folder.

### Link Models
Links models that were never linked to each other: every model gets an Overlay link to
every other model it doesn't link yet. Deploy now adds missing same-building links automatically;
use this button for local model sets or when you want to link models separately.
1. Choose **Cloud models from a job file** (after Deploy; the picker opens in Downloads),
   **Cloud models from an ACC folder**, or **Local models in a folder**.
   For an ACC folder, paste its Forma Docs address bar and choose whether to include subfolders.
   The APS app credentials are required; a standalone log is saved in Downloads, so no Deploy
   job file or project log is needed. Existing links are checked as each model opens and skipped.
   For local models, choose whether to include immediate subfolders. Local files are opened
   and saved in place.
2. Pick placement: **Origin to origin** (models from the same template) or **Shared
   coordinates** (only if they already share coordinates).
3. Check the preview and confirm. ACC-folder previews show potential links; existing links are
   checked in Revit and skipped when each model opens.
4. Each model is opened, linked, synced or saved, and closed. In workshared models each link
   goes on its preferred discipline workset (created if missing).

Close the models first. Existing links are never duplicated.

### Upgrade Files
Upgrades local Revit project templates (`.rte`), models (`.rvt`), families (`.rfa`), and family
templates (`.rft`) to the Revit version you run it in. Local files only: nothing goes to the
cloud. Each file is opened and saved as a **new file** in an output folder; the originals are
never changed.

**Run it in the Revit version you want** (e.g. Revit 2026 to make 2026 files).
1. Pick the batch folder to upgrade, tick the file types (templates, models, and/or families),
   and choose whether to scan its subfolders. Backup/archive folders are skipped; folders such
   as `_MBI` are included.
2. Choose whether to recreate the selected batch folder's source path under the output folder.
   If Yes, pick a structure root that contains the batch folder. For example, select
   `...\Imperial\_MBI\Annotations\Architectural` as the batch folder and `...\Imperial` as the
   structure root; upgraded files go under `output\_MBI\Annotations\Architectural`. Empty folders
   in the selected batch tree are recreated too. Choose No to place files directly under the
   output folder, keeping only the subfolder structure inside the selected batch folder.
3. Tick the files. Files older than this Revit are pre-ticked; the list shows each version.
4. Pick the output folder (for example, the new `...\Imperial` folder). Review the upgrade
   confirmation popup for the destination folder layout and sample output paths. Full preview is
   also shown in the pyRevit output panel. Confirming creates the needed folders, including empty
   subfolders, before files are upgraded.
5. **Audit while opening?** Slower, but repairs some problems in old files. Yes is
   recommended for templates.
6. Check the preview: file → new file name. A Revit year in the name is changed
   (`Firm Mechanical 2025.rte` → `Firm Mechanical 2026.rte`). Skipped files say why: already
   this version, newer, unreadable, or the new file already exists (nothing is overwritten).
7. Confirm. The result table and `_upgrade_log.txt` (in the output folder) list each file.

Workshared models are opened detached (the original central isn't touched) with all user
worksets closed, then saved as a new workshared central. The worksets are preserved in the
output, but linked models on closed worksets aren't loaded or upgraded with the host. Families
loaded in the files are upgraded along with them. standalone `.rfa` files are opened and saved as new `.rfa` files. `.rft` family-template
upgrade behavior must be confirmed in Revit before relying on it.

### Relink Active
Repoints the links in the **open** model to their cloud models from a job file, keeping
placement, overrides and overlay/attachment.
1. Open the model, click **Relink Active**, pick the job file.
2. Check the preview, confirm.
3. The tool saves or syncs the changes automatically and relinquishes ownership. On a
   workshared model, this sync also includes any other pending changes in the open document.

### Link Health
Checks the **open** model: is it really workshared in the cloud, and which links still point
to local or network paths, or aren't found. Output only; changes nothing.

---

## 5. Model Audit tab

Read-only: models are opened, read and closed **without saving**. Workshared models open
detached, so the central is never touched.

### Standards Audit
1. Pick where the models come from:
   - **Local folder** (choose subfolders on/off and `.rvt` / `.rte`)
   - **Forma folder** (paste its link; needs the APS app)
   - **Forma Deploy job file** (every model that job put on Forma)
   - **Models linked in the open model**
2. Tick the models to audit.
3. Pick where results go. A new `ModelAudit_<date>_<time>` folder is made with one CSV per
   inventory (line styles, view filters, view templates, materials, families, ...), a log, and
   `dashboard.html`, which opens when it's done.

### Build Dashboard
Combines runs into one dashboard, e.g. the templates from one run against a project's cloud
models from another. Pick a run folder, or a folder of runs and tick which ones. Old Dynamo
"File review" run folders work too.

For a multi-building project, audit each building into the same results folder, then Build
Dashboard on that folder with all the runs ticked. In the dashboard, the **Building** and
**Discipline** pickers show one building's models or one discipline across all buildings
(read from the model names).

The **Baseline** can be **None** to just compare the models with each other. **Export findings**
(top right) shows a Markdown report on the ticked models, with **Download .md** and **Copy all**
(use Copy all if nothing downloads, e.g. from a Teams or OneDrive preview): an overview per inventory
(what's in every model, some, one; across disciplines and buildings; against the baseline),
clean-up candidates from the names, and the details. It's made for review or for Copilot;
see [Model Audit's how-to](ModelAudit.extension/HOWTO.md#export-findings).
**Export results** downloads every record and exported setting for one chosen inventory as CSV,
including matching records and records beyond the dashboard's display limit.

---

## 6. Model Setup tab

### Linked Model Worksets
Creates the preferred link worksets in the **open workshared model**, omitting the workset for
the host model's own discipline, then moves linked-model instances onto the matching workset:
`ARCH` → `Link_Architecture`, `ELECT` → `Link_Electrical`, `FIRE` → `Link_Fire`,
`GEN` → `Link_General`, `INT` → `Link_Interiors`, `MECH` → `Link_Mechanical`,
`PLUM` → `Link_Plumbing`, `STRU` → `Link_Structural`, and `TELE` → `Link_Telecom`.
Combined MP links use `Link_Mechanical`.
The model's discipline is read from
its name; `STRUC` is recognized as structural. Links of the host's own discipline are left
alone. For the host model, a final one-letter code such as `_G` is recognized even if the
title has no year before it. If the host discipline can't be inferred from its title or path,
the button asks you to select it. Unrecognized linked model names are listed and left unchanged.

1. Open the host model and run **Linked Model Worksets**.
2. Review the worksets and link instances in the preview, then confirm. The preferred worksets
   are created even when there are no links to move.
3. The tool creates missing worksets, moves recognized link instances, and saves or syncs the
   model. Workshared changes are relinquished; a sync failure is reported.

This button only works in a workshared project. It doesn't remove old worksets, change links
of the host's own discipline, or move nested links and other element types.

### Shared Parameters
Adds shared parameters as project parameters, with the categories, instance/type and
Properties group you choose. Make the setup once, then run it on as many models as you like.

1. **Which shared parameters?**
   - **New setup**: pick the shared parameter file (the one set in Revit is offered first).
     Then, for each set of parameters that share the same settings:
     tick the parameters → tick their categories → **Instance** or **Type** → the group they
     show under in the Properties palette. Say **Yes** to "Add more..." for another set with
     different settings. At the end you can save the setup as a `.json` file (e.g. next to the
     shared parameter file) so anyone can run it again.
   - **Last setup**: the last one used on this PC.
   - **Open a saved setup**: a `.json` saved before.
2. **Which models?** The same choices as Standards Audit: this open model, a local folder
   (e.g. the team templates; `.rvt` and `.rte`), a Forma folder, a Forma Deploy job file, or
   the models linked in the open model. Then tick them. Revit-loaded linked documents are
   read-only; to change one, close its host model and run Shared Parameters from a local folder
   or Forma job file instead.
3. **This open model:** you see what will change, confirm, and its changes are saved or
   synced automatically. On a workshared model, this sync also includes any other pending
   changes in the open document; ownership is relinquished.
   **Several models:** choose **Add the parameters** or **Check only** (opens each model,
   reports what would change, saves nothing). When adding, each model is opened, changed,
   synced with central (everything relinquished) or saved, and closed. A summary table shows
   what each model got.
   Newly added Yes/No parameters are initialized to **No** on elements (or element types
   for type parameters) in their selected categories. Existing parameters and their values
   are left alone.

What it never does:
- Change a parameter that's already **type** when the setup says **instance** (or the other
  way): Revit can only do that by deleting it and its values. It's reported; fix it by hand.
- Touch a different parameter with the same name (another GUID, or a project parameter).
  It's reported and skipped.
- Remove categories. If the parameter is already there, missing categories are added and
  the ones it has are kept (its group stays as it is).
- Open a model from another Revit version: it would be upgraded. Those are skipped.

Categories in the setup that a model doesn't have are left out and noted in the report.

### Parameter Groups
Moves existing project shared parameters to a different group in the Properties palette.
This is separate from **Shared Parameters**, which leaves the group unchanged when a parameter
already exists.

1. Open a project model containing the shared parameters you want to select. The active model
   supplies the parameter names and GUIDs; no saved setup or shared parameter file is needed.
2. Tick the parameters to move, then choose one destination group for this run.
3. Choose the same model sources as **Shared Parameters** and select **Move groups** or
   **Check only**. Check only opens and inspects the models but saves nothing.
4. On Move, the tool changes only the Properties group. It reuses each parameter's existing
   binding, so categories, instance/type and values are retained. Changes are saved or synced
   automatically; workshared changes are relinquished. Repeat the tool for another destination
   group if needed.

Selected parameters not bound as project shared parameters in a target model are reported as
not bound and left unchanged.

---

## 7. Naming rules

New names: `PN######_NAME_YEAR_DISC`, or with a building `PN######_NAME_BUILDING_YEAR_DISC`.
Use six digits for a known project number, or the literal `######` when unavailable. Project
names may contain spaces; underscores still separate the name, building, year, and discipline.

- **YEAR** is the Revit version you run the tool in.
- **DISC**: `ARCH ELECT INT MECH PLUM STRU FIRE TELE SITE GEN MP ET`, or the one-letter version
  `A E I M P S F T G` if you choose it. `SITE` and `MP` stay spelled out: `S` means `STRU`,
  while `MP` represents both `MECH` and `PLUM`; `ET` also stays spelled out and represents
  `ELECT` and `TELE`.
- Non-standard source file names can end with `-YEAR-DISC`, e.g.
  `MBI Project Template-2023-A.rvt`; the discipline is read from the final suffix.
- Old names are read the same way. Spelled-out or older codes work too (`ARCHITECTURAL`,
  `ELEC`, `INT`, `PLUMB`, `FP` for FIRE, `_A`, ...). Anything after the discipline
  (`_Central`, `_jsmith`) is ignored.
- **Building names** are free-form: letters, numbers and hyphens (`LIBRARY`,
  `NORTH-TOWER`, `A`). Spaces become hyphens.
- One model per discipline per building.

The lists live in `FormaDeploy.extension/lib/formadeploy/config.py`.

---

## 8. Multi-building

1. Create one Forma folder per building in ACC.
2. In Deploy Models answer **Yes** to "Is this a multi-building project?"
3. Enter the building names, comma separated (pre-filled from subfolder names).
4. For each building, tick its models. Every list starts with all models, so the same
   model can go to several buildings (each tick becomes its own cloud model).
5. Check the summary of what goes where, then paste each building's folder link.
   All folders must be in the same Forma project.

Links always go to the model in the host's own building.

---

## 9. Troubleshooting

| You see | Do this |
|---|---|
| **Blocked:** name isn't `PN######_...` | Rename the file to the firm format, or untick it in the first list. |
| **Blocked:** is Revit 20XX; this is Revit 20YY | Run the tool in that newer Revit version. |
| **Blocked:** more than one ARCH model | Keep one per discipline (per building); untick the extra one. |
| "Close these models in Revit first" | Close them and run again. |
| **needs attention** in the result | Cloud worksharing couldn't be confirmed. Check it in Revit, then Resume Job and say Yes to retry. |
| "Need at least two .rvt models" (Link Models) | The folder only has templates: use **Create Models** first. |
| A link wasn't relinked | It may point to another project, or match more than one model. Check the preview notes, or use **Relink Active**. |
| Shared Parameters: "a different parameter named ... is already in the model" | The model has its own parameter with that name. Decide which one to keep and fix it by hand (Manage → Project Parameters). |
| Shared Parameters: "The setup's shared parameter file isn't there" | The file moved or you're on another PC. Pick it; parameters are matched by GUID. |
| Upgrade Files: "already exists in the output folder" | Pick an empty output folder, or delete the old upgraded copy. |
| The buttons don't appear | pyRevit → Reload. Check the repo folder is in Custom Extension Directories. Button scripts are named `script.py.py` on purpose; don't rename them. |

Anything else: copy the exact error text into [TESTING.md](TESTING.md) under a new dated
entry, or send it to the Digital Delivery team.
