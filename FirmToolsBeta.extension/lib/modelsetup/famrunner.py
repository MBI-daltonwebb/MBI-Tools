# -*- coding: utf-8 -*-
"""Family Batch run: apply rules to a list of family files. No UI here.

Families saved in another Revit version are skipped (Upgrade Files first): opening
them here would upgrade them. A family that's open in Revit is skipped too.
Output either goes to another folder (changed families saved there, unchanged ones
copied as they are, subfolders kept) or overwrites the originals after each is
copied to a backup folder.
"""
import ntpath
import os
import shutil
import traceback

from Autodesk.Revit.DB import SaveAsOptions

from . import famedit, famplan, params, shared  # noqa: F401
from formadeploy import revit_utils, upgrader
from modelaudit.csvio import to_text


class _NoFile(object):
    def __enter__(self):
        return {}

    def __exit__(self, *exc):
        return False


def _open_paths(app):
    out = set()
    for d in app.Documents:
        try:
            if d.PathName:
                out.add(revit_utils.norm(d.PathName))
        except Exception:
            pass
    return out


def _makedirs(path):
    folder = ntpath.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)


def _save_copy(fdoc, dest):
    _makedirs(dest)
    opts = SaveAsOptions()
    opts.OverwriteExistingFile = True
    opts.MaximumBackups = 1
    fdoc.SaveAs(dest, opts)


def run(app, files, rules, src_root, out_root, backup_root, check_only, log,
        progress=None, cancelled=None):
    """out_root: save into this folder; None: overwrite the originals, each copied to
    backup_root first. Returns report rows (famplan.REPORT_HEADERS)."""
    here = to_text(app.VersionNumber)
    rows = []
    adding = bool(rules.get("add")) and not check_only
    sp_file = params.SharedParameterFile(app, rules["sp_file"]) if adding else _NoFile()
    with revit_utils.SuppressWarnings(app), sp_file as definitions:
        for i, path in enumerate(files, 1):
            label = ntpath.relpath(path, src_root) if path.lower().startswith(
                src_root.lower()) else ntpath.basename(path)
            if cancelled and cancelled():
                log.warn(u"Cancelled; {0} famil(ies) not done.".format(len(files) - i + 1))
                break
            if progress:
                progress(i, len(files), label)
            version = upgrader.file_info(path).get("version")
            if version and version != here:
                msg = u"saved in Revit {0}; upgrade it first (Upgrade Files)".format(version)
                log.warn(u"{0}: skipped, {1}".format(label, msg))
                rows.append([label, u"", u"", u"", u"skipped: " + msg, u"not opened"])
                continue
            if revit_utils.norm(path) in _open_paths(app):
                log.warn(u"{0}: skipped, it's open in Revit".format(label))
                rows.append([label, u"", u"", u"", u"skipped: open in Revit; close it first",
                             u"not opened"])
                continue
            fdoc = None
            try:
                fdoc = app.OpenDocumentFile(path)
                actions = famplan.plan(rules, famedit.family_params(fdoc))
                if check_only:
                    saved = u"check only"
                else:
                    made = famedit.apply(fdoc, actions, rules, definitions) \
                        if famplan.has_changes(actions) else 0
                    if out_root:
                        dest = famplan.mirrored_path(path, src_root, out_root)
                        if made:
                            _save_copy(fdoc, dest)
                            saved = u"saved to the output folder"
                        else:
                            fdoc.Close(False)
                            fdoc = None
                            _makedirs(dest)
                            shutil.copy2(path, dest)
                            saved = u"no changes; copied as it is"
                    elif made:
                        backup = famplan.mirrored_path(path, src_root, backup_root)
                        _makedirs(backup)
                        shutil.copy2(path, backup)
                        fdoc.Save()
                        saved = u"saved (original in the backup folder)"
                    else:
                        saved = u"no changes"
                for a in actions:
                    if a.get("result", u"").startswith(u"failed"):
                        log.warn(u"{0}: {1} {2}: {3}".format(label, a["kind"], a["name"],
                                                             a["result"]))
                log.info(u"{0}: {1}".format(label, saved))
                rows.extend(famplan.report_rows(label, actions, saved))
            except Exception as ex:
                log.error(u"{0}: {1}\n{2}".format(label, to_text(ex),
                                                  to_text(traceback.format_exc())))
                rows.append([label, u"", u"", u"", u"failed: {0}".format(to_text(ex)),
                             u"not saved"])
            finally:
                if fdoc is not None:
                    try:
                        fdoc.Close(False)
                    except Exception:
                        pass
    return rows
