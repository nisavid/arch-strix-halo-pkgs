from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib


REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from gemma4_smoke_common import (
    long_decode_max_model_len,
    validate_basic_chat_text,
    validate_known_answer_text,
    validate_long_decode_text,
)
from inference.runner import _assertion_failures
from inference.scenario_loader import load_scenarios

# vLLM 0.30.0 (ced6857a) logs "Using TRITON Unquantized MoE backend out of
# potential backends: [...]." from fused_moe/oracle/unquantized.py. The
# backend list varies by platform, so scenarios match the stable prefix.
TRITON_UNQUANTIZED_MOE_LOG = (
    "Using TRITON Unquantized MoE backend out of potential backends"
)
STALE_UNQUANTIZED_MOE_LOG = "backend for Unquantized MoE"


def test_e2b_long_decode_gate_dry_plan_preserves_binding_envelope_and_logs(tmp_path):
    model_id = "google/gemma-4-E2B-it"
    scenario_id = "vllm.gemma4.e2b.server.long-decode"
    local_model = tmp_path / "checkpoint"
    run_root = tmp_path / "run"
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools/run_inference_scenarios.py"),
         "--scenario", scenario_id, "--model-path", f"{model_id}={local_model}",
         "--run-root", str(run_root), "--dry-run"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        env={**os.environ, "PYTHONPYCACHEPREFIX": "/tmp"},
    )

    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["selected_ids"] == [scenario_id]
    assert plan["execution_mode"] == "serial"
    entry = plan["planned"][0]
    assert entry["model"] == model_id
    assert entry["command"][2] == str(local_model)
    log = run_root / "scenarios" / scenario_id / "server.log"
    assert entry["server_log_path"] == str(log)

    helper = subprocess.run(
        [*entry["command"], "--dry-run"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        env={**os.environ, "PYTHONPYCACHEPREFIX": "/tmp"},
    )
    assert helper.returncode == 0, helper.stderr
    helper_plan = json.loads(helper.stdout)
    command = helper_plan["server_command"]
    assert command[command.index("serve") + 1] == str(local_model)
    assert command[command.index("--gpu-memory-utilization") + 1] == "0.35"
    assert command[command.index("--max-model-len") + 1] == "1536"
    assert helper_plan["served_model_name"] == model_id
    assert helper_plan["server_log"] == str(log)
    assert helper_plan["long_decode_validation"]["min_completion_tokens"] == 1025
    assert helper_plan["long_decode_validation"]["required_finish_reason"] == "stop"
    request = helper_plan["long_decode_request_payload"]
    assert request["model"] == model_id
    assert request["max_tokens"] == 1250
    assert "count from 1 to 250" in request["messages"][0]["content"]
    assert "known_answer_request_payload" in helper_plan
    assert not run_root.exists()


def test_e2b_long_decode_gate_requires_explicit_validation_window_selection():
    def selected_ids(*selection):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools/run_inference_scenarios.py"),
             "--engine", "vllm", "--model", "google/gemma-4-E2B-it",
             *selection, "--dry-run"],
            cwd=REPO_ROOT, capture_output=True, text=True, check=False,
            env={**os.environ, "PYTHONPYCACHEPREFIX": "/tmp"},
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)["selected_ids"]

    broad = selected_ids()
    assert "vllm.gemma4.e2b.server.basic" in broad
    assert "vllm.gemma4.e2b.server.long-decode" not in broad
    assert "vllm.gemma4.e2b.server.long-decode" in selected_ids("--include-validation-window")
    assert "vllm.gemma4.e2b.server.long-decode" in selected_ids("--tag", "validation-window")


def test_granite_catalog_entries_supply_only_pinned_fixture_inputs():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    granite = {
        scenario.id: scenario
        for scenario in scenarios
        if scenario.source_path.name == "vllm-granite.toml"
    }
    assert set(granite) == {
        "vllm.granite3_1.1b-a400m.server.basic",
        "vllm.granite3_1.1b-a400m.server.tool",
        "vllm.granite3_1.1b-a400m.server.structured",
    }
    for mode in ("basic", "tool", "structured"):
        scenario = granite[f"vllm.granite3_1.1b-a400m.server.{mode}"]
        assert {"granite", "server", "correctness", "validation-window"} <= set(
            scenario.tags
        )
        assert scenario.definition["given"] == {
            "engine": "vllm",
            "model": "ibm-granite/granite-3.1-1b-a400m-instruct",
            "tool": f"granite_server_smoke.{mode}",
        }
        assert set(scenario.definition) == {
            "id", "summary", "tags", "source_url", "model_provenance", "given"
        }


