"""Validate the deployment modes without starting Docker services."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from src.api.settings import Settings
from src.config import (
    MODEL_REGISTRY,
    MODEL_VRAM_BUDGET_GB,
    QWEN3_VL_MODEL,
    QWEN3_VL_REVISION,
    GenerationConfig,
    RAGConfig,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def compose_config(tmp_path):
    docker = shutil.which("docker")
    if not docker or subprocess.run([docker, "compose", "version"], capture_output=True, timeout=15).returncode:
        pytest.skip("Docker Compose is unavailable")
    env_file = tmp_path / "compose.env"
    env_file.touch()
    env = {
        **os.environ, "COMPOSE_PROFILES": "", "POSTGRES_PASSWORD": "admin@:/test",
        "RAG_DB_PASSWORD": "app/:@test", "RAG_CODE_VERSION": "compose-tests", "RAG_OFFLINE": "0", "HF_TOKEN": "",
        "API_HOST": "127.0.0.1", "API_PORT": "8000", "LLM_MODEL": "test-model", "VLLM_MODEL": "org/test-model",
        "RAG_DB_NAME": "rag_test", "VLLM_MODEL_REVISION": "0" * 40,
    }

    def config(*options, omit=None):
        variables = env if omit is None else {key: value for key, value in env.items() if key != omit}
        result = subprocess.run(
            [docker, "compose", "--env-file", str(env_file), "-f", "docker-compose.yml",
             *options, "config", "--format", "json"],
            cwd=ROOT, env=variables, capture_output=True, encoding="utf-8", timeout=20,
        )
        if omit is not None:
            assert result.returncode != 0
            return result.stderr
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)["services"]

    return config


def test_default_profile_uses_ollama_and_a_restricted_runtime_login(compose_config):
    services = compose_config()
    assert {"api", "worker", "migrate", "postgres", "redis", "ollama", "ollama-model"} <= services.keys()
    assert [name for name, service in services.items() if service.get("ports")] == ["api"]
    assert services["api"]["ports"][0]["host_ip"] == "127.0.0.1"
    for name in ("api", "worker"):
        environment = services[name]["environment"]
        assert environment["DATABASE_URL"] == "postgresql+psycopg://rag_app@postgres:5432/rag_test"
        assert environment["PGPASSWORD"] == "app/:@test"
        assert "POSTGRES_PASSWORD" not in environment
        assert services[name]["depends_on"]["migrate"]["condition"] == "service_completed_successfully"
    assert services["migrate"]["environment"]["PGPASSWORD"] == "admin@:/test"
    assert services["postgres"]["environment"]["POSTGRES_DB"] == "rag_test"
    assert services["api"]["depends_on"]["prefetch-models"]["condition"] == "service_completed_successfully"
    assert services["api"]["environment"]["LLM_MODEL"] == services["ollama-model"]["command"][0]
    assert services["api"]["depends_on"]["ollama-model"]["condition"] == "service_completed_successfully"
    assert services["ollama"]["deploy"]["resources"]["reservations"]["devices"][0]["count"] == 1


@pytest.mark.parametrize("options", [(), ("-f", "docker-compose.laptop.yml")], ids=["default", "laptop"])
def test_ollama_loads_the_model_at_start_and_keeps_it(compose_config, options):
    services = compose_config(*options)
    assert services["ollama"]["environment"]["OLLAMA_KEEP_ALIVE"] == "-1"
    assert 'ollama run "$$0"' in services["ollama-model"]["entrypoint"][-1]


def test_cpu_override_runs_offline_without_model_servers(compose_config):
    services = compose_config("-f", "docker-compose.cpu.yml")
    assert {"ollama", "ollama-model", "vllm"}.isdisjoint(services)
    assert all(services[name]["environment"]["RAG_OFFLINE"] == "1" for name in ("api", "worker", "prefetch-models"))
    assert set(services["api"]["depends_on"]) == {"migrate", "redis", "prefetch-models"}


def test_laptop_profile_runs_real_models_on_cpu_inside_12_gib(compose_config):
    services = compose_config("-f", "docker-compose.laptop.yml")
    assert "deploy" not in services["ollama"]
    assert services["api"]["depends_on"]["ollama-model"]["condition"] == "service_completed_successfully"
    for name in ("api", "worker"):
        assert services[name]["environment"]["RAG_MODEL_DTYPE"] == "bfloat16"
        assert services[name]["environment"]["RAG_OFFLINE"] == "0"
    limits = {name: services[name].get("mem_limit") for name in ("ollama", "api", "worker", "postgres", "redis")}
    assert all(limits.values())
    assert sum(int(limit) for limit in limits.values()) <= 12 * 1024**3


def test_vllm_profile_replaces_ollama_with_the_same_served_alias(compose_config):
    services = compose_config("-f", "docker-compose.vllm.yml", "--profile", "vllm")
    assert {"ollama", "ollama-model"}.isdisjoint(services)
    assert services["api"]["depends_on"]["vllm"]["condition"] == "service_healthy"
    model_args = services["vllm"]["command"]
    assert model_args[model_args.index("--model") + 1] == "org/test-model"
    assert model_args[model_args.index("--revision") + 1] == model_args[model_args.index("--tokenizer-revision") + 1]
    for name in ("api", "worker"):
        environment = services[name]["environment"]
        assert environment["LLM_BASE_URL"] == "http://vllm:8000/v1"
        assert environment["LLM_MODEL"] == model_args[model_args.index("--served-model-name") + 1]
        assert environment["LLM_MODEL_REVISION"] == model_args[model_args.index("--revision") + 1]


def test_qwen3_vl_model_and_revision_match_everywhere():
    info = MODEL_REGISTRY[QWEN3_VL_MODEL]
    assert info.commercial_use and info.license == "apache-2.0"
    config = RAGConfig(generation=GenerationConfig(model_id=QWEN3_VL_MODEL)).validate()
    assert config.estimate_vram_gb() <= MODEL_VRAM_BUDGET_GB
    assert len(QWEN3_VL_REVISION) == 40
    vllm = (ROOT / "docker-compose.vllm.yml").read_text(encoding="utf-8")
    assert QWEN3_VL_MODEL in vllm and QWEN3_VL_REVISION in vllm
    tag = Settings.llm_model
    assert tag in vllm and tag in (ROOT / ".env.example").read_text(encoding="utf-8")
    assert tag in (ROOT / "docker-compose.yml").read_text(encoding="utf-8")


def test_compose_requires_an_app_password(compose_config):
    assert "Set RAG_DB_PASSWORD for the app role" in compose_config(omit="RAG_DB_PASSWORD")
