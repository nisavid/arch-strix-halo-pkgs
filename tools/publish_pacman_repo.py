#!/usr/bin/env python3
"""Add chosen packages from the working repo to the published pacman repo.

The published repo is the source of truth. This tool only adds to it: it never
deletes or overwrites a published archive, and it refuses to run when the
working repo is older than the published repo or lacks something published.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import os
import shlex
import subprocess
import sys
import tarfile
from compression.zstd import ZstdError
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from package_archives import vercmp
from update_pacman_repo import DEFAULT_REPO_NAME, package_list, validate_repo_name


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO_DIR = REPO_ROOT / "repo/x86_64"
DEFAULT_PUBLISH_ROOT = Path(f"/srv/pacman/{DEFAULT_REPO_NAME}/x86_64")
# Archives are copied here, inside the published folder, and renamed once checked.
PARTIAL_DIR = ".partial"


class PublishRefused(RuntimeError):
    """The published repo was left as it was."""


class PublishFailed(RuntimeError):
    """The published repo may have been changed."""


@dataclass(frozen=True)
class RepoEntry:
    name: str
    version: str
    filename: str
    sha256: str
    members: dict[str, bytes]


@contextlib.contextmanager
def locked(publish_root: Path, operation: int) -> Iterator[int]:
    """Hold a lock on the published folder itself, which needs only read access."""
    descriptor = os.open(publish_root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(descriptor, operation | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"Waiting for another publish to {publish_root}", flush=True)
            fcntl.flock(descriptor, operation)
        yield descriptor
    finally:
        os.close(descriptor)


def desc_fields(desc: str) -> dict[str, str]:
    fields = {}
    for block in desc.split("\n\n"):
        key, _, value = block.strip().partition("\n")
        fields[key.strip("%")] = value
    return fields


def read_database(path: Path) -> dict[str, RepoEntry]:
    members: dict[str, dict[str, bytes]] = {}
    try:
        with tarfile.open(path) as archive:
            for member in archive:
                if member.isfile():
                    entry_dir, _, kind = member.name.removeprefix("./").partition("/")
                    members.setdefault(entry_dir, {})[kind] = archive.extractfile(member).read()
    except (EOFError, ZstdError, tarfile.TarError) as exc:
        raise PublishRefused(f"{path} is damaged: {exc}") from exc
    entries = {}
    for entry_dir, files in members.items():
        try:
            fields = desc_fields(files["desc"].decode("utf-8"))
            entry = RepoEntry(
                name=fields["NAME"],
                version=fields["VERSION"],
                filename=fields["FILENAME"],
                sha256=fields["SHA256SUM"],
                members=files,
            )
        except KeyError as exc:
            raise PublishRefused(f"{path}: entry {entry_dir} has no {exc}") from exc
        entries[entry.name] = entry
    return entries


def database_paths(root: Path, repo_name: str) -> tuple[Path, Path]:
    return root / f"{repo_name}.db.tar.zst", root / f"{repo_name}.files.tar.zst"


def read_published(publish_root: Path, repo_name: str) -> dict[str, RepoEntry]:
    try:
        names = set(os.listdir(publish_root)) - {PARTIAL_DIR}
    except FileNotFoundError:
        return {}
    if not names:
        return {}
    databases = database_paths(publish_root, repo_name)
    missing = [path.name for path in databases if path.name not in names]
    if missing:
        raise PublishRefused(
            f"{publish_root} is not empty but has no {' or '.join(missing)}, "
            "so what it publishes is unknown. Restore the databases from the newest backup, "
            "or empty the folder if its first publish was interrupted."
        )
    published, files = map(read_database, databases)
    disagreements = [
        name
        for name in sorted(published.keys() | files.keys())
        if name not in published
        or name not in files
        or (published[name].version, published[name].sha256)
        != (files[name].version, files[name].sha256)
    ]
    if disagreements:
        raise PublishRefused(
            f"{' and '.join(path.name for path in databases)} in {publish_root} disagree about "
            f"{', '.join(disagreements)}, probably because repo-add was interrupted. Restore "
            "both databases from the newest backup, then publish again."
        )
    return published


def read_working(repo_dir: Path, repo_name: str) -> dict[str, RepoEntry]:
    database = database_paths(repo_dir, repo_name)[0]
    return read_database(database) if database.exists() else {}


def sha256_of(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def check_working_is_current(
    working: dict[str, RepoEntry],
    published: dict[str, RepoEntry],
    *,
    repo_dir: Path,
    publish_root: Path,
) -> None:
    problems = []
    for name, entry in sorted(published.items()):
        mine = working.get(name)
        if mine is None:
            problems.append(f"{name}: {entry.version} is published, the working repo has none")
        elif mine.version != entry.version and vercmp(mine.version, entry.version) < 0:
            problems.append(
                f"{name}: {entry.version} is published, the working repo has {mine.version}"
            )
    if problems:
        raise PublishRefused(
            f"the working repo {repo_dir} is behind the published repo:\n  "
            + "\n  ".join(problems)
            + "\nBring it up to date from the published repo, then run "
            "tools/update_pacman_repo.py again for each package you still want to publish:\n  "
            + shlex.join(["rsync", "-a", f"{publish_root}/", f"{repo_dir}/"])
        )


def check_builds_are_new(
    package_dirs: list[Path], published: dict[str, RepoEntry], *, publish_root: Path
) -> None:
    problems = []
    for package_dir in package_dirs:
        for path in package_list(package_dir):
            name, version, release, _ = path.name.rsplit("-", 3)
            current = published.get(name)
            if current and vercmp(f"{version}-{release}", current.version) <= 0:
                problems.append(
                    f"{name}: {current.version} is already published, "
                    f"and this would build {version}-{release}"
                )
            elif (publish_root / path.name).exists():
                problems.append(f"{name}: {path.name} is already in the published repo")
    if problems:
        raise PublishRefused(
            "these packages would be built but could not be published:\n  "
            + "\n  ".join(problems)
            + "\nRaise their pkgrel or leave them out."
        )


def select_additions(
    names: list[str],
    working: dict[str, RepoEntry],
    published: dict[str, RepoEntry],
    *,
    repo_dir: Path,
    publish_root: Path,
) -> list[RepoEntry]:
    additions = []
    problems = []
    for name in names:
        entry = working.get(name)
        if entry is None:
            problems.append(f"{name}: not in the working repo; run tools/update_pacman_repo.py")
            continue
        source = repo_dir / entry.filename
        target = publish_root / entry.filename
        if not source.is_file() or sha256_of(source) != entry.sha256:
            problems.append(
                f"{name}: {source} is missing or differs from the working database; "
                "run tools/update_pacman_repo.py"
            )
            continue
        current = published.get(name)
        same_target = target.is_file() and sha256_of(target) == entry.sha256
        if target.exists() and not same_target:
            problem = (
                f"{name}: {target} exists with different contents. Published archives are "
                "never overwritten; raise pkgrel and rebuild"
            )
            if current is None or current.filename != entry.filename:
                problem += (
                    ". The database does not use that file, so if an interrupted copy left it, "
                    "you can delete it instead"
                )
            problems.append(problem)
        elif current and current.version == entry.version and current.sha256 != entry.sha256:
            problems.append(
                f"{name}: {entry.version} is already published with different contents; "
                "raise pkgrel and rebuild"
            )
        elif current and current.sha256 == entry.sha256 and same_target:
            print(f"{name} {entry.version} is already published")
        else:
            additions.append(entry)
    if problems:
        raise PublishRefused("cannot publish:\n  " + "\n  ".join(problems))
    return additions


def file_states(root: Path) -> dict[str, tuple[int, int, int]]:
    if not root.exists():
        return {}
    return {
        path.name: (stat.st_ino, stat.st_size, stat.st_mtime_ns)
        for path in root.iterdir()
        if path.name != PARTIAL_DIR
        for stat in [path.lstat()]
    }


def is_database_file(name: str, repo_name: str) -> bool:
    # repo-add writes .tmp.<database> first, and leaves it behind if interrupted.
    return name.removeprefix(".tmp.").startswith((f"{repo_name}.db", f"{repo_name}.files"))


def back_up(publish_root: Path, backup_root: Path, repo_name: str, run) -> Path:
    """Copy the databases and hard-link the archives, which are never rewritten."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = backup_root / f"{publish_root.name}-{stamp}"
    run("install", "-d", str(backup))
    paths = sorted(path for path in publish_root.iterdir() if path.name != PARTIAL_DIR)
    databases = [str(path) for path in paths if is_database_file(path.name, repo_name)]
    others = [str(path) for path in paths if not is_database_file(path.name, repo_name)]
    run("cp", "--archive", "--", *databases, f"{backup}/")
    if others:
        same_filesystem = backup.stat().st_dev == publish_root.stat().st_dev
        method = "--link" if same_filesystem else "--reflink=auto"
        run("cp", "--archive", method, "--", *others, f"{backup}/")
    return backup


