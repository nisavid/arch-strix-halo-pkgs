#!/usr/bin/env python3
"""Rootless bubblewrap build root for generation-C package builds.

The root is assembled from package files, never from the host filesystem:

* foundation packages (for example the TheRock staging repo and the local
  output repo of the current wave) always win dependency resolution;
* the remaining userland comes from the host's sync databases, always at the
  sync-DB version; the host's package cache is only a download cache, used
  for a file whose sha256 matches its sync-DB entry;
* every package that a forbidden repo (for example the previous ROCm
  generation's repo) ships is refused from the host cache, so a stale
  /opt/rocm cannot leak in through a cached file.

Subcommands:

  resolve   read sync DBs (read only) and write a lock file
  fetch     download lock members that are missing locally, checked by sha256
  populate  extract a lock into a fresh root and record file ownership
  add       extract built package files into an existing root
  remove    delete a package's files from the root (e.g. a replaced stand-in)
  publish   copy built package files into a local repo and run repo-add
  enter     run a command inside the root with bubblewrap, under a memory
            limit of its own (ROOT [flags] -- CMD...)
  verify    check root ownership, forbidden sources, the ROCm version and
            that every ELF's DT_NEEDED entries resolve inside the root
  probe     build and run the HIP/CMake/makepkg no-leak probes in the root

Nothing here needs root, sudo or pacman -S/-U/-Sy, and nothing writes to the
host's pacman state. See docs/maintainers/c-build-root.md.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

LOCK_SCHEMA = 1
STATE_DIR = ".ashp-root"
MANIFEST = "manifest.json"
FILES_DIR = "files"
DATA_DIR = Path(__file__).resolve().parent / "buildroot"
DEFAULT_MAKEPKG_CONF = DATA_DIR / "makepkg.conf"
PROBE_DIR = DATA_DIR / "probe"
DEFAULT_ALLOWLIST = DATA_DIR / "needed-allow.toml"
PKG_METADATA = (".PKGINFO", ".BUILDINFO", ".MTREE", ".INSTALL", ".CHANGELOG")
ROOT_PATH = "/usr/local/sbin:/usr/local/bin:/usr/bin:/opt/rocm/bin"

DEP_RE = re.compile(r"^([^<>=]+)(?:(<=|>=|<|>|=)(.+))?$")


class BuildRootError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Version comparison (a port of libalpm's alpm_pkg_vercmp)
# ---------------------------------------------------------------------------


def _rpmvercmp(a: str, b: str) -> int:
    if a == b:
        return 0
    i = j = 0
    pi = pj = 0
    la, lb = len(a), len(b)
    while i < la and j < lb:
        while i < la and not a[i].isalnum():
            i += 1
        while j < lb and not b[j].isalnum():
            j += 1
        if i >= la or j >= lb:
            break
        if (i - pi) != (j - pj):
            return -1 if (i - pi) < (j - pj) else 1
        si, sj = i, j
        isnum = a[i].isdigit()
        test = str.isdigit if isnum else str.isalpha
        while i < la and test(a[i]):
            i += 1
        while j < lb and test(b[j]):
            j += 1
        if j == sj:
            return 1 if isnum else -1
        seg_a, seg_b = a[si:i], b[sj:j]
        if isnum:
            seg_a, seg_b = seg_a.lstrip("0"), seg_b.lstrip("0")
            if len(seg_a) != len(seg_b):
                return 1 if len(seg_a) > len(seg_b) else -1
        if seg_a != seg_b:
            return -1 if seg_a < seg_b else 1
        pi, pj = i, j
    if i >= la and j >= lb:
        return 0
    if (i >= la and not b[j].isalpha()) or (i < la and a[i].isalpha()):
        return -1
    return 1


def _parse_evr(v: str) -> tuple[str, str, str | None]:
    epoch = "0"
    m = re.match(r"^(\d+):", v)
    if m:
        epoch, v = m.group(1), v[m.end():]
    rel = None
    if "-" in v:
        v, rel = v.rsplit("-", 1)
    return epoch, v, rel


def vercmp(a: str, b: str) -> int:
    if a == b:
        return 0
    ea, va, ra = _parse_evr(a)
    eb, vb, rb = _parse_evr(b)
    r = _rpmvercmp(ea, eb)
    if r == 0:
        r = _rpmvercmp(va, vb)
    if r == 0 and ra is not None and rb is not None:
        r = _rpmvercmp(ra, rb)
    return r


# ---------------------------------------------------------------------------
# Sync databases and dependency resolution
# ---------------------------------------------------------------------------


@dataclass
class Pkg:
    repo: str
    name: str
    version: str
    filename: str
    sha256: str
    isize: int
    depends: list[str] = field(default_factory=list)
    provides: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)


def parse_desc(text: str, repo: str) -> Pkg:
    fields: dict[str, list[str]] = {}
    for block in text.strip().split("\n\n"):
        lines = block.strip().split("\n")
        if lines and lines[0].startswith("%"):
            fields[lines[0].strip("%")] = lines[1:]
    return Pkg(
        repo=repo,
        name=fields["NAME"][0],
        version=fields["VERSION"][0],
        filename=fields["FILENAME"][0],
        sha256=fields.get("SHA256SUM", [""])[0],
        isize=int(fields.get("ISIZE", ["0"])[0]),
        depends=fields.get("DEPENDS", []),
        provides=fields.get("PROVIDES", []),
        conflicts=fields.get("CONFLICTS", []),
    )


def read_db(path: Path, repo: str) -> dict[str, Pkg]:
    out: dict[str, Pkg] = {}
    with tarfile.open(path, "r:*") as tf:
        for member in tf:
            if not member.name.endswith("/desc"):
                continue
            handle = tf.extractfile(member)
            if handle is None:
                continue
            pkg = parse_desc(handle.read().decode(), repo)
            out[pkg.name] = pkg
    return out


def split_dep(dep: str) -> tuple[str, str | None, str | None]:
    dep = dep.split(": ", 1)[0].strip()
    m = DEP_RE.match(dep)
    if not m:
        raise ValueError(f"unparseable dependency: {dep!r}")
    return m.group(1), m.group(2), m.group(3)


def version_ok(have: str | None, op: str | None, want: str | None) -> bool:
    if op is None:
        return True
    if have is None or want is None:
        return False
    c = vercmp(have, want)
    if "-" not in want and "-" in have:
        c = vercmp(have.rsplit("-", 1)[0], want)
    return {"=": c == 0, ">=": c >= 0, "<=": c <= 0, ">": c > 0, "<": c < 0}[op]


def satisfies(pkg: Pkg, dep: str) -> bool:
    name, op, want = split_dep(dep)
    if pkg.name == name and version_ok(pkg.version, op, want):
        return True
    for prov in pkg.provides:
        pname, _, pver = split_dep(prov)
        if pname != name:
            continue
        if op is None or version_ok(pver, op, want):
            return True
    return False


def host_installed() -> dict[str, str]:
    """Return the host's installed package versions (read only)."""
    out = subprocess.run(["pacman", "-Q"], capture_output=True, text=True, check=True).stdout
    return dict(line.split(" ", 1) for line in out.splitlines() if " " in line)


def problem(kind: str, package: str, detail: str) -> dict[str, str]:
    return {"kind": kind, "package": package, "detail": detail}


@dataclass
class ResolveConfig:
    repos: list[tuple[str, dict[str, Pkg]]]
    foundation: list[str]
    pools: dict[str, Path] = field(default_factory=dict)
    host_cache: Path | None = None
    installed: Mapping[str, str] = field(default_factory=dict)
    forbidden_names: set[str] = field(default_factory=set)
    forbidden_repos: list[str] = field(default_factory=list)
    extra_caches: list[Path] = field(default_factory=list)


