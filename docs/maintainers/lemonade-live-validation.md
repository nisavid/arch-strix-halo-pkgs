# Lemonade Live Validation

This page maps the live-validation bar for the standalone Lemonade family
(`lemonade`, `lemonade-server`, `lemonade-app`, `llama.cpp-hip-gfx1151`, and
`llama.cpp-vulkan-gfx1151`) to tracked scenarios. Run it after the family is
built, published, and installed on the host. Record the results in
[Current State](current-state.md), keeping the built, installed, installed-smoked,
and live-validated states separate.

The scenarios are in `inference/scenarios/lemonade-live-validation.toml`. The
work is tracked in issue #138.

## Coverage

| Bar item | Scenario or check |
| --- | --- |
| GGUF text on HIP, direct | `llama.cpp.hip.qwen3-0.6b-q8-0.completion` |
| GGUF text on Vulkan, direct | `llama.cpp.vulkan.qwen3-0.6b-q8-0.completion` |
| GGUF text on HIP, via Lemonade | `lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion` |
| GGUF text on Vulkan, via Lemonade | `lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion` |
| Start and restart with config preserved; HIP discovery | `lemonade.lifecycle.restart-config-hip-discovery` |
| Pin persistence and startup restore | `lemonade.pins.persistence-startup-restore` |
| Budget admit and refuse, with APU GTT counted | `lemonade.budget.gtt-admit-refuse` |
| Pinned and in-use models never displaced | `lemonade.residency.pinned-busy-not-displaced` |
| Package provenance; no backend downloads, bundled-backend fallback, or foreign or mixed package | `lemonade.provenance.family-no-fallback` |
| No engine fetch on `/load`, inference auto-load, or Ollama auto-load, for a pre-placed model and for a registered one that is absent when the scenario starts: journal, backend-cache, and package-ownership evidence | `lemonade.nofetch.preplaced-load-missing-model` |
| The service keeps the consumer models `zembed-1` Q4_K_M and `zerank-2` Q8_0 pinned and loaded | `lemonade.pins.service-consumer-pins` |
| The service answers chat with the pinned qwen35moe user model, and the pin stays loaded with no load error | `lemonade.chat.pinned-user-model.qwen35moe` |
| Embeddings, both rerankers, and selected-logit | the existing `lemonade.pooling.*` and `lemonade.reranking.zerank-2.selected-logit` scenarios |
| The service reranks with its pinned `zerank-2-GGUF` through the zeroentropy selected-logit adapter | `lemonade.reranking.zerank-2.selected-logit.service` |
| App launch with pin and startup controls, plus one text interaction | the `lemonade.app.pin-startup-text` operator checklist in the same TOML file |
| Kokoro TTS and the app's TTS interaction | deferred to generation C W2B (#113); see below |

All four text scenarios use the same file:
`Qwen/Qwen3-0.6B-GGUF` at revision `23749fefcc72300e3a2ad315e1317431b06b590a`,
`Qwen3-0.6B-Q8_0.gguf`. Every scenario that exercises it checks the file's
SHA-256 against the pinned digest before reporting success. The direct and
isolated scenarios hash the bound file. The service scenarios require the exact
`Qwen/Qwen3-0.6B-GGUF:Q8_0` checkpoint and hash the service's resolved main
file, so the runner must be able to read that file.

The Lemonade text scenarios print the backend process's executable
(`backend_executable`) and the package that owns it (`backend_package`, from
`pacman -Qo`), and fail unless that package is the selected backend's packaged
llama.cpp. Each one selects its backend in its own `/load` request, which does
not set `save_options`, so the host's saved options stay as they were.

## Loaded-Library Provenance

A packaged executable is not enough: with `backend=rocm`, `lemond` prepends
cached TheRock library directories to the backend's `LD_LIBRARY_PATH`, so a
cached runtime can shadow the packaged one. After the completion, while the
backend `llama-server` is still running, the Lemonade text scenarios and the
no-engine-fetch scenario read `/proc/<pid>/maps`. They select every mapped
ROCm, HIP, ggml, llama, or mtmd shared object and require:

- none of them lies under `lemond`'s cache `bin/` directory;
- each one resolves to an owner with `pacman -Qo`;
- every owner is listed in the local repo (`pacman -Slq strix-halo-gfx1151`);
- the ggml, llama, and mtmd objects are owned by the selected backend package; and
- the ROCm backend maps the HIP runtime (`libamdhip64`).

Output reports counts, package names, and the backend executable's file name
only, never library or cache paths.
Reading another user's `maps` needs the same privileges as reading that
process's memory map, so run these scenarios with access to the service's
processes; otherwise they fail with `backend_maps_unreadable`.

## Scenario Classes

- `mutates-service`: loads and unloads the test model on the running
  `lemond.service`. It never changes pins or config. The text scenarios always
  unload the test model when they are done, even if it was resident before
  (`model_unloaded_ok`), and fail if it stays resident. The no-engine-fetch
  scenario reloads the test model if it was resident before. When no slot is
  free, loading a test model displaces another unpinned model, which these
  scenarios neither reload nor report.
  - Exception: the pinned-chat scenario never unloads. Its one service change
    is the chat request's implicit load of a model that is already pinned and
    downloaded, which leaves the pinned model resident as the service intends.
    When the model was not resident, that load can displace other unpinned
    models. Otherwise it reads only the service's `/pins`, `/models/<id>`,
    `/models/<id>/files`, and `/health`, the header of the model's GGUF file,
    and the backend's `/proc/<pid>/cmdline`.
  - Exception: the service rerank scenario never unloads either. Its one
    service change is the rerank request's implicit load of `zerank-2-GGUF`,
    which can displace other unpinned models when that model was not
    resident. Otherwise it reads only the service's `/models/zerank-2-GGUF`
    and `/health`, and posts two `/reranking` requests. It does not check the
    pin itself; the consumer-pins scenario does.
- `isolated-lemond`: starts a private `lemond` from `/usr/bin/lemond` with a
  temporary cache directory, which also holds its config. It always gets a
  private `XDG_RUNTIME_DIR` under the same temporary root, never the inherited
  one. The config is offline, backend fetching is disabled, and the packaged
  llama.cpp backends are used. The scenario reaches
  the test GGUF through a temporary `extra_models_dir`. The service's pins and
  config are never touched, and the temporary state is removed on exit. These
  scenarios still load models on the shared GPU.
- `read-only`: the provenance scenario only reads pacman, systemd, and the
  service's `/internal/config`. The consumer-pins scenario only reads the
  service's `/pins`, `/health`, and `/models/<id>`.

The pins, budget, and displacement scenarios use an isolated `lemond` rather
than the service. Each one pins and unpins models, changes
`max_gpu_memory_occupancy_gb`, restarts `lemond`, or needs a one-slot
configuration so that it can force a displacement. On the service, those steps
would rewrite the host's `config.json` and `pinned_models`. They would also
unload models that clients are using. The isolated `lemond` runs the same
packaged binary and backends. Its private config makes the admission and
displacement results deterministic. The service's own pins are checked
read-only by `lemonade.pins.service-consumer-pins`.

## Service Configuration From 11.9