def test_tracked_inference_scenarios_cover_vllm_llamacpp_and_lemonade():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")

    ids = {scenario.id for scenario in scenarios}
    engines = {scenario.engine for scenario in scenarios}
    tags_by_id = {scenario.id: set(scenario.tags) for scenario in scenarios}

    assert "vllm.gemma4.26b-a4b.text.basic" in ids
    assert "vllm.gemma4.26b-a4b.server.basic" in ids
    assert "vllm.gemma4.e2b.server.reasoning" in ids
    assert "vllm.gemma4.e2b.server.tool" in ids
    assert "vllm.gemma4.e2b.server.structured" in ids
    assert "vllm.gemma4.e2b.server.benchmark-lite" in ids
    assert "vllm.gemma4.e2b.server.image" in ids
    assert "vllm.gemma4.e2b.server.attn-triton" in ids
    assert "vllm.gemma4.e2b.server.attn-aiter-fa-blocked" in ids
    assert "vllm.gemma4.e2b.text.compiled" in ids
    assert "vllm.gemma4.26b-a4b.text.compiled" in ids
    assert "vllm.gemma4.26b-a4b.server.moe-aiter" in ids
    assert "vllm.torchao.tiny.generate" in ids
    assert "vllm.gemma4.e2b.torchao.real-model" in ids
    assert "vllm.qwen3_5.0_8b.text.basic" in ids
    assert "vllm.qwen3_5.0_8b.text.compiled" in ids
    assert "vllm.qwen3_5.0_8b.text.flash-attn-ck" in ids
    assert "vllm.qwen3_5.9b-awq.text.basic" in ids
    assert "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-control" in ids
    assert (
        "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-compiled" in ids
    )
    assert "vllm.qwen3_6.35b-a3b.server.reasoning" in ids
    assert "vllm.qwen3_6.35b-a3b.server.reasoning-disabled" in ids
    assert "vllm.qwen3_6.35b-a3b.server.mtp" in ids
    assert "vllm.qwen3_6.35b-a3b.server.tool" in ids
    assert "vllm.qwen3_6.35b-a3b.server.benchmark-lite" in ids
    assert "vllm.qwen3_6.35b-a3b.server.advanced-selectors" in ids
    assert "vllm.qwen3_6.35b-a3b.server.long-context-reduced" in ids
    assert "vllm.qwen3_6.35b-a3b.server.media-embedding" in ids
    assert "vllm.speculative.eagle3.qwen3_6.35b-a3b.server.benchmark-lite" in ids
    assert (
        "vllm.speculative.eagle3.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
        in ids
    )
    assert "vllm.speculative.dflash.qwen3_6.35b-a3b.server.benchmark-lite" in ids
    assert (
        "vllm.speculative.dflash.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
        in ids
    )
    assert "vllm.speculative.mtp.qwen3_6.35b-a3b.server.benchmark-lite" in ids
    assert (
        "vllm.speculative.mtp.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
        in ids
    )
    assert "flash-attn.triton-amd.backend-import" in ids
    assert "flash-attn.triton-amd.qkvpacked-tiny" in ids
    assert "flash-attn.ck.varlen-tiny" in ids
    assert "flash-attn.ck.varlen-tiny-d256" in ids
    assert "flash-attn.ck.varlen-paged-kv" in ids
    assert "vllm.pooling.zembed-1.embeddings" in ids
    assert "vllm.pooling.zerank-2.rerank" in ids
    assert "transformers.zeroentropy.zembed-1.embeddings" in ids
    assert "transformers.zeroentropy.zerank-2.rerank" in ids
    assert "vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors" in ids
    assert "vllm.qwen3_5.35b-a3b-gptq-int4.text.basic" in ids
    assert "vllm.qwen3_6.35b-a3b-nvfp4.text.unsupported-rocm-gfx1151" in ids
    assert "llama.cpp.hip.help" in ids
    assert "llama.cpp.vulkan.help" in ids
    assert "lemonade.cli.help" in ids
    assert "lemonade.server.help" in ids
    assert "lemonade.pooling.zembed-1-q4-k-m.embeddings" in ids
    assert "lemonade.pooling.bge-reranker-v2-m3.rerank" in ids
    assert "lemonade.reranking.zerank-2.selected-logit" in ids
    assert "torch-migraphx.pt2e.quantizer-import" in ids
    assert "torch-migraphx.resnet-tiny.dynamo" in ids
    assert "torch-migraphx.resnet-tiny.pt2e" in ids
    assert engines == {
        "vllm",
        "llama.cpp",
        "lemonade",
        "transformers",
        "torch-migraphx",
        "flash-attn",
    }
    assert "smoke" in tags_by_id["vllm.gemma4.26b-a4b.text.basic"]
    assert "exploratory" in tags_by_id["vllm.gemma4.e2b.server.image"]
    assert "kernel-probe" in tags_by_id["vllm.gemma4.e2b.server.attn-triton"]
    assert "exploratory" in tags_by_id["vllm.gemma4.e2b.server.attn-triton"]
    assert "kernel-probe" in tags_by_id[
        "vllm.gemma4.e2b.server.attn-aiter-fa-blocked"
    ]
    assert "flash-attention" in tags_by_id[
        "vllm.gemma4.e2b.server.attn-aiter-fa-blocked"
    ]
    assert "blocked" in tags_by_id[
        "vllm.gemma4.e2b.server.attn-aiter-fa-blocked"
    ]
    assert "compiled-probe" in tags_by_id["vllm.gemma4.e2b.text.compiled"]
    assert "blocked" not in tags_by_id["vllm.gemma4.e2b.text.compiled"]
    assert "kernel-probe" in tags_by_id["vllm.gemma4.26b-a4b.server.moe-aiter"]
    assert "quantization-probe" in tags_by_id["vllm.gemma4.e2b.torchao.real-model"]
    assert "exploratory" in tags_by_id["vllm.gemma4.e2b.torchao.real-model"]
    assert "blocked" not in tags_by_id["vllm.gemma4.e2b.torchao.real-model"]
    assert "pt2e" in tags_by_id["torch-migraphx.pt2e.quantizer-import"]
    assert "quantization-probe" in tags_by_id[
        "torch-migraphx.pt2e.quantizer-import"
    ]
    assert "compiled-probe" in tags_by_id["torch-migraphx.resnet-tiny.dynamo"]
    assert "resnet" in tags_by_id["torch-migraphx.resnet-tiny.dynamo"]
    assert "pt2e" in tags_by_id["torch-migraphx.resnet-tiny.pt2e"]
    assert "compiled-probe" in tags_by_id["torch-migraphx.resnet-tiny.pt2e"]
    assert "quantization-probe" in tags_by_id["torch-migraphx.resnet-tiny.pt2e"]
    assert "qwen3.5" in tags_by_id["vllm.qwen3_5.0_8b.text.basic"]
    assert "compiled-probe" in tags_by_id["vllm.qwen3_5.0_8b.text.compiled"]
    assert "kernel-probe" in tags_by_id["vllm.qwen3_5.0_8b.text.flash-attn-ck"]
    assert "blocked" in tags_by_id["vllm.qwen3_5.0_8b.text.flash-attn-ck"]
    assert "safetensors" in tags_by_id[
        "vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors"
    ]
    assert "control" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-control"
    ]
    assert "compiled-probe" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-compiled"
    ]
    assert "server" in tags_by_id["vllm.qwen3_6.35b-a3b.server.reasoning"]
    assert "exploratory" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.server.reasoning"
    ]
    assert "mtp" in tags_by_id["vllm.qwen3_6.35b-a3b.server.mtp"]
    assert "tool" in tags_by_id["vllm.qwen3_6.35b-a3b.server.tool"]
    assert "benchmark-lite" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.server.benchmark-lite"
    ]
    assert "advanced-selectors" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.server.advanced-selectors"
    ]
    assert "long-context" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.server.long-context-reduced"
    ]
    assert "multimodal" in tags_by_id[
        "vllm.qwen3_6.35b-a3b.server.media-embedding"
    ]
    assert "eagle3" in tags_by_id[
        "vllm.speculative.eagle3.qwen3_6.35b-a3b.server.benchmark-lite"
    ]
    assert "dflash" in tags_by_id[
        "vllm.speculative.dflash.qwen3_6.35b-a3b.server.benchmark-lite"
    ]
    assert "mtp" in tags_by_id[
        "vllm.speculative.mtp.qwen3_6.35b-a3b.server.benchmark-lite"
    ]
    assert tags_by_id["flash-attn.triton-amd.backend-import"] >= {
        "smoke",
        "flash-attention",
        "triton-amd",
    }
    assert tags_by_id["flash-attn.triton-amd.qkvpacked-tiny"] >= {
        "smoke",
        "flash-attention",
        "triton-amd",
        "kernel-probe",
    }
    # The CK-built package no longer depends on AITER, so the Triton AMD
    # scenarios stay out of broad selections and name the AITER requirement.
    for scenario_id in [
        "flash-attn.triton-amd.backend-import",
        "flash-attn.triton-amd.qkvpacked-tiny",
        "vllm.flash-attn.triton-amd.vit-wrapper",
    ]:
        assert tags_by_id[scenario_id] >= {"exploratory", "aiter"}
    assert "blocked" not in tags_by_id[
        "vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors"
    ]
    assert "gptq" in tags_by_id["vllm.qwen3_5.35b-a3b-gptq-int4.text.basic"]
    assert "int4" in tags_by_id["vllm.qwen3_5.35b-a3b-gptq-int4.text.basic"]
    assert "awq" in tags_by_id["vllm.qwen3_5.9b-awq.text.basic"]
    assert "native-awq" in tags_by_id["vllm.qwen3_5.9b-awq.text.basic"]
    assert "blocked" in tags_by_id[
        "vllm.qwen3_6.35b-a3b-nvfp4.text.unsupported-rocm-gfx1151"
    ]
    assert "pooling" in tags_by_id["vllm.pooling.zembed-1.embeddings"]
    assert "embeddings" in tags_by_id[
        "vllm.pooling.zembed-1.embeddings"
    ]
    assert "rerank" in tags_by_id["vllm.pooling.zerank-2.rerank"]
    assert "zeroentropy" in tags_by_id["vllm.pooling.zerank-2.rerank"]
    assert "flex-attention" in tags_by_id["vllm.pooling.zerank-2.rerank"]
    assert "integration" in tags_by_id["lemonade.reranking.zerank-2.selected-logit"]
    assert "selected-logit" in tags_by_id[
        "lemonade.reranking.zerank-2.selected-logit"
    ]


# vLLM v0.30.0 (ced6857a) Gemma4Config.verify_and_update_config forces
# TRITON_ATTN for every layer when head sizes differ (256 sliding, 512 full)
# and FA4 is unavailable, which it always is on ROCm. The ROCm selector then
# logs the configured backend with its "--attention-backend" wording.
GEMMA4_FORCED_TRITON_LINE = (
    "Gemma4 model has heterogeneous head dimensions "
    "{'sliding_attention': 256, 'full_attention': 512}. "
    "FA4 not available, forcing TRITON_ATTN backend."
)
GEMMA4_TRITON_SELECTED_LINE = (
    "Using TRITON_ATTN backend (selected via --attention-backend)."
)
GEMMA4_PROMOTED_IDS = (
    "vllm.gemma4.26b-a4b.text.basic",
    "vllm.gemma4.26b-a4b.server.basic",
    "vllm.gemma4.e2b.server.basic",
)


def _gemma4_scenarios():
    return [
        scenario
        for scenario in load_scenarios(REPO_ROOT / "inference/scenarios")
        if scenario.source_path.name == "vllm-gemma4.toml"
    ]


def _backend_log_source(scenario) -> str:
    tool = scenario.definition["given"]["tool"]
    return "server_log" if tool.startswith("gemma4_server_smoke.") else "output"


def _forces_attention_backend(scenario) -> bool:
    argv = (scenario.definition.get("when") or {}).get("argv") or []
    return "--attention-backend" in argv


def test_gemma4_promoted_scenarios_gate_on_output_correctness_without_aiter():
    by_id = {scenario.id: scenario for scenario in _gemma4_scenarios()}

    for scenario_id in GEMMA4_PROMOTED_IDS:
        scenario = by_id[scenario_id]
        when = scenario.definition.get("when") or {}
        env = when.get("env") or {}
        assert not any(key.startswith("VLLM_ROCM_USE_AITER") for key in env), (
            scenario_id
        )
        assert "aiter" not in scenario.tags
        assert "exploratory" not in scenario.tags
        assert {"--known-answer", "--long-decode"} <= set(when.get("argv") or [])
        assertions = scenario.definition["then"]["assert"]
        for marker in ("basic_ok", "known_answer_ok", "long_decode_ok"):
            assert {"kind": "stdout.contains", "value": marker} in assertions
        assert {"kind": "exit_code.equals", "value": 0} in assertions


def test_gemma4_26b_long_decode_crosses_the_1024_token_sliding_window():
    # 26B-A4B slides over 1024 tokens; counting to 250 is 1146 generated
    # tokens after a 68-token prompt. E2B (512-token window) keeps 150.
    by_id = {scenario.id: scenario for scenario in _gemma4_scenarios()}

    for scenario_id, count in (
        ("vllm.gemma4.26b-a4b.text.basic", "250"),
        ("vllm.gemma4.26b-a4b.server.basic", "250"),
    ):
        argv = by_id[scenario_id].definition["when"]["argv"]
        assert argv[argv.index("--long-decode-count") + 1] == count, scenario_id

    e2b_argv = by_id["vllm.gemma4.e2b.server.basic"].definition["when"]["argv"]
    assert "--long-decode-count" not in e2b_argv


