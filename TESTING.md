# Testing log

Newest entry at the top. One entry per test session at work. Keep it short:
what was run, what happened, the exact error text, and what to try next.

## Open checks (Forma Deploy): unverified until tested in Revit
- [ ] Cloud name: `.rvt` added or not (`CLOUD_NAME_WITH_EXTENSION`)
- [ ] Workshared source ends up properly workshared in the cloud (Link Health = OK)
- [ ] Non-workshared source ends up workshared in the cloud
- [ ] Links keep position, pinning and overlay/attachment after relink
- [ ] Older-version model upgrades and uploads
- [ ] Resume Job after a stopped run doesn't re-upload
- [ ] Multi-building: models go to the right building folder; cross-building links relink
- [ ] Create building folders: subfolders appear under the parent; existing ones are reused
      (needs the APS app with data:create; 2-legged folder creation in ACC is unverified)
- [ ] Multi-building: one model ticked for two buildings uploads twice; each copy links its own building
- [ ] pyRevit `TemplateListItem` pre-ticking works in the building picker
- [ ] Deploy model picker: unticked models aren't uploaded; links to them stay local
- [ ] Create Models: template → workshared central with the right worksets (default workset = discipline)
- [ ] Create Models: enabling worksharing after the first save, then saving as central, works
- [ ] Create Models / Link Models: links land on their LINK_<DISC> worksets
- [ ] Button icons show on the light and dark ribbon (`icon.png` / `icon.dark.png`)
- [ ] Link Models (cloud): links are added as Overlay and placed origin-to-origin; sync works
- [ ] Link Models (shared coordinates): what happens when the models don't share coordinates
- [ ] Link Models (local folder): saving a workshared central file opened directly works
- [ ] Link Models: an existing link isn't duplicated
- [ ] Linked models outside the folder: the list appears, ticked ones upload and relink, unticked ones keep their local link

---

### 2026-11-11: Multi-building assignment
- Result: failed. After assigning models to the first building, the next building only listed the
  last model left; the others had been assigned without being ticked.
- Cause: pyRevit's SelectFromList returns ticked rows AND the highlighted row (the last one clicked).
- Fix (unverified): every checklist now reads the ticked boxes only (`formadeploy/ui.py`). After
  assigning, Deploy shows a building summary to confirm.
- Follow-up: the same model often needs to go to several buildings. Each building's list now
  starts fresh with every model; one model ticked for two buildings becomes two cloud models,
  and links go to the copy in the host's own building.
- Next: pull, run Deploy with several buildings using the same models; check the summary,
  the cloud names per building folder, and that each copy links within its own building.

### 2026-11-10: First run, relink stage
- Result: partly. Upload ran; relinking failed for each model.
- Error text: `Relink failed: Name`
- Cause: in pyRevit IronPython, `RevitLinkType.Name` raises `AttributeError: Name`. The crash happened
  before any link matching.
- Fix (unverified): `revit_utils.element_name()` falls back to `Element.Name.__get__` and type-name
  parameters. A link that can't be read now fails only that link. Errors now include the exception type.
- Next: pull, then use Resume Job on the same job file (uploads are kept; only relink reruns).

## Template
### YYYY-MM-DD: <what was tested>
- Revit / pyRevit version:
- Models used:
- Result: worked / failed / partly
- Error text (copy exactly):
- Notes / next step:
