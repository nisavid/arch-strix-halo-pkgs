from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import lemonade_live_smoke as live
from lemonade_api_auth import auth_headers, resolve_admin_api_key, resolve_api_key
from llamacpp_server_smoke import (
    completion_text,
    server_command,
    validate_completion,
    verify_sha256,
)


MODEL = "user.Qwen3-0.6B-Q8_0-GGUF"
PINNED_SHA256 = "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
SERVICE_GGUF = Path("/service-cache/Qwen3-0.6B-Q8_0.gguf")
EXTRA_A = "extra.lemonade-live-a.gguf"
EXTRA_B = "extra.lemonade-live-b.gguf"


def test_api_key_resolution_prefers_credential_file_and_admin_falls_back(tmp_path: Path):
    key_file = tmp_path / "lemonade-key"
    key_file.write_text("file-key\n", encoding="utf-8")

    assert resolve_api_key({}) is None
    assert resolve_api_key({"LEMONADE_API_KEY": "env-key"}) == "env-key"
    assert (
        resolve_api_key({"LEMONADE_API_KEY": "env-key", "LEMONADE_API_KEY_FILE": str(key_file)})
        == "file-key"
    )
    assert resolve_admin_api_key({"LEMONADE_API_KEY": "env-key"}) == "env-key"
    assert (
        resolve_admin_api_key({"LEMONADE_API_KEY": "env-key", "LEMONADE_ADMIN_API_KEY": "admin"})
        == "admin"
    )
    assert auth_headers(None) == {}
    assert auth_headers("k") == {"Authorization": "Bearer k"}

    key_file.write_text("\n", encoding="utf-8")
    with pytest.raises(ValueError, match="empty credential file"):
        resolve_api_key({"LEMONADE_API_KEY_FILE": str(key_file)})


def test_client_sends_admin_key_only_to_internal_endpoints():
    client = live.LemonadeClient(
        "http://127.0.0.1:13305/api/v1", api_key="regular", admin_api_key="admin"
    )

    api_request = client._request_obj("GET", "/health", None)
    internal_request = client._request_obj("GET", "/internal/config", None)

    assert api_request.full_url == "http://127.0.0.1:13305/api/v1/health"
    assert api_request.get_header("Authorization") == "Bearer regular"
    assert internal_request.full_url == "http://127.0.0.1:13305/internal/config"
    assert internal_request.get_header("Authorization") == "Bearer admin"
    ollama_request = client._request_obj("POST", "/api/chat", {"model": "m:latest"})
    assert ollama_request.full_url == "http://127.0.0.1:13305/api/chat"
    assert ollama_request.get_header("Authorization") == "Bearer regular"


def test_failures_are_reported_without_host_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    cached = tmp_path / "cache" / "bin" / "llama-server"

    def runner(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 1, stdout="", stderr=f"error: No package owns {cached}")

    with pytest.raises(AssertionError) as excinfo:
        live.package_owner(cached, runner=runner)
    assert str(tmp_path) not in str(excinfo.value)

    def failing_main(argv=None):
        raise AssertionError(f"backend process is owned by nothing at {cached}")

    monkeypatch.setattr(live, "main", failing_main)
    assert live.run_cli([]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error: AssertionError: backend process is owned by nothing at <path>")
    assert str(tmp_path) not in err
    assert "Traceback" not in err


def test_scrub_paths_hides_cache_and_host_paths_but_keeps_packaged_bins(tmp_path: Path):
    cache = tmp_path / "hf-cache"
    text = (
        f"open {cache}/models--x/blobs/abc failed; backend {tmp_path}/lemonade/bin/llama-server; "
        "exe /usr/bin/lemond; home /home/user/.cache/x; url http://127.0.0.1:9/api/models; ratio 1/2"
    )

    scrubbed = live.scrub_paths(text, {"model_cache": cache})

    assert str(tmp_path) not in scrubbed
    assert "open <model_cache> failed" in scrubbed
    assert "backend <path>;" in scrubbed
    assert "/usr/bin/lemond" in scrubbed
    assert "home <path>;" in scrubbed
    assert "http://127.0.0.1:9/api/models" in scrubbed
    assert "ratio 1/2" in scrubbed


def test_pooling_smoke_sends_optional_api_key(monkeypatch: pytest.MonkeyPatch):
    import lemonade_pooling_smoke

    seen: dict[str, Any] = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc_info):
            return False

        def read(self):
            return b'{"data": []}'

    def fake_urlopen(req, timeout):
        seen["authorization"] = req.get_header("Authorization")
        return Response()

    monkeypatch.setenv("LEMONADE_API_KEY", "loopback-key")
    monkeypatch.setattr(lemonade_pooling_smoke.request, "urlopen", fake_urlopen)

    lemonade_pooling_smoke._post_json("http://127.0.0.1:13305/api/v1/embeddings", {}, timeout=1.0)

    assert seen["authorization"] == "Bearer loopback-key"


def test_llamacpp_server_command_offloads_all_layers_and_completion_checks_paris():
    args = argparse.Namespace(
        server="llama-server-hip-gfx1151",
        model_path=Path("/models/Qwen3-0.6B-Q8_0.gguf"),
        host="127.0.0.1",
        port=8080,
        ctx_size=4096,
    )

    assert server_command(args) == [
        "llama-server-hip-gfx1151",
        "-m",
        "/models/Qwen3-0.6B-Q8_0.gguf",
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        "-c",
        "4096",
        "-ngl",
        "999",
        "-lv",
        "4",
    ]
    assert completion_text({"choices": [{"text": " Paris."}]}) == " Paris."
    validate_completion(" Paris.")
    with pytest.raises(AssertionError, match="Paris"):
        validate_completion(" Lyon.")


def test_llamacpp_scenario_log_regexes_match_b9442_verbosity_4_lines():
    import tomllib

    catalog = tomllib.loads(
        (Path(__file__).resolve().parents[1] / "inference/scenarios/lemonade-live-validation.toml").read_text()
    )
    by_id = {scenario["id"]: scenario for scenario in catalog["scenario"]}
    # Lines as llama-server b9442 prints them at -lv 4.
    lines = {
        "hip": "llama_prepare_model_devices: using device ROCm0 (Radeon 8060S Graphics) (0000:00:00.0) - 1024 MiB free",
        "vulkan": "llama_prepare_model_devices: using device Vulkan0 (AMD Radeon 8060S Graphics (RADV STRIX_HALO))",
    }
    offload = "load_tensors: offloaded 29/29 layers to GPU"
    for backend, device_line in lines.items():
        regexes = [
            item["value"]
            for item in by_id[f"llama.cpp.{backend}.qwen3-0.6b-q8-0.completion"]["then"]["assert"]
            if item["kind"] == "server_log.regex"
        ]
        assert len(regexes) == 2
        assert re.search(regexes[0], device_line)
        assert re.search(regexes[1], offload)
        # A partial offload must not pass.
        assert not re.search(regexes[1], "load_tensors: offloaded 20/29 layers to GPU")


def test_backend_library_filter_keeps_resolved_rocm_sonames():
    # /proc/<pid>/maps shows resolved files; TheRock's HIP runtime carries a build id.
    for name in (
        "libamdhip64.so.7.13.26176-79e85e1468",
        "libhipblas.so.3.4",
        "libhsa-runtime64.so.1.21.0",
        "libggml-hip.so.0.13.1",
        "librocm_sysdeps_drm.so.2",
        "libllama.so",
    ):
        assert live.BACKEND_LIB_RE.match(name), name
        if name.startswith("libamdhip64"):
            assert live.HIP_RUNTIME_LIB_RE.match(name)
    for name in ("libc.so.6", "libamdhip64.so.debug", "libstdc++.so.6.0.33", "libamdhip64.a"):
        assert not live.BACKEND_LIB_RE.match(name), name


def test_loaded_entry_matches_a_registered_model_by_its_bare_listing():
    health = {"all_models_loaded": [{"model_name": "Qwen3-0.6B-Q8_0-GGUF", "pid": 7}]}
    # /health lists the registered precedence winner bare.
    assert live.loaded_entry(health, "user.Qwen3-0.6B-Q8_0-GGUF") == {"model_name": "Qwen3-0.6B-Q8_0-GGUF", "pid": 7}
    assert live.loaded_entry(health, "Qwen3-0.6B-Q8_0-GGUF") is not None
    # extra. and builtin. ids can be shadowed, so they are never widened.
    assert live.loaded_entry(health, "extra.Qwen3-0.6B-Q8_0-GGUF") is None
    assert live.loaded_entry(health, "builtin.Qwen3-0.6B-Q8_0-GGUF") is None
    assert live.loaded_entry(health, "user.") is None


def test_isolated_extra_model_accepts_the_bare_listing():
    class Client:
        def __init__(self, ids):
            self.ids = ids

        def get(self, path):
            assert path == "/models"
            return {"data": [{"id": model_id} for model_id in self.ids]}

    inst = object.__new__(live.IsolatedLemond)
    # lemond lists a precedence-winning imported model by its bare name.
    inst.client = Client(["Qwen3-0.6B-GGUF", "lemonade-live-a", "lemonade-live-b"])
    assert inst.extra_model("lemonade-live-a") == "lemonade-live-a"
    inst.client = Client(["extra.lemonade-live-a"])
    assert inst.extra_model("lemonade-live-a") == "extra.lemonade-live-a"
    inst.client = Client(["Qwen3-0.6B-GGUF"])
    with pytest.raises(AssertionError, match="extra model lemonade-live-a not discovered"):
        inst.extra_model("lemonade-live-a")


def test_refusal_and_system_info_parsers():
    message = (
        "Predicted GPU memory occupancy 431.2 GB for requested model cannot fit "
        "within effective capacity 96.5 GB"
    )
    assert live.refusal_capacity_gb(message) == 96.5
    assert live.refusal_capacity_gb("All loaded models of type llm are pinned.") is None
    assert live.error_message({"error": {"message": "nope"}}) == "nope"
    assert live.error_message({"status": "error", "message": "bad"}) == "bad"
    assert live.error_message({"status": "success"}) is None

    system_info = {
        "devices": {
            "amd_gpu": [
                {"name": "dGPU", "available": True, "gpu_type": "discrete", "family": "gfx1100"},
                {
                    "name": "AMD Radeon 8060S",
                    "available": True,
                    "gpu_type": "integrated",
                    "family": "gfx1151",
                    "vram_gb": 0.5,
                    "virtual_mem_gb": 110.0,
                },
            ]
        },
        "recipes": {
            "llamacpp": {"backends": {"rocm": {"state": "installed", "devices": ["amd_gpu"]}}}
        },
    }
    assert live.validate_hip_discovery(system_info, expect_family="gfx1151")["family"] == "gfx1151"
    with pytest.raises(AssertionError, match="expected GPU family"):
        live.validate_hip_discovery(system_info, expect_family="gfx1150")
    system_info["recipes"]["llamacpp"]["backends"]["rocm"]["state"] = "installable"
    with pytest.raises(AssertionError, match="not installed"):
        live.validate_hip_discovery(system_info, expect_family="gfx1151")


def test_parse_pacman_info_and_process_executable(tmp_path: Path):
    info = live.parse_pacman_info(
        "Name            : lemonade-server\n"
        "Version         : 11.7.0-1\n"
        "Depends On      : glibc\n"
        "                  llama.cpp\n"
        "Packager        : Example Packager <packager@example.invalid>\n"
    )
    assert info["Version"] == "11.7.0-1"
    assert info["Depends On"] == "glibc llama.cpp"
    assert info["Packager"].startswith("Example Packager")

    (tmp_path / "42").mkdir()
    (tmp_path / "42" / "cmdline").write_bytes(
        b"/opt/llama.cpp-hip-gfx1151/bin/llama-server\0-m\0model.gguf\0"
    )
    assert (
        live.process_executable(42, proc_root=tmp_path)
        == "/opt/llama.cpp-hip-gfx1151/bin/llama-server"
    )


def test_isolated_config_is_offline_and_uses_packaged_backends(tmp_path: Path):
    config = live.isolated_config(
        host="127.0.0.1",
        port=13999,
        models_dir=tmp_path / "models",
        extra_models_dir=tmp_path / "extra",
        backend_bins=live.DEFAULT_BACKEND_BINS,
    )

    assert config["offline"] is True
    assert config["no_fetch_executables"] is True
    assert config["broadcast"] is False
    assert config["max_loaded_models"] == 1
    assert config["pinned_models"] == []
    assert config["llamacpp"]["rocm_bin"] == "/usr/bin/llama-server-hip-gfx1151"
    assert config["llamacpp"]["vulkan_bin"] == "/usr/bin/llama-server-vulkan-gfx1151"


def test_isolated_lemond_cleans_up_when_startup_fails(tmp_path: Path):
    args = live.parse_args(
        ["lifecycle", "--lemond", "/bin/false", "--server-log", str(tmp_path / "server.log")]
    )
    inst = live.IsolatedLemond(args)

    with pytest.raises(RuntimeError, match="exited during startup"):
        with inst:
            pass

    assert inst.root is not None
    assert not inst.root.exists()
    assert inst.proc is not None and inst.proc.poll() is not None