def test_gemma4_26b_scenarios_expect_auto_selected_triton_moe():
    by_id = {scenario.id: scenario for scenario in _gemma4_scenarios()}

    text = by_id["vllm.gemma4.26b-a4b.text.basic"]
    server = by_id["vllm.gemma4.26b-a4b.server.basic"]

    assert {
        "kind": "output.contains",
        "value": "Using TRITON Unquantized MoE backend",
    } in text.definition["then"]["assert"]
    assert {
        "kind": "server_log.contains",
        "value": "Using TRITON Unquantized MoE backend",
    } in server.definition["then"]["assert"]


def test_gemma4_default_backend_scenarios_assert_predicted_triton_attention():
    checked = []
    for scenario in _gemma4_scenarios():
        tool = scenario.definition["given"]["tool"]
        if not tool.startswith("gemma4_") or _forces_attention_backend(scenario):
            continue
        checked.append(scenario.id)
        source = _backend_log_source(scenario)
        assertions = scenario.definition["then"]["assert"]
        for line in (GEMMA4_FORCED_TRITON_LINE, GEMMA4_TRITON_SELECTED_LINE):
            assert {"kind": f"{source}.contains", "value": line} in assertions, (
                scenario.id
            )
        prediction = scenario.definition["attention_backend"]
        assert prediction["expected"] == "TRITON_ATTN"
        # Static until a live w2a-validate run confirms it; a live run that
        # shows another backend corrects the assertion with evidence.
        assert prediction["evidence"] == "static-prediction"
        assert "ced6857a" in prediction["basis"]
        assert all(
            "ROCM_AITER" not in str(assertion.get("value", ""))
            for assertion in assertions
        ), scenario.id

    assert set(GEMMA4_PROMOTED_IDS) <= set(checked)
    assert "vllm.gemma4.e2b.server.attn-triton" not in checked


def test_gemma4_scenarios_only_enable_aiter_in_tagged_probes():
    for scenario in _gemma4_scenarios():
        env = (scenario.definition.get("when") or {}).get("env") or {}
        argv = (scenario.definition.get("when") or {}).get("argv") or []
        wants_aiter = (
            env.get("VLLM_ROCM_USE_AITER") == "1"
            or env.get("VLLM_ROCM_USE_AITER_MOE") == "1"
            or any("AITER" in str(arg).upper() for arg in argv)
        )
        if wants_aiter:
            assert {"aiter", "exploratory"} <= set(scenario.tags), scenario.id


def test_gemma4_moe_probes_match_vllm_0_30_backend_log():
    by_id = {scenario.id: scenario for scenario in _gemma4_scenarios()}
    expected = {
        "vllm.gemma4.26b-a4b.server.moe-triton": "Using TRITON Unquantized MoE backend",
        "vllm.gemma4.26b-a4b.server.moe-auto": "Unquantized MoE backend out of potential backends",
        "vllm.gemma4.26b-a4b.server.moe-aiter": "Using ROCm AITER Unquantized MoE backend",
    }
    for scenario_id, value in expected.items():
        assert {"kind": "server_log.contains", "value": value} in by_id[
            scenario_id
        ].definition["then"]["assert"], scenario_id


def test_gemma4_aiter_flash_attention_probe_records_current_blocker():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    probe = by_id["vllm.gemma4.e2b.server.attn-aiter-fa-blocked"]

    assert probe.model == "google/gemma-4-E2B-it"
    assert set(probe.tags) >= {
        "smoke",
        "gemma4",
        "server",
        "kernel-probe",
        "flash-attention",
        "aiter",
        "blocked",
        "exploratory",
    }
    assert probe.definition["given"]["tool"] == "gemma4_server_smoke.basic"
    assert probe.definition["when"]["argv"] == [
        "--attention-backend",
        "ROCM_AITER_FA",
        "--max-model-len",
        "128",
        "--max-num-batched-tokens",
        "32",
        "--startup-timeout",
        "90",
    ]

    assertions = probe.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 1},
        {
            "kind": "server_log.contains",
            "value": "Selected backend AttentionBackendEnum.ROCM_AITER_FA is not valid",
        },
        {"kind": "server_log.contains", "value": "compute capability not supported"},
    ):
        assert expected in assertions


def test_qwen_recipe_surfaces_link_runnable_local_scenarios():
    scenario_path = REPO_ROOT / "inference/scenarios/vllm-qwen.toml"
    document = tomllib.loads(scenario_path.read_text(encoding="utf-8"))
    surfaces = {surface["id"]: surface for surface in document["recipe_surface"]}
    runnable_ids = {
        scenario.id for scenario in load_scenarios(REPO_ROOT / "inference/scenarios")
    }

    expected_ids = {
        "vllm.qwen.recipe.qwen3_6.server.reasoning",
        "vllm.qwen.recipe.qwen3_6.server.mtp",
        "vllm.qwen.recipe.qwen3_5.server.throughput_text",
        "vllm.qwen.recipe.qwen3_5.server.throughput_multimodal",
        "vllm.qwen.recipe.qwen3_5.server.latency_mtp",
        "vllm.qwen.recipe.qwen3_5.server.tool_calling",
        "vllm.qwen.recipe.qwen3_5.benchmark.openai_chat",
        "vllm.qwen.recipe.qwen3_5.client.openai_multimodal",
        "vllm.qwen.recipe.qwen3_5.server.long_context_yarn",
        "vllm.qwen.recipe.qwen3_8.quark_amp",
        "vllm.qwen.recipe.qwen3_5.awq_native",
    }
    allowed_statuses = {"validated", "tracked", "planned", "advisory-only"}

    assert expected_ids <= set(surfaces)
    assert all(surface["status"] in allowed_statuses for surface in surfaces.values())
    assert not set(surfaces) & runnable_ids
    assert surfaces["vllm.qwen.recipe.qwen3_6.server.reasoning"]["status"] == (
        "validated"
    )
    assert surfaces["vllm.qwen.recipe.qwen3_6.server.reasoning"][
        "local_scenarios"
    ] == [
        "vllm.qwen3_6.35b-a3b.server.reasoning",
        "vllm.qwen3_6.35b-a3b.server.reasoning-disabled",
    ]
    assert surfaces["vllm.qwen.recipe.qwen3_6.server.mtp"]["local_scenarios"] == [
        "vllm.qwen3_6.35b-a3b.server.mtp"
    ]
    assert surfaces["vllm.qwen.recipe.qwen3_5.server.tool_calling"][
        "local_scenarios"
    ] == ["vllm.qwen3_6.35b-a3b.server.tool"]
    assert surfaces["vllm.qwen.recipe.qwen3_5.benchmark.openai_chat"][
        "local_scenarios"
    ] == ["vllm.qwen3_6.35b-a3b.server.benchmark-lite"]
    assert surfaces["vllm.qwen.recipe.qwen3_5.client.openai_multimodal"][
        "local_scenarios"
    ] == ["vllm.qwen3_6.35b-a3b.server.media-embedding"]
    assert surfaces["vllm.qwen.recipe.qwen3_5.server.long_context_yarn"][
        "local_scenarios"
    ] == ["vllm.qwen3_6.35b-a3b.server.long-context-reduced"]
    assert surfaces["vllm.qwen.recipe.qwen3_5.awq_native"][
        "local_scenarios"
    ] == ["vllm.qwen3_5.9b-awq.text.basic"]
    assert surfaces["vllm.qwen.recipe.qwen3_5.server.throughput_text"][
        "status"
    ] == "advisory-only"
    assert surfaces["vllm.qwen.recipe.qwen3_5.awq_native"]["status"] == "tracked"
    assert surfaces["vllm.qwen.recipe.qwen3_6.server.mtp"]["status"] == "validated"
    assert surfaces["vllm.qwen.recipe.qwen3_5.server.tool_calling"]["status"] == (
        "validated"
    )
    assert surfaces["vllm.qwen.recipe.qwen3_6.server.advanced_selectors"][
        "status"
    ] == "validated"
    assert surfaces["vllm.qwen.recipe.qwen3_5.benchmark.openai_chat"][
        "status"
    ] == "validated"
    assert surfaces["vllm.qwen.recipe.qwen3_5.client.openai_multimodal"][
        "status"
    ] == "validated"
    assert surfaces["vllm.qwen.recipe.qwen3_8.quark_amp"]["status"] == "tracked"
    assert surfaces["vllm.qwen.recipe.qwen3_8.quark_amp"][
        "local_scenarios"
    ] == ["vllm.qwen3.8b-quark-amp.text.basic"]
    assert "--reasoning-parser qwen3" in surfaces[
        "vllm.qwen.recipe.qwen3_6.server.reasoning"
    ]["required_flags"]
    assert "--language-model-only" in surfaces[
        "vllm.qwen.recipe.qwen3_5.server.throughput_text"
    ]["required_flags"]
    assert "--mm-encoder-tp-mode data" in surfaces[
        "vllm.qwen.recipe.qwen3_5.server.throughput_multimodal"
    ]["required_flags"]
    assert "--tool-call-parser qwen3_coder" in surfaces[
        "vllm.qwen.recipe.qwen3_5.server.tool_calling"
    ]["required_flags"]
    assert "VLLM_ALLOW_LONG_MAX_MODEL_LEN=1" in surfaces[
        "vllm.qwen.recipe.qwen3_5.server.long_context_yarn"
    ]["required_flags"]
    assert "quantization=quark" in surfaces[
        "vllm.qwen.recipe.qwen3_8.quark_amp"
    ]["required_flags"]
    assert "kv_cache_dtype=fp8" in surfaces[
        "vllm.qwen.recipe.qwen3_8.quark_amp"
    ]["required_flags"]
    assert "--quantization awq" in surfaces[
        "vllm.qwen.recipe.qwen3_5.awq_native"
    ]["required_flags"]