Lemonade 11.9 changes where the service keeps its state, and the redeploy for
[issue 141](https://github.com/nisavid/arch-strix-halo-pkgs/issues/141)
has to account for it:

- The config dir is `/var/lib/lemonade` (`StateDirectory=`). It holds
  `config.json`, `user_models.json`, `recipe_options.json`, `jobs.json`, and
  `mcp_servers.json`. The cache dir is `/var/cache/lemonade`
  (`CacheDirectory=`, mode 0755), which holds `bin/` and `aliases.json`.
  Hugging Face models stay under the service user's home,
  `/var/lib/lemonade/.cache/huggingface/hub`, unless `models_dir` is set. On
  its first start, `lemond` moves the five JSON files out of the old cache dir,
  `/var/lib/lemonade/.cache/lemonade`, without overwriting, and merges the
  rest of that tree into `/var/cache/lemonade`.
- `config.json` is sparse. Every `/internal/set` and every pin change drops
  keys that equal the merged defaults, including the packaged
  `/usr/share/lemonade/defaults.json`. A full `config.json` left by 11.7 keeps
  its frozen defaults until the first such write.
- `--host`, `--port`, and `--broadcast` are runtime-only, and `LEMONADE_*`
  variables only seed a `config.json` that does not exist yet. The host
  binding must be in `config.json`.
- **Service environment:** upstream's 11.9 unit reads only
  `/etc/default/lemond`. The package's
  `lemond.service.d/30-env-files.conf` resets that list and sets the whole
  order, so later files override earlier ones:
  1. `-/etc/lemonade/conf.d/*.conf`, in glob order, so the pre-11.9 settings
     keep loading, including an edited `zz-secrets.conf`;
  2. `-/etc/default/lemond`, which overrides conf.d;
  3. `/usr/lib/lemonade/llamacpp-gfx1151.env`, the packaged
     `LEMONADE_LLAMACPP_*` backends, which overrides a stale key in either
     owner file.

  The reset is required: systemd keeps a repeated `EnvironmentFile=` path at
  its first position, so listing `/etc/default/lemond` again without it would
  leave that file ahead of conf.d. The build fails if upstream's unit lists
  any `EnvironmentFile=` other than `-/etc/default/lemond`, or if upstream
  installs any `lemond.service.d/` drop-in, whose `EnvironmentFile=` lines the
  reset would silently drop. No install script
  writes owner config, and moving conf.d settings into `/etc/default/lemond`
  is optional. Both secrets files are backup files; the package ships 11.7's
  `zz-secrets.conf` placeholder unchanged, so pacman leaves an edited copy in
  place. If the package dropped it, pacman would save an edited copy as
  `zz-secrets.conf.pacsave`, which the glob does not match.
- **Overrides:** every `EnvironmentFile=` value overrides `Environment=`. To
  override a `LEMONADE_LLAMACPP_*` key, add an owner drop-in under
  `/etc/systemd/system/lemond.service.d/` that sorts after `30-`, such as
  `40-llamacpp-override.conf`, with its own `EnvironmentFile=` line. An
  `Environment=` line there does not override a key the package env file
  sets.
- **Distro defaults:** the packaged `defaults.json` sets only
  `no_fetch_executables: true`, the ROCm llama.cpp backend,
  `prefer_system: false`, and the packaged `rocm_bin` and `vulkan_bin` paths.
  `lemond` therefore never downloads a backend, but it does download a
  registered model that a request names. `offline`, `auto_update_models`,
  `max_loaded_models`, and the llama.cpp `args` keep upstream's defaults.
  With `offline` unset, `lemond` also checks the model registries for updates
  to downloaded models at every start, and updates a model whose own
  `auto_update` is true. Set `auto_check_model_updates: false` to stop both.
  11.9.0-1 set `offline: true`, `auto_update_models: false`,
  `max_loaded_models: -1`, and `--no-mmap`, and pointed the model endpoints at
  a refused loopback port. After an upgrade from it, a sparse `config.json` no
  longer inherits those values. Set the ones the host needs after the upgrade
  and before the service restarts: a value set earlier equals the old packaged
  default, so the next config write drops it. A full `config.json` that still
  has them keeps them, because `config.json` overrides the packaged defaults.
  The model endpoints are environment variables, not `config.json` settings.
- **Blocking model downloads:** `offline: true` alone is not enough. For model
  downloads, Lemonade 11.9.0 and v2026.52.0 by default apply it to explicit
  pulls only, and a request that names a missing model still downloads it
  (nisavid/lemonade#163). To block the downloads that `lemond` makes itself,
  point the model endpoints at a refused loopback port in a file under
  `/etc/lemonade/conf.d/`, such as `/etc/lemonade/conf.d/no-model-fetch.conf`:

  ```sh
  HF_ENDPOINT=http://127.0.0.1:9
  MODELSCOPE_ENDPOINT=http://127.0.0.1:9
  MODEL_ENDPOINT=http://127.0.0.1:9
  ```

  Set `offline: true` in `config.json` beside it, and restart the service.
  `lemond` reads the first two variables. The `llama-server` processes that it
  starts inherit all three, and read `MODEL_ENDPOINT` ahead of `HF_ENDPOINT`.

  These settings do not block FastFlowLM models. When a request names a
  FastFlowLM model that is not installed, `lemond` runs `flm pull` without
  checking `offline`, and `flm` 1.0.17 downloads from a built-in Hugging Face
  address, not from these variables.
- **Slot limit:** upstream's default is `max_loaded_models: 1`, per model
  type. Pins count toward residency, so once pinned models fill the limit,
  `lemond` refuses every new load of that type with 409. A host that pins more
  than one LLM, or that loads others beside its pins, sets a higher limit or
  `-1` (unlimited) in its own `config.json`. The GTT-aware occupancy budget is
  then the admission bound, and routing-helper pools keep their fixed limit of
  1. `lemonade.pins.service-consumer-pins` and
  `lemonade.chat.pinned-user-model.qwen35moe` depend on this setting, and the
  text and no-engine-fetch scenarios need a slot for their test model.
- **Live-smoke tooling on the 11.9 layout:** `tools/lemonade_live_smoke.py`
  resolves the service's cache dir from the unit's `CacheDirectory=` when
  `lemond` has no positional argument and no `LEMONADE_CACHE_DIR`, so the
  backend-cache diff and the check that loaded libraries do not come from
  the cache's `bin/` watch `/var/cache/lemonade` rather than the drained
  legacy dir. The isolated `lemond` always gets a private `XDG_RUNTIME_DIR`,
  because the 11.9 `lemond` fails at startup without a writable runtime dir
  and `sudo` can leave the inherited one unset or owned by another user,
  where files would outlive the temporary root's cleanup. It also
  drops `CACHE_DIRECTORY`, `STATE_DIRECTORY`, and `RUNTIME_DIRECTORY` from
  the isolated `lemond`'s environment, because `lemond` takes its dirs from
  them: a runner started inside a systemd unit would otherwise make the
  isolated `lemond` relocate that unit's own files.

## Pinned Chat Model

`lemonade.chat.pinned-user-model.qwen35moe` guards the chat path of the host's
pinned qwen35moe model.
lemonade-server 11.7.0-1 merged the qwen35 and qwen35moe architecture default
`--chat-template-kwargs '{"preserve_thinking":true}'` into the global
llama.cpp args in a way that kept the single quotes. llama-server then failed
to parse the JSON and exited, so no qwen35 or qwen35moe model could load.
11.7.0-2 carries patch 0005 (see [Patch Inventory](../patches.md)). From
11.9.0 the fork fix, nisavid/lemonade#168, replaces that patch, and this
scenario stays its live guard.

The scenario runs `tools/lemonade_live_smoke.py pinned-chat` against the
running service:

1. `GET /api/v1/pins` must list the model, and `GET /api/v1/models/<id>` must
   report `downloaded: true` (`chat_model_pinned_ok`). Otherwise the scenario
   fails before it sends a chat request, so it never loads an unpinned model
   or starts a download.
2. The model must use the `llamacpp` recipe, and the `general.architecture`
   key in the header of its main GGUF file must be `qwen35` or `qwen35moe`
   (`chat_model_architecture <arch>`, then `chat_model_architecture_ok`). The
   tool finds the file through `GET /api/v1/models/<id>/files?include_paths=true`
   and never prints its path. The model id proves nothing, so this check
   covers any `--chat-model` or `LEMONADE_PINNED_CHAT_MODEL` override. It
   fails closed: an unreadable, truncated, or non-GGUF file, or a header
   without the key, fails with `chat_model_architecture_unverified` before
   the chat request.
3. `POST /api/v1/chat/completions` with one user message and a
   `max_tokens` budget of 1024 must return `finish_reason: "stop"` and a
   non-empty `content` or `reasoning_content` (`chat_completion_ok`). A
   thinking model fills a small budget with reasoning: a 16-token probe ends
   with `finish_reason: "length"` and empty `content`. The tool refuses a
   budget below 512.
4. The model's backend process, found through `/health`, must receive a JSON
   object with `"preserve_thinking": true` after `--chat-template-kwargs` in
   its `/proc/<pid>/cmdline` (`chat_template_kwargs_json_ok`). That value
   comes only from the qwen35 and qwen35moe architecture default after it
   merges with the global args. A quoted value, other JSON, a missing flag, or
   an unreadable cmdline fails. On 11.7.0-1 the load itself fails, so the
   scenario already fails at step 3; this check also catches a quoted value
   when a backend tolerates it.
5. `GET /api/v1/pins` must then report the model as loaded with no
   `load_error` (`pinned_chat_model_loaded_ok`, then `pinned_chat_ok`).

The model id is chosen per host at run time. The default is
`Qwen3.6-35B-A3B-MTP-GGUF-UD-Q4_K_XL`. Pass `--chat-model <id>` to the tool,
or set `LEMONADE_PINNED_CHAT_MODEL=<id>` in the environment of
`tools/run_inference_scenarios.py`, which the scenario inherits. The catalog
does not pin the id. Step 2 rejects an override that is not a qwen35 or
qwen35moe GGUF. Pin and provision that model in the service config before
the window.

## No-Engine-Fetch Evidence

The packaged service may download models but never a backend. Three request
paths download a registered model that is not cached before they load it, and
each one also needs an engine to run that model:

| Path | Request the scenario sends | Phase names |
| --- | --- | --- |
| `/load` | `POST /api/v1/load` with `model_name` | `preplaced_load`, `missing_load` |
| Inference auto-load | `POST /api/v1/chat/completions` naming a model that is not loaded | `preplaced_inference`, `missing_inference` |
| Ollama auto-load | `POST /api/chat` (at the server root) naming `<model>:latest`; `lemond` strips `:latest` | `preplaced_ollama`, `missing_ollama` |

`lemonade.nofetch.preplaced-load-missing-model` runs each path twice against
the service: once for a registered model that is absent when the scenario
starts and once for the pre-placed test GGUF. The three missing phases run
first, then the three pre-placed phases. Every phase fails on any sign of an
engine fetch, and prints its own markers, prefixed with the phase name:

- Journal: `journalctl -u lemond.service` over the phase window. The window
  must show a line naming the phase's model, which proves that the journal is
  readable. It must contain no engine download or install line
  (`<phase>_no_engine_fetch_log_ok`). Lines that match `lemond`'s known
  model-download messages are counted
  (`<phase>_model_download_log_lines`) and allowed. Any other line with a known
  download, install, or pull word counts as an engine fetch. The one exception
  is the bare `Installing <recipe>:<backend>`, which `lemond` logs at debug
  level on every load, before it checks for an installed backend. A message
  with none of the known words is not detected, so compare the patterns in
  `tools/lemonade_live_smoke.py` with `lemond`'s log messages when the packaged
  release changes. The scenario works at log level info or debug. Run it while
  no other client uses the service: at debug level, `lemond` also logs text
  from requests and replies, such as tool descriptions, and a known word there
  counts as an engine fetch.
- Journal window: the six windows are contiguous and bounded by journal
  cursors, not timestamps. The first window starts after the newest entry when
  the scenario's first phase begins. Each later window starts at the previous
  window's end cursor, so every journal line is charged to exactly one phase.
  A window closes once the phase's own line has landed. The last window then
  stays open until the journal has been quiet for a settle period (three
  seconds by default), for at most the journal timeout (ten seconds by
  default) after the phase's own line. A line that lands after its own window
  closed is charged to the next phase, where an engine line still fails the
  scenario.
- Backend cache: `<cache dir>/bin` is listed once before the first phase and
  again after each phase. Every path, type, size, mtime, and symlink target
  must match the first listing
  (`<phase>_backend_cache_unchanged_ok`). The cache dir comes from `lemond`'s
  positional argument, then `LEMONADE_CACHE_DIR`, then the unit's
  `CacheDirectory=` (read with `systemctl show -p CacheDirectory --value`; a
  relative value is under `/var/cache`), then the service user's
  `~/.cache/lemonade`. The 11.7 unit sets no `CacheDirectory=`, so it falls
  through to the last.
- Engine: when a request is served, one of the two packaged llama.cpp packages
  must own the backend process's executable (`<phase>_backend_package_ok`; the
  `preplaced_load` phase prints the text scenario's `backend_package_ok`).

The scenario does not watch `lemond`'s network connections. With model
downloads allowed, a remote connection no longer shows that an engine was
fetched.

The pre-placed phases may not pass on a downloaded model. `preplaced_load`
runs the same checks as the text scenario, including the exact checkpoint, the
file's SHA-256, and the loaded libraries. `preplaced_inference` and
`preplaced_ollama` first require that the service still reports that model as
downloaded (`<phase>_model_provisioned_ok`), because `lemond` downloads only a
model that is not. They must then auto-load it: the request must succeed and
leave the model resident (`<phase>_autoload_ok`). Every path must really
auto-load, so the scenario unloads the model after each phase that loaded it
and fails if the model stays resident (`<phase>_model_unloaded_ok`; the
`preplaced_load` phase prints the text scenario's `model_unloaded_ok`).

When the model was resident before the scenario, it is unloaded before the
pre-placed phases and reloaded with its previous recipe options once they
finish; only then does the scenario print `preplaced_residency_restored`, so
the catalog does not assert that marker. If that reload fails after every
phase passed, the scenario fails. The reload fails when the model is not
resident afterward, or when its `/load` or `/health` request raises, for
example because `lemond` restarted. If a phase already failed, the scenario
prints `preplaced_residency_restore_failed: ...` and reports the phase's own
failure, so the restore error never hides the evidence.

The missing phases need a model that the service registers but has not
downloaded. The default is `Tiny-Test-Model-GGUF`, a small `llamacpp` model in
the built-in catalog. A host may already have it, so the id is
chosen per host at run time: pass `--missing-model <id>` to
`tools/lemonade_live_smoke.py nofetch`, or set
`LEMONADE_NOFETCH_MISSING_MODEL=<id>` in the environment of
`tools/run_inference_scenarios.py`, which the scenario inherits. The catalog
does not pin the id. To pick one before the run, list the registered models
with `GET /api/v1/models?show_all=true` and choose a small `llamacpp` entry
that reports `downloaded: false`. Before anything is loaded, `GET
/api/v1/models/<id>` must return a status below 400
(`missing_model_registered_ok`), so each phase really reaches the
download path, and it must report `downloaded: false`
(`missing_model_absent_ok`).

What happens to the missing model itself is recorded, not judged:

- `<phase>_model_downloaded_before` says whether the model was already
  downloaded when the phase started.
- `<phase>_served` means that the service has the model and served it. The
  scenario checks the engine and then unloads the model.
- `<phase>_refusal` gives the error, for example when the host has no network
  or [blocks model downloads](#service-configuration-from-119). If the request
  failed after the model had loaded, the scenario still checks the engine and
  unloads the model.

The first path that downloads the model leaves it in the model cache, so the
later missing phases start from the downloaded copy, and the scenario prints
`missing_model_left_downloaded <id>` after them. Only a phase that started
without the model tested an absent one. Where the host blocks model
downloads, all three do. The scenario never deletes the model: `lemond`'s
delete request can remove a whole Hugging Face repository directory, including
files the host put there itself. Delete the model by hand, or pick another
one, before the next run; otherwise that run stops with
`missing_model_present`.

Before anything is loaded, the service config must have
`no_fetch_executables` set to true (`engine_fetch_disabled_ok`).

Output never names a cache path or another host-specific path. Evidence is
reported as counts. In the no-engine-fetch scenario's refusal and auto-load
failure text, a path under the backend cache or the cache dir becomes
`<backend_cache>` or `<lemonade_cache>`, and any other absolute path becomes
`<path>`. Every other printed refusal, client error, and command error, and the
one-line `error:` report that replaces a traceback when a check fails, turns
any absolute path into `<path>`. The only absolute paths printed are
package-owned `/usr/bin` paths, such as `/usr/bin/lemond` in the provenance
scenario. The provenance scenario names an altered or unreadable package file
by its path inside the package archive, such as `etc/default/lemond`, which
comes from the package's own file list rather than the host layout.

All of these scenarios carry `validation-window`. Broad selections skip them,
so select them explicitly:

```bash
python tools/run_inference_scenarios.py --tag validation-window \
  --model-path Qwen/Qwen3-0.6B-GGUF=<testing HF hub cache>/models--Qwen--Qwen3-0.6B-GGUF/snapshots/<revision>/Qwen3-0.6B-Q8_0.gguf
```

`--include-validation-window` adds them to an `--engine` or `--model`
selection. `--scenario <id>` always selects the named scenario.

## Operator Inputs

- Download the GGUF into the testing Hugging Face cache described in
  [Testing Model Cache](testing-model-cache.md), and bind it with
  `--model-path`. The direct and isolated scenarios never download anything.
- Register the same checkpoint with the service before the window, as a
  deliberate step:

  ```bash
  lemonade pull user.Qwen3-0.6B-Q8_0-GGUF --checkpoint main Qwen/Qwen3-0.6B-GGUF:Q8_0 --recipe llamacpp
  ```

  The text scenarios fail with `model_not_provisioned` rather than let a load
  download the model.
- The no-engine-fetch scenario downloads the missing model (about 0.2 GB for
  the default) unless the host
  [blocks model downloads](#service-configuration-from-119). Remove it after
  the run, as described in
  [No-Engine-Fetch Evidence](#no-engine-fetch-evidence). Run the
  scenario as root: it needs to read the system journal, the service's backend
  cache, and the memory map of its backend process.
- Pre-place the consumer models `user.zembed-1-Q4_K_M-GGUF-Q4_K_M` and
  `zerank-2-GGUF` (`mradermacher/zerank-2-GGUF:Q8_0`), and pin them in the
  service config. The consumer-pins scenario only reads them. Set
  `max_loaded_models` in the service config high enough for the host's pins
  and the test models (see the slot limit under
  [Service Configuration From 11.9](#service-configuration-from-119)).
- For the pinned-chat scenario, pre-place and pin the host's qwen35moe chat
  model, and name it with `LEMONADE_PINNED_CHAT_MODEL` when it is not the
  default id.
- When the host's service configuration carries an API key, set `LEMONADE_API_KEY` or
  `LEMONADE_API_KEY_FILE` in the runner's environment. For `/internal/*`, set
  `LEMONADE_ADMIN_API_KEY` or `LEMONADE_ADMIN_API_KEY_FILE`; if neither is
  set, the regular key is used. A `*_FILE` variable can name a systemd
  credential. Never put keys or credential paths in scenario files.
- The provenance scenario expects the service config to have
  `no_fetch_executables` set to true, and accepts any `offline` value. It also
  expects `llamacpp.rocm_bin` and `llamacpp.vulkan_bin` to be absolute paths
  owned by the packaged backends.
- The provenance scenario fails on any file that `pacman -Qkk` reports altered
  in a Lemonade family package, including ownership drift on a packaged
  directory such as `/etc/lemonade`. The one exception is a backup file that
  the runner cannot read, such as the root-only `/etc/default/lemond`
  (`zz-secrets.conf` through 11.7): `pacman
  -Qii` marks it `[unreadable]`. pacman reports a backup file's size,
  modification-time, or checksum mismatch as a `backup file:` notice and does
  not count it as altered, so for that file the only counted content failure
  a non-root run can report is the unreadable checksum. When that is the
  file's only failure, the scenario prints it as `package_backup_unreadable`
  and does not count it as altered; any other failure on it still counts.
- The service's `/pins` lists a pinned model by its bare name when it wins
  precedence for that name, so a canonical `--expect-pin` id such as
  `user.zembed-1-Q4_K_M-GGUF-Q4_K_M` matches its bare listing. The scenario
  accepts that alias only when both ids resolve to the same main checkpoint,
  and prints it as `service_pin_alias`. A listing under another prefix, such
  as `extra.zembed-1-Q4_K_M-GGUF-Q4_K_M`, is a different registration and
  never matches. A bare expected id likewise never matches a prefixed
  listing.

## Kokoro TTS Decision

The frozen Lemonade candidate (`nisavid/lemonade` fork main `3d5991033`) can
run Kokoro with a local backend directory and `no_fetch_executables`. However,
its `backend_versions.json` records no digest for the `lemonade-sdk/Kokoros`
runtime asset, so a pre-provisioned runtime cannot have its version and digest
recorded without a fork change. Kokoro TTS and the app's TTS interaction are
therefore deferred to generation C W2B (#113), and this catalog has no TTS
scenario.
