import json
import re
import shlex
import tomllib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = REPO_ROOT / "packages/python-pillow-gfx1151"
VERSION = "13.0.0"
SHA256 = "cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510"


def _policy() -> dict:
    policies = tomllib.loads((REPO_ROOT / "policies/recipe-packages.toml").read_text())
    return policies["packages"]["python-pillow-gfx1151"]


def _pkgbuild_array(pkgbuild: str, name: str) -> list[str]:
    match = re.search(rf"^{name}=\((.*?)\)$", pkgbuild, re.MULTILINE | re.DOTALL)
    assert match is not None, f"PKGBUILD has no {name} array"
    return shlex.split(match.group(1))


def test_pillow_dependencies_cover_the_linked_image_libraries() -> None:
    policy = _policy()
    pkgbuild = (PACKAGE / "PKGBUILD").read_text()
    makedepends = _pkgbuild_array(pkgbuild, "makedepends")
    depends = _pkgbuild_array(pkgbuild, "depends")

    assert makedepends == policy["makedepends"]
    assert depends == policy["depends"]
    assert {"pybind11", "python-setuptools", "libwebp", "tk"} <= set(makedepends)
    assert {
        "freetype2",
        "lcms2",
        "libavif",
        "libimagequant",
        "libjpeg-turbo",
        "libraqm",
        "libtiff",
        "libxcb",
        "openjpeg2",
        "zlib",
    } <= set(depends)


def test_pillow_source_pin_agrees_across_policy_and_rendered_files() -> None:
    policy = _policy()
    pkgbuild = (PACKAGE / "PKGBUILD").read_text()
    recipe = json.loads((PACKAGE / "recipe.json").read_text())
    source_dirs = re.findall(r'^\s*cd "\$srcdir/([^"]+)"$', pkgbuild, re.MULTILINE)

    assert policy["upstream_version"] == VERSION
    assert policy["sha256sums"] == [SHA256]
    assert policy["src_subdir"] == f"pillow-{VERSION}"
    assert recipe["pkgver"] == VERSION
    assert recipe["policy"] == policy
    assert recipe["recipe"]["src_dir"] == policy["src_subdir"]
    assert f"- Package version: `{VERSION}`\n" in (PACKAGE / "README.md").read_text()
    assert f"pkgver={VERSION}\n" in pkgbuild
    assert _pkgbuild_array(pkgbuild, "source") == [
        f"https://files.pythonhosted.org/packages/source/p/pillow/pillow-{VERSION}.tar.gz"
    ]
    assert _pkgbuild_array(pkgbuild, "sha256sums") == [SHA256]
    assert source_dirs == [policy["src_subdir"]] * 2
