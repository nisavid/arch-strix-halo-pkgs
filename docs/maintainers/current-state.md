# Current State

The package, deployment, and live-validation narrative below remains a
2026-06-15 snapshot. Dated records come first, newest first; older
reconciliations remain as dated history.

## 2027-01-01 Pillow 13.0.0 Update (Installed and Published)

The owner approved updating `python-pillow-gfx1151` early for its security
fixes ([#220](https://github.com/nisavid/arch-strix-halo-pkgs/issues/220)).
The package source moves from 12.3.0 to 13.0.0. Upstream's advisory list has
13 advisories fixed in 12.3.0 and 43 fixed in 13.0.0; two of those 56 affect
only Windows. The package carries no source patches, and every file the source
archive shares with the project's `13.0.0` tag is identical.

**Two advisories are still open with 13.0.0 installed:**

- GHSA-78g4-xqwv-q3g8 (OSV-2025-219, high) is a heap overflow in OpenJPEG 2.5.3
  and 2.5.4 that opening a JPEG 2000 image can reach. Upstream lists it as
  fixed in 13.0.0 because its wheels carry a patched OpenJPEG. This package
  links the system `openjpeg2`, and Arch's 2.5.4-1, built in September 2025, predates the
  February 2026 fix. Only a fixed `openjpeg2` closes it. 12.2.0 had the same
  exposure, and the 13.0.0 build keeps JPEG 2000 support on.
- CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9, low) is a crash in ImageMath integer
  division. Upstream lists 13.1.0, not yet released, as the fixed version.

States recorded separately:

- **Source updated:** 12.3.0 to 13.0.0.
- **Built:** `python-pillow-gfx1151 13.0.0-1`, sha256
  `1d7bf721561ddbaac8e150699de2ba4020548718a4ef4615ba001707383ca479`, on the
  host with python-gfx1151 3.14.6-1 and rocm-llvm-gfx1151 7.13.0-4. The first
  package had no Python bytecode, because `PYTHONPYCACHEPREFIX` was set while
  it was made. It was repackaged with that unset; the eight compiled
  modules are byte-identical in both.
- **Linked:** freetype2, lcms2, libtiff, libjpeg-turbo, openjpeg2, libwebp,
  libavif, libraqm, libimagequant, libxcb, and zlib, the same set as 12.2.0.
- **Tested before installation**, on the unpacked package with the GPU hidden:
  upstream's `selftest.py` passes its 59 tests. Upstream's full `Tests/` suite,
  from the source tree of the `13.0.0` tag, has 5,754 passes, one failure, 47
  skips, and three expected failures.
- **Installed:** by the owner on 2027-01-01, replacing 12.2.0-1. `pacman -Qkk`
  reports no altered files.
- **Installed-smoked:** the checks listed below pass.
- **Published:** 2027-01-01, to the local package repository. In its package
  and file databases only the new Pillow entry was added, and its checksum
  matches the archive.
- **Live-scenario validated:** no.

The one failure is `Tests/test_qt_image_qapplication.py::test_sanity`, which
expects exact pixels from an image drawn through a Qt label. It fails the same
way with 12.2.0 on this desktop, which runs at 2x scale, and passes with both
versions on Qt's offscreen display at 1x.

The installed checks ran on the CPU:

- Every codec and feature listed above loads. Small PNG, BMP, TIFF, PPM, TGA,
  GIF, JPEG, JPEG 2000, WebP, AVIF, and EPS images open correctly.
- Matplotlib saves and reads its image formats, including a 16-bit PNG and an
  animated GIF. Inkscape's extension library loads and its array call works.
- TorchVision converts 8-bit and 16-bit images. 13.0.0 no longer accepts an
  `Image.fromarray` mode that changes the data type, and the packaged release
  avoids that call on Pillow 11.3 and later.
- Keras `save_img` with its default scaling writes a PNG. With `scale=False`, a
  single-channel array with values above 255 becomes a mode `I` image, and
  saving that as PNG now raises an error. 12.2.0 wrote a 16-bit PNG instead,
  exact from 0 to 65535 and clipped only outside that range.

Not tested:

- What upstream's suite skipped: tests for Windows, macOS, or upstream's CI;
  cases whose image files are not in the tag; tests that need `olefile`, Arro3,
  Nanoarrow, or a Polish locale; screen capture, which failed on this desktop;
  and three cases that do not apply to this build or its test font.
- Whether the OpenJPEG overflow can be triggered here. It is listed as open
  because the library predates the fix.
- GPU use, the other installed packages that use Pillow, and generation C.

Generation C accepts 13.0.0 without a version pin. Nothing in it is rebuilt for
this now: the next build of its W2A root takes 13.0.0, and
[#110](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110) validates it
there. Before the next root lock, build 13.0.0 in the generation C build root
and publish that build to `ashp-w2a`; the host-built package above is not for
that repository. The target lists name Pillow without a minimum version, so a
lock made earlier silently takes 12.3.0-1 again. Until then the root holds
12.3.0-1. The existing 12.3.0 results stay on record and count only for 12.3.0.
The `pillow-12.3.0-pypi` ledger record stays with #110 and becomes superseded
once that root has 13.0.0.

This section records no freshness sweep.

## 2026-10-16 Freshness Dispositions and Confirming Sweep

The daily metadata sweep adds five candidate records without changing C's
selected sources, package versions, or existing validation gates:

- AutoRound `0.16.1` remains rejected under the approved upstream-scope
  exclusion. This is a scope disposition, not a release-content assessment.
- llama.cpp stable tag `0.7.0`, ROCm PyTorch release/2.12 head
  `0227fa244edde8531084b5aa30837d8424a2fcce`, stable-diffusion.cpp master
  `8cd731e7b4667eb8f40a153315b9a7125d09a58d`, and matching Transformers
  PyPI/tag release `5.20.0` are tracked at
  [post-closeout source assessment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).

The llama.cpp record binds its stable tag and both independent Arch
baselines. Its legacy b-number release check reports `v0.7.0` as `current`;
that observation stays informational rather than becoming a second equivalent
release selector. The checker requires selected equivalent release providers
to share one literal latest value. The initial confirming attempt that
selected both `v0.7.0` and `0.7.0` exited 10; the revised record preserves
both observations without claiming that the checker normalized them.

Earlier candidate records, C's llama.cpp `0.4.1` and Lemonade coupling,
ROCm PyTorch `13da086`, stable-diffusion.cpp `c92d73c`, and Transformers
`5.18.0` remain unchanged. Independent distribution baselines are bound
separately; this increment terminalizes no earlier record.

The initial daily sweep completed at `2026-10-16T11:44:07Z` with five
unhandled families and no provider failure. The changed ledger invalidated
the cache. The final cache-aware sweep completed at
`2026-10-16T11:53:24Z`, with `cache.used = false`, and exited 0 under
`--json --fail-on actionable`. Its 51 families comprise 28 stable updates,
five branch-head movements, four baseline drifts, and 14 current families.
Effective results are 40 tracked, six rejected, and five current, with no
action-required result or provider failure. Explicit tracker validation
exited 0 with all 13 active issue gates open. The focused checker and
model-closure-move tests pass 170 tests; this is not a full-suite result.

These are metadata dispositions, not release-content, security,
dependency-compatibility, recursive-submodule, patch, or runtime assessments.
No package source, build, deployment/installation, installed smoke, server,
GPU, or live-scenario state changed. The next sweep is due 24 hours after
the final completion, or sooner after a relevant policy, package, ledger,
checker, or source-metadata change.

## 2026-10-15 Freshness Reconciliation After the Model-Closure Merge

The October 12–15 metadata observations are reconciled with the published
[model-closure move](https://github.com/nisavid/arch-strix-halo-pkgs/pull/198),
merged on October 15 at `8f2d752c192eb089b1d6511213b2c20861277ce0`.
[The closure ticket](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183)
is closed. Its source, isolated-root build and CPU evidence remain distinct
from host installation and GPU qualification.

The candidate ledger preserves the closure's Transformers, tokenizers, vLLM
and aiohttp records, source cursors, and superseded selections. Active
Transformers and tokenizers obligations point to
[assembled-C requalification](https://github.com/nisavid/arch-strix-halo-pkgs/issues/194);
aiohttp's host gates remain with
[the serving closure](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110).
The five overlapping aiohttp, NumPy, Arch Python, Lemonade and
stable-diffusion.cpp observations have one record per candidate identity,
with distinct upstream and distribution values bound separately. The
October 11–15 dated sweep sections remain below.

The old-base October 15 branch's final tracker check exited 10 after the
closure ticket closed. That invalidated its operational closeout; its
earlier passing check is only dated history. The reconciled tree's forced
upstream sweep completed at `2026-10-15T11:43:12Z`, with
`cache.used = false`, and exited 0 under
`--refresh --json --fail-on actionable`. Across 51 families it reports
28 stable updates, five branch-head movements, four baseline drifts and
14 current families. Effective results are 40 tracked, six rejected and
five current, with no actionable status or provider failure. Explicit
tracker validation also exited 0 with all 13 active issue gates open.
The checker tests pass 160 tests, and the model-closure contract tests
pass 34. These are focused CPU source checks, not a full-suite or runtime
result.

This integration changes only freshness records and their dated status
documentation relative to the published closure. It selects no further
package source and performs no build, deployment/installation,
installed smoke, server, GPU or live-scenario validation. The next sweep
is due 24 hours after this completion, or sooner after a relevant policy,
package, ledger, checker or source-metadata change. The remaining
qualification and host gates stay open.

## 2026-10-15 Freshness Dispositions and Confirming Sweep

The daily metadata sweep tracks five newly unmatched observations without
changing generation C's selected package sources or versions:

- CTranslate2 release `4.8.3` with newly changed AUR baseline `4.8.3-1`,
  pydantic-core Arch primary `2.50.1-1` with independent PyPI `2.50.1`,
  ROCm PyTorch release/2.12 head
  `9af6bce78e14cea8a4279db4fd23b26b8c196a7d` with Arch `2.14.1-1`, and
  stable-diffusion.cpp master `120e3e875c5501c1babb50c0966122cb569d12d4`
  with unchanged AUR `r948.228c707-1` at
  [post-closeout source assessment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).
- Unchanged Lemonade fork
  `3df36c4c5da16eedc6dca54c858be3347ccdf6a9` with new independent upstream
  baseline `2026.42.1` at
  [deferred calver packaging](https://github.com/nisavid/arch-strix-halo-pkgs/issues/163).

The selected CTranslate2 `4.8.2`, ROCm PyTorch `13da086`,
stable-diffusion.cpp `c92d73c`, Lemonade source, and their existing owner gates
remain unchanged. Earlier observations and adopted records remain intact;
this increment terminalizes none of them. The independent primary and
baseline observations are bound separately in
`docs/maintainers/update-candidates.toml`.

The initial cache-aware sweep completed at `2026-10-15T10:29:53Z` with five
unhandled families and no provider failure. The changed ledger invalidated
the old cache. The confirming cache-aware sweep completed at
`2026-10-15T10:35:18Z` with `cache.used = false` and exited 0 under
`--json --fail-on actionable`. Its 51 families comprise 30 stable updates,
five branch-head movements, four baseline drifts, and 12 current families.
Effective results are 40 tracked, six rejected, and five current, with no
action-required result or provider failure. Explicit tracker validation
exited 0 with all 13 unique active issue gates open. The focused checker
suite passes 160 tests; this is not a full-suite or installed-runtime result.

These are metadata dispositions, not release-content, security,
dependency-compatibility, recursive-submodule, patch, or runtime assessments.
No package source, build, deployment/installation, installed smoke, server,
GPU, or live-scenario state changed. The next sweep is due 24 hours after
the confirming completion, or sooner after a relevant policy, package,
ledger, checker, or source-metadata change. The
[model-closure PR](https://github.com/nisavid/arch-strix-halo-pkgs/pull/198)
still precedes this overlapping freshness checkpoint's integration; preserve
both sets of records and renew affected checks and reviews on the combined
tree.

## 2026-10-13 Freshness Dispositions and Confirming Sweep

The daily metadata sweep tracks two newly unmatched observations at
[post-closeout source assessment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147):
CTranslate2 `4.8.3` and stable-diffusion.cpp master
`1d0a58a35050d285b1d6fb1bc68a92924d35825e`. The independent
stable-diffusion.cpp AUR baseline remains `r948.228c707-1` and is bound
separately in `docs/maintainers/update-candidates.toml`.

Generation C's selected CTranslate2 `4.8.2` security-exception refresh and
[its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/120)
remain unchanged. Its selected stable-diffusion.cpp `c92d73c` rebuild and
[its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/121)
also remain unchanged. The October 12 `d637cfb` observation and
[the model-closure PR's](https://github.com/nisavid/arch-strix-halo-pkgs/pull/198)
intervening `2988060` record remain retained for the acknowledged integration;
this increment terminalizes none of them.

The initial cache-aware sweep completed at `2026-10-13T21:06:27Z` with two
unhandled families and no provider failure. The changed ledger invalidated
the old cache. The confirming cache-aware sweep completed at
`2026-10-13T21:10:03Z` with `cache.used = false` and exited 0 under
`--json --fail-on actionable`. Its 51 families comprise 29 stable updates,
five branch-head movements, five baseline drifts, and 12 current families.
Effective results are 40 tracked, six rejected, and five current, with no
action-required result or provider failure.

Explicit tracker validation exited 0 with all 13 unique active issue gates
open. The focused checker suite passes 160 tests, and whitespace checks pass.
This is not a full-suite or installed-runtime result.

These are metadata dispositions, not release-content, security,
dependency-compatibility, recursive-submodule, patch, or runtime assessments.
No package source, selected version, build, deployment/installation, installed
smoke, server, GPU, or live-scenario state changed. The next sweep is due 24
hours after the confirming completion, or sooner after a relevant policy,
package, ledger, checker, or source-metadata change. Integration of the
model-closure PR remains an invalidating change; its protected merge precedes
the overlapping freshness checkpoint's integration and renewed checks/review.

## 2026-10-12 Main-Based Freshness Dispositions

The daily metadata sweep handles eight newly unmatched observations without
changing package sources, freshness cursors, or generation C's selected
versions. `docs/maintainers/update-candidates.toml` records:

- aiohttp `3.14.5` at the existing
  [serving-closure integration gate](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110),
  preserving the owner-selected exception in the
  [model-closure move](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183).
- Arch Python `3.14.8-1` and the separate CPython `3.14.8` observation at the
  [existing admitted-foundation gate](https://github.com/nisavid/arch-strix-halo-pkgs/issues/108).
- Lemonade fork `3df36c4c5da16eedc6dca54c858be3347ccdf6a9` and independent
  upstream baseline `2026.41.1` at
  [deferred calver packaging](https://github.com/nisavid/arch-strix-halo-pkgs/issues/163).
- AITER `0.1.25`, NumPy `2.5.4` with Arch `2.5.4-1`, pydantic-core's
  independent PyPI baseline `2.50.1`, llama.cpp's updated ggml-hip baseline
  `0.26.0-1`, and stable-diffusion.cpp master
  `d637cfb935feb2254898a8f1524046c958f3df80` with unchanged AUR
  `r948.228c707-1` at
  [post-closeout assessment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).

Five families overlap the October 11 records in the unmerged
[model-closure PR](https://github.com/nisavid/arch-strix-halo-pkgs/pull/198)
at `1cbfc38049785aab774c7af2525d7fddd103f352`: aiohttp, Python, Lemonade,
NumPy, and stable-diffusion.cpp. Preserve that PR's source/build evidence and
reconcile overlapping ledger identities before the second landing. The newer
NumPy Arch baseline and stable-diffusion.cpp master are separate observations,
not reasons to discard its dated evidence. Existing selected and historical
records remain intact; this metadata update terminalizes none of them.

The initial main-based discovery completed at `2026-10-12T17:22:12Z` with
eight unhandled families and no provider failure. The uncached confirming
sweep against this ledger completed at `2026-10-12T17:34:14Z` and exited 0
with `--json --fail-on actionable`. Its 51 families comprise 29 stable
updates, five branch-head movements, five baseline drifts, and 12 current
families. Effective results are 40 tracked, six rejected, and five current,
with no action-required result or provider failure. Explicit tracker
validation exited 0 with all 13 unique active issue gates open.

The focused checker suite passes 160 tests. Bare `pytest` still stops during
collection because the installed Transformers requires Hugging Face Hub
`<2.0` beside installed Hub `2.1.1`. A separate offline CPU diagnostic passes
1,587 tests with two skips after excluding only
`tests/test_torchao_vllm_smoke.py`; that exclusion is not a full-suite pass or
a host repair. The model-closure and assembled-C gates remain responsible for
their own current compatibility evidence.

This sweep supplies metadata dispositions, not new release-content, security,
dependency-compatibility, patch, or runtime assessment. No package source,
build, deployment/installation, installed smoke, server, GPU, or live-scenario
state changed. The next sweep is due 24 hours after the confirming sweep,
or sooner after a relevant policy, package, ledger, checker, or source-metadata
change, including integration of the model-closure PR.

## 2026-10-11 Model Closure Move to Transformers 5.18.0 and Hugging Face Hub 2.x

[The model-closure move](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183) changed the package sources, the build-root
closure targets, the freshness cursors and the candidate records on
2026-10-10, and rebuilt the closure into a fresh isolated build root on
2026-10-11. Nothing was installed on the host, and no GPU ran.

Owner decisions this record follows, as recorded on
[the issue](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183) and its comments:

- **2026-10-05:** generation C moves to Transformers 5.18.0 and
  huggingface-hub 2.x, admitted under the build-breakage exception.
  Transformers 5.16.1 and 5.17.0 require `huggingface-hub<2.0` and fail at
  import beside Arch's huggingface-hub 2.x.
- **2026-10-05:** the vLLM 0.30.0 rebuild carries the `pixtral.py` hunk of
  [vllm#56108](https://github.com/vllm-project/vllm/pull/56108) and six
  v0.31.0 security and multimodal cache fixes.
- **2026-10-05:** the host waits for generation C. It keeps Transformers
  5.8.1, which fails at import beside its huggingface-hub 2.1.1, until C is
  activated, and gets no interim repair.
- **2026-10-10:** tokenizers moves to 0.23.3 in the same step.
- **2026-10-10, phase split:** every GPU rerun under 5.18 and the
  online-download check moved, unchanged, to
  [GPU-lane requalification on assembled C](https://github.com/nisavid/arch-strix-halo-pkgs/issues/194). The closure move closes
  on built packages, the vLLM fixes each with a recorded check, tokenizers
  0.23.3, and a passing CPU drive in the rebuilt root. No requirement is
  waived.
- **2026-10-11:** aiohttp moves to 3.14.5 in the same rebuild, under the
  security exception
  ([comment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183#issuecomment-6106254102)).
- **2026-10-11:** [vllm#57731](https://github.com/vllm-project/vllm/pull/57731)
  is not carried, and
  [vllm#60022](https://github.com/vllm-project/vllm/pull/60022) is tracked,
  not carried
  ([comment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183#issuecomment-6106254102)).
- **2026-10-11:** tokenizers 0.23.3-1 and vLLM 0.30.0-2, each rebuilt once
  under an unchanged version, keep those versions; and the rebuilt root is
  swapped into the default root path
  ([comment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183#issuecomment-6111579499)). The earlier builds never left
  the build repo. The first CPU drive ran on them; the final drive, on the
  later builds, superseded it.

The states are recorded separately:

- **Source updated:** yes. `python-transformers-gfx1151` 5.18.0-1,
  `python-tokenizers-gfx1151` 0.23.3-1, `python-aiohttp-gfx1151` 3.14.5-1 and
  `python-vllm-rocm-gfx1151` 0.30.0-2, each pinned to its published source
  digest.
- **Package built:** yes, all four, in isolated generation-C build roots on
  2026-10-11, and published to the W2A build repo. tokenizers 0.23.3-1 and
  vLLM 0.30.0-2 were each built twice under one version, because the first
  review changed them; the accepted builds are the later ones. Each accepted
  package's `.BUILDINFO` PKGBUILD checksum equals the committed PKGBUILD.
  [Generation-C Build Root](c-build-root.md#what-ran-on-2026-10-11-in-order)
  has the order and what differed.
- **Deployed/installed:** in the rebuilt isolated root only. It was swapped
  into the default root path at `2026-10-11T17:12:43Z`, and the 2026-09-25
  root is kept beside it. Not on the host.
- **Installed-smoked:** in that root only: `verify`, the backport smoke tool
  and the CPU drive below, with the smoke tool rerun after its exit-status
  fix on 2026-10-13. Not on the host.
- **Live-scenario validated:** no. GPU evidence is not part of the closure
  move.

### The rebuilt root

[Generation-C Build Root](c-build-root.md#w2a-model-closure-move-183) has the
procedure and what a re-lock moves. The results:

- **Lock.** One lock from the four targets files covers the whole assembled
  root: 610 packages, with no problem after two files were fetched. The
  rebuilt root's manifest equals that lock, package for package, by version
  and digest. Against the 2026-09-25 root it adds httpx2, httpcore2,
  truststore and tomlkit and changes 107 versions. Six of those are this
  move (Transformers, tokenizers, aiohttp, vLLM, huggingface-hub 1:1.32.0 to
  1:2.1.1 and click 8.3.3 to 8.5.0), and the other 101 are sync DB movement.
- **`verify`.** 610 packages and 4,153 ELF files, with no violation, after
  the allowlist took VTK 9.7's optional library names. The same held at the
  default path after the swap, where the manifest again equalled the lock.
- **CPU drive.** Run without a GPU against the rebuilt root after the last
  package was added: `RESULT PASS`, 122 of 122 gate checks, finished at
  `2026-10-11T07:19:35Z`. The drive is the one of the
  [2026-09-29 validation of record](#2026-09-29-w2a-vllm-0300-validation-of-record),
  with the same staged tools and scenarios; its harness is session tooling
  that this repo does not track. The comparison baseline is the report of
  that validation's rerun on 2026-10-01, kept with the harness and not in
  this repo. Compared by item name and pass or fail status (159 items), one
  item differs, and it is informational (next bullet). Six informational
  items fail where five did; the other five are the known gaps from before
  (torchaudio, AMD Quark, AITER, a drive check that calls the multimodal
  hasher with an outdated signature, and the top-level module map). Within
  the module-map item, the set of imported top-level modules gains `httpx2`,
  `httpcore2` and `truststore` and loses `httpcore`; the item's status is
  unchanged. The build-root record has the drive's memory figures.
- **OpenTelemetry.** The drive's one changed item is informational: vLLM's
  `is_otel_available()` is false, because Arch `extra` holds a
  [split OpenTelemetry set](https://github.com/nisavid/arch-strix-halo-pkgs/issues/196). vLLM uses the exporters only when a
  trace endpoint is configured, and no tracked scenario configures one.

### vLLM 0.30.0-2

The package stays on upstream v0.30.0 and carries eight upstream backports on
top of the 0016 carry. Each is the source change of one vLLM pull request
that is in v0.31.0. [Patch Inventory](../patches.md) describes each one.

- 0017 ([#56108](https://github.com/vllm-project/vllm/pull/56108),
  `pixtral.py` only, so Laguna stays unsupported on Transformers 5.18) and
  0018 ([#59613](https://github.com/vllm-project/vllm/pull/59613), the
  MiniMax-M3 video processor) keep vLLM 0.30.0 working on Transformers 5.18.
- 0019 ([#58830](https://github.com/vllm-project/vllm/pull/58830)) rejects
  per-request `mm_processor_kwargs` and `media_io_kwargs` with HTTP 400 unless
  the server sets `--trust-request-mm-kwargs`. This changes default server
  behavior: a client that sends either field per request needs the server
  flag.
- 0020 ([#58832](https://github.com/vllm-project/vllm/pull/58832)), 0021
  ([#57833](https://github.com/vllm-project/vllm/pull/57833)), 0022
  ([#57696](https://github.com/vllm-project/vllm/pull/57696)), 0023
  ([#54283](https://github.com/vllm-project/vllm/pull/54283), adapted to
  v0.30.0's inline EXIF ImageID lookup) and 0024
  ([#51694](https://github.com/vllm-project/vllm/pull/51694)) are the other
  five fixes the owner selected.

These six are the selected fixes, not every security-relevant change in
v0.31.0. The package notes record the 2026-10-11 assessment of that range
against v0.30.0's code. In short:

- The security-relevant fixes left out need a served LoRA adapter, a KV
  connector, Model Runner V1 or the scale-out routes, none of which
  generation C uses. Model Runner V1 includes vLLM's automatic fallback to
  it, for some speculative-decoding methods and custom logits processors
  among others; no tracked scenario triggers that fallback.
- vllm#57731 fixes GHSA-4xqp-c3mv-qff7: one request with an oversized
  `min_tokens` hangs the engine while `/health` stays green. On v0.30.0 only
  `/inference/v1/generate` reaches that path, and `vllm serve` registers that
  route only with `--enable-scale-out` or `--tokens-only`. By owner decision
  it arrives with the 0.31.0 move.
- One ordinary bug fix that is left out is reachable: vllm#56576. On
  0.30.0-2, as on 0.30.0-1, an image whose EXIF block has an invalid TIFF
  header fails its own image-chat request with a server error. It arrives
  with the 0.31.0 move.
- vllm#60022, which no release contains yet, restricts the Pillow image
  formats that untrusted media may use. v0.30.0 opens request images with no
  format allowlist, so an EPS payload on an image-chat request can reach
  Ghostscript where Ghostscript is installed.
  [The image-format decision](https://github.com/nisavid/arch-strix-halo-pkgs/issues/195) must be settled before generation C
  closes. That ticket also owns the other security fixes that no release
  contains yet, including vllm#61009, which restricts the default CORS
  origins: v0.30.0 allows every origin unless `--allowed-origins` is set.

Each carried fix has a recorded check on the built package. Run
`python tools/vllm_backport_smoke.py` inside the build root: it needs no GPU,
network, model files or pytest, runs one behavior check per patch in its own
process, and prints one PASS or FAIL line per patch.

- On the rebuilt root's 0.30.0-2, with Transformers 5.18.0 and
  huggingface-hub 2.1.1, all eight checks pass. They passed again on
  2026-10-13 with the tool's fix that fails a check whose process exits
  nonzero after printing a passing record
  ([Generation-C Build Root](c-build-root.md#what-ran-on-2026-10-11-in-order)).
- On the 2026-09-25 root's unpatched 0.30.0-1, 0018 to 0024 fail. 0017
  passes there only because the unpatched Pixtral modules still import on
  Transformers 5.16.1.
- On that unpatched package with Transformers 5.18.0 and huggingface-hub
  2.1.1 overlaid, all eight fail: the 11 Pixtral-chain modules raise
  `ImportError`.

The 0022 check drives the scheduler's encoder-input method on a minimal
stand-in scheduler with a real encoder cache manager, because a full
scheduler needs a model.

### Dependency facts

Checked against PyPI's version-specific metadata and the upstream tags:

- Transformers [5.16.1](https://pypi.org/pypi/transformers/5.16.1/json) to
  [5.18.0](https://pypi.org/pypi/transformers/5.18.0/json): one runtime
  requirement changes, `huggingface-hub>=1.5.0,<2.0` to
  `huggingface-hub>=1.31.0,<3.0`. The package declares that range as
  versioned depends with Arch's epoch, `python-huggingface-hub>=1:1.31.0` and
  `<1:3`, so pacman refuses a hub outside it.
- tokenizers [0.23.2](https://pypi.org/pypi/tokenizers/0.23.2/json) to
  [0.23.3](https://pypi.org/pypi/tokenizers/0.23.3/json): the one
  requirement, `huggingface-hub>=0.16.4,<2.0`, becomes `<3.0`, and the
  package declares it the same way. 0.23.3 is not a metadata-only release:
  it removes the truncation early exit that 0.23.2 carried, which restores
  every overflowing encoding. The CPU drive is its first measurement here.
- The tokenizers package now depends on huggingface-hub, because the
  compiled extension imports it when `Tokenizer.from_pretrained` is called.
  It depends on `libstdc++`, which the extension links, and no longer on
  `zlib`, which it does not.
- huggingface-hub [2.1.1](https://pypi.org/pypi/huggingface-hub/2.1.1/json)
  requires `httpx2>=2.0.0,<3` where 1.32.0 required `httpx`, and
  `click>=8.4.2,<9`. httpx2 2.13.0 requires its matching httpcore2,
  `truststore>=0.10` and `anyio>=4.10`. Arch `python-httpx2` does not depend
  on `python-anyio`, and Arch `python-huggingface-hub` depends on an
  unversioned `python-click`, so the targets floor both.
- aiohttp 3.14.5 requires `yarl>=1.25.1,<2.0` and `multidict>=4.5,<8.0`,
  which generation C's yarl 1.25.1 and multidict 6.9.1 meet. 3.14.4 is the
  first release patched for eight advisories of 2026-10-07. By advisory
  title, three low ones concern the aiohttp client that vLLM uses to fetch
  request-supplied media; three low ones concern an aiohttp server, which
  vLLM does not run; the two medium ones were not classified.
- No other closure package's metadata excludes these versions: Accelerate
  1.15.0, mistral-common 1.11.7, compressed-tensors 0.17.0, vLLM 0.30.0,
  xgrammar 0.2.3 and safetensors 0.8.0 were checked.

### Candidate records

- `transformers-5.18.0-pypi`, `tokenizers-0.23.3-pypi` and
  `aiohttp-3.14.5-pypi` stay tracked, each at the issue that owns its
  remaining gate: [GPU-lane requalification](https://github.com/nisavid/arch-strix-halo-pkgs/issues/194) for Transformers and
  tokenizers, and [the W2A closure](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110) for aiohttp's host
  installation and validation. The closure move holds their build and CPU
  evidence. `vllm-0.30.0` records the 0.30.0-2 source and build.
- `transformers-5.16.1-c-line`, `tokenizers-0.23.2-pypi` and
  `aiohttp-3.14.3-pypi` are superseded by them. The two September selections
  were retired when the source moved, which is before their successors are
  adopted in the ledger's sense; every open gate sits on the successors.
- `transformers-5.19.0-pypi` keeps its route to
  [post-closeout maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147) and names the promoted `5.18.0`
  cursor. `vllm-0.31.0` records what the 0.31.0 move drops and brings.

The source suite passed 1,645 tests with three skips. It excluded
`tests/test_torchao_vllm_smoke.py`, which fails collection on this host for
the Transformers and huggingface-hub reason above. The Transformers and
tokenizers package tests passed nine with one skip. The vLLM package tests
passed 145 with three skips, with the v0.30.0 source tarball supplied so that
the series 0016-0024 is applied to real source; they excluded
`test_torchao_vllm_smoke_tool.py`, whose eight tests fail on this host for
the same reason.

Open after this move:

- The GPU lanes on assembled C.
- The image-format decision, with the other unreleased vLLM security fixes.
- Everything on the host: installation, installed smoke and live validation.

## 2026-10-11 Freshness Dispositions and Confirming Sweep

The sweep that the closure move's ledger changes required found five
families that had moved upstream since the previous day's confirming sweep.
Each new record supersedes the family's previous unadopted post-freeze
observation:

- aiohttp: PyPI `3.14.5`. The owner adopted it into
  [the closure move](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183) on 2026-10-11, so the selected `3.14.3` record
  is superseded, and the new record is tracked to
  [the W2A closure](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110) for its host gates.
- NumPy: PyPI `2.5.4`, a bug-fix release, is tracked to
  [post-closeout maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).
- Python: Arch `python` `3.14.8-1` now matches the CPython 3.14.8 baseline
  and is tracked to [the W1 foundation](https://github.com/nisavid/arch-strix-halo-pkgs/issues/108), which owns the admitted
  3.14.8 foundation.
- Lemonade: fork main `3df36c4c5da16eedc6dca54c858be3347ccdf6a9`, one commit
  past `4bad19a`, is tracked to
  [calendar-versioned Lemonade packaging](https://github.com/nisavid/arch-strix-halo-pkgs/issues/163).
- stable-diffusion.cpp: master `2988060a4338a5dcd94721c964a8e87003c1ac8b` is
  tracked to post-closeout maintenance.

Release contents and security applicability are unassessed for NumPy,
Lemonade and stable-diffusion.cpp beyond what their records state.

The first sweep finished at `2026-10-11T03:09:17Z` with those five unhandled
and no provider failure. After disposition and the two review rounds' ledger
changes, the real-provider confirming sweep completed at
`2026-10-11T09:42:03Z` and exited 0 with
`--refresh --json --fail-on actionable`. Across 51 families,
the report has 27 stable updates, five branch-head movements, five baseline
drifts and 14 current families. Effective dispositions are 40 tracked, six
rejected and five current, with no action-required result or provider
failure. Explicit tracker validation exited 0 with all 13 unique active
issue gates open.

The checker's GitHub queries need `GITHUB_TOKEN` or `GH_TOKEN` in the
environment once a session has run a few sweeps: three anonymous sweeps in an
hour exhausted GitHub's unauthenticated rate limit and failed seven queries.

The next sweep is due 24 hours after the confirming sweep, or sooner after
relevant policy, package, ledger, checker, or source-metadata changes.

## 2026-10-10 Freshness Dispositions and Confirming Sweep

The daily metadata sweep tracks three new observations without changing the
selected inference-stack versions or package-source cursors:

- PyPI httptools `0.9.0` follows recorded `0.8.0`.
- PyPI multidict `7.1.0` follows the selected `6.9.1` line. The unadopted
  `7.0.0` observation is superseded; the selected closure remains with
  [its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110).
- stable-diffusion.cpp master
  `f89d9b13d730eabeede7314ce49dacd18d3c90c2` is newer while the independently
  bound AUR Vulkan baseline remains `r948.228c707-1`. The unadopted `228c707`
  observation is superseded; the selected `c92d73c` rebuild remains with
  [its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/121).

[Post-closeout maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147)
owns source assessment and disposition for all three observations. Historical
adopted records remain intact. Release contents, security applicability,
dependency compatibility, patch carry, and build-breakage exceptions remain
unassessed. Tokenizers `0.23.3` retains its separate route to the
[Transformers and Hugging Face Hub compatibility decision](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183);
its declared Hub upper bound is `<3.0`, not proof of runtime compatibility.

The first complete sweep finished at `2026-10-10T13:55:52Z` with these three
unhandled observations and no provider failure. After disposition, the
real-provider confirming sweep against the proposed ledger completed at
`2026-10-10T14:04:03Z` and exited 0 with
`--refresh --json --fail-on actionable`. Across 51 families, the report has
28 stable updates, five branch-head movements, five baseline drifts, and
13 current families. Effective dispositions are 40 tracked, six rejected,
and five current, with no action-required result or provider failure.
Explicit tracker validation exited 0 with all 13 unique active issue gates
open. The integrated candidate records match the confirmed proposal.

The integrated source passed the focused checker suite (160 tests) and the
complete suite (1,204 tests, two skips, no module exclusions) in the offline
CPU environment using the existing read-only Hugging Face Hub 1.33.0 overlay.
These checks do not repair or qualify the normal host's Transformers /
Hugging Face Hub 2.1.1 collection incompatibility.

No package source, build, installation, installed smoke, GPU, server, or
live-scenario state changed. The next sweep is due 24 hours after the
confirming sweep, or sooner after relevant policy, package, ledger, checker,
or source-metadata changes.

## 2026-10-09 Freshness Dispositions and Confirming Sweep

The daily metadata sweep tracks three new observations without changing the
selected inference-stack versions or package-source cursors:

- PyPI pydantic-core `2.50.0` is an independent baseline observation; the
  authoritative Arch primary remains `2.46.5-1`. The historical adopted
  Arch-compatible pydantic/core pair remains intact. [Post-closeout
  maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147)
  owns assessment and disposition of the newer baseline.
- stable-diffusion.cpp master
  `228c707fde018221de74674f1c2f480a9d2b228e` and the independent AUR Vulkan
  baseline `r948.228c707-1` are tracked with separate exact bindings at
  [post-closeout maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).
  The older unadopted post-freeze observations `3f8527a` and `a1ded76` are
  superseded. The selected `c92d73c` rebuild remains with
  [its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/121).
- PyPI tokenizers `0.23.3` is tracked at the [Transformers and Hugging Face
  Hub compatibility decision](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183).
  Its [version-specific metadata](https://pypi.org/pypi/tokenizers/0.23.3/json)
  declares `huggingface-hub<3.0,>=0.16.4`, instead of
  [0.23.2's](https://pypi.org/pypi/tokenizers/0.23.2/json) `<2.0` upper bound.
  That removes the metadata-level upper-bound conflict with Hub 2.x; it does
  not establish runtime compatibility or select adoption. The selected
  `0.23.2` obligation remains with
  [its existing owner](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110)
  until the compatibility decision reconciles it.

The first sweep completed at `2026-10-09T10:58:58Z` with these three
unhandled observations and no query failure. After their ledger dispositions,
the real-provider confirming sweep completed at `2026-10-09T11:26:59Z` and
exited 0 with `--refresh --json --fail-on actionable`. Across 51 families,
the report has 27 stable updates, five branch-head
movements, five baseline drifts, and 14 current families. Effective dispositions
are 39 tracked, six rejected, one adopted, and five current, with no
action-required result or provider failure. Explicit tracker validation exited
0 with all 13 unique active issue gates open.

The focused checker suite passed 160 tests. The complete source suite passed
1,204 tests, with two skips and no module exclusions, in the offline CPU
environment using the existing read-only Hugging Face Hub 1.33.0 overlay.
These constructed checks do not repair or qualify the normal host's
Transformers / Hugging Face Hub 2.1.1 collection incompatibility. No package
source, build, installation, installed smoke, GPU, server, or live-scenario
state changed. Release-content, security-applicability, patch, and runtime
assessment remain with the named owners.

The next sweep is due 24 hours after the confirming sweep, or sooner after
relevant policy, package, ledger, checker, or source-metadata changes.


## 2026-10-08 Shared Candidate Eligibility and Confirming Sweep

Current, baseline-drift, and ordinary candidate matching now validate every
selected nonfailed observation before attaching a disposition. Each selected
latest value must match its binding. Current observations on current or
baseline-only families can retain a promoted policy cursor instead of the
historical cursor, preserving open tracked and blocked obligations. Release
candidates also require agreement among selected equivalent primary providers;
independent package baselines and commit refs keep separate values. Failed-query
matching retains its separate exception.

Eight public matching regressions reproduced before correction: four
baseline-only split-release cases incorrectly selected tracked candidates,
two all-current cases attached stale covered observations, and two stale/correct
record pairs raised false duplicate errors. The corrected cases pass alongside
agreeing-release, promoted-cursor, blocked-current, independent Python baseline,
ref/release, failed-query, and genuine-duplicate controls. An all-current family
without a matching candidate remains current; the correction does not invent
drift. Checker version 11 invalidates earlier semantic cache keys. Public
producer tests construct keys for versions 7, 8, 9, and 10; they do not execute
those complete historical matcher implementations.

The stricter sweep exposed missing explicit latest values in the existing
NumPy Arch and pydantic-core PyPI selectors. Their bindings now preserve the
recorded tracked and adopted dispositions without changing either source
decision. The independent Arch PyTorch baseline advanced from `2.14.0-1` to
`2.14.1-1`; the unchanged release/2.12 branch observation retains its routing to
[post-closeout maintenance](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).
That baseline observation is not a source adoption or a release-content/security
assessment.

The confirming real-provider sweep recorded `2026-10-08T10:53:48Z` and exited 0
through public `main` with `--refresh --json --fail-on actionable`. Configured
authenticated GitHub CLI queries supplied public release and tag metadata;
other providers used ordinary HTTP. The 51 families reported 26 stable updates,
five branch-head movements, four baseline drifts, and 16 current families.
Ledger results were 38 tracked, six rejected, two adopted, and five current,
with no actionable result or provider failure. Separate tracker validation
exited 0 with all 13 unique active issue gates open.

The focused suite passed 160 tests. The complete source suite passed 1,116
tests, with two skips and no module exclusions, in the offline CPU environment
using the existing read-only Hugging Face Hub 1.33.0 overlay. This construction
does not repair the normal host's Transformers / Hugging Face Hub 2.1.1
collection incompatibility or qualify the selected model closure. No package
was built or installed, and no GPU, server, or live scenario ran. The next sweep
is due 24 hours after this record, or sooner after relevant policy, package,
ledger, checker, or source-metadata changes.

## 2026-10-08 Equivalent-Release Consensus and Confirming Sweep

Ordinary release-candidate matching now compares every selected equivalent
primary release provider with the candidate's release value, independently of
the provider's individual status. Each observation must also satisfy its
recorded cursor and selector's latest binding. An explicit covered value does
not permit a mixed updated/current release pair to disagree. Separate package
baselines and commit refs keep their own bindings; a current release and a
moving ref can still match a correctly bound ref candidate. Checker version 10
invalidates reports cached under versions 7, 8, and 9.

Before correction, both public CLI regressions with explicit covered values
selected a tracked candidate and returned 0 instead of the required 10.
After correction, both remain action-required and return 10. Agreeing release
controls and the heterogeneous ref/release control still return 0. The focused
suite passed 144 tests. The complete source suite passed 1,100 tests, with two
skips and no module exclusions, in the offline CPU environment using the
existing read-only Hugging Face Hub 1.33.0 overlay. This constructed environment
does not repair the normal host's Transformers / Hugging Face Hub 2.1.1
collection incompatibility or qualify the selected model closure.

The confirming real-provider sweep completed at `2026-10-08T09:18:06Z` and
exited 0 through the public `main` entrypoint with
`--refresh --json --fail-on actionable`. Public GitHub release and tag metadata
used the already configured authenticated GitHub CLI; other providers used
ordinary HTTP clients. The 51 families reported 26 stable updates, five
branch-head movements, four baseline drifts, and 16 current families. Ledger
dispositions were 38 tracked, six rejected, two adopted, and five current,
with no actionable result or provider failure. Separate tracker validation
exited 0, with all 13 unique active issue gates open. No candidate record or
selected package source changed for this correction.

No package was built or installed, and no GPU, server, or live scenario ran.
The next sweep is due 24 hours after this completion, or sooner when relevant
policy, package directories, ledger, checker, or source metadata changes.

## 2026-10-08 Mixed-Current Release Binding and Confirming Sweep

Selected primary release providers now retain their recorded-cursor and latest
bindings even when one provider reports `current`. A mixed updated/current
pair stays action-required when those bound release observations differ;
agreeing providers still select the recorded candidate. Heterogeneous package
baselines and commit refs keep their separate bindings. Checker version 9
invalidates reports cached under versions 7 and 8. Before correction, both
mixed-current public checker CLI regressions returned 0 instead of the
required 10. After correction, both return 10 as required.

The confirming real-provider sweep completed at `2026-10-08T08:37:35Z` and
exited 0 through the public `main` entrypoint with
`--refresh --json --fail-on actionable`. It used the already configured
authenticated GitHub CLI for public release and tag metadata and ordinary
HTTP clients for the other providers. The 51 families reported 26 stable
updates, five branch-head movements, four baseline drifts, and 16 current
families. Ledger dispositions were 38 tracked, six rejected, two adopted,
and five current, with no actionable result or provider failure. Separate
tracker validation exited 0, with all 13 unique active issue gates open.
No candidate record or selected package source changed for this correction.

The focused suite passed 138 tests. The complete source suite passed 1,094
tests, with two skips and no module exclusions, in an offline CPU environment
using the existing read-only Hugging Face Hub 1.33.0 overlay. That constructed
environment does not repair the normal host's Transformers / Hugging Face
Hub 2.1.1 collection incompatibility or qualify the selected model closure.
No package was built or installed, and no GPU, server, or live scenario ran.
The next sweep is due 24 hours after this completion, or sooner when relevant
policy, package directories, ledger, checker, or source metadata changes.

## 2026-10-08 Covered-Observation Correction and Confirming Sweep

Explicitly covered actionable checks now require both their recorded cursor
and exact latest observation. Each heterogeneous `covered_checks` selector
records its own `latest`; homogeneous release selectors can inherit the
candidate's top-level value. An explicitly selected mismatch stays actionable
instead of falling through to unselected-baseline matching. Checker version 8
invalidates version-7 caches. The focused suite observed independently changed
package-baseline and submodule values becoming actionable and passed 135 tests
without exclusions.

The stricter sweep exposed seven families requiring reconciliation. Existing
AOCL-Utils, cryptography, Pillow, SentencePiece, and TorchVision observations
now have explicit covered values. DuckDB's tracked baseline moved from
`1.5.5-1` to `1.5.6-1` without adoption. The unchanged Arch Python
`3.14.7-1` observation now pairs with CPython FTP `3.14.8` in a separate
record routed to
[the foundation gate](https://github.com/nisavid/arch-strix-halo-pkgs/issues/108).
The shared map records the foundation owner's 3.14.8 admission, while the
published foundation still describes 3.14.7. That owner reconciles source
publication, rebuilds, and affected downstream evidence; this record does not
reopen admission or treat it as completed validation. This metadata increment
changes no selected source, package source, or security-exception decision.
New baseline observations are not release-content or security assessments.

The confirming sweep completed at `2026-10-08T07:12:54Z` after the final
ledger edit and exited 0 through `run_check(refresh=True)` with real provider
clients. The default HTTP route had exhausted GitHub's unauthenticated request
quota; the confirming run used the already configured authenticated GitHub CLI
for the same public release, tag, and issue metadata. No credentials were
extracted, and no constructed provider response was used. It reported
26 stable updates, five branch-head movements, four baseline drifts, and
16 current families. The 51-family ledger result was 38 tracked, six rejected,
two adopted, and five current, with no actionable result or provider failure.
Separate tracker validation exited 0 with all 13 unique active issue gates
open. An offline CPU source-test run with a read-only Hugging Face Hub 1.33.0
overlay passed 1,091 tests, with two skips and no module exclusions. That
constructed environment does not repair the normal host's Transformers /
Hugging Face Hub 2.1.1 collection incompatibility or qualify the selected
inference stack's model closure.

Only checker behavior, tests, and maintenance records changed. No package
source was promoted, package built or installed, or GPU/server/live scenario
run. The sweep is due 24 hours after this confirming completion, or sooner
when package policy, package directories, the candidate ledger, checker
behavior, or relevant source metadata invalidates it.

## 2026-10-08 Freshness Correction and Confirming Sweep

Ordinary candidate matching now leaves split release-provider observations
action-required instead of matching both recorded candidates. Agreeing PyPI
and tag observations still select their recorded candidate. The existing
duplicate, uncovered baseline/ref, current, query-failure, and tracker behavior
remains covered by the focused suite. Checker version 7 invalidates reports
cached under the prior semantics; a constructed `run_check` comparison observed
the actual version-6 cache being bypassed after the version-7 change.

The forced sweep found two newly unhandled observations: Lemonade's upstream
baseline moved to `2026.41.1` while fork main remained `4bad19a4`, and orjson
moved to PyPI `3.13.0` with Arch baseline `3.13.0-1`. The ledger tracks the
Lemonade pair to
[deferred calver assessment and packaging](https://github.com/nisavid/arch-strix-halo-pkgs/issues/163)
and orjson to
[post-freeze source assessment](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147).
The inference stack's selected versions and package sources remain unchanged.
Release contents,
security applicability, patch carry, and derived build/runtime gates stay with
those owners; metadata routing does not establish adoption.

The confirming sweep completed at `2026-10-08T05:35:23Z` and exited 0 with
`--refresh --json --fail-on actionable`: 26 stable updates, five branch-head
movements, four baseline drifts, and 16 current families. The 51-family ledger
result was 38 tracked, six rejected, two adopted, and five current, with no
action-required result or provider query failure. Separate tracker validation
exited 0 and found all 13 unique active issue gates open. The focused freshness
suite passed 120 tests without exclusions. Normal wrapped bare `pytest` remains
collection-blocked because installed Transformers requires huggingface-hub
below 2.0 while the host has 2.1.1; this is not a full-suite pass or a repaired
model-closure gate.

Only checker behavior, tests, and maintenance records changed. No package
source was promoted, package built or installed, or GPU/server/live scenario
run. The sweep is due 24 hours after the confirming completion, or sooner if
package policy, package directories, the candidate ledger, checker behavior,
or relevant source metadata changes invalidate it.

## 2026-10-07 Freshness Sweep

The due metadata sweep found ten families without a complete current
disposition: aiohttp, asyncpg, Lemonade, llama.cpp, ROCm PyTorch,
stable-diffusion.cpp, TheRock, Transformers, Triton, and vLLM. The candidate
ledger now tracks those observations without changing the inference stack's
selected versions or package sources. Independent baseline values remain explicit review
inputs; they are not interchangeable source pins. Later drift routes to
[post-freeze candidate review](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147),
with Lemonade's calendar-versioned fork and upstream baseline routed to
[deferred calver packaging](https://github.com/nisavid/arch-strix-halo-pkgs/issues/163).
This metadata refresh does not assess release contents, security applicability,
patch carry, or a build-breakage exception. Those assessments and the resulting
validation gates remain with the owning issues before adoption.

Two existing routes now match their current execution contracts:

- Transformers 5.18.0 remains tracked to
  [the model-closure move to huggingface-hub 2.x](https://github.com/nisavid/arch-strix-halo-pkgs/issues/183),
  following the owner's October 5 selection. The later 5.19.0 observation
  does not change that choice.
- vLLM 0.30.0 remains tracked to
  [the required small-MoE and long-decode gates](https://github.com/nisavid/arch-strix-halo-pkgs/issues/179).
  The deferred Gemma lane is nonblocking, and the later 0.31.0 version move
  stays separate. Neither this route correction nor the recorded PyTorch/vLLM
  closure build establishes runtime qualification.

The confirming sweep completed at `2026-10-07T08:11:43Z` and exited 0 with
`--json --fail-on actionable`. It reported 26 stable updates, five branch-head
movements, four baseline drifts, and 16 current families across 51 families.
Applying the ledger yielded 38 tracked, six rejected, two adopted, and five
current families, with no action-required result or provider query failure.
The separate `--validate-trackers` run exited 0 and found all 13 unique active
issue gates open in this repository. The focused freshness tests passed:
115 tests, with no exclusions.

Only maintenance metadata changed. No package source was updated, no package
was built or installed, and no installed smoke, server, or live scenario ran.
The sweep is due again 24 hours after its confirming completion, or sooner
if package policy, package directories, the candidate ledger, checker behavior,
or relevant source metadata changes invalidate this evidence.

## 2026-10-05 Freshness Sweep

The MIGraphX rebuild changes package policy, so the sweep ran with
`--refresh` on that branch. It started at `2026-10-05T02:11:18Z`, completed at
`2026-10-05T02:11:51Z`, and exited 10 with `--fail-on actionable`. Two
families had moved upstream after the 2026-10-02 dispositions:

- **AITER 0.1.24.post1** (2026-10-02) is a post release on the v0.1.24 line,
  with no security fix. `aiter-0.1.24.post1` is tracked to #147 under X7, and
  it supersedes the `aiter-0.1.24` record. AITER stays experimental and
  outside C's required path.
- **pybase64 1.5.1** (2026-10-04) fixes a use-after-release in `get_buffer`
  ([pybase64#1067](https://github.com/mayeut/pybase64/pull/1067)). The bug
  is on the error path for buffers that are not single-byte or not 1-D.
  vLLM is pybase64's only consumer in C: only `python-vllm-rocm-gfx1151`
  depends on `python-pybase64-gfx1151`. At the v0.30.0 tag, vLLM calls
  pybase64 at 25 sites in 16 files, and the local carry adds none. Every
  call passes a `str`, `bytes`, or a 1-D byte buffer from
  `BytesIO.getbuffer()`, so none reaches that error path. The fix is
  therefore not reachable in C and does not meet X7's security exception.
  `pybase64-1.5.1-pypi` is tracked to #147, and C keeps 1.5.0.

The confirming sweep ran after the last ledger edit, whose new policy digest
forced a network query. It started at `2026-10-05T05:55:01Z`, completed at
`2026-10-05T05:55:29Z`, and exited 0 with `--fail-on actionable`. It reported
23 stable updates, four branch-head movements, five baseline drifts, and 19
current families across 51 families. Applying the ledger yielded 38 tracked,
six rejected, two adopted, and five current families. The ledger holds 53
active tracked records and no blocked records. The explicit tracker
validation found all 12 unique issue gates open in this repository.

Outside the tracked families, Arch `extra` moved `python-huggingface-hub` to
2.0.0 on 2026-10-02 and to 2.1.1 on 2026-10-04. Transformers 5.8.1 on the
host and C's selected 5.16.1 both require `huggingface-hub<2.0`, so
system-Python `import transformers` fails on the host, and C would fail the
same way after activation. Lemonade and Open WebUI are unaffected. How C
handles this is an open owner decision.

This sweep changes maintenance metadata only. The freshness evidence is due
again 24 hours after the confirming sweep completed, or sooner if package
policy, package directories, the candidate ledger, checker behavior, or
relevant source metadata changes.

## 2026-10-02 MIGraphX Protobuf 36.1 and Abseil Rebuild

Arch `extra` moved protobuf to 36.1 and abseil-cpp to 20260817.0. In the
installed `migraphx-gfx1151` 7.13.0-3, both parser libraries link
`libprotobuf.so.35.1.0` and 78 `libabsl_*.so.2605.0.0` libraries, so the
pending full upgrade would leave MIGraphX unloadable. This record covers the
pkgrel-only rebuild to `therock-gfx1151` 7.13.0-4:

- **Source updated:** the branch ports `0ae0d94`, the unmerged 7.13.0-3
  protobuf 35.1 rebuild, then moves the family to pkgrel 4.
  `migraphx-gfx1151` now declares `libprotobuf.so=36.1.0-64`,
  `abseil-cpp>=20260817.0`, and `abseil-cpp<20260818`; the package README
  explains the range. AMDMIGraphX stays at `b69836e6`. The classifier now
  ignores the `opt/rocm/bin/rocprof-compute` symlink that
  `rocprofiler-compute-gfx1151` creates. Before that, a render from a stage
  copied from the installed `/opt/rocm` also assigned the symlink to
  `rocprofiler-systems-gfx1151`, so two split packages would own it.
  After review, `tools/stage_migraphx_for_therock.zsh` reads `DT_NEEDED`
  from every regular ELF that the policy assigns to `migraphx-gfx1151`,
  selected by package ownership and ELF magic rather than by name, not only
  from the parsers. It fails on any `libprotobuf.so*`,
  `libutf8_validity.so*`, or `libabsl_*` soname other than the pinned ones,
  and on a stage with fewer than 14 such ELFs. The 7.13.0-4 build ran the
  earlier parser-only gate; the tightened gate checks all 14 regular ELFs in
  copies of the installed 7.13.0-4 payload and accepts them.
- **Package built:** on the host, in `builds.slice`, under the heavy-work
  lease. The stage copied the installed 7.13.0-3 `/opt/rocm` and compiled
  MIGraphX against an isolated prefix extracted from Arch `protobuf-36.1-1`
  and `abseil-cpp-20260817.0-2`, whose sha256 sums matched the `extra` sync
  DB. At `-j12` the stage job took 12m12s, 11m48s of it compiling and
  installing. Its `memory.peak` was 10.2 GiB, mostly page cache from the
  `/opt/rocm` copy; sampled anonymous memory peaked at 2.8 GiB, with no OOM
  events. `makepkg -Cf` packaged all 66 splits in 5m08s, with a
  `memory.peak` of 3.7 GiB. The `migraphx-gfx1151-7.13.0-4` archive's sha256
  is `36897303618edbcb7592f9a249992bdfb21cbb69068665602b899035e481884b`.
- **Build gates passed:**
  - Both parser libraries link `libprotobuf.so.36.1.0`,
    `libutf8_validity.so.36.1.0`, and 79 `libabsl_*.so.2608.0.0` libraries.
    No ELF in the stage or in the packaged MIGraphX links protobuf 34 or 35
    or Abseil 2605, and no other ELF links protobuf or Abseil.
  - MIGraphX RUNPATHs hold only `$ORIGIN` entries, and no ELF names the
    stage. As in 7.13.0-3, `libmigraphx_onnx` keeps one protobuf-header
    `__FILE__` string from the build prefix, and 12 ELFs keep AMDMIGraphX
    source paths. Neither is a load path.
  - The staged module imports. A tiny ONNX model (Add, Relu, MatMul) parses,
    compiles for the `ref` target, and matches NumPy. The process maps only
    protobuf 36.1 and Abseil 2608, and it never opens the GPU.
  - A render from the stage reproduces the committed `PKGBUILD`, manifest,
    and filelists. Against 7.13.0-3, they differ only in pkgrel and the
    MIGraphX depends.
  - Every 7.13.0-4 `.BUILDINFO` records the committed `PKGBUILD` sha256. The
    other 65 archives match their published 7.13.0-3 payloads by `.MTREE`
    digest. `migraphx-gfx1151` changes 12 ELFs, the CMake policy range in its
    targets file, and its depends.
  - The repo suite and the package-local tests pass.
- **Published:** on 2026-10-02, the 66 7.13.0-4 archives were appended to the
  local repo database without removing the 7.13.0-3 files. A dry-run full
  upgrade against a scratch database resolved with no dependency breaks.
- **Deployed/installed:** yes. The owner's full `pacman -Syu` on 2026-10-02
  installed `migraphx-gfx1151` 7.13.0-4 with protobuf 36.1-1.1 and abseil-cpp
  20260817.0-2.1. `pacman -Qkk migraphx-gfx1151` reports 650 files and 0
  altered.
- **Installed-smoked:** yes, on 2026-10-05 after the reboot into kernel
  7.2.9:
  - `migraphx` imports and parses an ONNX `Add` model;
  - onnxruntime 1.29.0 lists `MIGraphXExecutionProvider`, loads
    `libonnxruntime_providers_migraphx.so`, and returns the right sum on a
    CPU run;
  - faster-whisper, RapidOCR, and Torch-MIGraphX import.
  A scan of 25,906 executables and libraries under `/usr/lib`, `/usr/bin`,
  and `/opt` found 7 files still linking protobuf 35.1 or Abseil 2605. All 7
  belong to the orphaned CachyOS `sentencepiece` 0.2.2-2, which nothing
  depends on; the repo's `python-sentencepiece-gfx1151` is unaffected.
- **Live-scenario validated:** no. No GPU inference ran through MIGraphX.
- **Freshness:** the 2026-10-05 sweep above covers this policy change.

## 2026-10-02 Freshness Sweep

A cache-aware sweep on the W2A closure branch completed at
`2026-10-02T06:27:29Z` and exited 10 with `--fail-on actionable`. The
2026-10-01 dispositions still covered every family except two, which moved
upstream after that sweep:

- **uvloop 0.23.0** reached PyPI at 2026-10-01T03:15Z and carries a security
  fix, so `uvloop-0.23.0-pypi` falls under X7's security exception: it is
  tracked to #110, the W2A model/serving closure that owns uvloop's sibling
  closure records (watchfiles, aiohttp, multidict and yarl), for admission
  into C. It has no CVE or advisory, and C's 0.22.1-2 built in the W2A root,
  so it is not a build breakage. It carries
  [uvloop#740](https://github.com/MagicStack/uvloop/pull/740), which detaches
  the caller's socket when `create_connection(sock=...)` is cancelled. Before
  the fix, that socket later closed a reused file descriptor and could corrupt
  an unrelated transport. Upstream closed
  [uvloop#645](https://github.com/MagicStack/uvloop/issues/645), a report of
  uvicorn responses leaking to the wrong requests, with that fix. The path is
  reachable in C: `vllm serve` runs under uvloop, and vLLM 0.30.0 fetches
  media URLs through aiohttp 3.14.3 under its request timeout. aiohttp
  connects with `loop.create_connection(sock=sock)`, so the timeout or a
  cancelled request can cancel that call. Whether C adopts 0.23.0 in the W2A
  closure PR or in a follow-up before W4 is an open owner decision.
- **ROCm PyTorch `release/2.12`** moved one commit past the tracked
  `d0d63731` to `b97872d5`, a test-only fix to `test_lazy_init` for hosts that
  expose more than 32 GPUs. `rocm-pytorch-release-2.12-b97872d` is tracked to
  #147 and supersedes the `d0d6373` record. Arch `python-pytorch-opt-rocm`
  still reports 2.14.0-1. The new record covers that baseline drift the way
  the `13da086` and `d0d6373` records did, so it needs no separate record.

`policies/package-freshness.toml` is unchanged. As on 2026-10-01, its
recorded values stay at C's selections, and the ledger records the drift.

The confirming sweep missed the cache because the ledger changed. It started
at `2026-10-02T06:33:49Z`, completed at `2026-10-02T06:34:14Z`, and exited 0
with `--fail-on actionable`. It reported 22 stable updates, four branch-head
movements, five baseline drifts, and 20 current families across 51 families.
Applying the ledger yielded 38 tracked, six rejected, two adopted, and five
current families. The ledger holds 52 active tracked records and no blocked
records. The explicit tracker validation found all 12 unique issue gates open
in this repository.

Routing `uvloop-0.23.0-pypi` from #147 to #110 changed the ledger after the
confirming sweep, so a rerun missed the cache. It completed at
`2026-10-02T07:41:03Z`, exited 0 with `--fail-on actionable`, and reported
the same family counts. The tracker validation again found all 12 unique
issue gates open; #147 now carries 17 candidates and #110 carries 20.

This sweep changes maintenance metadata only. No package source was updated,
and no package was built, deployed/installed, installed-smoked, or
live-scenario validated. The freshness evidence is due again 24 hours after
the rerun completed, or sooner if package policy, package directories, the
candidate ledger, checker behavior, or relevant source metadata changes.

## 2026-10-01 Freshness Sweep

An uncached sweep on the W2A closure branch started at
`2026-10-01T00:53:25Z` and stopped with `CANDIDATE_LEDGER_DUPLICATE_MATCH`
for pydantic-core. Its family reports also showed 15 actionable families
without a disposition. Four problems came from W2A recording the selected C
values in `policies/package-freshness.toml` without moving the matching
baseline or re-keying the ledger:

- **NumPy:** the PyPI value moved to 2.5.3 while the Arch baseline stayed at
  2.4.6-1, so an earlier run found two NumPy records matching. The baseline
  now records 2.5.3-1.
- **pydantic-core:** the Arch primary moved to 2.46.5-1 while the PyPI
  baseline cursor stayed at 2.47.0. The family dropped to `baseline_drift` on
  PyPI 2.49.0, which both `pydantic-core-2.48.0-pypi` and the adopted
  `pydantic-core-2.46.5-1-arch` cover. The cursor now records 2.49.0, the
  value that adoption reviewed and rejected within the line (it pairs only
  with pre-release pydantic 2.14.0b2), so the family is current and matches
  only the adopted record.
- **compressed-tensors and mistral-common:** the recorded values moved to the
  selected 0.17.0 and 1.11.7, so the 2026-09-22 rejections of 0.19.0 and
  1.12.0, keyed to 0.16.0 and 1.11.2, stopped matching. Both rejections are
  re-observed in place and now cover both recorded values.

The other 13 families had upstream movement after the 2026-09-22 freeze, and
`origin/main` would report them the same way. Under decision X7 (#147), drift
that is neither a security fix nor a build breakage for C routes to
post-closeout maintenance, so 12 are tracked to #147: AITER 0.1.24, AOTriton
0.14.2b, cryptography 50.0.2, DuckDB 1.5.6, llama.cpp v0.5.0, msgspec 0.22.0,
multidict 7.0.0, ROCm PyTorch `release/2.12` `d0d63731`, stable-diffusion.cpp
`3f8527a`, Torch-MIGraphX `e551a861`, TorchVision 0.29.1, and Transformers
5.18.0. AutoRound 0.16.0 is rejected as an upstream-scope exclusion, like
0.15.1. The cryptography and DuckDB records supersede the 50.0.1 and 1.5.5
post-closeout records. None of the new upstream movement is a security fix or
a build breakage for C:

- cryptography 50.0.2 only rebuilds wheels and updates PyO3, and the
  2026-09-22 CVE-2026-69247 decision carries forward. The installed 48.0.0
  is also in the affected range of two X.509 verifier advisories that 49.0.0
  fixes: CVE-2026-69249 (high) and CVE-2026-69248 (medium). They affect
  `cryptography.x509.verification` users, not the PKCS#7 path reviewed
  earlier. [#170](https://github.com/nisavid/arch-strix-halo-pkgs/issues/170)
  assesses whether they apply, and the owner decides whether that security
  refresh preempts #147.
- Torch-MIGraphX `e551a861` upstreams, for Python 3.13 and later, the numpy
  relaxation that local patch 0003 carries.
- ROCm `release/2.12` moved its in-tree AOTriton pin to 0.14.50tp, so the
  post-closeout AOTriton and PyTorch moves go together.

The confirming uncached sweep started at `2026-10-01T01:15:56Z`, completed at
`2026-10-01T01:16:27Z`, and exited 0 with `--fail-on actionable`. It reported
21 stable updates, four branch-head movements, five baseline drifts, and 21
current families across 51 families. Applying the ledger yielded 37 tracked,
six rejected (AutoRound, llmcompressor, compressed-tensors, mistral-common,
apache-tvm-ffi, and xgrammar), two adopted (pydantic-core and httptools), and
six current families. The ledger holds 51 active tracked records and no
blocked records. The explicit tracker validation found all 12 unique issue
gates open in this repository; #147 now carries 17 candidates.

This sweep changes maintenance metadata only. No package source was updated,
and no package was built, deployed/installed, installed-smoked, or
live-scenario validated. The freshness evidence is due again 24 hours after
the confirming sweep completed, or sooner if package policy, package
directories, the candidate ledger, checker behavior, or relevant source
metadata changes.

## 2026-09-29 W2A vLLM 0.30.0 Validation of Record

This is the validation of record for `python-vllm-rocm-gfx1151` 0.30.0 in W2A
([issue 111](https://github.com/nisavid/arch-strix-halo-pkgs/issues/111),
under [issue 98](https://github.com/nisavid/arch-strix-halo-pkgs/issues/98)). It
ran in the isolated W2A build root described in
[Generation-C Build Root](c-build-root.md): a rootless bubblewrap root with
GPU access, where each GPU run checks the kernel log for page faults, ring
timeouts, and resets, and stops further GPU work when it finds one. Nothing was installed on the host. The
states are recorded separately:

- **Source updated:** `python-vllm-rocm-gfx1151` 0.30.0-1 at the commit in
  [#174](https://github.com/nisavid/arch-strix-halo-pkgs/pull/174) that
  links the HIP modules with ROCm clang (`HIP_CXX_COMPILER=amdclang++`).
- **Built:** in the W2A root from that commit, and published to the W2A build
  repo. The `.BUILDINFO` PKGBUILD checksum equals the committed PKGBUILD. All
  7 shipped `.so` files report AMD clang 23 only. The #168 archive check
  ([LTO audit](lto-configure-probe-audit.md)) found 0 libbacktrace markers and
  0 LLVM bitcode sections.
- **Root prep:** `accelerate` was added to the root for the TorchAO tiny
  prepare smoke. A #174 commit allowlists the vLLM and xgrammar
  import-order `NEEDED` entries, so root verification reports 0 violations
  and 0 stale entries.
- **Deployed/installed:** no. The package exists only in the W2A root and the
  W2A build repo; the foundation it links against must not reach the host
  before W5.
- **Installed-smoked:** no. The CPU drive and GPU lanes below ran against the
  package as installed in the W2A root, not on the host.
- **Live-scenario validated:** in the W2A root only. The W4 vLLM gate for
  mixture-of-experts kernels and long decode is
  [#179](https://github.com/nisavid/arch-strix-halo-pkgs/issues/179), which replaced the Gemma 4 26B-A4B lanes on 2026-10-02.
  The tracked scenarios below ran on the gfx1151 GPU inside the root; host
  live-scenario validation waits for deployment.
- **CPU drive:** without a GPU, through a fake-ROCm platform shim:
  `RESULT PASS`, 122/122 gate items. Five info-only checks failed: the
  torchaudio and amd-quark gaps tracked in #110, AITER (absent by design), a
  `MultiModalHasher` API drift in an exploratory check, and new top-level
  module findings.
- **GPU windows:** 2026-09-29 11:13-11:31Z, 12:12-12:23Z, and 12:49-12:51Z.
  The live Lemonade service's pinned models were unloaded for each window with
  the owner's approval, then restored and verified afterward. The windows had
  0 GPU page faults and no fault-triggered stops.

| GPU lane (final state) | Result |
| --- | --- |
| `vllm.torchao.tiny.prepare`, `vllm.torchao.tiny.generate` | pass |
| `vllm.qwen3_5.0_8b.text.basic` | pass |
| `vllm.pooling.zembed-1.embeddings`, `vllm.pooling.zerank-2.rerank` | pass |
| `vllm.gemma4.e2b.server.basic`, `.reasoning`, `.benchmark-lite`, `.structured`, `.structured-thinking`, `.tool`, `.tool-thinking`, `.full-feature-text-only` | 8/8 pass |
| Probe `vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors` | pass |
| Probe `vllm.gemma4.e2b.text.compiled` | pass |
| `vllm.gemma4.26b-a4b.text.basic`, `vllm.gemma4.26b-a4b.server.basic` | not run |

**Harness and scenario fixes:** the failures in the earlier windows were
harness and scenario defects, not package defects. They are fixed in
[#174](https://github.com/nisavid/arch-strix-halo-pkgs/pull/174):
- Gemma 4 server smoke: the checks now match each mode's request.
  The `benchmark-lite` mode's 8-token cap and plain structured's 16-token cap were too
  small for the answer, the tool follow-up was checked with a five-word rule
  it never asks for, and the tool call must now carry `location` "Tokyo"
  exactly.
- zerank-2 rerank: the gate requires both correct answers to score
  above the distractor. vLLM 0.30 ranks the sentence answer above the bare
  `4`, which matches the Lemonade zerank smoke.
- Probe reclassification: the two probes below are reclassified.
- Gemma 4 full-feature lane: the follow-up turn runs with thinking off, so the
  structured-output grammar engages.

**Reclassified probes:**
- `vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors`, renamed from
  `vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors-blocked`, now asserts a correct
  generation. The dense block-FP8 path works through vLLM's Triton kernel on
  gfx1151. The old blocker came from the Qwen3.6-35B-A3B-FP8 MoE fixture and
  never applied to this dense checkpoint.
- `vllm.gemma4.e2b.text.compiled` now asserts a correct answer plus the
  known-answer and long-decode checks at `--max-model-len 1024`, and the E2B
  compiled path passed them cleanly on `TRITON_ATTN`. The 2026-04-20
  corrupted output came from the vLLM 0.19 `ROCM_AITER_UNIFIED_ATTN` path,
  which the 0.30.0 package source no longer enables. The smoke lanes still
  default to eager.

**vLLM 0.30 limitations:** these are upstream behavior, not package defects;
[vLLM Recipe Coverage](vllm-recipe-coverage.md#gemma-4) records how the
full-feature lane avoids them.
- A `response_format` json_schema on the same turn as Gemma 4 auto tool calls
  wraps the tool call in the schema and corrupts its arguments.
- With `enable_thinking` on, the gemma4 reasoner starts the structured-output
  grammar only after `<channel|>` or `<|tool_call>`. A model that answers
  without a thought channel, for example right after a tool response, is
  never constrained. Upstream main still has this; it is not yet reported
  upstream.

**Not run:** the Gemma 4 26B-A4B lanes `vllm.gemma4.26b-a4b.text.basic`
and `vllm.gemma4.26b-a4b.server.basic`. They need at least 77.8 GiB of
`MemAvailable`; even with the live Lemonade service's models unloaded, the
host reached only 70-76 GiB. The owner deferred them to
[#169](https://github.com/nisavid/arch-strix-halo-pkgs/issues/169), and they no
longer gate W2A closeout. On 2026-10-02 their model load peaked at roughly
twice the checkpoint size, at least 90 GiB, so the owner replaced them as the
W4 gate with [#179](https://github.com/nisavid/arch-strix-halo-pkgs/issues/179): a
small mixture-of-experts lane (IBM Granite 3.1 1B-A400M) and a Gemma 4 E2B
long-decode lane that generates past 1,024 tokens. #169 stays open as optional
load-path research.

**W4 vLLM gate status (2026-10-08):** neither #179 lane has run. The opt-in
E2B long-decode scenario requires at least 1,025 observed completion tokens
(#184). The Granite 3.1 1B-A400M lane has validated pinned CPU fixtures (#185)
and preparation-only fixture records whose plans stop before any model is
resolved (#186). It still needs a fit and fault-stop method and an operating
envelope; the model download and a GPU window are also pending. W4
qualification of exact C follows those lanes and remains open.

**FlashAttention CK gate:** the post-build gate that the FlashAttention
verdict on #111 set for `python-flash-attn-rocm-gfx1151` passed on
2026-10-02, in one guarded GPU run in the isolated W2A root from 07:36:45Z to
07:37:00Z. The gate runs `flash-attn.ck.backend-import`,
`flash-attn.ck.varlen-tiny` and `flash-attn.ck.varlen-paged-kv` with
`FLASH_ATTENTION_TRITON_AMD_ENABLE=FALSE` and AITER absent from the root.
The staged scenario definitions, runner and smoke script match this branch.
The states are recorded separately:

- **Source updated:** 2.8.4-16, which adds
  `0010-init-ck-splitkv-args.patch`.
- **Built:** 2.8.4-16, built on 2026-09-25 and published to the W2A build
  repo; the root carries it, and its sha256 matches the published archive. In the root it links
  `python-pytorch-opt-rocm-gfx1151` 2.12.0-5 and ROCm 7.14.1, and it lists
  AITER only as an optional dependency.
- **Deployed/installed and installed-smoked:** no. The package exists only in
  the W2A root.
- **Live-scenario validated:** in the W2A root only.
- **AITER absent:** `python-amd-aiter-gfx1151` is not in the root, no root
  package ships an `aiter` module, and `find_spec("aiter")` and
  `find_spec("amd_aiter")` both returned `None` in the run.
- **Guard:** exited 0 with 0 GPU page faults and no ring timeouts or resets.
  The gate ran once, with no retry, and brought the guard's FlashAttention GPU
  budget to 4 of 6 runs used. The Lemonade service was already stopped; the
  run did not touch it, and its state was the same afterward.

| Gate scenario | Result |
| --- | --- |
| `flash-attn.ck.backend-import` | pass: `flash_attn_2_cuda` with `use_triton_rocm False` |
| `flash-attn.ck.varlen-tiny` | pass: finite `(16, 2, 32)` output |
| `flash-attn.ck.varlen-paged-kv` | pass: finite `(16, 2, 256)` output |

Because this build carries patch 0010, this paged-KV pass, unlike the
2.8.4-10 pass, does not depend on an uninitialized `sink_ptr`. It does not
change the vLLM Qwen CK consumer probe, which stays blocked on the 64-token
page boundary ([FlashAttention CK Paged-KV
Boundary](flashattention-ck-paged-kv.md)).

**Remaining before W2A closeout:** the W2A PR
([#174](https://github.com/nisavid/arch-strix-halo-pkgs/pull/174)), which
closes #168 with its audit doc and carries the #111 closeout. The #168
audit-lanes decision in its Before-merge list is resolved: the owner
ruled the six root-built lanes that the audit tables omit, four
Rust/maturin lanes and two pure-Python lanes,
[out of scope](lto-configure-probe-audit.md#out-of-scope), so the #168
closing reference holds. The FlashAttention CK gate set on #111, the item in
that list that decided whether the #111 closing reference holds, is
satisfied: it passed on 2.8.4-16 in the W2A root on 2026-10-02, as recorded
above, so it no longer blocks that reference. Separately, the owner decides
whether that PR or a follow-up before W4 adopts the uvloop 0.23.0 security
fix that the [2026-10-02 sweep](#2026-10-02-freshness-sweep) tracked to
#110.

## 2026-09-25 Lemonade M6 Redeploy and Revalidation

M6 took the 11.9.0 repackage below through every gate of
[issue 141](https://github.com/nisavid/arch-strix-halo-pkgs/issues/141). The
states are recorded separately:

- **Source updated:** main `fce9532`, which contains #165 and #166.
  - #165 is the 11.9.0 repack. It pins `b6616eb3b`, the merge commit of the
    fork's upstream v11.9.0 sync (nisavid/lemonade#175). The fork's
    nisavid/lemonade#173 is deliberately excluded.
  - #166 makes the package's unit guard errexit-safe.
  - Patches 0001-0004 and the app's glib patch are carried; patch 0005 is
    dropped.
- **Built:** on 2026-09-25 from 11:05:14Z to 11:08:55Z, under the heavy-work
  lease in the memory-capped `builds.slice`, by unprivileged `makepkg -Cf`
  (never `-s` or `sudo`). `lemonade-server` took 67 s, `lemonade-app` 153 s,
  and `lemonade` 1 s. The scope's `memory.peak` was 7.0 GiB, with no OOM
  events. Each archive's `.BUILDINFO` PKGBUILD checksum equals its PKGBUILD
  at `fce9532`. The first build attempt, from #165 alone, failed in
  `package()` on the unit-guard errexit bug that #166 fixed.

  | Archive | sha256 |
  | --- | --- |
  | `lemonade-server-11.9.0-1` | `3754d73298b4538023a68bfdb9c8862e3ec5f38b25db671c364b303803c0303d` |
  | `lemonade-app-11.9.0-1` | `d6d4210dd4bf38323fe374af683a5fd0fba626392d1478845df613ec870b5779` |
  | `lemonade-11.9.0-1` | `90a63bd98bd22bedc11304caf88aaa45416d2181bfeb704c72fa344945f290d0` |

- **Published:** to both `strix-halo-gfx1151` repo databases by the M3 method:
  database backups, `cp -n` with a checksum check, and `repo-add` of exactly
  these three archives without `-R`. In each database exactly three entries
  changed, and each `%SHA256SUM%` matches its archive.
- **Seam check before install:** every `NEEDED` soname and every depend of the
  three archives was satisfied by the current host without `-Syu`
  (`lemonade-server` 13 sonames, `lemonade-app` 14, `lemonade` 0). The host
  had pending protobuf, Abseil, gRPC and ONNX upgrades, so the install was
  `pacman -U` of exactly the three files, never `-Sy` or `-S`. pacman changed
  exactly those three packages. This check is a new gate in M6.
- **Deployed/installed:** by the owner in an exclusive window on 2026-09-25,
  from about 13:58Z to 15:05Z.
  - The 11.9 layout is live. The package drop-in `30-env-files.conf` owns
    the `EnvironmentFile=` order: conf.d, then `/etc/default/lemond`, then
    `/usr/lib/lemonade/llamacpp-gfx1151.env`. `/etc/default/lemond` (0640)
    and `zz-secrets.conf` (0660) are unmodified backup files, and there are
    no `.pacnew` or `.pacsave` files.
  - The first start migrated the legacy JSON state into `/var/lib/lemonade`
    with identical sha256s. `model_storage.path` is unchanged.
  - `config.json` was rewritten sparse by a generic computation against
    `lemond`'s merged defaults: the built-ins at `b6616eb3b` plus the
    packaged overlay. It keeps every non-default key, including the full
    live llama.cpp args, and the owner reviewed it in redacted form before
    the install.
  - The service environment adds only `CACHE_DIRECTORY`.
- **Installed-smoked:** the service is active on 11.9.0, and all five owner
  pins are loaded (`pins_same`, `pins_loaded`). `model_storage_same` holds.
  All four llama-server processes carry `--no-mmap`. No legacy cache dir
  remains, and no env keys were removed.
- **Live-scenario validated:** the M4 set, the root subset, the app
  checklist, and the Open WebUI seam pass. The runs used main `fce9532`.

| Check | Scope | Result |
| --- | --- | --- |
| The M4 unprivileged scenario set: the same 17 scenario ids as the M4 run of record | unprivileged | 17/17 |
| `lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion`, `lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion`, `lemonade.nofetch.preplaced-load-missing-model` | root | 3/3 |
| `lemonade.app.pin-startup-text` (operator checklist) | owner | pass |
| Open WebUI request shapes against the 11.9 service | unprivileged | 5/5 |
| nisavid/lemonade `test/server_env_vars.py` at `b6616eb3b` | unprivileged, free test port | 35/38; the 3 failures are expected |

- **Provenance rerun:** `lemonade.provenance.family-no-fallback` first
  failed, because it compares the installed versions against the host's
  local sync database copy. That copy is stale by design: `pacman -U` ran
  without `-Sy`. Re-run read-only against the published repo database
  through a private `pacman --dbpath`, it passes with `provenance_ok`. The
  host's local `strix-halo-gfx1151` sync database copy stays at 11.7 until
  the next full `-Syu` (W5), which is expected.
- **App checklist:** the app reported version 11.9.0. Pinning and unpinning
  were reflected in the live and persisted pins, the chat reply rendered,
  and the five owner pins stayed intact.
- **Open WebUI seam:** the five request shapes that Open WebUI sends all
  passed against the 11.9 service:
  - embeddings on zembed returned 2 vectors of dimension 2560;
  - rerank with `top_n` on both `/reranking` and `/rerank` returned results
    that carry `index` and `relevance_score`, with the correct top index;
  - `chat/completions` on the pinned chat model passed both non-streaming
    and SSE streaming. The answer was correct, the reasoning was in
    `reasoning_content`, and the stream ended in `[DONE]`.

  The full Open WebUI S6 re-smoke (arch-pkgs PR #94 at `2dc97e8`) is blocked
  by design before the cutover and exits 75, because no arch-pkgs
  Open WebUI of record is deployed yet. It runs in the M5 trial
  (arch-pkgs #89). By owner ruling, the owner's Open WebUI UI spot check is
  N/A: there is no configured consumer, and the request shapes cover the
  seam.
- **Fork env-var tests:** `test/server_env_vars.py` ran against the
  installed `lemond` on a free test port, leaving the live service untouched:
  the same PID, 0 restarts, and health 200 throughout. The three
  `TestDefaults` failures are two stale fork assertions, filed as
  nisavid/lemonade#179 (`ctx_size` 4096 against the fork's 11.9 default of
  -1, and `global_timeout` 300 against 600), plus `max_loaded_models = -1`,
  which is the packaged overlay's intended distro setting.

**Host customization.** On the reference host, the service's cache dir stays
at upstream's `/var/cache/lemonade`, which is bind-mounted from a host data
volume through `/etc/fstab` (`bind,nofail`). This follows the host's
existing convention for other `/var` data. `CacheDirectory=` gives `lemond`
a mount dependency, so the service fails closed if the volume is missing.

**Findings and follow-ups:**
- [nisavid/lemonade#177](https://github.com/nisavid/lemonade/issues/177):
  `lemond` does not exit after "Cleanup complete", so systemd kills it with
  SIGKILL at the host's 10-second stop timeout. It happens on 11.7 and 11.9.
  The proposed mitigation after M6 is a packaged `TimeoutStopSec=30s`
  drop-in, which is not done.
- [nisavid/lemonade#178](https://github.com/nisavid/lemonade/issues/178):
  rerank ignores `top_n` and returns every result. Open WebUI truncates on
  the client side, so this is harmless for that consumer.
- [nisavid/lemonade#179](https://github.com/nisavid/lemonade/issues/179): the
  stale `TestDefaults` assertions in `test/server_env_vars.py`.
- **Known condition:** the Lemonade-managed vllm and sd-cpp backends are
  unused. Their venvs contain absolute paths from their original location,
  so they need a reinstall if they are ever used; `no_fetch_executables`
  blocks an automatic fetch.

**Candidate closeout:** `lemonade-upstream-11.9.0` is adopted, because its
build, publish, install, installed-smoke, and live-validation gates are
done. `lemonade-upstream-2026.39.1` stays tracked under #163.

**Freshness at closeout:** the cache-aware Lemonade check run for this
closeout reported fork main at `b33524f52`, one commit past the `b6616eb3b`
pin. That commit is nisavid/lemonade#173, a build-only CMake change that M6
deliberately excluded. The new `lemonade-fork-b33524f` candidate tracks it
under #163, the next Lemonade repin, and also covers the v2026.39.1 baseline
drift that the same check reports. With it, the Lemonade check exits 0, and
the explicit tracker validation finds all 11 unique issue gates open.

## 2026-09-25 Lemonade 11.9.0 Repackage (Source Only)

The M6 repackage for
[issue 141](https://github.com/nisavid/arch-strix-halo-pkgs/issues/141) moves
the Lemonade family to the fork's upstream v11.9.0 sync. This record covers
the source update:

- **Source updated:** `lemonade-server`, `lemonade-app`, and `lemonade` are
  at 11.9.0-1. The pin is `b6616eb3b`, the merge commit of the fork's
  upstream v11.9.0 sync (nisavid/lemonade#175), in `[source_pins]` and the
  fork-main freshness cursor. Beyond the sync-branch head `66c7642e8` that the
  branch first pinned, the merge adds only the pinned-reload eviction fix
  (`553d923`, a three-line `server.cpp` change). Patch 0005 is dropped, because the sync contains
  the fork fix for nisavid/lemonade#168. Patches 0001-0004 and the app's glib
  patch apply unchanged. The package follows the 11.9 service layout: the
  config and cache dirs are split, and the distro defaults gain
  `max_loaded_models: -1`. The `30-env-files.conf` drop-in owns the service's
  `EnvironmentFile=` order: conf.d, then `/etc/default/lemond`, then the
  packaged llama.cpp env file, which moves out of conf.d. Both
  `/etc/default/lemond` and `zz-secrets.conf` are backup files, and no install
  script writes owner config. See the package README and
  [Lemonade Live Validation](lemonade-live-validation.md#service-configuration-from-119).
- **Built, published, deployed/installed, installed-smoked, live-scenario
  validated:** done in M6 from main `fce9532`; see the 2026-09-25 Lemonade
  M6 Redeploy and Revalidation section above.
- **Freshness:** a Lemonade-only checker run on 2026-09-25 after the
  merge-commit repin reported fork-main `current` at `b6616eb3b`. The
  upstream-release check reports `baseline_drift` to `v2026.39.1`
  (2026-09-23), the first calendar-versioned release. By owner decision on
  2026-09-25, the resurrection finishes on v11.9.0, and the calendar-versioned
  line follows under nisavid/lemonade#176. The
  `lemonade-upstream-2026.39.1` candidate is tracked under #163, which packages
  that line after the fork sync.

## 2026-09-24 Lemonade M4 Live Validation

M4 validated the installed Lemonade family against the X4 bar (#140). The
states are recorded separately:

- **Source updated:** `lemonade-server 11.7.0-2` (patch 0005) from #152, with
  the job-count fix from #156. The scenario fixes found by the first live runs
  are #157, #158, #159 and #160.
- **Built:** from main `66439a6` inside the memory-capped `builds.slice`,
  with `MAKEFLAGS=-j10` (ninja ran `-j 10`). The build took 2m22s, and the
  scope's `memory.peak` was 3.0 GiB with no OOM events. The archive's
  sha256 is
  `0737c0b208b4580452f9c8d7ae7f032b17e82403d621942f279bcc2de5353ddc`, and its
  `.BUILDINFO` PKGBUILD checksum equals main's PKGBUILD. Against 11.7.0-1,
  only `usr/bin/lemond` and `usr/bin/lemonade` differ.
- **Published:** 2026-09-23 to both `strix-halo-gfx1151` repo databases.
  In each database exactly one entry changed, and the database checksum
  matches the archive.
- **Deployed/installed:** by the owner on 2026-09-23 (#139). `lemond` restarted
  on 11.7.0-2, which replaced the host's temporary hand edit of
  `architecture_defaults.json`.
- **Installed-smoked:** the post-install checks passed.
  - The family comes from `strix-halo-gfx1151`: repo order beats the
    `lemonade-server 11.9.0` builds in CachyOS and Arch `extra`.
  - `pacman -Qkk` is clean apart from the root-only `zz-secrets.conf`.
  - The no-fetch drop-in and the endpoint blackholes are live.
  - `offline` and `no_fetch_executables` are true, and `--no-mmap` is in the
    llama.cpp args.
  - All five owner pins are loaded.
  - The four help smokes pass.
- **Live-scenario validated:** 20 of 20, in two runs of record:
  - unprivileged run `run-20260924T001234Z` at main `cd1bf6a`: 17/17;
  - root run `root-run-2` at main `95412d0` on 2026-09-25: 3/3. An identical
    run at the same commit on 2026-09-24 also passed 3/3, and the 2026-09-25
    run replaced its artifacts. These three scenarios read the backend's
    `/proc/<pid>/maps`, the backend cache and `ss -p` owners, which needs
    root. #160, the only change between the two commits, touches just the
    backend-library check that these three use.

| X4 behavior | Scenario id | Result |
| --- | --- | --- |
| Installed smokes | `lemonade.cli.help`, `lemonade.server.help`, `llama.cpp.hip.help`, `llama.cpp.vulkan.help` | pass |
| GGUF text, direct, HIP and Vulkan | `llama.cpp.hip.qwen3-0.6b-q8-0.completion`, `llama.cpp.vulkan.qwen3-0.6b-q8-0.completion` | pass (all 29 of 29 layers offloaded) |
| GGUF text via Lemonade, HIP and Vulkan | `lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion`, `lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion` | pass (root) |
| Start and restart with config preserved; HIP discovery | `lemonade.lifecycle.restart-config-hip-discovery` | pass |
| Pin persistence and startup restore | `lemonade.pins.persistence-startup-restore` | pass |
| Budget admit and refuse, with GTT counted | `lemonade.budget.gtt-admit-refuse` | pass (effective capacity 58.08 GB) |
| Pinned and in-use models never displaced | `lemonade.residency.pinned-busy-not-displaced` | pass |
| Provenance; no foreign or mixed package | `lemonade.provenance.family-no-fallback` | pass |
| No silent downloader | `lemonade.nofetch.preplaced-load-missing-model` | pass (root) |
| Consumer pins on the service | `lemonade.pins.service-consumer-pins` | pass |
| Pinned qwen35moe chat | `lemonade.chat.pinned-user-model.qwen35moe` | pass |
| Embeddings (zembed) | `lemonade.pooling.zembed-1-q4-k-m.embeddings` | pass |
| Rerankers | `lemonade.pooling.bge-reranker-v2-m3.rerank`, `lemonade.reranking.zerank-2.selected-logit` (isolated), `lemonade.reranking.zerank-2.selected-logit.service` | pass |
| App launch with pin and startup controls, plus one text interaction | `lemonade.app.pin-startup-text` (operator checklist) | pass (owner, 2026-09-25; see below) |
| Kokoro TTS and the app's TTS interaction | none | deferred to generation C W2B (#113) |

The Open WebUI consumer scenarios for zembed and zerank belong to arch-pkgs
(M5, arch-pkgs #59). This record is their prerequisite receipt. The seam
receipt ids are `lemonade.pins.service-consumer-pins`,
`lemonade.pooling.zembed-1-q4-k-m.embeddings`,
`lemonade.reranking.zerank-2.selected-logit`,
`lemonade.reranking.zerank-2.selected-logit.service` and
`lemonade.pins.persistence-startup-restore`. The confirmed endpoint is
`http://127.0.0.1:13305/api/v1`, and the bind address and port are
unchanged.

**No-silent-downloader proof (root).** The host's registered but absent
`Qwen3.5-0.8B-GGUF` was requested through `/load`, inference auto-load and
Ollama auto-load:
- Every path refused it.
- The model cache and the backend cache were unchanged.
- No non-loopback outbound connection from `lemond` or its children was
  observed during the sampled phases. The check excludes client connections
  accepted on the service's listening port.
- Each logged, blackholed download attempt was recorded.

The pre-placed test model then loaded on each path with no download logged,
unchanged caches, and no non-loopback outbound connection observed. The ROCm backend's 26 mapped
ROCm, HIP and llama.cpp libraries are all owned by `strix-halo-gfx1151`
packages. None come from lemond's cache.

**App operator checklist** (`lemonade.app.pin-startup-text`): the owner ran it
in the desktop session on 2026-09-25 against `lemonade-app 11.7.0-1` and
`lemonade-server 11.7.0-2`. All five steps passed:
1. The app launched and its About dialog showed version 11.7.0.
2. Pinning the built-in `Qwen3-0.6B-GGUF` listed it in `/api/v1/pins` as
   loaded and added it to the persisted `pinned_models`.
3. Unpinning removed it from both, leaving the five owner pins loaded.
4. One chat prompt rendered a text reply.
5. The model was unloaded, and the final pins and persisted `pinned_models`
   were exactly the five owner pins, all loaded.

The checklist names the registered `user.Qwen3-0.6B-Q8_0-GGUF`. The owner
used the built-in `Qwen3-0.6B-GGUF` instead, which is the same base model
under a different registration. The checklist tests the app's pin,
startup-pin and chat controls, which work the same for any registration,
so the pass stands with this deviation recorded.

**Owner decisions recorded during M4:**
- **Slot limit:** `max_loaded_models` changed from 2 to -1 (unlimited) on
  2026-09-24. With five pins filling both LLM slots, every new LLM load
  returned 409. The fork's host contract is that pins count toward residency
  and the host runs -1. The GTT-aware occupancy budget remains the admission
  bound. The source of the earlier 2 is indeterminate: it predates the
  retained journal, and no ASHP tool writes service config. The setting
  survived two later `lemond` restarts. The M6 repackage ships -1 in the
  packaged `defaults.json` (#141).
- **Config directory ownership:** `/etc/lemonade` and `conf.d` reset to
  `root:root`, the ownership the package ships.
- **Stored custom-arg values:** checked for leftovers of the fork quoting
  regression; there were none.

**Ledger closeout (2026-09-25):** #139 and #140 closed as completed. The
first #139 build, from main `d129835`, published `lemonade-app` and
`lemonade` 11.7.0-1, `python-pydantic-core-gfx1151` 2.46.5-2, and the
unchanged llama.cpp b9442 backends. The 11.7.0-2 server build above replaced
only `lemonade-server`.
- `lemonade-fork-3d59910` is adopted: its build, publish, install, and
  live-validation gates are done. Kokoro TTS was deferred to #113 by
  decision and does not gate this candidate.
- `pydantic-core-2.46.5-1-arch`, installed in the same transaction, is
  adopted after its installed smoke (see the pydantic-core host hazard
  below).
- `lemonade-upstream-11.9.0` stays tracked under the M6 repackage (#141).

The explicit tracker validation then found all 11 unique issue gates open.
The 24-hour freshness sweep was not rerun for this closeout, and it is due.
A cache-aware Lemonade check already reports fork main past `3d5991033` and
a new upstream release. Neither Lemonade record matches that result, so the
sweep must give it its own disposition.

## 2026-09-23 Lemonade Args-Merge Fix

After the M3 repin, `lemonade-server 11.7.0-1` was built and installed under
#139. It could not load any qwen35 or qwen35moe model, including the host's
pinned chat model. `RecipeOptions::inherit` kept the quote characters of the
architecture default `--chat-template-kwargs '{"preserve_thinking":true}'`
when it merged that value into the non-empty global `llamacpp.args` (the
distro defaults always set `--no-mmap`). It then quoted the value again, so
llama-server rejected a quoted JSON string and exited. `lemonade-server
11.7.0-2` carries patch 0005, which tokenizes both sides without keeping
quotes; see [Patch Inventory](../patches.md). The regression is fork-only:
fork commit `e3d08ffa6` stacked a second quoting layer on upstream's merge,
and upstream builds produce the correct argv. The fork fix is
nisavid/lemonade#168, and patch 0005 drops at the Lemonade repin to a fork
commit that contains it. A standalone C++ check against
the pinned `custom_args.h` confirms that the merged argv value is exactly
`{"preserve_thinking":true}`, that `--no-mmap` stays present, and that a value
with spaces still round-trips. The unpatched merge fails the JSON and
spaced-value checks. `lemonade.chat.pinned-user-model.qwen35moe` is the live
guard. This is a source update only: 11.7.0-2 was not built,
deployed/installed, installed-smoked, or live-scenario validated in this
change; #139 and #140 own those gates.

## 2026-09-22 Freshness Admission

An uncached sweep started at `2026-09-22T15:56:39-04:00` found 28
action-required families and one query failure across the 45 configured
families. The llama.cpp query failure came from an upstream change, not from
the checker: Arch moved llama.cpp into its official repositories and the AUR
`llama.cpp-hip` and `llama.cpp-vulkan-bin` baselines were deleted. Separately,
upstream switched to semantic versioning with v0.2.0 and has published
b-number builds as GitHub prereleases since then, so the b-number `release`
check reports only prereleases. The llama.cpp freshness policy now checks the
upstream `v`-prefixed stable tags (`stable-tag`, recorded 0.4.1) against the
Arch `llama-cpp` and `ggml-hip` baselines. The b-number `release` check and its
source contract are unchanged.

Every non-current family now has a disposition in
`docs/maintainers/update-candidates.toml`. The final uncached sweep completed
at `2026-09-22T16:35:44-04:00` and exited 0 with `--fail-on actionable`. It
reported 29 stable updates, five branch-head movements, two baseline drifts,
one prerelease-only family (llama.cpp), and eight current families. Applying
the ledger yielded 34 tracked families, two rejected families (AutoRound and
llmcompressor, which are upstream-scope exclusions for this convergence line),
one adopted family, and eight current families, including llama.cpp. The
ledger holds 35 active tracked candidate records and no blocked records; the
extra record is `llama-cpp-v0.4.1`, which stands as the W2B rebuild target
without matching a family result. The explicit tracker validation queried
their nine unique issue gates, and all nine were open issues in this
repository. The [closeout sweep](#closeout-sweep) below supersedes these
counts.

This sweep is also the one fresh sweep that freezes the version universe for
candidate generation C ([issue #105](https://github.com/nisavid/arch-strix-halo-pkgs/issues/105)).
Issue 105 selects C's coherent PyTorch and vLLM line within this frozen
universe; the 2026-08-11 line pick is superseded. Lemonade is exempt from the
freeze and follows the deployed, validated fork commit. Later upstream drift
routes to post-closeout maintenance unless it is a security fix or a build
breakage. Until C closes out, later sweeps disposition that drift as tracked to
[the post-closeout drift issue](https://github.com/nisavid/arch-strix-halo-pkgs/issues/147);
security fixes and build breakage are tracked to the C work unit that owns
the family.

The superseded tracked and blocked records were terminalized as rejected.
The former `lemonade-upstream-11.5.2` blocker was closed as superseded before
package adoption. The fork candidates `lemonade-fork-187b4a2` and
`lemonade-fork-586e190` were later superseded by `lemonade-fork-3d59910`, the
frozen fork main commit `3d5991033e4cb28152ace4013f7f22a52c3bd617` that the
[Lemonade repin](https://github.com/nisavid/arch-strix-halo-pkgs/issues/137)
consumes. The upstream 11.9.0 baseline drift routes to the
[upstream-sync repackage](https://github.com/nisavid/arch-strix-halo-pkgs/issues/141).

### Generation C line selection

Issue 105 selected C's version line within the frozen universe. The dated
record is
[`docs/wayfinder/research/c-line-selection-2026-09-22.md`](../wayfinder/research/c-line-selection-2026-09-22.md),
with the corrections from three adversarial verification passes applied:

- Foundation: CPython 3.14.7, TheRock 7.14.1 (`f51dc6c9`; ai-notes
  `dbfb70ef`), and MIGraphX 2.16.1 at `2487b688`.
- PyTorch lane: ROCm PyTorch `release/2.12` `13da0862` (2.12.0), ROCm Triton
  3.8.0 `669b31ac`, AOTriton 0.13b, and TorchVision 0.27.1.
- Serving closure: vLLM 0.30.0, Transformers 5.16.1, tokenizers 0.23.2,
  safetensors 0.8.0, compressed-tensors 0.17.0, mistral-common 1.11.7, NumPy
  2.5.3 (fallback 2.4.6), and pydantic-core 2.46.5 with Arch pydantic 2.13.5.
- Divergence: `prometheus-fastapi-instrumentator` stays at the host's 7.0.0
  behind an OpenAI-serving `/metrics` gate in W6. Superseded on 2026-09-29:
  vLLM 0.30.0 requires `prometheus-fastapi-instrumentator>=8.0.0`, so W2A
  packages 8.1.0 instead.
- W5 removals by default: llmcompressor, AutoRound, and AITER. The owner can
  override.

The candidate ledger now routes the selection to its execution issues:
[#108](https://github.com/nisavid/arch-strix-halo-pkgs/issues/108) (W1
foundation), [#109](https://github.com/nisavid/arch-strix-halo-pkgs/issues/109)
(PyTorch, Triton, AOTriton),
[#110](https://github.com/nisavid/arch-strix-halo-pkgs/issues/110) (model and
runtime dependencies),
[#111](https://github.com/nisavid/arch-strix-halo-pkgs/issues/111)
(TorchVision, vLLM), and the nonblocking lanes #118 through #121. Where the
selection is older than the sweep's latest, the sweep record is rejected as
outside the selected line and a standing tracked record carries the selected
version: AOTriton 0.13b, TorchVision 0.27.1, Transformers 5.16.1,
compressed-tensors 0.17.0, and mistral-common 1.11.7. DuckDB, asyncpg,
zstandard, cryptography, orjson, AOCL-LibM, and AOCL-Utils are not in C's
regenerated closure and route to post-closeout maintenance (#147). That
includes the cryptography security refresh: cryptography 50.0.0 fixes
CVE-2026-69247 in PKCS#7 decryption, but no installed consumer of the host's
`python-cryptography-gfx1151` 48.0.0-1 calls the PKCS#7 decryption APIs, and
the owner has not yet answered whether to admit the refresh earlier. No active
record points at #105.

The sweep's TheRock `release` check masked the stable `therock-10.0` release
(published 2026-08-26). `latest_github_release` takes the first stable
release in GitHub API order, not the PEP 440 maximum, so it reported 7.14.1.
TheRock 7.14.1 stays: the approved end state names TheRock 7.14.x, and AMD
publishes no gfx1151 10.0 dist tarball. The checker fix is routed to #147 and
is not part of this admission.

### pydantic-core host hazard

Closed on 2026-09-23 by the #139 install; see the fix status below. Before
that install, the host had `python-pydantic` 2.13.4 with
`python-pydantic-core-gfx1151` 2.46.4. Arch `python-pydantic` 2.13.5 requires
pydantic-core 2.46.5 exactly but depends on an unversioned
`python-pydantic-core`. A routine host sync would therefore have installed a
mismatched pair, and `import pydantic` would have raised `SystemError` for
vLLM, FastAPI, OpenAI, mistral-common, and huggingface-hub consumers.

Fix status:

- Source updated: `python-pydantic-core-gfx1151` now tracks 2.46.5, rendered
  through `tools/render_recipe_scaffolds.py`.
- Package built: `tools/amerge build` plan `2301b532` produced
  `python-pydantic-core-gfx1151-2.46.5-1-x86_64.pkg.tar.zst`. An
  extracted-archive smoke imported it with pydantic 2.13.5 and validated a
  `BaseModel`. That archive predates the exact `python-pydantic` 2.13.5
  conflicts that the Lemonade repin (#137) added, so it was not published.
  The guarded source renders as `2.46.5-2`.
- Published: the #139 build produced `2.46.5-2` and published it to the
  `strix-halo-gfx1151` repo.
- Deployed/installed: installed alongside Arch `python-pydantic` 2.13.5 in
  the Lemonade family transaction
  ([#139](https://github.com/nisavid/arch-strix-halo-pkgs/issues/139)) on
  2026-09-23. `python-pydantic` no longer needs to be held.
- Installed-smoked on 2026-09-25: `pacman -Qkk` is clean for both packages,
  and the `pydantic_core` module is owned by
  `python-pydantic-core-gfx1151 2.46.5-2`. Python 3.14.6 imports pydantic
  2.13.5 with `pydantic_core` 2.46.5, coerces a `BaseModel` field, and
  raises `ValidationError` on invalid input.

### Closeout sweep

A forced sweep after the selection completed at `2026-09-22T17:19:38-04:00`
and exited 0 with `--fail-on actionable`. It reported the same 29 stable
updates, five branch-head movements, two baseline drifts, one prerelease-only
family, and eight current families. Applying the ledger yielded 29 tracked
families, seven rejected families (AOTriton, TorchVision, Transformers,
compressed-tensors, mistral-common, AutoRound, and llmcompressor), one
adopted family, and eight current families. Lemonade fork main had moved two
commits past `187b4a25f` to `586e1900f`: a docs refresh and a `serde_with`
bump in the Tauri app. Those are the additions the Lemonade candidate freeze
(nisavid/lemonade#155) named. A cache-aware rerun on 2026-09-22 found fork
main one commit further, at `3d5991033`: a CI and test-target fix for the
macOS and Fedora package jobs (nisavid/lemonade#160). #155 froze that commit, so
`lemonade-fork-3d59910` is tracked to the #137 repin and supersedes
`lemonade-fork-586e190`. The ledger holds 36 active tracked records and no
blocked records. The explicit tracker validation found all 12 unique issue
gates open in this repository.

Apart from the pydantic-core source update and build, this admission changes
maintenance metadata only. No other package source was updated, and no
package was deployed/installed, installed-smoked, service-smoked, or
live-scenario validated. The maintained Lemonade package source remains
10.7.0 at fork commit `e18b9c1e352df8ab5aff2ff353402f1ec77c47f2`. The
freshness evidence is due again 24 hours after the closeout sweep completed,
or sooner if package policy, package directories, checker behavior, or
relevant source metadata changes.

### Lemonade repin source update

The Lemonade repin (#137) moved `lemonade-server` and `lemonade-app` to the
frozen fork main commit `3d5991033`, whose CMake project version is 11.7.0 and
which contains upstream v11.7.0, and moved the source-free `lemonade` meta
package to version 11.7.0 to match. The freshness policy
now records that commit as the `fork-main` cursor and 11.7.0 as the
`upstream-release` baseline. `lemonade-fork-3d59910` stays tracked, with its
gate moved to the
[Lemonade family build and install handoff](https://github.com/nisavid/arch-strix-halo-pkgs/issues/139).
The new `lemonade-upstream-11.9.0` record tracks the 11.7.0 to 11.9.0
baseline drift to #141. The same change adds `python-pydantic<2.13.5` and
`python-pydantic>2.13.5` conflicts to `python-pydantic-core-gfx1151` and bumps
it to `2.46.5-2`, so pacman cannot pair pydantic-core 2.46.5 with any Arch
pydantic other than 2.13.5. The two
packages are installed together in the #139 transaction.

A refreshed sweep with `--fail-on actionable` exited 0 and reported 29 tracked,
seven rejected, one adopted, and eight current families. The explicit tracker
validation found all 12 unique issue gates open. This is a source update only:
no package was built for M3, deployed/installed, installed-smoked, or
live-scenario validated.

## 2026-08-12 Freshness Admission

A policy-forced sweep completed at `2026-08-12T02:47:52-04:00` after retiring
the removed `lemonade-server` and `lemonade-desktop` AUR package names as
automated Lemonade freshness baselines. The uncached sweep covered 45 families:
23 reported a stable update, five baseline drift, three branch-head movement,
and fourteen a current source cursor. An uncached closeout sweep at
`2026-08-12T04:59:17-04:00`, after the schema-v2 checker and ledger migration,
reproduced those results.

The sweep covered all 45 configured families. The reconciliation records every
candidate requiring disposition in `docs/maintainers/update-candidates.toml`.
Applying the reconciled ledger to that run yielded 27 tracked effective family
results, four rejected families, one blocked Lemonade family, five adopted
families, and eight current families. The schema-v2 ledger itself contains 29
active candidate records: 28 tracked and one blocked. Candidate-record
boundaries and checker-family result boundaries are not one-to-one.

The ledger records every active tracked or blocked candidate against a
repo-local GitHub issue; those issues own the active gates, and
`docs/backlog.md` is their compact discovery index. Terminal adopted and
rejected records do not retain issue gates. Lemonade stays blocked until W0
freezes the reviewed fork and coupled llama.cpp sources. AutoRound 0.14.2,
compressed-tensors 0.18.0, and llmcompressor 0.13.0 are rejected for this
convergence line; a separate active candidate owns the required
compressed-tensors 0.17.0 W2A lane.

The explicit closeout tracker validation queried the ten unique issue gates
referenced by those 29 active candidate records. All ten were open issues in the
canonical repository; no closed, mismatched, inaccessible, or malformed
tracker was accepted.

This reconciliation changes maintenance metadata only. It does not claim a
package source update, package build, deployment or installation, installed
smoke, service smoke, or live-scenario validation. The freshness evidence is
due again 24 hours after the recorded completion or sooner if package policy,
package directories, checker behavior, or relevant source metadata changes.

The Lemonade 10.7.0 source adoption is complete. Source updated:
`lemonade-server`, `lemonade-app`, and `lemonade` render as `10.7.0-1` from
`nisavid/lemonade` fork main commit
`e18b9c1e352df8ab5aff2ff353402f1ec77c47f2`, which syncs upstream Lemonade
v10.7.0. The 2026-06-15 review recorded upstream Lemonade `10.7.0`, AUR
`lemonade-server 10.7.0-3`, and AUR `lemonade-desktop 10.7.0-1` as its then
current baselines. The Lemonade server patch carry contains four patches for XDNA2
detection and the system-managed packaged llama.cpp backend story, and those
patches apply to the v10.7.0 source. Package built: `tools/amerge build` plan
`20260615T060038-cfa1ca5f` produced `lemonade-server 10.7.0-1`,
`lemonade-app 10.7.0-1`, and `lemonade 10.7.0-1`. Deployed/installed:
`tools/amerge deploy` plan `20260615T061400-faf5b90e` installed all three
packages, and `pacman -Q` reports `lemonade-server 10.7.0-1`,
`lemonade-app 10.7.0-1`, and `lemonade 10.7.0-1`. Local-repo verified:
`repo/x86_64` contains the matching archives and sync database entries.
Published-repo verified: complete; `/srv/pacman/strix-halo-gfx1151/x86_64`
contains the matching archives, and the `strix-halo-gfx1151` sync database
contains entries for all three `10.7.0-1` packages. Installed-smoked and
live-scenario validated: `python tools/run_inference_scenarios.py --scenario
lemonade.cli.help --scenario lemonade.server.help --scenario
lemonade.reranking.zerank-2.selected-logit --run-root
docs/worklog/inference-runs/20260615T-lemonade-10.7-postdeploy` passed three
scenarios with zero failures.

The ROCm PyTorch release/2.12 `c7badbdf` runtime-base source lane is adopted.
`python-pytorch-opt-rocm-gfx1151` pins ROCm/pytorch
`c7badbdf3d33d945a0ed4536aac5303bc933e6ee` and renders as `2.12.0-4`,
matching the current Arch `python-pytorch-opt-rocm 2.12.0-4` baseline. The
`f8efdb..c7badbdf` upstream range changes test coverage and NCCL
symmetric-memory source gating without touching local patch paths. Affected
native consumers are versioned beyond the unmerged ab32a1f/pkgrel-3 host drift:
`python-amd-aiter-gfx1151 0.1.14-4`,
`python-flash-attn-rocm-gfx1151 2.8.4-14`,
`python-torchao-rocm-gfx1151 0.17.0-6`,
`python-torch-migraphx-gfx1151 1.2-9`,
`python-torchvision-rocm-gfx1151 0.27.0-4`, and
`python-vllm-rocm-gfx1151 0.21.0-6`. Source updated: complete. Package built:
`tools/amerge build` plan `20260615T064435-54276c27` produced all seven
runtime-base bundle artifacts. Deployed/installed: complete on 2026-06-15; the
local package repo, configured `strix-halo-gfx1151` repo view, and `pacman -Q`
all report the seven expected versions. Installed-smoked: complete. `torch`,
AITER, FlashAttention, TorchAO, TorchVision, and vLLM imports passed, and the
FlashAttention CK backend-import scenario passed. The AMDMIGraphX protobuf-35
repair is built, published, installed, and post-install smoked:
`migraphx-gfx1151 7.13.0-2` from the local `strix-halo-gfx1151` repo now links
`libmigraphx_onnx.so` against `libprotobuf.so.35.0.0` and
`libutf8_validity.so.35.0.0`, and
`torch-migraphx.pt2e.quantizer-import` passed at
`docs/worklog/inference-runs/20260615T-pytorch-c7badbdf-migraphx-protobuf35-postinstall-agent`.
The TheRock render also makes the staged `magma-gfx1151`,
`rocm-gdb-gfx1151`, and `rocprofiler-compute-gfx1151` payloads explicit in
`therock-gfx1151`. Live-scenario validated: complete for the selected
runtime-base gate. The operator-owned live rerun passed
`torch-migraphx.resnet-tiny.dynamo` and `torch-migraphx.resnet-tiny.pt2e` at
`docs/worklog/inference-runs/20260615T-pytorch-c7badbdf-migraphx-protobuf35-live`.
The same run found that `vllm.qwen3_5.0_8b.text.basic` could not import
Transformers because installed Arch `python-scikit-learn 1.9.0-1` needed
`narwhals.stable.v2`; after `python-narwhals 2.22.1-1` was present,
`vllm.qwen3_5.0_8b.text.basic` passed at
`docs/worklog/inference-runs/20260615T-pytorch-c7badbdf-vllm-narwhals-postinstall`.
Keep that as host package-closure context rather than a vLLM package
dependency. vLLM did not gain a direct narwhals dependency; Transformers reached
narwhals through optional ambient scikit-learn imports, and the installed
scikit-learn package declares `narwhals>=2.0.1`.

The AOCL-Utils AUR epoch baseline review is complete. Current AUR
`aocl-utils 1:5.3-1` carries epoch 1 because upstream exposes the AOCL-Utils
5.3.0 source tree through tag `5.3`; the former `5.3.0` archive URL no longer
resolves. `aocl-utils-gfx1151` now renders as `5.3.0-1` from the current `5.3`
archive, with the matching AUR checksum and archive root. The AUR diff does
not change dependencies, options, install layout, patches, or runtime contract.
Source updated: package source metadata only. Package built:
`tools/amerge build` plan `20260615T055900-7ddc6d97` produced
`aocl-utils-gfx1151 5.3.0-1`. Deployed/installed: not required by this review.
Installed-smoked: not required by this review. Live-scenario validated: not
applicable.

The 2026-06-14 freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` from a fresh
worktree at `origin/main` commit `ab1fff5`. The checker did not use a cache and
exited `10` before disposition because it found 20 action-required families:
accelerate 1.14.0, aiohttp 3.14.1, AITER 0.1.15.post1, AOCL-Utils AUR
`1:5.3-1` baseline drift, AutoRound 0.13.1, compressed-tensors 0.17.1,
cryptography 49.0.0 with Arch `48.0.1-1`, CTranslate2 4.8.0, Lemonade 10.7.0
baseline drift, llama.cpp b9637 with AUR HIP b9627-1, llmcompressor 0.11.0,
mistral-common 1.11.3, CPython 3.14.6 baseline drift, ROCm PyTorch release/2.12
`c7badbdf3d33d945a0ed4536aac5303bc933e6ee` with Arch
`python-pytorch-opt-rocm 2.12.0-4`, safetensors 0.8.0, stable-diffusion.cpp
`bb90bfa00f858c7df6502e75f31c4440d4d11fde`, Blackcat `ai-notes` submodule
`dbfb70efc26fccf6ab2b00ee60ff0c96d37d37b0`, Torch-MIGraphX
`29aabb9cb40073c3510eb6887728aa4c2d7009a9`, Transformers 5.12.0, and vLLM
0.23.0. Those findings are dispositioned in
`docs/maintainers/update-candidates.toml`; active tracked candidates are visible
in `docs/backlog.md`.
The older b9444, f8efdb3, AITER 0.1.15-rc0, vLLM 0.22.0, and Transformers
5.9.0 candidates are superseded by the current 2026-06-14 observations. After
the 2026-06-14 disposition, a forced checker rerun exited `0`.

A 2026-06-15 forced checker rerun after the Wave 0 review updates found a newer
Lemonade fork-main head, which is now adopted as the Lemonade 10.7.0 lane
recorded above. The same review found newer llama.cpp and Torch-MIGraphX heads,
and the post-deploy checker rerun for the c7badbdf branch retargeted llama.cpp
to b9644 and llmcompressor to 0.12.0. The Python fast-track policy change then
invalidated the checker cache and forced a fresh network sweep. That sweep
retargeted llama.cpp to b9660, stable-diffusion.cpp to
`5a34bc7f6e0621dd2f899daa64476eac667d7ed3`, Transformers to 5.12.1, and ROCm
PyTorch release/2.12 to `7f7145337ddec35249faaa02ab3a9aea87b25029`; each is
tracked in `docs/maintainers/update-candidates.toml` and visible in
`docs/backlog.md`. No package source adoption, build, deploy/install, installed
smoke, or live validation is claimed for those retargeted follow-ups.

The 2026-06-14 reconciliation itself did not claim package implementation,
package build, deploy/install, host mutation, installed smoke, or live
inference validation. The ROCm PyTorch c7badbdf runtime-base lane is now
adopted as recorded above, so active follow-up work starts with coupled runtime
consumers including AITER, vLLM, Transformers, safetensors,
compressed-tensors, llmcompressor, mistral-common, AutoRound, accelerate, and
Torch-MIGraphX. Independent package lanes such as llama.cpp/Lemonade,
stable-diffusion.cpp, CTranslate2, aiohttp, and cryptography remain separate
tracked work.

The CPython 3.14.6 patch-release source lane is active as of 2026-06-15.
CPython 3.14.6 was released on 2026-06-10 with security and crash fixes, and
`python-gfx1151` now tracks the official 3.14.6 source tarball even though the
authoritative Arch `core/python` baseline and advisory CachyOS znver4 package
remain on 3.14.5. Arch and CachyOS remain integration references, not blockers
for accepted CPython patch releases. Source updated: complete. Package built:
complete; `tools/amerge` build plan `eabfcfe6` produced `python-gfx1151
3.14.6-1` after isolating CPython's PGO profile task from ambient installed
site-packages. Deployed/installed: not complete. Installed-smoked and affected
torch/vLLM-smoked: not complete. The remaining tracked gate is the coordinated
deploy/install, installed interpreter smoke, and affected runtime smoke lane.

Source updated: `python-auto-round-gfx1151` now renders from PyPI AutoRound
0.13.0 as `0.13.0-1`, and `python-compressed-tensors-gfx1151` now renders from
PyPI compressed-tensors 0.16.0 as `0.16.0-1`. Both llama.cpp backends now render
from upstream b9442 commit `d4c8e2c29ce2fb9a251a0a4a16d6c857b4f70f8c` as
`b9442-1`, and `lemonade-server` now renders as `10.6.0-9` so its
system-managed backend metadata labels the b9442 packaged backends.
`stable-diffusion.cpp-vulkan-gfx1151` now renders from upstream master commit
`be65ac7511b30379b003626c15224798929e33d4` as `r663.gbe65ac7-1`; source review
confirmed the upstream `ggml` gitlink still matches the explicit package source
pin. Package built: `tools/amerge` build plan `156db29f` completed for
`python-auto-round-gfx1151 0.13.0-1`,
`python-compressed-tensors-gfx1151 0.16.0-1`,
`llama.cpp-hip-gfx1151 b9442-1`, `llama.cpp-vulkan-gfx1151 b9442-1`,
`stable-diffusion.cpp-vulkan-gfx1151 r663.gbe65ac7-1`, and
`lemonade-server 10.6.0-9`. Deployed/installed: complete for those built
packages; `pacman -Q` reports each expected package version. Local-repo
verified: the local repo contains the matching archives. Published-repo
verified: the b9442 handoff recorded matching `strix-halo-gfx1151` sync
database entries for both b9442 backends and `lemonade-server 10.6.0-9`.
Installed-smoked: complete for AutoRound import, compressed-tensors import,
llama.cpp HIP and Vulkan server wrapper version checks, stable-diffusion.cpp
Vulkan CLI and server wrapper startup, Lemonade CLI startup, and Lemonade b9442
backend metadata. Live-scenario validated: complete for
`lemonade.reranking.zerank-2.selected-logit` at
`docs/worklog/inference-runs/20260531T-llama-b9442-postdeploy-live`.

The AITER 0.1.15.post1 and vLLM 0.23.0 observations are recorded without
package source adoption. AITER 0.1.15.post1 supersedes the 0.1.15-rc0 blocker
as the active release target, but the FlyDSL source-packageability and Triton
3.6+ ROCm source-lane concerns from the RC remain review inputs until release
metadata proves they are gone or a local dependency closure exists. ROCm
PyTorch c7badbdf is now adopted as the active release/2.12 runtime-base lane,
superseding f8efdb3 and reconciling the intermediate ab32a1f/pkgrel-3 host
drift described below. vLLM 0.23.0 supersedes the 0.22.0 candidate and remains
tracked until the local ROCm patch carry and runtime-base gates are handled.
Active follow-up work is visible in `docs/backlog.md` and
`docs/maintainers/update-candidates.toml`.

The Blackcat ai-notes `dbfb70efc26fccf6ab2b00ee60ff0c96d37d37b0` recipe
candidate is rejected after source review. The Strix Halo diff from
`3f15f9f1318491c9ee03782d8b2ebd41391de118` changes only Blackcat's
source-built `build-vllm.sh` and `vllm-env.sh` scripts: stale copied
llama.cpp shared libraries are deleted before a venv-style install is
refreshed, and source-built llama.cpp backend directories are kept out of
`LD_LIBRARY_PATH` so ROCm, Vulkan, and Atomic libraries do not mix. The current
package shape already owns the durable behavior through isolated
`llama.cpp-hip-gfx1151` and `llama.cpp-vulkan-gfx1151` prefixes, executable
RUNPATHs, and Lemonade's system-managed suffixed backend binaries. Atomic
TurboQuant remains a blocked package candidate requiring user/source-risk
approval before package policy, so the repo does not bump the ai-notes
submodule or rerender package scaffolds for this script-only delta. Source
updated: no package source ref changed. Package built: not applicable.
Deployed/installed: not applicable. Installed-smoked: not applicable.
Live-scenario validated: not applicable.

The 2026-05-26 AOCL 5.3 refresh is adopted. `aocl-utils-gfx1151`
renders from upstream AOCL-Utils `5.3.0` with the current AUR
`aocl-utils 1:5.3-1` baseline, and `aocl-libm-gfx1151` now renders from
upstream AOCL-LibM `5.3`. The AOCL-Utils source archive uses upstream tag
`5.3` while the source tree version remains `5.3.0`. The AOCL-LibM SCons
compatibility patch is refreshed
for the 5.3 source layout and still passes resolved `ALM_CC` and `ALM_CXX`
compiler paths to SCons because upstream validates those variables as existing
paths.

Package build and host closeout are complete. `tools/amerge` build plan
`c541b948` produced `aocl-utils-gfx1151 5.3.0-1`, and final build plan
`0045fab5` produced `aocl-libm-gfx1151 5.3-1` with the symlink-preserving
header install command. Deploy plan `ae011f92` installed both packages on the
reference host, and `pacman -Q` reports
`aocl-utils-gfx1151 5.3.0-1` and `aocl-libm-gfx1151 5.3-1`. The published
`strix-halo-gfx1151` repo database contains the rebuilt AOCL-LibM archive and
AOCL-Utils archive.

Installed smoke coverage passed. `pkg-config --modversion aocl-utils` reports
`5.3.0`; the installed AOCL-LibM runtime test loaded `/usr/lib/libalm.so`,
confirmed its `/usr/lib` runpath and `libau_cpuid.so` dependency, and compared
`amd_sin(0.5)` against glibc `sin`. `readelf` shows the installed
stable-diffusion.cpp Vulkan `sd-cli` binary links `libalm.so` with `/usr/lib`
runpath, and both `sd-cli-vulkan-gfx1151` and `sd-server-vulkan-gfx1151`
started from the installed wrappers and printed usage text. `pacman -Qkk`
reports UID/GID mismatches for the package payloads in this environment and no
missing-file evidence. No model-generation live scenario is claimed for this
AOCL lane; the derived downstream gate is the installed stable-diffusion.cpp
Vulkan wrapper startup smoke.

The Blackcat recipe-surface policy spec is docs-only. The classification now
lives in `docs/maintainers/blackcat-recipe-surfaces.md`, separating already
adopted package surfaces from tracked, rejected, and blocked future lanes. This
spec did not update package source refs, rebuild packages, deploy or install
artifacts, run installed smokes, or run live inference scenarios.

The Quark vLLM consumer artifact decision is scenario metadata plus durable
documentation, not package work. Source updated: no package source ref changed;
the model-source artifact decision pins the public, non-gated, Apache-2.0 AMD
Hugging Face model `amd/Qwen3-8B-WMXFP4FP8-AMXFP4FP8-AMP-KVFP8` at revision
`7d63d86fe5de2cee926e6ba54b0eec7f442323cf` with base model `Qwen/Qwen3-8B`.
The tracked `vllm.qwen3.8b-quark-amp.text.basic` scenario records
`terms_status="accepted"`, required `quantization="quark"`, required
`kv_cache_dtype="fp8"`, and Quark config version `0.11`.
Package built: no package build is required or claimed, and `amd-quark` is not a
runtime dependency of `python-vllm-rocm-gfx1151`. Deployed/installed: no package
or service mutation was performed. Installed-smoked: not run for this scenario.
Live-scenario validated: not complete; run the bounded installed vLLM generation
smoke only after the runtime base is stable, and re-review model provenance if
the revision, license, gating, base model, or file list changes.

The AWQ model-provenance decision is docs/scenario-only. The native AWQ vLLM
consumer lane now pins `QuantTrio/Qwen3.5-9B-AWQ` at revision
`938f8e3ef86c9d1e9bec3705e149694c172592f1`, records Apache-2.0 license
metadata and `Qwen/Qwen3.5-9B` base-model provenance, and tracks
`vllm.qwen3_5.9b-awq.text.basic` as the local scenario contract. Native AWQ,
compressed-tensors-format AWQ artifacts, and deprecated AutoAWQ tooling remain
separate; no AutoAWQ package is expected. Source updated: model-source
provenance is pinned in scenario/docs only. Package built: not applicable.
Deployed/installed: not applicable. Installed-smoked: not complete. Live-scenario
validated: not complete. Promotion waits for stable runtime-base evidence after
the PyTorch/Transformers lanes plus an operator-run host handoff that proves
vLLM ROCm extension import, `quantization="awq"`, LLM init, generation, and the
ROCm `VLLM_USE_TRITON_AWQ` selected-backend assertion.

The ROCm PyTorch release/2.12 `26872de` runtime-base source/build/deploy/live
closeout is complete.
Source updated: `python-pytorch-opt-rocm-gfx1151` now tracks ROCm/pytorch
`release/2.12` at `26872debb4452ea6dc898288618a15595e2317d9` and renders as
`2.12.0-2`. The 2026-05-28 targeted closeout check also found Arch
`python-pytorch-opt-rocm 2.12.0-2`; the local package version is aligned with
that pkgrel while the source pin remains the repo-owned ROCm branch target. The
package keeps the existing local ROCm/gfx1151 patch semantics refreshed against
that source and carries
`0009-match-aotriton-0.12-lazy-tensor-callbacks.patch` so the ROCm
mem-efficient attention path builds against the packaged
`python-aotriton-gfx1151 0.12b` headers.

Package built: `tools/amerge build` plan `395995a5` produced
`python-pytorch-opt-rocm-gfx1151 2.12.0-2` plus the affected native consumer
set, and follow-up build plan `9f99f3a2` produced the pkgrel-bumped delivery
set: `python-amd-aiter-gfx1151 0.1.14-2`,
`python-flash-attn-rocm-gfx1151 2.8.4-12`,
`python-torchao-rocm-gfx1151 0.17.0-4`,
`python-torch-migraphx-gfx1151 1.2-7`,
`python-torchvision-rocm-gfx1151 0.27.0-2`, and
`python-vllm-rocm-gfx1151 0.21.0-4`.

Deployed/installed: at the 26872de closeout, read-only installed-package
verification reported the same runtime-base versions. PyTorch was installed on
2026-05-26 at 04:23 EDT, and the downstream pkgrel-bumped consumer set was
installed on 2026-05-26 at 18:06 EDT. Installed-smoked: a read-only
import/version smoke against that installed set exited `0`, reporting
`torch 2.12.0`, HIP `7.13.26176`, one visible CUDA/HIP device, TorchVision
`0.27.0+8972967`, FlashAttention `2.8.4`, TorchAO `0.17.0`, Torch-MIGraphX
importability, vLLM `0.21.0`, and AITER JIT core importability. That smoke did
not run model generation and did not replace live scenario validation.

Live-scenario validated: at the 26872de closeout, complete for that final
installed pkgrel set. The operator-owned rerun passed `flash-attn.ck.backend-import`,
`torch-migraphx.pt2e.quantizer-import`, and
`vllm.qwen3_5.0_8b.text.basic` with three selected scenarios and zero failures
at `docs/worklog/inference-runs/20260527T-pytorch-26872de-postdeploy-live`.
The scenario stdout proved FlashAttention CK backend import against
`flash_attn 2.8.4`, Torch-MIGraphX PT2E quantizer importability, and vLLM
`0.21.0` generation on the installed PyTorch `2.12.0` stack. The raw run logs
remain ignored worklog evidence and should not be promoted into tracked docs.

The ROCm PyTorch release/2.12 `ab32a1f` follow-up was tracked as separate
drift rather than replacing the deployed 26872de closeout target. The
`26872de..ab32a1f` range has two ROCm commits: the large-matrix `triu`/`tril`
64-bit indexing fix and the UnaryUfuncInfo lambda syntax fix. The same targeted
check found the Arch `python-pytorch-opt-rocm 2.12.0-2` baseline, which is
reconciled by the adopted c7badbdf runtime-base lane because the source branch
moved beyond both the deployed 26872de stack and the intermediate ab32a1f host
drift. The adopted c7badbdf entry remains in
`docs/maintainers/update-candidates.toml`.

Post-#63 host reconciliation previously recorded an intermediate ab32a1f/pkgrel-3
runtime-base stack from a prior handoff, including
`python-pytorch-opt-rocm-gfx1151 2.12.0-3`,
`python-amd-aiter-gfx1151 0.1.14-3`,
`python-flash-attn-rocm-gfx1151 2.8.4-13`,
`python-torchao-rocm-gfx1151 0.17.0-5`,
`python-torch-migraphx-gfx1151 1.2-8`,
`python-torchvision-rocm-gfx1151 0.27.0-3`, and
`python-vllm-rocm-gfx1151 0.21.0-5`. That host state was not adopted package
metadata and was not repaired by publishing cached pkgrel-3 artifacts from the
unmerged ab32a1f lane. The adopted c7badbdf lane is the canonical
reconciliation for source metadata, package builds, deploy/install state,
local-repo verification, published-repo verification, installed-smoke evidence,
live-scenario validation, and published repository contents.

The llama.cpp b9330 and Lemonade fork `13b1af2` refresh is adopted. Both
packaged llama.cpp backends render from upstream `b9330` commit
`328874d054e0eb44591202a23c209cf02c18e3cb` as
`llama.cpp-hip-gfx1151 b9330-2` and
`llama.cpp-vulkan-gfx1151 b9330-2`, with the shared
`0001-server-return-selected-token-logits.patch` applied during `prepare()`.
The patch adds a generic `/completion` `token_logits` request field, disables
backend sampled-candidate logits when `token_logits` is requested, returns
prompt-final selected logits when `n_predict` leaves no generation budget,
validates selected token IDs before reading the logits buffer, serializes
selected-logit `token` as validated UTF-8 while preserving original token bytes
in `bytes`, and caps each request at 1024 selected token IDs. `lemonade-server`
and `lemonade-app` render from `nisavid/lemonade` fork main commit
`13b1af25f84cf08ad5f8bf0ec58980bdfc09c9e7` as
`lemonade-server 10.6.0-6` and `lemonade-app 10.6.0-5`; the `lemonade` meta
package remains `10.6.0-1`.

Source updated: recipe scaffolds were regenerated for both llama.cpp backends,
`lemonade-server`, and `lemonade-app`; Lemonade system-managed backend metadata
now points at the b9330 packaged backends; and the app package follows the fork
change that hides reranking adapter controls for base llamacpp models. Package
built: `tools/amerge` build plan `46a69d2a` completed for
`lemonade-server`, `lemonade-app`, both llama.cpp backends, and `lemonade`,
producing the Lemonade versions listed above and the initial b9330-1 llama.cpp
packages; follow-up build plan `b59627f0` produced
`llama.cpp-hip-gfx1151 b9330-2` and `llama.cpp-vulkan-gfx1151 b9330-2` after
the selected-token bounds guard. Deployed/installed: deploy plan `8e489a2e`
published and installed the Lemonade artifacts and the initial b9330-1 llama.cpp
packages; after the operator handback reported the b9330-2 deploy complete,
read-only installed-package verification reports
`llama.cpp-hip-gfx1151 b9330-2`, `llama.cpp-vulkan-gfx1151 b9330-2`,
`lemonade-server 10.6.0-6`, `lemonade-app 10.6.0-5`, and `lemonade 10.6.0-1`.
Installed-smoked: the installed b9330-2 plus Lemonade package set passed
`python tools/run_inference_scenarios.py --scenario llama.cpp.hip.help
--scenario llama.cpp.vulkan.help --scenario lemonade.cli.help --scenario
lemonade.server.help
--run-root docs/worklog/inference-runs/20260526T-llama-b9330-2-postdeploy`
with four scenarios and zero failures. Earlier b9330-1 plus Lemonade
selected-logit evidence passed
`python tools/run_inference_scenarios.py --scenario llama.cpp.hip.help
--scenario llama.cpp.vulkan.help --scenario lemonade.cli.help --scenario
lemonade.server.help --scenario lemonade.reranking.zerank-2.selected-logit
--run-root docs/worklog/inference-runs/20260526T021053-lane4-b9330-closeout`
with five scenarios and zero failures. Direct HIP and Vulkan `/completion`
smokes against the tiny GGUF fixture returned finite `token_logits` for
requested IDs `[0, 1, 2]` with `n_predict: 0`, included both `token` and
`bytes` fields, and rejected 1025 requested IDs with HTTP 400 and the
1024-token cap message. Live-scenario validated: the installed b9330-2
selected-logit scenario passed
`lemonade.reranking.zerank-2.selected-logit` with zero failures at
`docs/worklog/inference-runs/20260526T-llama-b9330-2-postdeploy-live`.

The llama.cpp b9352 source refresh is adopted. Both packaged backends now render
from upstream `b9352` commit `b4c0549a49be9e6dc59ac9d0a5bc21dbda910774` as
`llama.cpp-hip-gfx1151 b9352-1` and
`llama.cpp-vulkan-gfx1151 b9352-1`, with the shared
`0001-server-return-selected-token-logits.patch` still applied during
`prepare()`. Source review for `b9330..b9352` found Vulkan conv2d and coopmat1
work, a ZenDNN matmul naming fix, SYCL VMM pool work, model support additions,
and WebGPU/CUDA maintenance; no upstream changes touched `tools/server`, and
the selected-token logits patch applies cleanly without fuzz.

Source updated: recipe scaffolds were regenerated for both llama.cpp backends
and `lemonade-server`; Lemonade system-managed backend metadata now labels the
b9352 packaged backends; and the freshness baseline now records AUR
`llama.cpp-hip b9352-1` while the Vulkan baseline remains
`llama.cpp-vulkan-bin b9222-1`. Package built: `tools/amerge` build plan
`c8c6175b` produced `llama.cpp-hip-gfx1151 b9352-1`,
`llama.cpp-vulkan-gfx1151 b9352-1`, and `lemonade-server 10.6.0-7`.
Deployed/installed: complete; read-only `pacman -Q` reports
`llama.cpp-hip-gfx1151 b9352-1`, `llama.cpp-vulkan-gfx1151 b9352-1`, and
`lemonade-server 10.6.0-7`. Installed-smoked: complete for b9352; the installed
help scenarios `llama.cpp.hip.help`, `llama.cpp.vulkan.help`,
`lemonade.cli.help`, and `lemonade.server.help` passed with zero failures at
`docs/worklog/inference-runs/20260527T-llama-b9352-postdeploy-help`.
Live-scenario validated: complete for b9352; the installed
`lemonade.reranking.zerank-2.selected-logit` scenario passed with zero failures
at `docs/worklog/inference-runs/20260527T-llama-b9352-postdeploy-live`.

The llama.cpp b9357 refresh is adopted. Both packaged backends now render from
upstream `b9357` commit `4d8cc0c56ffba3f8b7fdb0130627fed2a6f71958` as
`llama.cpp-hip-gfx1151 b9357-1` and
`llama.cpp-vulkan-gfx1151 b9357-1`, with the shared
`0001-server-return-selected-token-logits.patch` still applied during
`prepare()`. Source review for `b9352..b9357` found MiniCPM5 tokenizer support,
a server SSL log scheme adjustment in `tools/server/server-http.cpp` and
`tools/server/server-http.h`, Vulkan transfer-queue selection changes for AMD
UMA devices, and CI/docs maintenance. The upstream range does not touch
`tools/server/server-context.cpp`, `tools/server/server-task.cpp`, or
`tools/server/server-task.h`; direct `git apply --check`, patch dry-run, and
`makepkg --nobuild --nodeps --force` source preparation applied the
selected-token logits patch cleanly.

Source updated: recipe scaffolds were regenerated for both llama.cpp backends
and `lemonade-server`; Lemonade system-managed backend metadata now labels the
b9357 packaged backends; and the freshness baseline records upstream llama.cpp
release `b9357`. Package built: `tools/amerge` build plan `05912058` produced
`lemonade-server 10.6.0-8`, `llama.cpp-hip-gfx1151 b9357-1`, and
`llama.cpp-vulkan-gfx1151 b9357-1`. Deployed/installed: complete for b9357;
read-only installed-package verification reports `lemonade-server 10.6.0-8`,
`llama.cpp-hip-gfx1151 b9357-1`, and
`llama.cpp-vulkan-gfx1151 b9357-1`. Installed-smoked: complete for b9357; the
installed help scenarios `llama.cpp.hip.help`, `llama.cpp.vulkan.help`,
`lemonade.cli.help`, and `lemonade.server.help` passed with zero failures at
`docs/worklog/inference-runs/20260528T-llama-b9357-postdeploy-help`.
Live-scenario validated: complete for b9357; the installed
`lemonade.reranking.zerank-2.selected-logit` scenario passed with zero failures
at `docs/worklog/inference-runs/20260528T-llama-b9357-postdeploy-live`.

After recording b9357 source/build/install/live progress, a targeted
`tools/check_package_updates.py --only llama_cpp --json --fail-on actionable`
check found upstream llama.cpp `b9371` commit
`f12cc6d0fa96d6a3c33952f06b7439ac43a3c3fe` and AUR HIP baseline `b9371-1`.
This b9371 observation was later superseded by the 2026-05-31 b9442 refresh
and the post-deploy b9444 source follow-up.

The 2026-05-25 AITER stable-release refresh is adopted and live-validated.
`python-amd-aiter-gfx1151` now renders from upstream tag `v0.1.14` as
`0.1.14-1`, replacing the superseded `v0.1.14-rc0` source lane while
preserving the local gfx1151 patch carry. Source verification passed with
`makepkg --verifysource -f`, source preparation and patch application passed
with `makepkg --nobuild --nodeps --force`, package-local tests passed with
`pytest tests packages/python-amd-aiter-gfx1151/tests -q`, and
`tools/amerge build python-amd-aiter-gfx1151 -y` built the package.
Deploy/install completed after operator handoff; `pacman -Q` reports
`python-amd-aiter-gfx1151 0.1.14-1`. The installed AITER smoke imported
`aiter.jit.core` against visible host ROCm and reported `amd-aiter 0.1.14`.
A constrained Qwen3.5 vLLM smoke with `--gpu-memory-utilization 0.25` passed
and generated `ready`. After the host Lemonade server was stopped, the tracked
default `vllm.qwen3_5.0_8b.text.basic` scenario passed at
`docs/worklog/inference-runs/20260524T220946` in `40.814022` seconds with
the previous `gpu_memory_utilization=0.75` setting. After tightening the tiny
Qwen scenario contract to `0.25`, the same scenario passed again at
`docs/worklog/inference-runs/20260524T222250` in `42.850922` seconds.

The AITER closeout exposed an oversized small-model smoke default rather than
a model weight requirement. vLLM interprets `gpu_memory_utilization` as the
fraction of total device memory available to the model executor and KV cache,
so `0.75` on the 112 GiB Strix Halo device requests about 84 GiB even for tiny
correctness smokes. The reduced Qwen3.5 0.8B text smoke now records
`--gpu-memory-utilization 0.25`, and Gemma 4 E2B text/server helpers default
to `0.35`; larger 26B-A4B and Qwen3.6 MoE probes keep their existing explicit
high-reservation settings.

The 2026-05-26 local python-pydantic ABI lane is adopted. The package policy
and rendered scaffold now track Arch `python-pydantic-core 2.46.4-1` as
`python-pydantic-core-gfx1151 2.46.4-1`, while PyPI pydantic-core `2.47.0`
remains a reviewed baseline cursor rather than an adopted source. Source
verification passed with `makepkg --verifysource -f`, source preparation passed
with `makepkg --nobuild --nodeps --force`, focused renderer/checker tests
passed with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest
tests/test_render_recipe_scaffolds.py tests/test_check_package_updates.py -q`,
and `git diff --check` passed. `tools/amerge` build plan `1313f3a8` produced
`python-pydantic-core-gfx1151 2.46.4-1`. The reference host already had
`python-pydantic 2.13.4-1` and `python-pydantic-core-gfx1151 2.46.4-1`
installed, so no new privileged deploy was required. Installed ABI validation
passed with `pydantic 2.13.4`, `pydantic_core 2.46.4`, and a tiny
`BaseModel` coercion smoke printing `sample 42`; affected installed consumer
imports passed for `mistral_common`, `openai_harmony`, `compressed_tensors`,
and `vllm`. The post-policy full freshness check
`tools/check_package_updates.py --refresh --json --fail-on actionable` exited
`0` with effective counts of 16 adopted update candidates, 17 current
families, 2 rejected update candidates, and 10 tracked update candidates. A
focused pydantic-only checker run also exited `0`: Arch
`python-pydantic-core` records `2.46.4-1`, PyPI `pydantic_core` records
`2.47.0`, and the effective pydantic-core status is adopted.

The 2026-05-26 DuckDB/yarl/httptools native-wheel refresh is adopted,
installed, and live-validated. The package policy and rendered scaffolds now
track `python-duckdb-gfx1151 1.5.3-1`,
`python-httptools-gfx1151 0.8.0-1`, and
`python-yarl-gfx1151 1.24.2-1`. The native-wheel renderer now emits
`/usr/bin/python` for generated build and installer calls so package builds do
not inherit agent-local Python wrapper paths, and the httptools system-llhttp
patch is refreshed against the 0.8.0 source context.

Source verification and package builds passed through `tools/amerge build`
plan `4c5a9b4d`, producing all three package artifacts. Deploy/install plan
`103ff5cf` installed the packages on the reference host, and the current
published local repo contains the package archives
`python-duckdb-gfx1151-1.5.3-1-x86_64.pkg.tar.zst`,
`python-httptools-gfx1151-0.8.0-1-x86_64.pkg.tar.zst`, and
`python-yarl-gfx1151-1.24.2-1-x86_64.pkg.tar.zst`, and the sync database has
matching package entries. `pacman -Q` reports the expected installed package
versions. Installed runtime smokes passed for `duckdb 1.5.3` with a tiny
in-memory query, `httptools 0.8.0` with `HttpRequestParser`, and `yarl 1.24.2`
with URL construction. Affected consumer smokes passed for `aiohttp 3.13.5`,
`uvicorn 0.38.0` using `HttpToolsProtocol`, and `vllm 0.21.0`. The affected
live scenario
`vllm.qwen3_5.0_8b.text.basic` passed at
`docs/worklog/inference-runs/20260526T-lane2-duckdb-yarl-httptools-host`.
The native-wheel closeout freshness check `tools/check_package_updates.py
--json --fail-on actionable` exited `0` with effective counts of 19 adopted
update candidates, 17 current families, 2 rejected update candidates, and 7
tracked update candidates.

The 2026-05-26 freshness gate supersedes the coordinator snapshot for the
Lemonade cursor and llama.cpp release. AOCL-LibM, AOCL-Utils,
DuckDB, Httptools, and Yarl are adopted; the active tracked set below captures
the remaining raw non-current families and package-validation gates that still
need future package-lane work. The live llama.cpp result supersedes the
coordinator handoff's earlier
`b9329` observation and the later `b9330` observation. After the AOCL and
llama.cpp candidate dispositions were updated,
`tools/check_package_updates.py --refresh --json --fail-on actionable` exited
`0` at 2026-05-26 02:55:07 EDT with effective counts of 21 adopted update
candidates, 17 current families, 2 rejected update candidates, and 5 tracked
update candidates.

The active package ledger set is four tracked follow-ups plus one blocked
candidate: llama.cpp b9444 source follow-up, ROCm PyTorch release/2.12
`f8efdb3` follow-up, vLLM 0.22.0 follow-up, Transformers 5.9.0 follow-up, and
the AITER 0.1.15-rc0 dependency-closure blocker. Each active entry has its
disposition in `docs/maintainers/update-candidates.toml` and its gate label in
`docs/backlog.md`. Superseded older candidates, including llama.cpp `b9371`,
stable-diffusion.cpp `0e4ee04`, and ROCm PyTorch release/2.12 `ab32a1f`, are
replaced by the current 2026-05-31 observations rather than left as active
tracked work. AutoRound 0.13.0, compressed-tensors 0.16.0, and
stable-diffusion.cpp be65ac7 are adopted in the ledger after deploy/install and
installed smokes.

The 2026-05-26 package refresh adopts the Lemonade fork `13b1af2` lane through
source update, package build, deploy/install, installed smoke, and
live-scenario validation. The llama.cpp b9330 lane is source-updated,
package-built, deployed/installed, installed-smoked, and live-scenario
validated as b9330-2. The closeout refresh check then found upstream llama.cpp
b9334 as the next llama.cpp follow-up rather than folding it into the b9330
build. The 2026-05-27 accepted raw checker observation supersedes that b9334
follow-up with b9352 before b9334 package implementation.

After recording the earlier llama.cpp dispositions,
`tools/check_package_updates.py --refresh --json --fail-on actionable` exited
`0`. The post-AOCL rebase check
`tools/check_package_updates.py --json --fail-on actionable` also exited `0`,
and the stable-diffusion.cpp 1ceb5bd closeout left no unhandled
action-required families in that acted-on sweep. The 2026-05-27 raw checker
observation is accepted as real and reconciled here as documentation and
candidate-ledger state for llama.cpp b9352, stable-diffusion.cpp 92dc726, the
initial ROCm PyTorch release/2.12 980ce60 observation, and Transformers 5.9.0.
The stable-diffusion.cpp 92dc726 package lane has since reached adopted
source/build/install/smoke state as described below. The llama.cpp b9352 and
b9357 lanes are source-updated, package-built, deployed/installed,
installed-smoked, and live-validated. The 2026-05-28 targeted closeout checks
found llama.cpp b9371 and ROCm PyTorch release/2.12 ab32a1f as then-new tracked
source follow-ups, and the full closeout freshness check found
stable-diffusion.cpp 0e4ee04 after the adopted 92dc726 lane. The 2026-05-31
freshness sweep superseded those older llama.cpp, ROCm PyTorch, and
stable-diffusion.cpp observations with b9442/b9444, f8efdb3, and be65ac7;
Transformers 5.9.0 remains tracked. The ROCm PyTorch 26872de closeout updates
package sources and generated metadata to match the deployed stack, and the
post-pkgrel live scenario rerun is complete.

After the b9357 and PyTorch 26872de closeouts were recorded and the new
llama.cpp, ROCm PyTorch, stable-diffusion.cpp, and Transformers follow-ups were
tracked, `tools/check_package_updates.py --json --fail-on actionable` exited
`0` at 2026-05-28 with effective counts of 22 adopted update candidates, 17
current families, 2 rejected update candidates, and 4 tracked update
candidates.
The b9352 source refresh then updated the recorded llama.cpp release cursor to
`b9352`, and the later install/live handback adopted b9352 as a completed
package lane.

The stable-diffusion.cpp 1ceb5bd follow-up is adopted. Source metadata and
rendered scaffolds now track upstream master
`1ceb5bd9df7784bcdf67dd9ed8bf0198b542ebc9` as `r650.g1ceb5bd-1`, with the
local CLIP-G patch refreshed for the current source. Package build plan
`3a354f90` produced the package, the local repo publishes
`stable-diffusion.cpp-vulkan-gfx1151-r650.g1ceb5bd-1-x86_64.pkg.tar.zst`, the
reference host reports `stable-diffusion.cpp-vulkan-gfx1151
r650.g1ceb5bd-1`, and installed `sd-cli-vulkan-gfx1151 --help` plus
`sd-server-vulkan-gfx1151 --help` smokes passed. The recursive upstream git
trees at `caa823a` and `1ceb5bd` keep matching mode-160000 gitlinks for
`ggml`, `examples/server/frontend`, `thirdparty/libwebm`, and
`thirdparty/libwebp`, so the explicit package source pins match the upstream
`1ceb5bd` submodule state. No model-generation validation is claimed for this
closeout.

The stable-diffusion.cpp 92dc726 follow-up is adopted.
Source metadata and rendered scaffolds now track upstream master
`92dc7268fc4ffb0c0cc0bd52dfcefea91326e797` as `r652.g92dc726-1`. Source
review found Microsoft Lens support, GPT-OSS tokenizer and vocabulary additions,
and LoRA directory scans that skip permission-denied entries. The recursive
upstream git tree keeps the same mode-160000 gitlinks for `ggml`,
`examples/server/frontend`, `thirdparty/libwebm`, and `thirdparty/libwebp`, so
the explicit package source pins still match upstream. The CLIP-G patch context
was refreshed so both the prefix-ordering change and Flux `te1` remap apply.
First build plan `43b2ade5` failed on a vector `operator[]` compile error from
the stale remap hunk; after the patch refresh, final build plan `e6783abd`
produced `stable-diffusion.cpp-vulkan-gfx1151-r652.g92dc726-1-x86_64.pkg.tar.zst`.
Deployed/installed: the installed package and the published `strix-halo-gfx1151`
repo both report `stable-diffusion.cpp-vulkan-gfx1151 r652.g92dc726-1`.
Installed-smoked: `sd-cli-vulkan-gfx1151 --help` and
`sd-server-vulkan-gfx1151 --help` exited `0` from the installed wrappers. No
model-generation live scenario is claimed.

The stable-diffusion.cpp 0e4ee04 follow-up was tracked as separate source
drift rather than replacing the deployed 92dc726 closeout target until the
2026-05-31 be65ac7 package lane superseded it. The
`92dc726..0e4ee04` range has four upstream commits: ROCm CI frontend-tooling
preservation, diffusion-model runner parameter simplification,
architecture-specific LLM norm tensor-name resolution, and Flux2 VAE TAE
selection. The active package evidence now lives on the adopted be65ac7 ledger,
which updated the source pin, reviewed submodule pins and CLIP-G patch carry,
built the package, and completed privileged
deploy/install through the normal package lane.

The 2026-05-26 Quark/AWQ/GPTQ/bitsandbytes/xFormers/FBGEMM candidate triage is
also docs-only source audit. The 2026-06-01 `amd-quark` authoring-tool blocker
refresh extends that audit without implementing packages, changing package
policy, updating package sources, building packages, deploy/installing
artifacts, running installed smokes, or claiming new live-scenario validation.
The durable recommendations are tracked in
`docs/maintainers/rocm-inference-reference.md`,
`docs/maintainers/vllm-recipe-coverage.md`, and `docs/backlog.md`: GPTQ is the
highest-priority live-validation lane because the retained Qwen3.5 GPTQ Int4
scenario carries pinned model revision/license metadata in its scenario
provenance, and direct repo-ID execution passes the pinned revision to the qwen
text smoke. The repo rejects the RafaDom Claude-derived GPTQ fixture and now
uses the official `Qwen/Qwen3.5-35B-A3B-GPTQ-Int4` checkpoint with accepted
Apache-2.0 provenance terms. This reconciliation only updates source fixture
metadata and docs: it does not build packages, deploy/install artifacts, run
installed smokes, or claim live vLLM validation. Live validation waits for
stable runtime-base evidence after the PyTorch and Transformers lanes unless
the operator explicitly bypasses that sequence. Quark is split into a pinned
model-artifact vLLM consumer lane and a
separate optional `amd-quark` authoring-tool package lane; Quark artifact
decision work can start after this reconciliation, but live vLLM validation
waits for artifact provenance/terms acceptance plus the same stable
runtime-base boundary unless explicitly bypassed. The `amd-quark` package lane
is blocked and deferred rather than package-ready: PyPI `amd-quark 0.11.2` is
still wheel-only, AMD's direct `amd_quark-0.11.2.zip` download contains that
wheel plus examples and release-side docs rather than packageable source,
public GitHub releases/tags stop at `v0.11.1`, the `release/0.11` branch
reports `quark/version.txt` as `0.11.1`, PyPI metadata excludes Python 3.13+
and declares `numpy<=2.1.3`, AMD's installation guide supports Python 3.10,
3.11, and 3.12 while saying Python 3.13 is not currently supported by Quark's
dependencies, and no concrete local authoring consumer path is selected.
Bitsandbytes, AWQ, xFormers, and FBGEMM remain tracked
source/package candidates with source-provenance, source-build,
installed-smoke, and live-scenario gates before adoption. The 2026-05-31
xFormers follow-up keeps that lane blocked/deferred rather than
implementation-ready: Meta xFormers latest release `v0.0.35` and main
`c04f47b69b53d60a53916fd61ddd32bdb4a6b927` advertise experimental ROCm 7.1
wheels and carry CK submodule `50fad035248b154cdfa4505cf5de7465ce146149` with
generic `gfx1151` target references, but no top-level Meta xFormers build or
test lane advertises `gfx1151`, Meta ROCm wheel CI still targets `gfx90a
gfx942`, and public PyPI carries only a generic Linux wheel plus sdist for
`0.0.35`. The ROCm fork remains unreleased at `develop`
`6b467648906fd0317c61e6ad1bc27a2ed14df17e`; its top-level build path accepts
`gfx11`/`gfx12` architecture strings and its recursive submodules contain
`gfx1151` scout references, but its wheel/build workflows still target `gfx90a
gfx942` and do not publish a `gfx1151` package lane. Repo-owned
package/scenario surfaces have no current xFormers consumer. Reopen package
planning only after a named consumer and explicit package-level `gfx1151`
source-build proof exist, then require pinned source and submodules,
source/submodule trust review, HIP extension build, linkage/private-path
inspection, `python -m xformers.info`, and direct fp16/bf16 attention
correctness smokes before any consumer scenario.

The 2026-06-01 FBGEMM package-boundary review keeps the current wave as a
deferred package candidate rather than an implementation lane. The selected
boundary is a standalone source-built `fbgemm_gpu` package that registers
`torch.ops.fbgemm`; it is not part of the PyTorch package and is not a current
`python-vllm-rocm-gfx1151` runtime dependency. Upstream FBGEMM v1.7.0 remains
the latest reviewed release and advertises ROCm 7.0/7.1 support, but the
visible ROCm CI/build automation targets `gfx942`/`gfx950`, and an inspected
FP8 rowwise grouped GEMM path rejects other architecture names. Current upstream
vLLM main at `8b8546da1c3ba65097357523bc24199e36eddf65` lists `fbgemm_fp8` for
ROCm and has an FBGEMM NVFP4 kernel class, but the local package/scenario
surface still has no pinned `gfx1151` consumer for `fbgemm_gpu`: vLLM's ROCm
NVFP4 auto-selection remains emulation-only, and the FBGEMM NVFP4 path is a
forced override. Transformers main at `39603d0e5cdb6f00e8d473d7fcbb01032d709181`
exposes a possible `FbgemmFp8Config` consumer and imports
`fbgemm_gpu.experimental.gen_ai` when the package is available, but this repo
does not yet own a pinned local model or scenario that proves `gfx1151` value
over TorchAO, compressed-tensors, AITER, FlashAttention, Quark, GPTQ, AWQ, or
bitsandbytes coverage. No package source was changed, no package was built, no
deploy/install occurred, no installed smoke was run, and no live scenario is
claimed for this review. The exact reopen criteria live in
`docs/maintainers/rocm-inference-reference.md`; no
`docs/maintainers/update-candidates.toml` record is created because FBGEMM is
not an active freshness-policy family.

The 2026-05-27 bitsandbytes research lane is a docs-only refinement of that
candidate. It records upstream `bitsandbytes` tag `0.49.2` at
`f0e6ca31b32c4744a9cee4e31610b25796cbf778` as the future package source pin,
with PyPI and PyTorch-index binary wheels explicitly disallowed as package
sources. `docs/maintainers/bitsandbytes-package-research.md` now owns the
ROCm/HIP `gfx1151` build facts, source-test surfaces, installed-smoke set,
Transformers and vLLM consumer gates, and implementation blockers. This lane
does not add package policy, package files, source updates, package builds,
deploy/install work, installed smokes, or live-scenario validation.
Implementation still waits for stable runtime-base evidence and the
Transformers follow-up barrier unless a separate coordinator-approved
implementation lane explicitly bypasses that sequence.

The earlier 2026-05-24 recovery-branch freshness gate tracked AITER `0.1.14`
stable, llama.cpp `b9305`, stable-diffusion.cpp
`a397e03488cc27e1a42da646b82dfce9f50741c0`, and the local
python-pydantic-core ABI lane. AITER `0.1.14` is now adopted and live-validated,
the pydantic-core ABI lane is adopted, and the llama.cpp and
stable-diffusion.cpp entries are superseded by the current tracked lanes above.

The 2026-05-21 freshness gate ran
`tools/check_package_updates.py --json --fail-on actionable` after the
Lemonade patch-stack cleanup. The sweep completed without query failures and
found eight non-current families requiring disposition: AOCL-Utils 5.3.0,
DuckDB 1.5.3, Lemonade 10.6.0 baselines, llama.cpp b9279, ROCm PyTorch
release/2.12 branch movement, stable-diffusion.cpp master movement,
Transformers 5.9.0, and Yarl 1.24.2. The remaining active work from that sweep
is captured in the current tracked set above, together with the accepted
2026-05-27 raw observations; DuckDB 1.5.3, Lemonade 10.6.0, and Yarl 1.24.2
are adopted, and the older llama.cpp and stable-diffusion.cpp candidates are
superseded.

The 2026-05-18 freshness follow-up bundle is adopted, installed, and
live-validated. The installed reference host reports
`python-numpy-gfx1151 2.4.6-1`, `python-aotriton-gfx1151 0.12b-1`,
`llama.cpp-hip-gfx1151 b9222-1`, `llama.cpp-vulkan-gfx1151 b9222-1`,
`stable-diffusion.cpp-vulkan-gfx1151 r629.gcaa823a-1`,
`lemonade-server 10.5.0-2`, `python-pytorch-opt-rocm-gfx1151 2.12.0-1`,
`python-torchvision-rocm-gfx1151 0.27.0-1`, and
`python-vllm-rocm-gfx1151 0.21.0-3` from `pacman -Q`.

Source verification passed with `makepkg --verifysource -f` for NumPy,
AOTriton, both llama.cpp backends, stable-diffusion.cpp, Lemonade, PyTorch,
TorchVision, and the vLLM compatibility rebuild. Package build gates produced
the adopted packages above; vLLM was rebuilt at pkgrel 3 after the installed
PyTorch 2.12 lane exposed an ABI mismatch in the older vLLM native extensions.
The Lemonade package was rebuilt and installed at pkgrel 2 so the refreshed
system-managed llama.cpp backend metadata is visible to package managers.
Deploy/install passed after the operator installed the generated packages.

Installed smokes passed for NumPy import, PyTorch import and CPU tensor to
NumPy conversion, TorchVision import and CPU NMS registration, AOTriton
installed payload presence, stable-diffusion.cpp Vulkan wrapper startup, and
ROCm GPU tensor execution on the Radeon 8060S Graphics device. The escalated
installed-stack smoke imports `vllm`, `vllm._C`, `vllm._rocm_C`,
`vllm._moe_C`, AITER JIT core, TorchAO, and Torch-MIGraphX against
`torch 2.12.0` / HIP `7.13.26176`; it also runs a CUDA tensor on the Radeon
8060S. The llama.cpp and Lemonade smoke scenarios passed at
`docs/worklog/inference-runs/20260519T064212` with six passed and zero failed:
`lemonade.cli.help`, `lemonade.server.help`,
`lemonade.pooling.zembed-1-q4-k-m.embeddings`,
`lemonade.pooling.bge-reranker-v2-m3.rerank`, `llama.cpp.hip.help`, and
`llama.cpp.vulkan.help`. `lemond.service` was stopped and reset after that
validation. The affected vLLM live scenario
`vllm.qwen3_5.0_8b.text.basic` passed at
`docs/worklog/inference-runs/20260519T065832` in `221.359789` seconds.

The Python 3.14.5 coordinated rebuild lane is validated and installed.
`python-gfx1151` now tracks CPython `3.14.5`, with Arch `python 3.14.5-1` as
the integration baseline and source checksum
`7e32597b99e5d9a39abed35de4693fa169df3e5850d4c334337ffd6a19a36db6`.
`makepkg --verifysource` and `makepkg --nobuild --nodeps --force` passed for
`packages/python-gfx1151`, and `tools/amerge` plan `a13c7d1d` built
`python-gfx1151 3.14.5-1`. Deploy plan `fb5bf9c8` published and installed the
package; the reference host reports `python-gfx1151 3.14.5-1` from `pacman -Q`.

Installed Python validation passed on 2026-05-18. `python -V` reports
`Python 3.14.5`, and the installed interpreter imports `ssl`, `sqlite3`,
`lzma`, `ctypes`, `decimal`, and `sysconfig` with SOABI
`cpython-314-x86_64-linux-gnu`. Installed runtime imports passed for
`torch 2.11.0`, ROCm HIP `7.12.60610`, `vllm 0.21.0`, AITER, and
Transformers `5.8.1`; `vllm --version` reports `0.21.0`.
Host ROCm visibility reports `gfx1151`. The focused downstream live scenarios
`vllm.torchao.tiny.generate` and `vllm.qwen3_5.0_8b.text.basic` passed at
`docs/worklog/inference-runs/20260518T053712` in `37.711251` and `135.212036`
seconds with `HF_HUB_CACHE=<testing HF hub cache root>`.

TheRock 7.13 stable is validated and installed. Upstream ROCm/TheRock
published the non-prerelease `therock-7.13` release on 2026-05-15 at
`6d2136cd12be28c6251eb38c700e980c8c2f8cf6`. A 7.13 staged root was built from
the `release/therock-7.13` lane and passed the recipe ROCm validation checks
for `hipcc`, `rocminfo`, `amd-smi`, device bitcode, `libamdhip64.so`,
`librocblas.so`, and `libMIOpen.so`. The generated `therock-gfx1151` package
renders as `7.13.0-2` from that staged root; the pkgrel 2 package includes the
MIGraphX runtime payload and preloads `sqlite3` from `migraphx.pth` before
adding `/opt/rocm/lib` to Python's import path.

Package build, repo-local publish, deploy/install, and installed validation
passed on 2026-05-18. The reference host reports `migraphx-gfx1151 7.13.0-2`,
`rocm-core-gfx1151 7.13.0-2`,
`python-pytorch-opt-rocm-gfx1151 2.11.0-14`, and
`python-torch-migraphx-gfx1151 1.2-5` from `pacman -Q`.
`pacman -Ql migraphx-gfx1151` shows `migraphx-driver`,
`migraphx.cpython-314-x86_64-linux-gnu.so`, and the `libmigraphx*` shared
libraries. A direct import-order smoke for `migraphx` followed by
`torch_migraphx` passes, covering the standalone MIGraphX import order that
previously exposed the sqlite import hazard. PyTorch reports HIP `7.13.26176`,
sees the Radeon 8060S Graphics device, and downstream installed imports pass
for TorchVision, vLLM, AITER, TorchAO, and Torch-MIGraphX.
`tools/torch_migraphx_smoke.py --mode pt2e-quantizer-import` passes, and the
bounded `dynamo-resnet-tiny` and `pt2e-resnet-tiny` compiled probes both pass
on the Radeon 8060S with max absolute difference `0.00000001`.

Watchfiles 1.2.0 is adopted and installed as
`python-watchfiles-gfx1151 1.2.0-1`. Upstream watchfiles 1.2.0 drops Python 3.9
support, adds Python 3.15 classifiers, raises the Rust MSRV to 1.83, and
updates PyO3 to 0.28.3 while keeping the runtime dependency on AnyIO. Arch
`python-watchfiles` remains at `1.1.1-3`, so no Arch baseline carry is adopted
for this slice. `makepkg --verifysource` and
`makepkg --nobuild --nodeps --force` passed for
`packages/python-watchfiles-gfx1151`, `tools/amerge` plan `2973e241` built the
package, and deploy/install plan `a2428587` completed. `pacman -Q
python-watchfiles-gfx1151` reports `python-watchfiles-gfx1151 1.2.0-1`; the
installed import smoke confirms `watchfiles.__version__ == "1.2.0"`, `Change`
enum access, `_rust_notify` import, and callable `watch` and `awatch`.

The source-lane contract cleanup is validated and installed. AITER now uses the
prerelease-enabled GitHub release lane at `v0.1.14-rc0`, packaged as
`python-amd-aiter-gfx1151 0.1.14rc0-1`, and Lemonade now tracks the fork
default branch at `3a1a0dff2d5fe24f4369f91e76b8587b5c703e78`, aligned with
upstream stable `10.5.0`. The reference host reports
`python-vllm-rocm-gfx1151 0.21.0-2`,
`python-triton-gfx1151 3.0.0+git0ec280cf-1`,
`python-amd-aiter-gfx1151 0.1.14rc0-1`,
`lemonade-server 10.5.0-1`, `lemonade-app 10.5.0-1`,
`lemonade 10.5.0-1`, `llama.cpp-hip-gfx1151 b9165-1`, and
`llama.cpp-vulkan-gfx1151 b9165-1` from `pacman -Q`.

Lemonade source verification, package source preparation, package build,
local-repo publish, deploy/install, and installed scenario validation passed on
2026-05-18. `lemonade.cli.help`, `lemonade.server.help`,
`lemonade.pooling.zembed-1-q4-k-m.embeddings`, and
`lemonade.pooling.bge-reranker-v2-m3.rerank` all passed at
`docs/worklog/inference-runs/20260518T033840`; the pooling scenarios took
`25.950544` and `7.009954` seconds. The installed `lemond.service` was stopped
and reset to `inactive` after Lemonade validation so GPU memory was available
for vLLM validation.

AITER and affected vLLM host validation also passed on 2026-05-18. `rocminfo`
reported `gfx1151`, the installed AITER package imported `aiter.jit.core`, and
`vllm --version` reported `0.21.0`. The promoted
`vllm.gemma4.26b-a4b.text.basic` and
`vllm.gemma4.26b-a4b.server.basic` scenarios passed at
`docs/worklog/inference-runs/20260518T034216` in `140.099304` and
`309.783789` seconds with `HF_HUB_CACHE=<testing HF hub cache root>`. The logs
selected `ROCM_AITER_UNIFIED_ATTN` and exercised the Triton JIT monitor guard
for ROCm Triton runtimes without `triton.knobs`.

The 2026-05-15 freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` and found four
families requiring disposition: vLLM 0.21.0, AITER main
`7cfe51983cd9dd55c0355e34fb614e7c0de44e6e`, llama.cpp `b9165`, and
stable-diffusion.cpp master
`0b8296915c4094090cff6bd2e09a5e98288c3c7d`. Source metadata is updated for
`python-vllm-rocm-gfx1151 0.21.0-1`,
`python-amd-aiter-gfx1151 0.1.14rc1.dev27+g7cfe51983-1`,
`llama.cpp-hip-gfx1151 b9165-1`, `llama.cpp-vulkan-gfx1151 b9165-1`, and
`stable-diffusion.cpp-vulkan-gfx1151 r604.g0b82969-1`. The vLLM ROCm patch
carry was refreshed against 0.21.0, and compressed-tensors package metadata was
rerendered so its vLLM note describes the current lane instead of the previous
0.20.2 lane.

Source verification passed with `makepkg --verifysource` for all five affected
package roots. Package source preparation passed with
`makepkg --nobuild --nodeps --force` for the same roots; AITER and
stable-diffusion.cpp patch application succeeded with offsets/fuzz and should
be reviewed again on the next upstream movement. The focused vLLM test set
`pytest tests packages/python-vllm-rocm-gfx1151/tests -q` passed with
`398 passed, 5 skipped`, and a follow-up freshness check reported no
action-required families.

Package-build gates passed on 2026-05-15. `tools/amerge` plan
`20260515T110326-5baea7f4` produced `llama.cpp-hip-gfx1151 b9165-1`,
`llama.cpp-vulkan-gfx1151 b9165-1`,
`python-amd-aiter-gfx1151 0.1.14rc1.dev27+g7cfe51983-1`, and
`python-vllm-rocm-gfx1151 0.21.0-1` before failing at
stable-diffusion.cpp because upstream's server frontend `pnpm install` tried
to create tool/cache state under the user home. The stable-diffusion.cpp
generated package template now routes `XDG_DATA_HOME`, `PNPM_HOME`,
`XDG_CONFIG_HOME`, `npm_config_cache`, and `npm_config_store_dir` into
`$srcdir`, declares `pnpm` as a build dependency, and rerenders the package.
Follow-up `tools/amerge` plan `20260515T111330-b6923556` then produced
`stable-diffusion.cpp-vulkan-gfx1151 r604.g0b82969-1`.
PR review follow-up tightened the vLLM CLI `--version` fast path to top-level
invocations only, kept the ROCm amdsmi fallback warning one-shot, restored the
`torchao_utils.py` metadata-only version helper in the local carry, and
consolidated the stable-diffusion.cpp update note. The follow-up vLLM rebuild
passed through `tools/amerge` plan `20260515T113643-78c2c9ff` and produced
`python-vllm-rocm-gfx1151 0.21.0-1`.

Deploy/install and installed-smoke gates passed on 2026-05-17. The reference
host reports `python-vllm-rocm-gfx1151 0.21.0-1`,
`python-amd-aiter-gfx1151 0.1.14rc1.dev27+g7cfe51983-1`,
`llama.cpp-hip-gfx1151 b9165-1`, `llama.cpp-vulkan-gfx1151 b9165-1`, and
`stable-diffusion.cpp-vulkan-gfx1151 r604.g0b82969-1` from `pacman -Q`.
Installed smokes passed for `vllm --version`, `vllm` Python import, AITER
Python import, both llama.cpp backend CLI version checks, the stable-diffusion
Vulkan CLI wrapper, and the tracked `llama.cpp` smoke-tag scenarios
with `python tools/run_inference_scenarios.py --engine llama.cpp --tag smoke`.
The affected vLLM live-scenario gate is now closed by the pkgrel 2 follow-up
recorded below.

The first affected vLLM live-scenario attempt on 2026-05-17 found two
follow-up blockers. The default scenario memory reservation could not fit
beside an already-running host inference service, and a constrained
`Qwen/Qwen3.5-0.8B` probe then reached engine initialization before failing in
vLLM's Triton JIT monitor because the installed ROCm Triton runtime does not
export `triton.knobs`. `python-vllm-rocm-gfx1151 0.21.0-2` now carries a
package-local guard that disables the JIT monitor hook when `triton.knobs` is
unavailable, and also fixes the existing ROCm amdsmi fallback hunk so it
actually avoids `warning_once` during platform import. Package-local tests
passed with `pytest packages/python-vllm-rocm-gfx1151/tests -q`
(`76 passed`), source preparation passed with
`makepkg -C --nobuild --nodeps --force`, and `tools/amerge build
python-vllm-rocm-gfx1151 -y` produced
`python-vllm-rocm-gfx1151-0.21.0-2-x86_64.pkg.tar.zst`. The agent could not
deploy/install pkgrel 2 directly because sudo was unavailable in the sandbox.
The package was then installed by the operator and verified from the agent:
`pacman -Q` reports `python-vllm-rocm-gfx1151 0.21.0-2`,
`python-triton-gfx1151 3.0.0+git0ec280cf-1`, and
`python-amd-aiter-gfx1151 0.1.14rc1.dev27+g7cfe51983-1`; `vllm --version`
and the vLLM Python import both report `0.21.0`. The constrained
`Qwen/Qwen3.5-0.8B` smoke with `--gpu-memory-utilization 0.25` passed,
logged the intended `triton.knobs` fallback, and generated `Ready.`. The
promoted affected live scenarios
`vllm.gemma4.e2b.server.basic` and `vllm.qwen3_5.0_8b.text.basic` initially
remained open under the default scenario settings because another active GPU
process held about 76 GiB of VRAM, leaving 35.73 GiB free while the scenarios
requested 84.0 GiB at `gpu_memory_utilization=0.75`. After the host freed
enough VRAM, the promoted default live-scenario rerun passed at
`docs/worklog/inference-runs/20260517T232711`: `vllm.gemma4.e2b.server.basic`
passed in `141.647271` seconds and `vllm.qwen3_5.0_8b.text.basic` passed in
`42.133449` seconds.

The 2026-05-14 freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` and found six
families requiring disposition. Source updates are adopted for llama.cpp
`b9145`, AITER main `d50194cae28f2e22f4dfff19a86577fe2fcbca27`, and
Transformers 5.8.1. Package-build gates passed for
`llama.cpp-hip-gfx1151 b9145-1`, `llama.cpp-vulkan-gfx1151 b9145-1`,
`python-amd-aiter-gfx1151 0.1.13.post1.dev268+gd50194cae-1`, and
`python-transformers-gfx1151 5.8.1-1`. Deploy/install passed for the same
four packages after the build. Installed smokes passed for package versions,
llama.cpp HIP/Vulkan CLI version checks, AITER JIT-core import, Transformers
import, and Gemma 4 model surface import. The escalated HIP CLI smoke saw one
ROCm device: `Radeon 8060S Graphics, gfx1151`.

The llama.cpp scenario runner passed both installed backend help scenarios at
`docs/worklog/inference-runs/20260514T075418`. The affected Gemma 4 vLLM live
scenario `vllm.gemma4.e2b.server.basic` passed in `56.936829` seconds at
`docs/worklog/inference-runs/20260514T075502` before the AITER inclusion and
again in `50.550297` seconds at `docs/worklog/inference-runs/20260514T081531`
after installing the AITER main snapshot, both with
`HF_HUB_CACHE=<testing HF hub cache root>`. The Transformers and AITER packages
now run their build and install commands through `/usr/bin/python` so package
bytecode generation stays out of agent-local Python wrappers and private
pycache roots.

The Open WebUI STT CTranslate2 lane has source, package-build, deploy/install,
installed-smoke, and Open WebUI consumer proof. `tools/amerge build
ctranslate2-gfx1151` produced `ctranslate2-gfx1151 4.7.2-1` and
`python-ctranslate2-gfx1151 4.7.2-1` on 2026-05-24. Both split packages are
published to the local repo and installed from it, and the package metadata
depends on Arch's `openmp` package for `libomp.so`. `amerge` treats
recipe-declared split outputs as outputs of the root target so
`tools/amerge deploy ctranslate2-gfx1151` selects both split packages.
Installed module smoke passed with CTranslate2 4.7.2 reporting one ROCm device
and CUDA/HIP compute types including `float16`, `bfloat16`, `float32`, and int8
variants; `faster_whisper` imports against the installed CTranslate2 module.
The Open WebUI STT smoke passed through Open WebUI's `transcribe` path with
`USE_CUDA_DOCKER=true`, `DEVICE_TYPE=cuda`, and
`Systran/faster-whisper-tiny.en` producing non-empty English transcript text.
The focused CTranslate2 freshness check is current for OpenNMT 4.7.2, AUR
`ctranslate2 4.7.1-1`, and the tracked ROCm fork `amd_dev` commit.

ROCm PyTorch release/2.11 at
`96bfee122869125d32aa4ec9acc8c3597059188b` is rejected for this sweep because
the reviewed range does not overlap the current gfx1151 package carry, and
TorchVision 0.27.0 is rejected until this repo opens a coordinated PyTorch
2.12 lane.

The testing Hugging Face cache keep-set now prefers fixtures with clear
provenance that preserve each validation purpose. The Qwen3.6 base and NVFP4
models stay as the sparse MoE lane, the Qwen3.6 EAGLE3 and DFlash draft models
replace the older Llama/Qwen3.8B speculative fixtures, and
`surogate/Qwen3.5-0.8B-FP8` replaces the larger Qwen3.6 FP8 MoE cache artifact
as the retained FP8 safetensors probe. `google/gemma-4-E2B-it` and
`google/gemma-4-26B-A4B-it` cover the retained Gemma 4 dense/PLE and sparse MoE
lanes. `Qwen/Qwen3.5-35B-A3B-GPTQ-Int4` is the retained GPTQ Int4 safetensors
target, replacing the rejected RafaDom Claude-derived fixture. The vLLM pooling
and Transformers ZeroEntropy scenarios now share `zeroentropy/zembed-1` and
`zeroentropy/zerank-2`; the Lemonade GGUF pooling fixtures remain separate
because they exercise registered GGUF model paths.

## Rebuild Revalidation Boundary

Runtime and inference findings recorded before the 2026-04-20 self-hosted
rebuild confidence boundary were treated as historical evidence until they
were reproduced against the rebuilt stack. The accepted results now live in
this current-state file, package-local READMEs, `docs/patches.md`, and tracked
scenario definitions. No separate rebuild quarantine worklist remains active.

The full native package rebuild and install completed on 2026-04-20 through
`tools/amerge` plan `20260420T045008-685264b1`, with 75 completed steps and no
remaining failed steps. Build/deploy closeout for the native stack is complete;
post-rebuild revalidation closeout is recorded in the active maintainer docs.
Follow-up official vLLM recipe coverage lives in
`docs/maintainers/vllm-recipe-coverage.md`.

The 2026-04-28 vLLM-through-Transformers update bundle closed on 2026-04-29.
Source updates adopted vLLM 0.20.0, llama.cpp b8966, ROCm PyTorch release/2.11
at `9413e9b96bcbeb8af1aa0280a3a9bc7dd048857e`, AITER
`d679e288120cf407d1d0daa82bab4ad961ed0bb6`, Lemonade 10.3.0, and
Transformers 5.7.0. Package-build gates completed through `tools/amerge` plans
`de448c8b`, `fced6697`, `c69043a4`, `8dc41dff`, `fce08c62`, `40140c58`, and
`65abd2c0`, including downstream rebuilds required by the PyTorch runtime
contract. Deploy/install gates completed through plans `43f29ed6`, `667dce89`,
`b596de39`, and `b51fb79a`.

The installed closeout versions are:

- `python-pytorch-opt-rocm-gfx1151 2.11.0-10`
- `python-amd-aiter-gfx1151 0.1.12.post2.dev146+gd679e2881-1`
- `python-flash-attn-rocm-gfx1151 2.8.4-11`
- `python-torchao-rocm-gfx1151 0.17.0-3`
- `python-torch-migraphx-gfx1151 1.2-5`
- `python-torchvision-rocm-gfx1151 0.26.0-6`
- `python-vllm-rocm-gfx1151 0.20.0-1`
- `python-transformers-gfx1151 5.7.0-1`
- `lemonade-server 10.3.0-1`, `lemonade-app 10.3.0-1`,
  `lemonade 10.3.0-1`
- `llama.cpp-hip-gfx1151 b8966-1` and
  `llama.cpp-vulkan-gfx1151 b8966-1`

Installed smoke passed for PyTorch import/HIP extension metadata, a GPU tensor
allocation on `Radeon 8060S Graphics`, FlashAttention ROCm kernel execution,
AITER JIT-core import, TorchAO PT2E import, Torch-MIGraphX import, vLLM import
and `vllm --version`, Transformers Gemma 4 import, Lemonade CLI version checks,
`lemond --version`, and llama.cpp HIP/Vulkan CLI version checks. The
Lemonade service rename is adopted on the host: `lemond.service` is installed
and `lemonade-server.service` is absent. TorchVision required the final
`0.26.0-6` rebuild because `0.26.0-5` built with `BUILD_CUDA_SOURCES = False`;
the installed `0.26.0-6` GPU `torchvision.ops.nms` smoke returned `[0]`.

Live scenario gates passed on the reference host with `HF_HOME=<host HF cache root>`:

- `vllm.qwen3_5.0_8b.text.basic` passed in `96.814519` seconds at
  `docs/worklog/inference-runs/20260429T213133`.
- `vllm.torchao.tiny.generate` passed in `26.908198` seconds at
  `docs/worklog/inference-runs/20260429T213324`, including `copy_probe_ok`,
  `quantization=torchao`, and `generation_ok`.
- `vllm.gemma4.e2b.server.basic` passed in `64.8452` seconds at
  `docs/worklog/inference-runs/20260429T213402`; the server selected
  `ROCM_AITER_UNIFIED_ATTN`.

The 2026-04-30 23:02 EDT freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` and found four
non-current families requiring disposition: AITER main
`a0f25393903f5412b0fb997d5b825a0aeb257466`, llama.cpp `b8992`, PyPI
`mistral-common 1.11.1`, and ROCm PyTorch release/2.11 at
`443606eb94430d90554ab4c21202494576afedce`. The reviewed values are recorded
in `policies/package-freshness.toml` so the mechanical freshness gate is
current, but the candidates remain active tracked update lanes in
`docs/maintainers/update-candidates.toml` and `docs/backlog.md`.

The reviewed llama.cpp range from `b8966` to `b8992` is runtime-facing for both
packaged backends: it includes common sampling/speculative/reasoning-budget
changes, server/Web UI updates, a ggml 0.10.1 sync, Vulkan tensor helpers,
mmap `ftello`/`fseeko` handling, hf-cache null-user handling, and a cpp-httplib
vendor refresh. AITER main from `d679e288` to `a0f2539` includes cache and JIT
changes, mHC small-M work, fused all-reduce/RMSNorm memory ordering, GemmTuner
SplitK guard changes, MXFP4 and preshuffled cache/indexer fixes, and tuning
coverage. ROCm PyTorch release/2.11 from `345ca6f` to `443606e` is a small but
relevant RDNA Inductor reduction-mask SIGSEGV fix. `mistral-common 1.11.1`
keeps the required Gemma 4 `ReasoningEffort` surface and changes OpenAI
conversion and tool/user-message validation behavior.

The active refresh PR repins all four source lanes together. Source updated:
llama.cpp `b8992`, ROCm PyTorch release/2.11 at
`443606eb94430d90554ab4c21202494576afedce`, AITER
`a0f25393903f5412b0fb997d5b825a0aeb257466`, and
`mistral-common 1.11.1`. Package-build gates completed through `tools/amerge`
plan `20260430T232524-81972211` on 2026-05-01 for the first refresh build set:

- `lemonade-server 10.3.0-1`
- `llama.cpp-hip-gfx1151 b8992-1`
- `llama.cpp-vulkan-gfx1151 b8992-1`
- `python-mistral-common-gfx1151 1.11.1-1`
- `python-pytorch-opt-rocm-gfx1151 2.11.0-10`
- `python-amd-aiter-gfx1151 0.1.12.post2.dev162+ga0f253939-1`
- `python-flash-attn-rocm-gfx1151 2.8.4-11`
- `python-torchao-rocm-gfx1151 0.17.0-3`
- `python-torch-migraphx-gfx1151 1.2-5`
- `python-torchvision-rocm-gfx1151 0.26.0-6`
- `python-vllm-rocm-gfx1151 0.20.0-1`

PR review closeout then produced the final package-release identifiers for the
two packages whose contents changed without a `pkgver` change. Package built:
`tools/amerge` plan `20260501T020334-f610661d` produced
`lemonade-server 10.3.0-2` and
`python-pytorch-opt-rocm-gfx1151 2.11.0-11` on 2026-05-01.

The first attempt found a Lemonade server build-environment defect: upstream npm
tried to write to the host user npm cache, which is read-only inside the
package build sandbox. The generated Lemonade server PKGBUILD now sets
`npm_config_cache="$srcdir/.npm-cache"` and disables the npm update notifier so
package builds use writable source-local state. The PyTorch package source prep
now uses shallow recursive submodule fetches while still initializing upstream's
full vendored submodule set. The vLLM retry fixed a malformed carried patch
hunk length in `0016-rocm-refresh-local-carry-for-vllm-0.20.0.patch`; the patch
then applied cleanly and the package built.

The refresh deployed and installed on the reference host on 2026-05-01 before
the pkgrel-only rebuild. Deployed/installed versions from that host pass are:

- `lemonade-server 10.3.0-1`
- `llama.cpp-hip-gfx1151 b8992-1`
- `llama.cpp-vulkan-gfx1151 b8992-1`
- `python-mistral-common-gfx1151 1.11.1-1`
- `python-pytorch-opt-rocm-gfx1151 2.11.0-10`
- `python-amd-aiter-gfx1151 0.1.12.post2.dev162+ga0f253939-1`
- `python-flash-attn-rocm-gfx1151 2.8.4-11`
- `python-torchao-rocm-gfx1151 0.17.0-3`
- `python-torch-migraphx-gfx1151 1.2-5`
- `python-torchvision-rocm-gfx1151 0.26.0-6`
- `python-vllm-rocm-gfx1151 0.20.0-1`

Publish/install for `lemonade-server 10.3.0-2` and
`python-pytorch-opt-rocm-gfx1151 2.11.0-11` did not run in the agent session
because `sudo -v` requires a TTY/password; deploy those rebuilt artifacts before
treating the host install as upgraded to the final package release identifiers.

Installed-smoke state from the deployed host pass: ROCm device discovery
through `rocminfo`, PyTorch HIP tensor allocation on `Radeon 8060S Graphics`,
FlashAttention import, AITER JIT-core import from the user JIT cache, TorchAO
import, Torch-MIGraphX import, TorchVision GPU `torchvision.ops.nms`, vLLM
import and `vllm --version`, `mistral-common` `ReasoningEffort`, Lemonade
backend metadata and `lemond --version`, and llama.cpp HIP/Vulkan CLI version
checks passed. The sandboxed process could not open `/dev/kfd`, so GPU smokes
were run outside the sandbox.

Live-scenario validated state from the deployed host pass: gates passed with
`HF_HOME=<host HF cache root>` in
`docs/worklog/inference-runs/20260501T014711`:

- `lemonade.cli.help` passed in `0.00373` seconds.
- `lemonade.server.help` passed in `0.00287` seconds.
- `llama.cpp.hip.help` passed in `0.106586` seconds.
- `llama.cpp.vulkan.help` passed in `0.027732` seconds.
- `vllm.gemma4.e2b.server.basic` passed in `90.855906` seconds.
- `vllm.torchao.tiny.generate` passed in `25.601376` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `42.41261` seconds.

The 2026-05-03 freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` and found three
new non-current families requiring disposition: vLLM 0.20.1, llama.cpp b9010,
and AITER main `51f3d2b6968360fba7772208025e5c07756121ba`. The active refresh
branch adopted those source updates together. Source updated: vLLM 0.20.1,
llama.cpp b9010 at `d05fe1d7dadbf8943c8f1903fcf65b935ddab839`, and AITER main
at `51f3d2b6968360fba7772208025e5c07756121ba`.

Package-build gates completed on 2026-05-03 through `tools/amerge` plan
`20260503T045139-18169e0b` for:

- `llama.cpp-hip-gfx1151 b9010-1`
- `llama.cpp-vulkan-gfx1151 b9010-1`
- `python-amd-aiter-gfx1151 0.1.12.post2.dev171+g51f3d2b69-1`
- `python-vllm-rocm-gfx1151 0.20.1-1`

The refresh deployed and installed on the reference host on 2026-05-03.
Deployed/installed versions from that host pass are:

- `llama.cpp-hip-gfx1151 b9010-1`
- `llama.cpp-vulkan-gfx1151 b9010-1`
- `python-amd-aiter-gfx1151 0.1.12.post2.dev171+g51f3d2b69-1`
- `python-vllm-rocm-gfx1151 0.20.1-1`

Installed-smoke state from the deployed host pass: vLLM import and
`vllm --version` reported `0.20.1`; AITER imported `aiter.jit.core` and loaded
its user-cache JIT module; `llama-cli-hip-gfx1151 --version` reported
`version: 293 (8d6f9a9)` and detected `Radeon 8060S Graphics, gfx1151`; and
`llama-cli-vulkan-gfx1151 --version` reported `version: 293 (8d6f9a9)`.

Live-scenario validated state from the deployed host pass: gates passed with
`HF_HOME=<host HF cache root>` in
`docs/worklog/inference-runs/20260503T050922`:

- `llama.cpp.hip.help` passed in `0.116214` seconds.
- `llama.cpp.vulkan.help` passed in `0.028032` seconds.
- `vllm.gemma4.e2b.server.basic` passed in `62.907788` seconds.
- `vllm.torchao.tiny.generate` passed in `25.884653` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `39.579941` seconds.

The 2026-05-01 policy-change freshness sweep ran
`tools/check_package_updates.py --refresh --json --fail-on actionable` after
adding the core Blackcat wheel-stack package policy. The sweep found three
new non-current families and one policy-shape issue. llama.cpp `b8994` was
reviewed and rejected because the `b8992..b8994` range is WebGPU-only and does
not overlap the local HIP/Vulkan/Lemonade lanes. PyPI `tokenizers 0.23.1` was
reviewed and blocked because local `python-transformers-gfx1151 5.7.0`
requires `tokenizers<=0.23.0,>=0.22.0`. At that point, the pydantic-core
freshness policy recorded PyPI `2.46.3` as a reviewed baseline while the
package followed the Arch-compatible `2.41.5` source; the pydantic-core lane is
now superseded by the 2026-05-26 adoption recorded above. The AITER main
candidate reviewed during that sweep was superseded by the later 2026-05-03
AITER adoption recorded above.

The 2026-05-03 Blackcat rebase freshness sweep ran
`tools/check_package_updates.py --refresh --json --fail-on actionable` after
rebasing the wheel-stack branch over the May 3 source refresh. It found three
new actionable items and dispositioned them in
`docs/maintainers/update-candidates.toml`: AITER main
`d2454ad18a0d7c7795162ab0f550e8a0397840bd` was rejected as gfx1201-only,
llama.cpp `b9012` was rejected as GGUF-conversion-only, and
`llmcompressor 0.10.0.2` was rejected because its published dependency metadata
excludes the local PyTorch 2.11, Transformers 5.7.0, compressed-tensors
0.15.0.1, and tracked newer tooling package lane.

The 2026-05-07 freshness sweep ran
`tools/check_package_updates.py --json --fail-on actionable` and found new
action-required source or baseline drift. Source metadata is prepared for one
refresh bundle: AITER main
`086cd0aef432233e604891224b4a39645b2e24c2`, llama.cpp `b9050`,
stable-diffusion.cpp `r596.g90e87bc`, Transformers 5.8.0,
mistral-common 1.11.2, cryptography 48.0.0, orjson 3.11.9, accelerate 1.13.0,
and auto-round 0.12.3. Package-build gates passed for this bundle, but these
candidates remain tracked rather than adopted until deploy/install,
installed-smoke, and affected scenario gates are complete. Python 3.14.5 and
pydantic-core 2.46.4 were reviewed as baseline drift and kept as separate
tracked lanes at that time because Python required a coordinated interpreter
rebuild and pydantic-core had to stay aligned with the installed
`python-pydantic` ABI. The pydantic-core lane is now adopted in the 2026-05-26
ABI closeout above.

The `tools/amerge` build plan `20260507T045259-7a242b1c` completed on
2026-05-07 after the obsolete `python-orjson-gfx1151` `cold_path` patch was
removed because upstream orjson 3.11.9 no longer emits or gates that build.rs
configuration. It produced these artifacts:

- `lemonade-server 10.3.0-2`, rebuilt so the system-managed llama.cpp backend
  metadata advertises b9050.
- `llama.cpp-hip-gfx1151 b9050-1` and `llama.cpp-vulkan-gfx1151 b9050-1`.
- `python-amd-aiter-gfx1151 0.1.12.post2.dev200+g086cd0aef-1`.
- `python-transformers-gfx1151 5.8.0-1`.
- `python-mistral-common-gfx1151 1.11.2-1`.
- `python-cryptography-gfx1151 48.0.0-1`.
- `python-orjson-gfx1151 3.11.9-1`.
- `python-accelerate-gfx1151 1.13.0-1`.
- `python-auto-round-gfx1151 0.12.3-1`.
- `stable-diffusion.cpp-vulkan-gfx1151 r596.g90e87bc-1`.

Package-local built-image tests passed with
`pytest -p no:cacheprovider packages/lemonade-server/tests
packages/python-mistral-common-gfx1151/tests
packages/python-transformers-gfx1151/tests packages/python-amd-aiter-gfx1151/tests
packages/llama.cpp-hip-gfx1151/tests packages/llama.cpp-vulkan-gfx1151/tests -q`.
After deploy/install, `pacman -Q` reported the expected package versions for
all built artifacts. Installed smokes passed for direct Python imports
(`accelerate 1.13.0`, `auto_round 0.12.3`, `transformers 5.8.0`,
`mistral_common 1.11.2`, `cryptography 48.0.0`, `orjson 3.11.9`, and AITER),
Transformers `gemma4` model-surface import, Mistral `ReasoningEffort`,
llmcompressor's AutoRound modifier import plus skip-weight initialization, host
ROCm `gfx1151` visibility, AITER JIT-core import, `vllm --version`, and the
repo-owned llama.cpp/Lemonade installed scenarios. The Lemonade server was
active and the Lemonade pooling smokes passed against the installed service.
`llama-cli-hip-gfx1151 --version` saw the Radeon 8060S `gfx1151` device,
`llama-cli-vulkan-gfx1151 --version` passed, and both
`sd-cli-vulkan-gfx1151 --help` and `sd-server-vulkan-gfx1151 --help` exposed
the installed stable-diffusion.cpp `90e87bc` wrapper surfaces.

On 2026-05-10, the remaining promoted Gemma 4 vLLM scenarios passed with
`HF_HUB_CACHE=<testing HF hub cache root>` and model binding
`google/gemma-4-26B-A4B-it=<runtime cache or model path>`.
The first run exposed that the scenario catalog was not enabling AITER even
though it asserted the AITER attention backend; the catalog now sets
`VLLM_ROCM_USE_AITER=1` and `VLLM_ROCM_USE_AITER_MOE=0` for the promoted 26B
A4B text and server lanes. The passing run
`docs/worklog/inference-runs/20260510T182509` selected
`ROCM_AITER_UNIFIED_ATTN`, used the TRITON unquantized MoE backend, returned
`These are exactly five words.` for the offline text smoke, and returned
`Deep blue waves crash endlessly.` through the OpenAI-compatible server smoke.
With that live-scenario evidence, the AITER 086cd0a, Transformers 5.8.0, and
mistral-common 1.11.2 candidates are adopted.

The closeout freshness checker also found AITER main
`3a5261496c591b4fd7cf280d35d20dee713098fd`. That delta only adds gfx950 FP8
FMHA ASM objects and related dispatch plumbing, so it was rejected as not
overlapping the gfx1151 package source, patch carry, or current validation
lanes.

The 2026-05-10 closeout freshness checker then found new follow-up lanes after
the adopted refresh bundle: AITER 0.1.13, Lemonade 10.4.0, llama.cpp b9101,
ROCm PyTorch release/2.11 at
`5223630054ce5ecd7b774d0ea31f2a1b472fb9b3`, Blackcat ai-notes at
`3f15f9f1318491c9ee03782d8b2ebd41391de118`, Torch-MIGraphX at
`b94b985586a051fbee19aefe8c934bb7c1a9df0a`, and vLLM 0.20.2. The active
follow-up refresh updated source metadata for those lanes and built packages
through `tools/amerge` plan `20260510T185935-9cefeddf` on 2026-05-10:

- `lemonade-server 10.4.0-1`
- `lemonade-app 10.4.0-1`
- `lemonade 10.4.0-1`
- `llama.cpp-hip-gfx1151 b9101-1`
- `llama.cpp-vulkan-gfx1151 b9101-1`
- `python-pytorch-opt-rocm-gfx1151 2.11.0-12`
- `python-amd-aiter-gfx1151 0.1.13-1`
- `python-torch-migraphx-gfx1151 1.2-5`
- `python-vllm-rocm-gfx1151 0.20.2-1`

The refreshed vLLM patch carry applies against vLLM 0.20.2, and the Lemonade
system-managed llama.cpp backend patch is refreshed against Lemonade 10.4.0.
Deploy/install completed on the reference host through `tools/amerge` plans
`20260510T201114-f3f30a0d`, `20260511T081325-ff707e38`, and
`20260511T082929-52430ccd`. The first deployed PyTorch package was rejected by
installed smoke because it was CPU-only; the rendered PyTorch package now
scrubs exported shell-function environment variables through raw `env` names
before HIP discovery and fails packaging if `torch/lib/libtorch_hip.so` is
missing. The corrected `python-pytorch-opt-rocm-gfx1151 2.11.0-12` package
contains `usr/lib/python3.14/site-packages/torch/lib/libtorch_hip.so`.
Installed smokes then passed for PyTorch HIP build state, GPU tensor allocation
on `Radeon 8060S Graphics`, AITER JIT-core import, Torch-MIGraphX import, vLLM
import and `vllm --version`, llama.cpp HIP/Vulkan CLI version checks, and
Lemonade CLI/server version checks.

Because vLLM builds against the installed Torch package, the corrected vLLM
artifact was rebuilt after the PyTorch deploy through `tools/amerge` plan
`20260511T081446-f56bde47`; it produced
`python-vllm-rocm-gfx1151 0.20.2-1` with HIP shared modules and was then
deployed through plan `20260511T082929-52430ccd`.

Affected live-scenario validation passed on 2026-05-11 with
`HF_HUB_CACHE=<testing HF hub cache root>` in
`docs/worklog/inference-runs/20260511T083036`:

- `lemonade.cli.help` passed in `0.003982` seconds.
- `lemonade.server.help` passed in `0.003307` seconds.
- `llama.cpp.hip.help` passed in `0.121132` seconds.
- `llama.cpp.vulkan.help` passed in `0.026589` seconds.
- `torch-migraphx.pt2e.quantizer-import` passed in `6.164528` seconds.
- `torch-migraphx.resnet-tiny.dynamo` passed in `5.310158` seconds.
- `torch-migraphx.resnet-tiny.pt2e` passed in `7.033428` seconds.
- `vllm.gemma4.26b-a4b.text.basic` passed in `169.637231` seconds.
- `vllm.gemma4.26b-a4b.server.basic` passed in `272.941582` seconds.
- `vllm.torchao.tiny.generate` passed in `27.746998` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `63.970664` seconds.

With source update, package build, deploy/install, installed-smoke, and
affected live-scenario gates complete, the 2026-05-10 follow-up refresh
candidates are adopted in `docs/maintainers/update-candidates.toml`.

The same Blackcat wheel-stack branch now has package-build evidence for the
new core stack. `tools/amerge build python-pydantic-core-gfx1151
python-tokenizers-gfx1151 python-safetensors-gfx1151 python-pyyaml-gfx1151
python-psutil-gfx1151 python-pillow-gfx1151` initially failed when Rust-wheel
builds tried to write Cargo registry state under the read-only home tree; the
shared Rust-wheel renderer now sets `CARGO_HOME="$srcdir/.cargo"`, and the
resumed amerge plan built all six core packages. Direct sanitized `makepkg
-Csf --noconfirm --nodeps` builds also passed for
`python-transformers-gfx1151 5.7.0-2`,
`python-mistral-common-gfx1151 1.11.1-2`, and
`python-vllm-rocm-gfx1151 0.20.0-2`, with vLLM reaching and completing the HIP
extension compile before the branch was rebased over the 2026-05-03 vLLM
0.20.1 source update. That pre-rebase vLLM evidence was refreshed by the
2026-05-03 pkgrel-3 package-build/deploy pass recorded below.
`makepkg --printsrcinfo` passed for the metadata-only
`python-pytorch-opt-rocm-gfx1151`, `python-torchvision-rocm-gfx1151`, and
`python-aotriton-gfx1151` dependency rewires. The built artifacts were added
to `repo/x86_64`. Noninteractive `tools/amerge publish ... -y` could not
satisfy sudo in the Codex session (`sudo: a terminal is required to read the
password`; `sudo: a password is required`), so the operator completed the
privileged deploy path. After deploy, `pacman -Q` reported
`python-pydantic-core-gfx1151 2.41.5-1`,
`python-tokenizers-gfx1151 0.22.2-1`,
`python-safetensors-gfx1151 0.7.0-1`, `python-pyyaml-gfx1151 6.0.3-1`,
`python-psutil-gfx1151 7.2.2-1`, `python-pillow-gfx1151 12.2.0-1`,
`python-transformers-gfx1151 5.7.0-2`,
`python-mistral-common-gfx1151 1.11.1-2`, and
`python-vllm-rocm-gfx1151 0.20.0-2`. Installed import smokes passed through
`python3.14` for pydantic-core plus a tiny pydantic model validation,
tokenizers construction, safetensors NumPy save/load, PyYAML parsing, psutil
CPU count, Pillow image creation, Transformers import, mistral-common import,
and vLLM import.

Live scenario validation for the deployed Blackcat core wheel stack passed on
the reference host with `HF_HOME=<host HF cache root>` at
`docs/worklog/inference-runs/20260501T044643`:

- `vllm.gemma4.e2b.server.basic` passed in `77.890539` seconds.
- `vllm.torchao.tiny.generate` passed in `24.207448` seconds, including
  `copy_probe_ok`, `quantization=torchao`, and `generation_ok`.
- `vllm.qwen3_5.0_8b.text.basic` passed in `40.949359` seconds, including
  `llm_init_ok`, `generation_ok`, and `basic_ok`.

After the 2026-05-03 rebase, `tools/amerge build
python-vllm-rocm-gfx1151` plan `7aa7bdca` built
`python-vllm-rocm-gfx1151 0.20.1-3`, and `tools/amerge deploy
python-vllm-rocm-gfx1151` plan `1641d98b` installed it on the host. `pacman -Q
python-vllm-rocm-gfx1151` reports `0.20.1-3`, `vllm --version` reports
`0.20.1`, and installed vLLM smokes pass for `vllm`, `vllm._C`,
`vllm._rocm_C`, `vllm._moe_C`, and the `compressed-tensors` quantization
registry through `CompressedTensorsConfig`. The unsandboxed HIP probe sees
`Radeon 8060S Graphics`, `gfx1151`, and a successful CUDA tensor allocation.

Post-rebase live scenario validation for the deployed Blackcat wheel stack
passed outside the sandbox with `HF_HOME=<host HF cache root>` at
`docs/worklog/inference-runs/20260503T182553`:

- `vllm.gemma4.e2b.server.basic` passed in `87.278597` seconds.
- `vllm.torchao.tiny.generate` passed in `26.173949` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `42.512453` seconds.

The same Blackcat wheel-stack branch now has package policy and rendered
scaffolds for the service/runtime slice: `python-watchfiles-gfx1151`,
`python-uvloop-gfx1151`, `python-httptools-gfx1151`,
`python-msgspec-gfx1151`, `python-aiohttp-gfx1151`,
`python-multidict-gfx1151`, `python-yarl-gfx1151`, and
`python-frozenlist-gfx1151`. Focused scaffold tests passed with
`pytest -p no:cacheprovider tests/test_blackcat_core_wheel_stack.py
tests/test_render_recipe_scaffolds.py -q` on 2026-05-01. `tools/amerge build
python-watchfiles-gfx1151 python-uvloop-gfx1151
python-httptools-gfx1151 python-msgspec-gfx1151
python-multidict-gfx1151` built:

- `python-watchfiles-gfx1151 1.1.1-1`
- `python-uvloop-gfx1151 0.22.1-1`
- `python-httptools-gfx1151 0.7.1-1`
- `python-msgspec-gfx1151 0.21.1-1`
- `python-multidict-gfx1151 6.7.1-1`
- `python-frozenlist-gfx1151 1.8.0-1`
- `python-yarl-gfx1151 1.23.0-1`
- `python-aiohttp-gfx1151 3.13.5-1`

The first `tools/amerge build` pass also completed
`python-frozenlist-gfx1151`; `python-yarl-gfx1151` then required a direct
`makepkg -Csf --noconfirm --nodeps` build because its runtime dependency on
the newly built local `python-multidict-gfx1151` cannot be satisfied until the
final deploy transaction. `python-aiohttp-gfx1151` similarly required a direct
`makepkg -Csf --noconfirm --nodeps` build because its runtime dependency
closure points at the newly built local frozenlist, multidict, and yarl
packages. The direct yarl and aiohttp rebuilds used
`PYTHONPYCACHEPREFIX=/tmp` so fakeroot bytecode generation stayed out of the
read-only home cache. `tools/amerge deploy` plan
`20260501T060525-b09d8041` published and installed the eight service/runtime
packages. After deploy, `pacman -Q` reported:

- `python-watchfiles-gfx1151 1.1.1-1`
- `python-uvloop-gfx1151 0.22.1-1`
- `python-httptools-gfx1151 0.7.1-1`
- `python-msgspec-gfx1151 0.21.1-1`
- `python-frozenlist-gfx1151 1.8.0-1`
- `python-multidict-gfx1151 6.7.1-1`
- `python-yarl-gfx1151 1.23.0-1`
- `python-aiohttp-gfx1151 3.13.5-1`

Installed import smokes passed through `python3.14` for watchfiles import,
uvloop event-loop construction, httptools import, msgspec JSON encode/decode,
FrozenList construction, MultiDict lookup, yarl URL parsing, and aiohttp
ClientSession construction. The first in-sandbox live-scenario pass failed
because ROCm could not initialize the host GPU inside that sandbox (`RuntimeError:
No CUDA GPUs are available`), while an escalated GPU probe immediately after
reported `Radeon 8060S Graphics`, `gfx1151`, and a successful CUDA tensor
allocation.

Live scenario validation for the deployed service/runtime wheel stack passed
outside the sandbox with `HF_HOME=<host HF cache root>` at
`docs/worklog/inference-runs/20260501T061516`:

- `vllm.gemma4.e2b.server.basic` passed in `74.079649` seconds.
- `vllm.torchao.tiny.generate` passed in `23.673258` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `39.119978` seconds.

The pkgrel-3 vLLM dependency metadata rewire now has package-build evidence.
`makepkg -Csf --noconfirm` with `PYTHONPYCACHEPREFIX=/tmp` built
`python-vllm-rocm-gfx1151-0.20.0-3-x86_64.pkg.tar.zst` on 2026-05-01 after
refreshing the vLLM ROCm carry to materialize no-op hipify `.hip` byproducts
and use ROCm bfloat aliases in `csrc/cuda_vec_utils.cuh`. After deploy,
`pacman -Q python-vllm-rocm-gfx1151` reported `0.20.0-3`; `vllm --version`
reported `0.20.0`; and Python import smoke passed for `vllm`, `vllm._C`,
`vllm._rocm_C`, and `vllm._moe_C`.

Post-deploy live scenario validation for `python-vllm-rocm-gfx1151 0.20.0-3`
passed outside the sandbox with `HF_HOME=<host HF cache root>` at
`docs/worklog/inference-runs/20260501T064519`:

- `vllm.gemma4.e2b.server.basic` passed in `74.780242` seconds.
- `vllm.torchao.tiny.generate` passed in `25.175177` seconds.
- `vllm.qwen3_5.0_8b.text.basic` passed in `38.174217` seconds.

The Blackcat Qwen3-VL quantization/tooling lane now has package policy and
rendered scaffolds for `python-compressed-tensors-gfx1151 0.15.0.1`.
Focused scaffold tests passed with `pytest -p no:cacheprovider
tests/test_blackcat_core_wheel_stack.py tests/test_render_recipe_scaffolds.py
-q` on 2026-05-01. The first package build exposed the PyPI sdist's stale
exact `setuptools_scm==8.2.0` build dependency pin; the package now uses the
renderer's `--skip-dependency-check` path and the Arch `python-setuptools-scm`
package. `tools/amerge build python-compressed-tensors-gfx1151` then built
`python-compressed-tensors-gfx1151 0.15.0.1-1` on 2026-05-01. After deploy,
`pacman -Q python-compressed-tensors-gfx1151` reported `0.15.0.1-1`.
Installed smoke passed through `python3.14` for direct `compressed_tensors`
import, `QuantizationConfig`, `CompressionFormat`, and vLLM's
`compressed-tensors` quantization registry plus `CompressedTensorsConfig`
import path.

The Blackcat Qwen3-VL quantization/tooling lane now also has package policy
and rendered scaffolds for `python-accelerate-gfx1151 1.12.0`,
`python-auto-round-gfx1151 0.10.2`, and
`python-llmcompressor-gfx1151 0.10.0.1`. The llmcompressor package builds with
upstream's dev dependency lane, package-local metadata patches, and
compatibility patches for the current Transformers and compressed-tensors APIs
so the installed package accepts the local PyTorch 2.11, Transformers 5.7.0,
and compressed-tensors 0.15.0.1 stack. Its package metadata patches out the
NVIDIA-only `nvidia-ml-py` runtime dependency; the runtime code still imports
`pynvml` lazily only for NVIDIA metric logging, while AMD metric logging uses
`amdsmi`.

Focused scaffold tests passed with `pytest -p no:cacheprovider
tests/test_blackcat_core_wheel_stack.py tests/test_render_recipe_scaffolds.py
-q` on 2026-05-01. The initial 2026-05-01 tooling deploy installed
`python-accelerate-gfx1151 1.12.0-1`, `python-auto-round-gfx1151 0.10.2-1`,
`python-nvidia-ml-py-gfx1151 13.590.48-1`, and
`python-llmcompressor-gfx1151 0.10.0.1-4`. That historical smoke included
`pynvml` only because the temporary NVML shim was still part of the package
closure; the current llmcompressor gate is the rebuilt `0.10.0.1-5` smoke
recorded below, without a `pynvml` import requirement.

The 2026-05-04 NVML-shim cleanup removes `python-nvidia-ml-py-gfx1151` from
the package roster and rebuilds `python-llmcompressor-gfx1151 0.10.0.1-5` with
wheel metadata that no longer requires `nvidia-ml-py`. Package-build evidence
passed with `tools/amerge build -y python-llmcompressor-gfx1151`. Deploy/install
then installed `python-llmcompressor-gfx1151 0.10.0.1-5` from the local repo,
and installed smoke confirmed the `nvidia-ml-py` runtime dependency is absent
from the `python-llmcompressor-gfx1151` wheel metadata while `llmcompressor`,
`AutoRoundModifier`, and `skip_weights_initialize` import from the installed
Python lane. The retired `python-nvidia-ml-py-gfx1151`
package remains explicitly installed on the host with no reverse pacman
dependencies, so host removal is a separate cleanup step rather than an
llmcompressor dependency gate.

The Blackcat stable-diffusion.cpp Vulkan engine lane now has package policy
and rendered scaffolds for `stable-diffusion.cpp-vulkan-gfx1151
r593.g3d6064b`. The package follows leejet/stable-diffusion.cpp master at
`3d6064b37ef4607917f8acf2ca8c8906d5087413`, builds the Vulkan backend with
recursive ggml, WebP, WebM, and server frontend submodules, and carries
Blackcat's SDXL CLIP-G prefix mapping patch as a package-local source patch.
The installed payload is runtime-only under
`/opt/stable-diffusion.cpp-vulkan-gfx1151`, with
`sd-cli-vulkan-gfx1151` and `sd-server-vulkan-gfx1151` wrappers under
`/usr/bin`.

Focused scaffold tests passed with `pytest -p no:cacheprovider
tests/test_blackcat_core_wheel_stack.py tests/test_render_recipe_scaffolds.py
tests/test_check_package_updates.py -q` on 2026-05-01. The first build exposed
a malformed package-local patch hunk, which was corrected and verified with
`patch --dry-run -Np1`; the next build reached the upstream server frontend
but could not populate the pnpm store under the sandboxed read-only home tree.
The escalated build completed, then the package was tightened to drop the
installed static library, header, and CMake development payload so the final
package no longer emitted `$srcdir` packaging warnings. `tools/amerge build`
plan `00a27879` built the final package on 2026-05-01. `tools/amerge deploy`
plan `8eb4805d` published and installed it on the host.

After deploy, `pacman -Q` reported
`stable-diffusion.cpp-vulkan-gfx1151 r593.g3d6064b-1`,
`aocl-libm-gfx1151 5.2.2-1`, and `vulkan-icd-loader 1.4.341.0-1.1`.
Installed wrapper smokes passed: `sd-cli-vulkan-gfx1151 -h` and
`sd-server-vulkan-gfx1151 -h` both printed
`stable-diffusion.cpp version master-593-3d6064b+, commit 3d6064b`, showed
usage text from `/opt/stable-diffusion.cpp-vulkan-gfx1151/bin/...`, and
exited `0`. `pacman -Ql stable-diffusion.cpp-vulkan-gfx1151` confirmed the
installed payload contains only `/opt` runtime metadata and binaries,
`/usr/bin` wrappers, and the license.

The 2026-05-01 policy-coverage freshness sweep after adding the Blackcat
service/runtime and tooling package directories first found missing freshness
policy coverage for those new package directories. `policies/package-freshness.toml`
now covers `python-watchfiles-gfx1151`, `python-uvloop-gfx1151`,
`python-httptools-gfx1151`, `python-msgspec-gfx1151`,
`python-aiohttp-gfx1151`, `python-multidict-gfx1151`,
`python-yarl-gfx1151`, `python-frozenlist-gfx1151`,
`python-compressed-tensors-gfx1151`, `python-accelerate-gfx1151`,
`python-auto-round-gfx1151`, and
`python-llmcompressor-gfx1151`. The refreshed sweep then found two
actionable PyPI updates in the new tooling families: `accelerate 1.13.0`
and `auto-round 0.12.3`. They are tracked in
`docs/maintainers/update-candidates.toml` as separate package update lanes
because they require source review, rebuild, deploy/install, and installed
smoke validation before adoption.

## ROCm inference reference boundary

`docs/maintainers/rocm-inference-reference.md` records ROCm examples,
MIGraphX, Torch-MIGraphX, FlashAttention, profiling, quantization, and vLLM
optimization references retrieved on 2026-04-22.

This does not change validated host behavior. Treat new package and scenario
ideas from that reference as planned or advisory until source audit, package
work, and local gfx1151 validation update this file or the recipe coverage
ledger.

The `migraphx-gfx1151` split now exposes a real MIGraphX payload on the
reference host. On 2026-04-22, `pacman -Q migraphx-gfx1151` reported
`7.13.0pre-5`, and `import migraphx` loaded
`/opt/rocm/lib/migraphx.cpython-314-x86_64-linux-gnu.so` with MIGraphX
package version `2.16.0.dev+479da6b`. The staged TheRock path that produced
that package builds AMDMIGraphX for `gfx1151`, patches current upstream's
no-rocMLIR build gaps, and renders real MIGraphX binaries, shared libraries,
private headers, Python extension payloads, and `migraphx.pth`.

The `python-torch-migraphx-gfx1151` package policy now exists for the audited
ROCm/torch_migraphx `master` commit
`6b2cd2237e83b675ae671650d08343dfbb0be5f3`, which reports package version
`1.2` while PyPI and the only upstream tag remain at `1.1`. The local package
binds builds to the ROCm compiler lane, carries a PT2E import patch for the
PyTorch 2.11 and TorchAO layout, keeps Dynamo registration lazy on base import,
and preloads PyTorch AOTAutograd before MIGraphX native modules so
named-backend registration avoids the local import-order segfault. `tools/amerge build
python-torchao-rocm-gfx1151 python-torch-migraphx-gfx1151` produced
`python-torchao-rocm-gfx1151 0.17.0-2` and
`python-torch-migraphx-gfx1151 1.2-2` package artifacts on 2026-04-22. The
reference host then installed `python-torchao-rocm-gfx1151 0.17.0-2` and
`python-torch-migraphx-gfx1151 1.2-2`; installed-system imports for TorchAO
PT2E, Torch-MIGraphX, and MIGraphX resolve from package-owned paths, and a
host-device FX smoke lowered a tiny `x + 1` module to a MIGraphX-backed
`SplitModule` on the Radeon 8060S with matching PyTorch output. A follow-up
`python-torch-migraphx-gfx1151 1.2-3` adds the AOTAutograd preload patch; the
installed package imports `torch_migraphx.dynamo`, imports `sqlite3` after
Torch-MIGraphX, and passes the same tiny module through
`torch.compile(..., backend="migraphx")` on the reference host.

`python-torch-migraphx-gfx1151 1.2-4` extends the PT2E compatibility patch to
Torch-MIGraphX's `MGXQuantizer`, quantizer utility imports, and TorchAO
observer wrappers. After deploy on 2026-04-22, `pacman -Q
python-torch-migraphx-gfx1151` reports `1.2-4`. The installed scenario run
`docs/worklog/inference-runs/20260422T145151` passed
`torch-migraphx.pt2e.quantizer-import`, `torch-migraphx.resnet-tiny.dynamo`,
and `torch-migraphx.resnet-tiny.pt2e` on the Radeon 8060S with matching
PyTorch output. The Dynamo ResNet-style smoke reported baseline
`0.3008 ms`, compiled `0.1725 ms`, speedup `1.7440`, max absolute difference
`0.00000001`, and peak memory `33739776` bytes. The PT2E ResNet-style smoke
reported baseline `0.4356 ms`, compiled `0.2323 ms`, speedup `1.8750`, max
absolute difference `0.00000001`, and peak memory `33802752` bytes.

Keep Composable Kernel and rocMLIR integration disabled unless explicitly
requested, because the current staged root is intentionally self-consistent
with the installed split packages before those optional integration gates are
promoted.

The preflight freshness sweep for the FlashAttention package experiment was
triaged on 2026-04-22. No existing package source was repinned during that
triage: AITER main through `5162472c87d0cb18b1a9fc0ee85949881073593c` added
gfx942/gfx950 tuning, logging, MHA test coverage changes, and GLM-shaped A8W8
configs, with no change to the gfx1151 OPUS FP8, RDNA header, JIT, or AITER
MoE patch touchpoints; ROCm PyTorch release/2.11 through
`50bfde7c08dc92b69b71d2b76d3b2d3709cf28f6` added ROCm Inductor GEMM,
pointwise, and reduction config coverage without overlapping the local Python
3.14 wheel flow, HIPGraph stub, NumPy target define, MAGMA version encoding,
gfx1151 CK enablement, or BLAS/provider carry; llama.cpp `b8884` at
`750579ff14198fe964ab7fc5565b1d77600deab4` was a sampler-parameter
front-end refactor in common/CLI/server code, not a HIP/Vulkan backend change;
and Transformers `5.6.0` was reviewed as a broader Gemma/model/rotary-kernel
release that belongs to the Transformers/Gemma closure lane, not the direct
FlashAttention build/import gate. The new
`python-flash-attn-rocm-gfx1151` freshness family records ROCm
FlashAttention `main_perf` at `3f94643fb41bcedded28c85185a8e11d42ef1592`.
The reviewed values are recorded in `policies/package-freshness.toml`; the
later llama.cpp b8892 sweep below supersedes this as the current freshness
boundary.

The next freshness sweep found llama.cpp upstream `b8892`. The
`llama.cpp-hip-gfx1151` and `llama.cpp-vulkan-gfx1151` package definitions now
track `b8892` at commit `0d0764dfd257c0ae862525c05778207f87b99b1c`, and
`policies/package-freshness.toml` records `b8892` as the reviewed release. The
`b8884..b8892` review found HunyuanVL model-loading and mtmd updates, server
transcription and tool-call handling changes, WebGPU/SYCL code changes, and
speculative example checkpointing. No HIP- or Vulkan-specific build-system
change was found, but the server/tool source delta is relevant to the packaged
runtime. The 2026-04-22 20:41 EDT refreshed freshness sweep then reported all
24 families current. Treat package freshness as satisfied until that completed
sweep is older than 24 hours or invalidated by package policy, package
directory, checker-logic, or relevant source-metadata changes.

The 2026-04-23 21:51 EDT refreshed freshness sweep found actionable updates in
five lanes and updated `policies/package-freshness.toml` with the reviewed
heads. llama.cpp `b8911` at commit
`5d2b52d80d9f375a6e81d07e212d047d8ee4f76e` was adopted for both HIP and
Vulkan packages because the `b8892..b8911` range flips HIP graphs on by
default, includes shared server/API fixes, fixes CVE-2026-21869 negative
`n_discard` handling, and updates ModelOpt mixed-precision GGUF conversion.
The same sweep reviewed but did not repin AITER main through
`8432ff3b6e356bc0f8c664a686334e3be7e736ec`, ROCm PyTorch `release/2.11`
through `0320cc5b2fbba866c7ac1aa5deb8c14dd9a37b95`, Transformers `5.6.2`,
and Blackcat Informatics `upstream/ai-notes` main through
`c4dbe5046f45550c2e0bfd8fc49101a992c08076`. Those reviewed ranges either do
not overlap current local patch/runtime touchpoints or remain gated behind a
separate package/scenario validation lane. Treat package freshness as
satisfied until this sweep is older than 24 hours or invalidated by package
policy, package directory, checker-logic, or relevant source-metadata changes.
`tools/amerge build llama.cpp-hip-gfx1151 llama.cpp-vulkan-gfx1151
lemonade-server` plan `a9437361` completed and produced
`llama.cpp-hip-gfx1151-b8911-1-x86_64.pkg.tar.zst`,
`llama.cpp-vulkan-gfx1151-b8911-1-x86_64.pkg.tar.zst`, and
`lemonade-server-10.2.0-5-x86_64.pkg.tar.zst`. Host deploy then completed:
`tools/amerge deploy llama.cpp-hip-gfx1151 llama.cpp-vulkan-gfx1151
lemonade-server` plan `db292c1d` installed those artifacts. `pacman -Q`
reports `llama.cpp-hip-gfx1151 b8911-1`,
`llama.cpp-vulkan-gfx1151 b8911-1`, and `lemonade-server 10.2.0-5`.

On 2026-04-24, the repo adopted the reviewed Blackcat Informatics
`upstream/ai-notes` recipe input at
`c4dbe5046f45550c2e0bfd8fc49101a992c08076` and onboarded
`python-duckdb-gfx1151` from the new native-wheel recipe note. The package is
rendered from `policies/recipe-packages.toml` with Arch `extra/python-duckdb`
as the authoritative reference and CachyOS `python-duckdb` as advisory, and
`policies/package-freshness.toml` tracks DuckDB against PyPI `1.5.2` and Arch
`python-duckdb 1.5.2-1`. `makepkg --verifysource` and
`makepkg --printsrcinfo` pass for the new package. The first
`tools/amerge run python-duckdb-gfx1151` attempt stopped before compilation
because the host was missing the transient makedepend
`python-scikit-build-core`; after that dependency was installed, the next
attempt reached DuckDB's no-isolation build dependency check and exposed that
Arch's `cmake` and `pybind11` packages do not satisfy DuckDB's PyPI metadata
names `cmake` and `pybind11[global]`. The package now sets
`skip_dependency_check = true`, keeps the actual Arch makedepends explicit,
and `tools/amerge build python-duckdb-gfx1151` plan `b9882393` produced
`python-duckdb-gfx1151-1.5.2-1-x86_64.pkg.tar.zst`. A staged package-tree
smoke imported `duckdb 1.5.2` and returned `[(42,)]` for `select 21 * 2`.
The first deploy attempt could not validate sudo noninteractively, but after
host install `pacman -Q` reports `python-duckdb-gfx1151 1.5.2-1` with
`python-gfx1151 3.14.4-1`. The installed-system smoke imported `duckdb 1.5.2`
from `/usr/lib/python3.14/site-packages/duckdb/__init__.py` and returned
`[(42,)]` for `select 21 * 2`.

The same policy-invalidated freshness recheck reviewed llama.cpp `b8913` at
commit `e5f070a1dca19baf3ae983273846b9a8c7c4231f`. The `b8911..b8913` range
only touches WebGPU RMS-fuse aliasing and a CLI cleanup for redundant local
sampling variables, so the local HIP/Vulkan packages remain pinned to the
already built and deployed `b8911` source while `policies/package-freshness.toml`
records `b8913` as the reviewed release head.

The same recheck also reviewed AITER main through
`ed2db5ef0f6444b735f018c0f4688058c1bfeb26`. The
`8432ff3b6e356bc0f8c664a686334e3be7e736ec..ed2db5ef0f6444b735f018c0f4688058c1bfeb26`
range contains two CI-only changes plus a Gluon paged-attention decode
sliding-window MTP fix. Keep that recorded as a reviewed candidate head for
future speculative/MTP validation, but the packaged AITER source remains pinned
to the current host-validated commit because this range does not address the
gfx1151 OPUS FP8 `mfma_adaptor` gap or replace the package's local JIT/RDNA
patch carry.

During main-branch closeout on 2026-04-24, the live freshness gate found
llama.cpp `b8914` and AITER main
`f1f5e0674d7381c565b4ea33c25d7d584cae85c7`. llama.cpp `b8913..b8914` is the
Hexagon-only `SOLVE_TRI` op addition, and AITER
`ed2db5ef0f6444b735f018c0f4688058c1bfeb26..f1f5e0674d7381c565b4ea33c25d7d584cae85c7`
only changes CI workflow files. `policies/package-freshness.toml` records both
as reviewed without repinning package sources.

The 2026-04-24 22:06 EDT upstream-refresh pass adopted the reviewed Blackcat
Informatics `upstream/ai-notes` recipe input at
`a188f9e5821b851870a81fd428508f19d26565ef`, which integrates gfx1151 build
hardening from the Dillflix fork. The rendered recipe package scaffolds now
record recipe revision `a188f9e` and the 37-step upstream pipeline. The
upstream manifest also removes its blanket vLLM Triton sampler bypass and adds
PyTorch/ROCm hardening notes; local package policy still keeps the repo-owned
vLLM sampler patch until the tracked gfx1151 large-vocabulary sampler failure
is revalidated.

The same refresh reviewed and recorded without repinning package sources:
cryptography PyPI `47.0.0` while Arch `python-cryptography` remains
`46.0.7-1`; llama.cpp `b8925` at
`0adede866ddb2e31992b3792eaea31d18ed89acf` plus AUR
`llama.cpp-hip b8925-1`; ROCm PyTorch `release/2.11` at
`3aaa914af1e6fb268b242bfb871e614fbdb6c1bc`; and AITER `main` at
`033d8b9dbc635d30aa63906245c045f24f8cf796` with release tag
`0.1.12.post2`. PyTorch's reviewed delta is a Windows MIOpen CTC-loss fix.
The AITER range adds Qwen3.5/GDN, large-KV batch-prefill, top-k-per-row, and
fused-MoE work that belongs behind a tracked Qwen/GDN or fused-MoE validation
lane before repinning. The llama.cpp range includes parser structured-output
fixes, server SWA-full and cache-idle-slots cleanup, Jinja warning fixes,
WebGPU FlashAttention work, Metal device logging, and Hexagon/Snapdragon
updates; keep it reviewed until a runtime rebuild lane is opened. A post-update
forced checker run reported no actionable package statuses and 22 current
families, but the AUR provider still failed with SSL EOF for
`python-sentencepiece`, `python-torchvision-rocm`, and `python-vllm`. Treat the
freshness gate as blocked on those provider retries rather than an untriaged
package update.

A 2026-04-24 23:15 EDT retry narrowed the blocker to AUR provider
availability, not package drift or checker parsing. The forced narrow checker
run for `sentencepiece`, `torchvision`, and `vllm` reported `torchvision` and
`vllm` current once, but still failed the `python-sentencepiece` AUR baseline
with `SSL: UNEXPECTED_EOF_WHILE_READING`. A follow-up `vllm`-only run then
timed out on the `python-vllm` AUR baseline. Direct `curl` requests to
`aur.archlinux.org` and AUR RPC endpoints reproduced the TLS EOF while Arch
package search, PyPI, and GitHub requests succeeded. GitHub currently lists
`v0.20.0` for vLLM as a prerelease, so the checker's stable-release result of
`0.19.1` remains expected. Treat the freshness gate as still blocked on an AUR
provider retry.

The 2026-04-25 06:24 EDT retry cleared the AUR provider blocker:
`sentencepiece`, `torchvision`, and `vllm` all reported current. A full forced
freshness sweep then found three actionable statuses, all reviewed and recorded
without adopting new package sources. Arch `python-cryptography` moved to
`47.0.0-1`, matching the already reviewed PyPI release; Arch's current
PKGBUILD uses `python-maturin`, `clang`, `lld`, `llvm`, `python-setuptools`,
and `python-wheel`, so keep the local package on `46.0.7` until a
package-specific build refresh validates that newer maturin lane. llama.cpp
`b8925..b8929` changes SYCL, WebGPU SSM_SCAN, docs, and `llama-quant`'s
default quantization type from `Q5_1` to `Q8_0`; no HIP/Vulkan package-build
touchpoint was found, so keep the installed packages pinned to the deployed
`b8911` source until a runtime rebuild lane opens. Blackcat Informatics
`upstream/ai-notes` main moved to
`9f7c85f264287ac744272ce540e87058c7a3296b`; the reviewed range adds Bitserv
Qwen3-VL W8A16 artifacts, a stable-diffusion.cpp Vulkan build lane, a
`file_copy` parent-directory fix, and llama.cpp Vulkan optimization notes.
Record that head as reviewed, but do not bump the submodule without an
explicit package/scenario adoption lane.

The 2026-04-25 TheRock coverage audit for `hipfort-gfx1151` and
`mivisionx-gfx1151` found no payload under the live `/opt/rocm`, current
generated file lists, or current local package artifacts. The repo package
graph therefore correctly treats both names as unknown outputs until a render
uses a staged root that contains them. Policy aliases and regression tests now
cover representative Arch-family payload shapes for hipFORT and MIVisionX, so
a future staged TheRock root with those files should render package functions
and file lists rather than fail classification.

The same 2026-04-25 TheRock baseline audit aligned
`rocm-debug-agent-gfx1151` with Arch/CachyOS `rocr-debug-agent`: the local
package now provides and replaces `rocr-debug-agent`, keeps the
`rocm-debug-agent` provide, and depends on the local `rocm-core`,
`hip-runtime-amd`, and `rocm-dbgapi` split packages. The audit also stopped
rendering fileless `hiptensor-gfx1151` and `rpp-gfx1151` compatibility
packages because current Arch/CachyOS `hiptensor` and `rpp` are real payload
packages and the current staged TheRock root contains no matching payloads.
The local HIP and ML meta packages therefore no longer depend on those names
until a staged root can support real package contents.

The generated-package deployment was verified on 2026-04-25: `pacman -Q`
reports `rocm-debug-agent-gfx1151`, `rocm-hip-libraries-gfx1151`, and
`rocm-ml-libraries-gfx1151` at `7.13.0pre-5`; the debug-agent package provides
and replaces `rocr-debug-agent`; the HIP and ML meta packages no longer depend
on `hiptensor-gfx1151` or `rpp-gfx1151`; and those former zero-payload
packages are absent from both the installed package database and
`repo/x86_64`.

The same baseline audit tightened core runtime dependency metadata in
`policies/therock-packages.toml`: `comgr`, `hsa-rocr`, `rocminfo`,
`rocm-device-libs`, `rocm-language-runtime`, `rocm-hip-runtime`,
`hip-runtime-amd`, `rocm-cmake`, `rocm-smi-lib`, `amdsmi`,
`rocm-opencl-runtime`, `rocm-opencl-sdk`, and `rocm-dbgapi` now carry
Arch/CachyOS-style dependency edges using local `-gfx1151` package names where
appropriate. The OpenCL runtime now provides `opencl-driver` but no longer
claims `rocm-ocl-icd` or `rocm-opencl-icd-loader`; it depends on the system
OpenCL ICD loader instead.

The audit then tightened rendered math, profiler, and ML dependency metadata:
BLAS, FFT, sparse, RAND, decode/JPEG, MIOpen, MIGraphX, RCCL, Composable
Kernel, rocProfiler, roctracer, and AQL profiling split packages now carry
Arch/CachyOS-style dependencies using local `-gfx1151` package names where
appropriate. `hipify-clang-gfx1151` keeps the Arch-style compiler/runtime
dependencies but intentionally omits Arch's `cuda` dependency so this AMD ROCm
family does not pull a CUDA stack for the HIP translation tool.

The same audit is now current through the rendered TheRock family. Remaining
non-matching package names are local support exceptions rather than unchecked
baseline gaps. `rocm-hip-gfx1151`, `hip-gfx1151`, and `hipcc-gfx1151` keep
local meta/package surfaces that compose the generated HIP SDK around TheRock's
payload. `rocprofiler-sdk-gfx1151`, `rocprofiler-sdk-roctx-gfx1151`,
`rocprofiler-sdk-rocpd-gfx1151`, `rocprofiler-compute-gfx1151`,
`rocshmem-gfx1151`, `rocm-host-math-gfx1151`, and `rocm-sysdeps-gfx1151` do
not currently have exact Arch package counterparts to mirror. `miopen-gfx1151`
stays split from `miopen-hip-gfx1151` because the local generated family keeps
TheRock payload ownership separate from the Arch `miopen-hip` naming surface.
The fileless meta packages remain intentional composition packages. Reopen this
audit when Arch adds matching package surfaces, CachyOS changes ROCm metadata
shape, or a future staged TheRock root changes the payload set.

The 2026-04-25 patch-carry cleanup moved `python-triton-gfx1151`'s stabilized
source edits out of inline `prepare()` sed/cherry-pick commands and into three
package-local patch files: Python 3.14 and pybind11 build-system compatibility,
`-Werror` removal for the local LLVM/header lane, and
`AttrsDescriptor.__repr__` for Inductor codegen. The Triton recipe policy now
lists those files as `source_patches`, and the renderer applies them directly
for the ROCm Triton template. The policy-invalidated freshness sweep after this
change reported all 25 package families current.

The same patch-carry cleanup moved `aocl-libm-gfx1151`'s SCons toolchain
source edits into `0001-scons-support-arch-amdclang-toolchain.patch`. The patch
removes the AOCC-only unaligned-vector flag, keeps macro-redefinition warnings
from failing the package build, and uses Clang/GNU-ld-compatible entry-point
linker flags for the hand-written assembly objects. The AOCL-LibM renderer now
applies package `source_patches` instead of recipe sed actions while preserving
the post-install RPATH fix in `package()`.

On 2026-04-26, the patch-carry cleanup moved three
`python-pytorch-opt-rocm-gfx1151` `prepare()` source edits into package-local
patches: the NumPy 2 target C-API define, removal of the HIP
`-fclang-abi-compat=17` flag for the local amdclang lane, and gfx1151
Composable Kernel GEMM enablement. The PyTorch renderer now applies those
files through package `source_patches` instead of emitting inline `sed`
commands, while the generated HIPGraph rewrite remains a build-time generated
source fix because that file is produced only after PyTorch's AMD build helper
runs.

The policy-invalidated 2026-04-26 freshness sweep found AITER main
`dcb0639d870783c2bc0c530e465f301032e756dc`, llama.cpp `b8935` at
`f454bd7eb8944629aabca163ea1c6e67e53fd77e`, and AUR `llama.cpp-hip
b8933-1`. The AITER range only optimizes the mHC prefill kernel for small M
and updates its op test, so it does not affect the current gfx1151 RDNA header
patches, JIT runtime patch, gfx1x MoE carries, or Qwen3.6 FP8 OPUS blocker.
The llama.cpp range adds OpenCL IQ4_NL support, CUDA MMQ overhead reduction,
Metal Tensor API optimization, a Hexagon HMX clock guard, chat
reasoning-marker spacing fixes, and speculative vocab compatibility checks; no
HIP or Vulkan package-build touchpoint was found. `policies/package-freshness.toml`
records those heads as reviewed without repinning package sources. A forced
post-triage checker run then reported all 25 package families current.

The 2026-04-28 freshness refresh found AITER main
`6a7df2004f5f896471cf9e6ab588b6aec0357dc7`, llama.cpp `b8953` at
`434b2a1ff6a73927f1aeef1455599fbe207f7d6f`, AUR `llama.cpp-hip b8953-1`,
ROCm PyTorch `release/2.11` at
`e16e349eb30bac8fd72b5c34ab220527fea5c58c`, Arch
`python-pytorch-opt-rocm 2.11.0-4`, vLLM `0.20.0`, and Blackcat Informatics
`upstream/ai-notes` main at `a1d7a6816dd2c456bad9fcc7d61c53a4bd8c5fbd`.
The reviewed AITER range adds Triton A16W4 MoE kernels, MHA backward stride
fixes, an mHC device fix, gfx950 A8W8 correctness updates, and CI workflow
changes, but does not resolve the gfx1151 OPUS FP8 `mfma_adaptor` blocker or
replace local RDNA/JIT patch carry. The llama.cpp range adds WebGPU Q1_0 and
matmul tuning, fast i-quant mat-vec kernels, CPU/AMX optimizations, q8_0
download preference, model conversion cleanup, Qwen/LLaMA duplicate-scale
removal, server router form-data forwarding, and Windows RPC/cache fixes; no
HIP or Vulkan package-build touchpoint was found. The PyTorch range is limited
to Windows DLL-export/native-header and MIOpen CTC-loss fixes, with no overlap
against the current gfx1151 wheel assembly, HIPGraph stub, NumPy target
define, CK enablement, or BLAS/provider carry.

The vLLM 0.20.0 release is relevant but too broad for a freshness-only bump:
it adds first-party Python 3.14 and torch 2.11 metadata support, DFlash
model/runtime pieces, broad quantization and MoE refactors, ROCm
memory-shutdown and NUMA detection fixes, GDN and Gemma 4 changes,
pooling/scoring route reshaping, and many entrypoint changes that overlap
local patch carry and tracked validation lanes. The newer Blackcat recipe
input adds Stable Diffusion, Qwen3-VL embedding, vLLM environment/package, and
new vLLM patch material. Treat both as dedicated package-update or recipe
lanes before adopting them. `policies/package-freshness.toml` records the
reviewed heads so the refresh gate is satisfied until this sweep is older than
24 hours or invalidated by package policy, package directories, checker logic,
or relevant source metadata changes. The freshness checker can be mechanically
current while update candidates remain open. The active dispositions for these
candidates live in `docs/maintainers/update-candidates.toml`; do not treat the
April 28 refresh as package-update closure.

Later on 2026-04-28, the llama.cpp runtime rebuild lane adopted upstream
`b8955` at `14e733e36f5752f39494b6c7e88022e43c05729a` for both
`llama.cpp-hip-gfx1151` and `llama.cpp-vulkan-gfx1151`. The `b8953..b8955`
range refactors speculative decoding parameters, switches server m-rope task
handling to `pos_next`, and updates argument parser, server, lookup,
speculative, and llama-bench sources; no local package patch carry changed.
`tools/amerge build llama.cpp-hip-gfx1151 llama.cpp-vulkan-gfx1151
lemonade-server` plan `96221b2d` completed with writable cache overrides and
produced `llama.cpp-hip-gfx1151-b8955-1-x86_64.pkg.tar.zst`,
`llama.cpp-vulkan-gfx1151-b8955-1-x86_64.pkg.tar.zst`, and the refreshed
`lemonade-server-10.2.0-5-x86_64.pkg.tar.zst` artifact with b8955 backend
metadata. `makepkg --verifysource` passed for both llama.cpp packages, and the
full PR verification command reported `71 passed`:

```console
$ pytest tests/test_check_package_updates.py packages/llama.cpp-hip-gfx1151/tests packages/llama.cpp-vulkan-gfx1151/tests packages/lemonade-server/tests -q
```

After privileged deploy, `pacman -Q` reports
`llama.cpp-hip-gfx1151 b8955-1`, `llama.cpp-vulkan-gfx1151 b8955-1`, and
`lemonade-server 10.2.0-5`. The installed scenario run `python
tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag
smoke` passed 6/6 selected scenarios at run root
`docs/worklog/inference-runs/20260428T141728`: Lemonade CLI/server help,
Lemonade embedding and rerank pooling smokes, and both llama.cpp HIP/Vulkan
help scenarios.

Pull-request review follow-up bumped `lemonade-server` to `10.2.0-6` so the
metadata-only b8955 config change upgrades clients already on `10.2.0-5`.
`tools/amerge build lemonade-server` plan `20260428T142857-8440fea8` produced
`lemonade-server-10.2.0-6-x86_64.pkg.tar.zst`, and
`pytest packages/lemonade-server/tests -q` reported `2 passed`.

A follow-up live freshness check on 2026-04-28 found new actionable drift after
the b8955 build. Session-scoped prompts, specs, plans, scratch notes, and
handoff material belong in ignored locations such as `.agents/session/` or
`docs/worklog/`, with durable conclusions extracted into tracked docs. Upstream
llama.cpp moved to `b8966`;
the `b8955..b8966` range includes CANN operator work, ggml backend/device
duplicate-registration handling, `-lm` link-behavior reversion, Vulkan
timestamp-barrier and shader/header fixes, WebGPU SSM scan aliasing changes,
large server web UI tool/chat settings refactor, and CUDA FlashAttention
support for Mistral Small 4 head sizes. Lemonade
`10.3.0` is available with OmniRouter, a Tauri desktop app, the
`lemonade-server.service` to `lemond.service` rename, ROCm channel/default
changes, and system llama.cpp backend/version-tag config work that overlaps
local patch carry. ROCm PyTorch `release/2.11` moved to
`9413e9b96bcbeb8af1aa0280a3a9bc7dd048857e` with Windows test fixes and an
RDNA TunableOp test fix. AITER main moved to
`c1c65e6bef07a42bdf7e268f69b92e53f2e4ada5`, adding the previously tracked
communication-group and FlyDSL changes plus test determinism updates across
FP8, fused GEMM, MoE, normalization, rope, top-k, and gated-delta-rule tests.
Transformers `5.7.0` is now available on PyPI and as a matching GitHub tag.
These are tracked in `docs/maintainers/update-candidates.toml`; do not treat
the b8955 build as full freshness closure.

The 2026-04-29 02:07 EDT pre-PR freshness sweep found three changes after the
active update branch's first source bump. AUR `llama.cpp-hip` caught up to
`b8966-1`, matching this branch's llama.cpp source. AITER main moved from
`c1c65e6bef07a42bdf7e268f69b92e53f2e4ada5` to
`d679e288120cf407d1d0daa82bab4ad961ed0bb6`; the range includes FLYDSL GDR
decode, FMHA backward layout, paged-attention optimization, fused
all-reduce/RMSNorm/per-group FP8 quantization, and CI wheel changes. The
branch now includes that AITER source bump, with local package patches
dry-run against the new head. ROCm PyTorch `release/2.11` moved from
`9413e9b96bcbeb8af1aa0280a3a9bc7dd048857e` to
`345ca6fbeb70f3a6edda9f13b8aafcadccbedd4e`; the range is limited to a
custom-op test cleanup and a Composable Kernel submodule update for gfx1033
support, so it is recorded as reviewed but not adopted for the gfx1151 package
lane.

The Blackcat Informatics `upstream/ai-notes` recipe input was later adopted at
`a1d7a6816dd2c456bad9fcc7d61c53a4bd8c5fbd`. The rendered recipe-managed
package scaffolds now record recipe revision `a1d7a68`, date `20260427`, and
16 path commits; `packages/therock-gfx1151` was also rerendered so its
PKGBUILD and manifest provenance match the adopted recipe input. The adopted
recipe notes add stable-diffusion.cpp, Qwen3-VL embedding, expanded native and
Rust wheel surfaces, and vLLM build/environment material, but this pass did not
promote those newly described surfaces into package commitments. Treat
stable-diffusion.cpp packaging, additional optimized wheel packages, and
Qwen3-VL scenario work as separate source-audit and host-validation lanes.

The deploy for the TheRock metadata slices plus the Triton and AOCL-LibM
patch-carry slices was verified on the reference host on 2026-04-25. Installed
packages report `python-triton-gfx1151 3.0.0+git0ec280cf-1`,
`aocl-libm-gfx1151 5.2.2-1`, and the representative TheRock split packages
`rocm-core-gfx1151`, `rocm-debug-agent-gfx1151`,
`rocm-hip-libraries-gfx1151`, `rocm-ml-libraries-gfx1151`,
`rocm-opencl-runtime-gfx1151`, and `rocm-opencl-sdk-gfx1151` at
`7.13.0pre-5`. `rocm-debug-agent-gfx1151` provides and replaces
`rocr-debug-agent`; `rocm-opencl-runtime-gfx1151` provides `opencl-driver`,
does not claim the ICD loader, and depends on `opencl-icd-loader`; and stale
`hiptensor-gfx1151` / `rpp-gfx1151` installs remain absent. The installed
Triton package imports successfully and `repr(AttrsDescriptor())` round-trips
through `AttrsDescriptor.from_dict(...)`. `/usr/lib/libalm.so` has RUNPATH
`/usr/lib` and a `NEEDED` edge on `libau_cpuid.so`.

The `python-flash-attn-rocm-gfx1151` package experiment now tracks ROCm
FlashAttention `main_perf` commit `3f94643fb41bcedded28c85185a8e11d42ef1592`
with package version `2.8.4`. The package builds the Triton AMD path with
`FLASH_ATTENTION_TRITON_AMD_ENABLE=TRUE`,
`FLASH_ATTENTION_SKIP_CUDA_BUILD=TRUE`, `FLASH_ATTENTION_FORCE_BUILD=TRUE`,
and `GPU_ARCHS=gfx1151`, skips upstream setup's bundled `third_party/aiter`
install in favor of `python-amd-aiter-gfx1151`, imports `amdsmi` before
FlashAttention reaches `torch`, and relaxes wheel metadata from
`triton==3.5.1` to `triton` so Arch dependencies stay on
`python-triton-gfx1151`.

On 2026-04-22, `tools/amerge build python-flash-attn-rocm-gfx1151` produced
`python-flash-attn-rocm-gfx1151 2.8.4-1`, and `tools/amerge deploy
python-flash-attn-rocm-gfx1151` installed it on the reference host. `pacman -Q
python-flash-attn-rocm-gfx1151` reports `2.8.4-1`. Installed import with
`FLASH_ATTENTION_TRITON_AMD_ENABLE=TRUE` reports `flash_attn_version 2.8.4`,
`use_triton_rocm True`, and backend module
`aiter.ops.triton._triton_kernels.flash_attn_triton_amd.interface_v2`.
The tracked installed scenarios `flash-attn.triton-amd.backend-import` and
`flash-attn.triton-amd.qkvpacked-tiny` passed from
`python tools/run_inference_scenarios.py --engine flash-attn --tag smoke` at
run root `docs/worklog/inference-runs/20260422T200347`. The bounded GPU smoke
ran `flash_attn_qkvpacked_func` on a `(1, 16, 3, 2, 32)` float16 CUDA tensor,
returned shape `(1, 16, 2, 32)`, and reported finite output. Keep vLLM or
Transformers promotion behind an installed-engine backend-selection proof.

The first vLLM consumer backend-selection gate passed on the reference host. On
2026-04-23, `tools/amerge build python-vllm-rocm-gfx1151` built
`python-vllm-rocm-gfx1151 0.19.1-4` with
`0014-rocm-detect-flash-attn-triton-interface.patch`, which teaches vLLM's ROCm
platform probe to detect the local `flash_attn.flash_attn_interface` Triton AMD
binding when `FLASH_ATTENTION_TRITON_AMD_ENABLE=TRUE`. `pacman -Q
python-vllm-rocm-gfx1151` reports `0.19.1-4`.

The tracked consumer scenario `vllm.flash-attn.triton-amd.vit-wrapper` passed
from `python tools/run_inference_scenarios.py --scenario
vllm.flash-attn.triton-amd.vit-wrapper` at run root
`docs/worklog/inference-runs/20260423T004320`. The scenario selected vLLM's ViT
`FLASH_ATTN` wrapper, printed `Using Flash Attention (Triton backend) for ViT
model on RDNA`, confirmed backend module
`aiter.ops.triton._triton_kernels.flash_attn_triton_amd.interface_v2`, returned
shape `(1, 16, 2, 32)`, and reported finite output. Keep broader
FlashAttention consumer claims behind a real model route that actually selects
and validates this installed backend.

The first FlashAttention CK package lane is installed-validated. On
2026-04-23, `tools/amerge build python-flash-attn-rocm-gfx1151` completed plan
`2697cc6b` and produced `python-flash-attn-rocm-gfx1151 2.8.4-2`; `pacman -Q
python-flash-attn-rocm-gfx1151` reports `2.8.4-2`. The CK lane uses ROCm
FlashAttention `main_perf` commit
`3f94643fb41bcedded28c85185a8e11d42ef1592`, carries the setup.py portion of
ROCm/flash-attention branch `matthias.gfx1151_ck` commit
`561341f7e0913fb7dd12c81d9e68501a5a847220`, checks out
`csrc/composable_kernel` at `03ce21ddcbb75c5ac8630628a913d0b2ced4979a`, and
limits the initial build to a forward-only `OPT_DIM=32` CK smoke surface.
`flash-attn.ck.backend-import` passed at run root
`docs/worklog/inference-runs/20260423T033602`, selecting backend module
`flash_attn_2_cuda` with `use_triton_rocm False`.
`flash-attn.ck.qkvpacked-tiny` passed at run root
`docs/worklog/inference-runs/20260423T071523`, returning finite
`(1, 16, 2, 32)` output. Keep CK engine-integration claims pending until an
installed engine route selects this backend.

The current CK artifact, `python-flash-attn-rocm-gfx1151 2.8.4-10`, is now
installed-validated. `pacman -Q python-flash-attn-rocm-gfx1151` reports
`2.8.4-10`, and `flash-attn.ck.backend-import`,
`flash-attn.ck.qkvpacked-tiny`, `flash-attn.ck.varlen-tiny`,
`flash-attn.ck.varlen-tiny-d256`, and `flash-attn.ck.varlen-paged-kv` passed at
run root `docs/worklog/inference-runs/20260423T223607`. The installed direct CK
surface selected `flash_attn_2_cuda` with `use_triton_rocm False`; the bounded
direct smokes cover qkvpacked, variable-length d32, variable-length d256, and a
small direct paged-KV shape.

The tracked exploratory scenario `vllm.qwen3_5.0_8b.text.flash-attn-ck`
records the current vLLM consumer boundary. With
`python-vllm-rocm-gfx1151 0.19.1-6` and
`python-flash-attn-rocm-gfx1151 2.8.4-10` installed, it confirms the local
package selects CK (`flash_attn_2_cuda` with
`FLASH_ATTENTION_TRITON_AMD_ENABLE=FALSE`), reports FlashAttention version 2,
accepts vLLM's paged-KV varlen wrapper keywords, and reaches `llm_init_ok`.
It remains an expected blocked kernel probe: the normal Qwen3.5 hybrid path
presents `k_shape=(69080, 64, 2, 256)` to CK, so CK rejects the paged-KV page
with `Paged KV cache block size must be divisible by 128`. The tracked expected
blocked scenario passed without a diagnostic block-size override at run root
`docs/worklog/inference-runs/20260423T224553`. Diagnostics that forced a
128-divisible effective page reached
`k_shape=(6906, 640, 2, 256)` or `k_shape=(11513, 384, 2, 256)` and then
faulted the GPU inside CK. Treat the next engine step as upstream CK paged-KV
kernel work or a different validated backend, not as a local vLLM adapter
gap.

The durable closeout for that tabled unlock attempt is
`docs/maintainers/flashattention-ck-paged-kv.md`. It records the source
disposition, direct CK tests that passed, the blocked Qwen scenario, unsafe
workarounds, and the reference-match gates required before reopening the lane.

## Live Host State

The first full live cutover and subsequent native package rebuild completed
successfully on the reference Arch host.

The reference host's active Hugging Face Hub cache root for current validation
work is `HF_HUB_CACHE=<testing HF hub cache root>`. Keep durable docs on model
IDs and runtime `--model-path` bindings, not committed cache snapshot subpaths.
Current local non-GGUF model IDs relevant to this branch are:

- `Dogacel/specdrift-qwen3.6-35b-a3b-eagle3`
- `google/gemma-4-26B-A4B-it`
- `google/gemma-4-E2B-it`
- `Qwen/Qwen3.5-0.8B`
- `Qwen/Qwen3.5-35B-A3B-GPTQ-Int4`
- `Qwen/Qwen3.6-35B-A3B`
- `RedHatAI/Qwen3.6-35B-A3B-NVFP4`
- `surogate/Qwen3.5-0.8B-FP8`
- `z-lab/Qwen3.6-35B-A3B-DFlash`
- `zeroentropy/zembed-1`
- `zeroentropy/zerank-2`

Use `Qwen/Qwen3.6-35B-A3B` as the main Qwen MoE/shared-expert target and as
the unquantized no-AITER control. `RedHatAI/Qwen3.6-35B-A3B-NVFP4` is the
retained ModelOpt NVFP4 probe for the same model family. Use
`surogate/Qwen3.5-0.8B-FP8` as the small FP8 safetensors probe; it replaces the
larger Qwen3.6 FP8 MoE cache artifact for local storage purposes and does not
validate Qwen3.6 MoE recipe behavior. Use
`Qwen/Qwen3.5-35B-A3B-GPTQ-Int4` as the retained GPTQ Int4 safetensors probe;
it replaces the rejected RafaDom Claude-derived fixture and the AXERA Int4
cache artifact, whose files target AXERA's runtime format rather than vLLM
GPTQ.

The vLLM pooling scenarios now use retained ZeroEntropy repositories instead
of separate E5 and Jina model caches. `vllm.pooling.zembed-1.embeddings` runs
`zeroentropy/zembed-1` through vLLM's pooling runner with `--convert embed`,
the model's SentenceTransformers last-token pooling metadata, and normalized
embedding validation. `vllm.pooling.zerank-2.rerank` runs
`zeroentropy/zerank-2` through vLLM's classification conversion by deriving the
score head from the `Yes` token with `method=no_post_processing` and
`logit_sigma=5.0`. This gate and `transformers.zeroentropy.zerank-2.rerank`
print the raw per-document scores and require the two correct arithmetic
answers (`4` and `Two plus two equals four.`) to score above the distractor.
They do not fix the order of the two correct answers: the model card only
compares `4` with a distractor, and engines disagree on that pair. vLLM 0.30
and the Lemonade/llama.cpp zerank path rank the sentence first. Keep tracked
scenarios on model IDs plus runtime `--model-path` bindings rather than
committed cache snapshot paths.

Lemonade has conventional embedding and reranking endpoints for registered
`llamacpp` models, and the tracked Lemonade pooling scenarios now cover both.
On 2026-04-21 the downloaded `user.zembed-1-Q4_K_M-GGUF-Q4_K_M` registration
passed through `/api/v1/embeddings`, returned three finite 2560-dimensional
vectors, and completed `lemonade.pooling.zembed-1-q4-k-m.embeddings`. The
downloaded `user.bge-reranker-v2-m3-Q8_0-GGUF` registration passed through
`/api/v1/reranking`, returned three finite scores, and produced the fixed
Paris, Berlin, unrelated ordering in
`lemonade.pooling.bge-reranker-v2-m3.rerank`. A prior MiniLM GGUF embedding
probe returned `Pooling type 'none' is not OAI compatible`; keep zembed-1 as
the current passing Lemonade embedding endpoint smoke.

The ZeroEntropy target models are covered by Hugging Face model-ID scenarios
rather than the Lemonade GGUF registrations. `transformers.zeroentropy.zembed-1.embeddings`
passed on 2026-04-21 with the cached `zeroentropy/zembed-1` model bound at
runtime by `--model-path`, finite normalized vectors, and a backpropagation
related-passage ranking fixture. `transformers.zeroentropy.zerank-2.rerank`
passed on the same host with the cached `zeroentropy/zerank-2` model bound at
runtime, finite Yes-logit scores, and both correct arithmetic answers above
the distractor, with `4` ranked first. The helper uses Transformers directly
because these model cards document `SentenceTransformer` and `CrossEncoder`
usage, while Lemonade's documented local endpoints require registered
`llamacpp` or `flm` recipes for embeddings and `llamacpp` for reranking.

The rebuilt installed stack passed the unquantized Qwen3.6 control on
2026-04-20 with `HF_HOME=<host HF cache root>` and `Qwen/Qwen3.6-35B-A3B`,
`VLLM_ROCM_USE_AITER=0`, `VLLM_ROCM_USE_AITER_MOE=0`,
`--max-num-batched-tokens 32`, and `--gpu-memory-utilization 0.9`; the tracked
`run_inference_scenarios.py` run completed in `85.054242` seconds. The run
recorded `cuda_device_0 Radeon 8060S Graphics`,
`config_quantization_config_present false`,
`config_model_type qwen3_5_moe`, `text_config_model_type qwen3_5_moe_text`,
40 hidden layers, 256 experts, 8 experts per token, the
`full_attention:10,linear_attention:30` layer split, `Using TRITON backend for
Unquantized MoE`, `Available KV cache memory: 12.31 GiB`, `llm_init_ok`,
`generation_ok`, output text `ready`, and `basic_ok`. The same
control at the previous default `--gpu-memory-utilization 0.75` failed before
`llm_init_ok` with no available KV-cache memory, so the tracked control pins
`0.9` for this host.

Reduced OpenAI-compatible Qwen3.6 server scenarios now exist for reasoning,
reasoning-disabled, MTP, tool calling, benchmark-lite, advanced selectors,
long-context-reduced, and media-embedding flows. All eight reduced server
scenarios are validated; the first six passed on 2026-04-20:

- `vllm.qwen3_6.35b-a3b.server.reasoning` completed in `132.196358` seconds
  with `server_ready`, `reasoning_ok`, `reasoning_parser qwen3`, `Using TRITON
  backend for Unquantized MoE`, `Available KV cache memory: 12.31 GiB`, and a
  populated OpenAI-compatible `reasoning` field.
- `vllm.qwen3_6.35b-a3b.server.reasoning-disabled` completed in `106.799851`
  seconds with `server_ready`, `reasoning_disabled_ok`, and no populated
  reasoning field.
- `vllm.qwen3_6.35b-a3b.server.tool` completed in `115.812169` seconds with
  `server_ready`, `--enable-auto-tool-choice`, `--tool-call-parser
  qwen3_coder`, a `get_weather` tool call, a tool-response follow-up, and
  `tool_ok`.
- `vllm.qwen3_6.35b-a3b.server.benchmark-lite` completed in `96.436773`
  seconds with `server_ready` and `benchmark_lite_ok`; this is correctness
  coverage only, not a throughput measurement.
- `vllm.qwen3_6.35b-a3b.server.advanced-selectors` completed in `109.937614`
  seconds with `server_ready`, `advanced_selectors_ok`,
  `--max-num-batched-tokens 8192`, `--max-num-seqs 256`, and `Available KV
  cache memory: 9.91 GiB`.
- `vllm.qwen3_6.35b-a3b.server.long-context-reduced` completed in
  `112.418584` seconds with `server_ready` and `long_context_reduced_ok`; the
  full 1,010,000-token YaRN shape remains advisory-only.

The two remaining reduced scenarios passed after targeted root-cause fixes on
2026-04-21:

- `vllm.qwen3_6.35b-a3b.server.mtp` first completed in `112.647863` seconds
  with the non-padded workaround. The root fix is now installed as
  `python-vllm-rocm-gfx1151` `0.19.1-2`: the system-package rerun completed in
  `119.066554` seconds with `server_ready`, `mtp_ok`, `--speculative-config
  {"method":"mtp","num_speculative_tokens":2}`, no
  `disable_padded_drafter_batch` workaround, `Using TRITON backend for
  Unquantized MoE`, `Available KV cache memory: 8.26 GiB`, and the padded
  EAGLE/MTP drafter `valid_count` typing patch.
- `vllm.qwen3_6.35b-a3b.server.media-embedding` completed in `112.851312`
  seconds with `server_ready`, `media_embedding_ok`, `Using
  AttentionBackendEnum.TORCH_SDPA for MMEncoderAttention`, `Using TRITON backend
  for Unquantized MoE`, `Available KV cache memory: 11.44 GiB`, and structured
  `--limit-mm-per-prompt {"audio":0,"image":{"count":1,"height":2,"width":2},"video":0}`.
  The previous media failure was isolated to unbounded Qwen3 VL dummy image
  profiling, which attempted a `256.00 GiB` allocation before `server_ready`.

An additional one-off speculative decoding sweep on 2026-04-21 found one more
locally viable method for the reduced Qwen3.6 server shape:

- `ngram_gpu` with `--speculative-config
  {"method":"ngram_gpu","num_speculative_tokens":2,"prompt_lookup_min":2,"prompt_lookup_max":5}`
  started the OpenAI-compatible server and returned a valid chat completion in
  `106.56` seconds with thinking disabled.
- CPU `ngram` with the same prompt lookup settings started the server but
  killed `EngineCore` during generation and returned HTTP 500, both with
  thinking enabled and disabled; no Python root-cause traceback was emitted
  before `EngineDeadError`.
- `draft_model` using `Qwen/Qwen3.5-0.8B` did not behave as a plain two-model
  draft path in this vLLM build. vLLM remapped the draft checkpoint to
  `Qwen3_5MTP`, then failed loading the draft weights with `The size of tensor
  a (2048) must match the size of tensor b (1024) at non-singleton dimension 1`.
- forcing `eagle` or `eagle3` with `Qwen/Qwen3.5-0.8B` is not a valid local
  EAGLE test; both configurations failed during `EAGLEConfig` construction
  with `AttributeError: 'Qwen3_5Config' object has no attribute 'vocab_size`.
- `suffix` failed at config validation because `arctic-inference==0.1.1` is
  not installed.

Installed and validated at least once on the live host:

- generated TheRock/ROCm split package family
- AOCL layer
- optimized `python-gfx1151`
- rebuilt wheel layer
- Triton and AOTriton
- PyTorch, TorchVision, AITER, and vLLM
- `vllm.qwen3_6.35b-a3b.server.reasoning`
- `vllm.qwen3_6.35b-a3b.server.reasoning-disabled`
- `vllm.qwen3_6.35b-a3b.server.tool`
- `vllm.qwen3_6.35b-a3b.server.benchmark-lite`
- `vllm.qwen3_6.35b-a3b.server.advanced-selectors`
- `vllm.qwen3_6.35b-a3b.server.long-context-reduced`
- `vllm.qwen3_6.35b-a3b.server.mtp`
- `vllm.qwen3_6.35b-a3b.server.media-embedding`
- `llama.cpp` HIP and Vulkan backends
- Lemonade server/app/meta packages

Current installed native package state, checked on 2026-04-20 after the full
`amerge` run completed and refreshed on 2026-04-22 for the llama.cpp/Lemonade
package updates:

- `aocl-libm-gfx1151` tracks upstream AOCL-LibM `5.2.2` and built
  successfully after installing host build dependency `scons`. The scaffold
  uses Arch's system `scons` directly and passes resolved compiler paths to
  AOCL-LibM's SCons variables rather than using the recipe's venv-local pip
  bootstrap.
- `llama.cpp-hip-gfx1151` and `llama.cpp-vulkan-gfx1151` package definitions
  track upstream llama.cpp `b8911` at commit
  `5d2b52d80d9f375a6e81d07e212d047d8ee4f76e`. The live host reports
  `llama.cpp-hip-gfx1151 b8911-1` and
  `llama.cpp-vulkan-gfx1151 b8911-1`.
  The Vulkan package metadata still includes `spirv-headers`.
- `python-mistral-common-gfx1151` tracks PyPI `1.11.0`; the live host reports
  `python-mistral-common-gfx1151 1.11.0-1`.
- `python-pytorch-opt-rocm-gfx1151` tracks ROCm/pytorch `release/2.11` at
  commit `8543095e3275db694084a6679bd5b61f7d2ece76`; the live host reports
  `python-pytorch-opt-rocm-gfx1151 2.11.0-6`.
- `python-amd-aiter-gfx1151` remains pinned to upstream AITER main commit
  `cf12b1381dcdec4b5d90d136a5403e718c7541ec`, which is past the latest
  released tag `v0.1.12.post1`; the package exports
  `SETUPTOOLS_SCM_PRETEND_VERSION=0.1.12.post2.dev69+gcf12b1381`, and the live
  host reports `python-amd-aiter-gfx1151 0.1.12.post2.dev69+gcf12b1381-1`.
- The rebuilt wheel layer installed with simplified native package versions:
  `python-aotriton-gfx1151 0.11.2b-1`,
  `python-triton-gfx1151 3.0.0+git0ec280cf-1`,
  `python-torchvision-rocm-gfx1151 0.26.0-3`,
  `python-torchao-rocm-gfx1151 0.17.0-1`,
  `python-transformers-gfx1151 5.5.4-1`, and
  `python-vllm-rocm-gfx1151 0.19.1-2`.
- `python-triton-gfx1151` package-manager metadata and Python wheel metadata
  now agree: pacman reports `3.0.0+git0ec280cf-1`, while
  `importlib.metadata.version("triton")` reports `3.0.0+git0ec280cf`.
- `lemonade-server` package metadata points its system-managed llama.cpp
  backends at `b8911`; the live host reports `lemonade-server 10.2.0-5`.

## Live Smoke Coverage

This section includes both current installed-host checks and historical smoke
records. When a result was recorded before the 2026-04-20 rebuild boundary,
the notes below record whether that result was promoted or retired.

The following smoke checks have already passed on the reference host:

- `rocminfo`
- `hipcc --version`
- `amdclang --version`
- `python -c 'import torch; ...'`
- `python -c 'import vllm; ...'`
- `python -c 'import amdsmi; ...'`
- `llama-cli-hip-gfx1151 --help`
- `llama-cli-vulkan-gfx1151 --help`
- `lemonade --help`
- `lemond --help`
- `google/gemma-4-E2B-it` offline vLLM smoke on ROCm with text-only multimodal
  limits and recipe-style chat-template prompting
- `google/gemma-4-31B-it` offline vLLM smoke on ROCm with text-only multimodal
  limits and recipe-style chat-template prompting
- `google/gemma-4-E2B-it` offline eager vLLM smoke on 2026-04-19 with
  `tools/gemma4_text_smoke.py`, `--max-model-len 128`, and text-only
  multimodal limits. The later 2026-04-20 rebuilt-stack server revalidation
  retired the old E2B server/AsyncLLM initialization fault.
- On 2026-04-20,
  `python tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag smoke`
  passed the tracked help-entrypoint scenarios for both `llama.cpp` backends
  and Lemonade CLI/server. That confirms installed command availability, not
  AOCL runtime behavior. After the later deploy of `llama.cpp-hip-gfx1151`
  b8851 and `python-mistral-common-gfx1151` 1.11.0, the same tracked smoke
  selection passed again with 4/4 scenarios.
- On 2026-04-22, after deploying `llama.cpp-hip-gfx1151 b8881-1`,
  `llama.cpp-vulkan-gfx1151 b8881-1`, and `lemonade-server 10.2.0-3`,
  `python tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag smoke`
  passed 6/6 selected scenarios: Lemonade CLI/server help, Lemonade embedding
  and rerank pooling smokes, and both llama.cpp HIP/Vulkan help scenarios. The
  run root was `docs/worklog/inference-runs/20260422T003259`.
- On 2026-04-22, after deploying `llama.cpp-hip-gfx1151 b8892-1`,
  `llama.cpp-vulkan-gfx1151 b8892-1`, and `lemonade-server 10.2.0-4`,
  `python tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag smoke`
  passed the same 6/6 selected scenarios. The run root was
  `docs/worklog/inference-runs/20260422T211346`.
- On 2026-04-23, after deploying `llama.cpp-hip-gfx1151 b8911-1`,
  `llama.cpp-vulkan-gfx1151 b8911-1`, and `lemonade-server 10.2.0-5`,
  `python tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag smoke`
  passed the same 6/6 selected scenarios. The run root was
  `docs/worklog/inference-runs/20260423T221640`.
- On 2026-04-20, `aocl-libm-gfx1151 5.2.2-1` and
  `aocl-utils-gfx1151 5.2.2-1` passed the package-local installed-runtime
  guard:
  `pytest packages/aocl-libm-gfx1151/tests -q -o cache_dir=/tmp/aocl-package-tests-cache`.
  The guard checks installed `libalm.so`, `libau_cpuid.so`, AOCL-LibM headers,
  `libalm.so` RUNPATH `/usr/lib`, the dynamic `libau_cpuid.so` dependency,
  and a `ctypes` call to `amd_sin(0.5)`.

## Important Package Decisions

- `python-gfx1151` is rebased onto Arch/Cachy Python `3.14.5`, not the
  recipe's older Python `3.13.x` pin.
- `amdsmi-gfx1151` now installs an `amd_smi.pth` import hook into Python
  `site-packages`, so Python `3.14` can import the ROCm-shipped `amdsmi`
  module from `/opt/rocm/share/amd_smi` without extra `PYTHONPATH` glue on the
  host.
- `rocm-core-gfx1151` now uses CachyOS `rocm-core` as its distro-integration
  baseline while still shipping the newer TheRock 7.13 core payload. The
  rebuilt split package now carries the expected `ld.so`/shell integration
  files, `rdhc` wrapper/docs, and license copies; the remaining file-list
  delta against Cachy is limited to intentional TheRock-owned additions such
  as `nlohmann`, `.hipInfo`, `share/modulefiles`, and `share/therock`, plus
  the expected versioned `rocmCoreTargets` / `librocm-core.so` filenames.
- `python-pytorch-opt-rocm-gfx1151` tracks `ROCm/pytorch` `release/2.11`,
  pinned to commit `8543095e3275db694084a6679bd5b61f7d2ece76`, with package
  version aligned to the built wheel version.
- `python-pytorch-opt-rocm-gfx1151` now also pins its BLAS/LAPACK provider to
  `openblas` and assembles the wheel in two stages on Arch Python `3.14`:
  build the CMake artifacts first, tolerate the known
  `_sysconfigdata__linux_x86_64-linux-gnu.cpython-314.pyc` install failure,
  restage the built `torch/lib` and `torch/bin` payloads, then run
  `SKIP_BUILD_DEPS=1 python setup.py bdist_wheel`. That avoids two host-side
  regressions observed on this lane:
  - oneMKL auto-detection contaminating the wheel with `/opt/intel/oneapi`
    runpaths
  - the raw install target mirroring `/usr/lib` and `/usr/include` into the
    source tree and poisoning the staged wheel with host packages
- `python-numpy-gfx1151` now also pins NumPy's Meson BLAS/LAPACK selection to
  `openblas`. Do not let the wheel build auto-detect oneMKL just because
  `intel-oneapi-mkl` is installed on the build host; that produced a broken
  wheel with `/opt/intel/oneapi` runpaths and `undefined symbol:
  mkl_blas_dgemm` at import time.
- `python-torchvision-rocm-gfx1151` now rebuilds cleanly against the paired
  PyTorch lane without the earlier build-only `librocsolver.so.0` shim; if
  that workaround ever becomes necessary again, treat it as a PyTorch/runtime
  regression rather than reintroducing the shim in TorchVision.
- `python-torchvision-rocm-gfx1151` also now sanitizes embedded HIP source
  paths correctly: the rebuilt `_C.so` no longer leaks repo-local `$srcdir`
  paths and instead points at `/usr/src/debug/python-torchvision-rocm-gfx1151`.
- `python-openai-harmony-gfx1151` is now the local closure package for vLLM's
  GPT-OSS/Harmony path, using `aur/python-openai-harmony` as the baseline but
  carrying upstream's missing `python-pydantic` runtime dependency.
- `python-mistral-common-gfx1151` is now the local closure package for the
  Gemma 4 / Transformers `5.5.x` processor path and currently tracks PyPI
  `1.11.0` because the older host
  `python-mistral-common 1.8.6-1` package did not export
  `mistral_common.protocol.instruct.request.ReasoningEffort`.
- `python-sentencepiece-gfx1151` already carries the bundled-build patch needed
  to avoid host `sentencepiece` shared-library ABI drift, and the current
  built package artifact under `packages/python-sentencepiece-gfx1151/pkg/`
  is self-contained at the ELF level. On 2026-04-20,
  `pytest packages/python-sentencepiece-gfx1151/tests -q -o cache_dir=/tmp/sentencepiece-revalidation-cache`
  passed, and rebuilt Gemma tokenizer/vLLM paths passed through the promoted
  `vllm.gemma4.26b-a4b.text.basic` and
  `vllm.gemma4.26b-a4b.server.basic` scenarios.
- `python-transformers-gfx1151` is now the local closure package for Gemma 4
  support on this stack because the host `python-transformers 5.2.0-1` lane
  did not ship `transformers.models.gemma4`; the repo currently tracks PyPI
  `transformers 5.5.4`, which is the first verified published lane to include
  that module.
- `python-vllm-rocm-gfx1151` uses upstream `v0.19.1` tarball plus the local
  Python-3.14 compatibility delta and now depends on the local
  `python-openai-harmony-gfx1151`, `python-transformers-gfx1151`, and
  `python-mistral-common-gfx1151` packages for Harmony and Gemma-4-capable
  runtime closure.
  - The v0.19.1 refresh replaced the v0.19.0 tarball, reset pkgrel to `-1`,
    and the simplified native versioning lane now produces
    `python-vllm-rocm-gfx1151-0.19.1-1-x86_64.pkg.tar.zst`.
    The upstream tarball diff from v0.19.0 to v0.19.1 was 82 files changed
    with 5061 insertions and 269 deletions, mostly Gemma 4 model/tooling
    additions plus dependency metadata updates for `transformers` and
    `compressed-tensors`. The refreshed local patch series applies cleanly.
- `python-amd-aiter-gfx1151` now carries an installed-system JIT runtime fix
  so the compiled HIP helper module can be imported from the user JIT cache
  under `~/.aiter/jit/` without requiring a manually exported `AITER_JIT_DIR`.
  The same patch also teaches the runtime to find `hipcc` via
  `/opt/rocm/bin/hipcc` and the standard ROCm env vars instead of relying on
  interactive-shell `PATH` setup.
- `python-amd-aiter-gfx1151` intentionally tracks upstream AITER main at
  `cf12b1381dcdec4b5d90d136a5403e718c7541ec` rather than rolling back to the
  latest release tag. The package records upstream freshness against
  `v0.1.12.post1` but builds the post-release main lane as
  `0.1.12.post2.dev69+gcf12b1381`.
- The earlier host Gemma 4 tokenizer failure was not a repo-package design
  gap; it was live-system drift. The host had
  `python-sentencepiece-gfx1151 0.2.1.r8.d20260317.gad42886-1` installed, and
  that older installed extension still linked against stale host
  `sentencepiece` / `protobuf` / `abseil` shared libraries. The rebuilt local
  package lane is now the validated reference state.
- `python-vllm-rocm-gfx1151` also carries a ROCm-specific compatibility gate
  for the vendored `triton_kernels` tree, so the `gfx1151` lane falls back
  cleanly when the installed Triton runtime lacks CUDA-only APIs such as
  `triton.language.target_info`.
- `python-vllm-rocm-gfx1151` also now carries two small host-facing runtime
  compatibility fixes:
  - the ROCm GCN-arch fallback no longer crashes in an import-time
    `warning_once` circular path when `amdsmi` cannot return ASIC info and
    vLLM falls back to `torch.cuda`
  - SageMaker-specific API routers now treat
    `model_hosting_container_standards` as optional, so base CLI and API usage
    no longer hard-fail on that extra package being absent
- The old external `python-torchao-rocm 0.16.0-1` package on the reference
  host failed to load its optional `_C.abi3.so` extension because the shipped
  binary was not import-clean against the installed PyTorch runtime: it
  is missing a usable `torch/lib` runpath and still fails on unresolved
  `at::TensorBase::const_data_ptr` symbols once the torch shared libraries are
  made visible. Generic vLLM startup is now clean on non-TorchAO code paths:
  plain `vllm --help` no longer surfaces the warning after the local
  lazy-import boundaries on the version path, quantization registry, benchmark
  CLI, OpenAI protocol, engine arg utils, and top-level help registration.
  The remaining warning on the old text-only Gemma smoke was traced instead to
  the smoke harness importing `transformers.AutoProcessor`, which reaches
  `transformers.quantizers.quantizer_torchao`; `AutoTokenizer` is clean on the
  same host. The TorchAO Python-level APIs vLLM actually touches
  (`config_from_dict`, `quantize_`, and packed-tensor conversion) still work
  on the reference host. This repo now also carries a local
  `python-torchao-rocm-gfx1151` `0.17.0` lane aligned to torch `2.11.0+`, with
  `VERSION_SUFFIX=` to avoid TorchAO's `+git` compatibility bypass,
  `ROCM_HOME=/opt/rocm` so PyTorch's extension helper uses the real
  split-layout ROCm headers instead of falling back to `/usr`, a local ROCm
  arch patch so source builds honor `PYTORCH_ROCM_ARCH=gfx1151`, and a
  post-install RPATH fix so the shipped `_C` extension can resolve
  `torch/lib`. The staged package now builds locally, shows
  `RUNPATH [$ORIGIN:$ORIGIN/../torch/lib:/opt/rocm/lib]`, resolves cleanly
  under `ldd -r` against the current torch/ROCm stack, imports cleanly from
  the staged payload, and is now the installed validated host lane.
- The current Gemma 4 / vLLM smoke story is now split cleanly:
  - the earlier ROCm runtime blocker was real and is now fixed on the host:
    vLLM selects `ROCM_AITER_UNIFIED_ATTN`, and AITER imports its compiled JIT
    helper from `~/.aiter/jit/module_aiter_core.so`
  - the remaining "empty output" result came from using base Gemma 4
    checkpoints (`google/gemma-4-E2B`, `google/gemma-4-31B`) for
    assistant-style chat smokes rather than the instruction-tuned `-it`
    checkpoints recommended by the official vLLM Gemma 4 recipe
  - a host debug run against base `google/gemma-4-E2B` showed the stack is
    capable of real generation on Strix Halo: plain completion prompts emit
    tokens, but assistant/chat-style prompts degrade into prompt echo, EOS,
    and whitespace rather than useful assistant responses
- The official vLLM Gemma 4 recipe adds several workflow rules that apply to
  this repo's local ROCm lane even though its AMD deployment examples target
  MI300X/MI325X/MI350X/MI355X and Docker:
  - use instruction-tuned `google/gemma-4-*-it` checkpoints for assistant,
    chat, reasoning, tool-calling, and OpenAI-compatible server smokes
  - for text-only offline inference, render prompts with
    `tokenizer.apply_chat_template(..., add_generation_prompt=True)` before
    calling `LLM.generate()`
  - for multimodal offline inference, use `AutoProcessor.apply_chat_template`
    and pass multimodal payloads explicitly via `multi_modal_data`
  - for text-only workloads, set
    `--limit-mm-per-prompt {"image":0,"audio":0,"video":0}` to
    skip unnecessary multimodal profiling and encoder reservations
  - for image-only workloads, set `--limit-mm-per-prompt {"audio":0}`
  - for throughput-oriented serving, `--async-scheduling` is recommended
  - for benchmark runs, disable prefix caching with
    `--no-enable-prefix-caching` to get more consistent measurements
  - for Gemma 4 thinking/tool-calling server flows, pair
    `--reasoning-parser gemma4`, `--tool-call-parser gemma4`,
    `--enable-auto-tool-choice`, and an appropriate Gemma 4 chat template
  - prefer a model-bundled `chat_template.jinja` when the checkpoint ships
    one; `tools/gemma4_server_smoke.py` now auto-resolves that first for
    `--mode tool`
- The current validated Gemma 4 local smoke workflow on Strix Halo is:
  - use `google/gemma-4-E2B-it` or `google/gemma-4-31B-it`
  - render the prompt with the checkpoint's tokenizer chat template for
    text-only smokes; the tracked tool is `tools/gemma4_text_smoke.py`
  - reserve `AutoProcessor.apply_chat_template` for multimodal Gemma 4 smokes
  - run vLLM in text-only mode with
    `limit_mm_per_prompt={"image": 0, "audio": 0, "video": 0}`
  - keep `enforce_eager=True` for the current local smoke path
  - expect the 31B instruction-tuned checkpoint to emit an empty thought block
    prefix when thinking is disabled, matching the upstream Gemma 4 model card
- The `google/gemma-4-26B-A4B-it` local ROCm lane is now validated for the
  repo-owned basic text/basic-server workflow:
  - the 2026-04-17 reference-host run of the current tracked lane completed
    successfully for both
    `vllm.gemma4.26b-a4b.text.basic` and
    `vllm.gemma4.26b-a4b.server.basic`
  - the 2026-04-20 rebuilt installed stack revalidated the same two promoted
    scenarios against `google/gemma-4-26B-A4B-it` through the runtime cache
    binding;
    the text scenario passed in `109.092445` seconds, and the server scenario
    passed in `201.40131` seconds
  - the current validated shape is still the constrained text-only lane:
    `--limit-mm-per-prompt {"image":0,"audio":0,"video":0}`,
    `--max-model-len 128`, `--max-num-batched-tokens 32`, and
    `--gpu-memory-utilization 0.75`
  - the passing host logs show the split that matters:
    `ROCM_AITER_UNIFIED_ATTN` for attention, successful import of AITER's JIT
    helper from `~/.aiter/jit/module_aiter_core.so`, and
    `Using TRITON backend for Unquantized MoE`
  - the tracked outputs on that passing lane are now concrete:
    `tools/gemma4_text_smoke.py` returned `These are exactly five words.`, and
    `tools/gemma4_server_smoke.py --mode basic` returned
    `Deep blue waves crash endlessly.`
  - the repo-owned basic text/server helpers still default to
    `enforce_eager=True` / `--enforce-eager` as a conservative
    correctness/isolation choice. The separate tracked
    `vllm.gemma4.26b-a4b.text.compiled` probe now validates that the 26B-A4B
    offline text path can run with torch.compile and CUDAGraph after the
    Triton `AttrsDescriptor.__repr__` repair
  - `tools/gemma4_server_smoke.py` now uses a `420`-second startup budget for
    this lane because cold `google/gemma-4-26B-A4B-it` server loads on the
    reference host can exceed both the earlier `180`-second default and a
    `300`-second budget when checkpoint loading is slow
  - the 2026-04-19 MoE backend probes keep the maintained MoE lane on
    Triton: the automatic/default server probe and the forced
    `--moe-backend triton` probe both passed with
    `Using TRITON backend for Unquantized MoE`; the forced
    `--moe-backend aiter` probe failed during model construction with
    `ValueError: ROCm AITer MoE backend is not available for this configuration`
  - `tools/gemma4_server_smoke.py` now launches vLLM in its own process group
    and tears down that whole group on exit; an older helper revision could
    leave an orphaned `VLLM::EngineCore` holding roughly `89 GiB` of VRAM
    after an otherwise successful basic-server smoke
  - the reusable host-side validation path is now split cleanly:
    - rebuild and reinstall with `tools/amerge`
    - run tracked validations with `tools/run_inference_scenarios.py`
  - `tools/run_inference_scenarios.py` now logs `amd-smi process -G --json`
    before and after `vllm` scenarios when available, and fails a `vllm`
    scenario early if a preexisting stale `VLLM::EngineCore` is already
    squatting on VRAM, so the failure mode is explicit instead of surfacing
    later as a generic `gpu_memory_utilization` startup error
  - before the self-hosted rebuild, leaving `video` implicit in
    `--limit-mm-per-prompt` was enough to send vLLM back into multimodal warmup
    on this host and reproduce the older GPU memory-access fault during engine
    initialization
  - the questioned carries are now split cleanly by evidence:
    - keep the AITER fused-MoE experiment guards:
      `python-amd-aiter-gfx1151/0003-fused-moe-unknown-gfx-falls-back-to-2stage.patch`,
      `python-amd-aiter-gfx1151/0004-moe-tuner-skips-missing-1stage-asm-metadata.patch`,
      and
      `python-amd-aiter-gfx1151/0005-ck-moe-normalizes-zero-splitk-and-forwards-stage2.patch`;
      on 2026-04-20, package-local tests passed `10 passed`, including
      unknown-gfx fallback, missing 1-stage ASM metadata handling, and
      no-split normalization plus stage-2 `splitk` forwarding
    - keep the split RDNA header carries:
      `python-amd-aiter-gfx1151/0001-gfx1151-rdna35-header-compat.patch`
      for the `vec_convert.h` gfx11 packed-op fallbacks, and
      `python-amd-aiter-gfx1151/0006-rdna35-hip-reduce-wave32-dpp-compat.patch`
      for the broader `hip_reduce.h` wave32/DPP rewrite
    - keep the gfx1x AITER support plus Gemma 4
      `ROCM_AITER_UNIFIED_ATTN` override in
      `python-vllm-rocm-gfx1151/0016-rocm-refresh-local-carry-for-vllm-0.20.0.patch`
      because the validated lane still depends on that backend selection.
      Superseded for the 0.30.0 package source: both were dropped at 0.30.0,
      so Gemma 4 selects upstream `TRITON_ATTN`; see the package README and
      the [W2A record](#2026-09-29-w2a-vllm-0300-validation-of-record).
    - keep the broader fused-MoE default-policy carry dropped: the
      2026-04-17 reference-host rerun faulted the GPU as soon as that policy
      forced the AITER CK 2-stage fused-MoE path without an explicit runtime
      override
    - drop the earlier
      `python-vllm-rocm-gfx1151/0010-rocm-pad-gemma4-moe-intermediate-for-aiter.patch`
      carry from the maintained package story: once the fused-MoE default
      policy was gone, the passing host lane no longer exercised AITER MoE at
      all, so the padding fix was a dormant carry rather than part of the
      validated default
  - the repo keeps a reproducible two-step handoff for this lane:
    - `tools/amerge run python-amd-aiter-gfx1151 python-vllm-rocm-gfx1151`
    - `python tools/run_inference_scenarios.py --scenario vllm.gemma4.26b-a4b.text.basic --scenario vllm.gemma4.26b-a4b.server.basic --model-path google/gemma-4-26B-A4B-it=/absolute/path/to/google/gemma-4-26B-A4B-it`
    - logs land under ignored `docs/worklog/amerge/<plan-id>/`
      and `docs/worklog/inference-runs/<timestamp>/` directories so the
      follow-up loop does not depend on copy-pasted terminal output
- The tracked Gemma 4 / vLLM scenario matrix now includes the usage surfaces
  from the official vLLM Gemma 4 recipe:
  - basic chat, reasoning, tool calling, tool calling with thinking,
    structured output, structured output with thinking, benchmark-lite, and a
    full-feature text-only server smoke for `google/gemma-4-E2B-it`
  - multimodal image, multi-image, dynamic-resolution image, audio, video, and
    multimodal-tool server smokes for `google/gemma-4-E2B-it`
  - compiled-path probes for `google/gemma-4-E2B-it`,
    `google/gemma-4-31B-it`, and `google/gemma-4-26B-A4B-it`
  - forced Triton and forced AITER FlashAttention attention-backend probes for
    `google/gemma-4-E2B-it`
  - forced Triton, automatic, and forced AITER MoE backend probes for
    `google/gemma-4-26B-A4B-it`
  - tiny and real-model TorchAO probes
- Scenario selection now treats `tags = ["exploratory"]` as opt-in for broad
  selections. `python tools/run_inference_scenarios.py --engine vllm` skips
  the exploratory multimodal, compiled-path, forced-kernel, and real-model
  TorchAO probes by default; use `--include-exploratory` with any broad or
  `--tag` selector, or use explicit `--scenario` selectors, when deliberately
  running those investigations.
- The newly tracked recipe, compiled, MoE-backend, multimodal, and real-model
  TorchAO scenarios are not all new validated defaults yet. Promote any
  remaining exploratory lane only after a reference-host run records the exact
  model binding, backend split, warning surface, and logs under
  `docs/worklog/inference-runs/`.
- The next Gemma 4 live-validation order is intentionally staged:
  non-exploratory broad `vllm` scenarios first, then `compiled-probe`
  scenarios to answer the eager-mode question, MoE backend probes after that,
  and finally real-model TorchAO plus multimodal exploratory scenarios. The
  first compiled, MoE, TorchAO, forced-attention, and representative
  multimodal decisions are now recorded; keep the remaining multimodal modes
  exploratory until each mode has its own reference-host pass.
- The 2026-04-19 Gemma 4 broad vLLM pass is recorded but not promotable as a
  default server matrix:
  - passed:
    `vllm.gemma4.26b-a4b.text.basic`,
    `vllm.torchao.tiny.prepare`, and `vllm.torchao.tiny.generate`
  - `vllm.gemma4.26b-a4b.text.basic` produced
    `These are exactly five words.` and selected
    `ROCM_AITER_UNIFIED_ATTN` plus `Using TRITON backend for Unquantized MoE`
  - `vllm.gemma4.26b-a4b.server.basic` timed out after the helper's
    300-second startup budget while still loading safetensors checkpoint
    shards; no stale `VLLM::EngineCore` process remained afterward
  - the helper startup budget was then raised to 420 seconds, and the later
    26B-A4B MoE server probes reached readiness and completed within that
    budget
  - every non-exploratory `google/gemma-4-E2B-it` server scenario failed
    during server/AsyncLLM initialization with a ROCm GPU memory-access fault;
    this was later retired by the 2026-04-20 self-hosted rebuild revalidation
  - an isolated E2B server basic rerun reproduced the same fault before the
    rebuild, while a direct offline eager E2B text smoke passed and returned
    `The quick brown fox jumps.`
  - an explicit pre-rebuild `--attention-backend TRITON_ATTN` E2B server probe
    proved vLLM selected `Using TRITON_ATTN backend` and still hit the same GPU
    memory-access fault, so the stale-stack E2B server fault was not explained
    by AITER unified attention alone
  - a later explicit `--attention-backend ROCM_AITER_FA` E2B server probe on
    2026-04-20 failed earlier than the Triton-attention probe: vLLM rejected
    `AttentionBackendEnum.ROCM_AITER_FA` with `compute capability not
    supported` in 25.068717 seconds, so AITER FlashAttention remains a tracked
    feasibility blocker rather than a runnable fault-isolation lane
  - a representative exploratory multimodal probe,
    `vllm.gemma4.e2b.server.image`, failed on 2026-04-19 before any image
    request was sent: the server selected `ROCM_AITER_UNIFIED_ATTN`, loaded
    weights, initialized the encoder cache with an image budget, profiled 29
    maximum-size image items, and then hit the same ROCm GPU memory-access
    fault during engine initialization
- The 2026-04-20 rebuilt-stack E2B server revalidation retires the old
  server/AsyncLLM initialization fault:
  - `vllm.gemma4.e2b.server.basic` passed in `45.623171` seconds with
    `--enforce-eager`, text-only multimodal limits, `ROCM_AITER_UNIFIED_ATTN`,
    and `basic_ok`
  - `vllm.gemma4.e2b.server.attn-triton` passed in `44.833574` seconds with
    explicit `--attention-backend TRITON_ATTN`, text-only multimodal limits,
    `Using TRITON_ATTN backend`, and `basic_ok`
  - the forced Triton-attention pass also revalidates the carried large-head
    Triton unified-attention tile reduction as the current accepted guard for
    the gfx1151 64 KiB LDS overflow
  - `vllm.gemma4.e2b.server.image` passed in `59.030087` seconds with
    `ROCM_AITER_UNIFIED_ATTN`, encoder-cache profiling, a completed
    multi-modal warmup in `0.493s`, an HTTP 200 image request, response text
    `Solid bright blue color.`, and `image_ok`
  - the image scenario required a smoke-helper fix, not a package-runtime
    patch: the embedded PNG data URL was corrupt, and image caption validation
    needed to accept a nonempty descriptive caption instead of reusing the
    exact-five-word text smoke assertion
  - only the image-input E2B multimodal path is represented by this pass; keep
    multi-image, dynamic image, audio, video, and multimodal-tool scenarios
    exploratory until each has its own run
- The 2026-04-20 compiled-path revalidation keeps eager mode as the supported
  Gemma 4 helper default for E2B, but no longer for every Gemma 4 checkpoint:
  - the pre-repair host Triton package lacked
    `AttrsDescriptor.__repr__`, causing torch.compile / Inductor generated
    Python to contain an invalid angle-bracket object repr and fail with
    `SyntaxError`
  - this branch fixed the package renderer so the recipe's Triton sed patch is
    present in `packages/python-triton-gfx1151/PKGBUILD`; after rebuilding and
    installing `python-triton-gfx1151`, the normal compiled probes no longer
    need a temporary runtime shim
  - `makepkg -C -o --noconfirm` now validates the generated PKGBUILD's
    prepare-time patch application and the prepared source contains
    `AttrsDescriptor.__repr__`; the full `tools/amerge run
    python-triton-gfx1151` publish/install path still requires operator sudo
  - compiled-lane revalidation must use fresh `VLLM_CACHE_ROOT`,
    `TORCHINDUCTOR_CACHE_DIR`, and `TRITON_CACHE_DIR` paths or explicitly clear
    the old caches; one 26B-A4B rerun reused an Apr19 Inductor artifact from
    `/tmp/torchinductor_$USER` and failed falsely with
    `mat1 and mat2 shapes cannot be multiplied (32x5376 and 2816x8192)`
  - with fresh cache roots, `vllm.gemma4.26b-a4b.text.compiled` passed on the
    reference host in `199.338261` seconds with `enforce_eager=False`,
    `ROCM_AITER_UNIFIED_ATTN`, `Using TRITON backend for Unquantized MoE`,
    torch.compile, and CUDAGraph capture; the output was
    `These are exactly five words.`
  - the same run showed `torch.compile took 26.77 s in total`, graph capture
    completed, and the model generated the expected basic smoke output, so the
    26B-A4B offline text lane can be treated as compiled-capable after the
    Triton `AttrsDescriptor.__repr__` repair
  - with fresh cache roots, `vllm.gemma4.e2b.text.compiled` no longer failed
    with the old SyntaxError: it initialized in `507.662803` seconds, selected
    `ROCM_AITER_UNIFIED_ATTN`, spent `427.27 s` in torch.compile, captured
    graphs, reached `generation_ok`, then generated corrupted non-ASCII text
    (`docked calcS ...`) and failed the basic smoke assertion
  - with a temporary `AttrsDescriptor.__repr__` shim, the E2B compiled +
    cudagraph path got through `torch.compile` and CUDAGraph capture but
    generated corrupted text, so it is not promotable
  - with the same shim and CUDAGraph disabled, the E2B compiled path faulted
    the GPU during initialization/warmup
  - do not remove eager mode for `google/gemma-4-E2B-it`; the
    E2B compiled path still generates invalid text after the Triton repair.
    Superseded on 2026-09-29: the corruption came from the vLLM 0.19
    `ROCM_AITER_UNIFIED_ATTN` path, which the 0.30.0 package source no longer enables, and
    the strengthened `vllm.gemma4.e2b.text.compiled` probe passed on vLLM
    0.30.0 in the W2A build root, not on the host; see the
    [W2A record](#2026-09-29-w2a-vllm-0300-validation-of-record). The smoke
    lanes still default to eager.
  - `vllm.gemma4.31b.text.compiled` passed on 2026-04-20 with fresh cache roots
    against `google/gemma-4-31B-it`
    in `382.161305` seconds with `enforce_eager=False`,
    `ROCM_AITER_UNIFIED_ATTN`, `torch.compile took 55.14 s in total`, graph
    capture in 103 seconds, and output `I have written five words.`, so the
    dense 31B instruction-tuned checkpoint is compiled-capable on the current
    installed Triton/vLLM stack
- The 2026-04-19 26B-A4B MoE backend investigation confirms that the current
  package should stay on Triton for sparse MoE execution:
  - `vllm.gemma4.26b-a4b.server.moe-auto` passed in `288.508121` seconds with
    the default backend selection, `ROCM_AITER_UNIFIED_ATTN`, and
    `Using TRITON backend for Unquantized MoE`
  - `vllm.gemma4.26b-a4b.server.moe-triton` passed in `344.765496` seconds
    with explicit `--moe-backend triton`, `ROCM_AITER_UNIFIED_ATTN`, and
    `Using TRITON backend for Unquantized MoE`
  - `vllm.gemma4.26b-a4b.server.moe-aiter` failed in `24.091119` seconds
    before weight loading with
    `ValueError: ROCm AITer MoE backend is not available for this configuration`
  - do not restore the broader fused-MoE default-policy carry or the dormant
    Gemma 4 AITER MoE padding carry on the basis of the current evidence
- The first Qwen3.5 hybrid-attention/GDN package-carry reconciliation is now
  represented in `python-vllm-rocm-gfx1151`.
  - `0010-rocm-support-qwen35-hybrid-gdn.patch` carries the missing vLLM-side
    pieces from Blackcat Informatics' advisory lane: AMD-restricted FLA
    autotune grids, float32 GDN exponent operands, GDN warmup at `T=64`, hybrid
    block-size realignment after ROCm platform updates, and hybrid
    full-attention fallback away from AITER attention
  - the imported warmup note's `qwen3_next.py` path is stale for vLLM 0.19.1;
    the maintained patch applies the guard in
    `vllm/model_executor/layers/mamba/gdn_linear_attn.py`
  - no new `python-amd-aiter-gfx1151` patch is currently carried for the
    advisory unified-attention tile note because the installed AITER source
    already uses a safer `min(64, triton.next_power_of_2(block_size))` tile
    expression
  - unprivileged `tools/amerge build -y python-vllm-rocm-gfx1151` completed
    for pkgrel `0.19.0.r8.d20260317.gad42886-26`, producing
    `python-vllm-rocm-gfx1151-0.19.0.r8.d20260317.gad42886-26-x86_64.pkg.tar.zst`;
    `pytest packages/python-vllm-rocm-gfx1151/tests -q` then passed against
    the freshly populated `pkg/` tree
  - after the v0.19.1 upstream refresh,
    `tools/amerge build -y python-vllm-rocm-gfx1151` completed for pkgrel
    `0.19.1.r8.d20260317.gad42886-1`, producing
    `python-vllm-rocm-gfx1151-0.19.1.r8.d20260317.gad42886-1-x86_64.pkg.tar.zst`;
    `pytest packages/python-vllm-rocm-gfx1151/tests -q` and
    `pytest tests packages/python-vllm-rocm-gfx1151/tests -q` passed against
    the freshly populated `pkg/` tree
  - the simplified native package lane is now installed as
    `python-vllm-rocm-gfx1151 0.19.1-2`; treat earlier Gemma 4 and Qwen
    scenario results as accepted evidence only when this file, the package
    README, or tracked scenarios record post-rebuild validation for the
    current installed stack
  - after pkgrel `-26` was installed, the existing Gemma 4 26B-A4B
    installed-host lane still passed with the package:
    `vllm.gemma4.26b-a4b.text.basic` passed in `195.710255` seconds, and
    `vllm.gemma4.26b-a4b.server.basic` passed in `309.115382` seconds against
    the older local cache binding for `google/gemma-4-26B-A4B-it`;
    the logs selected `ROCM_AITER_UNIFIED_ATTN`, imported AITER's JIT helper,
    used `Using TRITON backend for Unquantized MoE`, and ended with no
    running GPU processes detected
  - the old non-GGUF checkpoint blocker is cleared by the `<host HF cache root>`
    cache move: use `Qwen/Qwen3.5-0.8B` for tiny Qwen3.5 hybrid/GDN smoke
    coverage and `Qwen/Qwen3.6-35B-A3B` for the main Qwen MoE/shared-expert
    lane
  - tracked Qwen scenarios now exist:
    `vllm.qwen3_5.0_8b.text.basic`,
    `vllm.qwen3_5.0_8b.text.compiled`, and
    the retained small FP8 safetensors and Qwen3.6 NVFP4 quantization probes
  - `vllm.qwen3_5.0_8b.text.basic` failed on 2026-04-19 after model loading
    with a ROCm GPU memory-access fault. The failure is now localized past GDN
    warmup, GDN prefill/recurrent kernels, full-attention kernels,
    decoder-layer execution, model forward, logits computation, and
    hidden-state indexing.
  - the Qwen3.5 0.8B fault has a standalone sampler repro: vLLM's Triton
    `apply_top_k_top_p` filter faults on ROCm/gfx1151 for logits shaped
    `(32, 248320)` with top-k enabled and top-p `0.9`, while vLLM's existing
    PyTorch fallback completes on the same tensor.
  - `python-vllm-rocm-gfx1151` pkgrel `-27` now carries
    `0011-rocm-avoid-triton-topk-topp-sampler.patch`, routing ROCm
    top-k/top-p filtering through that PyTorch fallback. `tools/amerge build
    python-vllm-rocm-gfx1151` produced pkgrel `-27`; using that built package
    payload on `PYTHONPATH`, the standalone `(32, 248320)` sampler repro
    completed and `vllm.qwen3_5.0_8b.text.basic` passed against the
    `<host HF cache root>` Qwen3.5 snapshot in 42.948777 seconds. After installing
    pkgrel `-27`, the installed-host rerun passed in `42.52507` seconds.
  - after the self-hosted rebuild, `vllm.qwen3_5.0_8b.text.basic` passed
    again on 2026-04-20 in `72.408359` seconds with `enforce_eager=True`,
    `Using Triton/FLA GDN prefill kernel`, `Using ROCM_ATTN backend`,
    `generation_ok`, output `Ready.`, and `basic_ok`
  - the new exploratory `vllm.qwen3_5.0_8b.text.compiled` scenario passed on
    2026-04-20 in `114.935893` seconds with fresh compile caches,
    `enforce_eager=False`, `Using Triton/FLA GDN prefill kernel`,
    `Using ROCM_ATTN backend`, `torch.compile took 30.89 s in total`, graph
    capture in 7 seconds, output `Ready.`, and `basic_ok`; the Qwen3.5 text
    smoke therefore does not require eager mode under the current installed
    stack
  - the Qwen3.5 compiled run still logged
    `Cannot use ROCm custom paged attention kernel, falling back to Triton implementation`
    and the underlying `operation scheduled before its operands` diagnostic;
    because the run completed and generated the expected output, keep that as
    a non-fatal fallback marker for this lane
  - The earlier Qwen3.6 FP8 MoE blocker remains useful historical evidence, but
    that checkpoint is no longer the retained cache fixture. Use the small FP8
    safetensors probe for ongoing local FP8 support checks. The MoE blocker
    never applied to that dense probe: on 2026-09-29,
    `vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors` passed on vLLM 0.30.0 in the
    W2A build root through the dense block-FP8 Triton kernel; see the
    [W2A record](#2026-09-29-w2a-vllm-0300-validation-of-record).
  - The 2026-04-20 rebuilt-stack control for `Qwen/Qwen3.6-35B-A3B` passed
    unquantized with AITER disabled, `--max-num-batched-tokens 32`, and
    `--gpu-memory-utilization 0.9`; the tracked scenario completed in
    `85.054242` seconds and generated `ready`. Treat this as the current
    same-family control when comparing FP8-specific failures.
  - the new compiled same-family control
    `vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-compiled` passed on
    2026-04-20 in `147.699736` seconds with fresh compile caches,
    `enforce_eager=False`, `Using Triton/FLA GDN prefill kernel`,
    `Using TRITON backend for Unquantized MoE`, `Using ROCM_ATTN backend`,
    `torch.compile took 22.75 s in total`, graph capture in 6 seconds, output
    `ready`, and `basic_ok`
  - the Qwen3.6 compiled control still logged the same non-fatal
    `Cannot use ROCm custom paged attention kernel, falling back to Triton implementation`
    marker and underlying `operation scheduled before its operands`
    diagnostic seen in the smaller Qwen3.5 compiled probe; because generation
    completed, this remains a fallback diagnostic rather than a blocker for the
    tracked Qwen unquantized controls
  - The forced-AITER Qwen3.6 FP8 path is also blocked. The rebuilt installed
    stack selected `Using AITER Fp8 MoE backend` on 2026-04-20, then failed
    during `aiter.jit.module_quant` compilation with
    `aiter_meta/csrc/include/opus/opus.hpp:3001:24: error: unknown type name
    'mfma_adaptor'`; the tracked expected-failure scenario completed in
    `54.760926` seconds by asserting that failure mode.
  - `python-amd-aiter-gfx1151` carries the package-side header compatibility
    needed to reach the current forced-AITER Qwen3.6 FP8 blocker:
    `0006-rdna35-hip-reduce-wave32-dpp-compat.patch` keeps the shipped
    `aiter_hip_common.h` include, the package-local tests pass, and the
    installed package's `aiter_meta/csrc/include/hip_reduce.h` no longer
    references `hip_compat.h`.
  - The first AITER gfx1151 MFMA/WMMA root-cause pass found that `gfx1151`
    defines `__GFX11__` and `__gfx1151__`, while AITER's `opus.hpp` defines
    `mfma_adaptor` only for `__GFX9__` device builds and chooses that default
    for every non-`__gfx1250__` target. AITER's alternate `wmma_adaptor` path
    is not a narrow fix: a standalone compile probe showed the relevant
    gfx1250 FP8 WMMA builtin is rejected for gfx1151 with `needs target
    feature gfx1250-insts`. Treat Qwen3.6 FP8 MoE as a documented follow-up,
    not a merge blocker for the Gemma 4 branch.
  - The deeper upstream pass did not find a small upstream gfx11
    `mfma_adaptor` carry to backport. AITER v0.1.12 release notes list OPUS
    migration work and RDNA registration/config selection for gfx1150/1151,
    but the prebuilt kernel support in that release remains gfx942/gfx950, and
    the installed OPUS header still has only the gfx9 MFMA adaptor and gfx1250
    WMMA adaptor choices for this code path. Treat a gfx11 OPUS FP8 adaptor as
    new kernel feature work unless upstream lands it.
  - Quantization-lane coverage now includes the retained small FP8 safetensors
    probe `vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors` and the retained
    GPTQ Int4 safetensors probe
    `vllm.qwen3_5.35b-a3b-gptq-int4.text.basic`, plus the Qwen3.6 NVFP4 probe
    `vllm.qwen3_6.35b-a3b-nvfp4.text.unsupported-rocm-gfx1151`.
  - The RedHatAI Qwen3.6 NVFP4 probe is expected to fail on ROCm/gfx1151 with
    `modelopt_fp4 quantization is currently not supported in rocm.` The
    checkpoint is ModelOpt NVFP4, so the scenario uses `modelopt_fp4` and fails
    in the local vLLM ROCm platform quantization gate before Petit NVFP4 backend
    selection is relevant. Petit is not a current gfx1151 answer: its published
    support target is AMD CDNA2/CDNA3, so it is useful evidence for MI-class
    hardware, not a Strix Halo/RDNA 3.5 package patch.
- The tracked host-side follow-up helper for OpenAI-compatible server smokes is
  now `tools/gemma4_server_smoke.py`.
  - `--mode basic` launches
    `python -m vllm.entrypoints.cli.main serve` from the active interpreter
    and sends a plain `/v1/chat/completions` request, so the smoke does not
    depend on interactive-shell `PATH` setup
  - for the current `google/gemma-4-26B-A4B-it` validation lane, the helper
    now
    defaults `--max-model-len` to `128`,
    `--max-num-batched-tokens` to `32`, and
    `--limit-mm-per-prompt` to `{"image":0,"audio":0,"video":0}` so the
    repo-owned smoke stays on the intended text-only path
  - `--mode reasoning` adds `--reasoning-parser gemma4` and sends
    `chat_template_kwargs={"enable_thinking": true}` plus
    `skip_special_tokens=false` in the OpenAI-compatible request body
  - the helper now defaults `--max-model-len` to `1024` for `reasoning` and
    `tool` modes; the earlier `512`-token default was enough for plain chat
    but truncated Gemma 4 reasoning before the parser could finish
  - `--mode tool` adds `--tool-call-parser gemma4`,
    `--reasoning-parser gemma4`, `--enable-auto-tool-choice`, and a Gemma 4
    chat template resolved from the local checkpoint when available or
    otherwise required explicitly via `--chat-template`, then validates both
    the initial tool call and the follow-up tool response round trip
- An earlier reference-host pass verified three OpenAI-compatible Gemma 4
  server flows with `google/gemma-4-E2B-it`. A 2026-04-19 broad matrix then
  reproduced the now-retired server/AsyncLLM GPU memory-access fault before
  those flows could be promoted as maintained defaults:
  - basic chat completion passed with the helper's default `--max-model-len 512`
  - reasoning parsing passed with `--mode reasoning`, `--reasoning-parser gemma4`,
    `skip_special_tokens=false`, and `--max-model-len 1024`; the returned
    OpenAI message now splits cleanly into `message.reasoning` and
    `message.content`
  - tool-calling passed with `--mode tool`, `--reasoning-parser gemma4`,
    `--tool-call-parser gemma4`, `--enable-auto-tool-choice`, and a compatible
    Gemma 4 chat template; the first response returns a `get_weather` tool
    call and the follow-up tool response round trip returns a normal assistant
    answer
- The tracked TorchAO-dependent validation tool is now
  `tools/torchao_vllm_smoke.py`.
  - `--prepare-only` builds a tiny local Llama checkpoint, reloads it through
    `transformers.TorchAoConfig(Int8WeightOnlyConfig(version=2))`, and saves a
    TorchAO-serialized safetensors checkpoint without needing a tokenizer or
    network download.
  - the full mode has now passed on the reference host: it first runs a raw
    GPU `copy_` probe that mirrors vLLM's TorchAO weight-loading contract, then
    loads the same local checkpoint through vLLM with `skip_tokenizer_init=True`
    and generates from raw `prompt_token_ids`, which exercises the serialized
    TorchAO path rather than the BF16 Gemma path.
  - keep the helper checkpoint in bfloat16. The first failing helper variant
    serialized TorchAO weights with `dtype=torch.float32`, while vLLM's
    destination tensors were created with `dtype=torch.bfloat16`; TorchAO
    treats that dtype as part of tensor metadata and rejects `copy_` before
    vLLM reaches model init.
  - the helper now also has a real-model path:
    `--source-model <model-id-or-path>` loads the source in BF16, applies
    TorchAO int8 weight-only quantization only to the Gemma 4 language model,
    saves TorchAO safetensors plus processor or tokenizer files, and runs a
    tokenizer-backed vLLM generation pass; use `--dry-run` first to inspect
    the chosen quantized output directory and execution mode.
  - keep the real-model serialized path language-only. Full-model TorchAO
    serialization quantizes HF-managed multimodal tower weights such as
    `vision_tower.patch_embedder.input_proj.weight`; vLLM instantiates those
    towers as plain HF parameters, so loading an `Int8Tensor` there fails
    during `copy_` with
    `AttributeError: 'Tensor' object has no attribute 'tensor_data_names'`.
    The helper now writes those multimodal weights as BF16 `Tensor` entries
    while keeping language projection weights as TorchAO `Int8Tensor` entries.
  - the helper also supports `--online-quantization` with `--source-model`;
    that path serves the source model directly and passes the same TorchAO
    int8 weight-only config through vLLM `hf_overrides`, so it avoids writing a
    serialized quantized checkpoint.
  - the helper can classify the two known warning markers on TorchAO/vLLM
    paths, but the currently committed classifier is only a support surface;
    live warning conclusions still need to come from a real host run log.
  - after the self-hosted rebuild, the tracked tiny TorchAO scenarios passed
    on 2026-04-20: `vllm.torchao.tiny.prepare` in `4.86572` seconds and
    `vllm.torchao.tiny.generate` in `21.412559` seconds. The generate run
    recorded `prepare_ok`, `copy_probe_ok`, `quantization=torchao`,
    `llm_init_ok`, `generation_ok`, and the expected warning markers.
  - do not treat `--execution-mode compiled` as validated for TorchAO yet. A
    direct tiny TorchAO run with `--execution-mode compiled` still initialized
    vLLM with `quantization=torchao` and `enforce_eager=True`; vLLM disabled
    torch.compile and CUDAGraphs for that quantization path, so eager remains
    effectively required unless a lower-level vLLM/TorchAO change removes that
    forced eager behavior.
- `llama.cpp-hip-gfx1151` uses `aur/llama.cpp-hip` as the authoritative
  baseline reference.
- `llama.cpp-vulkan-gfx1151` currently uses `aur/llama.cpp-vulkan-bin` as the
  closest backend-specific reference until a maintained source-build Vulkan
  package exists.
- Lemonade is intentionally customized so:
  - `llamacpp:rocm` and `llamacpp:vulkan` are packaged system-managed backends
  - `llamacpp:cpu` remains Lemonade-managed and downloadable
  - `llamacpp:system` is removed from this custom variant
  - the refreshed backend table identifies the packaged backends explicitly as:
    - `System llama-server-hip-gfx1151 llama.cpp b8911`
    - `System llama-server-vulkan-gfx1151 llama.cpp b8911`

## Known Deferred Follow-up Work

- `python-flydsl-gfx1151`
  - blocked on the current `rocm-llvm-gfx1151` MLIR development surface being
    insufficient for downstream FlyDSL packaging
- package hygiene
  - remove remaining embedded build-path leakage where still present in
    PyTorch and vLLM
  - convert remaining scripted source edits into durable patch files where
    practical
- vLLM HIP `CMAKE_ARGS` flag-forwarding follow-up
  - the post-rebuild `shlex.split(CMAKE_ARGS)` probe no longer reproduces the
    earlier gfx1151 `csrc/sampler.hip` compiler failure
  - on 2026-04-20, a focused `makepkg -ef --noarchive --nocheck` run with a
    nested quoted `CMAKE_HIP_FLAGS` value containing `--offload-arch=gfx1151`,
    `-mllvm -amdgpu-function-calls=false`,
    `-mllvm -amdgpu-early-inline-all=true`, and `-famd-opt` completed
    successfully and produced the vLLM wheel/package directory
  - keep the committed direct `CFLAGS`/`CXXFLAGS`/`HIPFLAGS` forwarding patch;
    treat quoted `CMAKE_ARGS` parsing as optional build plumbing, not as a
    retained runtime-finding patch
- vLLM/TorchAO follow-up
  - the reference host is now on the local
    `python-torchao-rocm-gfx1151 0.17.0` package, and `import torchao` is
    warning-free aside from an upstream Python `SyntaxWarning` in
    `torchao/quantization/quant_api.py`
  - the first real TorchAO-dependent validation path has now passed on the
    reference host via `tools/torchao_vllm_smoke.py`, including the raw GPU
    `copy_` probe and the vLLM `quantization="torchao"` load/generate path
  - warning investigation completed on 2026-04-19:
    `Stored version is not the same as current default version` comes from
    TorchAO config deserialization with stored version 2 while the current
    `Int8WeightOnlyConfig` default is version 1; version 2 remains required
    for the serialized safetensors path, so this warning is expected with
    TorchAO 0.17.0 unless upstream changes the default
  - warning investigation completed on 2026-04-19:
    `Cannot use ROCm custom paged attention kernel, falling back to Triton implementation`
    is emitted by vLLM only when its ROCm custom paged-attention selector
    rejects a shape/configuration; it was not present in the Gemma 4 E2B
    online TorchAO run, which selected `ROCM_AITER_UNIFIED_ATTN`
  - real-model TorchAO validation now has two tracked outcomes:
    `vllm.gemma4.e2b.torchao.online-real-model` passed after the self-hosted
    rebuild on 2026-04-20 in `58.446559` seconds with
    `using_online_source_model`, `quantization=torchao`, `enforce_eager=True`,
    `ROCM_AITER_UNIFIED_ATTN`, 10.62 GiB model-loading memory, `llm_init_ok`,
    and `generation_ok`; the serialized
    `vllm.gemma4.e2b.torchao.real-model` scenario passed on 2026-04-21 in
    `76.655479` seconds with `prepare_real_ok`, `skip_quantized_modules`,
    `quantized_patterns`, `quantization=torchao`, `enforce_eager=True`,
    `llm_init_ok`, and `generation_ok`.
  - keep TorchAO version checks metadata-only on generic vLLM startup paths so
    broken optional host TorchAO packages do not emit warning noise during
    unrelated CLI or server flows
  - keep the merged
    `0008-torchao-startup-stays-lazy.patch` valid as a multi-hunk patch; it
    now carries both the metadata-only version check path and the
    quantization-registry lazy import, and an earlier malformed carry variant
    broke real `quantization="torchao"` config verification with
    `NameError: find_spec`
  - keep the merged `0009-cli-startup-stays-runtime-light.patch` unless
    upstream makes the generic startup path import-clean on its own; it keeps
    plain `vllm --help` off the benchmark tree, the OpenAI `chat_utils`
    tool-call path, Transformers-backed `arg_utils` helpers, and the heavy
    `serve`/`launch`/`run-batch` runtime imports unless the user actually
    selected those flows
  - keep package patch application idempotent across reused `src/` trees as
    well; repeated `makepkg -f` runs during this lane left partially patched
    trees behind and caused `prepare()` to fail when a file-adding patch was
    reapplied without per-patch state
- Lemonade presentation polish
  - keep the backend table explicit about packaged ROCm/Vulkan backends after
    each relevant package rebuild
- benchmarking
  - benchmark this stack against `aur/rocm-gfx1151-bin`
  - revisit whether every maintained local optimization still earns its cost

## Repository Status

This repo is now the canonical source for:

- package definitions
- package policy
- local patch carry
- maintainer documentation
- the local pacman repo workflow

Historical draft packaging trees are reference inputs only, not authoritative
sources.
