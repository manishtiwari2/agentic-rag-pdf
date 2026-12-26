"""Environment settings shared by API processes and ingestion jobs."""

import math
import os
from dataclasses import dataclass, replace
from typing import Literal, cast
from urllib.parse import urlsplit

from ..config import EmbeddingConfig, RAGConfig
from ..errors import ConfigurationError

EMBEDDING_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"


@dataclass(frozen=True)
class Settings:
    database_url: str
    redis_url: str
    code_version: str
    offline: bool = False
    llm_base_url: str = "http://ollama:11434/v1"
    llm_model: str = "qwen3-vl:4b-instruct-q4_K_M"
    llm_api_key: str = ""
    cors_origins: tuple[str, ...] = ()
    session_seconds: int = 12 * 60 * 60
    storage_bytes: int = 256 * 1024**2
    daily_questions: int = 100
    max_question_chars: int = 2000
    job_timeout_s: int = 240
    job_memory_bytes: int = 8 * 1024**3
    reranker_min_score: float | None = None
    retrieval_strategy: str = "agentic"
    worker_embedding_batch_size: int = EmbeddingConfig().batch_size
    llm_model_revision: str = ""
    max_figures: int = 0
    ocr: bool = False
    model_dtype: str = "auto"

    def __post_init__(self) -> None:
        if self.retrieval_strategy not in ("agentic", "adaptive"):
            raise ConfigurationError(
                "RAG_RETRIEVAL_STRATEGY must be agentic or adaptive."
            )
        if self.reranker_min_score is not None and not math.isfinite(
            self.reranker_min_score
        ):
            raise ConfigurationError("RAG_RERANKER_MIN_SCORE must be finite.")
        for origin in self.cors_origins:
            url = urlsplit(origin)
            if (
                url.scheme not in {"https", "http"}
                or not url.netloc
                or origin != f"{url.scheme}://{url.netloc}"
            ):
                raise ConfigurationError(
                    "CORS_ORIGINS must contain explicit origins without paths."
                )
        for name in (
            "session_seconds",
            "storage_bytes",
            "daily_questions",
            "max_question_chars",
            "job_timeout_s",
            "job_memory_bytes",
            "worker_embedding_batch_size",
        ):
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name.upper()} must be positive.")
        if self.max_figures < 0:
            raise ConfigurationError("MAX_FIGURES must not be negative.")
        if self.model_dtype not in ("auto", "float16", "bfloat16", "float32"):
            raise ConfigurationError(
                "RAG_MODEL_DTYPE must be auto, float16, bfloat16 or float32."
            )

    @classmethod
    def from_env(cls) -> "Settings":
        required = {
            name: os.environ.get(name, "")
            for name in ("DATABASE_URL", "REDIS_URL", "RAG_CODE_VERSION")
        }
        if not all(value.strip() for value in required.values()):
            raise ConfigurationError(
                "Set DATABASE_URL, REDIS_URL, and RAG_CODE_VERSION."
            )
        optional = {}
        for name in (
            "session_seconds",
            "storage_bytes",
            "daily_questions",
            "max_question_chars",
            "job_timeout_s",
            "job_memory_bytes",
            "worker_embedding_batch_size",
            "max_figures",
        ):
            if name.upper() in os.environ:
                try:
                    optional[name] = int(os.environ[name.upper()])
                except ValueError as exc:
                    raise ConfigurationError(
                        f"{name.upper()} must be an integer."
                    ) from exc
        floor = os.environ.get("RAG_RERANKER_MIN_SCORE")
        if floor:
            try:
                optional["reranker_min_score"] = float(floor)
            except ValueError as exc:
                raise ConfigurationError(
                    "RAG_RERANKER_MIN_SCORE must be a number."
                ) from exc
        return cls(
            database_url=required["DATABASE_URL"],
            redis_url=required["REDIS_URL"],
            code_version=required["RAG_CODE_VERSION"],
            offline=os.environ.get("RAG_OFFLINE") == "1",
            ocr=os.environ.get("RAG_OCR") == "1",
            llm_base_url=os.environ.get("LLM_BASE_URL", cls.llm_base_url),
            llm_model=os.environ.get("LLM_MODEL", cls.llm_model),
            llm_api_key=os.environ.get("LLM_API_KEY", ""),
            llm_model_revision=os.environ.get("LLM_MODEL_REVISION", ""),
            cors_origins=tuple(
                v.strip()
                for v in os.environ.get("CORS_ORIGINS", "").split(",")
                if v.strip()
            ),
            retrieval_strategy=os.environ.get(
                "RAG_RETRIEVAL_STRATEGY", cls.retrieval_strategy
            ),
            model_dtype=os.environ.get("RAG_MODEL_DTYPE", cls.model_dtype),
            **optional,
        )

    def rag_config(self) -> RAGConfig:
        config = RAGConfig.offline() if self.offline else RAGConfig.default()
        embedding, reranking = config.embedding, config.reranking
        generation = replace(config.generation, strict_evidence_budget=True)
        if not self.offline:
            generation = replace(generation, model_id=self.llm_model)
            # __post_init__ already rejected any other value.
            dtype = cast(
                Literal["auto", "float16", "bfloat16", "float32"], self.model_dtype
            )
            embedding = replace(embedding, revision=EMBEDDING_REVISION, dtype=dtype)
            reranking = replace(reranking, revision=RERANKER_REVISION, dtype=dtype)
        if self.reranker_min_score is not None:
            reranking = replace(reranking, min_score=self.reranker_min_score)
        ingestion = config.ingestion
        if self.max_figures and not self.offline:
            ingestion = replace(
                ingestion, parser="docling", max_figures=self.max_figures
            )
        if self.ocr:
            ingestion = replace(ingestion, ocr=True)
        # The refinement counterfactual is an extra model call that no user sees (DD-108).
        agents = replace(
            config.agents,
            record_refinement_counterfactual=False,
            prefer_rules=not self.offline,
        )
        return replace(
            config,
            ingestion=ingestion,
            retrieval=replace(config.retrieval, strategy=self.retrieval_strategy),
            agents=agents,
            embedding=embedding,
            generation=generation,
            reranking=reranking,
            conflicts=replace(config.conflicts, enabled=True),
        )
