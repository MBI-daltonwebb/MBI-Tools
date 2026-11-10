# -*- coding: utf-8 -*-
"""Autodesk Platform Services (APS) helpers for ACC folders.

Building folders can be created under a parent folder (create_folder, D24);
that needs the APS app's data:create scope. Ways to get a folder URN:
  1. parse_acc_url(): the user pastes the folder's address from Forma Docs.
     No setup needed.
  2. resolve_folder(): walk a path like "Project Files/01 WIP/Revit" with
     the Data Management API. Needs an APS app added to the ACC account
     (Account Admin > Custom Integrations) and a credentials file.

The .NET HTTP imports are inside functions so this module loads (and its
pure helpers can be tested) outside Revit.
"""
import base64
import io
import json
import os
import re

try:
    from urllib.parse import quote, unquote
except ImportError:  # IronPython 2.7
    from urllib import quote, unquote

from . import config

BASE_URL = "https://developer.api.autodesk.com"
_GUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_FOLDER_URN = r"urn:adsk\.wip[a-z]+:fs\.folder:[^&#\s]+"


class ApsError(Exception):
    pass


# --- Pure helpers ----------------------------------------------------------

def with_b(id_):
    id_ = id_.strip()
    return id_ if id_.lower().startswith("b.") else "b." + id_


def without_b(id_):
    id_ = id_.strip()
    return id_[2:] if id_.lower().startswith("b.") else id_


def clean_project_id(text):
    """Accept a bare GUID, 'b.<GUID>' or a whole ACC project URL."""
    m = re.search(_GUID, unquote(text or ""))
    if not m:
        raise ApsError("That doesn't contain a project ID (a GUID like "
                       "1a2b3c4d-....). Copy it from the project's ACC address.")
    return m.group(0)


def parse_acc_url(url):
    """Forma/ACC Docs folder address -> (project_id, folder_urn)."""
    text = unquote(unquote((url or "").strip()))
    pm = re.search(r"/projects/(?:b\.)?(" + _GUID + ")", text)
    fm = re.search(r"folderUrn=(" + _FOLDER_URN + ")", text)
    if not pm or not fm:
        raise ApsError("Couldn't find a project ID and folder in that link. Open the target "
                       "folder in Forma Docs and copy the whole address bar.")
    return pm.group(1), fm.group(1)


def split_path(folder_path):
    return [p.strip() for p in (folder_path or "").replace("\\", "/").split("/") if p.strip()]


def item_name(item):
    attrs = item.get("attributes", {})
    return attrs.get("displayName") or attrs.get("name") or ""


def find_child(items, name):
    wanted = name.strip().lower()
    for item in items:
        if item_name(item).strip().lower() == wanted:
            return item
    return None


def folder_body(name, parent_urn):
    """JSON:API body for creating an ACC folder under parent_urn."""
    return json.dumps({
        "jsonapi": {"version": "1.0"},
        "data": {
            "type": "folders",
            "attributes": {
                "name": name,
                "extension": {"type": "folders:autodesk.bim360:Folder", "version": "1.0"},
            },
            "relationships": {"parent": {"data": {"type": "folders", "id": parent_urn}}},
        },
    })


def _not_found(name, parent, items):
    names = sorted(item_name(i) for i in items)
    return "Folder '{0}' not found in {1}. Folders there: {2}".format(
        name, parent, ", ".join(names) if names else "(none)")


# --- HTTP (.NET) -----------------------------------------------------------

def _request(method, url, token=None, body=None, headers=None):
    import clr
    clr.AddReference("System")
    from System.IO import StreamReader
    from System.Net import (SecurityProtocolType, ServicePointManager, WebClient,
                            WebException)
    from System.Text import Encoding

    ServicePointManager.SecurityProtocol = (
        ServicePointManager.SecurityProtocol | SecurityProtocolType.Tls12)
    wc = WebClient()
    wc.Encoding = Encoding.UTF8
    if token:
        wc.Headers.Add("Authorization", "Bearer " + token)
    for k, v in (headers or {}).items():
        wc.Headers.Add(k, v)
    try:
        text = wc.DownloadString(url) if body is None else wc.UploadString(url, method, body)
    except WebException as ex:
        detail = ""
        if ex.Response is not None:
            try:
                detail = StreamReader(ex.Response.GetResponseStream()).ReadToEnd()
            except Exception:
                pass
        raise ApsError("APS request failed: {0}\n{1}\n{2}".format(url, ex.Message, detail))
    finally:
        wc.Dispose()
    return json.loads(text)


def load_credentials(path=None):
    path = path or config.APS_CREDENTIALS_FILE
    if not os.path.exists(path):
        raise ApsError("No APS credentials file at:\n{0}\n\nCreate it with "
                       "{{\"client_id\": \"...\", \"client_secret\": \"...\"}}, or use the "
                       "'Paste Forma folder link' option instead.".format(path))
    with io.open(path, "r", encoding="utf-8") as f:
        data = json.loads(f.read())
    try:
        return data["client_id"], data["client_secret"]
    except KeyError:
        raise ApsError("{0} needs both client_id and client_secret.".format(path))


def get_token(client_id, client_secret, scopes=("data:read",)):
    raw = "{0}:{1}".format(client_id, client_secret).encode("utf-8")
    basic = base64.b64encode(raw).decode("ascii")
    data = _request("POST", BASE_URL + "/authentication/v2/token",
                    body="grant_type=client_credentials&scope=" + quote(" ".join(scopes)),
                    headers={"Authorization": "Basic " + basic,
                             "Content-Type": "application/x-www-form-urlencoded"})
    return data["access_token"]


def _child_folders(project_id, folder_id, token):
    url = "{0}/data/v1/projects/{1}/folders/{2}/contents?filter[type]=folders".format(
        BASE_URL, with_b(project_id), quote(folder_id, safe=""))
    while url:
        page = _request("GET", url, token)
        for item in page.get("data", []):
            yield item
        url = ((page.get("links") or {}).get("next") or {}).get("href")


def find_child_folder(project_id, parent_urn, name, token):
    """URN of the subfolder called name (case-insensitive), or None."""
    hit = find_child(list(_child_folders(project_id, parent_urn, token)), name)
    return hit["id"] if hit else None


def create_folder(project_id, parent_urn, name, token):
    """Create a subfolder; returns its URN. Token needs the data:create scope."""
    url = "{0}/data/v1/projects/{1}/folders".format(BASE_URL, with_b(project_id))
    data = _request("POST", url, token, body=folder_body(name, parent_urn),
                    headers={"Content-Type": "application/vnd.api+json"})
    try:
        return data["data"]["id"]
    except (KeyError, TypeError):
        raise ApsError("Folder '{0}' was created but no ID came back: {1}".format(name, data))


def resolve_folder(project_id, folder_path, token, hub_id=None):
    """'Project Files/01 WIP/Revit' -> folder URN. Doesn't create folders."""
    parts = split_path(folder_path)
    if not parts:
        raise ApsError("The folder path is empty.")
    hub = with_b(hub_id or config.HUB_ID)
    url = "{0}/project/v1/hubs/{1}/projects/{2}/topFolders".format(
        BASE_URL, hub, with_b(project_id))
    top = _request("GET", url, token).get("data", [])
    current = find_child(top, parts[0])
    if current is None:
        raise ApsError(_not_found(parts[0], "the project's top level", top))
    walked = parts[0]
    for part in parts[1:]:
        kids = list(_child_folders(project_id, current["id"], token))
        nxt = find_child(kids, part)
        if nxt is None:
            raise ApsError(_not_found(part, "'" + walked + "'", kids))
        current = nxt
        walked += "/" + part
    return current["id"]
