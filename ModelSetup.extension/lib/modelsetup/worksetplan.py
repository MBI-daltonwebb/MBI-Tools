# -*- coding: utf-8 -*-
"""Plan preferred link worksets and assignments. Pure Python."""
from formadeploy import linkplan, naming
from formadeploy import config


def preferred_worksets(host_disc):
    """Preferred link worksets for a host, excluding its own discipline."""
    own = set(config.DISCIPLINE_COMPONENTS.get(host_disc, (host_disc,)))
    return [linkplan.link_workset(disc) for disc, _ in config.PREFERRED_LINK_WORKSETS
            if disc not in own]


def plan_instances(links, host_disc):
    """Split link records into assignments, unrecognized and same-discipline links.

    Each input has an "id" and a linked model "label". Assignments also include
    the inferred discipline and destination workset name.
    """
    own = set(config.DISCIPLINE_COMPONENTS.get(host_disc, (host_disc,)))
    assignments, unrecognized, same_discipline = [], [], []
    for link in links:
        disc = naming.discipline_of(link.get("label", ""))
        if disc in own:
            same_discipline.append(link)
        elif disc:
            assignments.append({
                "id": link["id"],
                "label": link["label"],
                "disc": disc,
                "workset": linkplan.link_workset(disc),
            })
        else:
            unrecognized.append(link)
    return assignments, unrecognized, same_discipline
