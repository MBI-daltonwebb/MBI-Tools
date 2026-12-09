# -*- coding: utf-8 -*-
"""Plan moves of bound shared parameters to one Properties palette group."""


def plan(parameters, current_groups, target_group, target_label):
    """Return one action per selected parameter: move, already there, or missing."""
    actions = []
    target_key = (target_label or u"").strip().lower()
    for parameter in parameters:
        guid = parameter["guid"]
        current = current_groups.get(guid)
        if current is None:
            action = "missing"
        elif current[0] == target_group or \
                (current[1] or u"").strip().lower() == target_key:
            action = "already"
        else:
            action = "move"
        actions.append({"guid": guid, "name": parameter["name"], "action": action,
                        "current_group": current[1] if current else u"",
                        "target_group": target_label or u""})
    return actions