def resolve(targets: Sequence[str], cfg: ResolveConfig) -> dict:
    repo_names = [name for name, _ in cfg.repos]
    for bad in cfg.forbidden_repos:
        if bad in repo_names:
            raise BuildRootError(f"forbidden repo {bad!r} was passed as a sync DB")
    foundation_rank = {name: i for i, name in enumerate(cfg.foundation)}
    for name in cfg.foundation:
        if name not in repo_names:
            raise BuildRootError(f"foundation repo {name!r} has no --db")

    providers: dict[str, list[Pkg]] = {}
    for _, db in cfg.repos:
        for p in db.values():
            for prov in p.provides:
                providers.setdefault(split_dep(prov)[0], []).append(p)

    def find(dep: str) -> Pkg | None:
        name, _, _ = split_dep(dep)
        cands: list[Pkg] = []
        for _, db in cfg.repos:
            p = db.get(name)
            if p and satisfies(p, dep):
                cands.append(p)
        for p in providers.get(name, []):
            if p not in cands and satisfies(p, dep):
                cands.append(p)
        if not cands:
            return None
        found = [p for p in cands if p.repo in foundation_rank]
        if found:
            return min(found, key=lambda p: foundation_rank[p.repo])
        # Among other providers keep the one the host has installed, as
        # `pacman -Syu` would. Only that choice comes from the host, never a version.
        for p in cands:
            if p.name in cfg.installed:
                return p
        return cands[0]

    selected: dict[str, Pkg] = {}
    trace: list[str] = []
    problems: list[dict[str, str]] = []
    unresolved: set[tuple[str, str]] = set()
    queue: list[tuple[str, str]] = [(t, "<target>") for t in targets]
    while queue:
        dep, why = queue.pop(0)
        if any(satisfies(p, dep) for p in selected.values()):
            continue
        pkg = find(dep)
        if pkg is None:
            problems.append(problem("unresolved", split_dep(dep)[0], f"{dep} needed by {why}"))
            unresolved.add((dep, why))
            continue
        old = selected.get(pkg.name)
        if old is not None:
            # One root holds one version of a name. The swap can strand a
            # requirement that only the old version met; the pass below reports it.
            problems.append(problem("replaced", pkg.name,
                                    f"{old.repo}/{old.name} {old.version} replaced by {pkg.repo}/{pkg.name} "
                                    f"{pkg.version} for {dep} ({why})"))
        selected[pkg.name] = pkg
        trace.append(f"{pkg.repo}/{pkg.name} {pkg.version} <- {dep} ({why})")
        queue.extend((d, pkg.name) for d in pkg.depends)

    # Recheck every requirement against the final selection.
    wanted = [(t, "<target>") for t in targets]
    wanted += [(d, p.name) for p in selected.values() for d in p.depends]
    for dep, why in wanted:
        if (dep, why) in unresolved or any(satisfies(p, dep) for p in selected.values()):
            continue
        owner = split_dep(dep)[0] if why == "<target>" else why
        problems.append(problem("unsatisfied", owner, f"{dep} needed by {why} is not met by the locked set"))

    for p in selected.values():
        for c in p.conflicts:
            for q in selected.values():
                if q is not p and satisfies(q, c):
                    problems.append(problem("conflict", p.name, f"conflicts with {q.name} ({c})"))

    # Every package comes at its sync-DB version. The host cache and the extra
    # caches are download caches only: a file there is used when it is the
    # file the DB names and its sha256 matches the DB entry.
    caches = ([cfg.host_cache] if cfg.host_cache is not None else []) + cfg.extra_caches
    packages = []
    for p in sorted(selected.values(), key=lambda p: p.name):
        path: Path | None = None
        if p.repo in cfg.pools:
            path = cfg.pools[p.repo] / p.filename
            if not path.exists():
                path = None
        else:
            for cache in caches:
                if cache == cfg.host_cache and p.name in cfg.forbidden_names:
                    continue
                c = cache / p.filename
                if p.sha256 and c.is_file() and sha256_file(c) == p.sha256:
                    path = c
                    break
        if path is None:
            problems.append(problem("missing-file", p.name, p.filename))
        packages.append({
            "name": p.name,
            "version": p.version,
            "repo": p.repo,
            "source": p.repo,
            "path": str(path) if path else None,
            "filename": p.filename,
            "sha256_db": p.sha256,
            "isize": p.isize,
        })

    return {
        "schema": LOCK_SCHEMA,
        "created": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "targets": list(targets),
        "repos": repo_names,
        "foundation": list(cfg.foundation),
        "forbidden_repos": list(cfg.forbidden_repos),
        "packages": packages,
        "problems": problems,
        "trace": trace,
    }


def summarize_lock(lock: dict) -> str:
    by_repo: dict[str, list[int]] = {}
    for e in lock["packages"]:
        by_repo.setdefault(e["repo"], []).append(e["isize"])
    lines = [f"{repo:24s} {len(s):4d} pkgs {sum(s) / 2**30:7.2f} GiB installed" for repo, s in by_repo.items()]
    total = sum(e["isize"] for e in lock["packages"])
    lines.append(f"{'total':24s} {len(lock['packages']):4d} pkgs {total / 2**30:7.2f} GiB installed")
    lines += [f"PROBLEM {p['kind']}: {p['package']}: {p['detail']}" for p in lock["problems"]]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Fetching missing files
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pacman_conf_servers(repo: str) -> list[str]:
    """The host's configured mirrors for REPO, in pacman's order (read only)."""
    out = subprocess.run(["pacman-conf", "--repo", repo, "Server"], capture_output=True, text=True)
    return [line.strip() for line in out.stdout.splitlines() if line.strip()]


def download(url: str, dest: Path) -> None:
    tmp = dest.with_name(dest.name + ".part")
    subprocess.run(["curl", "-qgfsSL", "--retry", "3", "--retry-delay", "3", "-o", str(tmp), url], check=True)
    tmp.replace(dest)


def fetch_missing(
    lock: dict,
    dest: Path,
    mirrors: Mapping[str, str],
    downloader: Callable[[str, Path], None] = download,
    servers_for: Callable[[str], list[str]] = pacman_conf_servers,
) -> list[str]:
    """Download lock members with no local file; each must match its sync-DB sha256."""
    dest.mkdir(parents=True, exist_ok=True)
    fetched: list[str] = []
    missing = {p["package"] for p in lock["problems"] if p["kind"] == "missing-file"}
    for entry in lock["packages"]:
        if entry["name"] not in missing:
            continue
        if not entry["sha256_db"]:
            raise BuildRootError(f"{entry['name']}: no sync-DB sha256; refusing an unverified download")
        target = dest / entry["filename"]
        if not (target.exists() and sha256_file(target) == entry["sha256_db"]):
            bases = [mirrors[entry["repo"]]] if entry["repo"] in mirrors else servers_for(entry["repo"])
            if not bases:
                raise BuildRootError(f"{entry['name']}: no mirror for repo {entry['repo']}")
            errors = []
            for base in bases:
                try:
                    downloader(f"{base.rstrip('/')}/{entry['filename']}", target)
                except (subprocess.CalledProcessError, OSError) as exc:
                    errors.append(f"{base}: {exc}")
                    continue
                got = sha256_file(target)
                if got == entry["sha256_db"]:
                    break
                target.unlink()
                errors.append(f"{base}: sha256 {got} != sync DB {entry['sha256_db']}")
            else:
                raise BuildRootError(f"{entry['name']}: download failed: " + "; ".join(errors))
        entry["path"] = str(target)
        fetched.append(entry["name"])
    lock["problems"] = [
        p for p in lock["problems"] if not (p["kind"] == "missing-file" and p["package"] in fetched)
    ]
    return fetched


# ---------------------------------------------------------------------------
# Root state: manifest and file ownership
# ---------------------------------------------------------------------------


def state_dir(root: Path) -> Path:
    return root / STATE_DIR


def load_manifest(root: Path) -> list[dict]:
    path = state_dir(root) / MANIFEST
    if not path.exists():
        raise BuildRootError(f"not a populated build root: {root}")
    return json.loads(path.read_text())


def save_manifest(root: Path, manifest: list[dict]) -> None:
    path = state_dir(root) / MANIFEST
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(manifest, key=lambda e: e["name"]), indent=1) + "\n")
    tmp.replace(path)


