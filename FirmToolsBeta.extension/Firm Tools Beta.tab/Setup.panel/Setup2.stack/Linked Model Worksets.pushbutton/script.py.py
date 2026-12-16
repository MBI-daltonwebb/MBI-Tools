# -*- coding: utf-8 -*-
"""Create LINK_<DISC> worksets and assign matching linked model instances."""
__title__ = "Link Worksets"
__author__ = "Digital Delivery"

from pyrevit import HOST_APP, forms, script

from modelsetup import shared  # noqa: F401 (puts formadeploy and modelaudit on the path)
from modelsetup import worksetplan
from modelaudit.ui import unique_labels
from formadeploy import config, revit_utils
from Autodesk.Revit.DB import (BuiltInParameter, FilteredElementCollector,
                               FilteredWorksetCollector, RevitLinkInstance,
                               SubTransaction, Transaction, Workset, WorksetKind,
                               WorksetTable)

output = script.get_output()
doc = HOST_APP.doc


def stop(message):
    output.print_md(message)
    forms.alert(message, exitscript=True)


if doc is None or doc.IsFamilyDocument:
    stop("Open a project model or template first.")
if not doc.IsWorkshared:
    stop("This model is not workshared. Link worksets can only be created "
         "in a workshared model.")

host_disc = None
for model_name in (doc.Title, doc.PathName):
    if model_name:
        host_disc = worksetplan.host_discipline(model_name)
        if host_disc:
            break
if not host_disc:
    discipline_labels = {
        "ARCH": "Architecture",
        "ELECT": "Electrical",
        "FIRE": "Fire",
        "GEN": "General",
        "INT": "Interiors",
        "MECH": "Mechanical",
        "MP": "Mechanical / Plumbing (MP)",
        "PLUM": "Plumbing",
        "SITE": "Site",
        "STRU": "Structural",
        "ET": "Electrical / Telecom (ET)",
        "TELE": "Telecom",
    }
    choices = ["{0} - {1}".format(disc, discipline_labels[disc])
               for disc in config.DISCIPLINES]
    choice = forms.CommandSwitchWindow.show(
        choices,
        message="Couldn't determine the host discipline from '{0}'. Select this model's "
                "discipline so its own link workset can be omitted.".format(doc.Title),
                title="Firm Tools")
    if not choice:
        script.exit()
    host_disc = choice.split(" - ", 1)[0]
    output.print_md("Host discipline selected: **{0}**".format(choice))

instances = list(FilteredElementCollector(doc).OfClass(RevitLinkInstance)
                 .WhereElementIsNotElementType())
links = []
by_id = {}
for instance in instances:
    link_type = doc.GetElement(instance.GetTypeId())
    label = revit_utils.element_name(link_type)
    element_id = revit_utils.id_value(instance.Id)
    links.append({"id": element_id, "label": label})
    by_id[element_id] = instance

assignments, unrecognized, same_discipline = worksetplan.plan_instances(links, host_disc)
workset_names = sorted(set(worksetplan.preferred_worksets(host_disc) +
                           [a["workset"] for a in assignments]))
to_create = [name for name in workset_names
             if WorksetTable.IsWorksetNameUnique(doc, name)]
counts = dict((name, 0) for name in workset_names)
for assignment in assignments:
    counts[assignment["workset"]] += 1

say = output.print_md
say("## Linked Model Worksets: {0}".format(doc.Title))
say("Worksets to create: {0}".format(", ".join(to_create) or "none"))
say("Linked instances to assign:")
if not assignments:
    say("- none")
for name in workset_names:
    if counts[name]:
        say("- **{0}**: {1} instance(s)".format(name, counts[name]))
if unrecognized:
    say("Not assigned (discipline not recognized):")
    for label in unique_labels([link.get("label", "") for link in unrecognized]):
        say("- {0}".format(label or "(unnamed link)"))
