"""The Colab database startup works even when apt starts PostgreSQL."""

import ast
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.test_notebooks import _code, build_notebooks


@pytest.mark.parametrize("status", [0, 3])
def test_colab_starts_postgres_only_when_stopped(status):
    source = next(
        cell for cell in _code(build_notebooks.COLAB_DEMO) if "pg_ctlcluster" in cell
    )
    statements = [
        statement
        for statement in ast.parse(source).body
        if any(
            isinstance(node, ast.Constant) and node.value == "pg_ctlcluster"
            for node in ast.walk(statement)
        )
    ]
    status_check = Mock(return_value=SimpleNamespace(returncode=status))
    subprocess = SimpleNamespace(run=status_check)
    starts = []
    exec(
        compile(ast.Module(body=statements, type_ignores=[]), "colab", "exec"),
        {"subprocess": subprocess, "sh": lambda *args: starts.append(args)},
    )
    expected = [] if status == 0 else [("pg_ctlcluster", "16", "main", "start")]
    status_check.assert_called_once_with(
        ["pg_ctlcluster", "16", "main", "status"], capture_output=True
    )
    assert starts == expected