def _isolated_runtime_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[str, str]:
    """Start IsolatedLemond on a stub lemond; return the XDG_RUNTIME_DIR it saw and its state."""
    report = tmp_path / "runtime-dir"
    stub = tmp_path / "lemond"
    stub.write_text(
        "#!/bin/sh\n"
        'state=missing\n'
        '[ -d "$XDG_RUNTIME_DIR" ] && [ -w "$XDG_RUNTIME_DIR" ] && state=writable\n'
        'printf "%s\\n%s\\n" "$XDG_RUNTIME_DIR" "$state" > "$STUB_REPORT"\n'
        "exit 1\n"
    )
    stub.chmod(0o755)
    monkeypatch.setenv("STUB_REPORT", str(report))
    args = live.parse_args(["lifecycle", "--lemond", str(stub), "--server-log", str(tmp_path / "server.log")])
    inst = live.IsolatedLemond(args)
    with pytest.raises(RuntimeError, match="exited during startup"):
        with inst:
            pass
    assert inst.root is not None and not inst.root.exists()
    seen, state = report.read_text().splitlines()
    return seen, state


def test_isolated_lemond_always_gives_lemond_a_private_runtime_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Lemonade 11.9 lemond throws at startup without a writable runtime dir,
    # and sudo can leave XDG_RUNTIME_DIR unset or pointing at another user's
    # dir, so the isolated lemond never reuses the inherited one: anything it
    # left there would outlive the private root's cleanup.
    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    seen, state = _isolated_runtime_dir(tmp_path, monkeypatch)
    assert Path(seen).parent.name.startswith("lemonade-live-") and state == "writable"

    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "absent"))
    seen, state = _isolated_runtime_dir(tmp_path, monkeypatch)
    assert Path(seen).parent.name.startswith("lemonade-live-") and state == "writable"

    inherited = tmp_path / "runtime"
    inherited.mkdir(mode=0o700)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(inherited))
    seen, state = _isolated_runtime_dir(tmp_path, monkeypatch)
    assert seen != str(inherited)
    assert Path(seen).parent.name.startswith("lemonade-live-") and state == "writable"
    assert list(inherited.iterdir()) == []


def test_isolated_lemond_drops_the_runner_units_systemd_directories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # lemond takes its config dir from STATE_DIRECTORY and its cache and
    # runtime dirs from CACHE_DIRECTORY and RUNTIME_DIRECTORY, so a runner
    # started inside a systemd unit would make the isolated lemond move the
    # runner unit's own files.
    report = tmp_path / "unit-dirs"
    stub = tmp_path / "lemond"
    stub.write_text(
        "#!/bin/sh\n"
        'printf "%s\\n" "${CACHE_DIRECTORY-unset}" "${STATE_DIRECTORY-unset}"'
        ' "${RUNTIME_DIRECTORY-unset}" "${KEPT_BY_RUNNER-unset}" > "$STUB_REPORT"\n'
        "exit 1\n"
    )
    stub.chmod(0o755)
    monkeypatch.setenv("STUB_REPORT", str(report))
    for key in ("CACHE_DIRECTORY", "STATE_DIRECTORY", "RUNTIME_DIRECTORY"):
        monkeypatch.setenv(key, str(tmp_path / "runner-unit" / key.lower()))
    monkeypatch.setenv("KEPT_BY_RUNNER", "kept")
    args = live.parse_args(["lifecycle", "--lemond", str(stub), "--server-log", str(tmp_path / "server.log")])
    with pytest.raises(RuntimeError, match="exited during startup"):
        with live.IsolatedLemond(args):
            pass
    assert report.read_text().splitlines() == ["unset", "unset", "unset", "kept"]


class FakeLemond:
    """A small in-memory lemond that honors pins, busy models, one slot, and a budget."""

    def __init__(self, *, models: list[str], capacity_gb: float = 96.5) -> None:
        self.models = {name: {"id": name, "downloaded": True, "checkpoint": "Qwen/Qwen3-0.6B-GGUF:Q8_0", "recipe": "llamacpp"} for name in models}
        self.loaded: dict[str, dict[str, Any]] = {}
        self.config: dict[str, Any] = {
            "global_timeout": 600,
            "pinned_models": [],
            "max_gpu_memory_occupancy_gb": -1.0,
            "offline": False,
            "no_fetch_executables": True,
        }
        self.capacity_gb = capacity_gb
        self.next_pid = 100
        self.calls: list[tuple[str, str]] = []
        self.timeout = 5.0
        self.busy_model: str | None = None
        self.model_storage = Path("/service-hf-cache")
        self.auto_pull = False
        # Request paths on which an absent model is fetched instead of refused.
        self.auto_pull_paths: set[str] = set()
        self.current_path = ""
        # Canonical name -> the name listing surfaces emit (bare for a precedence winner).
        self.listed: dict[str, str] = {}

    def _listed(self, name: str) -> str:
        return self.listed.get(name, name)

    def _resolve(self, name: str) -> str:
        """Accept a listed bare name as input, as lemond does, and return the canonical name."""
        if name in self.models:
            return name
        return next((canonical for canonical, bare in self.listed.items() if bare == name), name)

    def _refuse(self, message: str) -> tuple[int, Any]:
        return 500, {"error": {"message": message}}

    def _load(self, payload: dict[str, Any]) -> tuple[int, Any]:
        name = self._resolve(payload["model_name"])
        if name not in self.models:
            return 404, {"error": {"message": f"Model not found: {name}"}}
        fetches = self.auto_pull or self.current_path in self.auto_pull_paths
        if not self.models[name].get("downloaded"):
            if not fetches:
                return self._refuse(f"Failed to load model: {name} is not downloaded")
            self.models[name]["downloaded"] = True
        ctx = int(payload.get("ctx_size", 4096))
        predicted = 1.7 + ctx * 114688 / 2**30
        configured = self.config["max_gpu_memory_occupancy_gb"]
        capacity = self.capacity_gb if configured < 0 else min(configured, self.capacity_gb)
        if predicted > capacity:
            return self._refuse(
                f"Predicted GPU memory occupancy {predicted} GB for requested model "
                f"cannot fit within effective capacity {capacity} GB"
            )
        for resident, entry in list(self.loaded.items()):
            if resident == name:
                continue
            if entry["pinned"] or resident == self.busy_model:
                return self._refuse("All loaded models of type llm are pinned. Unload a model first.")
            del self.loaded[resident]
        self.next_pid += 1
        self.loaded[name] = {
            "model_name": name,
            "pid": self.next_pid,
            "pinned": name in self.config["pinned_models"],
            "is_busy": False,
            "recipe_options": {"llamacpp_backend": payload.get("llamacpp_backend", "rocm")},
        }
        return 200, {"status": "success"}

    def request(self, method: str, path: str, payload: Any = None, *, timeout=None, check=True):
        self.calls.append((method, path))
        status, body = self._dispatch(method, path, payload)
        message = live.error_message(body)
        if check and (status >= 400 or message):
            raise live.LemonadeError(f"{method} {path} -> {status}: {message}")
        return status, body

    def _dispatch(self, method: str, path: str, payload: Any) -> tuple[int, Any]:
        self.current_path = path
        if path == "/health":
            for name, entry in self.loaded.items():
                entry["is_busy"] = name == self.busy_model
            loaded = [{**entry, "model_name": self._listed(entry["model_name"])} for entry in self.loaded.values()]
            return 200, {"version": "11.7.0", "all_models_loaded": loaded}
        if path == "/models":
            return 200, {"data": [{**model, "id": self._listed(model["id"])} for model in self.models.values()]}
        if path.startswith("/models/") and path.endswith("/files?include_paths=true"):
            return 200, {
                "files": [{"role": "main", "exists": True, "path": str(SERVICE_GGUF)}]
            }
        if path.startswith("/models/"):
            name = self._resolve(path.removeprefix("/models/"))
            if name not in self.models:
                return 404, {"error": {"message": f"Model not found: {name}"}}
            return 200, self.models[name]
        if path == "/load":
            return self._load(payload)
        if path == "/unload":
            self.loaded.pop(payload["model_name"], None)
            return 200, {"status": "success"}
        if path == "/pins" and method == "POST":
            # lemond persists the canonical id, whichever form the request used.
            name = self._resolve(payload["model_name"])
            self.config["pinned_models"].append(name)
            self.loaded[name]["pinned"] = True
            return 200, {"status": "success"}
        if path == "/pins":
            return 200, {
                "data": [
                    {"model_name": self._listed(name), "loaded": name in self.loaded, "load_error": None}
                    for name in self.config["pinned_models"]
                ]
            }
        if path.startswith("/pins/") and method == "DELETE":
            name = self._resolve(path.removeprefix("/pins/"))
            self.config["pinned_models"].remove(name)
            if name in self.loaded:
                self.loaded[name]["pinned"] = False
            return 200, {"status": "success"}
        if path == "/internal/set":
            self.config.update(payload)
            return 200, {"status": "success"}
        if path == "/internal/config":
            return 200, json.loads(json.dumps(self.config))
        if path == "/internal/shutdown":
            return 200, {}
        if path == "/system-info":
            return 200, {
                "model_storage": {"path": str(self.model_storage)},
                "devices": {
                    "amd_gpu": [
                        {
                            "name": "AMD Radeon 8060S",
                            "available": True,
                            "gpu_type": "integrated",
                            "family": "gfx1151",
                            "vram_gb": 0.5,
                            "virtual_mem_gb": 110.0,
                        }
                    ]
                },
                "recipes": {
                    "llamacpp": {
                        "backends": {"rocm": {"state": "installed", "devices": ["amd_gpu"]}}
                    }
                },
            }
        if path == "/completions":
            return 200, {"choices": [{"text": " Paris."}]}
        if path == "/chat/completions":
            # Inference auto-load: load a model that is not resident, then answer.
            name = payload["model"]
            if name not in self.loaded:
                status, body = self._load({"model_name": name, "ctx_size": payload.get("ctx_size", 4096)})
                if status >= 400:
                    return status, body
            return 200, {"choices": [{"message": {"role": "assistant", "content": "OK"}, "finish_reason": "stop"}]}
        if path == "/api/chat":
            # Ollama auto-load: lemond strips ":latest" and answers 404 on any load failure.
            name = payload["model"].removesuffix(":latest")
            if name not in self.loaded:
                ctx = (payload.get("options") or {}).get("num_ctx", 4096)
                status, _ = self._load({"model_name": name, "ctx_size": ctx})
                if status >= 400:
                    return 404, {"error": f"model '{name}' not found, try pulling it first"}
            return 200, {"model": name, "message": {"role": "assistant", "content": "OK"}, "done": True}
        raise AssertionError(f"unexpected request {method} {path}")

    def get(self, path: str, **kwargs):
        return self.request("GET", path, **kwargs)[1]

    def post(self, path: str, payload: Any, **kwargs):
        return self.request("POST", path, payload, **kwargs)[1]

    def stream_lines(self, path: str, payload: Any, *, timeout=None):
        self.busy_model = payload["model"]
        started_at = len(self.calls)
        yield 'data: {"choices": [{"text": " 4,"}]}'
        while ("POST", "/load") not in self.calls[started_at:]:
            time.sleep(0.001)
            yield ": keep-alive"
        yield 'data: {"choices": [{"text": " 5,"}]}'
        self.busy_model = None
        yield "data: [DONE]"


class FakeInstance:
    def __init__(self, server: FakeLemond) -> None:
        self.client = server
        self.restarts = 0

    def config_file(self) -> dict[str, Any]:
        return json.loads(json.dumps(self.client.config))

    def restart(self) -> None:
        self.restarts += 1
        self.client.loaded.clear()
        for name in self.client.config["pinned_models"]:
            self.client._load({"model_name": name})

    def extra_model(self, stem: str) -> str:
        return f"extra.{stem}.gguf"


def test_run_pins_matches_the_bare_listing_to_the_canonical_persisted_pin(capsys: pytest.CaptureFixture[str]):
    # As on the candidate: /models, /pins and /health list the imported model
    # bare, while config.json persists its canonical id.
    server = FakeLemond(models=["extra.lemonade-live-a"])
    server.listed = {"extra.lemonade-live-a": "lemonade-live-a"}
    inst = FakeInstance(server)
    inst.extra_model = lambda stem: live.IsolatedLemond.extra_model(inst, stem)

    live.run_pins(inst, ctx_size=4096, timeout=1.0)

    out = capsys.readouterr().out
    for marker in ("pin_persisted_ok", "pin_restored_ok", "pin_restored_pinned_ok", "pin_removed_ok"):
        assert marker in out
    assert server.config["pinned_models"] == []