def test_qwen_server_scenarios_record_reduced_local_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    expected_modes = {
        "vllm.qwen3_6.35b-a3b.server.reasoning": "reasoning_ok",
        "vllm.qwen3_6.35b-a3b.server.reasoning-disabled": "reasoning_disabled_ok",
        "vllm.qwen3_6.35b-a3b.server.mtp": "mtp_ok",
        "vllm.qwen3_6.35b-a3b.server.tool": "tool_ok",
        "vllm.qwen3_6.35b-a3b.server.benchmark-lite": "benchmark_lite_ok",
        "vllm.qwen3_6.35b-a3b.server.advanced-selectors": "advanced_selectors_ok",
        "vllm.qwen3_6.35b-a3b.server.long-context-reduced": (
            "long_context_reduced_ok"
        ),
        "vllm.qwen3_6.35b-a3b.server.media-embedding": "media_embedding_ok",
    }

    for scenario_id, ok_marker in expected_modes.items():
        scenario = by_id[scenario_id]
        mode = scenario_id.rsplit(".", 1)[1]
        assert scenario.model == "Qwen/Qwen3.6-35B-A3B"
        assert set(scenario.tags) >= {"smoke", "qwen", "qwen3.6", "server", "exploratory"}
        assert scenario.definition["given"]["tool"] == f"qwen_server_smoke.{mode}"
        assert scenario.definition["when"]["env"] == {
            "VLLM_ROCM_USE_AITER": "0",
            "VLLM_ROCM_USE_AITER_MOE": "0",
        }
        assertions = scenario.definition["then"]["assert"]
        for expected in (
            {"kind": "exit_code.equals", "value": 0},
            {"kind": "stdout.contains", "value": "server_ready"},
            {"kind": "stdout.contains", "value": ok_marker},
            {
                "kind": "server_log.contains",
                "value": TRITON_UNQUANTIZED_MOE_LOG,
            },
        ):
            assert expected in assertions


def test_speculative_decoding_scenarios_record_upstream_evidence():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    eagle3 = by_id["vllm.speculative.eagle3.qwen3_6.35b-a3b.server.benchmark-lite"]
    eagle3_nvfp4 = by_id[
        "vllm.speculative.eagle3.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
    ]
    dflash = by_id["vllm.speculative.dflash.qwen3_6.35b-a3b.server.benchmark-lite"]
    dflash_nvfp4 = by_id[
        "vllm.speculative.dflash.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
    ]
    mtp = by_id["vllm.speculative.mtp.qwen3_6.35b-a3b.server.benchmark-lite"]
    mtp_nvfp4 = by_id[
        "vllm.speculative.mtp.qwen3_6.35b-a3b-nvfp4.server.benchmark-lite"
    ]

    assert eagle3.model == "Qwen/Qwen3.6-35B-A3B"
    assert eagle3.speculative_model == "Dogacel/specdrift-qwen3.6-35b-a3b-eagle3"
    assert set(eagle3.tags) >= {
        "vllm",
        "speculative-decoding",
        "eagle3",
        "qwen3.6",
        "benchmark-lite",
        "server",
        "exploratory",
    }
    assert eagle3.definition["given"]["tool"] == "qwen_server_smoke.benchmark-lite"
    assert eagle3.definition["given"]["speculative_config"] == {
        "method": "eagle3",
        "model": "Dogacel/specdrift-qwen3.6-35b-a3b-eagle3",
        "num_speculative_tokens": 4,
    }
    assert eagle3.definition["source_url"] == (
        "https://huggingface.co/Dogacel/specdrift-qwen3.6-35b-a3b-eagle3"
    )

    assert dflash.model == "Qwen/Qwen3.6-35B-A3B"
    assert dflash.speculative_model == "z-lab/Qwen3.6-35B-A3B-DFlash"
    assert set(dflash.tags) >= {
        "vllm",
        "speculative-decoding",
        "dflash",
        "qwen3.6",
        "benchmark-lite",
        "server",
        "exploratory",
        "blocked",
    }
    assert dflash.definition["source_url"] == (
        "https://huggingface.co/z-lab/Qwen3.6-35B-A3B-DFlash"
    )
    for expected in (
        {"kind": "exit_code.equals", "value": 1},
        {
            "kind": "output.contains",
            "value": (
                "DFlash benchmark-lite scenario is blocked pending "
                "reference-host validation of the package runtime path."
            ),
        },
    ):
        assert expected in dflash.definition["then"]["assert"]

    assert mtp.model == "Qwen/Qwen3.6-35B-A3B"
    assert mtp.speculative_model is None
    assert set(mtp.tags) >= {
        "vllm",
        "speculative-decoding",
        "mtp",
        "qwen3.6",
        "benchmark-lite",
        "server",
        "exploratory",
    }
    assert mtp.definition["given"]["tool"] == "qwen_server_smoke.mtp"
    assert mtp.definition["when"]["argv"] == ["--max-model-len", "2048"]
    assert {"kind": "stdout.contains", "value": "mtp_ok"} in mtp.definition["then"][
        "assert"
    ]
    assert mtp_nvfp4.definition["when"]["argv"] == [
        "--quantization",
        "modelopt_fp4",
        "--max-model-len",
        "2048",
    ]

    for scenario in (eagle3_nvfp4, dflash_nvfp4, mtp_nvfp4):
        assert scenario.model == "RedHatAI/Qwen3.6-35B-A3B-NVFP4"
        assert set(scenario.tags) >= {"nvfp4", "modelopt", "blocked", "exploratory"}
        assert "--quantization" in scenario.definition["when"]["argv"]
        assert "modelopt_fp4" in scenario.definition["when"]["argv"]
        for expected in (
            {"kind": "exit_code.equals", "value": 1},
            {
                "kind": "output.contains",
                "value": "modelopt_fp4 quantization is currently not supported in rocm.",
            },
        ):
            assert expected in scenario.definition["then"]["assert"]


def test_flash_attn_scenarios_record_triton_amd_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    backend_import = by_id["flash-attn.triton-amd.backend-import"]
    qkvpacked_tiny = by_id["flash-attn.triton-amd.qkvpacked-tiny"]
    vllm_vit = by_id["vllm.flash-attn.triton-amd.vit-wrapper"]

    assert backend_import.engine == "flash-attn"
    assert backend_import.model == "builtin"
    assert backend_import.definition["given"]["tool"] == "flash_attn_smoke.backend-import"
    assert backend_import.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "TRUE",
    }
    assert set(backend_import.tags) >= {
        "smoke",
        "flash-attention",
        "triton-amd",
    }

    assert qkvpacked_tiny.engine == "flash-attn"
    assert qkvpacked_tiny.model == "builtin"
    assert qkvpacked_tiny.definition["given"]["tool"] == "flash_attn_smoke.qkvpacked-tiny"
    assert qkvpacked_tiny.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "TRUE",
    }
    assert qkvpacked_tiny.definition["when"]["argv"] == [
        "--seqlen",
        "16",
        "--heads",
        "2",
        "--head-dim",
        "32",
    ]
    assert set(qkvpacked_tiny.tags) >= {
        "smoke",
        "flash-attention",
        "triton-amd",
        "kernel-probe",
    }

    assert vllm_vit.engine == "vllm"
    assert vllm_vit.model == "builtin"
    assert vllm_vit.definition["given"]["tool"] == "vllm_flash_attn_smoke.vit-wrapper"
    assert vllm_vit.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "TRUE",
    }
    assert set(vllm_vit.tags) >= {
        "smoke",
        "vllm",
        "flash-attention",
        "triton-amd",
        "kernel-probe",
    }
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "mode vit-wrapper"},
        {"kind": "stdout.contains", "value": "vit_backend FLASH_ATTN"},
        {"kind": "stdout.contains", "value": "vllm_flash_attn_vit_ok"},
    ):
        assert expected in vllm_vit.definition["then"]["assert"]


def test_flash_attn_scenarios_record_ck_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    backend_import = by_id["flash-attn.ck.backend-import"]
    qkvpacked_tiny = by_id["flash-attn.ck.qkvpacked-tiny"]
    varlen_tiny = by_id["flash-attn.ck.varlen-tiny"]
    varlen_tiny_d256 = by_id["flash-attn.ck.varlen-tiny-d256"]
    varlen_paged_kv = by_id["flash-attn.ck.varlen-paged-kv"]

    assert backend_import.engine == "flash-attn"
    assert backend_import.model == "builtin"
    assert backend_import.definition["given"]["tool"] == "flash_attn_smoke.ck-backend-import"
    assert backend_import.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }
    assert set(backend_import.tags) >= {
        "smoke",
        "flash-attention",
        "ck",
    }

    assert qkvpacked_tiny.engine == "flash-attn"
    assert qkvpacked_tiny.model == "builtin"
    assert qkvpacked_tiny.definition["given"]["tool"] == "flash_attn_smoke.ck-qkvpacked-tiny"
    assert qkvpacked_tiny.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }
    assert qkvpacked_tiny.definition["when"]["argv"] == [
        "--seqlen",
        "16",
        "--heads",
        "2",
        "--head-dim",
        "32",
    ]
    assert set(qkvpacked_tiny.tags) >= {
        "smoke",
        "flash-attention",
        "ck",
        "kernel-probe",
    }

    assert varlen_tiny.engine == "flash-attn"
    assert varlen_tiny.model == "builtin"
    assert varlen_tiny.definition["given"]["tool"] == "flash_attn_smoke.ck-varlen-tiny"
    assert varlen_tiny.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }
    assert varlen_tiny.definition["when"]["argv"] == [
        "--seqlen",
        "16",
        "--heads",
        "2",
        "--head-dim",
        "32",
    ]
    assert set(varlen_tiny.tags) >= {
        "smoke",
        "flash-attention",
        "ck",
        "kernel-probe",
    }

    assert varlen_tiny_d256.engine == "flash-attn"
    assert varlen_tiny_d256.model == "builtin"
    assert varlen_tiny_d256.definition["given"]["tool"] == "flash_attn_smoke.ck-varlen-tiny"
    assert varlen_tiny_d256.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }
    assert varlen_tiny_d256.definition["when"]["argv"] == [
        "--seqlen",
        "16",
        "--heads",
        "2",
        "--head-dim",
        "256",
    ]
    assert set(varlen_tiny_d256.tags) >= {
        "smoke",
        "flash-attention",
        "ck",
        "kernel-probe",
    }

    assert varlen_paged_kv.engine == "flash-attn"
    assert varlen_paged_kv.model == "builtin"
    assert varlen_paged_kv.definition["given"]["tool"] == "flash_attn_smoke.ck-varlen-paged-kv"
    assert varlen_paged_kv.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }
    assert varlen_paged_kv.definition["when"]["argv"] == [
        "--seqlen",
        "16",
        "--heads",
        "2",
        "--head-dim",
        "256",
    ]
    assert set(varlen_paged_kv.tags) >= {
        "smoke",
        "flash-attention",
        "ck",
        "kernel-probe",
        "paged-kv",
    }


def test_gemma4_e2b_compiled_probe_records_output_correctness_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    probe = by_id["vllm.gemma4.e2b.text.compiled"]

    assert probe.model == "google/gemma-4-E2B-it"
    assert set(probe.tags) >= {
        "smoke",
        "gemma4",
        "compiled-probe",
        "exploratory",
    }
    assert "blocked" not in probe.tags
    assert probe.definition["given"]["tool"] == "gemma4_text_smoke"
    argv = probe.definition["when"]["argv"]
    assert argv == [
        "--execution-mode",
        "compiled",
        "--max-model-len",
        "1024",
        "--gpu-memory-utilization",
        "0.35",
        "--known-answer",
        "--long-decode",
    ]
    # The explicit context must still fit the default long decode, which
    # crosses the E2B 512-token sliding window.
    max_model_len = int(argv[argv.index("--max-model-len") + 1])
    assert max_model_len >= long_decode_max_model_len()

    assertions = probe.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
        {"kind": "stdout.contains", "value": "known_answer_ok"},
        {"kind": "stdout.contains", "value": "long_decode_ok"},
        {"kind": "output.not_contains", "value": "unexpected non-ASCII content"},
        # Eager mode logs neither line, so together they prove the
        # torch.compile and CUDA graph path ran.
        {
            "kind": "output.regex",
            "value": r"torch\.compile (took|and initial profiling/warmup run together took)",
        },
        {"kind": "output.contains", "value": "Graph capturing finished"},
    ):
        assert expected in assertions
    assert not any(
        assertion["kind"] != "output.not_contains"
        and "non-ASCII" in str(assertion.get("value", ""))
        for assertion in assertions
    )

    # Every Gemma 4 decode validator reports corruption with the marker the
    # probe forbids.
    for validate in (
        validate_basic_chat_text,
        validate_known_answer_text,
        validate_long_decode_text,
    ):
        try:
            validate("docked calcS \u00e9")
        except RuntimeError as error:
            assert "unexpected non-ASCII content" in str(error), validate
        else:
            raise AssertionError(f"{validate.__name__} accepted non-ASCII text")


def _captured_run_failures(scenario, stdout_lines: tuple[str, ...]) -> list[str]:
    return _assertion_failures(
        scenario.definition["then"]["assert"],
        stdout="\n".join(stdout_lines) + "\n",
        stderr="",
        exit_code=0,
        server_log="",
        duration_seconds=0.0,
    )


# Minimal stdout excerpt of the 2026-09-29 vLLM 0.30 compiled E2B run (fresh
# caches, before --known-answer and --long-decode joined the probe), with
# host paths removed.
GEMMA4_E2B_COMPILED_CAPTURED_STDOUT = (
    "max_model_len 512",
    "INFO 09-29 11:28:38 [config.py:252] " + GEMMA4_FORCED_TRITON_LINE,
    "(EngineCore pid=31) INFO 09-29 11:28:54 [rocm.py:628] "
    + GEMMA4_TRITON_SELECTED_LINE,
    "(EngineCore pid=31) INFO 09-29 11:29:33 [backends.py:393] "
    "Compiling a graph for compile range (1, 8192) takes 30.15 s",
    "(EngineCore pid=31) INFO 09-29 11:29:35 [monitor.py:53] "
    "torch.compile took 37.25 s in total",
    "(EngineCore pid=31) INFO 09-29 11:29:52 [model_runner.py:1066] "
    "Graph capturing finished in 13 secs, took 0.56 GiB",
    "llm_init_ok",
    "generation_ok",
    "output_0_text: 'The quick brown fox jumps.'",
    "output_0_finish_reason: 'stop'",
    "basic_ok",
)


def test_gemma4_e2b_compiled_probe_accepts_captured_vllm_0_30_run():
    by_id = {scenario.id: scenario for scenario in _gemma4_scenarios()}

    failures = _captured_run_failures(
        by_id["vllm.gemma4.e2b.text.compiled"],
        GEMMA4_E2B_COMPILED_CAPTURED_STDOUT,
    )

    # The captured run predates the known-answer and long-decode checks, so
    # only their markers are missing until the strengthened probe runs.
    assert failures == [
        "stdout.contains: missing 'known_answer_ok'",
        "stdout.contains: missing 'long_decode_ok'",
    ]