def read_file_list(root: Path, name: str) -> list[str]:
    path = state_dir(root) / FILES_DIR / f"{name}.list"
    return path.read_text().splitlines() if path.exists() else []


def ownership_index(root: Path, manifest: Iterable[dict]) -> dict[str, dict]:
    index: dict[str, dict] = {}
    for entry in manifest:
        for rel in read_file_list(root, entry["name"]):
            index[rel] = entry
    return index


# pacman's package-name rule. A name is also a file name under the root's
# state dir, so anything else could write outside it.
PKGNAME_RE = re.compile(r"^[A-Za-z0-9@_+][A-Za-z0-9@._+-]*$")


def check_pkgname(name: str, where: object) -> str:
    if not PKGNAME_RE.match(name):
        raise BuildRootError(f"{where}: invalid package name {name!r}")
    return name


def archive_members(archive: Path) -> list[str]:
    out = subprocess.run(["bsdtar", "-tf", str(archive)], capture_output=True, text=True, check=True).stdout
    members = []
    for line in out.splitlines():
        line = line.removeprefix("./")
        if not line or line in PKG_METADATA or line.endswith("/"):
            continue
        if line.startswith("/") or ".." in line.split("/"):
            raise BuildRootError(f"{archive}: member {line!r} is outside the root")
        members.append(line)
    return members


def read_pkginfo(archive: Path) -> dict[str, str]:
    out = subprocess.run(
        ["bsdtar", "-xOf", str(archive), ".PKGINFO"], capture_output=True, text=True, check=True
    ).stdout
    info: dict[str, str] = {}
    for line in out.splitlines():
        if " = " in line and not line.startswith("#"):
            k, v = line.split(" = ", 1)
            info.setdefault(k, v)
    if "pkgname" not in info or "pkgver" not in info:
        raise BuildRootError(f"PACKAGE_METADATA_MISSING: {archive}")
    check_pkgname(info["pkgname"], archive)
    return info


def extract(archive: Path, root: Path) -> None:
    cmd = ["bsdtar", "-xpf", str(archive), "--no-xattrs", "--no-acls", "--no-fflags", "-C", str(root)]
    for meta in PKG_METADATA:
        cmd += ["--exclude", meta]
    subprocess.run(cmd, check=True)


def record_package(root: Path, name: str, version: str, source: str, archive: Path, sha: str,
                   members: list[str]) -> dict:
    check_pkgname(name, archive)
    files = state_dir(root) / FILES_DIR
    files.mkdir(parents=True, exist_ok=True)
    (files / f"{name}.list").write_text("\n".join(members) + ("\n" if members else ""))
    return {"name": name, "version": version, "source": source, "file": archive.name, "sha256": sha}


def populate(lock: dict, root: Path, *, uid: int | None = None, gid: int | None = None,
             post_install: bool = True) -> list[dict]:
    if lock.get("problems"):
        raise BuildRootError("lock has problems: " + "; ".join(
            f"{p['kind']} {p['package']}" for p in lock["problems"]))
    if state_dir(root).exists():
        raise BuildRootError(f"root already populated: {root}")
    root.mkdir(parents=True, exist_ok=True)
    state_dir(root).mkdir()
    manifest: list[dict] = []
    for entry in lock["packages"]:
        archive = Path(entry["path"])
        sha = sha256_file(archive)
        if entry["sha256_db"] and sha != entry["sha256_db"]:
            raise BuildRootError(f"sha256 mismatch for {archive}: {sha} != {entry['sha256_db']}")
        extract(archive, root)
        manifest.append(record_package(root, entry["name"], entry["version"], entry["source"],
                                       archive, sha, archive_members(archive)))
    save_manifest(root, manifest)
    add_build_user(root, os.getuid() if uid is None else uid, os.getgid() if gid is None else gid)
    (state_dir(root) / "lock.json").write_text(json.dumps(lock, indent=1) + "\n")
    if post_install:
        run_in_root(root, ["sh", "-c", "ldconfig && (update-ca-trust extract || true)"], rw=True)
    return manifest


MOUNT_POINTS = ("build", "pkgdest", "srcdest", "ccache")


def add_build_user(root: Path, uid: int, gid: int) -> None:
    for rel, line in (("etc/passwd", f"builder:x:{uid}:{gid}::/build:/bin/bash"),
                      ("etc/group", f"builder:x:{gid}:")):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.chmod(path.stat().st_mode | 0o200)
        text = path.read_text() if path.exists() else ""
        if not any(l.startswith("builder:") for l in text.splitlines()):
            path.write_text(text + ("" if text.endswith("\n") or not text else "\n") + line + "\n")
    # enter mounts the root read-only, so bwrap cannot create its bind targets.
    for mount in MOUNT_POINTS:
        (root / mount).mkdir(exist_ok=True)


def add_packages(root: Path, archives: Sequence[Path], source: str, *, allow_overwrite: bool = False,
                 post_install: bool = True) -> list[dict]:
    manifest = load_manifest(root)
    by_name = {e["name"]: e for e in manifest}
    added = []
    for archive in archives:
        info = read_pkginfo(archive)
        name, version = info["pkgname"], info["pkgver"]
        members = archive_members(archive)
        index = ownership_index(root, (e for e in manifest if e["name"] != name))
        clashes = sorted(m for m in members if m in index)
        if clashes and not allow_overwrite:
            owners = sorted({index[m]["name"] for m in clashes})
            raise BuildRootError(
                f"{name}: {len(clashes)} file(s) already owned by {', '.join(owners)} (e.g. {clashes[0]})")
        old = by_name.get(name)
        if old is not None:
            for rel in read_file_list(root, name):
                target = root / rel
                if (target.is_file() or target.is_symlink()) and rel not in members:
                    target.unlink()
            manifest = [e for e in manifest if e["name"] != name]
        extract(archive, root)
        entry = record_package(root, name, version, source, archive, sha256_file(archive), members)
        manifest.append(entry)
        by_name[name] = entry
        added.append(entry)
    save_manifest(root, manifest)
    if post_install and added:
        run_in_root(root, ["ldconfig"], rw=True)
    return added


def remove_packages(root: Path, names: Sequence[str], *, post_install: bool = True) -> list[dict]:
    """Delete packages' files from the root, for example an Arch stand-in replaced by a W2A build."""
    manifest = load_manifest(root)
    by_name = {e["name"]: e for e in manifest}
    unknown = [n for n in names if n not in by_name]
    if unknown:
        raise BuildRootError(f"not in the root: {', '.join(unknown)}")
    keep = [e for e in manifest if e["name"] not in names]
    still_owned = set(ownership_index(root, keep))
    removed = []
    for name in names:
        for rel in read_file_list(root, name):
            target = root / rel
            if rel not in still_owned and (target.is_file() or target.is_symlink()):
                target.unlink()
        (state_dir(root) / FILES_DIR / f"{name}.list").unlink(missing_ok=True)
        removed.append(by_name[name])
    save_manifest(root, keep)
    if post_install and removed:
        run_in_root(root, ["ldconfig"], rw=True)
    return removed


# ---------------------------------------------------------------------------
# Publishing into the local output repo
# ---------------------------------------------------------------------------


def host_repo_targets(runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                      ) -> tuple[set[str], set[Path]]:
    """Names of the host's pacman repos and the local dirs their file:// servers use.

    A pacman-conf failure raises: an empty answer would silently disable the
    publish guard. A repo with no Server lines is not a failure.
    """
    def conf(*args: str) -> str:
        try:
            return runner(["pacman-conf", *args], capture_output=True, text=True, check=True).stdout
        except (subprocess.CalledProcessError, OSError) as exc:
            raise BuildRootError(f"pacman-conf {' '.join(args)} failed ({exc}); "
                                 "cannot tell which repos the host serves") from exc

    names = {line.strip() for line in conf("--repo-list").splitlines() if line.strip()}
    dirs: set[Path] = set()
    for name in names:
        for url in conf("--repo", name, "Server").split():
            if url.startswith("file://"):
                dirs.add(Path(url[len("file://"):]))
    return names, dirs


