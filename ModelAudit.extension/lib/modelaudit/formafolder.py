# -*- coding: utf-8 -*-
"""List the Revit cloud models in a Forma folder from its pasted link.

The link gives the project and folder IDs (Forma Deploy's parse_acc_url).
Revit can't list a folder, so the model IDs come from the APS Data
Management API: GET the folder's contents; each cloud Revit model's latest
version carries its projectGuid and modelGuid. Needs the APS app (and its
credentials file) that Forma Deploy's "folder path" option uses.

parse_contents() is pure and unit-tested; list_models() makes the calls.
"""
try:
    from urllib.parse import quote
except ImportError:  # IronPython 2.7
    from urllib import quote

from . import shared  # noqa: F401  (puts formadeploy on the path)
from formadeploy import aps, config

CLOUD_MODEL_TYPES = ("versions:autodesk.bim360:C4RModel",
                     "versions:autodesk.bim360:FDXModel")


def _attrs(entry):
    return entry.get("attributes") or {}


def parse_contents(page):
    """One page of folder contents -> (subfolders, models).
    subfolders: [{"id", "name"}]; models: [{"name", "project_guid", "model_guid"}].
    Files that aren't Revit cloud models (PDFs, DWGs, uploaded .rvt files) are skipped."""
    versions = {}
    for inc in page.get("included") or []:
        if inc.get("type") == "versions":
            versions[inc.get("id")] = inc
    folders, models = [], []
    for entry in page.get("data") or []:
        name = _attrs(entry).get("displayName") or _attrs(entry).get("name") or ""
        if entry.get("type") == "folders":
            folders.append({"id": entry.get("id"), "name": name})
            continue
        if entry.get("type") != "items":
            continue
        tip = (((entry.get("relationships") or {}).get("tip") or {}).get("data") or {}).get("id")
        version = versions.get(tip)
        if version is None:
            continue
        ext = _attrs(version).get("extension") or {}
        data = ext.get("data") or {}
        if ext.get("type") not in CLOUD_MODEL_TYPES:
            continue
        if not data.get("projectGuid") or not data.get("modelGuid"):
            continue
        models.append({"name": name, "project_guid": data["projectGuid"],
                       "model_guid": data["modelGuid"]})
    return folders, models


def _pages(project_id, folder_id, token):
    url = "{0}/data/v1/projects/{1}/folders/{2}/contents".format(
        aps.BASE_URL, aps.with_b(project_id), quote(folder_id, safe=""))
    while url:
        page = aps._request("GET", url, token)
        yield page
        url = ((page.get("links") or {}).get("next") or {}).get("href")


def list_models(link, recurse=False, token=None):
    """Pasted Forma folder link -> [{"name", "project_guid", "model_guid",
    "region", "folder"}], sorted by folder then name."""
    project_id, folder_urn = aps.parse_acc_url(link)
    if token is None:
        token = aps.get_token(*aps.load_credentials())
    out = []
    todo = [(folder_urn, "")]
    while todo:
        folder_id, label = todo.pop(0)
        for page in _pages(project_id, folder_id, token):
            subfolders, models = parse_contents(page)
            for m in models:
                m["region"] = config.REGION
                m["folder"] = label
                out.append(m)
            if recurse:
                for sf in subfolders:
                    todo.append((sf["id"], (label + "/" if label else "") + sf["name"]))
    return sorted(out, key=lambda m: (m["folder"].lower(), m["name"].lower()))
