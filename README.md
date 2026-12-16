# Firm Tools Beta (pyRevit)

One pyRevit tab, **Firm Tools Beta**, with three panels: **Deploy**, **Setup** and **Review** (D97, D99).
All 22 buttons are visible during the test period; after testing they move into MBI Tools as three
drop-downs.

The Deploy tools (described below) upload local Revit models to Forma as workshared cloud models with new names.
It removes existing Revit links from the detached upload copies, then links
the selected cloud models within each building.
Built for a Digital Delivery Lead to run. See [PLAN.md](PLAN.md) for the design.

**Step-by-step guide for every button: [HOWTO.md](HOWTO.md).**

The Review tools (Model Audit: standards audit and comparison dashboard for local or Forma
models): [how-to](FirmToolsBeta.extension/docs/model-audit-howto.md),
[technical overview](FirmToolsBeta.extension/docs/model-audit-readme.md).

## Install
1. Install pyRevit.
2. pyRevit tab → Settings → Custom Extension Directories → add the folder that
   contains `FirmToolsBeta.extension` (this repo folder, or the tester copy below) → Save & Reload.
3. A **Firm Tools Beta** tab appears with the Deploy, Setup and Review panels.
4. Set `HUB_ID` in `FirmToolsBeta.extension/lib/formadeploy/config.py`.

## Tester copy
Testers don't need the repo. Publish the extension to a shared folder and have them add that
folder (the one that *contains* `FirmToolsBeta.extension`) in step 2. To publish or refresh it,
from the repo folder (D100):
```
python tools/publish_beta.py "<shared folder>" --dry-run   # see what would change
python tools/publish_beta.py "<shared folder>"             # publish (asks first)
```
Keep the shared folder's path short (e.g. `C:\FirmTools` or `S:\BIM\FirmTools`): Windows stops at
260 characters and pyRevit then silently drops buttons, starting with the stacked ones. The script
refuses a folder that's too deep. It makes the copy match the repo (new and changed files copied, removed ones deleted; caches, job
files, logs and credentials skipped) and writes `version.json` with the date and commit. Commit
first: it warns if the extension has uncommitted changes. Code fixes reach testers on their next
click; when buttons were added, moved or renamed, tell them to use **About / Update** (Beta
panel, far left) → **Reload now**. Don't add both the repo and the tester copy on the same computer: the tab
would load twice.

## Deploy buttons
| Button | What it does |
|---|---|
| **Deploy Models** | Pick a folder of local models → tick which models to deploy (all ticked; untick disciplines the project doesn't need) → enter the new PN and name (the year is this Revit's version) → pick the Forma folder → preview → upload all → rebuild same-building links. |
| **Resume Job** | Continue a run that stopped or had errors. Skips anything already done. |
| **Relink Active** | Relink the already-placed links in the open model using a job file. Keeps placement and overrides. |
| **Upgrade Files** | Upgrades local Revit templates (`.rte`) and models (`.rvt`) to this Revit version. Each file is opened and saved as a new file in an output folder (a Revit year in the name is changed); originals are never changed. Local files only. |
| **Link Models** | For models that were never linked (e.g. made separately from seed models): each model gets an Overlay link to every other model it doesn't link yet. Works on cloud models from a job file or on local models in a folder. You pick origin-to-origin or shared coordinates each run. |

### Link Models
- **Cloud (job file):** run after Deploy. Uses every uploaded model in the job. Links the
  models already had are skipped.
- **Local (folder):** the files are opened and saved in place. Deploy removes their existing
  links from its detached upload copies and rebuilds links between selected models in the same
  building; use this button separately when you want to link the local models.
- A link counts as "already there" if it points at the model by cloud ID, path or file
  name, so an old local link isn't duplicated (use Relink Active for those).
- Close the models first. Each host is synced (workshared) or saved, then closed.
- In a workshared model, each link goes on `LINK_<DISC>`; the workset is created if it's missing.
- Templates (`.rte`) aren't read.

## How it decides what's what
- Names must be `PN######_NAME[_BLDG]_YEAR_DISC` with DISC one of ARCH, ELECT, INT, MECH, PLUM, STRU, FIRE, TELE (`DISCIPLINES` in config.py; old `INTR` reads as INT, old `PLUMB` as PLUM). Older one-letter codes right after the year also work: `_A` ARCH, `_E` ELECT,
  `_I` INT, `_M` MECH, `_P` PLUM, `_S` STRU, `_F` FIRE, `_T` TELE.
