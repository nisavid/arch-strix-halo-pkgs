# Local Repo Usage

This repo is meant to produce a local pacman repository for a Strix Halo Arch
host. The local repo keeps installs, upgrades, downgrades, repairs, and smoke
validation inside the package manager instead of spreading state across manual
`pacman -U` commands and build directories.

`repo/x86_64` is the working package repo inside this checkout. It is ignored
by Git and can be missing or stale. Treat it as a build output. The published
repo, `/srv/pacman/strix-halo-gfx1151/x86_64`, is the source of truth for what
this host can install. Never sync the working repo over it: that would roll back
or remove anything published since the working repo was last brought up to date.

## The Short Version

If package archives are already present in `repo/x86_64` and nothing is published
yet, publish them all:

```bash
sudo -v
python tools/publish_pacman_repo.py --initial --sudo
```

Once a repo is published, add packages to it by name:

```bash
sudo -v
python tools/publish_pacman_repo.py --sudo <pkgname>...
```

After completing [Enable The Repo In Pacman](#enable-the-repo-in-pacman) below once, refresh metadata and install packages:

```bash
sudo pacman -Sy
paru -S rocm-gfx1151 python-vllm-rocm-gfx1151 llama.cpp-hip-gfx1151 lemonade
```

If the repo has not been built yet, build packages first with `makepkg` or
`tools/amerge`, then publish them from `repo/x86_64`. The exact pacman stanza is
below.

## Build One Package

Use normal `makepkg` workflow inside a package directory:

```bash
(cd packages/<pkgname> && makepkg -f)
```

After a build, refresh the working package repo from that package directory:

```bash
python tools/update_pacman_repo.py \
  --package-dir packages/<pkgname> \
  --repo-dir repo/x86_64 \
  --require-packagelist
```

The updater treats the current PKGBUILD's package archives as authoritative for
that package's output names while preserving unrelated packages already present
in `repo/x86_64`.

## Publish Packages

Pacman should consume a world-traversable published copy, not a checkout path in
a private home directory.

Recommended published path:

```text
/srv/pacman/strix-halo-gfx1151/x86_64
```

This path and the `strix-halo-gfx1151` pacman database basename belong to this
repo. The sibling `arch-pkgs` repo publishes to `/srv/pacman/nisavid/x86_64`;
do not use that target for Strix Halo package artifacts.

Publishing adds the packages you name and leaves everything else in the published
repo as it was. Check first, then publish:

```bash
python tools/publish_pacman_repo.py --check <pkgname>...
sudo -v
python tools/publish_pacman_repo.py --sudo <pkgname>...
```

Name every output of a split package that you want published. With `--sudo`, the
tool never asks for a password, so sign in with `sudo -v` first. Leave out both if
your user can write to the published repo and to the backup folder.

Publish only with this tool or `tools/amerge`, run any repair command on the
published folder under the same lock as shown below, and run only one `amerge` at
a time.

The tool holds a lock on the published folder from its first read to its last
comparison, so a second publish waits for the first. It works in this order and
prints each command that writes:

1. Refuse if the working repo has an older version of any published package, or
   lacks one, or if the published databases disagree with each other.
2. Back up the published repo to `/srv/pacman/strix-halo-gfx1151/backups/`. The
   databases are copied and the archives are hard-linked, so a backup on the same
   filesystem takes little space. `--backup-root` puts it elsewhere.
3. Copy the named archives to `.partial/` in the published folder and compare
   their SHA-256 checksums with the working repo's database.
4. Move the copies into place without overwriting any file.
5. Run `repo-add` on those archives only.
6. Compare both databases and the file list with the backup. Only the named
   packages may differ.

It exits with status 2 when it refuses and nothing was published, and with status
1 when a step failed after copying began. `--initial` publishes the whole working
repo and is refused once anything is published.

Older archives stay in the published repo, and backups are kept until you delete
them.

### If The Working Repo Is Behind

Bring it up to date from the published repo. This direction is safe for the
published repo:

```bash
rsync -a /srv/pacman/strix-halo-gfx1151/x86_64/ repo/x86_64/
```

Then run `tools/update_pacman_repo.py` again for each package you still want to
publish.

### If The Version Is Already Published

A published archive is never replaced, so a rebuild needs a higher `pkgrel`
before it can be published. `tools/amerge run` checks this before it builds
anything, for every package it would build, including those that `--deps`,
`--rdeps`, `--all`, and `--installed` select. Raise `pkgrel` for the packages it
names, or leave them out. To finish a run that stopped partway, use
`tools/amerge resume <short-id>` with its ID from `tools/amerge history`. A new
run would refuse the packages already published, and plain `resume` picks the
latest plan, which may be a refused one.

### Undo A Publish

Undo it package by package, so that packages published since then stay. The
earlier archives are still in the published folder. To go back to one:

```bash
cd /srv/pacman/strix-halo-gfx1151/x86_64
flock . sudo repo-add strix-halo-gfx1151.db.tar.zst <earlier-archive>
```

To remove a package that was not published before:

```bash
cd /srv/pacman/strix-halo-gfx1151/x86_64
flock . sudo repo-remove strix-halo-gfx1151.db.tar.zst <pkgname>
```

`flock` takes the same lock as the publish tool.

### If The Published Databases Are Damaged

If `repo-add` was interrupted, the published databases can be missing or disagree
with each other, and the tool refuses to publish. Restore both from the newest
backup:

```bash
cd /srv/pacman/strix-halo-gfx1151
flock x86_64 sudo cp -a backups/<newest-backup>/strix-halo-gfx1151.{db,files}* x86_64/
```

Don't restore an older backup: that would drop every package published after it.

The newest backup shows the state before the last publish, so restoring it takes
that publish back, even if what was interrupted was a later undo or removal.
`--check` passes anyway. To see which archives were added since that backup, run
this in the same folder:

```bash
diff <(ls backups/<newest-backup>) <(ls x86_64)
```

Publish those packages again. Then repeat every undo and removal made since that
backup, not only the interrupted one: the restore took them all back. The command
shows nothing if the last publish reused an archive that was already in the folder.

## Enable The Repo In Pacman

Create a pacman include file:

```bash
printf '%s\n' \
  '[strix-halo-gfx1151]' \
  'SigLevel = Optional TrustAll' \
  'Server = file:///srv/pacman/strix-halo-gfx1151/x86_64' \
  | sudo tee /etc/pacman.d/strix-halo-gfx1151.conf >/dev/null
```

Include it from `/etc/pacman.conf` if it is not already included:

```bash
grep -qxF 'Include = /etc/pacman.d/strix-halo-gfx1151.conf' /etc/pacman.conf \
  || echo 'Include = /etc/pacman.d/strix-halo-gfx1151.conf' \
  | sudo tee -a /etc/pacman.conf >/dev/null
```

Refresh package metadata:

```bash
sudo pacman -Sy
```

## Install Packages

Use ordinary package-manager commands once the repo is enabled.

Typical local-inference stack:

```bash
paru -S rocm-gfx1151 python-vllm-rocm-gfx1151 llama.cpp-hip-gfx1151 lemonade
```

Use `paru` for everyday interactive use if that is already your normal Arch
workflow. Drop to raw `pacman` when you need lower-level repair, rehearsal, or
transaction debugging.

## Refresh After A Rebuild

For a narrow post-build refresh and reinstall:

```bash
python tools/update_pacman_repo.py \
  --package-dir packages/<pkgname> \
  --repo-dir repo/x86_64 \
  --require-packagelist
sudo -v
python tools/publish_pacman_repo.py --sudo <pkgname>
sudo pacman -Sy
paru -S <pkgname>
```

Then rerun the smallest smoke test that proves the repaired package behavior.

## First Cutover From Another ROCm Stack

For an initial migration from a monolithic replacement package such as
`rocm-gfx1151-bin`:

1. Publish the full replacement closure into the local repo, with `--initial` if
   nothing is published yet.
2. Rehearse the pacman transaction against a fake root when the package closure
   or conflict set is uncertain.
3. Perform the live install from the local repo.
4. Run smoke tests immediately and record durable outcomes in the maintainer
   docs when the result changes the repo's known state.

This is the pattern used for the first successful live cutover of this stack.

## Use Amerge For Package Workflows

`amerge` plans package work, rebuilds selected source packages, refreshes
`repo/x86_64`, adds the selected packages to the published pacman repo, and
reinstalls through pacman.

Build, publish, and install selected packages:

```bash
tools/amerge run python-amd-aiter-gfx1151 python-vllm-rocm-gfx1151
```

Other common selectors:

```bash
tools/amerge run --all
tools/amerge run --installed
tools/amerge run --deps python-amd-aiter-gfx1151 python-vllm-rocm-gfx1151
tools/amerge run --rdeps python-amd-aiter-gfx1151
```

By default, explicit targets rebuild only those targets. Dependencies are used
for ordering and can be opted into with `--deps`. If no targets or selectors
are given, `amerge` prompts on a TTY and fails fast otherwise.

`run`, `publish`, and `deploy` first check that the working repo is not behind the
published repo, and stop before building or publishing anything if it is. `run`
also stops there if a selected package's version is already published. They
publish with `tools/publish_pacman_repo.py`, as described in
[Publish Packages](#publish-packages).

`run` builds roots in merge order and publishes each root immediately after a
successful build. When later selected builds need rebuilt repo outputs through
`depends` or `makedepends`, `amerge` installs the needed outputs in one
prerequisite transaction. Any remaining selected outputs are installed together
at the end.

`amerge` also sanitizes user Python environment variables such as
`PYTHONPYCACHEPREFIX`, `PYTHONSTARTUP`, `PYTHONUSERBASE`, `PYTHON_EGG_CACHE`,
and `PYTHONPATH` before running plan commands, and records that cleanup in the
step log when any were present.

### Phase-Specific Amerge Commands

```bash
tools/amerge build python-amd-aiter-gfx1151
tools/amerge publish python-amd-aiter-gfx1151
tools/amerge install python-amd-aiter-gfx1151
tools/amerge deploy python-amd-aiter-gfx1151
```

- `build` runs package builds only and does not pre-warm sudo. Use it for
  unprivileged rebuild attempts when host build dependencies are already
  installed. It does not check what is published. To deploy the result, build only
  packages whose `pkgrel` or version you raised: `publish` and `deploy` stop at the
  first package rebuilt at a version that is already published.
- `publish` refreshes the working repo for the selected package roots and adds
  their outputs to the published pacman repo.
- `install` installs selected outputs through pacman.
- `deploy` skips `makepkg`; use it after packages already exist and only the
  host-facing publish/install half remains.

`run`, `publish`, and `install` validate sudo once before step execution, keep
the sudo timestamp fresh during the plan, and execute privileged commands with
noninteractive sudo so mid-run commands fail instead of prompting.

Noninteractive install steps pass pacman's conflict-removal answer bit so
packages that intentionally conflict with an installed baseline can replace it
in the same transaction. Package metadata must still declare `conflicts` and,
for renamed or superseded packages, `replaces`.

### Preview, Resume, And Inspect Amerge Plans

Interactive runs preview the merge plan and ask for confirmation unless
`-y/--noconfirm` is given. Noninteractive runs skip the prompt and preview
unless `--preview=flat`, `--preview=tree`, or `--preview=commands` is requested.
Use the commands preview when you want to inspect the exact `makepkg`, publish,
and install commands before privileged operations. The publish command prints the
privileged commands it runs as it runs them.

```bash
tools/amerge run --preview=tree python-vllm-rocm-gfx1151
tools/amerge run --preview=commands python-vllm-rocm-gfx1151
```

Preview colors default to `--color=auto`; use `--color=always` when capturing a
colored preview and `--color=never` for plain text.

Resume and inspect retained plans:

```bash
tools/amerge resume latest
tools/amerge resume latest --skip
tools/amerge history
tools/amerge history show <short-id>
tools/amerge logs latest --path
```

`resume` refuses plans saved by older versions of `amerge` that publish by
syncing the working repo over the published one. Start a new plan instead.

`amerge history` is an alias for `amerge history list`. It renders retained
plans as a compact table with the short hex ID, local creation time, status,
command, and an elided target list. Use `amerge history show <short-id>` for
the full target list, run IDs, step status, and retained plan path. The short
hex ID is the suffix of `<plan-id>` and can also be used with `amerge resume`
and `amerge logs` when it uniquely identifies a retained plan.

Retained plan files live under `docs/worklog/amerge/<plan-id>/`:

- `plan.json`
- `state.json`
- `<run-id>.log`
- `logs/<step-id>/`
- `active.lock` for the active plan lock

State files are written through atomic replacement so interrupted runs remain
inspectable and resumable. Retained JSON timestamps are persisted in UTC and
rendered in local time for human history output.

## Run Inference Scenarios

Use the Python harness to run tracked inference scenarios serially across
`vllm`, `llama.cpp`, Lemonade, FlashAttention, Torch-MIGraphX, and other local
lanes represented in the catalog.

Run a known Gemma 4 lane with explicit model binding:

```bash
python tools/run_inference_scenarios.py \
  --scenario vllm.gemma4.26b-a4b.text.basic \
  --scenario vllm.gemma4.26b-a4b.server.basic \
  --model-path google/gemma-4-26B-A4B-it=/path/to/google/gemma-4-26B-A4B-it
```

Run package-entrypoint smokes for the current `llama.cpp` and Lemonade lanes:

```bash
python tools/run_inference_scenarios.py --engine llama.cpp --engine lemonade --tag smoke
```

Narrow by engine:

```bash
python tools/run_inference_scenarios.py --engine vllm
python tools/run_inference_scenarios.py --engine lemonade
```

If no selectors are given, the tool prompts on a TTY and fails fast otherwise.

Scenarios tagged `validation-window` load models into, or start alongside, the
live Lemonade service. Broad selections skip them. Select them with
`--tag validation-window`, `--scenario <id>`, or `--include-validation-window`.
See [Lemonade Live Validation](../maintainers/lemonade-live-validation.md).
When the Lemonade service is configured with an API key, the Lemonade scenarios
read `LEMONADE_API_KEY` or `LEMONADE_API_KEY_FILE` from the environment.

The scenario catalog lives under `inference/scenarios/`. The harness writes run
records under `docs/worklog/inference-runs/<timestamp>/`, including summary
JSON plus per-scenario plans, results, logs, and server logs when applicable.
`docs/worklog/` is intentionally ignored, so full transcripts can stay on disk
for iteration without polluting tracked docs.

The harness resolves logical model IDs to local filesystem paths through
repeated `--model-path MODEL=PATH` bindings. Keep tracked docs on model IDs and
runtime bindings rather than committed cache snapshot paths.
