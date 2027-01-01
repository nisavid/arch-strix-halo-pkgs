# python-pillow-gfx1151

## Maintenance Snapshot

- Recipe package key: `native_wheels`
- Scaffold template: `native-wheel-pypi`
- Recipe build method: `pip`
- Upstream repo: `https://github.com/python-pillow/Pillow`
- Package version: `13.0.0`
- Recipe revision: `3f15f9f (20260508, 17 commits touching recipe path)`
- Recipe steps: `32`
- Recipe dependencies: `cpython, pytorch`
- Recorded reference packages: `extra/python-pillow`
- Authoritative reference package: `extra/python-pillow`
- Advisory reference packages: `none`
- Applied source patch files/actions: `0`

## Recipe notes

This package is the Pillow output from the shared `native_wheels` recipe
phase. That phase also builds numpy, sentencepiece, zstandard, asyncpg,
duckdb, PyYAML, psutil, uvloop, httptools, msgspec, aiohttp, multidict,
yarl, and frozenlist from source with Zen 5 optimization flags, but those
outputs are tracked as separate packages or follow-up package lanes rather
than as dependencies of `python-pillow-gfx1151`.

Pillow covers image preprocessing for multimodal model and corpus-enrichment
paths. The package keeps Arch's image-library dependency shape while moving
the native extension onto the local amdclang native-wheel lane.


## Scaffold notes

- Part of the core Blackcat model/config stack and consumed by the local Mistral Common and TorchVision packages.
- Use the shared native-wheel renderer so amdclang, path remapping, and Zen 5 flags stay aligned with the other native wheel packages.

## Intentional Divergences

- Follows Arch's Pillow package shape while rebuilding the native extension through the Blackcat native-wheel compiler lane.
- Uses the current PyPI 13.0.0 release instead of the older Blackcat recipe example pin because this package is a normal Arch-facing local replacement.

## Update Notes

- Check Arch first for image-library dependency and optional-integration drift before updating.
- After publishing a rebuilt package, verify `from PIL import Image` and a tiny in-memory image round trip through the installed local Python lane.
- On 2026-09-22, update to Pillow 12.3.0 for the generation-C W2A closure (#110), built in the rootless C build root against TheRock 7.14.1 and python-gfx1151 3.14.7.
- On 2027-01-01, update to Pillow 13.0.0 for its security fixes (#220). 13.0.0-1 is built, installed, and published to the local package repository; docs/maintainers/current-state.md holds the test results and the two advisories that are still open.
- Generation C accepts Pillow 13.0.0 without a version pin. The next build of its root takes 13.0.0, and #110 validates it there. Before that root's next lock, build 13.0.0 in the generation C build root and publish that build, not the host-built 13.0.0-1, to `ashp-w2a`; otherwise the lock silently takes 12.3.0-1. Existing 12.3.0 results count only for 12.3.0.
- Upstream's wheels bundle patched copies of some image libraries. This package links the system ones, so at each update compare upstream's `patches/` directory and `.github/dependencies.json` with the system packages. At 13.0.0 upstream patches OpenJPEG 2.5.4 for OSV-2025-219; Arch's openjpeg2 2.5.4-1 predates that fix. The 13.0.0 build keeps JPEG 2000 support on.
- Read upstream's GitHub security advisories as well as OSV at each update.
- Pillow builds without an optional codec when its library is missing. After a build, check that freetype, lcms2, libtiff, openjpeg2, libwebp, libavif, libraqm, libimagequant, and libxcb are all linked.

## Maintainer Starting Points

- If an authoritative reference exists, diff the package against it first; when none is recorded, start from the current policy and document the source of each change.
- Use advisory references to scout neighboring packaging conventions without silently changing the baseline story.
- Keep reusable source changes in sibling patch files rather than leaving them as ad hoc PKGBUILD shell edits.
- Re-run `tools/render_recipe_scaffolds.py` after policy or recipe-manifest changes so the package-local docs stay in sync.
