import socket
from pathlib import Path

import pytest

from offline.dependency_checker import scan
from offline.network_guard import NetworkBlockedError, NetworkGuard

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def guard():
    g = NetworkGuard()
    g.install()
    yield g
    g.uninstall()


def test_external_connect_and_dns_blocked(guard):
    with socket.socket() as s, pytest.raises(NetworkBlockedError):
        s.connect(("192.0.2.1", 80))
    with pytest.raises(NetworkBlockedError):
        socket.getaddrinfo("example.com", 443)
    assert len(guard.violations) == 2


def test_loopback_allowed(guard):
    with socket.socket() as server, socket.socket() as client:
        server.bind(("127.0.0.1", 0))
        server.listen()
        client.connect(server.getsockname())
    assert not guard.violations


def test_uninstall_restores():
    before = (socket.socket.connect, socket.getaddrinfo)
    g = NetworkGuard()
    g.install()
    g.uninstall()
    assert (socket.socket.connect, socket.getaddrinfo) == before


def test_scanner_detects_banned_import(tmp_path):
    (tmp_path / "x.py").write_text("import requests\nfrom urllib import request\n")
    assert [f.line for f in scan(tmp_path)] == [1, 2]


def test_project_has_no_network_imports():
    assert scan(ROOT) == []