def test_quantization_lane_probes_record_root_cause_contracts():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    fp8_dense = by_id["vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors"]
    assert fp8_dense.model == "surogate/Qwen3.5-0.8B-FP8"
    assert set(fp8_dense.tags) >= {
        "qwen",
        "qwen3.5",
        "fp8",
        "safetensors",
        "quantization-probe",
        "exploratory",
    }
    assert "blocked" not in fp8_dense.tags
    assert fp8_dense.definition["given"]["tool"] == "qwen_text_smoke"
    assert fp8_dense.definition["when"]["argv"] == ["--max-model-len", "128"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present true",
        },
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5"},
        # The smoke prints "quantization None"; only vLLM's engine config,
        # resolved from the checkpoint, names the FP8 method.
        {"kind": "output.regex", "value": "quantization=fp8"},
        # vLLM logs the block-FP8 linear kernel choice only after the startup
        # imports, the engine core and the Fp8LinearMethod layers are up, so
        # a pass generated through the FP8 path.
        {
            "kind": "output.regex",
            "value": r"Selected \w*Fp8BlockScaledMMKernel for Fp8LinearMethod",
        },
        {"kind": "output.not_contains", "value": "ModuleNotFoundError"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
    ):
        assert expected in fp8_dense.definition["then"]["assert"]
    # The kernel-selection marker already proves the startup imports ran, and a
    # bare "ImportError" would also match harmless optional-import warnings.
    assert {"kind": "output.not_contains", "value": "ImportError"} not in (
        fp8_dense.definition["then"]["assert"]
    )
    # A bare "fp8" also matched the config summary printed before LLM().
    assert {"kind": "output.contains", "value": "fp8"} not in fp8_dense.definition[
        "then"
    ]["assert"]

    gptq_int4 = by_id["vllm.qwen3_5.35b-a3b-gptq-int4.text.basic"]
    assert gptq_int4.model == "Qwen/Qwen3.5-35B-A3B-GPTQ-Int4"
    assert set(gptq_int4.tags) >= {
        "qwen",
        "qwen3.5",
        "gptq",
        "int4",
        "safetensors",
        "quantization-probe",
        "exploratory",
    }
    assert gptq_int4.definition["given"]["tool"] == "qwen_text_smoke"
    assert gptq_int4.definition["when"]["argv"] == [
        "--quantization",
        "moe_wna16",
        "--max-model-len",
        "128",
    ]
    assert gptq_int4.definition["model_provenance"] == {
        "repo_id": "Qwen/Qwen3.5-35B-A3B-GPTQ-Int4",
        "revision": "3af5ca2972faf6de1fd6f4efc4d8d319ca751e8b",
        "license": "apache-2.0",
        "base_model": "Qwen/Qwen3.5-35B-A3B",
        "terms_status": "accepted",
        "terms_decision": (
            "Replaces the rejected RafaDom Claude-derived fixture with the "
            "official Qwen GPTQ Int4 checkpoint published under Apache-2.0; "
            "live validation remains pending."
        ),
    }
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5_moe"},
        {
            "kind": "stdout.contains",
            "value": "text_config_model_type qwen3_5_moe_text",
        },
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present true",
        },
        {"kind": "stdout.contains", "value": "'quant_method': 'gptq'"},
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
    ):
        assert expected in gptq_int4.definition["then"]["assert"]

    quark_amp = by_id["vllm.qwen3.8b-quark-amp.text.basic"]
    assert quark_amp.model == "amd/Qwen3-8B-WMXFP4FP8-AMXFP4FP8-AMP-KVFP8"
    assert set(quark_amp.tags) >= {
        "qwen",
        "qwen3",
        "quark",
        "amp",
        "safetensors",
        "quantization-probe",
        "exploratory",
    }
    assert quark_amp.definition["given"]["tool"] == "qwen_text_smoke"
    assert quark_amp.definition["when"]["argv"] == [
        "--quantization",
        "quark",
        "--kv-cache-dtype",
        "fp8",
        "--max-model-len",
        "128",
        "--gpu-memory-utilization",
        "0.35",
    ]
    assert quark_amp.definition["model_provenance"] == {
        "repo_id": "amd/Qwen3-8B-WMXFP4FP8-AMXFP4FP8-AMP-KVFP8",
        "revision": "7d63d86fe5de2cee926e6ba54b0eec7f442323cf",
        "license": "apache-2.0",
        "base_model": "Qwen/Qwen3-8B",
        "terms_status": "accepted",
        "terms_gate": (
            "Accepted for bounded scenario metadata because the AMD model "
            "artifact and base Qwen model are public, non-gated, Apache-2.0 "
            "Hugging Face repos and the pinned artifact sibling list has no "
            "Python or custom model-code files. Re-review before live validation "
            "if the revision, license, gating, base model, or sibling list "
            "changes."
        ),
        "required_quantization": "quark",
        "required_kv_cache_dtype": "fp8",
        "quark_version": "0.11",
    }
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "config_model_type qwen3"},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present true",
        },
        {"kind": "stdout.contains", "value": "'quant_method': 'quark'"},
        {"kind": "stdout.contains", "value": "quantization quark"},
        {"kind": "stdout.contains", "value": "kv_cache_dtype fp8"},
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
    ):
        assert expected in quark_amp.definition["then"]["assert"]

    awq = by_id["vllm.qwen3_5.9b-awq.text.basic"]
    assert awq.model == "QuantTrio/Qwen3.5-9B-AWQ"
    assert set(awq.tags) >= {
        "qwen",
        "qwen3.5",
        "awq",
        "native-awq",
        "int4",
        "safetensors",
        "quantization-probe",
        "exploratory",
    }
    assert awq.definition["given"]["tool"] == "qwen_text_smoke"
    assert awq.definition["when"]["argv"] == [
        "--quantization",
        "awq",
        "--max-model-len",
        "128",
        "--gpu-memory-utilization",
        "0.35",
    ]
    assert awq.definition["when"]["env"] == {"VLLM_USE_TRITON_AWQ": "0"}
    assert awq.definition["model_provenance"] == {
        "repo_id": "QuantTrio/Qwen3.5-9B-AWQ",
        "revision": "938f8e3ef86c9d1e9bec3705e149694c172592f1",
        "license": "apache-2.0",
        "base_model": "Qwen/Qwen3.5-9B",
        "quantization_format": "native-awq",
        "quant_method": "awq",
        "quant_bits": 4,
        "provenance": "QuantTrio data-free quantization of Qwen/Qwen3.5-9B.",
        "terms_status": "accepted",
        "terms_gate": (
            "Public Apache-2.0 model-card and base-model metadata are accepted "
            "for local validation; treat the pinned model repo as an untrusted "
            "artifact until live validation passes."
        ),
    }
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5"},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present true",
        },
        {"kind": "stdout.contains", "value": "'quant_method': 'awq'"},
        {"kind": "stdout.contains", "value": "'bits': 4"},
        {"kind": "stdout.contains", "value": "quantization awq"},
        {
            "kind": "output.contains",
            "value": "Using AWQ quantization with ROCm, but VLLM_USE_TRITON_AWQ",
        },
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
    ):
        assert expected in awq.definition["then"]["assert"]

    nvfp4 = by_id["vllm.qwen3_6.35b-a3b-nvfp4.text.unsupported-rocm-gfx1151"]
    assert nvfp4.model == "RedHatAI/Qwen3.6-35B-A3B-NVFP4"
    assert set(nvfp4.tags) >= {
        "qwen",
        "qwen3.6",
        "nvfp4",
        "modelopt",
        "quantization-probe",
        "blocked",
        "exploratory",
    }
    assert nvfp4.definition["when"]["argv"] == [
        "--quantization",
        "modelopt_fp4",
        "--max-model-len",
        "128",
    ]
    for expected in (
        {"kind": "exit_code.equals", "value": 1},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present true",
        },
        {
            "kind": "output.contains",
            "value": "modelopt_fp4 quantization is currently not supported in rocm.",
        },
    ):
        assert expected in nvfp4.definition["then"]["assert"]


# Minimal stdout excerpt of the 2026-09-29 vLLM 0.30 dense block-FP8 run,
# with host paths and most of the engine config elided. The DeepSelect warning
# stays because the probe must tolerate that optional-import miss.
QWEN3_5_FP8_DENSE_CAPTURED_STDOUT = (
    "config_model_type qwen3_5",
    "config_quantization_config_present true",
    "quantization None",
    "WARNING 09-29 11:18:14 [indexer_topk.py:29] Failed to import the "
    "DeepSelect extension (vllm._deepselect_C): No module named "
    "'vllm._deepselect_C'",
    "(EngineCore pid=38) INFO 09-29 11:18:25 [core.py:123] Initializing a V1 "
    "LLM engine (v0.30.0) with config: ..., disable_custom_all_reduce=True, "
    "quantization=fp8, quantization_config=None, enforce_eager=True, ...",
    "(EngineCore pid=38) INFO 09-29 11:18:27 [__init__.py:726] "
    "Selected TritonFp8BlockScaledMMKernel for Fp8LinearMethod",
    "llm_init_ok",
    "generation_ok",
    "output_0_text: 'ready'",
    "output_0_finish_reason: 'stop'",
    "basic_ok",
)


def test_fp8_dense_probe_accepts_captured_vllm_0_30_run():
    by_id = {
        scenario.id: scenario
        for scenario in load_scenarios(REPO_ROOT / "inference/scenarios")
    }
    probe = by_id["vllm.qwen3_5.0_8b-fp8.text.fp8-safetensors"]

    assert _captured_run_failures(probe, QWEN3_5_FP8_DENSE_CAPTURED_STDOUT) == []
    # Without vLLM's resolved engine config, the smoke's own "quantization
    # None" summary must not satisfy the FP8 method check.
    without_engine_config = tuple(
        line
        for line in QWEN3_5_FP8_DENSE_CAPTURED_STDOUT
        if "quantization=fp8" not in line
    )
    assert _captured_run_failures(probe, without_engine_config) == [
        "output.regex: pattern 'quantization=fp8' did not match"
    ]


def test_qwen3_5_compiled_probe_records_validation_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    probe = by_id["vllm.qwen3_5.0_8b.text.compiled"]

    assert probe.model == "Qwen/Qwen3.5-0.8B"
    assert set(probe.tags) >= {
        "smoke",
        "qwen",
        "qwen3.5",
        "hybrid",
        "gdn",
        "compiled-probe",
        "exploratory",
    }
    assert probe.definition["given"]["tool"] == "qwen_text_smoke"
    assert probe.definition["when"]["argv"] == [
        "--execution-mode",
        "compiled",
        "--gpu-memory-utilization",
        "0.25",
    ]

    assertions = probe.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
    ):
        assert expected in assertions