def test_text_mode_proves_packaged_backend_and_unloads_the_model(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])

    live.run_text(
        server,
        model=MODEL,
        backend="vulkan",
        ctx_size=4096,
        expect_checkpoint="Qwen/Qwen3-0.6B-GGUF:Q8_0",
        expect_sha256=PINNED_SHA256,
        owner_of=lambda path: "llama.cpp-vulkan-gfx1151",
        executable_of=lambda pid: "/opt/llama.cpp-vulkan-gfx1151/bin/llama-server",
        digest_of=lambda path: PINNED_SHA256 if path == SERVICE_GGUF else "other",
        libraries_of=lambda pid: {"/opt/llama.cpp-vulkan-gfx1151/lib/libggml-vulkan.so"},
        repo_packages_of=lambda repo: {"llama.cpp-vulkan-gfx1151"},
    )

    out = capsys.readouterr().out
    for marker in (
        "model_sha256_ok",
        "model_provisioned_ok",
        "backend_selected_ok",
        "backend_package_ok",
        "completion_ok",
        "backend_libraries_repo_owned_ok",
        "model_unloaded_ok",
    ):
        assert marker in out
    assert "backend_executable llama-server" in out
    assert "backend_package llama.cpp-vulkan-gfx1151" in out
    assert str(SERVICE_GGUF) not in out
    assert MODEL not in server.loaded


def _passing_text_mode(server) -> None:
    live.run_text(
        server,
        model=MODEL,
        backend="vulkan",
        ctx_size=4096,
        expect_checkpoint=None,
        owner_of=lambda path: "llama.cpp-vulkan-gfx1151",
        executable_of=lambda pid: "/opt/llama.cpp-vulkan-gfx1151/bin/llama-server",
        libraries_of=lambda pid: {"/opt/llama.cpp-vulkan-gfx1151/lib/libggml-vulkan.so"},
        repo_packages_of=lambda repo: {"llama.cpp-vulkan-gfx1151"},
    )


def test_text_mode_selects_the_backend_in_its_own_load_and_saves_no_options():
    server = FakeLemond(models=[MODEL])
    original = server._dispatch
    loads = []

    def dispatch(method, path, payload):
        if path == "/load":
            loads.append(payload)
        assert not path.startswith("/internal/")
        return original(method, path, payload)

    server._dispatch = dispatch
    _passing_text_mode(server)

    assert loads == [{"model_name": MODEL, "llamacpp_backend": "vulkan", "ctx_size": 4096}]


def test_text_mode_unloads_a_model_that_was_already_resident(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])
    server._load({"model_name": MODEL})

    _passing_text_mode(server)

    assert "model_unloaded_ok" in capsys.readouterr().out
    assert MODEL not in server.loaded


def _unload_does_nothing(server) -> None:
    original = server._dispatch

    def dispatch(method, path, payload):
        if path == "/unload":
            return 500, {"error": {"message": "unload refused"}}
        return original(method, path, payload)

    server._dispatch = dispatch


def test_text_mode_fails_when_the_model_stays_resident(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])
    _unload_does_nothing(server)

    with pytest.raises(AssertionError, match="could not be unloaded: it is still resident"):
        _passing_text_mode(server)
    assert "model_unloaded_ok" not in capsys.readouterr().out


def test_text_mode_unload_failure_does_not_mask_the_check_failure(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])
    _unload_does_nothing(server)

    with pytest.raises(AssertionError, match="not llama.cpp-hip-gfx1151"):
        live.run_text(
            server,
            model=MODEL,
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint=None,
            owner_of=lambda path: "lemonade-managed",
            executable_of=lambda pid: "/var/lib/lemonade/bin/llama-server",
        )
    assert f"model_unload_failed: {MODEL} could not be unloaded" in capsys.readouterr().out


def test_text_mode_requires_the_pinned_checkpoint_and_digest():
    server = FakeLemond(models=[MODEL])

    with pytest.raises(AssertionError, match="not 'Qwen/Qwen3-0.6B-GGUF:Q4_0'"):
        live.run_text(
            server,
            model=MODEL,
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint="Qwen/Qwen3-0.6B-GGUF:Q4_0",
        )
    with pytest.raises(AssertionError, match="model_sha256 mismatch"):
        live.run_text(
            server,
            model=MODEL,
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint="Qwen/Qwen3-0.6B-GGUF:Q8_0",
            expect_sha256=PINNED_SHA256,
            digest_of=lambda path: "0" * 64,
        )
    assert ("POST", "/load") not in server.calls


def test_bound_gguf_digest_is_verified(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    gguf = tmp_path / "model.gguf"
    gguf.write_bytes(b"gguf")
    digest = hashlib.sha256(b"gguf").hexdigest()

    verify_sha256(gguf, None)
    verify_sha256(gguf, digest.upper())
    assert "model_sha256_ok" in capsys.readouterr().out
    with pytest.raises(AssertionError, match="model_sha256 mismatch"):
        verify_sha256(gguf, "0" * 64)


def test_text_mode_rejects_bundled_backend_and_still_unloads(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])

    with pytest.raises(AssertionError, match="not llama.cpp-hip-gfx1151"):
        live.run_text(
            server,
            model=MODEL,
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint=None,
            owner_of=lambda path: "lemonade-managed",
            executable_of=lambda pid: "/var/lib/lemonade/bin/llama-server",
        )

    assert MODEL not in server.loaded
    assert "model_unloaded_ok" in capsys.readouterr().out


ROCM_LIBS = {
    "/opt/llama.cpp-hip-gfx1151/lib/libggml-hip.so": "llama.cpp-hip-gfx1151",
    "/opt/llama.cpp-hip-gfx1151/lib/libllama.so": "llama.cpp-hip-gfx1151",
    "/opt/rocm/lib/libamdhip64.so.7": "hip-runtime-amd-gfx1151",
    "/opt/rocm/lib/libhsa-runtime64.so.1": "hsa-rocr-gfx1151",
}
REPO_PACKAGES = {"llama.cpp-hip-gfx1151", "hip-runtime-amd-gfx1151", "hsa-rocr-gfx1151"}
LEMOND_CACHE_BIN = Path("/var/cache/lemond-test/bin")


def _owner_from(owners: dict[str, str]):
    def owner_of(path: str) -> str:
        if path not in owners:
            raise AssertionError(f"pacman -Qo {path} exited 1: error: No package owns {path}")
        return owners[path]

    return owner_of


def _verify_libs(owners: dict[str, str], *, paths=None, backend="rocm", repo_packages=REPO_PACKAGES):
    live.verify_backend_libraries(
        set(owners) if paths is None else set(paths),
        backend=backend,
        repo="strix-halo-gfx1151",
        repo_packages=repo_packages,
        cache_bins=(LEMOND_CACHE_BIN,),
        owner_of=_owner_from(owners),
    )


def test_mapped_libraries_selects_backend_objects_from_proc_maps(tmp_path: Path):
    maps = tmp_path / "proc" / "4001" / "maps"
    maps.parent.mkdir(parents=True)
    maps.write_text(
        "\n".join(
            [
                "7f00-7f10 r-xp 00000000 00:1f 11 /opt/llama.cpp-hip-gfx1151/lib/libggml-hip.so",
                "7f10-7f20 r--p 00010000 00:1f 11 /opt/llama.cpp-hip-gfx1151/lib/libggml-hip.so",
                "7f20-7f30 r-xp 00000000 00:1f 12 /opt/rocm/lib/libamdhip64.so.7.1.0",
                "7f30-7f40 r-xp 00000000 00:1f 13 /usr/lib/libc.so.6",
                "7f40-7f50 r-xp 00000000 00:1f 14 /var/cache/lemond-test/bin/rocm/libhsa-runtime64.so.1 (deleted)",
                "7f50-7f60 rw-p 00000000 00:00 0 [heap]",
                "7f60-7f70 rw-p 00000000 00:00 0",
            ]
        )
        + "\n"
    )

    assert live.mapped_libraries(4001, proc_root=tmp_path / "proc") == {
        "/opt/llama.cpp-hip-gfx1151/lib/libggml-hip.so",
        "/opt/rocm/lib/libamdhip64.so.7.1.0",
        "/var/cache/lemond-test/bin/rocm/libhsa-runtime64.so.1",
    }
    with pytest.raises(AssertionError, match="backend_maps_unreadable"):
        live.mapped_libraries(4002, proc_root=tmp_path / "proc")


def test_backend_libraries_must_come_from_repo_packages(capsys: pytest.CaptureFixture[str]):
    _verify_libs(ROCM_LIBS)

    out = capsys.readouterr().out
    assert "backend_libraries 4" in out
    assert "backend_libraries_from_cache 0" in out
    assert "backend_library_package llama.cpp-hip-gfx1151 2" in out
    assert "backend_library_package hip-runtime-amd-gfx1151 1" in out
    assert "backend_libraries_repo_owned_ok" in out
    assert "/opt/" not in out


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda owners: owners.update({f"{LEMOND_CACHE_BIN}/rocm/libhsa-runtime64.so.1": "x"}), "from lemond's cache bin"),
        (lambda owners: owners.update({"/opt/rocm/lib/libhsa-runtime64.so.1": "hsa-rocr"}), "outside strix-halo-gfx1151"),
        (lambda owners: owners.update({"/opt/llama.cpp-hip-gfx1151/lib/libllama.so": "hip-runtime-amd-gfx1151"}), "ggml/llama/mtmd libraries are owned by"),
    ],
)
def test_backend_libraries_reject_cache_unowned_foreign_or_missing_objects(mutate, message):
    owners = dict(ROCM_LIBS)
    mutate(owners)
    with pytest.raises(AssertionError, match=message):
        _verify_libs(owners)


def test_backend_libraries_reject_unowned_objects_and_a_missing_hip_runtime():
    owners = dict(ROCM_LIBS)
    del owners["/opt/rocm/lib/libhsa-runtime64.so.1"]
    with pytest.raises(AssertionError, match="1 backend libraries are not owned by any package"):
        _verify_libs(owners, paths=ROCM_LIBS)

    del owners["/opt/rocm/lib/libamdhip64.so.7"]
    with pytest.raises(AssertionError, match="no HIP runtime mapped"):
        _verify_libs(owners)


def test_backend_libraries_require_llamacpp_objects():
    with pytest.raises(AssertionError, match="no ggml, llama, or mtmd shared object"):
        _verify_libs({"/opt/rocm/lib/libamdhip64.so.7": "hip-runtime-amd-gfx1151"})


def test_text_mode_rejects_cached_therock_runtime_and_still_unloads(capsys: pytest.CaptureFixture[str]):
    server = FakeLemond(models=[MODEL])
    libs = {**ROCM_LIBS, f"{LEMOND_CACHE_BIN}/therock/lib/libamdhip64.so.7": "unowned"}

    with pytest.raises(AssertionError, match="1 backend libraries load from lemond's cache bin"):
        live.run_text(
            server,
            model=MODEL,
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint=None,
            cache_bins=(LEMOND_CACHE_BIN,),
            owner_of=lambda path: ROCM_LIBS.get(path, "llama.cpp-hip-gfx1151"),
            executable_of=lambda pid: "/opt/llama.cpp-hip-gfx1151/bin/llama-server",
            libraries_of=lambda pid: set(libs),
            repo_packages_of=lambda repo: REPO_PACKAGES,
        )

    out = capsys.readouterr().out
    assert "completion_ok" in out
    assert "model_unloaded_ok" in out
    assert str(LEMOND_CACHE_BIN) not in out
    assert MODEL not in server.loaded


def test_text_mode_refuses_unprovisioned_model_without_loading():
    server = FakeLemond(models=[MODEL])
    server.models[MODEL]["downloaded"] = False

    with pytest.raises(AssertionError, match="model_not_provisioned"):
        live.run_text(server, model=MODEL, backend="rocm", ctx_size=4096, expect_checkpoint=None)

    assert ("POST", "/load") not in server.calls


def test_lifecycle_pins_budget_and_displacement_flows(capsys: pytest.CaptureFixture[str]):
    live.run_lifecycle(FakeInstance(FakeLemond(models=[])), expect_family="gfx1151")
    live.run_pins(FakeInstance(FakeLemond(models=[EXTRA_A])), ctx_size=4096, timeout=1.0)
    live.run_budget(FakeInstance(FakeLemond(models=[EXTRA_A])), ctx_size=4096)
    live.run_displacement(
        FakeInstance(FakeLemond(models=[EXTRA_A, EXTRA_B])), ctx_size=4096, stream_tokens=64
    )

    out = capsys.readouterr().out
    for marker in (
        "hip_discovery_ok",
        "config_persisted_ok",
        "config_preserved_ok",
        "pin_persisted_ok",
        "pin_restored_ok",
        "pin_restored_pinned_ok",
        "pin_removed_ok",
        "apu_gtt_reported_ok",
        "budget_refuse_ok",
        "gtt_counted_ok",
        "budget_admit_ok",
        "configured_budget_refuse_ok",
        "pinned_not_displaced_ok",
        "busy_window_ok",
        "in_use_not_displaced_ok",
        "busy_request_completed_ok",
        "idle_displacement_control_ok",
    ):
        assert marker in out