def compare_with_backup(
    backup: Path | None,
    publish_root: Path,
    repo_name: str,
    additions: list[RepoEntry],
    states_before: dict[str, tuple[int, int, int]],
) -> list[str]:
    problems = []
    added = {entry.name: entry for entry in additions}
    after_paths = database_paths(publish_root, repo_name)
    before_paths = database_paths(backup, repo_name) if backup else (None, None)
    for before_path, after_path in zip(before_paths, after_paths, strict=True):
        before = read_database(before_path) if before_path else {}
        after = read_database(after_path)
        for name in sorted(before.keys() | after.keys() | added.keys()):
            entry = after.get(name)
            if name in added:
                wanted = added[name]
                if entry is None or (entry.version, entry.sha256) != (
                    wanted.version,
                    wanted.sha256,
                ):
                    problems.append(f"{after_path.name}: {name} {wanted.version} was not added")
            elif entry != before.get(name):
                problems.append(f"{after_path.name}: {name} changed but was not chosen")

    states_after = file_states(publish_root)
    added_files = {entry.filename for entry in additions}
    for name in sorted(states_before.keys() | states_after.keys()):
        if is_database_file(name, repo_name):
            continue
        if name in states_before:
            if states_after.get(name) != states_before[name]:
                problems.append(f"{name} was changed or removed")
        elif name not in added_files:
            problems.append(f"{name} appeared but was not chosen")
    return problems