- Deploy asks how new names end: full code (`..._2025_ARCH`) or one letter
  (`..._2025_A`). The style most of the old models use is offered first. Worksets always use
  the full code.
  Suffixes after the code (`_Central`, `_jsmith`) are ignored.
- The building name is optional and free-form (`LIBRARY`, `GYM`, `NORTH-TOWER`):
  letters, numbers and hyphens, with no underscores. They're entered for each job, and
  in a file name the word before the year counts as a building only if it's
  one of those names. Anything else stays part of the project name.
- Each model is identified by building + discipline (`LIBRARY/ARCH`), so there's one
  of each discipline per building.
- Deploy removes all existing links from its detached upload copies, then adds links only between
  selected models in the same building. Cross-building links and links to unticked or
  out-of-job models are not preserved. Older job files retain their original relink behavior.
- **Linked models outside the folder:** after reading the folder, Deploy lists any
  linked `.rvt` that lives elsewhere and that exists on disk. Tick the ones to deploy
  too; models named in the firm format are pre-ticked. Unticked or missing links are
  removed from the cloud copy. A link that's only an old path to a model already in
  the folder isn't listed.

## Multi-building projects
1. Deploy Models asks "Is this a multi-building project?"
2. Enter the building names (pre-filled from subfolder names, e.g. `...\LIBRARY\`).
   Spaces become hyphens: "North Tower" becomes `NORTH-TOWER`.
3. For each building, tick its models in a list. Each list starts fresh with every
   model, so one model (e.g. a set built from the same template) can go to several
   buildings: each tick becomes its own cloud model. Models are pre-ticked when the
   building name is in the old file name or the subfolder name. Every model must go
   to at least one building. A summary shows what goes where before you continue.
   Links go to the model in the host's own building.
4. Paste one Forma folder link per building. All the folders must be in the same Forma project.
5. New names become `PN123456_SANDBOX_LIBRARY_2025_ARCH`, and each model uploads to its building's folder.

The source folder can hold all models directly, or one subfolder per building.
Subfolders starting with `_` or containing backup/archive are skipped.
- Upload order doesn't matter: everything is uploaded first; each cloud model is
  opened and linked to the selected models in its own building.
- Models from older Revit versions are upgraded when they're opened. Models
  from a newer version block the run.

## Worksharing check (the problem with the old tool)
After each upload the tool checks that the model is workshared AND that its
central model is the cloud model itself. If not, it tries
`EnableCloudWorksharing()`, then proves the result with a sync. If the model
still isn't right, it's marked **needs attention** and isn't relinked, so a
half-set-up model never goes out silently.

## Picking the Forma folder
- **Paste Forma folder link** (no setup): open the folder in Forma Docs and copy the address bar.
- **Project ID + folder path**: needs an APS app added to the account (Account
  Admin → Custom Integrations) and `%APPDATA%\FormaDeploy\aps_credentials.json`
  containing `{"client_id": "...", "client_secret": "..."}`.

## Files written to Downloads
- `<Project>_forma_deploy_<timestamp>_job.json`: the job record, saved after every model. This
  is what Resume uses.
- `<Project>_forma_deploy_<timestamp>_log.txt`: the run log; its path is saved in the job file.
  Resume Job and Link Models append to it.

The job pickers open in Downloads by default. You can browse elsewhere to open a legacy job file.

## First run: check on a SANDBOX project
These can't be confirmed without Revit and a real hub:
- [ ] The cloud name comes out as `PN..._ARCH` (not `.rvt.rvt` or missing `.rvt`).
      If it's wrong, flip `CLOUD_NAME_WITH_EXTENSION` in config.
- [ ] Workshared source models end up properly workshared in the cloud (Links and Coordinates on the open model shows no Cloud worksharing problem).
- [ ] A non-workshared source model ends up workshared in the cloud.
- [ ] Links keep their position, pinning and attachment/overlay type after relinking.
- [ ] An older-version model upgrades and uploads.
- [ ] Stopping Revit mid-run and using Resume Job finishes without re-uploading anything.

## Tests
The pure-Python parts (naming, job file, link parsing) have unit tests:
```
python -m unittest discover tests
```
