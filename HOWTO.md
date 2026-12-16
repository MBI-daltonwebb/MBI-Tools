# How to use the firm's Revit tools

One guide for every button in this repo. All of them are on one pyRevit tab, **Firm Tools Beta**,
in three panels:

- **Deploy**: get a project's Revit models onto Forma (or a file-server folder), linked, relinked
  and copied for translated sets.
- **Setup**: put firm standards into models and files: shared parameters, Project Information,
  COBie data, view templates, link worksets, families and titleblocks; upgrade templates and
  check what the upgrade changed.
- **Review**: compare standards, check links and coordinates, group warnings (read-only), and
  batch-export sheets and models.

The most-used tool in each panel is the large button (Deploy Models, Shared Parameters,
Standards Audit); the rest are stacked with short labels. Hover a button for its full name.

> **Status:** these tools are still being tested at work. If something doesn't behave as
> described here, note it in [TESTING.md](TESTING.md) with the exact error text.

---

## 1. Setup (once per computer)

1. Install **pyRevit**.
2. Get this repo onto your computer (clone it, or download the ZIP from GitHub and unzip it).
3. In Revit: **pyRevit tab → Settings → Custom Extension Directories → Add**, pick the folder
   that contains `FirmToolsBeta.extension` (the repo folder, or the shared tester copy), then
   **Save Settings and Reload**. Keep that folder's path short (e.g. `C:\FirmTools`): in a deep folder
   (long OneDrive/SharePoint paths) Windows' 260-character limit makes pyRevit drop buttons without an
   error, the small stacked ones first. **About / Update** warns you if that's the case.
4. You should now see a **Firm Tools Beta** tab with three panels (22 buttons):

   | Panel | Large button | Stacked buttons |
   |---|---|---|
   | **Deploy** | Deploy Models | Deploy to Folder, Resume Job, Translation Copy · Link Models, Relink Active |
   | **Setup** | Shared Parameters | Param Groups, Project Info, SP File Editor · COBie Data, View Templates, Link Worksets · Family Batch, Titleblocks · Upgrade Files, Upgrade QA |
   | **Review** | Standards Audit, Batch Export | Dashboard, Links and Coords, Warnings |

   At the far left, the **Beta** panel has **About / Update**: which copy you're running and, if a
   newer one was published, **Reload now** to get it.

   Coming from the old **Forma Deploy**, **Model Audit** and **Model Setup** tabs? Reload pyRevit;
   the buttons work the same, only their place moved.

Optional, for "Project ID + folder path" and ACC folder options in Link Models / Model Audit:
an APS app added to the ACC account (**Account Admin → Custom Integrations**) and a file at
`%APPDATA%\FormaDeploy\aps_credentials.json`:
```json
{"client_id": "...", "client_secret": "..."}
```
Never put this file in the repo. Without it, use **Paste Forma folder link**, which needs no setup.
That no-credentials option is for choosing an existing deployment folder; listing models directly
from an ACC folder in **Link Models** or **Model Audit** needs the APS app.

To get updates later: testers using the shared copy click **About / Update** (Beta panel, far left)
and **Reload now** when it says a newer copy was published. From the repo: pull, then **pyRevit → Reload**.

---

## 2. Which tool do I need?

| I want to... | Use |
|---|---|
| Start a new project from our seed models | **Deploy Models** (or **Deploy to Folder** for a file-based project) |
| Move an existing set of local models to Forma | **Deploy Models** |
| Same as Deploy Models, but for a file-based project (centrals on the file server, no Forma) | **Deploy to Folder** |
| Link models that were never linked to each other | **Link Models** |
| Finish a Deploy run that stopped or had errors | **Resume Job** |
| Repoint the links in the model I have open to their Forma copies | **Relink Active** |
| Copy a project's Forma models (and everything they link) into a new folder for a translated drawing set | **Translation Copy** |
| Upgrade our templates or standard models to a newer Revit version | **Upgrade Files** |
| Compare standards (line styles, filters, templates...) across models/templates | **Standards Audit**, **Build Dashboard** |
| Check every model's links (broken, local, attached, duplicated, unpinned, wrong workset), that their shared coordinates line up, and that cloud models are really workshared | **Links and Coordinates** |
| See a model's (or a project's) warnings by type, what to do about each, and select them | **Warnings** |
| Check what a Revit upgrade changed: elements moved or missing, dimensions, tags, schedules, sheets, rooms, links | **Upgrade QA** |
| Export sheets to PDF/DWG (or models to IFC/NWC) from many models at once, named from sheet parameters | **Batch Export** |
| Add shared parameters to a model, our templates, or a project's Forma models | **Shared Parameters** |
| Move existing shared parameters to a different Properties group | **Parameter Groups** |
| Create link worksets and organize existing linked model instances | **Linked Model Worksets** |
| See and set Project Information (name, number, client, address...) in a model and all its links | **Project Info** |
| Fill COBie OmniClass categories (from SEPS room codes and JSNs) and component rooms in a project's models | **COBie Data** |
| Pull certain view templates from our template (or any model) into models, and see what differs | **View Templates** |
| Pull certain view filters from another model into models and put them on their view templates, with the source's graphics | **View Templates** (Add view filters) |
| Change a folder of families: add shared parameters, rename/remove parameters, set formulas or values, purge | **Family Batch** |

---

## 3. Common workflows

