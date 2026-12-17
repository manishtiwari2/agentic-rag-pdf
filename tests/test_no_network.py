"""The privacy claim: indexing and answering need no outbound network.

Every connection to a non-local address, and every DNS lookup of a name, fails
here. Local (loopback and Unix socket) connections stay allowed, because the
real stack talks to Postgres and Redis on the same host.
"""

import dataclasses
import ipaddress
import socket

import pytest

from src.pipeline import build_pipeline

QUESTION = "What recall did the hybrid system achieve?"


class OutboundBlocked(AssertionError):
    pass


def _is_local(address) -> bool:
    if isinstance(address, (str, bytes)):  # Unix socket path
        return True
    try:
        return ipaddress.ip_address(address[0]).is_loopback
    except ValueError:
        return address[0] == "localhost"


@pytest.fixture
def no_outbound(monkeypatch) -> list:
    attempts = []
    real_connect, real_connect_ex, real_getaddrinfo = (
        socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo,
    )

    def guard(real):
        def wrapper(self, address, *args):
            if not _is_local(address):
                attempts.append(address)
                raise OutboundBlocked(f"outbound connection to {address}")
            return real(self, address, *args)
        return wrapper

    def getaddrinfo(host, *args, **kwargs):
        if host not in (None, "localhost") and not _is_local((host,)):
            attempts.append(host)
            raise OutboundBlocked(f"DNS lookup of {host}")
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", guard(real_connect))
    monkeypatch.setattr(socket.socket, "connect_ex", guard(real_connect_ex))
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    return attempts


def test_the_guard_blocks_outside_addresses_and_names(no_outbound):
    with socket.socket() as sock, pytest.raises(OutboundBlocked):
        sock.connect(("93.184.216.34", 443))
    with pytest.raises(OutboundBlocked):
        socket.getaddrinfo("huggingface.co", 443)
    assert no_outbound == [("93.184.216.34", 443), "huggingface.co"]


def test_the_guard_lets_local_connections_through(no_outbound):
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        with socket.socket() as client:
            client.connect(server.getsockname())
    assert no_outbound == []


@pytest.mark.parametrize("strategy", ["dense", "agentic"])
def test_index_and_answer_use_no_network(no_outbound, offline_config, structured_pdf_path, strategy):
    config = dataclasses.replace(
        offline_config, retrieval=dataclasses.replace(offline_config.retrieval, strategy=strategy),
    )
    pipeline = build_pipeline(config)
    pipeline.index(structured_pdf_path)
    result = pipeline.ask(QUESTION)
    assert not result.abstained and result.citations
    assert no_outbound == []
