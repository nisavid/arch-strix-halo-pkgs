"""Publishing tests. Every repo here is made in a temporary folder."""

from __future__ import annotations

import fcntl
import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_NAME = "strix-halo-gfx1151"
UPDATE = REPO_ROOT / "tools/update_pacman_repo.py"
PUBLISH = REPO_ROOT / "tools/publish_pacman_repo.py"
AMERGE = REPO_ROOT / "tools/amerge"

pytestmark = [
    pytest.mark.usefixtures("no_real_sudo"),
    pytest.mark.skipif(
        any(shutil.which(tool) is None for tool in ("bsdtar", "makepkg", "repo-add", "vercmp")),
        reason="needs pacman's tools and bsdtar",
    ),
]


def make_archive(directory: Path, name: str, version: str, content: str = "") -> Path:
    tree = directory / f".tree-{name}"
    (tree / "usr").mkdir(parents=True)
    (tree / ".PKGINFO").write_text(
        f"pkgname = {name}\npkgbase = {name}\npkgver = {version}\npkgdesc = test\n"
        "url = https://example.org\nbuilddate = 1\npackager = test\nsize = 1\narch = any\n"
    )
    (tree / "usr" / name).write_text(f"{name} {version} {content}")
    archive = directory / f"{name}-{version}-any.pkg.tar.zst"
    subprocess.run(
        ["bsdtar", "-C", str(tree), "--zstd", "-cf", str(archive), ".PKGINFO", "usr"], check=True
    )
    shutil.rmtree(tree)
    return archive


def make_repo(directory: Path, packages: dict[str, str]) -> Path:
    directory.mkdir(parents=True)
    archives = [make_archive(directory, name, version) for name, version in packages.items()]
    subprocess.run(
        ["repo-add", "-q", str(directory / f"{REPO_NAME}.db.tar.zst"), *map(str, archives)],
        check=True,
    )
    return directory


def add_to_working(working: Path, name: str, version: str, content: str = "") -> Path:
    build = working.parent / "build" / f"{name}-{version}-{content}"
    build.mkdir(parents=True)
    archive = make_archive(build, name, version, content)
    subprocess.run(
        [sys.executable, str(UPDATE), "--package-dir", str(build), "--repo-dir", str(working)],
        check=True,
    )
    return archive