def make_runner(*, sudo: bool, lock: int | None = None):
    def run(*argv: str) -> None:
        command = ["sudo", "-n", *argv] if sudo else list(argv)
        print(f"+ {shlex.join(command)}", flush=True)
        # Sharing the lock keeps it held if only this process is killed.
        subprocess.run(command, check=True, pass_fds=() if lock is None else (lock,))

    return run


def publish(
    additions: list[RepoEntry],
    published: dict[str, RepoEntry],
    run,
    *,
    repo_dir: Path,
    publish_root: Path,
    backup_root: Path,
    repo_name: str,
) -> None:
    backup = None
    states_before = file_states(publish_root)
    if states_before:
        backup = back_up(publish_root, backup_root, repo_name, run)
        print(f"Backup: {backup}")
        if read_published(backup, repo_name) != published:
            raise PublishRefused(f"{publish_root} changed during this publish; run it again.")

    try:
        new = [entry for entry in additions if entry.filename not in states_before]
        if new:
            partial = publish_root / PARTIAL_DIR
            copies = [partial / entry.filename for entry in new]
            sources = [str(repo_dir / entry.filename) for entry in new]
            run("install", "-d", str(partial))
            run(
                "cp",
                "--archive",
                "--dereference",
                "--remove-destination",
                "--",
                *sources,
                f"{partial}/",
            )
            for entry, copy in zip(new, copies, strict=True):
                if sha256_of(copy) != entry.sha256:
                    raise PublishFailed(f"{copy} differs from the working repo's copy")
            run("mv", "--update=none-fail", "--", *map(str, copies), f"{publish_root}/")
            run("rmdir", "--ignore-fail-on-non-empty", str(partial))
        targets = [publish_root / entry.filename for entry in additions]
        run(
            "repo-add",
            "--prevent-downgrade",
            str(database_paths(publish_root, repo_name)[0]),
            *map(str, targets),
        )
        problems = compare_with_backup(
            backup, publish_root, repo_name, additions, states_before
        )
        if problems:
            raise PublishFailed(
                "the result is not what was asked for:\n  " + "\n  ".join(problems)
            )
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        where = f"Backup: {backup}" if backup else "There was nothing to back up."
        raise PublishFailed(f"{exc}\n{where}") from exc


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Add chosen packages from the working repo to the published pacman repo"
    )
    parser.add_argument("packages", nargs="*", metavar="PKGNAME", help="package names to publish")
    parser.add_argument("--repo-dir", type=Path, default=DEFAULT_REPO_DIR, help="working repo")
    parser.add_argument(
        "--publish-root", type=Path, default=DEFAULT_PUBLISH_ROOT, help="published repo"
    )
    parser.add_argument(
        "--backup-root",
        type=Path,
        help="where backups go (default: backups/ beside the published repo)",
    )
    parser.add_argument("--repo-name", default=DEFAULT_REPO_NAME, help="repo database basename")
    parser.add_argument(
        "--allow-foreign-repo-name",
        action="store_true",
        help="allow a repo database basename that is known to belong to another local repo",
    )
    parser.add_argument(
        "--initial",
        action="store_true",
        help="publish the whole working repo; refused unless nothing is published yet",
    )
    parser.add_argument(
        "--check", action="store_true", help="run the checks and change nothing"
    )
    parser.add_argument(
        "--before-build",
        type=Path,
        action="append",
        default=[],
        metavar="PACKAGE_DIR",
        help="with --check: also refuse if building this PKGBUILD gives a version that is "
        "already published; repeatable",
    )
    parser.add_argument(
        "--sudo", action="store_true", help="run the commands that write with sudo -n"
    )
    args = parser.parse_args(argv)
    if args.initial and args.packages:
        parser.error("--initial takes no package names")
    if args.before_build and not args.check:
        parser.error("--before-build needs --check")
    if not (args.packages or args.initial or args.check):
        parser.error("name the packages to publish")
    return args