def test_budget_fails_when_capacity_is_dedicated_vram_only():
    server = FakeLemond(models=[EXTRA_A], capacity_gb=0.5)

    with pytest.raises(AssertionError, match="does not exceed dedicated VRAM"):
        live.run_budget(FakeInstance(server), ctx_size=4096)


def test_displacement_fails_when_a_pinned_model_is_evicted():
    server = FakeLemond(models=[EXTRA_A, EXTRA_B])
    original_load = server._load

    def evicting_load(payload):
        for entry in server.loaded.values():
            entry["pinned"] = False
        return original_load(payload)

    server._load = evicting_load

    with pytest.raises(AssertionError, match="displaced the pinned model"):
        live.run_displacement(FakeInstance(server), ctx_size=4096, stream_tokens=64)


SECRETS = "/etc/lemonade/conf.d/zz-secrets.conf"
UNREADABLE = live.UNREADABLE_CHECKSUM


def _pacman_runner(
    *,
    packagers: dict[str, str] | None = None,
    foreign: str = "",
    alterations: dict[str, tuple[str, ...]] | None = None,
    backups: str = "None",
    counted: int | None = None,
):
    """Fake pacman; `alterations` and `backups` apply to lemonade-server only."""
    packagers = packagers or {}
    alterations = alterations or {}

    def runner(argv, capture_output, text):
        command = argv[:2]
        stdout = ""
        code = 0
        if command == ["pacman", "-Qi"]:
            package = argv[2]
            stdout = f"Name : {package}\nVersion : 1-1\nPackager : {packagers.get(package, 'Repo Builder')}\n"
        elif command == ["pacman", "-Si"]:
            package = argv[2].split("/", 1)[1]
            stdout = f"Repository : strix-halo-gfx1151\nName : {package}\nVersion : 1-1\nPackager : Repo Builder\n"
        elif command == ["pacman", "-Qmq"]:
            stdout, code = foreign, 0 if foreign else 1
        elif command == ["pacman", "-Qo"]:
            path = argv[2]
            owner = live.OWNED_PATHS.get(path)
            if owner is None:
                owner = "lemonade-server" if path.endswith("lemond") else (
                    "llama.cpp-hip-gfx1151" if "hip" in path else "llama.cpp-vulkan-gfx1151"
                )
            stdout = f"{path} is owned by {owner} 1-1\n"
        elif command == ["pacman", "-Qkk"]:
            package = argv[2]
            found = alterations if package == "lemonade-server" else {}
            count = len(found) if counted is None or package != "lemonade-server" else counted
            stdout = f"{package}: 10 total files, {count} altered files\n"
            stderr = "".join(
                f"warning: {package}: {path} ({reason})\n" for path, reasons in found.items() for reason in reasons
            )
            return subprocess.CompletedProcess(argv, 1 if count else 0, stdout=stdout, stderr=stderr)
        elif command == ["pacman", "-Qii"]:
            listed = backups if argv[2] == "lemonade-server" else "None"
            stdout = f"Name : {argv[2]}\nBackup Files : {listed}\nExtended Data : pkgtype=pkg\n"
        elif argv[0] == "systemctl":
            stdout = "4242\n"
        else:
            raise AssertionError(argv)
        return subprocess.CompletedProcess(argv, code, stdout=stdout, stderr="")

    return runner


def _provenance_server() -> FakeLemond:
    server = FakeLemond(models=[])
    server.config["llamacpp"] = {
        "rocm_bin": "/opt/llama.cpp-hip-gfx1151/bin",
        "vulkan_bin": "/usr/bin/llama-server-vulkan-gfx1151",
    }
    return server


def _run_provenance(server: FakeLemond, runner) -> None:
    live.run_provenance(
        server,
        repo="strix-halo-gfx1151",
        service="lemond.service",
        runner=runner,
        executable_of=lambda pid: "/usr/bin/lemond",
        path_is_dir=lambda path: str(path).endswith("/bin"),
    )


def test_provenance_accepts_uniform_repo_family(capsys: pytest.CaptureFixture[str]):
    _run_provenance(_provenance_server(), _pacman_runner())

    out = capsys.readouterr().out
    for marker in (
        "family_packager_uniform_ok",
        "no_foreign_package_ok",
        "service_executable_owned_ok",
        "package_files_unaltered_ok",
        "engine_fetch_disabled_ok",
        "no_bundled_backend_ok",
        "provenance_ok",
    ):
        assert marker in out


@pytest.mark.parametrize("offline", [True, False])
def test_provenance_leaves_offline_to_the_host(offline: bool, capsys: pytest.CaptureFixture[str]):
    server = _provenance_server()
    server.config["offline"] = offline

    _run_provenance(server, _pacman_runner())

    assert "provenance_ok" in capsys.readouterr().out


def test_provenance_records_an_unreadable_backup_file_without_counting_it(capsys: pytest.CaptureFixture[str]):
    runner = _pacman_runner(alterations={SECRETS: (UNREADABLE,)}, backups=f"{SECRETS} [unreadable]")

    _run_provenance(_provenance_server(), runner)

    out = capsys.readouterr().out
    assert "package_backup_unreadable lemonade-server etc/lemonade/conf.d/zz-secrets.conf" in out
    assert "package_files_unaltered_ok" in out


def test_provenance_counts_unverifiable_or_drifted_files_as_altered():
    # A checksum failure on a file pacman does not list as an unreadable backup still counts.
    for backups in ("None", f"{SECRETS} [unmodified]"):
        runner = _pacman_runner(alterations={SECRETS: (UNREADABLE,)}, backups=backups)
        with pytest.raises(AssertionError, match="zz-secrets.conf \\(failed to calculate"):
            _run_provenance(_provenance_server(), runner)

    # The M4 dry-run host: service-user-owned config dirs and a hand-edited resource.
    defaults = "/usr/share/lemonade-server/resources/architecture_defaults.json"
    runner = _pacman_runner(
        alterations={
            "/etc/lemonade": ("UID mismatch", "GID mismatch"),
            SECRETS: (UNREADABLE,),
            defaults: ("Modification time mismatch", "Size mismatch", "SHA256 checksum mismatch"),
        },
        backups=f"{SECRETS} [unreadable]",
    )
    with pytest.raises(AssertionError) as caught:
        _run_provenance(_provenance_server(), runner)
    # Package-archive paths survive the scrubbed one-line error report.
    message = live.scrub_paths(str(caught.value))
    assert "etc/lemonade (GID mismatch, UID mismatch)" in message
    assert "usr/share/lemonade-server/resources/architecture_defaults.json (Modification time" in message
    assert "<path>" not in message
    assert "zz-secrets" not in message

    # A count that the named paths do not account for fails closed.
    runner = _pacman_runner(alterations={"/usr/bin/lemond": ("Size mismatch",)}, counted=2)
    with pytest.raises(AssertionError, match="counts 2 altered files but names 1"):
        _run_provenance(_provenance_server(), runner)


def test_provenance_rejects_mixed_foreign_altered_or_fetching_family():
    with pytest.raises(AssertionError, match="packager differs"):
        _run_provenance(_provenance_server(), _pacman_runner(packagers={"lemonade-app": "Other"}))
    with pytest.raises(AssertionError, match="foreign"):
        _run_provenance(_provenance_server(), _pacman_runner(foreign="lemonade-server\n"))
    with pytest.raises(AssertionError, match="altered"):
        _run_provenance(
            _provenance_server(),
            _pacman_runner(alterations={"/usr/bin/lemond": ("SHA256 checksum mismatch",)}),
        )

    fetching = _provenance_server()
    fetching.config["no_fetch_executables"] = False
    with pytest.raises(AssertionError, match="no_fetch_executables is False"):
        _run_provenance(fetching, _pacman_runner())

    bundled = _provenance_server()
    bundled.config["llamacpp"]["rocm_bin"] = "builtin"
    with pytest.raises(AssertionError, match="bundled backend"):
        _run_provenance(bundled, _pacman_runner())


# --- No engine fetch and consumer pins ---------------------------------------

LEMOND_PID = 4000


class FakeHost(live.ServiceHost):
    """ServiceHost over a fake runner and /proc tree; journal lines are injected."""

    def __init__(self, tmp_path: Path, *, environment: str = "") -> None:
        self.proc = tmp_path / "proc"
        (self.proc / str(LEMOND_PID)).mkdir(parents=True)
        (self.proc / str(LEMOND_PID) / "cmdline").write_bytes(b"/usr/bin/lemond\0")
        self.environment = environment
        self.cache_directory = ""  # 11.7's unit sets no CacheDirectory=.
        self.user_home = tmp_path / "home"
        self.journal: list[str] = []
        self.commands: list[list[str]] = []
        super().__init__("lemond.service", runner=self._run, proc_root=self.proc)

    def _run(self, argv, **kwargs):
        self.commands.append(argv)
        if argv[:2] == ["systemctl", "show"]:
            values = {
                "MainPID": str(LEMOND_PID),
                "Environment": self.environment,
                "User": "lemonade",
                "CacheDirectory": self.cache_directory,
            }
            stdout = values[argv[3]] + "\n"
        elif argv[0] == "journalctl":
            # Entry i has cursor "c<i>"; this mirrors journalctl -n 1 and --after-cursor.
            entries = list(enumerate(self.journal))
            if "-n" in argv:
                entries = entries[-int(argv[argv.index("-n") + 1]):] if entries else []
            if "--after-cursor" in argv:
                after = int(argv[argv.index("--after-cursor") + 1].removeprefix("c"))
                entries = entries[after + 1:]
            stdout = "".join(json.dumps({"__CURSOR": f"c{i}", "MESSAGE": line}) + "\n" for i, line in entries)
        else:
            raise AssertionError(f"unexpected command {argv}")
        return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr="")

    def cache_dir(self) -> Path:
        return self.user_home / ".cache" / "lemonade"


def _nofetch_setup(tmp_path: Path):
    server = FakeLemond(models=[MODEL, "Tiny-Test-Model-GGUF"])
    server.models["Tiny-Test-Model-GGUF"]["downloaded"] = False
    server.model_storage = tmp_path / "hf-cache"
    (server.model_storage / "models--Qwen--Qwen3-0.6B-GGUF" / "blobs").mkdir(parents=True)
    (server.model_storage / "models--Qwen--Qwen3-0.6B-GGUF" / "blobs" / "abc").write_bytes(b"gguf")
    host = FakeHost(tmp_path)
    (host.cache_dir() / "bin").mkdir(parents=True)
    return server, host


def _fake_text(host: FakeHost, *, journal=(), touch: Path | None = None):
    def text(client, **kwargs):
        host.journal += [f"Ensuring model loaded: {kwargs['model']}", *journal]
        if touch is not None:
            touch.write_text("x", encoding="utf-8")
        print("completion_ok")

    return text


def _run_nofetch(server, host, **kwargs):
    original = server._load

    def logged_load(payload):
        host.journal.append(f"Ensuring model loaded: {payload['model_name']}")
        return original(payload)

    server._load = logged_load
    live.run_nofetch(
        server,
        host=host,
        model=MODEL,
        missing_model=kwargs.pop("missing_model", "Tiny-Test-Model-GGUF"),
        backend=kwargs.pop("backend", "rocm"),
        ctx_size=4096,
        expect_checkpoint=None,
        expect_sha256=None,
        journal_settle=kwargs.pop("journal_settle", 0.0),
        text=kwargs.pop("text", _fake_text(host)),
        owner_of=kwargs.pop("owner_of", lambda path: "llama.cpp-hip-gfx1151"),
        executable_of=lambda pid: "/opt/llama.cpp-hip-gfx1151/bin/llama-server",
    )


AUTO_PULL_ROUTES = {"load": "/load", "inference": "/chat/completions", "ollama": "/api/chat"}
PHASES = [f"{kind}_{path}" for kind in ("preplaced", "missing") for path in AUTO_PULL_ROUTES]


def _evidence_on(server, host, *, route: str, model: str, journal=(), touch: Path | None = None, reply=None):
    """When `route` names `model`, add journal lines or a file, or replace the reply."""
    original = server._dispatch

    def dispatch(method, path, payload):
        named = (payload or {}).get("model_name") or (payload or {}).get("model") or ""
        if method == "POST" and path == route and named.removesuffix(":latest") == model:
            host.journal += list(journal)
            if touch is not None:
                touch.write_text("x", encoding="utf-8")
            if reply is not None:
                return reply
        return original(method, path, payload)

    server._dispatch = dispatch


