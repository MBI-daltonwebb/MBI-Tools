# -*- coding: utf-8 -*-
"""Small pyRevit UI helpers shared by the buttons."""
from pyrevit import forms


def _is_checked(item):
    for attr in ("state", "checked"):
        try:
            return bool(getattr(item, attr))
        except Exception:
            pass
    return False


def _value(item):
    try:
        return item.unwrap()
    except Exception:
        return getattr(item, "item", item)


FULL_CODE = "Full code (..._2025_ARCH)"
ONE_LETTER = "One letter (..._2025_A)"


def pick_letters(prefer_letters=False):
    """Ask how new names end. True = one letter, False = full code, None = cancelled.
    The style the old models use is listed first."""
    options = [ONE_LETTER, FULL_CODE] if prefer_letters else [FULL_CODE, ONE_LETTER]
    choice = forms.CommandSwitchWindow.show(
        options, message="How should the discipline be written at the end of the new names?",
        title="Firm Tools")
    if not choice:
        return None
    return choice == ONE_LETTER


LEAVE_BLOCKED = "Leave it blocked (rename it, then Resume Job)"


def pick_discipline(label, choices):
    """Discipline for a model whose name doesn't parse (D86).
    Returns a code from choices, "" to leave the model blocked, None if cancelled."""
    choice = forms.CommandSwitchWindow.show(
        list(choices) + [LEAVE_BLOCKED],
        message="The discipline can't be read from this name. Pick it (best guess first), "
                "or leave the model blocked: the rest still deploy.\n\n{0}".format(label),
        title="Firm Tools")
    if not choice:
        return None
    return "" if choice == LEAVE_BLOCKED else choice


_SPLITS = {
    "ET": [("One combined ET model", ["ET"]),
           ("Separate ELECT and TELE models", ["ELECT", "TELE"])],
    "MP": [("One combined MP model", ["MP"]),
           ("MECH only", ["MECH"]),
           ("PLUM only", ["PLUM"]),
           ("Separate MECH and PLUM models", ["MECH", "PLUM"])],
}


def pick_split(label, disc):
    """Output disciplines for a combined ET/MP source. [disc] for any other
    discipline (no question); None if cancelled."""
    options = _SPLITS.get(disc)
    if not options:
        return [disc]
    choice = forms.CommandSwitchWindow.show(
        [text for text, _ in options],
        message="How should this {0} template be deployed?\n\n{1}".format(disc, label),
        title="Firm Tools")
    for text, discs in options:
        if choice == text:
            return list(discs)
    return None


def pick_checked(labels, checked, title, button_name):
    """Checklist. Returns the TICKED labels, or None if the window was closed.

    pyRevit's SelectFromList also returns rows that are merely highlighted
    (the last row clicked), even when their box is unticked. That silently
    pulled extra models into a building, so read the checkboxes instead.
    """
    if checked is True or checked is False:
        checked = [checked] * len(labels)
    items = [forms.TemplateListItem(l, checked=bool(c)) for l, c in zip(labels, checked)]
    result = forms.SelectFromList.show(items, multiselect=True, title=title,
                                       button_name=button_name)
    if result is None:
        return None
    return [_value(it) for it in items if _is_checked(it)]
