import hashlib
import json
import re
import shlex
import tomllib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = REPO_ROOT / "packages/ctranslate2-gfx1151"
VERSION = "4.9.5"
# GitHub's patch for upstream commit 483e6311e184aae16a5fb35ea964ea898390959b.
UPSTREAM_PATCH = "0003-upstream-483e6311.patch"
UPSTREAM_PATCH_SHA256 = (
    "598fda078fd6bae06e2d2c9bed21e36b5a9fb02d45c6db74c878203e68734d50"
)


def _pkgbuild() -> str:
    return (PACKAGE / "PKGBUILD").read_text()


def _policy() -> dict:
    return json.loads((PACKAGE / "recipe.json").read_text())["policy"]


def _array(text: str, name: str) -> list[str]:
    match = re.search(rf"^ *{name}=\((.*?)^ *\)$", text, re.MULTILINE | re.DOTALL)
    assert match is not None, f"PKGBUILD has no {name} array"
    return shlex.split(match.group(1), comments=True)


def _function(text: str, name: str) -> str:
    match = re.search(rf"^{re.escape(name)}\(\) \{{\n(.*?)^\}}$", text, re.M | re.S)
    assert match is not None, f"PKGBUILD has no {name} function"
    return match.group(1)


def test_version_agrees_across_recipe_and_freshness_policy() -> None:
    recipe = json.loads((PACKAGE / "recipe.json").read_text())
    freshness = tomllib.loads(
        (REPO_ROOT / "policies/package-freshness.toml").read_text()
    )
    checks = {check["id"]: check for check in freshness["families"]["ctranslate2"]["checks"]}

    assert f"pkgver={VERSION}\n" in _pkgbuild()
    assert recipe["pkgver"] == VERSION
    assert recipe["policy"]["upstream_version"] == VERSION
    assert recipe["policy"]["source_refs"] == [
        f"git+https://github.com/OpenNMT/CTranslate2.git#tag=v{VERSION}"
    ]
    assert checks["release"]["recorded"] == VERSION


def test_every_source_is_recorded_and_checksummed() -> None:
    sources = _array(_pkgbuild(), "source")
    submodules = [source.removeprefix("git+") for source in sources[1:] if "git+" in source]

    assert sources[0].endswith("OpenNMT/CTranslate2.git#tag=v${pkgver}")
    assert sorted(submodules) == sorted(_policy()["submodule_refs"])
    assert len(_array(_pkgbuild(), "sha256sums")) == len(sources)


def test_every_patch_is_listed_recorded_and_applied_in_order() -> None:
    patches = sorted(path.name for path in PACKAGE.glob("*.patch"))
    prepare = _function(_pkgbuild(), "prepare")

    assert [name for name in _array(_pkgbuild(), "source") if name.endswith(".patch")] == patches
    assert _policy()["source_patches"] == patches
    assert re.findall(r"\b\d{4}-\S+?\.patch", prepare) == patches


def test_upstream_patch_is_unchanged() -> None:
    content = (PACKAGE / UPSTREAM_PATCH).read_bytes()
    checksums = dict(
        zip(
            _array(_pkgbuild(), "source"),
            _array(_pkgbuild(), "sha256sums"),
            strict=True,
        )
    )

    assert hashlib.sha256(content).hexdigest() == UPSTREAM_PATCH_SHA256
    assert checksums[UPSTREAM_PATCH] == UPSTREAM_PATCH_SHA256


def test_dependencies_match_the_recorded_policy() -> None:
    pkgbuild = _pkgbuild()
    library = _array(_function(pkgbuild, "package_ctranslate2-gfx1151"), "depends")
    python = _array(_function(pkgbuild, "package_python-ctranslate2-gfx1151"), "depends")
    makedepends = _array(pkgbuild, "makedepends")

    assert set(library) | set(python) - {"ctranslate2-gfx1151"} == set(_policy()["depends"])
    assert sorted(makedepends) == sorted(_policy()["makedepends"])
    assert "python-setuptools" in makedepends
    assert "python-setuptools" not in python


def test_packaging_keeps_bytecode_and_the_default_timestamp_path() -> None:
    pkgbuild = _pkgbuild()

    assert "PYTHONPYCACHEPREFIX" not in pkgbuild
    assert "PYTHONDONTWRITEBYTECODE" not in pkgbuild
    assert "CT2_USE_FUSED_TIMESTAMP_RULES" not in pkgbuild