def versions(repo: Path) -> dict[str, str]:
    listing = subprocess.run(
        ["bsdtar", "-tf", str(repo / f"{REPO_NAME}.db.tar.zst")],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    entries = [line.removesuffix("/desc") for line in listing if line.endswith("/desc")]
    return {
        name: f"{version}-{release}"
        for name, version, release in (entry.rsplit("-", 2) for entry in entries)
    }


def contents(repo: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in repo.iterdir()}


def publish_argv(published: Path, working: Path, *args: str) -> list[str]:
    return [
        sys.executable,
        str(PUBLISH),
        "--repo-dir",
        str(working),
        "--publish-root",
        str(published),
        *args,
    ]


def publish(
    published: Path, working: Path, *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        publish_argv(published, working, *args), capture_output=True, text=True, env=env
    )


def publish_at_once(published: Path, working: Path, *argument_lists: list[str]) -> list[int]:
    processes = [
        subprocess.Popen(
            publish_argv(published, working, *args),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for args in argument_lists
    ]
    return [process.wait(timeout=60) for process in processes]


@pytest.fixture
def repos(tmp_path: Path) -> tuple[Path, Path]:
    packages = {"demo": "1.0-1", "crypto": "51.0.1-1", "pillow": "13.0.0-1"}
    published = make_repo(tmp_path / "srv/x86_64", packages)
    working = tmp_path / "work/repo"
    shutil.copytree(published, working, symlinks=True)
    return published, working


def test_publish_changes_only_the_named_package(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    add_to_working(working, "crypto", "52.0.0-1")
    add_to_working(working, "unasked", "1-1")
    before = contents(published)

    result = publish(published, working, "demo")

    assert result.returncode == 0, result.stderr
    assert versions(published) == {"demo": "1.1-1", "crypto": "51.0.1-1", "pillow": "13.0.0-1"}
    after = contents(published)
    archives_before = {name: data for name, data in before.items() if ".pkg.tar." in name}
    archives_after = {name: data for name, data in after.items() if ".pkg.tar." in name}
    assert archives_after.keys() - archives_before.keys() == {"demo-1.1-1-any.pkg.tar.zst"}
    assert all(archives_after[name] == data for name, data in archives_before.items())
    [backup] = (published.parent / "backups").iterdir()
    assert contents(backup) == before


@pytest.mark.parametrize(
    ("working_packages", "complaint"),
    [
        (
            {"demo": "1.1-1", "crypto": "46.0.7-1", "pillow": "13.0.0-1"},
            "crypto: 51.0.1-1 is published, the working repo has 46.0.7-1",
        ),
        (
            {"demo": "1.1-1", "crypto": "51.0.1-1"},
            "pillow: 13.0.0-1 is published, the working repo has none",
        ),
        (
            {"demo": "0.9-1", "crypto": "51.0.1-1", "pillow": "13.0.0-1"},
            "demo: 1.0-1 is published, the working repo has 0.9-1",
        ),
    ],
    ids=["older", "incomplete", "chosen-package-older"],
)
def test_publish_refuses_a_working_repo_behind_the_published_one(
    tmp_path: Path, repos, working_packages, complaint
):
    published, _ = repos
    working = make_repo(tmp_path / "stale", working_packages)
    before = contents(published)

    for args in (["demo"], ["--check"], ["--check", "demo"]):
        result = publish(published, working, *args)
        assert result.returncode == 2
        assert complaint in result.stderr
    assert contents(published) == before
    assert not (published.parent / "backups").exists()


def test_refresh_command_from_the_refusal_makes_the_working_repo_usable(tmp_path: Path, repos):
    published, _ = repos
    working = make_repo(tmp_path / "stale", {"demo": "1.0-1", "crypto": "46.0.7-1"})
    refusal = publish(published, working, "demo").stderr
    refresh = refusal.splitlines()[-1].split()
    assert refresh == ["rsync", "-a", f"{published}/", f"{working}/"]
    if shutil.which("rsync") is None:
        pytest.skip("needs rsync")

    subprocess.run(refresh, check=True)
    add_to_working(working, "demo", "1.1-1")

    result = publish(published, working, "demo")
    assert result.returncode == 0, result.stderr
    assert versions(published) == {"demo": "1.1-1", "crypto": "51.0.1-1", "pillow": "13.0.0-1"}


def test_publish_never_overwrites_a_published_version(repos):
    published, working = repos
    add_to_working(working, "pillow", "13.0.0-2")
    shutil.copy2(working / "pillow-13.0.0-2-any.pkg.tar.zst", published)
    (published / "pillow-13.0.0-2-any.pkg.tar.zst").write_bytes(b"other contents")
    rebuilt = make_archive(working.parent, "demo", "1.0-1", "rebuilt")
    shutil.copy2(rebuilt, working)
    subprocess.run(
        ["repo-add", "-q", str(working / f"{REPO_NAME}.db.tar.zst"), str(working / rebuilt.name)],
        check=True,
    )
    before = contents(published)

    result = publish(published, working, "demo", "pillow")

    assert result.returncode == 2
    assert "demo:" in result.stderr and "pillow:" in result.stderr
    assert result.stderr.count("raise pkgrel") == 2
    assert contents(published) == before


def test_publishing_again_changes_nothing(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    assert publish(published, working, "demo").returncode == 0
    before = contents(published)

    result = publish(published, working, "demo")

    assert result.returncode == 0
    assert "Nothing to publish" in result.stdout
    assert contents(published) == before


def test_publish_finishes_after_an_interruption_between_copy_and_repo_add(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    shutil.copy2(working / "demo-1.1-1-any.pkg.tar.zst", published)

    result = publish(published, working, "demo")

    assert result.returncode == 0, result.stderr
    assert versions(published)["demo"] == "1.1-1"


def test_publishes_at_the_same_time_all_take_effect(repos):
    published, working = repos
    names = ["demo", "crypto", "pillow", "extra"]
    for release in range(2, 7):
        for name in names:
            add_to_working(working, name, f"60-{release}")

        statuses = publish_at_once(published, working, *([name] for name in names))

        assert statuses == [0, 0, 0, 0]
        assert versions(published) == dict.fromkeys(names, f"60-{release}")
        assert (published / f"{REPO_NAME}.files.tar.zst").is_file()


def test_first_publishes_at_the_same_time_leave_one_whole_repo(tmp_path: Path, repos):
    _, working = repos
    for attempt in range(5):
        published = tmp_path / f"new-{attempt}/x86_64"

        statuses = publish_at_once(published, working, ["--initial"], ["--initial"])

        assert sorted(statuses) == [0, 2]
        assert versions(published) == versions(working)


def test_publish_waits_for_the_lock_on_the_published_folder(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    before = contents(published)
    descriptor = os.open(published, os.O_RDONLY)
    fcntl.flock(descriptor, fcntl.LOCK_EX)
    process = subprocess.Popen(
        publish_argv(published, working, "demo"), stdout=subprocess.PIPE, text=True
    )
    try:
        assert process.stdout.readline().startswith("Waiting for another publish")
        assert contents(published) == before
    finally:
        os.close(descriptor)
        process.communicate(timeout=60)

    assert process.returncode == 0
    assert versions(published)["demo"] == "1.1-1"


def test_publish_finishes_after_a_copy_was_cut_short(tmp_path: Path, repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    archive = "demo-1.1-1-any.pkg.tar.zst"
    # Copies into the staging folder stop partway; the backup's copies work.
    write_fake(
        tmp_path / "bin",
        "cp",
        f'case "$*" in *.partial/) printf cut > {published}/.partial/{archive}; exit 1;; esac\n'
        f'exec {shutil.which("cp")} "$@"\n',
    )

    result = publish(
        published,
        working,
        "demo",
        env={**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}"},
    )
    assert result.returncode == 1
    assert (published / ".partial" / archive).read_text() == "cut"
    assert not (published / archive).exists()
    assert versions(published)["demo"] == "1.0-1"

    result = publish(published, working, "demo")
    assert result.returncode == 0, result.stderr
    assert versions(published)["demo"] == "1.1-1"
    assert not (published / ".partial").exists()


def test_refusal_says_when_the_database_does_not_use_the_file_in_the_way(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    (published / "demo-1.1-1-any.pkg.tar.zst").write_bytes(b"cut")

    result = publish(published, working, "demo")

    assert result.returncode == 2
    assert "The database does not use that file" in result.stderr


def test_databases_that_disagree_are_refused_until_restored(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    assert publish(published, working, "demo").returncode == 0
    [backup] = (published.parent / "backups").iterdir()
    # What an interrupted repo-add leaves: a new .db beside the old .files.
    files = f"{REPO_NAME}.files.tar.zst"
    shutil.copy2(backup / files, published / files)

    for args in (["--check"], ["demo"]):
        result = publish(published, working, *args)
        assert result.returncode == 2
        assert "disagree about demo" in result.stderr

    database = f"{REPO_NAME}.db.tar.zst"
    shutil.copy2(backup / database, published / database)
    result = publish(published, working, "demo")
    assert result.returncode == 0, result.stderr
    assert versions(published)["demo"] == "1.1-1"


def test_a_database_cut_short_is_refused(repos):
    published, working = repos
    database = published / f"{REPO_NAME}.db.tar.zst"
    # Large enough that it still opens, and the cut shows only while reading.
    with tarfile.open(database, "w:zst") as archive:
        member = tarfile.TarInfo("demo-1.0-1/desc")
        member.size = 200_000
        archive.addfile(member, io.BytesIO(os.urandom(member.size)))
    database.write_bytes(database.read_bytes()[:100_000])

    result = publish(published, working, "--check")

    assert result.returncode == 2
    assert f"{database} is damaged" in result.stderr


def test_publish_succeeds_after_repo_add_left_its_temporary_files(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    leftovers = [published / f".tmp.{REPO_NAME}.{kind}.tar.zst" for kind in ("db", "files")]
    for leftover in leftovers:
        leftover.write_bytes(b"cut short")

    result = publish(published, working, "demo")

    assert result.returncode == 0, result.stderr
    assert versions(published)["demo"] == "1.1-1"
    assert not any(leftover.exists() for leftover in leftovers)


def test_publish_taken_back_by_a_restore_can_be_published_again(repos):
    published, working = repos
    database, files = f"{REPO_NAME}.db.tar.zst", f"{REPO_NAME}.files.tar.zst"
    add_to_working(working, "demo", "1.1-1")
    assert publish(published, working, "demo").returncode == 0
    add_to_working(working, "crypto", "52.0.0-1")
    assert publish(published, working, "crypto").returncode == 0
    before_undo = (published / files).read_bytes()
    subprocess.run(
        ["repo-add", database, "demo-1.0-1-any.pkg.tar.zst"],
        cwd=published,
        check=True,
        capture_output=True,
    )
    # What an interrupted undo leaves: a new .db beside the old .files.
    (published / files).write_bytes(before_undo)
    assert publish(published, working, "--check").returncode == 2

    newest = max((published.parent / "backups").iterdir())
    for name in (database, files):
        shutil.copy2(newest / name, published / name)

    # The restore took back the last publish, and the check doesn't say so.
    assert versions(published)["crypto"] == "51.0.1-1"
    assert publish(published, working, "--check").returncode == 0
    result = publish(published, working, "crypto")
    assert result.returncode == 0, result.stderr
    assert versions(published)["crypto"] == "52.0.0-1"
    assert versions(published)["demo"] == "1.1-1"


def test_check_changes_nothing(repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    before = contents(published)

    result = publish(published, working, "--check", "demo")

    assert result.returncode == 0
    assert "demo: 1.0-1 -> 1.1-1" in result.stdout
    assert contents(published) == before
    assert not (published.parent / "backups").exists()


def test_publish_refuses_a_published_folder_without_its_database(repos):
    published, working = repos
    (published / f"{REPO_NAME}.files.tar.zst").unlink()

    result = publish(published, working, "demo")

    assert result.returncode == 2
    assert "what it publishes is unknown" in result.stderr


def test_initial_publishes_everything_once(tmp_path: Path, repos):
    _, working = repos
    published = tmp_path / "new/x86_64"

    result = publish(published, working, "--initial")
    assert result.returncode == 0, result.stderr
    assert versions(published) == versions(working)

    again = publish(published, working, "--initial")
    assert again.returncode == 2
    assert "already publishes packages" in again.stderr


def write_fake(directory: Path, name: str, body: str) -> None:
    directory.mkdir(exist_ok=True)
    script = directory / name
    script.write_text(f"#!/bin/sh\n{body}")
    script.chmod(0o755)


def test_publish_reports_a_result_that_differs_from_the_request(tmp_path: Path, repos):
    published, working = repos
    add_to_working(working, "demo", "1.1-1")
    # A repo-add that also drops an unrelated package from the databases.
    write_fake(
        tmp_path / "bin",
        "repo-add",
        f'{shutil.which("repo-add")} "$@" && {shutil.which("repo-remove")} "$2" pillow\n',
    )

    result = publish(
        published,
        working,
        "demo",
        env={**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}"},
    )

    assert result.returncode == 1
    assert "pillow changed but was not chosen" in result.stderr
    [backup] = (published.parent / "backups").iterdir()
    assert f"Backup: {backup}" in result.stderr
    assert versions(backup)["pillow"] == "13.0.0-1"


def write_recipe(packages: Path, name: str, version: str, depends: str = "") -> Path:
    package_dir = packages / name
    package_dir.mkdir(parents=True, exist_ok=True)
    pkgver, pkgrel = version.rsplit("-", 1)
    (package_dir / "recipe.json").write_text(f'{{"package_name": "{name}"}}')
    (package_dir / "PKGBUILD").write_text(
        f"pkgname={name}\npkgver={pkgver}\npkgrel={pkgrel}\narch=(any)\n"
        f"depends=({depends})\nmakedepends=()\n"
    )
    return package_dir


@pytest.fixture
def amerge(tmp_path: Path, repos):
    """Run amerge with a sudo stand-in that logs its command and runs it, except pacman."""
    published, working = repos
    log = tmp_path / "sudo.log"
    write_fake(
        tmp_path / "bin",
        "sudo",
        f'echo "$*" >> {log}\n[ "$1" = -n ] && shift\n[ "$1" = -v ] && exit 0\n'
        '[ "$1" = pacman ] && exit 97\nexec "$@"\n',
    )
    env = {key: value for key, value in os.environ.items() if key not in {"PKGDEST", "PKGEXT"}}
    env["PATH"] = f"{tmp_path / 'bin'}:{env['PATH']}"

    def run(command: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(AMERGE),
                command,
                "-y",
                "--packages-root",
                str(tmp_path / "packages"),
                "--repo-dir",
                str(working),
                "--publish-root",
                str(published),
                "--state-root",
                str(tmp_path / "state"),
                *args,
            ],
            capture_output=True,
            text=True,
            env=env,
        )

    return run, published, working, log


def test_amerge_publish_adds_only_the_named_package(tmp_path: Path, amerge):
    run, published, working, log = amerge
    make_archive(write_recipe(tmp_path / "packages", "demo", "1.1-1"), "demo", "1.1-1")
    add_to_working(working, "crypto", "52.0.0-1")

    result = run("publish", "demo")

    assert result.returncode == 0, result.stdout + result.stderr
    assert versions(published) == {"demo": "1.1-1", "crypto": "51.0.1-1", "pillow": "13.0.0-1"}
    privileged = [line.split()[1] for line in log.read_text().splitlines() if line != "-v"]
    assert privileged == "install cp cp install cp mv rmdir repo-add".split()


def test_amerge_publish_refuses_a_stale_working_repo_before_touching_it(tmp_path: Path, amerge):
    run, published, working, log = amerge
    make_archive(write_recipe(tmp_path / "packages", "demo", "1.1-1"), "demo", "1.1-1")
    shutil.rmtree(working)
    make_repo(working, {"demo": "1.0-1", "crypto": "46.0.7-1"})
    published_before, working_before = contents(published), contents(working)

    result = run("publish", "demo")

    assert result.returncode == 1
    assert "crypto: 51.0.1-1 is published, the working repo has 46.0.7-1" in result.stdout
    assert "pillow: 13.0.0-1 is published, the working repo has none" in result.stdout
    assert contents(published) == published_before
    assert contents(working) == working_before
    assert log.read_text().splitlines() == ["-v"]


@pytest.fixture
def builds(tmp_path: Path) -> Path:
    """Replace makepkg with one that lists archives for real but logs builds and fails them."""
    log = tmp_path / "builds.log"
    log.touch()
    write_fake(
        tmp_path / "bin",
        "makepkg",
        f'[ "$1" = --packagelist ] && exec {shutil.which("makepkg")} "$@"\n'
        f'basename "$PWD" >> {log}\nexit 1\n',
    )
    return log


@pytest.mark.parametrize(
    "selection", [["crypto"], ["--deps", "demo"], ["--all"]], ids=["named", "deps", "all"]
)
def test_amerge_run_refuses_a_published_version_before_any_build(
    tmp_path: Path, amerge, builds: Path, selection: list[str]
):
    run, published, working, _ = amerge
    write_recipe(tmp_path / "packages", "aaa-new", "1-1")
    write_recipe(tmp_path / "packages", "crypto", "51.0.1-1")
    write_recipe(tmp_path / "packages", "demo", "1.1-1", depends="crypto")
    published_before, working_before = contents(published), contents(working)

    result = run("run", *selection)

    assert result.returncode == 1
    assert "crypto: 51.0.1-1 is already published" in result.stdout
    assert "Raise their pkgrel or leave them out." in result.stdout
    assert "demo:" not in result.stdout and "aaa-new:" not in result.stdout
    assert builds.read_text() == ""
    assert contents(published) == published_before
    assert contents(working) == working_before

    # With a higher pkgrel the same selection gets as far as building.
    write_recipe(tmp_path / "packages", "crypto", "51.0.1-2")
    assert run("run", *selection).returncode == 1
    assert builds.read_text() != ""


def test_amerge_run_refuses_a_version_older_than_the_published_one_before_any_build(
    tmp_path: Path, amerge, builds: Path
):
    run, _, _, _ = amerge
    write_recipe(tmp_path / "packages", "crypto", "46.0.7-1")

    result = run("run", "crypto")

    assert result.returncode == 1
    assert "crypto: 51.0.1-1 is already published, and this would build 46.0.7-1" in result.stdout
    assert builds.read_text() == ""
