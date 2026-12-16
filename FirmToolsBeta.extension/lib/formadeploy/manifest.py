# -*- coding: utf-8 -*-
"""The job file: the one record of a deployment. Pure Python; unit-tested.

The job is written after every model, so a crashed or cancelled run can be
resumed: uploaded models are not uploaded twice, and link rebuilding picks up
where it stopped.

Each model has a key: its discipline, or building/discipline on
multi-building projects (e.g. "BLDA/ARCH"). Each building has its own Forma
folder in job["folders"]; "" is the folder for models without a building.
"""
import datetime
import io
import json
import ntpath
import os

from . import config, naming

JOB_VERSION = 2

LINK_MODE_REBUILD_SAME_BUILDING = "rebuild_same_building"

PENDING = "pending"      # not uploaded yet
UPLOADED = "uploaded"    # in the cloud, links not rebuilt yet
RELINKED = "relinked"    # done
FAILED = "failed"        # see "error"; has "cloud" if the upload worked
BLOCKED = "blocked"      # skipped: a problem with this model only (see "error"). Not
                         # uploaded or linked; no key or new name until Resume Job clears it (D86)


def folder_entry(project_id, folder_urn, label):
    return {"project_id": project_id, "folder_urn": folder_urn, "label": label}


def new_job(source_folder, folders, new_pn, new_name, new_year, hub_id=None, region=None,
            letters=False):
    """folders: {building code or "": folder_entry(...)}
    letters: new names end in one-letter codes; kept so Resume Job names a
    model that was blocked the same way."""
    return {
        "version": JOB_VERSION,
        "created": datetime.datetime.now().isoformat(),
        "hub_id": hub_id or config.HUB_ID,
        "region": region or config.REGION,
        "folders": folders,
        "source_folder": source_folder,
        "new": {"pn": new_pn, "name": new_name, "year": str(new_year)},
        "letters": bool(letters),
        "link_mode": LINK_MODE_REBUILD_SAME_BUILDING,
        "models": [],
    }


def folder_for(job, model):
    entry = job["folders"].get(model.get("bldg") or "")
    if entry is None:
        raise KeyError("No Forma folder for building '{0}'.".format(model.get("bldg") or "(none)"))
    return entry


def missing_folders(job):
    """Building codes used by models that have no Forma folder."""
    needed = set(m.get("bldg") or "" for m in active_models(job["models"]))
    return sorted(b for b in needed if b not in job["folders"])


def _version_int(value):
    try:
        return int(str(value).strip()[:4])
    except (TypeError, ValueError):
        return None


def _norm(path):
    return ntpath.normcase(ntpath.normpath(path or ""))


def needs_discipline(path):
    """True if the discipline can't be read from this file name, so the user
    has to pick it (or leave the model blocked)."""
    return naming.parse(path) is None and naming.discipline_suffix(path) is None


def discipline_choices(path):
    """Discipline codes to offer for a name that doesn't parse; best guess first."""
    guess = naming.discipline_in(path)
    choices = list(config.DISCIPLINES)
    if guess in choices:
        choices.remove(guess)
        choices.insert(0, guess)
    return choices


def is_blocked(model):
    return model.get("status") == BLOCKED


def active_models(models):
    """Models that take part in uploading and linking (blocked ones don't)."""
    return [m for m in models if not is_blocked(m)]


def label(model):
    """The new cloud name, or the source name while the model is blocked."""
    return model.get("new_name") or model.get("old_name") or ""


def _blocked_entry(a, bldg, new_pn, reason):
    return {
        "key": None,
        "disc": None,
        "source_disc": None,
        "bldg": bldg,
        "source_path": a["path"],
        "old_name": naming.base_name(a["path"]),
        "old_pn": None,
        "old_bldg": "",
        "new_pn": new_pn,
        "new_name": None,
        "source_version": a.get("version"),
        "workshared": bool(a.get("workshared")),
        "source_link_count": len(a.get("links", [])),
        "links": [],
        "status": BLOCKED,
        "cloud": None,
        "error": reason,
    }


