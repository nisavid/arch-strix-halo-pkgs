import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
MODULE_PATH = REPO_ROOT / "tools/update_pacman_repo.py"
SPEC = importlib.util.spec_from_file_location("update_pacman_repo", MODULE_PATH)
assert SPEC and SPEC.loader
update_pacman_repo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(update_pacman_repo)


pytestmark = pytest.mark.usefixtures("no_real_sudo")


def pkg(path: Path, name: str, version: str) -> update_pacman_repo.PackageInfo:
    path.touch()
    return update_pacman_repo.PackageInfo(path=path, pkgname=name, pkgver=version)


def test_merge_preserves_unrelated_existing_repo_packages(tmp_path: Path):
    incoming = [
        pkg(
            tmp_path / "python-vllm-rocm-gfx1151-0.19.0-2-x86_64.pkg.tar.zst",
            "python-vllm-rocm-gfx1151",
            "0.19.0-2",
        )
    ]
    existing = [
        pkg(
            tmp_path / "lemonade-server-10.2.0-1-x86_64.pkg.tar.zst",
            "lemonade-server",
            "10.2.0-1",
        )
    ]

    selected = update_pacman_repo.merge_package_sets(incoming, existing)

    assert set(selected) == {"python-vllm-rocm-gfx1151", "lemonade-server"}
    assert selected["lemonade-server"].path == existing[0].path


def test_merge_keeps_newer_existing_version_when_incoming_is_stale(tmp_path: Path):
    incoming = [
        pkg(
            tmp_path / "python-vllm-rocm-gfx1151-0.19.0-1-x86_64.pkg.tar.zst",
            "python-vllm-rocm-gfx1151",
            "0.19.0-1",
        )
    ]
    existing = [
        pkg(
            tmp_path / "python-vllm-rocm-gfx1151-0.19.0-2-x86_64.pkg.tar.zst",
            "python-vllm-rocm-gfx1151",
            "0.19.0-2",
        )
    ]

    selected = update_pacman_repo.merge_package_sets(incoming, existing)

    assert selected["python-vllm-rocm-gfx1151"].path == existing[0].path


def test_merge_can_treat_current_outputs_as_authoritative(tmp_path: Path):
    incoming = [
        pkg(
            tmp_path / "python-vllm-rocm-gfx1151-0.19.0-1-x86_64.pkg.tar.zst",
            "python-vllm-rocm-gfx1151",
            "0.19.0-1",
        )
    ]
    existing = [
        pkg(
            tmp_path / "python-vllm-rocm-gfx1151-0.19.0-2-x86_64.pkg.tar.zst",
            "python-vllm-rocm-gfx1151",
            "0.19.0-2",
        )
    ]

    selected = update_pacman_repo.merge_package_sets(
        incoming,
        existing,
        incoming_authoritative=True,
    )

    assert selected["python-vllm-rocm-gfx1151"].path == incoming[0].path


def test_link_or_copy_noops_when_repo_file_is_already_selected(tmp_path: Path):
    package_path = tmp_path / "python-vllm-rocm-gfx1151-0.19.0-2-x86_64.pkg.tar.zst"
    package_path.write_text("package")

    update_pacman_repo.link_or_copy(package_path, package_path)

    assert package_path.read_text() == "package"


def test_expected_package_paths_come_from_makepkg_packagelist(tmp_path: Path, monkeypatch):
    package_dir = tmp_path / "pkg"
    package_dir.mkdir()
    expected_archive = package_dir / "demo-1-1-x86_64.pkg.tar.zst"
    expected_archive.touch()

    def fake_run(argv, **kwargs):
        assert argv == ["makepkg", "--packagelist"]
        assert kwargs["cwd"] == str(package_dir)
        return subprocess.CompletedProcess(argv, 0, stdout=f"{expected_archive}\n", stderr="")

    monkeypatch.setattr(update_pacman_repo.subprocess, "run", fake_run)

    assert update_pacman_repo.expected_package_paths(package_dir) == [expected_archive]


def test_default_repo_name_is_strix_halo(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "update_pacman_repo.py",
            "--package-dir",
            "packages/demo",
            "--repo-dir",
            "repo/x86_64",
        ],
    )

    args = update_pacman_repo.parse_args()

    assert args.repo_name == "strix-halo-gfx1151"
    assert args.repo_name != "nisavid"