MISSING = "Tiny-Test-Model-GGUF"
MODEL_DOWNLOAD_LINES = [
    "Model not downloaded, downloading...",
    "Model not cached, downloading...",
    "Model not cached, downloading from Hugging Face...",
    "Downloading model: unsloth/gemma-3-270m-it-GGUF",
    "Downloading component: vae",
    "Downloading 2 component(s) for collection",
    "Downloading: gemma-3-270m-it-UD-IQ2_M.gguf...",
    "Downloaded: model.gguf",
    "All files downloaded and validated",
    "Model download complete: Tiny-Test-Model-GGUF",
    "Fetching repository file list from Hugging Face",
    "Pulling model: Tiny-Test-Model-GGUF",
    "Pulling FLM model: x",
    "Pulling model with FLM: x",
    "POST /api/pull - Pulling model: x",
]
ENGINE_FETCH_LINES = [
    "Installing llama-server (version: b1234)",
    "Upgrading llama-server from b1233",
    "Version file missing; reinstalling",
    "Installing ROCm runtime",
    "Installing backend: llamacpp:rocm",
    "Installing llamacpp:rocm from the release page",
    "Downloading to: llama-b1234.zip",
    "Downloading from: the release page",
    "Downloading TheRock from the release page",
    "Downloading 3 split parts",
    "Downloading part 1/3",
    "Download complete!",
    "TheRock download complete",
    "Downloaded archive",
    "Downloaded tarball",
    "TheRock installation complete",
    "Pulling docker.io/example/llama@sha256:abc",
    "Installed llamacpp:halobox as docker.io/example/llama@sha256:abc",
]


def test_fetch_log_pattern_matches_fetches_but_not_cache_state():
    quiet = [
        "Added 'x' to cache (downloaded=1)",
        "Model already downloaded and do_not_upgrade=true, using cached version",
        "Uninstalling llamacpp:rocm",
        "2026-12-24 10:00:00.000 [Debug] (BackendManager) Installing llamacpp:rocm",
        "model 'x:latest' not found, try pulling it first",
        "Fetching executable artifacts is disabled; using installed llamacpp:rocm backend at /opt/x",
        "Ensuring model loaded: user.Qwen3-0.6B-Q8_0-GGUF",
    ]
    assert all(live.FETCH_LOG_RE.search(line) for line in MODEL_DOWNLOAD_LINES + ENGINE_FETCH_LINES)
    assert not any(live.FETCH_LOG_RE.search(line) for line in quiet)


def test_model_download_pattern_never_matches_an_engine_fetch():
    assert all(live.MODEL_DOWNLOAD_LOG_RE.search(line) for line in MODEL_DOWNLOAD_LINES)
    assert not any(live.MODEL_DOWNLOAD_LOG_RE.search(line) for line in ENGINE_FETCH_LINES)


def test_snapshot_tree_detects_new_resized_and_relinked_entries(tmp_path: Path):
    root = tmp_path / "cache"
    (root / "snapshots").mkdir(parents=True)
    (root / "blob").write_bytes(b"a")
    (root / "snapshots" / "model.gguf").symlink_to(root / "blob")
    before = live.snapshot_tree(root)

    assert live.tree_changes(before, live.snapshot_tree(root)) == []
    (root / "blob.incomplete").write_bytes(b"")
    (root / "snapshots" / "model.gguf").unlink()
    (root / "snapshots" / "model.gguf").symlink_to(root / "blob.incomplete")
    assert live.tree_changes(before, live.snapshot_tree(root)) == ["blob.incomplete", "snapshots/model.gguf"]
    assert live.snapshot_tree(tmp_path / "absent") == {}


def test_service_host_reads_only_the_named_env_keys(tmp_path: Path):
    keys = ("LEMONADE_CACHE_DIR",)
    host = FakeHost(tmp_path, environment="LEMONADE_API_KEY=secret LEMONADE_CACHE_DIR=/srv/unit")
    # The running process's environ is unreadable here, so the unit's value applies.
    assert host.service_env(keys) == {"LEMONADE_CACHE_DIR": "/srv/unit"}
    # An owner env file overrides the unit's Environment=, so the running
    # lemond's environ wins once it is readable.
    (host.proc / str(LEMOND_PID) / "environ").write_bytes(
        b"LEMONADE_API_KEY=secret\0LEMONADE_CACHE_DIR=/srv/owner\0"
    )
    assert host.service_env(keys) == {"LEMONADE_CACHE_DIR": "/srv/owner"}


def test_service_host_reads_the_journal_by_cursor(tmp_path: Path):
    host = FakeHost(tmp_path)
    assert host.journal_cursor() is None
    assert host.journal_after(None) == ([], None)
    host.journal = ["Ensuring model loaded: m", "second"]
    assert host.journal_cursor() == "c1"
    assert host.journal_after(None) == (["Ensuring model loaded: m", "second"], "c1")
    assert host.journal_after("c0") == (["second"], "c1")
    assert host.journal_after("c1") == ([], "c1")
    journal_argv = next(argv for argv in host.commands if argv[0] == "journalctl")
    assert journal_argv[:3] == ["journalctl", "-u", "lemond.service"]
    assert ["-o", "json"] == journal_argv[journal_argv.index("-o"):journal_argv.index("-o") + 2]


def test_service_host_cache_dir_prefers_argv_then_env(tmp_path: Path):
    host = FakeHost(tmp_path, environment="LEMONADE_CACHE_DIR=/srv/lemonade-cache")
    host.cache_directory = "lemonade"
    assert live.ServiceHost.cache_dir(host) == Path("/srv/lemonade-cache")
    (host.proc / str(LEMOND_PID) / "cmdline").write_bytes(b"/usr/bin/lemond\0/srv/other\0--port\0" + b"13305\0")
    assert live.ServiceHost.cache_dir(host) == Path("/srv/other")
    (host.proc / str(LEMOND_PID) / "cmdline").write_bytes(b"/usr/bin/lemond\0--port\0" + b"13305\0")
    assert live.ServiceHost.cache_dir(host) == Path("/srv/lemonade-cache")


def test_service_host_cache_dir_follows_the_unit_cache_directory(tmp_path: Path):
    # Lemonade 11.9's unit: bare ExecStart, CacheDirectory=lemonade.
    host = FakeHost(tmp_path, environment="")
    host.cache_directory = "lemonade"
    assert live.ServiceHost.cache_dir(host) == Path("/var/cache/lemonade")
    host.cache_directory = "/srv/lemonade-cache"
    assert live.ServiceHost.cache_dir(host) == Path("/srv/lemonade-cache")
    host.cache_directory = "lemonade other"
    assert live.ServiceHost.cache_dir(host) == Path("/var/cache/lemonade")
    host.cache_directory = "lemonade:lemonade-link"
    assert live.ServiceHost.cache_dir(host) == Path("/var/cache/lemonade")


def test_service_host_cache_dir_falls_back_to_the_service_user_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Lemonade 11.7's unit sets no CacheDirectory=, so the legacy dir applies.
    host = FakeHost(tmp_path, environment="")
    homes = {"lemonade": argparse.Namespace(pw_dir=str(tmp_path / "lemonade-home"))}
    monkeypatch.setattr(live.pwd, "getpwnam", homes.__getitem__)
    assert live.ServiceHost.cache_dir(host) == tmp_path / "lemonade-home" / ".cache" / "lemonade"


def test_nofetch_proves_no_engine_fetch_when_the_missing_model_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)

    _run_nofetch(server, host)

    out = capsys.readouterr().out
    markers = [
        "engine_fetch_disabled_ok",
        "missing_model_registered_ok",
        "missing_model_absent_ok",
        "completion_ok",
        "no_engine_fetch_ok",
    ]
    for path in AUTO_PULL_ROUTES:
        markers.append(f"missing_{path}_refusal ")
    for path in ("inference", "ollama"):
        markers += [
            f"preplaced_{path}_model_provisioned_ok",
            f"preplaced_{path}_backend_package_ok",
            f"preplaced_{path}_model_unloaded_ok",
            f"preplaced_{path}_autoload_ok",
        ]
    for phase in PHASES:
        markers += [f"{phase}_no_engine_fetch_log_ok", f"{phase}_backend_cache_unchanged_ok"]
    for marker in markers:
        assert marker in out
    assert "_served" not in out
    assert "missing_model_left_downloaded" not in out
    assert str(tmp_path) not in out
    for route in AUTO_PULL_ROUTES.values():
        assert ("POST", route) in server.calls
    assert MISSING not in server.loaded
    assert MODEL not in server.loaded


@pytest.mark.parametrize("first", list(AUTO_PULL_ROUTES))
def test_nofetch_allows_a_model_download_and_checks_the_engine_that_serves_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], first: str
):
    # The first path that downloads the model leaves it for the later paths.
    server, host = _nofetch_setup(tmp_path)
    server.config["offline"] = True
    server.auto_pull_paths = {AUTO_PULL_ROUTES[first]}
    _evidence_on(server, host, route=AUTO_PULL_ROUTES[first], model=MISSING, journal=MODEL_DOWNLOAD_LINES)

    _run_nofetch(server, host)

    out = capsys.readouterr().out
    paths = list(AUTO_PULL_ROUTES)
    for index, path in enumerate(paths):
        served = index >= paths.index(first)
        downloaded_before = str(index > paths.index(first)).lower()
        assert f"missing_{path}_model_downloaded_before {downloaded_before}" in out
        assert (f"missing_{path}_served" in out) is served
        assert (f"missing_{path}_backend_package_ok" in out) is served
        assert (f"missing_{path}_refusal " in out) is not served
        assert f"missing_{path}_no_engine_fetch_log_ok" in out
    assert f"missing_{first}_model_download_log_lines {len(MODEL_DOWNLOAD_LINES)}" in out
    assert f"missing_model_left_downloaded {MISSING}" in out
    assert "no_engine_fetch_ok" in out
    # The tool never deletes a model.
    assert ("POST", "/delete") not in server.calls
    assert MISSING not in server.loaded


@pytest.mark.parametrize("path", list(AUTO_PULL_ROUTES))
def test_nofetch_fails_when_a_served_missing_model_runs_on_another_engine(tmp_path: Path, path: str):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull_paths = {AUTO_PULL_ROUTES[path]}

    with pytest.raises(AssertionError, match=f"missing_{path}: the backend process is owned by other-llama"):
        _run_nofetch(server, host, owner_of=lambda executable: "other-llama")
    assert MISSING not in server.loaded


ENGINE_EVIDENCE = [
    ("journal", "the service logged 1 engine download or install lines"),
    ("backend_cache", "backend_cache changed in 1 entries"),
]


def _engine_evidence(host: FakeHost, kind: str) -> dict[str, Any]:
    if kind == "journal":
        return {"journal": ["Installing llama-server (version: b1234)"]}
    return {"touch": host.cache_dir() / "bin" / "llama-server"}


@pytest.mark.parametrize(("kind", "message"), ENGINE_EVIDENCE)
def test_nofetch_fails_on_engine_evidence_in_the_preplaced_load(tmp_path: Path, kind: str, message: str):
    server, host = _nofetch_setup(tmp_path)

    with pytest.raises(AssertionError, match=f"preplaced_load: {message}"):
        _run_nofetch(server, host, text=_fake_text(host, **_engine_evidence(host, kind)))


@pytest.mark.parametrize("path", ["inference", "ollama"])
@pytest.mark.parametrize(("kind", "message"), ENGINE_EVIDENCE)
def test_nofetch_fails_on_engine_evidence_in_a_preplaced_auto_load(
    tmp_path: Path, path: str, kind: str, message: str
):
    server, host = _nofetch_setup(tmp_path)
    _evidence_on(server, host, route=AUTO_PULL_ROUTES[path], model=MODEL, **_engine_evidence(host, kind))

    with pytest.raises(AssertionError, match=f"preplaced_{path}: {message}"):
        _run_nofetch(server, host)
    assert MODEL not in server.loaded


@pytest.mark.parametrize("path", list(AUTO_PULL_ROUTES))
@pytest.mark.parametrize(("kind", "message"), ENGINE_EVIDENCE)
def test_nofetch_fails_on_engine_evidence_in_a_missing_phase(
    tmp_path: Path, path: str, kind: str, message: str
):
    server, host = _nofetch_setup(tmp_path)
    _evidence_on(server, host, route=AUTO_PULL_ROUTES[path], model=MISSING, **_engine_evidence(host, kind))

    with pytest.raises(AssertionError, match=f"missing_{path}: {message}"):
        _run_nofetch(server, host)


def test_nofetch_preplaced_auto_load_must_start_from_the_provisioned_model(tmp_path: Path):
    server, host = _nofetch_setup(tmp_path)
    fake_text = _fake_text(host)

    def text(client, **kwargs):
        fake_text(client, **kwargs)
        server.models[MODEL]["downloaded"] = False

    with pytest.raises(AssertionError, match=f"preplaced_inference: {MODEL} is no longer downloaded"):
        _run_nofetch(server, host, text=text)


