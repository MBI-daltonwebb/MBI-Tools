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
