"""Shared fixtures.

The ``parser`` fixture is parametrized over every backend, so the ingestion
tests run twice and the two implementations cannot drift apart. DD-033 made the
parser genuinely swappable; this is what keeps it swappable.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

import pytest

from src.config import ChunkingConfig, IngestionConfig, RAGConfig
from src.ingestion.parser import PARSERS, build_parser

from . import pdf_fixtures


# Keep the integration services aligned with the pinned Compose images.
POSTGRES_IMAGE = "pgvector/pgvector:0.8.2-pg16-bookworm@sha256:00ba258a66dac104fd5171074a0084462a64a1369d8513f3d0a634e2f24d15bc"
REDIS_IMAGE = "redis:7.4.12-alpine@sha256:7f7d30b7fdd09467bac58198a1f166dd69789d348d4fe859cccb20e0cf287fbe"


def pytest_addoption(parser):
    parser.addoption(
        "--require-integration",
        action="store_true",
        help="Fail if the PostgreSQL and Redis integration tests cannot run.",
    )


def pytest_configure(config):
    if config.getoption("--require-integration"):
        for module in ("sqlalchemy", "fastapi", "arq"):
            if importlib.util.find_spec(module) is None:
                raise pytest.UsageError(
                    "Install the api and postgres extras to require integration tests."
                )


def _integration_unavailable(request, message):
    if request.config.getoption("--require-integration"):
        pytest.fail(message, pytrace=False)
    pytest.skip(message)


@pytest.fixture(scope="session")
def docker_ready(request):
    message = "Start Docker and confirm that docker info succeeds."
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        _integration_unavailable(request, message)
    if result.returncode != 0:
        _integration_unavailable(request, message)


def _require_testcontainers(request):
    if importlib.util.find_spec("testcontainers") is None:
        _integration_unavailable(
            request, "Install the integration dependency group to start test services."
        )


def _bind_to_localhost(container, port):
    # Testcontainers passes the ports mapping to the Docker SDK, which accepts a host IP and port.
    container.ports[str(port)] = ("127.0.0.1", 0)


@pytest.fixture(scope="session")
def postgres_url(request, docker_ready):
    override = os.environ.get("RAG_TEST_DATABASE_URL")
    if override:
        yield override
        return

    _require_testcontainers(request)
    from testcontainers.postgres import PostgresContainer

    postgres = PostgresContainer(
        POSTGRES_IMAGE,
        username="test_admin",
        password=uuid4().hex,
        dbname="postgres",
        driver="psycopg",
    )
    _bind_to_localhost(postgres, 5432)
    with postgres:
        yield postgres.get_connection_url(host="127.0.0.1")


@pytest.fixture(scope="session")
def redis_url(request, docker_ready):
    override = os.environ.get("RAG_TEST_REDIS_URL")
    if override:
        yield override
        return

    _require_testcontainers(request)
    from testcontainers.core.container import DockerContainer
    from testcontainers.core.wait_strategies import LogMessageWaitStrategy

    redis = DockerContainer(REDIS_IMAGE).waiting_for(
        LogMessageWaitStrategy("Ready to accept connections").with_startup_timeout(30)
    )
    _bind_to_localhost(redis, 6379)
    with redis:
        yield f"redis://127.0.0.1:{redis.get_exposed_port(6379)}/0"


@pytest.fixture(scope="module")
def engine(postgres_url):
    from alembic import command
    from alembic.config import Config

    from src.storage.database import build_engine

    suffix = uuid4().hex
    database, role = f"test_rag_{suffix}", f"test_role_{suffix}"
    password = uuid4().hex
    with ExitStack() as cleanup:
        admin = build_engine(postgres_url)
        cleanup.callback(admin.dispose)
        conn = cleanup.enter_context(
            admin.connect().execution_options(isolation_level="AUTOCOMMIT")
        )

        conn.exec_driver_sql(
            f"CREATE ROLE {role} LOGIN NOBYPASSRLS PASSWORD '{password}'"
        )
        cleanup.callback(conn.exec_driver_sql, f"DROP ROLE {role}")
        # A fresh database keeps Alembic's version table and public schema isolated.
        conn.exec_driver_sql(f"CREATE DATABASE {database} TEMPLATE template0")
        cleanup.callback(conn.exec_driver_sql, f"DROP DATABASE {database} WITH (FORCE)")

        url = admin.url.difference_update_query(("dbname",)).set(database=database)
        migrated = build_engine(url.render_as_string(hide_password=False))
        cleanup.callback(migrated.dispose)
        with migrated.begin() as migration_conn:
            if (
                migration_conn.exec_driver_sql("SELECT current_database()").scalar_one()
                != database
            ):
                pytest.fail(
                    "The PostgreSQL connection did not select the isolated test database."
                )
            config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
            config.attributes["connection"] = migration_conn
            command.upgrade(config, "head")
            command.downgrade(config, "base")
            command.upgrade(config, "head")
            command.check(config)
            migration_conn.exec_driver_sql(f"GRANT USAGE ON SCHEMA public TO {role}")
            migration_conn.exec_driver_sql(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            migration_conn.exec_driver_sql(
                f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )

        app_url = url.difference_update_query(("user", "password")).set(
            username=role, password=password
        )
        app = build_engine(app_url.render_as_string(hide_password=False))
        cleanup.callback(app.dispose)
        yield app


def _installed(name: str) -> bool:
    """Is this backend's library importable?

    PyMuPDF is an optional, AGPL-3.0, test-only dependency (DD-033), so its
    half of the parser-equivalence tests is skipped rather than failed when it
    is absent.
    """
    module = {"pdfplumber": "pdfplumber", "pymupdf": "pymupdf"}.get(name, name)
    return importlib.util.find_spec(module) is not None


# Docling only swaps the table step and is slow, so tests/test_docling_parser.py
# covers it instead of every parser-equivalence test.
PARSER_NAMES = [name for name in sorted(PARSERS) if name != "docling" and _installed(name)]


@pytest.fixture(params=PARSER_NAMES)
def parser_name(request) -> str:
    return request.param


@pytest.fixture
def parser(parser_name: str):
    return build_parser(IngestionConfig(parser=parser_name))


@pytest.fixture
def make_parser(parser_name: str):
    """Build a parser of the same backend with a custom configuration."""

    def factory(**overrides):
        return build_parser(IngestionConfig(parser=parser_name, **overrides))

    return factory


@pytest.fixture
def offline_config() -> RAGConfig:
    """Small chunks so a short fixture still produces several of them."""
    config = RAGConfig.offline()
    return RAGConfig(
        ingestion=config.ingestion,
        chunking=ChunkingConfig(chunk_size=400, chunk_overlap=80),
        embedding=config.embedding,
        retrieval=config.retrieval,
        generation=config.generation,
        # Without this the offline fixture would inherit the model-backed
        # reranker, and a hybrid test would try to download weights.
        reranking=config.reranking,
        # Likewise the rule-based agents: the default "llm" agents are refused
        # on the scripted backend (DD-055).
        agents=config.agents,
    )


@pytest.fixture
def structured_document(parser):
    return parser.parse_bytes(pdf_fixtures.structured_pdf(), "structured.pdf")


@pytest.fixture
def structured_pdf_path(tmp_path):
    path = tmp_path / "structured.pdf"
    path.write_bytes(pdf_fixtures.structured_pdf())
    return path