def test_nofetch_restores_a_preplaced_model_that_a_served_missing_model_displaced(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull = True
    server._load({"model_name": MODEL, "llamacpp_backend": "vulkan"})

    _run_nofetch(server, host)

    assert "preplaced_residency_restored" in capsys.readouterr().out
    assert server.loaded[MODEL]["recipe_options"]["llamacpp_backend"] == "vulkan"


@pytest.mark.parametrize("path", ["inference", "ollama"])
def test_nofetch_preplaced_auto_load_must_load_the_model(tmp_path: Path, path: str):
    server, host = _nofetch_setup(tmp_path)
    reply = (500, {"error": {"message": f"cannot open {server.model_storage}/models--Qwen/blobs/abc"}})
    _evidence_on(
        server, host, route=AUTO_PULL_ROUTES[path], model=MODEL, journal=[f"Auto-loading model: {MODEL}"], reply=reply
    )

    with pytest.raises(AssertionError, match=f"preplaced_{path}: auto-load of .* failed") as excinfo:
        _run_nofetch(server, host)
    assert str(tmp_path) not in str(excinfo.value)
    assert "cannot open <path>" in str(excinfo.value)


def test_nofetch_unloads_a_resident_preplaced_model_and_restores_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)
    server.loaded[MODEL] = {
        "model_name": MODEL,
        "pid": 50,
        "pinned": False,
        "is_busy": False,
        "recipe_options": {"llamacpp_backend": "vulkan", "ctx_size": 8192},
    }

    _run_nofetch(server, host)

    out = capsys.readouterr().out
    assert "preplaced_residency_restored" in out
    assert server.loaded[MODEL]["recipe_options"]["llamacpp_backend"] == "vulkan"
    # The missing phases run first; the model is unloaded before the pre-placed phases.
    completions = [i for i, call in enumerate(server.calls) if call == ("POST", "/chat/completions")]
    assert completions[0] < server.calls.index(("POST", "/unload")) < completions[-1]


def _resident_model_that_cannot_be_restored(server) -> None:
    server.loaded[MODEL] = {
        "model_name": MODEL,
        "pid": 50,
        "pinned": False,
        "is_busy": False,
        "recipe_options": {"llamacpp_backend": "vulkan", "ctx_size": 8192},
    }
    original = server._dispatch

    def dispatch(method, path, payload):
        if method == "POST" and path == "/load" and (payload or {}).get("llamacpp_backend") == "vulkan":
            return 500, {"error": {"message": "restore refused"}}
        return original(method, path, payload)

    server._dispatch = dispatch


def test_nofetch_restore_failure_does_not_mask_a_phase_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)
    _resident_model_that_cannot_be_restored(server)
    _evidence_on(server, host, route="/chat/completions", model=MODEL, journal=["Installing llama-server (version: b1234)"])

    with pytest.raises(AssertionError, match="preplaced_inference: the service logged 1 engine"):
        _run_nofetch(server, host)
    out = capsys.readouterr().out
    assert f"preplaced_residency_restore_failed: {MODEL} was resident" in out
    assert "preplaced_residency_restored" not in out


def test_nofetch_restore_failure_fails_when_the_phases_passed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)
    _resident_model_that_cannot_be_restored(server)

    with pytest.raises(AssertionError, match=f"{MODEL} was resident before the scenario and could not be restored"):
        _run_nofetch(server, host)
    assert "preplaced_ollama_no_engine_fetch_log_ok" in capsys.readouterr().out


def _restore_request_raises(server, exc: BaseException, *, on: tuple[str, str]) -> None:
    """Make one request of the residency restore (its /load, or the /health after it) raise."""
    original = server.request
    restoring = False

    def request(method, path, payload=None, **kwargs):
        nonlocal restoring
        if (method, path) == ("POST", "/load") and (payload or {}).get("llamacpp_backend") == "vulkan":
            restoring = True
        if restoring and (method, path) == on:
            raise exc
        return original(method, path, payload, **kwargs)

    server.request = request


@pytest.mark.parametrize(
    ("exc", "on"),
    [
        (live.error.URLError(ConnectionRefusedError(111, "Connection refused")), ("POST", "/load")),
        (ConnectionResetError(104, "Connection reset by peer"), ("POST", "/load")),
        (live.LemonadeError("GET /health -> 503: restarting"), ("GET", "/health")),
    ],
)
def test_nofetch_restore_errors_do_not_mask_a_phase_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], exc: BaseException, on: tuple[str, str]
):
    server, host = _nofetch_setup(tmp_path)
    server.loaded[MODEL] = {
        "model_name": MODEL, "pid": 50, "pinned": False, "is_busy": False,
        "recipe_options": {"llamacpp_backend": "vulkan", "ctx_size": 8192},
    }
    _restore_request_raises(server, exc, on=on)
    _evidence_on(server, host, route="/chat/completions", model=MODEL, journal=["Installing llama-server (version: b1234)"])

    with pytest.raises(AssertionError, match="preplaced_inference: the service logged 1 engine"):
        _run_nofetch(server, host)
    assert f"preplaced_residency_restore_failed: {MODEL} was resident" in capsys.readouterr().out


def test_nofetch_restore_errors_fail_when_the_phases_passed(tmp_path: Path):
    server, host = _nofetch_setup(tmp_path)
    server.loaded[MODEL] = {
        "model_name": MODEL, "pid": 50, "pinned": False, "is_busy": False,
        "recipe_options": {"llamacpp_backend": "vulkan", "ctx_size": 8192},
    }
    _restore_request_raises(server, live.error.URLError("Connection refused"), on=("POST", "/load"))

    with pytest.raises(AssertionError, match=f"{MODEL} was resident .* could not be restored: .*Connection refused"):
        _run_nofetch(server, host)


def _watch(host: FakeHost, tmp_path: Path, **kwargs) -> live.FetchWatch:
    return live.FetchWatch(
        host, backend_cache=tmp_path / "cache", baseline={}, journal_timeout=1.0, settle=0.0, **kwargs,
    )


def test_fetch_watch_windows_exclude_lines_from_before_the_phase(tmp_path: Path):
    host = FakeHost(tmp_path)
    host.journal = ["Downloading model: earlier phase"]
    with _watch(host, tmp_path, expect_log="m") as phase:
        host.journal.append("Ensuring model loaded: m")
    assert phase.journal == ["Ensuring model loaded: m"]
    assert (phase.start_cursor, phase.end_cursor) == ("c0", "c1")