if same_discipline:
    say("Not assigned (same discipline as host, {0}):".format(host_disc))
    for label in unique_labels([link.get("label", "") for link in same_discipline]):
        say("- {0}".format(label or "(unnamed link)"))

if not forms.alert(
        "Create {0} preferred link workset(s) for this discipline, excluding {1}, "
        "and assign recognized linked models?\n\nChanges will be saved. If workshared, pending "
        "changes in this document will also be synced and ownership relinquished."
        .format(len(to_create), host_disc), yes=True, no=True):
    script.exit()

try:
    if to_create:
        transaction = Transaction(doc, "Create linked model worksets")
        transaction.Start()
        try:
            for name in to_create:
                Workset.Create(doc, name)
            transaction.Commit()
        except Exception:
            if transaction.HasStarted() and not transaction.HasEnded():
                transaction.RollBack()
            raise

    worksets = dict((ws.Name, ws) for ws in
                    FilteredWorksetCollector(doc).OfKind(WorksetKind.UserWorkset))
    move_transaction = Transaction(doc, "Assign linked model worksets")
    move_transaction.Start()
    moved, already, failed = [], [], []
    try:
        for assignment in assignments:
            label = assignment["label"] or "(unnamed link)"
            subtransaction = SubTransaction(doc)
            subtransaction.Start()
            try:
                instance = by_id[assignment["id"]]
                parameter = instance.get_Parameter(BuiltInParameter.ELEM_PARTITION_PARAM)
                workset = worksets[assignment["workset"]]
                if parameter is None or parameter.IsReadOnly:
                    subtransaction.RollBack()
                    failed.append((label, "workset parameter is unavailable or read-only"))
                    continue
                target_id = int(revit_utils.id_value(workset.Id))
                if parameter.AsInteger() == target_id:
                    subtransaction.Commit()
                    already.append(label)
                elif parameter.Set(target_id):
                    subtransaction.Commit()
                    moved.append(label)
                else:
                    subtransaction.RollBack()
                    failed.append((label, "Revit did not accept the workset change"))
            except Exception as ex:
                if subtransaction.HasStarted() and not subtransaction.HasEnded():
                    subtransaction.RollBack()
                failed.append((label, "{0}: {1}".format(type(ex).__name__, ex)))
        move_transaction.Commit()
    except Exception:
        if move_transaction.HasStarted() and not move_transaction.HasEnded():
            move_transaction.RollBack()
        raise
except Exception as ex:
    stop("Could not create or assign linked model worksets: {0}: {1}".format(
        type(ex).__name__, ex))

problem = (revit_utils.save_and_relinquish(doc, config.SYNC_COMMENT)
           if to_create or moved else None)
say("## Result")
say("- Worksets created: {0}".format(", ".join(to_create) or "none"))
say("- Instances moved: {0}".format(len(moved)))
say("- Already on the right workset: {0}".format(len(already)))
changed = bool(to_create or moved)
if not changed:
    say("- No changes were needed; the model was not saved or synced.")
if failed:
    say("- Failed assignments: {0}".format(len(failed)))
    for label, reason in failed:
        say("  - {0}: {1}".format(label, reason))
if problem:
    say("**Save/sync problem:** {0}".format(problem))
    forms.alert("Workset changes are still in the open model, but could not be persisted. "
                "The model was left open.\n\n{0}".format(problem),
                title="Linked Model Worksets")
elif changed:
    if revit_utils.is_local_central(doc):
        persisted = "Saved to the local central; ownership relinquished."
    elif doc.IsWorkshared:
        persisted = "Synced with central; ownership relinquished."
    else:
        persisted = "Saved."
    say("- **{0}**".format(persisted))
    forms.alert("{0} linked instance(s) moved; {1} already assigned; {2} failed.\n\n{3}\n"
                "The model remains open."
                .format(len(moved), len(already), len(failed), persisted),
                title="Linked Model Worksets")
else:
    forms.alert("No changes were needed. The model remains open and was not synced.",
                title="Linked Model Worksets")
