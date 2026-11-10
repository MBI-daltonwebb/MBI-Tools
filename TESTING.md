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
- [ ] pyRevit `TemplateListItem` pre-ticking works in the building picker
- [ ] Linked models outside the folder: the list appears, ticked ones upload and relink, unticked ones keep their local link

---

## Template
### YYYY-MM-DD: <what was tested>
- Revit / pyRevit version:
- Models used:
- Result: worked / failed / partly
- Error text (copy exactly):
- Notes / next step:
