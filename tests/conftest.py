"""Fixtures compartilhadas dos testes do Kernelis."""

import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest


@pytest.fixture(autouse=True)
def _sem_proxy(monkeypatch):
    # O httpx lê as variáveis de proxy do ambiente; em ambientes com
    # no_proxy contendo IPv6 entre colchetes ele falha ao parsear
    # (InvalidURL). Os testes de rede local não usam proxy.
    for key in (
        "http_proxy",
        "https_proxy",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "all_proxy",
        "ALL_PROXY",
        "no_proxy",
        "NO_PROXY",
    ):
        monkeypatch.delenv(key, raising=False)
    assert "HTTP_PROXY" not in os.environ


class _QuietHandler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - nome exigido pelo http.server
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *args):  # noqa: D102
        pass


@pytest.fixture
def servidor_local():
    """Servidor HTTP local numa porta efêmera; devolve o número da porta."""
    server = HTTPServer(("127.0.0.1", 0), _QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1]
    server.shutdown()
