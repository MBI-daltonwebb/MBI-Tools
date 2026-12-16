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