def select(
    args: argparse.Namespace, repo_dir: Path, publish_root: Path
) -> tuple[list[RepoEntry], dict[str, RepoEntry]]:
    """Run every check that changes nothing; return what to add and what is published."""
    published = read_published(publish_root, args.repo_name)
    working = read_working(repo_dir, args.repo_name)
    check_working_is_current(working, published, repo_dir=repo_dir, publish_root=publish_root)
    if args.initial and published:
        raise PublishRefused(f"{publish_root} already publishes packages; name the ones to add.")
    names = sorted(working) if args.initial else list(dict.fromkeys(args.packages))
    if args.initial and not names:
        raise PublishRefused(f"the working repo {repo_dir} has no packages.")
    check_builds_are_new(args.before_build, published, publish_root=publish_root)
    additions = select_additions(
        names, working, published, repo_dir=repo_dir, publish_root=publish_root
    )
    return additions, published


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_dir = args.repo_dir.resolve()
    publish_root = args.publish_root.resolve()
    backup_root = (args.backup_root or publish_root.parent / "backups").resolve()
    try:
        validate_repo_name(args.repo_name, allow_foreign=args.allow_foreign_repo_name)
        if not publish_root.exists():
            # There is no folder to lock yet. Check first, so a refusal creates nothing.
            select(args, repo_dir, publish_root)
            if args.check:
                print("Checks passed; nothing is published yet and nothing was changed.")
                return 0
            make_runner(sudo=args.sudo)("install", "-d", str(publish_root))
        with locked(publish_root, fcntl.LOCK_SH if args.check else fcntl.LOCK_EX) as lock:
            additions, published = select(args, repo_dir, publish_root)
            for entry in additions:
                before = published.get(entry.name)
                print(f"{entry.name}: {before.version if before else 'new'} -> {entry.version}")
            if args.check:
                print("Checks passed; nothing was changed.")
            elif additions:
                publish(
                    additions,
                    published,
                    make_runner(sudo=args.sudo, lock=lock),
                    repo_dir=repo_dir,
                    publish_root=publish_root,
                    backup_root=backup_root,
                    repo_name=args.repo_name,
                )
                print(f"Published {len(additions)} package(s) to {publish_root}")
            else:
                print("Nothing to publish.")
    except PublishFailed as exc:
        print(f"PACMAN_PUBLISH_FAILED: {exc}", file=sys.stderr)
        return 1
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"PACMAN_PUBLISH_REFUSED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
