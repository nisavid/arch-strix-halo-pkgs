import json
import re
import shlex
import tomllib
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGE = REPO_ROOT / "packages/python-cryptography-gfx1151"
VERSION = "51.0.1"
SHA256 = "1f763c5bcb70bd3edcf94ba085ea576de3e1f8ca77703b7c06838a67762d7483"


def _policy() -> dict:
    policies = tomllib.loads((REPO_ROOT / "policies/recipe-packages.toml").read_text())
    return policies["packages"]["python-cryptography-gfx1151"]


def _pkgbuild_array(pkgbuild: str, name: str) -> list[str]:
    match = re.search(rf"^{name}=\((.*?)\)$", pkgbuild, re.MULTILINE | re.DOTALL)
    assert match is not None, f"PKGBUILD has no {name} array"
    return shlex.split(match.group(1))


def test_cryptography_dependencies_match_the_declared_backend_and_openssl() -> None:
    policy = _policy()
    pkgbuild = (PACKAGE / "PKGBUILD").read_text()
    makedepends = _pkgbuild_array(pkgbuild, "makedepends")
    depends = _pkgbuild_array(pkgbuild, "depends")

    assert makedepends == policy["makedepends"]
    assert depends == policy["depends"]
    assert {"python-maturin", "python-setuptools"} <= set(makedepends)
    assert "python-setuptools-rust" not in makedepends
    assert {"openssl", "python-cffi"} <= set(depends)


def test_cryptography_source_pin_agrees_across_policy_and_rendered_files() -> None:
    policy = _policy()
    pkgbuild = (PACKAGE / "PKGBUILD").read_text()
    recipe = json.loads((PACKAGE / "recipe.json").read_text())
    source_dirs = re.findall(r'^\s*cd "\$srcdir/([^"]+)"$', pkgbuild, re.MULTILINE)

    assert policy["upstream_version"] == VERSION
    assert policy["sha256sums"] == [SHA256]
    assert policy["src_subdir"] == f"cryptography-{VERSION}"
    assert recipe["pkgver"] == VERSION
    assert recipe["policy"] == policy
    assert f"pkgver={VERSION}\n" in pkgbuild
    assert _pkgbuild_array(pkgbuild, "source") == [
        f"https://files.pythonhosted.org/packages/source/c/cryptography/cryptography-{VERSION}.tar.gz"
    ]
    assert _pkgbuild_array(pkgbuild, "sha256sums") == [SHA256]
    assert source_dirs == [policy["src_subdir"]] * 2
