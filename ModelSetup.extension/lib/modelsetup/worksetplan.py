# -*- coding: utf-8 -*-
"""Plan preferred link worksets and assignments. Pure Python."""
import re

from formadeploy import linkplan, naming
from formadeploy import config


def host_discipline(model_name):
    """Discipline from the host name, allowing a final one-letter suffix.

    The active workset command may be run in host files named with a final
    discipline letter but without the year token used by standard model names.
    """
    disc = naming.discipline_of(model_name)
    if disc:
        return disc
    stem = naming.base_name(model_name)
    suffix = re.split(r"[^A-Za-z0-9]+", stem)[-1]
    return naming.normalize_discipline(suffix) if len(suffix) == 1 else None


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