def test_qwen3_5_flash_attn_ck_probe_records_validation_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    probe = by_id["vllm.qwen3_5.0_8b.text.flash-attn-ck"]

    assert probe.model == "Qwen/Qwen3.5-0.8B"
    assert set(probe.tags) >= {
        "qwen",
        "qwen3.5",
        "flash-attention",
        "ck",
        "kernel-probe",
        "blocked",
        "exploratory",
    }
    assert probe.definition["given"]["tool"] == "qwen_text_smoke"
    assert probe.definition["when"]["argv"] == [
        "--attention-backend",
        "FLASH_ATTN",
        "--expected-flash-attn-backend",
        "ck",
        "--gpu-memory-utilization",
        "0.55",
        "--dtype",
        "float16",
    ]
    assert probe.definition["when"]["env"] == {
        "FLASH_ATTENTION_TRITON_AMD_ENABLE": "FALSE",
    }

    assertions = probe.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 1},
        {"kind": "stdout.contains", "value": "attention_backend FLASH_ATTN"},
        {"kind": "stdout.contains", "value": "flash_attn_use_triton_rocm False"},
        {"kind": "stdout.contains", "value": "flash_attn_backend_module flash_attn_2_cuda"},
        {"kind": "stdout.contains", "value": "config_head_dim 256"},
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "output.contains", "value": "Paged KV cache block size must be divisible by 128"},
    ):
        assert expected in assertions


def test_vllm_pooling_scenarios_record_validation_contracts():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    embeddings = by_id["vllm.pooling.zembed-1.embeddings"]
    rerank = by_id["vllm.pooling.zerank-2.rerank"]

    assert embeddings.model == "zeroentropy/zembed-1"
    assert embeddings.definition["given"]["tool"] == "vllm_pooling_smoke.embeddings"
    assert set(embeddings.tags) >= {
        "smoke",
        "vllm",
        "pooling",
        "embeddings",
        "zeroentropy",
        "zembed",
        "rocm",
        "flex-attention",
    }
    assert embeddings.definition["when"]["argv"] == [
        "--attention-backend",
        "FLEX_ATTENTION",
        "--max-model-len",
        "256",
        "--fixture",
        "zeroentropy",
    ]

    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "runner pooling"},
        {"kind": "stdout.contains", "value": "attention_backend FLEX_ATTENTION"},
        {"kind": "stdout.contains", "value": "fixture zeroentropy"},
        {"kind": "stdout.contains", "value": "convert embed"},
        {"kind": "stdout.contains", "value": "embedding_count 3"},
        {"kind": "stdout.contains", "value": "embeddings_finite_ok"},
        {"kind": "stdout.contains", "value": "embedding_ranking_ok"},
        {"kind": "stdout.contains", "value": "embeddings_ok"},
    ):
        assert expected in embeddings.definition["then"]["assert"]

    assert rerank.model == "zeroentropy/zerank-2"
    assert rerank.definition["given"]["tool"] == "vllm_pooling_smoke.rerank"
    assert set(rerank.tags) >= {
        "smoke",
        "vllm",
        "pooling",
        "rerank",
        "zeroentropy",
        "zerank",
        "rocm",
        "flex-attention",
    }
    assert rerank.definition["when"]["argv"] == [
        "--attention-backend",
        "FLEX_ATTENTION",
        "--max-model-len",
        "512",
        "--fixture",
        "zeroentropy",
    ]

    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "runner pooling"},
        {"kind": "stdout.contains", "value": "attention_backend FLEX_ATTENTION"},
        {"kind": "stdout.contains", "value": "fixture zeroentropy"},
        {"kind": "stdout.contains", "value": "pooling_task classify"},
        {"kind": "stdout.contains", "value": "convert classify"},
        {"kind": "stdout.contains", "value": "classifier_from_token Yes"},
        {"kind": "stdout.contains", "value": "method no_post_processing"},
        {"kind": "stdout.contains", "value": "logit_sigma 5.0"},
        {"kind": "stdout.contains", "value": "score_count 3"},
        {"kind": "stdout.contains", "value": "scores_finite_ok"},
        {"kind": "stdout.contains", "value": "rerank_order_ok"},
        {"kind": "stdout.contains", "value": "rerank_ok"},
    ):
        assert expected in rerank.definition["then"]["assert"]


def test_qwen3_6_unquantized_moe_control_records_validation_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    control = by_id[
        "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-control"
    ]

    assert control.model == "Qwen/Qwen3.6-35B-A3B"
    assert set(control.tags) >= {
        "smoke",
        "qwen",
        "qwen3.6",
        "moe",
        "unquantized",
        "control",
        "exploratory",
    }
    assert control.definition["given"]["tool"] == "qwen_text_smoke"
    assert control.definition["when"]["argv"] == [
        "--max-num-batched-tokens",
        "32",
        "--gpu-memory-utilization",
        "0.9",
    ]
    assert control.definition["when"]["env"] == {
        "VLLM_ROCM_USE_AITER": "0",
        "VLLM_ROCM_USE_AITER_MOE": "0",
    }

    assertions = control.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present false",
        },
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5_moe"},
        {
            "kind": "stdout.contains",
            "value": "text_config_model_type qwen3_5_moe_text",
        },
        {"kind": "stdout.contains", "value": "config_num_hidden_layers 40"},
        {"kind": "stdout.contains", "value": "config_num_experts 256"},
        {"kind": "stdout.contains", "value": "config_num_experts_per_tok 8"},
        {
            "kind": "stdout.contains",
            "value": "config_layer_types full_attention:10,linear_attention:30",
        },
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
        {
            "kind": "output.contains",
            "value": TRITON_UNQUANTIZED_MOE_LOG,
        },
    ):
        assert expected in assertions


def test_qwen3_6_unquantized_moe_compiled_control_records_validation_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    control = by_id[
        "vllm.qwen3_6.35b-a3b.text.unquantized-moe-no-aiter-compiled"
    ]

    assert control.model == "Qwen/Qwen3.6-35B-A3B"
    assert set(control.tags) >= {
        "smoke",
        "qwen",
        "qwen3.6",
        "moe",
        "unquantized",
        "control",
        "compiled-probe",
        "exploratory",
    }
    assert control.definition["given"]["tool"] == "qwen_text_smoke"
    assert control.definition["when"]["argv"] == [
        "--execution-mode",
        "compiled",
        "--max-num-batched-tokens",
        "32",
        "--gpu-memory-utilization",
        "0.9",
    ]
    assert control.definition["when"]["env"] == {
        "VLLM_ROCM_USE_AITER": "0",
        "VLLM_ROCM_USE_AITER_MOE": "0",
    }

    assertions = control.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {
            "kind": "stdout.contains",
            "value": "config_quantization_config_present false",
        },
        {"kind": "stdout.contains", "value": "config_model_type qwen3_5_moe"},
        {
            "kind": "stdout.contains",
            "value": "text_config_model_type qwen3_5_moe_text",
        },
        {"kind": "stdout.contains", "value": "config_num_hidden_layers 40"},
        {"kind": "stdout.contains", "value": "config_num_experts 256"},
        {"kind": "stdout.contains", "value": "config_num_experts_per_tok 8"},
        {
            "kind": "stdout.contains",
            "value": "config_layer_types full_attention:10,linear_attention:30",
        },
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
        {"kind": "stdout.contains", "value": "basic_ok"},
        {
            "kind": "output.contains",
            "value": TRITON_UNQUANTIZED_MOE_LOG,
        },
    ):
        assert expected in assertions


def test_gemma4_real_model_torchao_serialized_scenario_records_skip_contract():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    scenario = by_id["vllm.gemma4.e2b.torchao.real-model"]

    assert scenario.model == "google/gemma-4-E2B-it"
    assert scenario.definition["given"]["tool"] == "torchao_vllm_smoke.real-model"
    assert set(scenario.tags) >= {
        "smoke",
        "gemma4",
        "torchao",
        "quantization-probe",
        "exploratory",
    }
    assert "blocked" not in scenario.tags

    assertions = scenario.definition["then"]["assert"]
    for expected in (
        {"kind": "exit_code.equals", "value": 0},
        {"kind": "stdout.contains", "value": "prepare_real_ok"},
        {"kind": "stdout.contains", "value": "skip_quantized_modules"},
        {"kind": "stdout.contains", "value": "quantized_patterns"},
        {"kind": "stdout.contains", "value": "llm_init_ok"},
        {"kind": "stdout.contains", "value": "generation_ok"},
    ):
        assert expected in assertions


def test_lemonade_help_smokes_assert_current_help_markers():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    cli_assertions = by_id["lemonade.cli.help"].definition["then"]["assert"]
    server_assertions = by_id["lemonade.server.help"].definition["then"]["assert"]

    assert {"kind": "output.contains", "value": "Lemonade CLI"} in cli_assertions
    assert {"kind": "output.contains", "value": "Lightweight LLM server"} in server_assertions
    assert {"kind": "output.contains", "value": "OPTIONS:"} in cli_assertions
    assert {"kind": "output.contains", "value": "OPTIONS:"} in server_assertions


def test_vllm_scenarios_do_not_assert_pre_0_30_moe_log_wording():
    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")

    stale = [
        scenario.id
        for scenario in scenarios
        for assertion in scenario.definition.get("then", {}).get("assert", [])
        if STALE_UNQUANTIZED_MOE_LOG in str(assertion.get("value", ""))
    ]
    assert stale == []