def build_models(audited, new_pn, new_name, new_year, app_version=None, buildings=None,
                 letters=False, remove_existing_links=False):
    """Turn audit results into job entries.

    audited: [{"path", "version", "workshared", "links": [path, ...],
               "bldg": optional building name assigned by the user,
               "picked_disc": optional discipline the user picked for a name
                              that doesn't parse,
               "deploy_discs": optional output disciplines (MP/ET splits)}]
    buildings: the job's building names. Defaults to the assigned ones. Used
    to recognise a building in old names; if "bldg" is missing, the building
    is read from the old name (if any).
    letters: new names end in the one-letter code (..._2025_A) instead of ARCH.
    Returns (models, blocking, warnings). blocking stops the whole run (don't
    run if it isn't empty). A problem with one model only (a name without a
    discipline, an invalid discipline choice) doesn't: that model is in
    models with status BLOCKED and the reason in "error"; it isn't uploaded or
    linked until Resume Job clears it (D86).
    """
    models, blocking, warnings = [], [], []
    by_key, by_component = {}, {}
    host_ver = _version_int(app_version)
    known = list(buildings or []) + [a["bldg"] for a in audited if a.get("bldg")]

    for a in audited:
        fname = ntpath.basename(a["path"])
        parsed = naming.parse(a["path"], known)
        source_bldg = parsed.bldg if parsed is not None else ""
        bldg = naming.clean_building(a["bldg"] if "bldg" in a else source_bldg)

        # Whole-run stop: a cloud model can't be made from a newer file.
        src_ver = _version_int(a.get("version"))
        if host_ver and src_ver:
            if src_ver > host_ver:
                blocking.append("{0} is Revit {1}; this is Revit {2}. Run it in Revit {1} "
                                "or newer.".format(fname, src_ver, host_ver))
            elif src_ver < host_ver:
                warnings.append("{0} will be upgraded from Revit {1} to {2}.".format(
                    fname, src_ver, host_ver))

        # Problems with this model only: it's blocked, the rest still deploy.
        problem = None
        disc, old_pn, old_bldg = None, None, ""
        if parsed is None:
            picked = a.get("picked_disc")
            if picked and picked not in config.DISCIPLINES:
                problem = "discipline choice '{0}' isn't one of {1}.".format(
                    picked, ", ".join(config.DISCIPLINES))
            else:
                disc = picked or naming.discipline_suffix(a["path"])
                if disc is None:
                    problem = ("name isn't PN######_NAME[_BLDG]_YEAR_DISC with a known "
                               "discipline ({0}). Rename it or pick its discipline, then "
                               "Resume Job.".format(", ".join(config.DISCIPLINES)))
        else:
            disc = parsed.disc
            old_pn, old_bldg = parsed.pn, parsed.bldg

        deploy_discs = a.get("deploy_discs", [disc])
        if problem is None:
            allowed_discs = set([disc] + list(config.DISCIPLINE_COMPONENTS.get(disc, ())))
            if not isinstance(deploy_discs, (list, tuple)) or not deploy_discs:
                problem = "deployment discipline choice is invalid."
            elif any(output_disc not in allowed_discs for output_disc in deploy_discs):
                problem = "deployment discipline choice doesn't match {0}.".format(disc)
            elif len(set(deploy_discs)) != len(deploy_discs):
                problem = "deployment discipline choice contains duplicates."
        if problem is not None:
            models.append(_blocked_entry(a, bldg, new_pn, problem))
            continue

        if parsed is None:
            warnings.append(
                "{0}: non-standard source name; links are matched by exact path.".format(fname))
        elif parsed.junk:
            warnings.append("{0}: ignoring suffix '{1}'.".format(fname, "_".join(parsed.junk)))
        if len(deploy_discs) > 1:
            if remove_existing_links:
                warnings.append("{0}: split into {1}; existing links will be removed, then "
                                "same-building links will be rebuilt.".format(
                                    fname, ", ".join(deploy_discs)))
            else:
                warnings.append("{0}: split into {1}; links to this source may be ambiguous and "
                                "remain unchanged.".format(fname, ", ".join(deploy_discs)))

        for output_disc in deploy_discs:
            try:
                new_model_name = naming.build_name(new_pn, new_name, new_year, output_disc, bldg,
                                                   letter=letters)
            except naming.InvalidNameError as ex:
                blocking.append("{0}: {1}".format(fname, ex))
                continue

            key = naming.model_key(bldg, output_disc)
            entry = {
                "key": key,
                "disc": output_disc,
                "source_disc": disc,
                "bldg": bldg,
                "source_path": a["path"],
                "old_name": naming.base_name(a["path"]),
                "old_pn": old_pn,
                "old_bldg": old_bldg,
                "new_pn": new_pn,
                "new_name": new_model_name,
                "source_version": a.get("version"),
                "workshared": bool(a.get("workshared")),
                "source_link_count": len(a.get("links", [])),
                "links": [] if remove_existing_links else
                         [{"path": p} for p in a.get("links", [])],
                "status": PENDING,
                "cloud": None,
                "error": None,
            }
            by_key.setdefault(key, []).append(fname)
            for component in config.DISCIPLINE_COMPONENTS.get(output_disc, (output_disc,)):
                by_component.setdefault((bldg, component), []).append((output_disc, fname))
            models.append(entry)

    # Whole-run stops: the tool can't tell which model is the right one.
    for key in sorted(by_key):
        if len(by_key[key]) > 1:
            blocking.append("More than one {0} model: {1}. Keep one per discipline per "
                            "building.".format(key, ", ".join(by_key[key])))

    for (bldg, component), entries in sorted(by_component.items()):
        if len(set(disc for disc, _ in entries)) > 1:
            names = ", ".join(fname for _, fname in entries)
            blocking.append("Overlapping models for {0} in building '{1}': {2}.".format(
                component, bldg or "(none)", names))

    active = active_models(models)
    with_bldg = [m for m in active if m["bldg"]]
    if with_bldg and len(with_bldg) != len(active):
        names = ", ".join(m["old_name"] for m in active if not m["bldg"])
        warnings.append("Some models have a building code and some don't ({0}). Check that's "
                        "intended.".format(names))

    for m in active:
        host = m["old_name"]
        for link in m["links"]:
            if remove_existing_links:
                link["key"] = None
                continue
            lname = ntpath.basename(link["path"])
            target = match_link(models, link["path"], host=m)
            link["key"] = target["key"] if target else None
            if target is None:
                warnings.append("{0}: link '{1}' isn't part of this deployment (or matches more "
                                "than one model); it will be left as is.".format(host, lname))
            elif target is m:
                warnings.append("{0} links itself; that link will be left as is.".format(host))
                link["key"] = None

    return models, blocking, warnings