def test_nisavid_repo_name_requires_explicit_override():
    try:
        update_pacman_repo.validate_repo_name("nisavid")
    except RuntimeError as exc:
        assert "PACMAN_REPO_NAME_REFUSED" in str(exc)
        assert "strix-halo-gfx1151" in str(exc)
    else:
        raise AssertionError("expected foreign repo database basename to fail")

    update_pacman_repo.validate_repo_name("nisavid", allow_foreign=True)


def test_repo_name_must_be_simple_database_basename():
    for repo_name in ("../nisavid", "nested/nisavid", ".", ".."):
        try:
            update_pacman_repo.validate_repo_name(repo_name, allow_foreign=True)
        except RuntimeError as exc:
            assert "simple filename" in str(exc)
        else:
            raise AssertionError(f"expected unsafe repo name to fail: {repo_name}")


def test_expected_package_paths_fail_when_current_archive_is_missing(
    tmp_path: Path,
    monkeypatch,
):
    package_dir = tmp_path / "pkg"
    package_dir.mkdir()
    expected_archive = package_dir / "demo-1-2-x86_64.pkg.tar.zst"

    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout=f"{expected_archive}\n", stderr="")

    monkeypatch.setattr(update_pacman_repo.subprocess, "run", fake_run)

    try:
        update_pacman_repo.expected_package_paths(package_dir)
    except RuntimeError as exc:
        assert "PACKAGE_ARCHIVE_MISSING" in str(exc)
        assert str(expected_archive) in str(exc)
    else:
        raise AssertionError("expected missing current archive to fail")


def test_main_reports_missing_current_archive_without_traceback(
    tmp_path: Path,
    monkeypatch,
    capsys,
):
    package_dir = tmp_path / "pkg"
    repo_dir = tmp_path / "repo"
    package_dir.mkdir()
    expected_archive = package_dir / "demo-1-2-x86_64.pkg.tar.zst"

    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout=f"{expected_archive}\n", stderr="")

    monkeypatch.setattr(update_pacman_repo.subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "update_pacman_repo.py",
            "--package-dir",
            str(package_dir),
            "--repo-dir",
            str(repo_dir),
            "--require-packagelist",
        ],
    )

    assert update_pacman_repo.main() == 2
    captured = capsys.readouterr()
    assert "PACKAGE_ARCHIVE_MISSING" in captured.err
    assert "Traceback" not in captured.err


def test_main_packagelist_publish_replaces_same_name_repo_entry(
    tmp_path: Path,
    monkeypatch,
):
    package_dir = tmp_path / "pkg"
    repo_dir = tmp_path / "repo"
    package_dir.mkdir()
    repo_dir.mkdir()
    current_archive = package_dir / "demo-1-1-x86_64.pkg.tar.zst"
    current_archive.write_text("current")
    repo_archive = repo_dir / "demo-2-1-x86_64.pkg.tar.zst"
    repo_archive.write_text("repo")
    unrelated_archive = repo_dir / "helper-1-1-x86_64.pkg.tar.zst"
    unrelated_archive.write_text("helper")

    def fake_expected_package_paths(path):
        assert path == package_dir.resolve()
        return [current_archive]

    def fake_read_package_infos(paths):
        infos = []
        for path in paths:
            if path.name.startswith("demo-1-"):
                infos.append(update_pacman_repo.PackageInfo(path, "demo", "1-1"))
            elif path.name.startswith("demo-2-"):
                infos.append(update_pacman_repo.PackageInfo(path, "demo", "2-1"))
            elif path.name.startswith("helper-"):
                infos.append(update_pacman_repo.PackageInfo(path, "helper", "1-1"))
        return infos

    def fake_run(argv, **kwargs):
        assert argv[0] == "repo-add"
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(update_pacman_repo, "expected_package_paths", fake_expected_package_paths)
    monkeypatch.setattr(update_pacman_repo, "read_package_infos", fake_read_package_infos)
    monkeypatch.setattr(update_pacman_repo.subprocess, "run", fake_run)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "update_pacman_repo.py",
            "--package-dir",
            str(package_dir),
            "--repo-dir",
            str(repo_dir),
            "--require-packagelist",
        ],
    )

    assert update_pacman_repo.main() == 0
    assert (repo_dir / current_archive.name).read_text() == "current"
    assert not repo_archive.exists()
    assert unrelated_archive.read_text() == "helper"