def _init_empty_db(db: Path) -> None:
    with tarfile.open(db, "w:zst"):
        pass
    link = db.with_name(db.name.removesuffix(".tar.zst"))
    if not link.exists():
        link.symlink_to(db.name)


def publish(repo_dir: Path, db_name: str, archives: Sequence[Path], *,
            host_repos: tuple[set[str], set[Path]] | None = None, runner=subprocess.run) -> Path:
    names, dirs = host_repo_targets() if host_repos is None else host_repos
    if db_name in names:
        raise BuildRootError(f"refusing to publish into {db_name!r}: the host's pacman uses that repo")
    # Compare real paths, so a symlink into a served dir cannot pass.
    repo_dir = repo_dir.resolve()
    for d in dirs:
        served = d.resolve()
        if repo_dir == served or served in repo_dir.parents:
            raise BuildRootError(f"refusing to publish into {repo_dir}: a host pacman repo is served from {d}")
    repo_dir.mkdir(parents=True, exist_ok=True)
    db = repo_dir / f"{db_name}.db.tar.zst"
    if not archives:
        if not db.exists():
            _init_empty_db(db)
        return db
    copied = []
    for archive in archives:
        dst = repo_dir / archive.name
        if archive.resolve() != dst.resolve():
            shutil.copy2(archive, dst)
        copied.append(dst)
    runner(["repo-add", "-q", "-R", str(db), *map(str, copied)], check=True)
    return db


# ---------------------------------------------------------------------------
# Entering the root
# ---------------------------------------------------------------------------


@dataclass
class EnterOptions:
    work: Path | None = None
    gpu: bool = False
    net: bool = False
    rw: bool = False
    pkgdest: Path | None = None
    srcdest: Path | None = None
    ccache: Path | None = None
    makepkg_conf: Path | None = None
    env: dict[str, str] = field(default_factory=dict)


def bwrap_args(root: Path, opts: EnterOptions) -> list[str]:
    args = ["bwrap"]
    args += ["--bind" if opts.rw else "--ro-bind", str(root), "/"]
    args += ["--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/run",
             "--unshare-all", "--die-with-parent", "--new-session", "--clearenv"]
    env = {
        "HOME": "/build", "USER": "builder", "LOGNAME": "builder", "PATH": ROOT_PATH,
        "LANG": "C.UTF-8", "TERM": os.environ.get("TERM", "dumb"),
    }
    if opts.work is not None:
        args += ["--bind", str(opts.work.resolve()), "/build"]
    else:
        args += ["--tmpfs", "/build"]
    if opts.pkgdest is not None:
        args += ["--bind", str(opts.pkgdest.resolve()), "/pkgdest"]
        env["PKGDEST"] = "/pkgdest"
    if opts.srcdest is not None:
        args += ["--bind", str(opts.srcdest.resolve()), "/srcdest"]
        env["SRCDEST"] = "/srcdest"
    if opts.ccache is not None:
        args += ["--bind", str(opts.ccache.resolve()), "/ccache"]
        env["CCACHE_DIR"] = "/ccache"
    if opts.makepkg_conf is not None:
        args += ["--ro-bind", str(opts.makepkg_conf.resolve()), "/etc/makepkg.conf"]
    if opts.gpu:
        args += ["--dev-bind", "/dev/kfd", "/dev/kfd", "--dev-bind", "/dev/dri", "/dev/dri",
                 "--ro-bind", "/sys", "/sys"]
    if opts.net:
        args += ["--share-net", "--ro-bind", "/etc/resolv.conf", "/etc/resolv.conf"]
    env.update(opts.env)
    for k, v in sorted(env.items()):
        args += ["--setenv", k, v]
    args += ["--chdir", "/build", "--"]
    return args


# `enter` and `probe` run each build in a new systemd scope of its own under the
# host's memory-capped build slice. The scope carries a memory limit, no swap and
# OOMPolicy=kill, so a build that outgrows the limit is killed as a whole, while
# the process that launched it stays in its own cgroup. The host's makepkg and
# ninja shims cannot see into the bubblewrap root, so the whole bwrap invocation
# is launched in the scope, and every compiler inside it inherits the limit and
# the raised OOM score. The short post-install ldconfig and update-ca-trust runs
# of populate, add and remove are not builds and go through run_in_root.
BUILD_SLICE = "builds.slice"
BUILD_OOM_SCORE_ADJ = "500"
GIB = 1 << 30
# The default limit leaves this much of the memory available at launch to the
# rest of the host, and a build is not started with less than the minimum.
HOST_RESERVE = 8 * GIB
MIN_BUILD_LIMIT = 2 * GIB
SIZE_RE = re.compile(r"([0-9]+)([KMGT]?)")


def parse_size(text: str) -> int:
    """Bytes in SIZE, a positive integer with an optional K, M, G or T (powers of 1024)."""
    m = SIZE_RE.fullmatch(text)
    if not m or int(m.group(1)) == 0:
        raise argparse.ArgumentTypeError(f"not a memory size such as 24G: {text!r}")
    return int(m.group(1)) << 10 * " KMGT".index(m.group(2) or " ")


def available_memory(meminfo: Path = Path("/proc/meminfo")) -> int:
    """The kernel's MemAvailable estimate, in bytes."""
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    raise BuildRootError(f"no MemAvailable in {meminfo}; pass --memory-max")


def default_memory_limit(available: int, slice_max: int) -> int:
    """The limit for one build, from the memory available now and the slice's own cap."""
    spare = available - HOST_RESERVE
    if spare < MIN_BUILD_LIMIT:
        raise BuildRootError(
            f"only {available >> 20} MiB of memory is available; a build needs "
            f"{(HOST_RESERVE + MIN_BUILD_LIMIT) >> 20} MiB. Free memory or pass --memory-max")
    return min(spare, slice_max)