def job_letters(job):
    """Whether this job's names end in one-letter codes. Older jobs didn't
    store it, so it's read from the names of the models already planned."""
    if "letters" in job:
        return bool(job["letters"])
    return naming.uses_letters([m["new_name"] for m in active_models(job["models"])])


def _components(disc):
    return set(config.DISCIPLINE_COMPONENTS.get(disc, (disc,)))


def retry_blocked(job, model, audited, app_version=None):
    """Re-check one blocked model of a job (D86, used by Resume Job).

    audited: a fresh audit of its source file ({"path", "version", ...}, plus
    "picked_disc" / "deploy_discs" if the user picked them); the path can be
    a renamed file. The model keeps the building it was given.
    Returns (problem, warnings). problem None: the blocked entry is replaced
    by PENDING model(s), and finished models in the same building go back to
    UPLOADED so the next run adds links to the new model(s) both ways.
    Otherwise the model stays blocked with the new reason (and new path).
    Only changes the job dict; the caller saves it.
    """
    index = job["models"].index(model)
    others = [m for m in active_models(job["models"]) if m is not model]
    a = dict(audited)
    a["bldg"] = model.get("bldg") or ""
    new = job["new"]
    entries, blocking, warnings = build_models(
        [a], new["pn"], new["name"], new["year"], app_version=app_version,
        buildings=[b for b in job["folders"] if b], letters=job_letters(job),
        remove_existing_links=True)
    problems = list(blocking) + [e["error"] for e in entries if is_blocked(e)]
    if not problems:
        for e in entries:
            for o in others:
                if o.get("bldg", "") != e["bldg"]:
                    continue
                if o["key"] == e["key"]:
                    problems.append("This job already has a {0} model ({1}).".format(
                        e["key"], label(o)))
                elif _components(o["disc"]) & _components(e["disc"]):
                    problems.append("{0} overlaps {1} ({2}).".format(
                        e["disc"], o["disc"], label(o)))
    if problems:
        model["source_path"] = a["path"]
        model["old_name"] = naming.base_name(a["path"])
        model["error"] = " ".join(problems)
        return model["error"], warnings

    job["models"][index:index + 1] = entries
    names = ", ".join(e["new_name"] for e in entries)
    bldg = model.get("bldg") or ""
    for o in others:
        if o.get("bldg", "") == bldg and o["status"] == RELINKED:
            o["status"] = UPLOADED
            o["error"] = "Needs links to {0}.".format(names)
    return None, warnings


def blocked_models(job):
    return [m for m in job["models"] if is_blocked(m)]


