# -*- coding: utf-8 -*-
"""Batch Export: export one open model's sheets (PDF, DWG) and the model itself (IFC,
NWC) by exportplan settings. Revit API. Exporting never changes the model.

PDF uses Revit's own PDF export (2022+) with a saved PDF export setup (its paper, quality,
colour and so on) or Revit's default: one sheet at a time with Combine on, so the file is
named exactly; or all sheets in one combined file. Our file name always wins over the setup's
naming rule. DWG uses a named export
setup (or Revit's default) with merged views (no xref per viewport). IFC is exported
inside a transaction that's rolled back (the IFC exporter needs one). NWC needs the
Navisworks exporter installed.
"""
import datetime
import os

from Autodesk.Revit.DB import (BaseExportOptions, DWGExportOptions, ElementId,
                               FilteredElementCollector, IFCExportOptions, Transaction,
                               ViewSheet, ViewSheetSet)

from . import exportplan as ep
from . import shared  # noqa: F401
from .csvio import to_text
from formadeploy.revit_utils import element_name


def _try(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _ids(element_ids):
    from System.Collections.Generic import List
    out = List[ElementId]()
    for i in element_ids:
        out.Add(i)
    return out


# --- What's in the model -----------------------------------------------------------------
def sheet_set_names(doc):
    return sorted((to_text(element_name(s)) for s in
                   FilteredElementCollector(doc).OfClass(ViewSheetSet)), key=lambda n: n.lower())


def dwg_setup_names(doc):
    return sorted(to_text(n) for n in _try(lambda: BaseExportOptions.GetPredefinedSetupNames(doc),
                                           []))


def _pdf_setups(doc):
    """The model's saved PDF export setups (Revit 2022+): {name: ExportPDFSettings}."""
    from Autodesk.Revit.DB import ExportPDFSettings
    return dict((to_text(element_name(s)), s) for s in
                FilteredElementCollector(doc).OfClass(ExportPDFSettings))


def pdf_setup_names(doc):
    return sorted(_try(lambda: _pdf_setups(doc), {}).keys(), key=lambda n: n.lower())


def sheets(doc, set_name):
    """Printable sheets: those in the named sheet set, or every sheet. Sorted by number.
    Raises if the set isn't in this model."""
    if set_name:
        for s in FilteredElementCollector(doc).OfClass(ViewSheetSet):
            if to_text(element_name(s)).lower() == set_name.lower():
                views = [v for v in s.Views if isinstance(v, ViewSheet)]
                break
        else:
            raise Exception(u"no sheet set named '{0}'".format(set_name))
    else:
        views = list(FilteredElementCollector(doc).OfClass(ViewSheet))
    out = [v for v in views if not _try(lambda: v.IsPlaceholder, False)
           and not _try(lambda: v.IsTemplate, False)]
    return sorted(out, key=lambda v: to_text(v.SheetNumber).lower())


def _param_text(p):
    if p is None or not p.HasValue:
        return None
    return _try(lambda: p.AsString()) or _try(lambda: p.AsValueString())


def _values(element, names):
    out = {}
    for n in names:
        v = _param_text(_try(lambda: element.LookupParameter(n)))
        if v is not None:
            out[n] = to_text(v)
    return out


def common_values(doc, model_label, names):
    """Model-level values: {Model}, {Date}, and Project Information parameters."""
    out = _values(doc.ProjectInformation, names)
    out[u"Model"] = ep.model_file_name(model_label)
    out[u"Date"] = datetime.date.today().isoformat()
    return out


def sheet_items(doc, views, names):
    return [{"id": v.Id, "label": u"{0} - {1}".format(v.SheetNumber, v.Name),
             "values": _values(v, names)} for v in views]


# --- Exporting ---------------------------------------------------------------------------
def pdf_options(doc, setup):
    """PDFExportOptions from the named setup (matched ignoring case), or Revit's default.
    Raises if the setup isn't in this model."""
    from Autodesk.Revit.DB import PDFExportOptions
    if not setup:
        return PDFExportOptions()
    for name, s in _try(lambda: _pdf_setups(doc), {}).items():
        if name.lower() == setup.lower():
            return s.GetOptions()
    raise Exception(u"no PDF export setup named '{0}'".format(setup))


def _named(opts, name):
    opts.Combine = True
    opts.FileName = name
    return opts


def export_pdf_sheet(doc, folder, item, opts):
    doc.Export(folder, _ids([item["id"]]), _named(opts, item["name"]))
    return os.path.join(folder, item["name"] + u".pdf")


def export_pdf_combined(doc, folder, items, name, opts):
    doc.Export(folder, _ids([i["id"] for i in items]), _named(opts, name))
    return os.path.join(folder, name + u".pdf")


def _dwg_options(doc, setup):
    opts = None
    if setup:
        opts = _try(lambda: DWGExportOptions.GetPredefinedOptions(doc, setup))
        if opts is None:
            raise Exception(u"no DWG export setup named '{0}'".format(setup))
    opts = opts or DWGExportOptions()
    _try(lambda: setattr(opts, "MergedViews", True))
    return opts


def export_dwg_sheet(doc, folder, item, opts):
    doc.Export(folder, item["name"], _ids([item["id"]]), opts)
    return os.path.join(folder, item["name"] + u".dwg")


def export_ifc(doc, folder, name):
    t = Transaction(doc, u"Batch Export: IFC")
    t.Start()
    try:
        doc.Export(folder, name, IFCExportOptions())
    finally:
        t.RollBack()
    return os.path.join(folder, name + u".ifc")


def export_nwc(doc, folder, name):
    from Autodesk.Revit.DB import (NavisworksExportOptions, NavisworksExportScope,
                                   OptionalFunctionalityUtils)
    if not OptionalFunctionalityUtils.IsNavisworksExporterAvailable():
        raise Exception(u"the Navisworks exporter isn't installed on this PC")
    opts = NavisworksExportOptions()
    opts.ExportScope = NavisworksExportScope.Model
    doc.Export(folder, name, opts)
    return os.path.join(folder, name + u".nwc")


def export_model(doc, target, settings, log):
    """Export one open model. Returns report rows (exportplan.REPORT_HEADERS)."""
    label = target["label"]
    formats = settings.get("formats") or []
    folder = settings["out_folder"]
    if settings.get("subfolder_per_model"):
        folder = os.path.join(folder, ep.model_file_name(label))
    if not os.path.isdir(folder):
        os.makedirs(folder)
    rows = []

    def attempt(fmt, sheet, do):
        try:
            path = do()
            rows.append([label, fmt, sheet, path,
                         u"exported" if os.path.exists(path) else
                         u"Revit said done, but the file isn't there"])
        except Exception as ex:
            rows.append([label, fmt, sheet, u"", u"failed: {0}".format(to_text(ex))])
            log.warn(u"{0} {1} {2}: {3}".format(label, fmt, sheet, to_text(ex)))

    if any(f in ep.SHEET_FORMATS for f in formats):
        try:
            views = sheets(doc, settings.get("sheet_set"))
            if not views:
                rows.append([label, u"", u"", u"", u"no sheets to export"])
        except Exception as ex:
            views = []
            rows.append([label, u"", u"", u"", u"failed: {0}".format(to_text(ex))])
        names = ep.tokens(settings.get("pattern"))
        items = ep.sheet_names(settings, sheet_items(doc, views, names),
                               common_values(doc, label, names))
        missing = sorted(set(m for i in items for m in i["missing"]))
        if missing:
            log.warn(u"{0}: no value for {1} on some sheets".format(label, u", ".join(missing)))
        if ep.PDF in formats and items:
            try:
                pdf = pdf_options(doc, settings.get("pdf_setup"))
            except Exception as ex:
                rows.append([label, ep.PDF, u"", u"", u"failed: {0}".format(to_text(ex))])
                pdf = None
            if pdf is not None and settings.get("combine_pdf"):
                name = ep.model_file_name(label, u" - " + (settings.get("sheet_set") or u"Sheets"))
                attempt(ep.PDF, u"{0} sheets".format(len(items)),
                        lambda: export_pdf_combined(doc, folder, items, name, pdf))
            elif pdf is not None:
                for it in items:
                    attempt(ep.PDF, it["label"],
                            lambda it=it: export_pdf_sheet(doc, folder, it, pdf))
        if ep.DWG in formats and items:
            try:
                opts = _dwg_options(doc, settings.get("dwg_setup"))
            except Exception as ex:
                rows.append([label, ep.DWG, u"", u"", u"failed: {0}".format(to_text(ex))])
                opts = None
            if opts is not None:
                for it in items:
                    attempt(ep.DWG, it["label"],
                            lambda it=it: export_dwg_sheet(doc, folder, it, opts))
    if ep.IFC in formats:
        attempt(ep.IFC, u"", lambda: export_ifc(doc, folder, ep.model_file_name(label)))
    if ep.NWC in formats:
        attempt(ep.NWC, u"", lambda: export_nwc(doc, folder, ep.model_file_name(label)))
    return rows