def test_fetch_watch_windows_are_contiguous(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    host = FakeHost(tmp_path)
    with _watch(host, tmp_path, expect_log="m") as first:
        host.journal.append("Ensuring model loaded: m")
    first.verify("missing_ollama")
    # An install line that lands after the first window closed belongs to the
    # next window, which starts at the first one's end cursor.
    host.journal.append("Installing llama-server (version: b1234)")
    with _watch(host, tmp_path, expect_log="p", start_cursor=first.end_cursor) as second:
        host.journal.append("Ensuring model loaded: p")
    assert second.start_cursor == first.end_cursor == "c0"
    assert second.journal == ["Installing llama-server (version: b1234)", "Ensuring model loaded: p"]
    with pytest.raises(AssertionError, match="preplaced_load: the service logged 1 engine"):
        second.verify("preplaced_load")
    out = capsys.readouterr().out
    assert "missing_ollama_no_engine_fetch_log_ok" in out
    assert "preplaced_load_no_engine_fetch_log_ok" not in out


def test_fetch_watch_counts_model_downloads_and_fails_on_unknown_fetch_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    host = FakeHost(tmp_path)
    with _watch(host, tmp_path, expect_log="m") as phase:
        host.journal += ["Ensuring model loaded: m", "Downloading model: m"]
    phase.verify("missing_load")
    out = capsys.readouterr().out
    assert "missing_load_model_download_log_lines 1" in out
    assert "missing_load_engine_fetch_log_lines 0" in out

    # Wording that is not a known model download counts as an engine fetch.
    phase.journal.append("Downloading something else")
    with pytest.raises(AssertionError, match="missing_load: the service logged 1 engine"):
        phase.verify("missing_load")


@pytest.mark.parametrize(("settle", "collected"), [(0.3, True), (0.0, False)])
def test_fetch_watch_waits_for_the_journal_to_settle(tmp_path: Path, settle: float, collected: bool):
    host = FakeHost(tmp_path)
    reads = 0
    original = host.journal_after

    def journal_after(cursor):
        nonlocal reads
        reads += 1
        if reads == 2:  # journald flushes the download line one poll after the phase's own line.
            host.journal.append("Downloading model: m")
        return original(cursor)

    with _watch(host, tmp_path, expect_log="m") as phase:
        host.journal.append("Ensuring model loaded: m")
        phase.settle = settle
        host.journal_after = journal_after
    # Read 1 returns the phase's own line; only the settle wait makes read 2.
    assert ("Downloading model: m" in phase.journal) is collected


def test_nofetch_phase_windows_are_contiguous_and_charge_each_line_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    server, host = _nofetch_setup(tmp_path)
    watches: list = []
    enter = live.FetchWatch.__enter__

    def record_enter(self):
        watches.append(self)
        return enter(self)

    monkeypatch.setattr(live.FetchWatch, "__enter__", record_enter)
    _run_nofetch(server, host, journal_settle=0.01)
    # The missing phases run first; only the last window settles.
    assert [w.expect_log for w in watches] == ["Tiny-Test-Model-GGUF"] * 3 + [MODEL] * 3
    assert [w.settle > 0 for w in watches] == [False] * 5 + [True]
    for previous, current in zip(watches, watches[1:]):
        assert current.start_cursor == previous.end_cursor
    assert [line for w in watches for line in w.journal] == host.journal


def test_nofetch_checks_an_engine_line_that_lands_after_its_window(tmp_path: Path):
    server, host = _nofetch_setup(tmp_path)
    original = server._dispatch
    state = {"ollama": False, "late": False}

    def dispatch(method, path, payload):
        if (method, path) == ("POST", "/api/chat") and MISSING in (payload or {}).get("model", ""):
            state["ollama"] = True
        elif (method, path) == ("GET", f"/models/{MISSING}") and state["ollama"] and not state["late"]:
            # Read only after the last missing window closed.
            state["late"] = True
            host.journal.append("Installing llama-server (version: b1234)")
        return original(method, path, payload)

    server._dispatch = dispatch
    with pytest.raises(AssertionError, match="preplaced_load: the service logged 1 engine"):
        _run_nofetch(server, host)


def test_missing_model_defaults_to_the_env_override(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv(live.MISSING_MODEL_ENV, raising=False)
    assert live.parse_args(["nofetch"]).missing_model == live.DEFAULT_MISSING_MODEL
    monkeypatch.setenv(live.MISSING_MODEL_ENV, "Other-Absent-GGUF")
    assert live.parse_args(["nofetch"]).missing_model == "Other-Absent-GGUF"
    assert live.parse_args(["nofetch", "--missing-model", "Cli-GGUF"]).missing_model == "Cli-GGUF"


def test_nofetch_missing_model_must_be_registered_and_absent(tmp_path: Path):
    server, host = _nofetch_setup(tmp_path)
    with pytest.raises(AssertionError, match="missing_model_unregistered"):
        _run_nofetch(server, host, missing_model="user.never-registered")
    assert ("POST", "/load") not in server.calls

    server, host = _nofetch_setup(tmp_path / "second")
    server.models[MISSING]["downloaded"] = True
    with pytest.raises(AssertionError, match=f"missing_model_present: .*{live.MISSING_MODEL_ENV}"):
        _run_nofetch(server, host)
    assert ("POST", "/load") not in server.calls

    server, host = _nofetch_setup(tmp_path / "third")
    del server.models["Tiny-Test-Model-GGUF"]["downloaded"]
    with pytest.raises(AssertionError, match="missing_model_present: .*downloaded=None"):
        _run_nofetch(server, host)


def test_nofetch_missing_refusals_are_printed_without_host_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
):
    server, host = _nofetch_setup(tmp_path)
    refusal = f"Failed to download into {host.cache_dir()}/bin and {server.model_storage}/models--unsloth"
    _evidence_on(
        server, host, route="/load", model="Tiny-Test-Model-GGUF",
        journal=["Ensuring model loaded: Tiny-Test-Model-GGUF"], reply=(500, {"error": {"message": refusal}}),
    )

    _run_nofetch(server, host)

    out = capsys.readouterr().out
    assert "missing_load_refusal" in out
    assert "<backend_cache>/bin" not in out and "<backend_cache> and <path>" in out
    assert str(tmp_path) not in out


@pytest.mark.parametrize("value", [False, "true"])
def test_nofetch_requires_engine_fetches_to_be_disabled(tmp_path: Path, value: Any):
    server, host = _nofetch_setup(tmp_path)
    server.config["no_fetch_executables"] = value

    with pytest.raises(AssertionError, match=f"no_fetch_executables is {value!r}"):
        _run_nofetch(server, host)
    assert ("POST", "/load") not in server.calls


def _pinned_server() -> FakeLemond:
    zembed, zerank = "user.zembed-1-Q4_K_M-GGUF-Q4_K_M", "zerank-2-GGUF"
    server = FakeLemond(models=[zembed, zerank])
    server.models[zembed]["checkpoint"] = "example/zembed-1-Q4_K_M-GGUF:zembed-1-q4_k_m.gguf"
    server.models[zerank]["checkpoint"] = "mradermacher/zerank-2-GGUF:Q8_0"
    for pid, name in enumerate((zembed, zerank), start=200):
        server.config["pinned_models"].append(name)
        server.loaded[name] = {"model_name": name, "pid": pid, "pinned": True, "is_busy": False}
    return server


PINS = [("user.zembed-1-Q4_K_M-GGUF-Q4_K_M", "Q4_K_M"), ("zerank-2-GGUF", "Q8_0")]


def test_service_pins_accepts_pinned_loaded_consumer_models(capsys: pytest.CaptureFixture[str]):
    server = _pinned_server()

    live.run_service_pins(server, expected=PINS)

    out = capsys.readouterr().out
    assert "service_pin user.zembed-1-Q4_K_M-GGUF-Q4_K_M" in out
    assert "service_pin zerank-2-GGUF mradermacher/zerank-2-GGUF:Q8_0" in out
    assert "service_pins_ok" in out
    assert all(method == "GET" for method, _ in server.calls)


def test_service_pins_matches_a_bare_listing_to_its_canonical_pin(capsys: pytest.CaptureFixture[str]):
    zembed = "user.zembed-1-Q4_K_M-GGUF-Q4_K_M"
    server = _pinned_server()
    server.listed[zembed] = live.bare_model_name(zembed)

    live.run_service_pins(server, expected=PINS)

    out = capsys.readouterr().out
    assert "service_pin_alias user.zembed-1-Q4_K_M-GGUF-Q4_K_M zembed-1-Q4_K_M-GGUF-Q4_K_M" in out
    assert "service_pins_ok" in out
    assert live.bare_model_name("Qwen3.5-4B-GGUF") == "Qwen3.5-4B-GGUF"
    assert live.bare_model_name("user.") == "user."


def test_service_pins_never_match_a_listing_under_another_prefix():
    zembed = "user.zembed-1-Q4_K_M-GGUF-Q4_K_M"
    other = "extra." + live.bare_model_name(zembed)
    server = _pinned_server()
    # Another registration with the same checkpoint holds the pin under its own prefix.
    server.models[other] = {**server.models[zembed], "id": other}
    server.config["pinned_models"][server.config["pinned_models"].index(zembed)] = other
    server.loaded[other] = {**server.loaded.pop(zembed), "model_name": other}

    with pytest.raises(AssertionError, match=f"{zembed} is not pinned"):
        live.run_service_pins(server, expected=PINS)
    # A bare expected id is not widened to a prefixed listing either.
    with pytest.raises(AssertionError, match="is not pinned"):
        live.run_service_pins(server, expected=[(live.bare_model_name(zembed), "Q4_K_M")])


def test_service_pins_rejects_an_alias_that_resolves_to_another_model():
    zembed = "user.zembed-1-Q4_K_M-GGUF-Q4_K_M"
    bare = live.bare_model_name(zembed)
    server = _pinned_server()
    # A different model owns the bare name and holds the pin.
    server.models[bare] = {"id": bare, "downloaded": True, "checkpoint": "other/zembed-1-GGUF:Q4_K_M"}
    server.config["pinned_models"][server.config["pinned_models"].index(zembed)] = bare
    server.loaded[bare] = {**server.loaded.pop(zembed), "model_name": bare}

    with pytest.raises(AssertionError, match="resolve to different checkpoints"):
        live.run_service_pins(server, expected=PINS)


def test_service_pins_rejects_missing_unloaded_or_wrong_variant():
    server = _pinned_server()
    with pytest.raises(AssertionError, match="is not the Q4_K_M variant"):
        live.run_service_pins(server, expected=[("zerank-2-GGUF", "Q4_K_M")])

    server.config["pinned_models"].remove("zerank-2-GGUF")
    with pytest.raises(AssertionError, match="zerank-2-GGUF is not pinned"):
        live.run_service_pins(server, expected=PINS)

    server = _pinned_server()
    del server.loaded["zerank-2-GGUF"]
    with pytest.raises(AssertionError, match="is not loaded"):
        live.run_service_pins(server, expected=PINS)

    assert live.parse_expected_pins(["a=Q8_0"]) == [("a", "Q8_0")]
    with pytest.raises(SystemExit):
        live.parse_expected_pins(["a"])


CHAT_MODEL = "Qwen3.6-35B-A3B-MTP-GGUF-UD-Q4_K_XL"
PRESERVE_THINKING = '{"preserve_thinking":true}'


def _chat_pinned_server(*, loaded: bool = False) -> FakeLemond:
    server = FakeLemond(models=[CHAT_MODEL])
    server.config["pinned_models"].append(CHAT_MODEL)
    if loaded:
        server.loaded[CHAT_MODEL] = {"model_name": CHAT_MODEL, "pid": 300, "pinned": True, "is_busy": False}
    return server


def _qwen35moe(path: Path) -> str:
    assert path == SERVICE_GGUF
    return "qwen35moe"


def _pinned_chat(server, **kwargs):
    kwargs.setdefault("argv_of", _backend_argv())
    kwargs.setdefault("architecture_of", _qwen35moe)
    return live.run_pinned_chat(server, model=CHAT_MODEL, **kwargs)


def _gguf_string(text: str) -> bytes:
    return struct.pack("<Q", len(text.encode())) + text.encode()


def _gguf_bytes(kvs: list[tuple[str, int, bytes]]) -> bytes:
    """A GGUF v3 header with the given (key, value type, encoded value) pairs and no tensors."""
    out = b"GGUF" + struct.pack("<IQQ", 3, 0, len(kvs))
    for key, value_type, value in kvs:
        out += _gguf_string(key) + struct.pack("<I", value_type) + value
    return out


def _backend_argv(kwargs_value: str = PRESERVE_THINKING):
    return lambda pid: [
        "/opt/llama.cpp-hip-gfx1151/bin/llama-server",
        "--no-mmap",
        "--chat-template-kwargs",
        kwargs_value,
    ]


def test_pinned_chat_auto_loads_the_pinned_model_and_answers(capsys: pytest.CaptureFixture[str]):
    server = _chat_pinned_server()

    _pinned_chat(server)

    out = capsys.readouterr().out
    assert "chat_model_pinned_ok" in out
    assert "chat_completion_ok" in out
    assert "chat_template_kwargs_json_ok" in out
    assert "pinned_chat_model_loaded_ok" in out
    assert "pinned_chat_ok" in out
    # Read-only apart from the implicit load the chat request performs.
    assert [call for call in server.calls if call[0] != "GET"] == [("POST", "/chat/completions")]
    assert CHAT_MODEL in server.loaded


def test_pinned_chat_refuses_an_unpinned_or_absent_model_before_chatting():
    server = FakeLemond(models=[CHAT_MODEL])
    with pytest.raises(AssertionError, match="is not pinned"):
        _pinned_chat(server)
    assert ("POST", "/chat/completions") not in server.calls

    server = _chat_pinned_server()
    server.models[CHAT_MODEL]["downloaded"] = False
    with pytest.raises(AssertionError, match="model_not_provisioned"):
        _pinned_chat(server)
    assert ("POST", "/chat/completions") not in server.calls


def test_pinned_chat_rejects_quoted_chat_template_kwargs():
    # The 11.7.0-1 regression: the merged *_args kept the single quotes.
    server = _chat_pinned_server(loaded=True)
    with pytest.raises(AssertionError, match="chat-template-kwargs is not a JSON object"):
        _pinned_chat(server, argv_of=_backend_argv(f"'{PRESERVE_THINKING}'"))


def test_pinned_chat_fails_on_an_empty_reply_or_a_pin_load_error():
    server = _chat_pinned_server(loaded=True)
    original = server._dispatch

    def empty_reply(method, path, payload):
        if path == "/chat/completions":
            return 200, {"choices": [{"message": {"role": "assistant", "content": ""}, "finish_reason": "stop"}]}
        return original(method, path, payload)

    server._dispatch = empty_reply
    with pytest.raises(AssertionError, match="empty chat completion"):
        _pinned_chat(server)

    server = _chat_pinned_server(loaded=True)
    original_pins = server._dispatch

    def load_error(method, path, payload):
        status, body = original_pins(method, path, payload)
        if path == "/pins" and method == "GET":
            body["data"][0]["load_error"] = "llama-server exited with code 1"
        return status, body

    server._dispatch = load_error
    with pytest.raises(AssertionError, match="load_error"):
        _pinned_chat(server)


def _unreadable_argv(pid):
    raise AssertionError(f"backend_cmdline_unreadable: pid {pid}: Permission denied")


@pytest.mark.parametrize(
    ("argv_of", "drop_resident", "message"),
    [
        (lambda pid: ["/opt/llama.cpp-hip-gfx1151/bin/llama-server", "--no-mmap"], False, "has no --chat-template-kwargs"),
        (_unreadable_argv, False, "backend_cmdline_unreadable"),
        (_backend_argv(), True, "is not resident after the chat request"),
    ],
)
def test_pinned_chat_fails_loudly_without_backend_evidence(argv_of, drop_resident, message):
    server = _chat_pinned_server(loaded=True)
    if drop_resident:
        original = server._dispatch

        def no_residency(method, path, payload):
            status, body = original(method, path, payload)
            if path == "/health":
                body = {**body, "all_models_loaded": []}
            return status, body

        server._dispatch = no_residency
    with pytest.raises(AssertionError, match=message):
        _pinned_chat(server, argv_of=argv_of)


def test_pinned_chat_reads_the_equals_form_and_real_proc_cmdline(tmp_path: Path, capsys):
    server = _chat_pinned_server(loaded=True)
    equals_form = lambda pid: ["llama-server", f"--chat-template-kwargs={PRESERVE_THINKING}"]
    _pinned_chat(server, argv_of=equals_form)
    assert "chat_template_kwargs_json_ok" in capsys.readouterr().out

    (tmp_path / "300").mkdir()
    (tmp_path / "300" / "cmdline").write_bytes(b"llama-server\0--chat-template-kwargs\0" + PRESERVE_THINKING.encode() + b"\0")
    assert live.process_argv(300, proc_root=tmp_path) == ["llama-server", "--chat-template-kwargs", PRESERVE_THINKING]
    with pytest.raises(AssertionError, match="backend_cmdline_unreadable"):
        live.process_argv(301, proc_root=tmp_path)


def test_pinned_chat_accepts_a_reasoning_only_reply(capsys: pytest.CaptureFixture[str]):
    server = _chat_pinned_server(loaded=True)
    original = server._dispatch

    def reasoning_only(method, path, payload):
        if path == "/chat/completions":
            message = {"role": "assistant", "content": "", "reasoning_content": "Thinking."}
            return 200, {"choices": [{"message": message, "finish_reason": "stop"}]}
        return original(method, path, payload)

    server._dispatch = reasoning_only
    _pinned_chat(server)
    assert "chat_completion_ok" in capsys.readouterr().out


def test_pinned_chat_model_comes_from_the_flag_then_the_env_then_the_default(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.delenv(live.PINNED_CHAT_MODEL_ENV, raising=False)
    assert live.parse_args(["pinned-chat"]).chat_model == live.DEFAULT_PINNED_CHAT_MODEL
    assert live.DEFAULT_PINNED_CHAT_MODEL == CHAT_MODEL
    monkeypatch.setenv(live.PINNED_CHAT_MODEL_ENV, "Other-Pinned-GGUF")
    assert live.parse_args(["pinned-chat"]).chat_model == "Other-Pinned-GGUF"
    assert live.parse_args(["pinned-chat", "--chat-model", "Cli-GGUF"]).chat_model == "Cli-GGUF"


def test_gguf_architecture_reads_general_architecture_past_other_keys(tmp_path: Path):
    gguf = tmp_path / "model.gguf"
    gguf.write_bytes(
        _gguf_bytes(
            [
                ("general.type", 8, _gguf_string("model")),
                ("general.file_type", 4, struct.pack("<I", 15)),
                ("general.tags", 9, struct.pack("<IQ", 8, 2) + _gguf_string("a") + _gguf_string("bc")),
                ("general.architecture", 8, _gguf_string("qwen35moe")),
            ]
        )
    )
    assert live.gguf_architecture(gguf) == "qwen35moe"


@pytest.mark.parametrize(
    "content",
    [b"", b"NOTGGUF-at-all", _gguf_bytes([("general.name", 8, _gguf_string("x"))])],
)
def test_gguf_architecture_fails_closed_on_unreadable_or_missing_metadata(tmp_path: Path, content: bytes):
    gguf = tmp_path / "model.gguf"
    gguf.write_bytes(content)
    with pytest.raises(AssertionError, match="chat_model_architecture_unverified"):
        live.gguf_architecture(gguf)
    with pytest.raises(AssertionError, match="chat_model_architecture_unverified"):
        live.gguf_architecture(tmp_path / "absent.gguf")


def test_pinned_chat_verifies_the_qwen35_architecture_before_chatting(capsys: pytest.CaptureFixture[str]):
    server = _chat_pinned_server()
    _pinned_chat(server, architecture_of=lambda path: "qwen35")
    out = capsys.readouterr().out
    assert "chat_model_architecture qwen35" in out
    assert "chat_model_architecture_ok" in out
    assert str(SERVICE_GGUF) not in out

    server = _chat_pinned_server()
    with pytest.raises(AssertionError, match="llama is not qwen35 or qwen35moe"):
        _pinned_chat(server, architecture_of=lambda path: "llama")
    assert ("POST", "/chat/completions") not in server.calls


def test_pinned_chat_fails_closed_when_the_architecture_is_unverifiable():
    server = _chat_pinned_server()

    def unreadable(path: Path) -> str:
        raise AssertionError("chat_model_architecture_unverified: Permission denied")

    with pytest.raises(AssertionError, match="chat_model_architecture_unverified"):
        _pinned_chat(server, architecture_of=unreadable)
    assert ("POST", "/chat/completions") not in server.calls

    server = _chat_pinned_server()
    server.models[CHAT_MODEL]["recipe"] = "flm"
    with pytest.raises(AssertionError, match="not a llamacpp model"):
        _pinned_chat(server)
    assert ("POST", "/chat/completions") not in server.calls


def test_pinned_chat_requires_the_merged_preserve_thinking_default():
    # Other JSON means the qwen35/qwen35moe architecture default never merged.
    for value in ('{"enable_thinking":false}', '{"preserve_thinking":"true"}'):
        server = _chat_pinned_server(loaded=True)
        with pytest.raises(AssertionError, match="preserve_thinking"):
            _pinned_chat(server, argv_of=_backend_argv(value))


def test_pinned_chat_requires_a_stopped_reply_within_a_reasoning_safe_budget():
    with pytest.raises(ValueError, match="at least 512"):
        _pinned_chat(_chat_pinned_server(loaded=True), max_tokens=16)

    server = _chat_pinned_server(loaded=True)
    original = server._dispatch

    def truncated(method, path, payload):
        if path == "/chat/completions":
            assert payload["max_tokens"] >= 512
            message = {"role": "assistant", "content": "", "reasoning_content": "Thinking about"}
            return 200, {"choices": [{"message": message, "finish_reason": "length"}]}
        return original(method, path, payload)

    server._dispatch = truncated
    with pytest.raises(AssertionError, match="finish_reason 'length'"):
        _pinned_chat(server)


def test_nofetch_requires_journal_evidence_for_each_phase(tmp_path: Path):
    server, host = _nofetch_setup(tmp_path)
    host.journal_after = lambda cursor: ([], cursor)

    with pytest.raises(AssertionError, match="journal has no line naming"):
        live.run_nofetch(
            server,
            host=host,
            model=MODEL,
            missing_model="Tiny-Test-Model-GGUF",
            backend="rocm",
            ctx_size=4096,
            expect_checkpoint=None,
            expect_sha256=None,
            journal_timeout=0.0,
            text=lambda client, **kwargs: None,
        )


DEBUG = "2026-12-24 10:00:00.000 [Debug] "


def _log_like_lemond(server, host, *, level="debug", unload_works_for=lambda model: True):
    """Give every request the lines lemond logs at `level`."""
    original = server._dispatch

    def dispatch(method, path, payload):
        named = (payload or {}).get("model_name") or (payload or {}).get("model") or ""
        model = named.removesuffix(":latest")
        if method == "POST" and path == "/unload":
            host.journal.append(f"2026-12-24 10:00:00.000 [Info] (Router) Unload model called: {model}")
            if not unload_works_for(model):
                return 500, {"error": {"message": "unload failed"}}
        elif level == "debug" and method == "POST" and path in AUTO_PULL_ROUTES.values():
            if model in server.loaded:
                host.journal.append(f"{DEBUG}(Server) Model already loaded: {model} (residency=standard)")
            else:
                host.journal.append(f"{DEBUG}(BackendManager) Installing llamacpp:rocm")
        return original(method, path, payload)

    server._dispatch = dispatch


@pytest.mark.parametrize("auto_pull", [True, False])
def test_nofetch_passes_when_lemond_logs_at_debug_level(tmp_path, capsys, auto_pull):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull = auto_pull
    _log_like_lemond(server, host)
    _run_nofetch(server, host)
    assert "no_engine_fetch_ok" in capsys.readouterr().out


@pytest.mark.parametrize("level", ["debug", "info"])
@pytest.mark.parametrize(("model", "phase"), [(MISSING, "missing_load"), (MODEL, "preplaced_inference")])
def test_nofetch_fails_when_a_phase_leaves_its_model_resident(tmp_path, model, phase, level):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull = True
    _log_like_lemond(server, host, level=level, unload_works_for=lambda name: name != model)
    with pytest.raises(AssertionError, match=f"{phase}: {model} could not be unloaded"):
        _run_nofetch(server, host)


def test_nofetch_reports_the_engine_failure_when_the_unload_fails_too(tmp_path, capsys):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull = True
    _log_like_lemond(server, host, unload_works_for=lambda name: False)
    with pytest.raises(AssertionError, match="missing_load: the backend process is owned by other-llama"):
        _run_nofetch(server, host, owner_of=lambda executable: "other-llama")
    assert "model_unload_failed" in capsys.readouterr().out


def test_nofetch_fails_on_a_refused_container_pull(tmp_path):
    server, host = _nofetch_setup(tmp_path)
    _evidence_on(server, host, route="/load", model=MISSING,
                 journal=[f"Ensuring model loaded: {MISSING}", "Pulling docker.io/example/llama@sha256:abc"],
                 reply=(500, {"error": {"message": "pull failed"}}))
    with pytest.raises(AssertionError, match="missing_load: the service logged 1 engine"):
        _run_nofetch(server, host)


@pytest.mark.parametrize(("model", "phase"), [(MISSING, "preplaced_load"), (MODEL, "preplaced_inference")])
def test_nofetch_fails_on_a_backend_file_that_appears_between_phases(tmp_path, model, phase):
    server, host = _nofetch_setup(tmp_path)
    original = server._dispatch
    state = {"ollama": False}

    def dispatch(method, path, payload):
        if (method, path) == ("POST", "/api/chat"):
            state["ollama"] = True
        elif (method, path) == ("GET", f"/models/{model}") and state["ollama"]:
            # The tool reads this model between the previous phase and `phase`.
            (host.cache_dir() / "bin" / "late-engine").write_text("x")
        return original(method, path, payload)

    server._dispatch = dispatch
    with pytest.raises(AssertionError, match=f"{phase}: backend_cache changed in 1 entries"):
        _run_nofetch(server, host)


def test_nofetch_checks_and_unloads_a_model_whose_request_failed_after_the_load(tmp_path, capsys):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull = True
    original = server._dispatch

    def dispatch(method, path, payload):
        reply = original(method, path, payload)
        if (method, path) == ("POST", "/chat/completions") and (payload or {}).get("model") == MISSING:
            return 500, {"error": {"message": "completion failed"}}
        return reply

    server._dispatch = dispatch
    _run_nofetch(server, host)
    out = capsys.readouterr().out
    assert "missing_inference_refusal" in out
    assert "missing_inference_backend_package_ok" in out
    assert "missing_inference_model_unloaded_ok" in out
    assert MISSING not in server.loaded


def _make_resident(server, model: str) -> None:
    server.loaded[model] = {
        "model_name": model, "pid": 50, "pinned": False, "is_busy": False,
        "recipe_options": {"llamacpp_backend": "rocm"},
    }


def test_nofetch_fails_when_the_resident_model_cannot_be_unloaded_first(tmp_path):
    server, host = _nofetch_setup(tmp_path)
    _make_resident(server, MODEL)
    _unload_does_nothing(server)

    def text(client, **kwargs):
        raise AssertionError("preplaced_load started on a loaded model")

    with pytest.raises(AssertionError, match=f"preplaced_initial: {MODEL} could not be unloaded: it is still resident"):
        _run_nofetch(server, host, text=text)


@pytest.mark.parametrize("path", list(AUTO_PULL_ROUTES))
def test_nofetch_unloads_a_missing_model_whose_request_gets_no_reply(tmp_path, path):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull_paths = {AUTO_PULL_ROUTES[path]}
    original = server._dispatch

    def dispatch(method, route, payload):
        reply = original(method, route, payload)
        if (method, route) == ("POST", AUTO_PULL_ROUTES[path]):
            assert MISSING in server.loaded
            raise TimeoutError("timed out")
        return reply

    server._dispatch = dispatch
    with pytest.raises(TimeoutError, match="timed out"):
        _run_nofetch(server, host)
    assert MISSING not in server.loaded


@pytest.mark.parametrize("path", ["inference", "ollama"])
def test_nofetch_fails_when_a_preplaced_auto_load_runs_on_another_engine(tmp_path, path):
    server, host = _nofetch_setup(tmp_path)
    original = server._dispatch
    serving = {"path": None}

    def dispatch(method, route, payload):
        if method == "POST" and route in AUTO_PULL_ROUTES.values():
            serving["path"] = route
        return original(method, route, payload)

    server._dispatch = dispatch

    def owner_of(executable):
        return "other-llama" if serving["path"] == AUTO_PULL_ROUTES[path] else "llama.cpp-hip-gfx1151"

    with pytest.raises(AssertionError, match=f"preplaced_{path}: the backend process is owned by other-llama"):
        _run_nofetch(server, host, owner_of=owner_of)
    assert MODEL not in server.loaded


@pytest.mark.parametrize(("model", "phase"), [(MISSING, "missing_inference"), (MODEL, "preplaced_inference")])
def test_nofetch_fails_when_a_served_model_is_not_resident(tmp_path, model, phase):
    server, host = _nofetch_setup(tmp_path)
    server.auto_pull_paths = {"/chat/completions"}
    original = server._dispatch

    def dispatch(method, path, payload):
        reply = original(method, path, payload)
        if (method, path) == ("POST", "/chat/completions") and payload["model"] == model:
            del server.loaded[model]
        return reply

    server._dispatch = dispatch
    with pytest.raises(AssertionError, match=f"{phase}: {model} is not resident after the request"):
        _run_nofetch(server, host)


def test_nofetch_missing_model_must_not_be_resident(tmp_path):
    server, host = _nofetch_setup(tmp_path)
    _make_resident(server, MISSING)
    with pytest.raises(AssertionError, match=f"missing_model_resident: {MISSING} is already loaded"):
        _run_nofetch(server, host)
    assert ("POST", "/load") not in server.calls


def test_nofetch_checks_the_preplaced_load_against_the_backend_cache(tmp_path):
    server, host = _nofetch_setup(tmp_path)
    fake_text = _fake_text(host)
    seen = {}

    def text(client, **kwargs):
        seen.update(kwargs)
        fake_text(client, **kwargs)

    _run_nofetch(server, host, text=text, backend="vulkan")
    assert seen["cache_bins"] == (host.cache_dir() / "bin",)
    assert seen["backend"] == "vulkan"


def test_nofetch_charges_a_line_between_the_preplaced_phases_to_the_next_one(tmp_path):
    server, host = _nofetch_setup(tmp_path)
    engine_line = "Installing llama-server (version: b1234)"
    original = server._dispatch

    def dispatch(method, path, payload):
        if (method, path) == ("GET", f"/models/{MODEL}") and engine_line not in host.journal:
            # The tool first reads this model after the preplaced_load window closed.
            host.journal.append(engine_line)
        return original(method, path, payload)

    server._dispatch = dispatch
    with pytest.raises(AssertionError, match="preplaced_inference: the service logged 1 engine"):
        _run_nofetch(server, host)


@pytest.mark.parametrize("exc", [live.LemonadeError("unload failed"), live.error.URLError("connection refused")])
def test_nofetch_unload_errors_do_not_mask_a_phase_failure(tmp_path, capsys, exc):
    server, host = _nofetch_setup(tmp_path)
    original = server._dispatch

    def dispatch(method, path, payload):
        if (method, path) == ("POST", "/unload"):
            raise exc
        return original(method, path, payload)

    server._dispatch = dispatch
    reply = (500, {"error": {"message": "refused"}})
    _evidence_on(
        server, host, route="/chat/completions", model=MODEL, journal=[f"Auto-loading model: {MODEL}"], reply=reply
    )
    with pytest.raises(AssertionError, match="preplaced_inference: auto-load of .* failed: refused"):
        _run_nofetch(server, host)
    assert "model_unload_failed: preplaced_inference: " in capsys.readouterr().out


def test_fetch_watch_evidence_errors_do_not_mask_a_phase_failure(tmp_path):
    host = FakeHost(tmp_path)

    def journal_after(cursor):
        raise AssertionError("journalctl failed")

    host.journal_after = journal_after
    with pytest.raises(RuntimeError, match="phase failed"):
        with _watch(host, tmp_path, expect_log="m"):
            raise RuntimeError("phase failed")
    with pytest.raises(AssertionError, match="journalctl failed"):
        with _watch(host, tmp_path, expect_log="m"):
            pass