def _identities(path, buildings):
    parsed = naming.parse(path, buildings)
    if parsed is None:
        return set()
    components = config.DISCIPLINE_COMPONENTS.get(parsed.disc, (parsed.disc,))
    return set((parsed.pn, parsed.name.upper(), parsed.bldg, disc) for disc in components)


def outside_links(audited, exists=os.path.isfile, skip=()):
    """Local .rvt links that point outside the audited set.

    Returns (found, missing): link paths that exist on disk and could be added
    to the deployment, and paths that can't be found. A link that is just an
    old path to a model we already have (same file name, or same number, name,
    building and discipline with a different year/suffix) isn't listed.
    Cloud links are ignored. skip: model paths the user chose not to deploy;
    links to them (by path or file name) aren't listed either.
    """
    known = [a.get("bldg") for a in audited if a.get("bldg")]
    have_paths = set(_norm(a["path"]) for a in audited) | set(_norm(p) for p in skip)
    have_names = set(naming.base_name(p).lower() for p in [a["path"] for a in audited] + list(skip))
    have_ids = set()
    for path in [a["path"] for a in audited] + list(skip):
        have_ids.update(_identities(path, known))
    found, missing, seen = [], [], set()
    for a in audited:
        for link in a.get("links", []):
            n = _norm(link)
            if n in seen or n in have_paths or not n.endswith(".rvt") or "://" in link:
                continue
            seen.add(n)
            if naming.base_name(link).lower() in have_names:
                continue
            if _identities(link, known) & have_ids:
                continue
            (found if exists(link) else missing).append(link)
    return found, missing


def _pick(hits, host):
    """One hit, or the one in the host's building; otherwise None (never guess)."""
    if len(hits) > 1 and host is not None:
        hits = [m for m in hits if m.get("bldg", "") == host.get("bldg", "")]
    return hits[0] if len(hits) == 1 else None


def match_link(models, link_path, host=None):
    """Find the job model a link should point to, or None.

    1. Exact source path: the most reliable, and the only way to tell apart
       same-named models from different building folders.
    2. Name: discipline, building and project number must match the model's
       old identity or its new one. Stops a link to another project's (or
       another building's) model being repointed to ours.
    One source model can be deployed to several buildings, so a path or name
    can match more than one model; then the one in the host's building wins.
    Still more than one match counts as no match: never guess.
    """
    models = active_models(models)
    target = _norm(link_path)
    by_path = [m for m in models if _norm(m["source_path"]) == target]
    if by_path:
        return _pick(by_path, host)

    known = [m.get("bldg") for m in models] + [m.get("old_bldg") for m in models]
    parsed = naming.parse(link_path, known)
    if parsed is None:
        return None
    hits = []
    link_components = set(config.DISCIPLINE_COMPONENTS.get(parsed.disc, (parsed.disc,)))
    for m in models:
        model_disc = m.get("disc", m["key"])
        model_components = set(config.DISCIPLINE_COMPONENTS.get(model_disc, (model_disc,)))
        if not (model_components & link_components):
            continue
        old = (m.get("old_pn"), m.get("old_bldg", ""))
        new = (m.get("new_pn"), m.get("bldg", ""))
        if (parsed.pn, parsed.bldg) in (old, new):
            hits.append(m)
    return _pick(hits, host)


def save(job, path):
    # ensure_ascii=False: with True, IronPython 2.7's json crashes on accented
    # characters (it tries to decode text that's already unicode). Written as UTF-8.
    text = json.dumps(job, indent=2, sort_keys=True, ensure_ascii=False)
    if not isinstance(text, type(u"")):
        text = text.decode("utf-8")
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    if os.path.exists(path):
        os.remove(path)
    os.rename(tmp, path)


def _migrate_v1(job):
    job["folders"] = {"": folder_entry(job.pop("project_id"), job.pop("folder_urn"),
                                       job.pop("folder_label", ""))}
    for m in job["models"]:
        m.setdefault("disc", m["key"])
        m.setdefault("bldg", "")
        m.setdefault("old_bldg", "")
    job["version"] = 2
    return job


def load(path):
    with io.open(path, "r", encoding="utf-8") as f:
        job = json.loads(f.read())
    if job.get("version") == 1:
        job = _migrate_v1(job)
    if job.get("version") != JOB_VERSION:
        raise ValueError("Job file version {0} isn't supported (expected {1}).".format(
            job.get("version"), JOB_VERSION))
    return job


def summary_rows(job):
    return [[m["old_name"], m["key"] or "-", m["new_name"] or "-", m["status"],
             m.get("error") or ""]
            for m in job["models"]]