def require_build_slice(runner: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> int:
    """The build slice's MemoryMax; refuse to build unless it is loaded with a finite one.

    `systemd-run --slice=` would otherwise create an uncapped transient slice.
    """
    shown = runner(["systemctl", "--user", "show", BUILD_SLICE, "-p", "LoadState", "-p", "MemoryMax"],
                   capture_output=True, text=True, check=False)
    props = dict(line.partition("=")[::2] for line in shown.stdout.splitlines() if "=" in line)
    if shown.returncode != 0 or props.get("LoadState") != "loaded":
        raise BuildRootError(f"{BUILD_SLICE} is not loaded; the host memory guards are not live")
    if props.get("MemoryMax", "infinity") in ("", "infinity"):
        raise BuildRootError(f"{BUILD_SLICE} has no MemoryMax; refusing to build without a memory cap")
    return int(props["MemoryMax"])


def slice_wrapped(args: Sequence[str], *, memory_max: int | None = None,
                  runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                  meminfo: Path = Path("/proc/meminfo")) -> list[str]:
    """Wrap a bwrap command so it runs in its own memory-limited scope in the build slice.

    MEMORY_MAX overrides the default limit. A caller that is already in the
    slice gets a new scope too, so the build never shares its cgroup.
    """
    slice_max = require_build_slice(runner)
    limit = memory_max
    if limit is None:
        limit = default_memory_limit(available_memory(meminfo), slice_max)
    print(f"memory limit for this build: {limit >> 20} MiB", file=sys.stderr, flush=True)
    # Without --expand-environment=no, systemd-run rewrites $VAR in the command.
    return ["systemd-run", "--user", "--scope", f"--slice={BUILD_SLICE}", "--expand-environment=no",
            "-p", f"MemoryMax={limit}", "-p", "MemorySwapMax=0", "-p", "OOMPolicy=kill",
            "--", "choom", "-n", BUILD_OOM_SCORE_ADJ, "--", *args]


def run_in_root(root: Path, cmd: Sequence[str], opts: EnterOptions | None = None, *, rw: bool = False,
                check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    opts = opts or EnterOptions()
    if rw:
        opts.rw = True
    return subprocess.run(bwrap_args(root, opts) + list(cmd), check=check,
                          capture_output=capture, text=True if capture else None)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


def resolve_in_root(root: Path, path: str, max_links: int = 40) -> str:
    """Resolve PATH as the root sees it, following symlinks without leaving the root."""
    parts = [p for p in path.split("/") if p]
    done: list[str] = []
    links = 0
    while parts:
        part = parts.pop(0)
        if part == ".":
            continue
        if part == "..":
            if done:
                done.pop()
            continue
        candidate = root.joinpath(*done, part)
        if candidate.is_symlink():
            links += 1
            if links > max_links:
                raise BuildRootError(f"too many symlinks resolving {path}")
            target = os.readlink(candidate)
            if target.startswith("/"):
                done = []
            parts = [p for p in target.split("/") if p] + parts
            continue
        done.append(part)
    return "/" + "/".join(done)


def owner_of(root: Path, index: Mapping[str, dict], path: str) -> dict | None:
    rel = path.lstrip("/")
    if rel in index:
        return index[rel]
    real = resolve_in_root(root, path).lstrip("/")
    return index.get(real)


def verify_root(root: Path, *, foundation: Sequence[str], forbidden_repos: Sequence[str],
                expect_rocm: str | None, check_needed: bool = True,
                allowlist: Allowlist | None = None) -> dict:
    manifest = load_manifest(root)
    index = ownership_index(root, manifest)
    violations: list[str] = []
    for e in manifest:
        for bad in forbidden_repos:
            if bad in e["source"]:
                violations.append(f"forbidden source {e['source']}: {e['name']}")
    rocm_files = 0
    rocm = root / "opt/rocm"
    if rocm.exists() or rocm.is_symlink():
        for dirpath, dirnames, filenames in os.walk(root / "opt"):
            for fname in filenames + [d for d in dirnames if (Path(dirpath) / d).is_symlink()]:
                rel = str((Path(dirpath) / fname).relative_to(root))
                rocm_files += 1
                owner = index.get(rel)
                if owner is None:
                    violations.append(f"unowned file under /opt: /{rel}")
                elif rel.startswith("opt/rocm") and owner["source"] not in foundation:
                    violations.append(f"/{rel} owned by {owner['name']} from {owner['source']}")
    version = None
    info = root / "opt/rocm/.info/version"
    if info.exists():
        version = info.read_text().strip()
    if expect_rocm is not None and version != expect_rocm:
        violations.append(f"/opt/rocm/.info/version is {version!r}, expected {expect_rocm!r}")
    sources: dict[str, int] = {}
    for e in manifest:
        sources[e["source"]] = sources.get(e["source"], 0) + 1
    report = {"packages": len(manifest), "sources": sources, "opt_files_checked": rocm_files,
              "rocm_version": version}
    if check_needed:
        allowlist = allowlist or Allowlist()
        scan = scan_elves(root, index)
        report["elf_files_checked"] = scan.checked
        report["unresolved_needed"] = _grouped(scan.needed)
        report["foreign_runpath"] = _grouped(scan.runpath)
        summary = {"needed_allowed": 0, "runpath_allowed": 0, "stale": 0}
        for kind, hits, entries, label in (("needed", scan.needed, allowlist.needed, "unresolved NEEDED"),
                                           ("runpath", scan.runpath, allowlist.runpath, "foreign RUNPATH")):
            used: set[int] = set()
            open_hits: list[Hit] = []
            for hit in hits:
                covering = [i for i, e in enumerate(entries) if e.covers(hit)]
                used.update(covering)
                if covering:
                    summary[f"{kind}_allowed"] += 1
                else:
                    open_hits.append(hit)
            for pkg, misses in _grouped(open_hits).items():
                more = f" (+{len(misses) - 3} more)" if len(misses) > 3 else ""
                violations.append(f"{label} in {pkg}: " + "; ".join(misses[:3]) + more)
            for i, e in enumerate(entries):
                if i not in used:
                    summary["stale"] += 1
                    violations.append(f"stale allowlist entry [{kind}] {e.package} {e.object} {e.item}: "
                                      "matches nothing in this root")
        report["allowlist"] = summary
    report["violations"] = violations
    return report


# The verify allowlist. A committed TOML file lists the known, accepted
# linkage findings: [[needed]] entries for DT_NEEDED entries that do not
# resolve in the root, and [[runpath]] entries for RUNPATH or RPATH entries
# outside /usr and /opt/rocm once $ORIGIN is resolved. Every entry names the
# owning package, an fnmatch pattern for the object path, the soname or path
# entry pattern and a reason, and optionally a tracking issue. verify fails on
# any finding no entry covers, and on any entry that covers nothing, so the
# list stays minimal.


@dataclass(frozen=True)
class Hit:
    package: str
    path: str
    item: str  # the soname, or "RUNPATH dir" / "RPATH dir"
    match: str  # what an allowlist pattern is matched against: the soname or dir

    def __str__(self) -> str:
        return f"{self.path}: {self.item}"


@dataclass(frozen=True)
class AllowEntry:
    package: str
    object: str
    item: str
    reason: str
    issue: int | None = None

    def covers(self, hit: Hit) -> bool:
        return (hit.package == self.package and fnmatch.fnmatchcase(hit.path, self.object)
                and fnmatch.fnmatchcase(hit.match, self.item))


@dataclass
class Allowlist:
    needed: list[AllowEntry] = field(default_factory=list)
    runpath: list[AllowEntry] = field(default_factory=list)


ALLOW_KEYS = {"needed": "soname", "runpath": "entry"}


def load_allowlist(path: Path) -> Allowlist:
    try:
        data = tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise BuildRootError(f"cannot read allowlist {path}: {exc}") from exc
    out = Allowlist()
    for kind, rows in data.items():
        if kind not in ALLOW_KEYS or not isinstance(rows, list):
            raise BuildRootError(f"{path}: unknown table {kind!r}; use [[needed]] or [[runpath]]")
        key = ALLOW_KEYS[kind]
        required = {"package", "object", key, "reason"}
        for n, row in enumerate(rows, 1):
            where = f"{path}: [[{kind}]] #{n}"
            if missing := required - row.keys():
                raise BuildRootError(f"{where}: missing {', '.join(sorted(missing))}")
            if extra := row.keys() - required - {"issue"}:
                raise BuildRootError(f"{where}: unknown key {', '.join(sorted(extra))}")
            if not all(isinstance(row[k], str) and row[k].strip() for k in required):
                raise BuildRootError(f"{where}: {', '.join(sorted(required))} must be non-empty strings")
            issue = row.get("issue")
            if issue is not None and (not isinstance(issue, int) or isinstance(issue, bool) or issue < 1):
                raise BuildRootError(f"{where}: issue must be a positive issue number")
            getattr(out, kind).append(AllowEntry(row["package"], row["object"], row[key], row["reason"], issue))
    return out


def _grouped(hits: Iterable[Hit]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for h in hits:
        out.setdefault(h.package, []).append(str(h))
    return {k: sorted(v) for k, v in sorted(out.items())}


# The root-wide linkage checks. They read ELF dynamic sections statically.
# Each DT_NEEDED entry is resolved the way ld.so would inside the root:
# DT_RPATH (only when there is no DT_RUNPATH), DT_RUNPATH, the root's
# /etc/ld.so.cache, then the default directories. $ORIGIN is the object's own
# directory in the root. Nothing is loaded or run. LD_LIBRARY_PATH, RPATH
# inherited from a loading executable and libraries already loaded by soname
# are not modelled. Each DT_RUNPATH and DT_RPATH entry, with $ORIGIN resolved
# against the object's directory, must be under /usr or /opt/rocm; anything
# else (a build or CI directory, /home, /tmp, /srv, a relative path, or a
# $ORIGIN entry that climbs out with ..) is a hit.

NEEDED_SCAN_DIRS = ("/usr/bin", "/usr/lib", "/opt/rocm")
NEEDED_SKIP_DIRS = ("/usr/lib/debug",)
DEFAULT_LIB_DIRS = ("/usr/lib", "/lib")
RUNPATH_TOPS = ("/usr", "/opt/rocm")
HOST_MACHINES = {3, 62}  # EM_386, EM_X86_64
DT_NEEDED, DT_STRTAB, DT_STRSZ, DT_RPATH, DT_RUNPATH = 1, 5, 10, 15, 29


@dataclass
class ElfInfo:
    elf_class: int
    machine: int
    needed: list[str] = field(default_factory=list)
    runpath: list[str] = field(default_factory=list)
    rpath: list[str] = field(default_factory=list)


def elf_header(path: Path) -> tuple[int, int, int] | None:
    """(class, machine, type) of an ELF file, or None for anything else."""
    import struct
    try:
        with open(path, "rb") as fh:
            head = fh.read(20)
    except OSError:
        return None
    if len(head) < 20 or head[:4] != b"\x7fELF" or head[4] not in (1, 2) or head[5] not in (1, 2):
        return None
    e_type, machine = struct.unpack(("<" if head[5] == 1 else ">") + "HH", head[16:20])
    return head[4], machine, e_type


def read_elf(path: Path) -> ElfInfo | None:
    """The dynamic linking entries of an ELF file, read statically; None if it is not ELF."""
    import struct
    try:
        with open(path, "rb") as fh:
            head = fh.read(64)
            if len(head) < 52 or head[:4] != b"\x7fELF" or head[4] not in (1, 2) or head[5] not in (1, 2):
                return None
            is64, end = head[4] == 2, "<" if head[5] == 1 else ">"
            machine = struct.unpack(end + "H", head[18:20])[0]
            info = ElfInfo(head[4], machine)
            if is64:
                phoff = struct.unpack(end + "Q", head[32:40])[0]
                phentsize, phnum = struct.unpack(end + "HH", head[54:58])
                ph_fmt, dyn_fmt = end + "IIQQQQQQ", end + "qQ"
            else:
                phoff = struct.unpack(end + "I", head[28:32])[0]
                phentsize, phnum = struct.unpack(end + "HH", head[42:46])
                ph_fmt, dyn_fmt = end + "IIIIIIII", end + "iI"
            fh.seek(phoff)
            table = fh.read(phentsize * phnum)
            loads, dynamic = [], None
            for i in range(phnum):
                raw = table[i * phentsize:(i + 1) * phentsize]
                if len(raw) < struct.calcsize(ph_fmt):
                    break
                f = struct.unpack(ph_fmt, raw[:struct.calcsize(ph_fmt)])
                # (type, offset, vaddr, filesz) in both layouts
                ph = (f[0], f[2], f[3], f[5]) if is64 else (f[0], f[1], f[2], f[4])
                if ph[0] == 1:
                    loads.append(ph)
                elif ph[0] == 2:
                    dynamic = ph
            if dynamic is None:
                return info
            fh.seek(dynamic[1])
            data = fh.read(dynamic[3])
            step = struct.calcsize(dyn_fmt)
            tags: list[tuple[int, int]] = []
            for i in range(0, len(data) - step + 1, step):
                tag, val = struct.unpack(dyn_fmt, data[i:i + step])
                if tag == 0:
                    break
                tags.append((tag, val))
            values = dict(tags)
            strtab, strsz = values.get(DT_STRTAB), values.get(DT_STRSZ)
            if strtab is None or strsz is None:
                return info
            off = next((o + strtab - v for _, o, v, sz in loads if v <= strtab < v + sz), None)
            if off is None:
                return info
            fh.seek(off)
            strings = fh.read(strsz)
    except (OSError, struct.error):
        return None

    def string(at: int) -> str:
        return strings[at:strings.find(b"\0", at)].decode(errors="replace")

    for tag, val in tags:
        if tag == DT_NEEDED:
            info.needed.append(string(val))
        elif tag == DT_RUNPATH:
            info.runpath += [d for d in string(val).split(":") if d]
        elif tag == DT_RPATH:
            info.rpath += [d for d in string(val).split(":") if d]
    return info


def read_ld_cache(path: Path) -> dict[str, list[str]]:
    """Soname -> paths from a glibc 'ld.so.cache1.1' file, in cache order; {} if absent."""
    import struct
    try:
        data = path.read_bytes()
    except OSError:
        return {}
    start = data.find(b"glibc-ld.so.cache1.1")
    if start < 0:
        return {}
    nlibs = struct.unpack_from("<I", data, start + 20)[0]
    out: dict[str, list[str]] = {}

    def string(at: int) -> str:
        at += start
        return data[at:data.find(b"\0", at)].decode(errors="replace")

    for i in range(nlibs):
        _, key, value, _, _ = struct.unpack_from("<iIIIQ", data, start + 48 + 24 * i)
        out.setdefault(string(key), []).append(string(value))
    return out


def _elf_files(root: Path) -> Iterable[str]:
    seen: set[str] = set()
    for top in NEEDED_SCAN_DIRS:
        real = resolve_in_root(root, top)
        if real in seen or not (root / real.lstrip("/")).is_dir():
            continue
        seen.add(real)
        stack = [real]
        while stack:
            d = stack.pop()
            if d in NEEDED_SKIP_DIRS:
                continue
            try:
                entries = list(os.scandir(root / d.lstrip("/")))
            except OSError:
                continue
            for e in entries:
                path = f"{d.rstrip('/')}/{e.name}"
                if e.is_dir(follow_symlinks=False):
                    if path not in seen:
                        stack.append(path)
                elif e.is_file(follow_symlinks=False):
                    yield path


def path_under(path: str, tops: Iterable[str]) -> bool:
    """True when absolute PATH, normalized, is one of TOPS or below one (by path component)."""
    if not path.startswith("/"):
        return False
    norm = posixpath.normpath(path)
    return any(norm == top or norm.startswith(top.rstrip("/") + "/") for top in tops)


def expand_origin(entry: str, origin: str) -> str | None:
    """ENTRY with its leading $ORIGIN or ${ORIGIN} replaced by ORIGIN, or None without one."""
    for token in ("${ORIGIN}", "$ORIGIN"):
        if entry == token or entry.startswith(token + "/"):
            return origin.rstrip("/") + entry[len(token):]
    return None


def runpath_ok(entry: str, origin: str) -> bool:
    """True when a RUNPATH/RPATH entry stays under /usr or /opt/rocm.

    ORIGIN is the object's directory in the root. A $ORIGIN entry is resolved
    against it first, so one that climbs out of the install tree fails like
    the absolute path it names.
    """
    expanded = expand_origin(entry, origin)
    return path_under(entry if expanded is None else expanded, RUNPATH_TOPS)


@dataclass
class ElfScan:
    checked: int = 0
    needed: list[Hit] = field(default_factory=list)
    runpath: list[Hit] = field(default_factory=list)


def scan_elves(root: Path, index: Mapping[str, dict]) -> ElfScan:
    """Check every host-architecture ELF under NEEDED_SCAN_DIRS.

    Returns the number of ELF files checked, the DT_NEEDED entries that do not
    resolve in the root and the RUNPATH/RPATH entries that fail runpath_ok,
    each attributed to the package that owns the object.
    """
    cache = read_ld_cache(root / "etc/ld.so.cache")
    headers: dict[str, tuple[int, int, int] | None] = {}

    def fits(path: str, elf_class: int, machine: int) -> bool:
        try:
            real = resolve_in_root(root, path)
        except BuildRootError:
            return False  # a symlink loop
        if real not in headers:
            target = root / real.lstrip("/")
            headers[real] = elf_header(target) if target.is_file() else None
        head = headers[real]
        return head is not None and head[:2] == (elf_class, machine)

    scan = ElfScan()
    for path in _elf_files(root):
        info = read_elf(root / path.lstrip("/"))
        if info is None or info.machine not in HOST_MACHINES:
            continue
        scan.checked += 1
        owner = index.get(path.lstrip("/"))
        package = owner["name"] if owner else "(unowned)"
        origin = path.rsplit("/", 1)[0] or "/"
        for tag, entries in (("RUNPATH", info.runpath), ("RPATH", info.rpath)):
            scan.runpath += [Hit(package, path, f"{tag} {d}", d) for d in entries if not runpath_ok(d, origin)]
        dirs = []
        for d in (info.rpath if not info.runpath else []) + info.runpath:
            d = d.replace("${ORIGIN}", origin).replace("$ORIGIN", origin)
            d = d.replace("${LIB}", "lib").replace("$LIB", "lib")
            if d.startswith("/") and "$" not in d:
                dirs.append(d)
        for name in info.needed:
            if "/" in name:
                ok = name.startswith("/") and fits(name, info.elf_class, info.machine)
            else:
                candidates = ([f"{d}/{name}" for d in dirs] + cache.get(name, [])
                              + [f"{d}/{name}" for d in DEFAULT_LIB_DIRS])
                ok = any(fits(c, info.elf_class, info.machine) for c in candidates)
            if not ok:
                scan.needed.append(Hit(package, path, name, name))
    return scan


LDD_RE = re.compile(r"^\s*(\S+)\s+=>\s+(\S+)\s+\(0x")
LDD_DIRECT_RE = re.compile(r"^\s*(/\S+)\s+\(0x")


def ldd_paths(text: str) -> list[str]:
    paths = []
    for line in text.splitlines():
        if "=> not found" in line:
            paths.append(line.split("=>", 1)[0].strip() + " not found")
            continue
        m = LDD_RE.match(line)
        if m:
            paths.append(m.group(2))
            continue
        m = LDD_DIRECT_RE.match(line)
        if m:
            paths.append(m.group(1))
    return paths


def check_linkage(root: Path, paths: Iterable[str], *, foundation: Sequence[str],
                  forbidden_repos: Sequence[str]) -> tuple[list[dict], list[str]]:
    manifest = load_manifest(root)
    index = ownership_index(root, manifest)
    rows, violations = [], []
    for path in sorted(set(paths)):
        if path.endswith(" not found"):
            violations.append(f"unresolved library: {path}")
            continue
        if path.startswith("/build/"):
            continue  # the probe's own outputs
        owner = owner_of(root, index, path)
        row = {"path": path, "owner": owner["name"] if owner else None,
               "version": owner["version"] if owner else None, "source": owner["source"] if owner else None}
        rows.append(row)
        if owner is None:
            violations.append(f"{path}: not owned by any root package")
        elif any(bad in owner["source"] for bad in forbidden_repos):
            violations.append(f"{path}: owned by forbidden source {owner['source']}")
        elif path.startswith("/opt/") and owner["source"] not in foundation:
            violations.append(f"{path}: /opt path owned by non-foundation source {owner['source']}")
    return rows, violations


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _kv(specs: Iterable[str], flag: str) -> list[tuple[str, str]]:
    out = []
    for spec in specs:
        if "=" not in spec:
            raise SystemExit(f"{flag} expects NAME=VALUE, got {spec!r}")
        out.append(tuple(spec.split("=", 1)))
    return out


def cmd_resolve(a: argparse.Namespace) -> int:
    repos = [(name, read_db(Path(path), name)) for name, path in _kv(a.db, "--db")]
    forbidden_names: set[str] = set()
    forbidden_repos = []
    for name, path in _kv(a.forbid_db, "--forbid-db"):
        forbidden_repos.append(name)
        forbidden_names |= set(read_db(Path(path), name))
    cfg = ResolveConfig(
        repos=repos,
        foundation=a.foundation_repo,
        pools={k: Path(v) for k, v in _kv(a.pool, "--pool")},
        host_cache=None if a.no_host_cache else Path(a.host_cache),
        installed={} if a.no_host_cache else host_installed(),
        forbidden_names=forbidden_names,
        forbidden_repos=forbidden_repos,
        extra_caches=[Path(c) for c in a.cache],
    )
    targets = list(a.targets)
    for tf in a.targets_file:
        targets += [t for t in (l.split("#", 1)[0].strip() for l in Path(tf).read_text().splitlines()) if t]
    lock = resolve(targets, cfg)
    Path(a.out).write_text(json.dumps(lock, indent=1) + "\n")
    print(summarize_lock(lock))
    return 1 if lock["problems"] else 0


def cmd_fetch(a: argparse.Namespace) -> int:
    lock = json.loads(Path(a.lock).read_text())
    fetched = fetch_missing(lock, Path(a.dest), dict(_kv(a.mirror, "--mirror")))
    Path(a.lock).write_text(json.dumps(lock, indent=1) + "\n")
    print(f"fetched {len(fetched)}: {' '.join(fetched)}")
    print(summarize_lock(lock))
    return 1 if lock["problems"] else 0


def cmd_populate(a: argparse.Namespace) -> int:
    lock = json.loads(Path(a.lock).read_text())
    manifest = populate(lock, Path(a.root).absolute(), post_install=not a.no_post_install)
    print(f"populated {a.root}: {len(manifest)} packages")
    return 0


def cmd_add(a: argparse.Namespace) -> int:
    added = add_packages(Path(a.root).absolute(), [Path(p) for p in a.packages], a.source,
                         allow_overwrite=a.allow_overwrite)
    for e in added:
        print(f"added {e['name']} {e['version']} ({e['source']})")
    return 0


def cmd_remove(a: argparse.Namespace) -> int:
    for e in remove_packages(Path(a.root).absolute(), a.names):
        print(f"removed {e['name']} {e['version']} ({e['source']})")
    return 0


def cmd_publish(a: argparse.Namespace) -> int:
    db = publish(Path(a.repo_dir), a.db_name, [Path(p) for p in a.packages])
    print(f"published {len(a.packages)} package(s) to {db}")
    return 0


def _enter_opts(a: argparse.Namespace) -> EnterOptions:
    conf = None if a.no_makepkg_conf else Path(a.makepkg_conf or DEFAULT_MAKEPKG_CONF)
    return EnterOptions(
        work=Path(a.work) if a.work else None, gpu=a.gpu, net=a.net, rw=a.rw,
        pkgdest=Path(a.pkgdest) if a.pkgdest else None,
        srcdest=Path(a.srcdest) if a.srcdest else None,
        ccache=Path(a.ccache) if a.ccache else None,
        makepkg_conf=conf, env=dict(_kv(a.setenv, "--setenv")),
    )


def cmd_enter(a: argparse.Namespace) -> int:
    cmd = a.command or ["bash"]
    args = slice_wrapped(bwrap_args(Path(a.root).absolute(), _enter_opts(a)) + cmd,
                         memory_max=a.memory_max)
    os.execvp(args[0], args)
    return 127


def cmd_verify(a: argparse.Namespace) -> int:
    allowlist = Allowlist() if a.no_allowlist else load_allowlist(Path(a.allowlist))
    report = verify_root(Path(a.root).absolute(), foundation=a.foundation_repo,
                         forbidden_repos=a.forbid_repo, expect_rocm=a.expect_rocm, allowlist=allowlist)
    print(json.dumps(report, indent=1))
    return 1 if report["violations"] else 0


# Each probe output (relative to the work dir, which the root sees as /build)
# and the output tree that its $ORIGIN RUNPATH entries must stay inside.
PROBE_OUTPUTS = {
    "hello/hello": "hello",
    "cmakelib/prefix/lib/libsaxpy.so": "cmakelib/prefix",
    "cmakelib/prefix/bin/saxpy_probe": "cmakelib/prefix",
    "pkgx/usr/lib/libsaxpy.so": "pkgx/usr",
    "pkgx/usr/bin/saxpy_probe": "pkgx/usr",
}
# Files the probe reads for embedded host paths: its ELF outputs and the
# extracted package metadata. The package archive itself is zstd-compressed,
# so its bytes would hide a path; run.sh extracts it to pkgx/.
PROBE_LEAK_SCAN = (*PROBE_OUTPUTS, "pkgx/.PKGINFO", "pkgx/.BUILDINFO")


def probe_leaks(work: Path, leaks: Iterable[str]) -> list[str]:
    """Probe outputs that embed one of LEAKS, or that are missing and so cannot be checked."""
    violations = []
    for rel in PROBE_LEAK_SCAN:
        path = work / rel
        if not path.is_file():
            violations.append(f"{rel}: missing, so it cannot be checked for host paths")
            continue
        data = path.read_bytes()
        violations += [f"{rel}: embeds host path {leak}" for leak in sorted(set(leaks)) if leak.encode() in data]
    return violations


def probe_runpath_violations(log: str) -> list[str]:
    """RUNPATH/RPATH entries in the probe's `readelf -d` output that are not allowed.

    An absolute entry must be /opt/rocm or below it. A $ORIGIN entry is
    resolved against the object's directory under /build and must stay inside
    that output's tree.
    """
    violations = []
    obj: str | None = None
    for line in log.splitlines():
        if line.startswith("## "):
            obj = line[len("## readelf "):].strip() if line.startswith("## readelf ") else None
            continue
        if "RUNPATH" not in line and "RPATH" not in line:
            continue
        m = re.search(r"\[(.*)\]", line)
        for entry in (m.group(1).split(":") if m else []):
            expanded = expand_origin(entry, posixpath.dirname(f"/build/{obj}")) if obj else None
            if expanded is not None:
                ok = obj in PROBE_OUTPUTS and path_under(expanded, (f"/build/{PROBE_OUTPUTS[obj]}",))
            else:
                ok = path_under(entry, ("/opt/rocm",))
            if not ok:
                violations.append(f"{obj or '(unknown object)'}: unexpected runpath entry {entry!r}")
    return violations


def cmd_probe(a: argparse.Namespace) -> int:
    root = Path(a.root).absolute()
    work = Path(a.work).absolute()
    if work.exists() and any(work.iterdir()):
        raise BuildRootError(f"probe work dir must be empty: {work}")
    opts = _enter_opts(a)
    opts.work, opts.gpu = work, True
    # The probe compiles with hipcc, CMake and makepkg, so like `enter` it runs
    # only under a memory limit in the build slice; slice_wrapped refuses otherwise.
    argv = slice_wrapped(bwrap_args(root, opts) + ["bash", "/build/run.sh"], memory_max=a.memory_max)
    shutil.copytree(PROBE_DIR, work, dirs_exist_ok=True)
    proc = subprocess.run(argv, check=False, capture_output=True, text=True)
    log = proc.stdout + proc.stderr
    (work / "probe.log").write_text(log)
    violations = [] if proc.returncode == 0 else [f"probe script exited {proc.returncode}"]
    for marker in ("vadd OK", "saxpy OK"):
        if marker not in log:
            violations.append(f"missing marker: {marker}")
    rows, link_viol = check_linkage(root, ldd_paths(log), foundation=a.foundation_repo,
                                    forbidden_repos=a.forbid_repo)
    violations += link_viol
    violations += probe_leaks(work, (str(root), str(work), str(Path.home())))
    violations += probe_runpath_violations(log)
    report = {"returncode": proc.returncode, "libraries": rows, "violations": violations,
              "rocm_version": verify_root(root, foundation=a.foundation_repo,
                                          forbidden_repos=a.forbid_repo, expect_rocm=None,
                                          check_needed=False)["rocm_version"]}
    (work / "probe-report.json").write_text(json.dumps(report, indent=1) + "\n")
    print("\n".join(line for line in log.splitlines() if line.startswith(("compiled", "vadd", "saxpy", "##"))))
    print(f"libraries checked: {len(rows)}; violations: {len(violations)}")
    for v in violations:
        print("VIOLATION:", v)
    return 1 if violations else 0


def _add_enter_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--work", help="host dir bound read-write at /build")
    p.add_argument("--gpu", action="store_true", help="bind /dev/kfd, /dev/dri and /sys")
    p.add_argument("--net", action="store_true", help="share the network and resolv.conf")
    p.add_argument("--rw", action="store_true", help="mount the root read-write")
    p.add_argument("--pkgdest", help="host dir bound at /pkgdest (PKGDEST)")
    p.add_argument("--srcdest", help="host dir bound at /srcdest (SRCDEST)")
    p.add_argument("--ccache", help="host dir bound at /ccache (CCACHE_DIR)")
    p.add_argument("--makepkg-conf", help=f"makepkg.conf bound at /etc/makepkg.conf (default {DEFAULT_MAKEPKG_CONF.name})")
    p.add_argument("--no-makepkg-conf", action="store_true", help="keep the root's packaged makepkg.conf")
    p.add_argument("--setenv", action="append", default=[], metavar="NAME=VALUE")
    p.add_argument("--memory-max", type=parse_size, metavar="SIZE",
                   help=f"memory limit for the command, such as 24G; {BUILD_SLICE}'s MemoryMax still applies "
                        f"(default: the available memory less {HOST_RESERVE // GIB} GiB, at most that MemoryMax)")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("resolve", help="resolve targets into a lock file")
    p.add_argument("--db", action="append", required=True, metavar="REPO=PATH", help="sync DB, in priority order")
    p.add_argument("--pool", action="append", default=[], metavar="REPO=DIR", help="dir holding a repo's package files")
    p.add_argument("--foundation-repo", action="append", required=True,
                   help="repo whose packages always win (repeat; earlier wins)")
    p.add_argument("--forbid-db", action="append", default=[], metavar="REPO=PATH",
                   help="repo whose package names must never come from the host cache")
    p.add_argument("--host-cache", default="/var/cache/pacman/pkg")
    p.add_argument("--no-host-cache", action="store_true",
                   help="ignore the host cache and the host's installed providers")
    p.add_argument("--cache", action="append", default=[],
                   help="extra dir of verified package files, such as a `fetch --dest` dir")
    p.add_argument("--targets-file", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("targets", nargs="*")
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser("fetch", help="download missing lock members, verified by sync-DB sha256")
    p.add_argument("lock")
    p.add_argument("--dest", required=True)
    p.add_argument("--mirror", action="append", default=[], metavar="REPO=URL")
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("populate", help="extract a lock into a fresh root")
    p.add_argument("lock")
    p.add_argument("root")
    p.add_argument("--no-post-install", action="store_true")
    p.set_defaults(func=cmd_populate)

    p = sub.add_parser("add", help="extract built packages into the root")
    p.add_argument("root")
    p.add_argument("packages", nargs="+")
    p.add_argument("--source", default="ashp-w2a")
    p.add_argument("--allow-overwrite", action="store_true")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("remove", help="delete packages' files from the root")
    p.add_argument("root")
    p.add_argument("names", nargs="+")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("publish", help="copy packages into a local repo and run repo-add "
                       "(no packages: create an empty repo DB)")
    p.add_argument("repo_dir")
    p.add_argument("db_name")
    p.add_argument("packages", nargs="*")
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("enter", help="run a command in the root")
    p.add_argument("root")
    _add_enter_flags(p)
    p.set_defaults(func=cmd_enter, command=[])

    for name, func in (("verify", cmd_verify), ("probe", cmd_probe)):
        p = sub.add_parser(name)
        p.add_argument("root")
        p.add_argument("--foundation-repo", action="append", required=True)
        p.add_argument("--forbid-repo", action="append", default=[])
        if name == "verify":
            p.add_argument("--expect-rocm")
            p.add_argument("--allowlist", default=str(DEFAULT_ALLOWLIST),
                           help="accepted NEEDED and RUNPATH findings (default: %(default)s)")
            p.add_argument("--no-allowlist", action="store_true", help="report every finding as a violation")
        else:
            _add_enter_flags(p)
            p.set_defaults(work=None)
        p.set_defaults(func=func)
    return ap


def split_command(argv: Sequence[str]) -> tuple[list[str], list[str]]:
    """Split `enter ROOT [flags] -- CMD...` so flags never leak into CMD."""
    argv = list(argv)
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def main(argv: Sequence[str] | None = None) -> int:
    own, command = split_command(sys.argv[1:] if argv is None else argv)
    a = build_parser().parse_args(own)
    if a.cmd == "enter":
        a.command = command
    elif command:
        raise SystemExit(f"{a.cmd} takes no command after --")
    if a.cmd == "probe" and not a.work:
        raise SystemExit("probe needs --work")
    try:
        return a.func(a)
    except BuildRootError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