### A. New project from seed models
1. Create the project's folders in Forma/ACC (one per building if it has several).
2. **Deploy Models** on the seed models folder: tick the disciplines this project needs and
   enter the project number and name. Detached copies are uploaded to Forma with their final
   names (the seed files aren't changed), then the cloud models are linked within each building.
   For a file-based project, use **Deploy to Folder** instead.
3. **Links and Coordinates** with **the open model** (one or two of the cloud models) to confirm.

### B. Existing local project to Forma
1. Create the Forma folder(s) in ACC and keep the page open: you'll paste the address.
2. Close the models in Revit.
3. **Deploy Models** on the folder of local models.
4. If it reports errors, fix the cause and run **Resume Job** (it skips what's already done).
5. **Links and Coordinates** with **the open model** to confirm.

### C. Multi-building project
Same as A or B. When Deploy asks **"Is this a multi-building project?"**, say **Yes**, enter
the building names, tick each building's models, and paste each building's Forma folder link.
See [Multi-building](#multi-building) below.

### D. Standards check
**Standards Audit** on the templates, then on a project's models. Then **Build Dashboard**
and tick both runs to see them side by side.

---

## 4. Deploy panel

Get a project's models into place: onto Forma, or into a file-server folder, linked to each other.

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
   If the discipline can't be read from a name at all, you're asked to **pick it** (best guess
   first; sometimes a different name is wanted on purpose), or to leave that model **blocked**.
3. **Linked models outside the folder** (only if there are any): tick the ones to deploy too.
   Unticked ones will not be linked in the cloud copy.
4. **Project number** (6 digits, or enter `######` if there is no project number).
5. **Name ending:** full code (`..._2025_ARCH`) or one letter (`..._2025_A`).
6. **Multi-building?** Yes or No (see [Multi-building](#multi-building)).
7. **Forma folder:** choose **Paste Forma folder link**, open the folder in Forma Docs and
   paste the whole address bar. (Or **Project ID + folder path** if the APS app is set up.)
8. **Check the preview** in the output window: current name → new cloud name, building,
   links, warnings. Nothing has been uploaded yet.
   - **Blocked, skipped:** a problem with that model only (a name without a discipline you
     didn't pick, or an invalid discipline choice). It is skipped and the **rest still deploy**;
     the job remembers it. Rename the file (or be ready to pick its discipline), then run
     **Resume Job** to upload it and link it with the other models in its building.
   - **Stops the run:** a problem the tool can't decide for you: a model from a **newer**
     Revit, two models for one discipline (or overlapping MP/ET models) in a building, or
     Forma folders in different projects. Fix it and run Deploy again.
9. **Confirm.** Don't use Revit until it finishes. Every model is uploaded first. Before saving
   each detached source as a cloud model, Deploy removes all existing Revit links without opening
   their models. It then adds links between the selected models in the same building.
10. **Result table** at the end. On errors, fix the cause and use **Resume Job**.

Deploy rebuilds links between all selected models in each building; you do **not** need to
preload local models into templates. The preview shows how many source links will be removed
and how many same-building links will be added. Cross-building links and links to unticked,
missing, or outside-job models are not preserved. When there is more than one model in a building,
choose how new links are placed: **Origin to origin** or **Shared coordinates**. New links are
Overlay, pinned, and go on the preferred `Link_...` workset; Deploy creates missing worksets.
Cloud copies retain only the standard `Link_...` worksets needed for other selected models in
that building; the source files and templates keep their existing worksets. A combined MP link
uses `Link_Mechanical`.

The timestamped deployment job `.json` and log `.txt` are saved in Downloads, not in the source
models folder. The job file stores the log path so **Resume Job** and job-file **Link Models**
continue the same log. Their file pickers open in Downloads by default; you can browse to older
jobs elsewhere.

After each upload the tool checks the model is properly workshared in the cloud. If it can't
be fixed automatically, the model is marked **needs attention** and isn't relinked.

### Deploy to Folder
For projects kept on the file server instead of Forma. Same steps as **Deploy Models**, from the
same folder of local models, but each model is saved as a new workshared **central** in a folder
you pick, with its new name. Then the same-building links are added.

**Before you start:** close the models; create the project's Revit folder on the file server;
know the new project number and name. Run it in the Revit version the project will use.

1. Choose **New deployment** (or **Resume a Deploy to Folder job**, see below).
2. Project name, then the **folder with the template files** (`.rvt`, e.g.
   `MBI Project Template-2023-A.rvt`; the same folder Deploy Models uses), models to tick, outside links, ET/MP choices, project number,
   name ending and multi-building: exactly as Deploy Models steps 1 to 6.
3. **Target folder:** pick the folder to save the centrals in (one per building on a
   multi-building project; buildings can share a folder). Use the file server, not C:.
4. **Check the preview:** current name → new central path. **Blocked** items must be fixed first;
   a file that already exists is never overwritten.
5. Pick how new links are placed, confirm, and don't use Revit until it finishes.
6. **Result table** at the end.

Each source is copied with its links unloaded, opened detached, its existing links removed, and
saved as a central. A source that isn't workshared gets worksharing (Shared Levels and Grids, and
its discipline as the default workset). Links are Overlay, pinned, relative paths, on the
preferred `Link_...` workset; ownership is relinquished. The source files are not changed.

Job and log files go to Downloads, named `..._folder_deploy_...`. To continue a run that stopped
or had errors, run **Deploy to Folder** again and choose **Resume**; **Resume Job** is only for
Forma deployments.

### Resume Job
Continues a Deploy run that stopped or had errors.
1. Pick the timestamped deployment job `.json` in Downloads. The picker opens there by default;
   you can browse to an older job in another folder.
2. Read the current state in the output window.
3. If some models are flagged **needs attention** and you've fixed them, say Yes to retry them.
4. If some models were **blocked**, say Yes to re-check them. For a file that was renamed, say
   Yes and pick the new file. If the discipline still can't be read from the name, pick it (or
   leave it blocked); for ET/MP, choose combined or split. A cleared model is uploaded, then
   linked both ways with the other models in its building (those are reopened to add the link).
   It stays blocked if it would be a second model for a discipline already in that building, or
   is from a newer Revit; the reason is in the Note column.
5. It uploads what isn't uploaded yet, then adds any missing same-building links. Completed
   models are skipped. Older job files created before this link behavior retain their original
   relink behavior.

Deploy writes the job file only after you confirm the preview. If it stopped at the preview,
run Deploy Models again. Each confirmed run gets new files and no longer blocks another run
from the same source folder.

### Translation Copy
Copies the open model and every Forma model it links, including models linked inside those
links, into a **new** Forma folder with the **same names**, then points the copies' links at
each other. Use it for a translated (other-language) drawing set: text from linked models
comes from the translated copies, and every link keeps its placement, so exports line up
with the originals. Two steps, because the copies are made with the originals closed.

The tool does most of the work, not all of it: **plan a cleanup pass after Step 2** (see
"After Step 2: your cleanup" below). Some links always need a person to decide what to do.

Before you start: make the new, empty folder in Forma Docs. Use the same Revit version as the
project.

**Step 1 (in the host model)**
1. Open the host model (usually the G sheets model) from Forma with its links loaded.
2. Click **Translation Copy**, pick **Step 1**.
3. Step 1 never opens other models. It copies the open model, every model it links, and
   links loaded inside those. Models linked only inside other models are listed under
   **Not copied**: their links are unloaded in the copies and put in the link report.
4. Read the list in the output window, especially **Check these**: local links stay on the
   original file; models from another ACC project are still copied into the new folder.
   Two different models with the same name block the run.
5. Untick any model you don't want copied yet. Links to it keep pointing at the original
   until you copy it: running Step 2 again on the same record lists the models left out, and
   copying them then moves the earlier copies' links to the new copies.
6. Paste the new folder's address (open it in Forma Docs, copy the whole address bar).
7. Confirm. A record `.json` is saved in Downloads. Nothing is copied yet.

**Step 2 (with those models closed)**
1. Close the host model so none of the listed models is open or loaded as a link.
2. Close other models (Revit needs the memory). Click **Translation Copy**, pick **Step 2**,
   pick the record.
3. Confirm. Each original is opened, saved to a temporary local file and closed without
   saving or syncing, so the original isn't changed. That file is saved to the new folder
   (still workshared, synced). Then each copy's links are repointed to the copies. Links
   that were unloaded in the original stay unloaded; the rest are loaded.
4. The link report opens in your browser when Step 2 finishes (`..._links_report.html` next
   to the record in Downloads; a `.csv` for Excel sits beside it). Sections: **Not copied**
   (one row per model outside the copy set, which copies link it, and whether it was loaded in
   the original; highlighted = reload it where those sheets need it), **Links to fix**,
   **Still pointing at the original**, and **Unloaded in the original too** (collapsed;
   nothing to do).
5. If anything failed, fix it and run Step 2 again on the same record. Finished models are
   skipped and nothing is copied twice. The log sits next to the record.

**After Step 2: your cleanup**
The set isn't finished until you've worked through the link report. Open each copy that
has rows in it and fix them in Manage Links:
- **Still pointing at the original**: local-file links (never in Forma, so the tool can't
  copy them) and models you left out in Step 1. Repoint each one to its translated file if
  there is one, or leave it on the original on purpose. A loaded link here still shows the
  original's text on your sheets.
- **Not copied** (models outside the copy set): unloaded in the copies. Reload the
  highlighted ones (loaded in the original) where those sheets need them, from a translated
  copy if one exists, otherwise from the original.
- **Links to fix** (including links the tool couldn't identify): left as they were. Check
  each one in Manage Links and point it where it belongs.
- Before handing off, open the host copy and check Manage Links: every loaded link should be
  a copy in the new folder, unless you chose to keep it on the original.

CAD, IFC, image and keynote links in the copies still point at the original files.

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
4. Each model is opened, linked, synced or saved, and closed. New links are pinned. In
   workshared models each link goes on its preferred discipline workset (created if missing).

Close the models first. Existing links are never duplicated.

### Relink Active
Repoints the links in the **open** model to their cloud models from a job file, keeping
placement, overrides and overlay/attachment.
1. Open the model, click **Relink Active**, pick the job file.
2. Check the preview, confirm.
3. The tool saves or syncs the changes automatically and relinquishes ownership. On a
   workshared model, this sync also includes any other pending changes in the open document.

---

## 5. Setup panel

Put firm standards into models, templates and files. Most of these write to models (with a
**Check only** first where offered); Upgrade Files writes new copies and Upgrade QA only reads.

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
     In the parameter list, **[hidden]** means the file marks it not visible (users won't see it
     in Revit), and the start of its description follows the dash.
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
   synced with central (everything relinquished) or saved, and closed. Models already open in
   Revit are changed and saved or synced too (with any other pending changes) and left open.
   A summary table shows what each model got.
   **Cloud models whose name doesn't give the Revit year** (not `..._2023_ARCH`): when adding,
   you're asked to **skip them** (safe) or **open them anyway** if you know they're this Revit
   version, because an older model would be upgraded when it syncs. Check only opens them.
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
- Open a model from another Revit version: it would be upgraded. Those are skipped (unless you
  chose to open cloud models whose name doesn't give the year).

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
   group if needed. Cloud models whose name doesn't give the Revit year get the same
   skip / open anyway choice as **Shared Parameters**.

Selected parameters not bound as project shared parameters in a target model are reported as
not bound and left unchanged.

### Project Info
Shows Project Information side by side for the open model and every model linked in it, and
writes the values you pick to them in one run. Built-in parameters found across the models are
listed; shared and non-shared project parameters are listed only when they exist in the open
host. Matching parameters in the links are still compared by shared GUID or project-parameter
name.

1. Open the host model (the one that links the others). Load the links if you want to see their
   values; an unloaded link shows `?` (values unknown) but can still be written to.
2. Click **Project Info**. Each row is a parameter, each column a model (the host first).
   Yellow = the models don't agree, red = missing from some models (`—`), green = you've
   changed it. **Only differences** and the search box narrow the list.
3. Select one or more rows, then on the right either type a value and **Set this value**,
   **Use the host's value**, or pick a model and **Use that model's value**. Nothing is written
   yet; **Undo change** forgets it.
4. To add an edited shared parameter to models that don't have it, tick **Add missing shared
   parameters**. The Project Info tool uses Revit's current shared parameter file if it contains
   the parameter; otherwise it asks you to choose the file. The parameter is added to Project
   Information and its edited value is written. Leave the option off to only report missing
   parameters. Missing built-in or non-shared project parameters aren't added.
5. Untick models you don't want changed (e.g. a consultant's model), then **Write to models...**.
   The popup lists the changes and what each model will get.
6. Only models whose values need changing (or whose missing shared parameter needs adding) are
   opened; models shown as already matching are skipped. The needed links are unloaded from the
   host (for you only in a workshared host, so nobody else is affected), changed, synced with
   central (everything relinquished) or saved, and closed. The links are then restored; Revit
   reloads them as their load status is restored. The host is changed last and synced/relinquished
   if workshared (or saved if not); it stays open.
   A workshared host is synced at the end even when no host values changed, and even if you
   cancelled mid-run. As with any sync, this can include other pending host changes.

- Only values that differ are written. A missing parameter is reported as **not in model** unless
  **Add missing shared parameters** is ticked for an edited shared parameter.
- The confirmation popup reflects the current display values. If a parameter turns out to be
  read-only in the source model when it's opened, the result table will report it as not set.
- A model where someone else is editing Project Information is skipped and named in the report.
- Models from another Revit version are skipped; cloud models whose name doesn't give the year
  get the same skip / open anyway choice as **Shared Parameters**.
- **Export CSV** saves the grid (every model's values) for a record or a check.
- If a model is still loaded as a link (e.g. a nested link that couldn't be unloaded), it's
  skipped with a note: unload it in Manage Links, then run again.

### SP File Editor
A replacement for Revit's own shared parameter editor (Manage > Shared Parameters). It opens a
shared parameter file (`.txt`) in one window where you can search, edit, check and compare it.
**It only changes the `.txt` file. Nothing in any Revit model is changed from it.**

**Which parameter button do I want?**

| To... | Use |
|---|---|
| Add, rename, regroup, describe or check parameters **in the shared parameter file** | **SP File Editor** |
| Put parameters from the file **into models** (categories, instance/type, group) | **Shared Parameters** |
| Move parameters already in models to another **Properties palette group** | **Parameter Groups** |

The usual order: tidy the file in SP File Editor → save → run Shared Parameters with it.

**Before you start**
- The firm's shared parameter file is used by every project. **Practise on a copy first**,
  and tell the team before you save changes to the real one.
- A project model doesn't have to be open. If one is, the **Model** tab can check it against
  the file.
- Close Revit's own Shared Parameters dialog first, so the two don't both edit the file.

#### 1. Open a file
1. **Firm Tools Beta** tab → **Setup** panel → **SP File Editor**.
2. Click **Open** and pick the `.txt` file. (**New** starts an empty file; **Save As** saves it
   under a new name.)
3. The file's path shows at the top. An orange **\*** next to it means there are unsaved
   changes. The bottom line says how many groups and parameters were read, and warns if any
   rows couldn't be read. Those rows are listed on the **Validate** tab.
4. If the file is lost or incomplete, click **From Model** and tick only the shared parameter
   definitions you want to recover from the active project. The list starts unchecked. New
   GUIDs are added to an **Imported from Model** group; existing GUIDs are left as-is. The
   model is only read, never changed. Save the recovered parameters to a new `.txt` with
   **Save As** if there is no file open. Family Type parameters that lack a recoverable
   category are skipped and reported.

#### 2. Library tab: find and edit parameters
The window has three parts: **Groups** on the left, **Parameters** in the middle and
**Properties** on the right. The list in the middle is for finding and selecting; all changes
are made on the right and confirmed with **Apply**.

- **Find a parameter:** click a group to see only its parameters, or **(All groups)** for
  every one. Type in the search box to filter by name or description. Click a column header to
  sort.
- **Edit one parameter:** click it. Change **Name**, **Data Type**, **Group**, **Description**
  or **Visible** on the right, then click **Apply**. Nothing changes until you click **Apply**,
  and nothing reaches the file until you click **Save**. Fields you didn't touch stay exactly
  as they were.
  - **Renaming is safe.** The GUID stays the same, so models and families that already have
    the parameter still match it. They keep showing the old name until the parameter is added
    again or the family is reloaded.
  - **Names Revit refuses** (with any of `` \ : { } [ ] | ; < > ? ` ~ ``) are stopped. A name
    already used by another parameter asks first: two parameters with one name get mixed up
    in schedules, tags and families.
  - **Data Type is locked** for every parameter that's in the saved file: the ones there when
    you opened it, and new ones as soon as you've saved them (a grey note says so under the
    box). Models and families may already use it with that type, and a different type under
    the same GUID breaks them. To change the type, make a new parameter. **Set a new
    parameter's type before you save.** (A parameter whose data type is blank in the file isn't
    locked: set one, or the file can't be saved.)
  - **Visible** off = the parameter exists but users won't see it in Revit. It shows as
    `[hidden]` in the Shared Parameters picker.
  - **Description** is one line: Enter doesn't add a new line, and tabs become spaces.
- **Edit several at once:** Ctrl- or Shift-click them. Only **Group** and **Visible** can be
  changed, and they apply to every selected parameter. Leave Group blank to keep each one's
  own group.
- **Move parameters to another group:** select them, pick the group in the **Group** box, then
  **Apply**.
- **Add a parameter:**
  1. Click the group it belongs in (on the left). **+ Parameter** won't start from
     **(All groups)**.
  2. Click **+ Parameter** and type its name. It gets a new GUID and the data type TEXT.
  3. Click it, then pick its **Data Type** from the list. The list has the types already in the
     file first, then the standard ones. Typing a type that's in neither asks first, because
     Revit won't read the parameter if the type is wrong.
  4. Add a description, then **Apply**.

  **Family Type** parameters can't be made here (the type isn't in the list): they need a
  category, which only Revit's own editor (Manage > Shared Parameters) can set. Existing ones
  are kept as they are.
- **Add a group:** click **+ Group** and type the name. Or type a new name in a parameter's
  **Group** box and click **Apply**: the group is made for you. A name that differs only in
  capitals from an existing group is that group.
- **Delete parameters:** select them, then **Delete** under Parameters. Models that already
  have them keep them; they just can't be added from this file any more. Until you save,
  closing without saving undoes it. **If a deleted parameter is needed again later, bring it
  back with its same GUID:** copy its row from a backup in the `_backups` folder. Re-creating
  it with **+ Parameter** gives it a new GUID, which is a different parameter to Revit.
- **Rename a group:** select it and click **Rename** under Groups (or double-click its name), type
  the new name, **OK**. Its parameters stay in it, and its ID in the file doesn't change.
  Models aren't affected: they don't keep the file's group names. A name another group already
  has is refused; changing only capitals is fine.
- **Delete a group:** select it, then **Delete** under Groups. Only an empty group can be
  deleted, so move or delete its parameters first.
- **GUID:** shown but not editable. **New** next to it gives the parameter a new random GUID
  (and unlocks its data type, since to Revit it's now a new parameter). **Only use it for a
  parameter that's never been added to any model or family.** Models that have the old GUID
  won't match it.

#### 3. Validate tab: check the file
The checks run when a file opens and each time you open the tab. **Run Again** re-checks
after edits.

| Severity | What it means | What to do |
|---|---|---|
| **Blocks saving** | Exactly what **Save** refuses: a parameter with no name, no group or no data type; two parameters with one GUID; a name with characters Revit refuses; two groups with one name; a Family Type parameter with no category. | Fix each one (the detail says which parameter), then save. For a duplicate GUID, delete one, or give the never-used one a **New** GUID. |
| **Warning** | Saves, but look at it: two parameters with one name (different GUIDs), or the only parameter of an unusual data type. | Keep the parameter that's in use; rename or delete the other. Check the type with someone who knows the file. |
| **In the file** | How the file was **as it was opened**: rows that couldn't be read (e.g. a broken GUID), a parameter pointing at a group that isn't listed (it's left with no group, so it blocks saving until you pick one), two groups with one name (the second is shown as `Name (ID n)` so they stay apart), a group with no name (shown as `(no name, ID n)`: rename it), parameter rows that couldn't be told apart from other rows (e.g. a stray line break inside a description), duplicate GUIDs, columns this editor doesn't know (kept as they are when saving). | Rows that couldn't be read aren't in the editor, and saving leaves them out (you're asked first). If one is needed, fix it in a copy of the file in Notepad. |

"In the file" rows stay on the list until you save and open the file again.

#### 4. Compare tab: what changed between two files
Use it to check your edits before saving, check a save afterwards, or see what changed
between last month's file and today's (or the firm file and a project's copy).
1. **File A (baseline):** **Browse** to the older or reference file.
2. **File B (compare to):** **Browse** to the other one, or **Use Open File** for the file in
   the editor, **including edits you haven't saved yet**.
3. Click **Compare**. The line above the table sums it up, and each row is one difference:
   - **Added**: in B, not in A.
   - **Removed**: in A, not in B.
   - **Changed**: same GUID; **Field** went from **Old** to **New**. Every column is
     compared: name, data type, group, description, visible, and the ones the Library doesn't
     show (category, user-modifiable, hide-when-not-editable, and any unknown column).
   - **GUID mismatch**: the same name with different GUIDs in the two files. Look at these
     first: usually someone re-created a parameter instead of reusing it.
   - **Duplicate GUID**: one file uses a GUID twice (only the first is compared).
4. **Export CSV** saves the table for Excel.

**Compare with Backup** does it in one click: A = the newest backup of the open file, B = the
editor. After a save, it should list only the changes you meant to make.

#### 5. Model tab: the file against the open model
Only available when a project model is open in Revit. It runs when you open the tab;
**Refresh** runs it again (e.g. after editing the file).

| Status | What it means |
|---|---|
| **ok** | In the file and in the model, with the same GUID. |
| **missing from model** | In the file, not in this model. Normal for most parameters; add the ones the model needs with **Shared Parameters**. |
| **not in library** | A shared parameter in the model that isn't in this file: from another file, a consultant or a family. Add it to the file if it should be a standard. |
| **name match, GUID differs** | The model has a parameter with this name but a different GUID. Schedules and tags that use the file's version won't see it. Fix it in the model or family, never by changing the file's GUID to match. |

**Bound** = True means it's a project parameter in the model. False means it's only in loaded
families.

#### 6. Save
- **Save** writes over the open file; **Save As** asks for a new name. **Export CSV** (top bar)
  saves the parameter list for Excel and doesn't change the file. It only writes to a `.csv`
  name, so a typed name can't overwrite a shared parameter file.
- **A save gives back exactly what was read, plus your edits.** Columns the window doesn't
  show, unknown columns, the version line at the top, and names' and descriptions' own spaces
  and characters are kept. The file is written the way Revit writes it.
- **A file Revit couldn't load is never saved.** You get the list of what to fix (the same
  as **Blocks saving** on **Validate**), and the file isn't touched.
- **Someone else changed the file?** If the file on disk changed since you opened it (a
  colleague saved it, or it was edited in Revit), **Save** warns before overwriting. Click
  **No**, use **Save As** to keep your version under another name, then **Compare** the two.
- **How a save works:** your version is written to `<file>.txt.saving` next to the file, read
  back and checked, and only then put in place of the real file. If anything fails, you're told
  whether the real file was changed (normally it isn't) and where your checked copy is.
- **Backups:** the first save in each session copies the file, as it was, to the `_backups`
  folder next to it, named `<file>.txt.<date>_<time>.bak`. The newest 10 are kept. **To go
  back to one:** close the editor, copy the backup next to the file, delete (or rename) the
  current `.txt`, and rename the backup to the file's name (drop the date and `.bak`).
- If rows of the original file couldn't be read, you're asked once before a save leaves them
  out.
- **A last check before every save:** every parameter that was in the file when you opened it
  must still be there, unless you deleted it or gave it a new GUID. If any are missing, the save
  is refused. That shouldn't happen: close without saving and report it.
- **Closing with unsaved changes** asks whether to save. **Yes** saves (the window stays open
  if the save is refused), **No** discards the changes, and **Cancel** goes back to the window.
- If Revit has this file set as its shared parameter file, it reads the changes the next time
  it opens the file (e.g. the next time you run **Shared Parameters**).

#### Known gaps (being worked on)
- The group list doesn't show how many parameters each group has yet.
- Clicking a **Validate** row doesn't jump to that parameter yet; search for it on **Library**.
- The **Model** tab doesn't compare data types yet.

### COBie Data
> Built 2026-12-08, not yet confirmed in Revit (see TESTING.md). Plan: `COBie/PLAN.md`.

Fills values that follow a rule, from the firm's crosswalk CSV: OmniClass 13 on Rooms (from the
SEPS room code), OmniClass 23 on component types (from the JSN), and, once the room lookup is
turned on, each component's room from the architectural link. It never adds parameters: run
**Shared Parameters** with the COBie setup first; a parameter a model hasn't got is listed as
**parameter not in model**.

1. Click **COBie Data** and pick the crosswalk CSV (`COBie/classifications/VA COBie Crosswalk
   Starter.csv` or the project's copy). Only rows with Status **Approved** are used; the output
   window lists rows waiting for review and codes approved two different ways (left out).
2. Pick the models (open model, folder, Forma folder, job file). Linked models can't be changed
   while they're loaded in the open host: use a job file or Forma folder, or close the host.
3. **Check only** first. It opens each model, plans, and closes it without saving.
4. Open the two CSVs it saves to Downloads:
   - **COBie Data edits ...csv**: model, element, instance/type, parameter, old, new, result.
   - **COBie Data exceptions ...csv**: no code, code not in the crosswalk, no room, instances of
     one type with different JSNs, a different value already there (kept), parameter missing,
     element being edited by someone else.
5. Fix the crosswalk (or the codes in the models), then run again with **Write the values**.
   Choose **Keep values already filled in** (safe) or **Replace them**. Each model is changed,
   then synced with central (everything relinquished) or saved, and closed; models already open
   stay open.

- Rooms: the SEPS code is read from the Room parameter in `COBIE_ROOM_CODE_PARAM`. Components: the
  JSN is read from the element, or else its type (`COBIE_JSN_PARAM`). The categories read are in
  `COBIE_COMPONENT_CATEGORIES`. All of these are in `FirmToolsBeta.extension/lib/modelsetup/config.py`.
- OmniClass 23 goes on the type, once per type. If instances of one type carry different JSNs,
  the type is listed instead of guessed.
- The room lookup is off (`COBIE_ROOM_LOOKUP = False`) until it's been tested. When on, rooms from the
  model and its loaded links are extended up, down and out (`COBIE_ROOM_EXTEND_*_FT`) so elements above
  the ceiling or in a wall still find their room; those matches are written and listed in the exceptions
  CSV as **room found only by extending it (check)**. An element in a wall between two rooms gets none.
- Models from another Revit version are skipped; cloud models whose name doesn't give the year
  get the same skip / open anyway choice as **Shared Parameters**.

### View Templates
Two jobs; the first window asks which:
- **Copy view templates into models** (below).
- **Add view filters to view templates** (see *Adding view filters* further down).

Copies the view templates you pick from one template or model into
other models.
1. Pick the source: **a template or model file** (opened read-only in the background; a
   workshared one opens detached) or **a model that's open in Revit**.
2. Tick the templates to copy (each shows its view type).
3. Pick the models to copy them into (same choices as Shared Parameters: the open model, a
   folder, Forma, a job file, or the models linked in the open model).
4. Choose what happens when a model already has a template with the same name but different
   settings: **Replace** it (every view and view type using it switches to the new one, and
   the old one is deleted) or **Leave** it and just report the differences.
5. **Check only** first: each model is opened, compared and closed without saving. The report
   says per template: Copy (not there), Nothing to do (already the same), Replace / Left as it
   is (with what differs: scale, detail level, view range, filters and their overrides, hidden
   categories, category overrides, phase filter, which settings the template doesn't control),
   or same name but a different view type (never replaced).
6. Run again with **Copy**. Models are synced/saved and relinquished like Shared Parameters;
   other Revit versions are skipped.

Filters come with the template. If a model already has a filter with the same name, the
model's own filter is kept; when its rules differ from the source's, the report lists it
under **Filters to check**. The report (`view_templates_<date>_<time>.csv`) and the log go to
Downloads.

**Adding view filters.** Brings the view filters you pick from one template or model into
other models and puts them on their view templates, without copying whole templates.
1. Pick **Add view filters to view templates**, then the source (file or open model, as above).
2. Tick the filters (each shows its categories). Only rule-based filters are listed;
   selection filters belong to one model.
3. Graphics: **copy them from a template in the source** (pick the template; the list says
   which of your filters each one uses) or **no graphics** (visible and on, no overrides).
   Visibility, on/off, line and pattern overrides, colors, halftone, transparency and detail
   level come across. Line and fill patterns are matched by name and copied in when the
   model doesn't have them; one that can't be found is left out and noted.
   Filters the chosen template doesn't use get no overrides.
4. Pick the models (same choices as above).
5. Which templates:
   - **Pick them from each model's own templates as it opens** (use this when the models'
     template names differ from the source's): each model opens and shows its own list;
     ticks carry over to the next model with the same names, and to the real run after a
     Check only. Close the window to skip that model. No progress bar in this mode.
   - **Every view template** in each model that can take filters.
   - **Templates I pick now by name**: names from the source and the open model, matched
     by name in each model; a name a model doesn't have is reported.
6. If a template already has one of the filters: **leave it** (the report shows how its
   graphics differ) or **update** its graphics to the source's.
7. **Check only** first, then run again with **Add the filters**. Saving works as above.

A filter that's already in the model under the same name is used as it is; if its categories
or rules differ from the source's, the report says so (the model's own is kept, never
changed). A filter is only copied in when at least one template gets it. The report notes a
template that doesn't control **V/G Overrides Filters** (its views keep their own filters).
Report `view_filters_<date>_<time>.csv` and its log go to Downloads.

**Models loaded as links in the open model** (both jobs): the tool does what Revit's *Open (and
Unload)* does: it unloads the link (for you only when the host is workshared), opens and changes
the model, closes it, and loads the link again, now showing the change. A nested link can't be
unloaded on its own, so that model is skipped; close the host and run again.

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

### Family Batch
Makes the same changes to every family in a folder.
1. **Make new rules** or **Load saved rules**. New rules: tick what should change:
   - **Add shared parameters**: pick the shared parameter file, tick the parameters, instance or
     type, and the Properties group (the same for all of them; run again for others). Then you can
     give each new parameter a value (leave it empty for none); it goes in every type.
   - **Rename parameters**: `Old name => New name; Other => Another`. Shared parameters keep their
     names (they come from the file).
   - **Set formulas**: `Area => Width * Depth; ...`.
   - **Set values**: `Manufacturer => Acme; Width => 600 mm; Has Door => Yes`. Type values as in
     Revit: text, a length with units, Yes/No, a whole number, or a material's name. Every type in
     the family gets the value. A parameter with a formula is skipped (the formula sets it); a
     text value can't contain `;`.
   - **Remove parameters**: `Name; Other name`. One used in another parameter's formula is kept.
   - **Purge unused**: like Purge Unused, repeated until nothing more goes.
   You can save the rules (`.json`) to run them again on another folder.
2. Pick the folder of families (subfolders on or off; backup and archive folders are skipped)
   and untick any you want left alone.
3. Pick where results go: **another folder** (changed families saved there, unchanged ones copied
   as they are, subfolders kept, originals untouched) or **overwrite the originals** (each one is
   copied to `_backup_family_batch_<date>_<time>` in the families folder first).
4. **Check only** first: each family is opened and the report says what would change and why
   anything wouldn't (already there, name taken, not in this family...). Then run it again to
   make the changes. Families saved in another Revit version are skipped (use **Upgrade Files**
   first), and so is a family that's open in Revit.

The report (`family_batch_<date>_<time>.csv`) and the log go to Downloads. Revit may leave a
`.0001.rfa` backup next to an overwritten family; Upgrade Files and this tool skip those.

### Titleblocks
Two steps in each model: **load or update** the standard titleblock
family (sheets already using it update at once), then **move sheets** from the other families you
pick onto it.
1. Pick the standard titleblock **.rfa** (saved in Revit 2023). Its file name is the family name.
2. Pick the models (open model, folder, Forma, job file or linked models).
3. Choose where the list of titleblocks comes from: **look in the picked models first** (slower,
   complete) or **the model that's open** (copies such as `Name 3` in other models are added
   automatically).
4. Tick the titleblock families to replace. Numbered copies of the standard (`Name1`, `Name 2`,
   `Name (2)`) are ticked for you; consultant or client titleblocks are not. Untick anything to
   leave alone.
5. If some of those titleblocks have a type with no same-named type in the standard (for example
   the standard has `Border` and `Cover` and the old one has `MBI`), choose where they go: all to
   one standard type, one at a time, or leave them (reported).
6. Pick whose **type parameter values** win when the family reloads (the .rfa's or the model's),
   and whether to **delete the replaced families** once nothing uses them.
7. **Check only** first, then **Update the models**. Each sheet's titleblock moves to the type you
   mapped it to, or else the standard type with the same name; anything left is reported, not guessed.

The window shows, per model, how many sheets were **updated with the family** (they already used
it, so they changed when it reloaded) and how many were **moved** to it, then lists the moved
sheets to check by eye. The report (`titleblocks_<date>_<time>.csv`, one row per sheet) and the log
go to Downloads; filter its Action column on *updated with family* and *moved* for every affected
sheet. The window also lists what needs a look: titleblocks not picked, no matching type, checked out by someone,
sheets with no titleblock or with two.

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

### Upgrade QA
Checks what a Revit upgrade changed. Run it once on the models before the upgrade and once on
the upgraded models, then compare the two runs. Read-only: models are opened detached with
**all worksets open** (so every element loads), read and closed without saving.
1. **Audit models**: pick the models (same choices as Standards Audit) and where runs go. A new
   `UpgradeQA_<date>_<time>` folder gets one `.json` per model and `run.json`. With the open
   model, close it first if it has closed worksets: their elements would read as missing.
2. After the second audit you're asked **Compare this run with an earlier run now?** Or later:
   **Compare two audit runs**, pick the folder, then the later and the earlier run. Models pair
   by name with the Revit year ignored (`..._2023_ARCH` with `..._2026_ARCH`).
3. A `UpgradeCompare_<date>_<time>` folder (next to the later run) gets `upgrade_qa.html` (opens
   automatically; filter by Model, Area and Level), `upgrade_findings.csv` (every difference),
   `upgrade_summary.csv` (instances by category and type) and `upgrade_counts.csv`.

What's compared: family instances (model families), dimensions, tags and text notes, matched by
element (UniqueId): missing, new, moved, changed; element counts per category (walls, floors and
other system families too); sheets and viewport positions; every schedule cell; room, area and
space values; links and shared coordinates; warning types. The usual Links and Coordinates
findings also run on the later run.
**Problem**: anything missing, moved or changed. Tolerance is 0.001 ft (about 1/64") and 0.001°.
**Check**: new elements, more elements, new warning types, and room/area/volume changes (Revit's
room calculation changed, so those are expected: the difference is shown so you can judge it).
**Have every linked model loaded in both runs.** A tag or dimension on an element inside a link
reads differently when that link isn't loaded, so it can't be checked. If a link was loaded in one run and not the other, the
report says so (`Links loaded differently`) and those tags and dimensions are Check, not Problem.

---

## 6. Review panel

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
see [Model Audit's how-to](FirmToolsBeta.extension/docs/model-audit-howto.md#export-findings).
**Export results** downloads every record and exported setting for one chosen inventory as CSV,
including matching records and records beyond the dashboard's display limit.

### Links and Coordinates
Checks the links and shared coordinates of many models at once. Read-only, like Standards Audit,
except that it offers to pin unpinned links in the open model.
1. Pick the models (same choices as Standards Audit: open model, local folder, Forma folder,
   job file, or the models linked in the open model). Checking all of a project's models
   together gives the most: each link's placement is checked against that model's own coordinates.
2. Pick the **reference** model for coordinates (the ARCH model is suggested).
3. Pick where results go. A new `LinkCheck_<date>_<time>` folder gets `link_findings.csv`,
   `links.csv` (every link and placed copy), `coordinates.csv` (every model),
   `link_pinning.csv`, `links_and_coordinates.html`, a log and `errors.log`. The findings and
   coordinates also show in the pyRevit window; the HTML report opens automatically with
   filterable findings and links.
4. **Open model:** if any links aren't pinned, it lists them and asks **Pin them now?** Yes
   pins them (ones owned by someone else are skipped, with the owner named). It doesn't save:
   save or sync to keep the pins. Other models are opened detached, so their unpinned links are
   only listed (*Not changed*). Every unpinned link and what happened to it is in the Pinning
   table (window, HTML report and `link_pinning.csv`).

**Problem** (fix it): link not found, a cloud model linking a local/network file, a link on a C:
drive in a shared model, two copies of a link at the same spot, a model whose true north,
origin or elevation differs from the reference (every model shares its coordinates), or a cloud
model whose worksharing isn't really set up. That last one (it replaced the Link Health button)
is checked only on **the open model**: other cloud models are opened detached, which hides their
central model.
**Check** (look at it): unloaded, Attachment instead of Overlay, saved in an older Revit, loaded
but not placed, not pinned, not on its standard `Link_...` workset, not placed by shared
coordinates.

Links aren't loaded during the check (user worksets stay closed), so placement is checked
against the linked model's own record when it's in the same run, or against the loaded link
for the open model. Otherwise it says *Not checked*. Fix links with **Relink Active**, worksets
with **Linked Model Worksets**, old versions with **Upgrade Files**.

### Warnings
Revit's warnings, grouped by type, most common first, with what to do about the common ones
(duplicate instances, overlapping walls/floors/lines, room separation lines over walls, off axis,
unenclosed rooms, duplicate marks...). Read-only.
1. Pick the models (same choices as Standards Audit). **This open model only** is the one to
   use while fixing: choose a warning type, then select individual or multiple instances in
   a complete list labeled by category, name and Element ID.
2. Pick where results go. A `Warnings_<date>_<time>` folder gets `warning_types.csv` (one row
   per type, one count column per model), `warning_models.csv` (totals per model) and
   `warnings.csv` (every warning with its element ids), plus `warnings.html`. The HTML report
   opens automatically and has Model and Warning type filters for the every-warning detail.

### Batch Export
Exports from many models in one go, in your Revit (keep it running).
Read-only: models are opened detached with all worksets open, exported and closed unsaved.
1. **Set up an export** or **Load saved export settings**. Setting up:
   - Tick the formats: **PDF** and **DWG** export sheets; **IFC** and **NWC** export the model.
   - Which sheets: every sheet, or a sheet set by name. The list shows the open model's sets;
     each model then exports its own set with that name (a model without one is listed as
     failed in the report).
   - File names: sheet or Project Information parameters in braces, plus `{Model}` and `{Date}`,
     e.g. `{Project Number}_{Sheet Number} - {Sheet Name}`. Repeats get ` (2)`.
   - PDF: one per sheet, or one combined PDF per model; then one of the open model's PDF export
     setups (saved in Revit's Export PDF dialog: paper, quality, colour) or Revit's default.
     The file names always come from the pattern, not the setup's naming rule.
   - DWG: one of the open model's export setups, or Revit's default (views are merged, so no
     xref per viewport).
   - Each model needs the PDF and DWG setups with the same names; a model without one is listed
     as failed for that format, and the other formats carry on.
   - The output folder, and whether each model gets its own folder. Save the settings to run
     the same export again.
2. Pick the models (same choices as Standards Audit) and confirm.

`batch_export_report.csv` in the output folder lists every file and anything that failed.
NWC needs the Navisworks exporter installed.

**Overnight:** after picking the models, choose **Schedule it** instead of **Export now**:
1. Give the job a name, pick **Once**, **Every night** or **Every week** (and the day), and a
   start time (24-hour, e.g. `22:00`).
2. Confirm. A Windows Task Scheduler task is made under your login. At that time Revit starts by
   itself (pyRevit's `pyrevit run`), exports and closes. Say **Yes** to a test run now to check it.
3. For it to run: leave the PC on and stay signed in to Windows (locked is fine; the task can
   wake it from sleep). Forma models need you signed in to Autodesk. Models open from their saved
   files, so sync first.
4. **Scheduled exports** (the third choice when you start the button) lists the jobs with their
   next and last run: run one now, open its folder (`last_run_log.txt`), or remove it.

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

The lists live in `FirmToolsBeta.extension/lib/formadeploy/config.py`.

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
| **Blocked, skipped:** name isn't `PN######_...` | Only that model is skipped; the rest deploy. Rename the file to the firm format (or pick its discipline), then **Resume Job**. |
| **Stops the run:** is Revit 20XX; this is Revit 20YY | Run the tool in that newer Revit version. |
| **Stops the run:** more than one ARCH model | Keep one per discipline (per building); untick the extra one. |
| "Close these models in Revit first" | Close them and run again. |
| **needs attention** in the result | Cloud worksharing couldn't be confirmed. Check it in Revit, then Resume Job and say Yes to retry. |
| "Need at least two .rvt models" (Link Models) | The folder has fewer than two models (templates aren't read). Pick the folder with the project's `.rvt` models. |
| A link wasn't relinked | It may point to another project, or match more than one model. Check the preview notes, or use **Relink Active**. |
| Shared Parameters: "a different parameter named ... is already in the model" | The model has its own parameter with that name. Decide which one to keep and fix it by hand (Manage → Project Parameters). |
| Shared Parameters: "The setup's shared parameter file isn't there" | The file moved or you're on another PC. Pick it; parameters are matched by GUID. |
| Upgrade Files: "already exists in the output folder" | Pick an empty output folder, or delete the old upgraded copy. |
| The buttons don't appear | pyRevit → Reload. Check the repo folder is in Custom Extension Directories. Button scripts are named `script.py.py` on purpose; don't rename them. |

Anything else: copy the exact error text into [TESTING.md](TESTING.md) under a new dated
entry, or send it to the Digital Delivery team.
