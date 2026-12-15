"""The laptop profile (DD-106): CPU model precision and the demo-library seed script."""

from types import SimpleNamespace

import httpx
import pytest

from src import cli
from src.api import seed_demo
from src.api.auth import CSRF_COOKIE, SESSION_COOKIE
from src.api.settings import Settings
from src.config import RAGConfig
from src.errors import ConfigurationError
from src.retrieval.embeddings import torch_dtype


class _Torch:
    float16, bfloat16, float32 = "fp16", "bf16", "fp32"


class TestModelDtype:
    @pytest.mark.parametrize(
        ("device", "setting", "expected"),
        [("cuda", "auto", "fp16"), ("cpu", "auto", "fp32"), ("cpu", "bfloat16", "bf16"),
         ("cuda", "float32", "fp32"), ("cpu", "float16", "fp32")],
    )
    def test_precision(self, device, setting, expected):
        assert torch_dtype(_Torch, device, setting) == expected

    def test_the_default_does_not_change_the_fingerprint(self):
        assert RAGConfig.default().embedding.dtype == RAGConfig.default().reranking.dtype == "auto"

    def test_the_api_passes_it_to_both_models_unless_offline(self):
        config = Settings("db", "redis", "v1", model_dtype="bfloat16").rag_config()
        assert (config.embedding.dtype, config.reranking.dtype) == ("bfloat16", "bfloat16")
        offline = Settings("db", "redis", "v1", offline=True, model_dtype="bfloat16").rag_config()
        assert offline.embedding.dtype == "auto"

    def test_an_unknown_precision_is_rejected(self):
        with pytest.raises(ConfigurationError, match="RAG_MODEL_DTYPE"):
            Settings("db", "redis", "v1", model_dtype="int4")


def _api(statuses: dict[str, list[str]], uploads: list[str]):
    """A fake app: register + login, then each upload gets a job whose status is read in turn."""

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/auth/register":
            return httpx.Response(409)
        if path == "/auth/login":
            return httpx.Response(
                200, json={"csrf_token": "csrf"},
                headers=[("set-cookie", f"{SESSION_COOKIE}=s1; Path=/; Secure"),
                         ("set-cookie", f"{CSRF_COOKIE}=c1; Path=/; Secure")],
            )
        assert request.headers["x-csrf-token"] == "csrf"
        assert request.headers["cookie"] == f"{SESSION_COOKIE}=s1; {CSRF_COOKIE}=c1"
        if request.method == "POST":
            assert request.headers["content-type"] == "application/pdf"
            name = request.url.params["filename"]
            uploads.append(name)
            return httpx.Response(202, json={"job_id": name})
        job = path.removeprefix("/jobs/")
        return httpx.Response(200, json={"status": statuses[job].pop(0), "error_code": "scanned_pdf"})

    return httpx.Client(base_url="http://app", transport=httpx.MockTransport(handle))


class TestSeedDemo:
    def test_uploads_each_pdf_and_reports_the_outcome(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(seed_demo.time, "sleep", lambda s: None)
        monkeypatch.setenv("DEMO_PASSWORD", "a-long-demo-password")
        (tmp_path / "a.pdf").write_bytes(b"%PDF-1")
        (tmp_path / "b.pdf").write_bytes(b"%PDF-2")
        uploads = []
        client = _api({"a.pdf": ["running", "succeeded"], "b.pdf": ["failed"]}, uploads)
        monkeypatch.setattr(seed_demo.httpx, "Client", lambda **kw: client)
        assert seed_demo.main(["--pdf-dir", str(tmp_path)]) == 1
        assert uploads == ["a.pdf", "b.pdf"]
        assert capsys.readouterr().out.splitlines() == ["a.pdf: succeeded", "b.pdf: failed (scanned_pdf)"]

    def test_a_job_that_never_finishes_times_out(self, tmp_path):
        (tmp_path / "a.pdf").write_bytes(b"%PDF-1")
        client = _api({"a.pdf": ["running"] * 50}, [])
        headers = seed_demo.sign_in(client, "demo@example.com", "a-long-demo-password")
        assert seed_demo.upload(client, headers, tmp_path / "a.pdf", timeout_s=0) == "timed out"

    def test_it_needs_a_password_and_some_pdfs(self, tmp_path, monkeypatch):
        monkeypatch.delenv("DEMO_PASSWORD", raising=False)
        with pytest.raises(SystemExit, match="DEMO_PASSWORD"):
            seed_demo.main(["--pdf-dir", str(tmp_path)])
        monkeypatch.setenv("DEMO_PASSWORD", "a-long-demo-password")
        with pytest.raises(SystemExit, match="No PDFs"):
            seed_demo.main(["--pdf-dir", str(tmp_path)])


class _Server:
    """Stands in for ``RemoteBackend``: the model name it serves, no network."""

    name = "fake"

    def __init__(self, config, base_url, key, serves=True):
        self.config, self.serves = config, serves

    def ready(self):
        return self.serves


def _args(**changes):
    values = {"llm_url": "http://server/v1", "llm_model": "m:4b", "figures": 0, "offline": False, "judge": False}
    return SimpleNamespace(**{**values, **changes})


class TestRemoteModel:
    def test_one_server_answers_and_captions_figures(self, monkeypatch):
        monkeypatch.setattr("src.api.llm.RemoteBackend", _Server)
        config, factory = cli._remote_model(_args(figures=8), RAGConfig.default())
        assert config.generation.model_id == "m:4b"
        assert (config.ingestion.parser, config.ingestion.max_figures) == ("docling", 8)
        assert factory().backend.name == "fake"

    def test_without_figures_the_parser_is_unchanged(self, monkeypatch):
        monkeypatch.setattr("src.api.llm.RemoteBackend", _Server)
        config, _ = cli._remote_model(_args(), RAGConfig.default())
        assert config.ingestion == RAGConfig.default().ingestion

    def test_a_server_without_the_model_is_refused(self, monkeypatch):
        monkeypatch.setattr("src.api.llm.RemoteBackend", lambda *a: _Server(*a, serves=False))
        with pytest.raises(ConfigurationError, match="does not serve"):
            cli._remote_model(_args(), RAGConfig.default())

    @pytest.mark.parametrize("changes", [{"llm_model": None}, {"offline": True}, {"judge": True}])
    def test_options_that_cannot_be_combined(self, changes):
        with pytest.raises(ConfigurationError, match="--llm-model"):
            cli._remote_model(_args(**changes), RAGConfig.default())

    @pytest.mark.parametrize("flags", [["--llm-model", "m"], ["--figures", "8"]])
    def test_the_other_flags_need_a_server_url(self, flags, capsys):
        assert cli.main(["run-benchmark", "--offline", *flags]) == 1
        assert "--llm-url" in capsys.readouterr().err