LEMONADE_LIVE_SCENARIOS = {
    "llama.cpp.hip.qwen3-0.6b-q8-0.completion",
    "llama.cpp.vulkan.qwen3-0.6b-q8-0.completion",
    "lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion",
    "lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion",
    "lemonade.lifecycle.restart-config-hip-discovery",
    "lemonade.pins.persistence-startup-restore",
    "lemonade.budget.gtt-admit-refuse",
    "lemonade.residency.pinned-busy-not-displaced",
    "lemonade.provenance.family-no-fallback",
    "lemonade.nofetch.preplaced-load-missing-model",
    "lemonade.pins.service-consumer-pins",
    "lemonade.chat.pinned-user-model.qwen35moe",
    "lemonade.reranking.zerank-2.selected-logit.service",
}


def test_lemonade_live_validation_scenarios_are_gated_and_share_one_gguf():
    from inference.scenario_loader import select_scenarios

    scenarios = load_scenarios(REPO_ROOT / "inference/scenarios")
    by_id = {scenario.id: scenario for scenario in scenarios}

    assert LEMONADE_LIVE_SCENARIOS <= set(by_id)
    for scenario_id in LEMONADE_LIVE_SCENARIOS:
        tags = set(by_id[scenario_id].tags)
        assert {"live-validation", "validation-window"} <= tags
        assert "smoke" not in tags

    for scenario_id in (
        "lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion",
        "lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion",
        "lemonade.nofetch.preplaced-load-missing-model",
    ):
        scenario = by_id[scenario_id]
        assert "mutates-service" in scenario.tags
        assert scenario.definition["given"]["lemonade_model"] == "user.Qwen3-0.6B-Q8_0-GGUF"
    for scenario_id in (
        "lemonade.lifecycle.restart-config-hip-discovery",
        "lemonade.pins.persistence-startup-restore",
        "lemonade.budget.gtt-admit-refuse",
        "lemonade.residency.pinned-busy-not-displaced",
    ):
        assert "isolated-lemond" in by_id[scenario_id].tags
    for scenario_id in ("lemonade.provenance.family-no-fallback", "lemonade.pins.service-consumer-pins"):
        assert "read-only" in by_id[scenario_id].tags
        assert "mutates-service" not in by_id[scenario_id].tags

    nofetch = by_id["lemonade.nofetch.preplaced-load-missing-model"].definition
    markers = {item["value"] for item in nofetch["then"]["assert"] if item["kind"] == "stdout.contains"}
    # Each implicit auto-pull path runs for the pre-placed and the missing model,
    # and neither may fetch an engine.
    for path in ("load", "inference", "ollama"):
        for phase in (f"preplaced_{path}", f"missing_{path}"):
            assert f"{phase}_no_engine_fetch_log_ok" in markers
            assert f"{phase}_backend_cache_unchanged_ok" in markers
    # A model download is allowed, so no marker depends on how the missing model fared.
    assert not any("refus" in marker or "served" in marker or "model_cache" in marker for marker in markers)
    # The scenario may not pass on a downloaded model or another engine.
    assert "model_sha256_ok" in markers
    # The auto-load phases print these two markers with a phase prefix, so match whole lines.
    whole_lines = {item["value"] for item in nofetch["then"]["assert"] if item["kind"] == "stdout.regex"}
    assert {"^model_provisioned_ok$", "^backend_package_ok$"} <= whole_lines
    for path in ("inference", "ollama"):
        for evidence in ("model_provisioned", "backend_package", "model_unloaded", "autoload"):
            assert f"preplaced_{path}_{evidence}_ok" in markers
    assert {
        "engine_fetch_disabled_ok",
        "missing_model_registered_ok",
        "missing_model_absent_ok",
        "no_engine_fetch_ok",
    } <= markers
    for backend, package in (("rocm", "llama.cpp-hip-gfx1151"), ("vulkan", "llama.cpp-vulkan-gfx1151")):
        text = by_id[f"lemonade.llamacpp.{backend}.qwen3-0.6b-q8-0.completion"].definition
        text_markers = {item["value"] for item in text["then"]["assert"] if item["kind"] == "stdout.contains"}
        assert {
            "backend_executable ",
            f"backend_package {package}",
            "backend_package_ok",
            "model_unloaded_ok",
        } <= text_markers
    for scenario_id in (
        "lemonade.llamacpp.rocm.qwen3-0.6b-q8-0.completion",
        "lemonade.llamacpp.vulkan.qwen3-0.6b-q8-0.completion",
        "lemonade.nofetch.preplaced-load-missing-model",
    ):
        asserts = by_id[scenario_id].definition["then"]["assert"]
        assert {"kind": "stdout.contains", "value": "backend_libraries_repo_owned_ok"} in asserts
    # The missing model is chosen per host at run time (--missing-model or its env override).
    assert not any(arg.split("=", 1)[0] == "--missing-model" for arg in nofetch["when"]["argv"])

    rerank = by_id["lemonade.reranking.zerank-2.selected-logit.service"]
    isolated_rerank = by_id["lemonade.reranking.zerank-2.selected-logit"]
    # The same selected-logit tool and model as the isolated smoke, aimed at the running service.
    assert rerank.definition["given"]["tool"] == isolated_rerank.definition["given"]["tool"]
    assert rerank.definition["given"]["model"] == isolated_rerank.definition["given"]["model"] == "zerank-2-GGUF"
    assert "model_provenance" not in rerank.definition
    assert rerank.definition["when"]["argv"] == ["--base-url", "http://127.0.0.1:13305/api/v1"]
    rerank_markers = {
        item["value"] for item in rerank.definition["then"]["assert"] if item["kind"] == "stdout.contains"
    }
    assert {
        "mode selected-logit",
        "zerank_adapter_options_ok",
        "capital_france_order_ok",
        "arithmetic_order_ok",
        "health_adapter_options_ok",
        "zerank_rerank_ok",
    } <= rerank_markers
    # A rerank request can load the pinned model on the service, but never unloads it.
    assert "mutates-service" in rerank.tags
    assert not {"read-only", "isolated-lemond"} & set(rerank.tags)

    chat = by_id["lemonade.chat.pinned-user-model.qwen35moe"]
    assert chat.definition["given"]["tool"] == "lemonade_live_smoke.pinned-chat"
    assert {"lemonade", "chat", "pins", "qwen35moe"} <= set(chat.tags)
    # The chat request can load the pinned model on the service, but never unloads it.
    assert "mutates-service" in chat.tags
    assert not {"read-only", "isolated-lemond"} & set(chat.tags)
    chat_markers = {
        item["value"] for item in chat.definition["then"]["assert"] if item["kind"] == "stdout.contains"
    }
    assert {
        "chat_model_pinned_ok",
        "chat_model_architecture_ok",
        "chat_completion_ok",
        "chat_template_kwargs_json_ok",
        "pinned_chat_model_loaded_ok",
        "pinned_chat_ok",
    } <= chat_markers
    # The model is chosen per host at run time (--chat-model or its env override).
    assert not any(arg.split("=", 1)[0] == "--chat-model" for arg in chat.definition["when"]["argv"])

    pins_argv = by_id["lemonade.pins.service-consumer-pins"].definition["when"]["argv"]
    pooling = {s.id: s for s in scenarios}
    assert f"{pooling['lemonade.pooling.zembed-1-q4-k-m.embeddings'].model}=Q4_K_M" in pins_argv
    assert f"{pooling['lemonade.reranking.zerank-2.selected-logit'].model}=Q8_0" in pins_argv

    # zerank-2-GGUF names the service's built-in model, not a GGUF file binding.
    gguf_users = [
        s for s in scenarios if s.id in LEMONADE_LIVE_SCENARIOS and s.model not in {"builtin", "zerank-2-GGUF"}
    ]
    assert len(gguf_users) == 8
    for scenario in gguf_users:
        provenance = scenario.definition["model_provenance"]
        assert scenario.model == "Qwen/Qwen3-0.6B-GGUF"
        assert provenance["file"] == "Qwen3-0.6B-Q8_0.gguf"
        assert provenance["revision"] == "23749fefcc72300e3a2ad315e1317431b06b590a"
        assert provenance["terms_status"] == "accepted"

    broad = select_scenarios(
        scenarios, engines={"lemonade", "llama.cpp"}, models=set(), scenario_ids=set()
    )
    assert not LEMONADE_LIVE_SCENARIOS & {scenario.id for scenario in broad}


def test_lemonade_app_operator_checklist_lives_in_the_catalog():
    document = tomllib.loads(
        (REPO_ROOT / "inference/scenarios/lemonade-live-validation.toml").read_text(
            encoding="utf-8"
        )
    )

    checklists = {item["id"]: item for item in document["operator_checklist"]}
    app = checklists["lemonade.app.pin-startup-text"]
    steps = "\n".join(app["steps"])
    assert "validation-window" in app["tags"]
    assert "Pin control" in steps
    assert "pinned_models" in steps
    assert "text reply" in steps
    assert "Restore" in steps
