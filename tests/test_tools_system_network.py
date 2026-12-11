import json
import os
import socket
from pathlib import Path

import pytest

from kernelis.tools.filesystem import FilesystemTool
from kernelis.tools.network import NetworkTool
from kernelis.tools.shell import ShellTool
from kernelis.tools.system import SystemTool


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


@pytest.fixture
def porta_aberta():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    yield sock.getsockname()[1]
    sock.close()


def test_network_port_check_aberta(porta_aberta: int):
    tool = NetworkTool()
    result = tool.execute("port_check", {"host": "127.0.0.1", "port": porta_aberta})
    assert result.success
    assert "OPEN" in result.output


def test_network_port_check_fechada():
    tool = NetworkTool()
    result = tool.execute("port_check", {"host": "127.0.0.1", "port": 59998})
    assert not result.success
    assert "CLOSED" in result.output


def test_network_dns_lookup_localhost():
    tool = NetworkTool()
    result = tool.execute("dns_lookup", {"host": "localhost"})
    assert result.success
    assert result.output == "127.0.0.1"


def test_network_http_check_local(servidor_local: int):
    tool = NetworkTool()
    result = tool.execute("http_check", {"url": f"http://127.0.0.1:{servidor_local}/"})
    assert result.success
    assert "HTTP 200" in result.output


def test_network_http_check_url_invalida():
    tool = NetworkTool()
    result = tool.execute("http_check", {"url": "http://"})
    assert not result.success


def test_system_disk(tmp_path: Path):
    tool = SystemTool()
    result = tool.execute("disk", {"path": str(tmp_path)})
    assert result.success
    data = json.loads(result.output)
    assert data["total_gb"] > 0
    assert data["free_gb"] >= 0


def test_system_which_encontrado():
    tool = SystemTool()
    result = tool.execute("which", {"binary": "python3"})
    assert result.success
    assert "python3" in result.output


def test_system_which_ausente():
    tool = SystemTool()
    result = tool.execute("which", {"binary": "binario-que-nao-existe-xyz"})
    assert not result.success
    assert result.exit_code == 1


def test_system_env_presente(monkeypatch):
    monkeypatch.setenv("KERNELIS_TESTE_ENV", "valor-teste")
    tool = SystemTool()
    result = tool.execute("env", {"key": "KERNELIS_TESTE_ENV"})
    assert result.success
    assert result.output == "valor-teste"


def test_system_env_ausente():
    tool = SystemTool()
    result = tool.execute("env", {"key": "KERNELIS_VARIAVEL_AUSENTE_XYZ"})
    assert not result.success
    assert result.exit_code == 1


def test_filesystem_read_inexistente_erro_limpo(tmp_path: Path):
    tool = FilesystemTool(base_dir=tmp_path)
    result = tool.execute("read", {"path": "nao-existe.txt"})
    assert not result.success
    assert result.exit_code == 1


def test_filesystem_exists_e_list(tmp_path: Path):
    tool = FilesystemTool(base_dir=tmp_path)
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    existe = tool.execute("exists", {"path": "a.txt"})
    assert existe.success
    assert existe.output == "exists"
    ausente = tool.execute("exists", {"path": "b.txt"})
    assert not ausente.success
    lista = tool.execute("list", {"path": "."})
    assert lista.success
    assert "a.txt" in lista.output
    nao_dir = tool.execute("list", {"path": "a.txt"})
    assert not nao_dir.success


def test_filesystem_sha256_inexistente_erro_limpo(tmp_path: Path):
    tool = FilesystemTool(base_dir=tmp_path)
    result = tool.execute("sha256", {"path": "nao-existe.txt"})
    assert not result.success


def test_shell_acao_nao_suportada(tmp_path: Path):
    tool = ShellTool(workdir=tmp_path)
    result = tool.execute("executar", {"command": "echo oi"})
    assert not result.success
    assert result.exit_code == 2


def test_shell_sem_comando_erro_limpo(tmp_path: Path):
    tool = ShellTool(workdir=tmp_path)
    result = tool.execute("run", {})
    assert not result.success
    assert result.exit_code == 2


def test_shell_timeout_expirado(tmp_path: Path):
    tool = ShellTool(workdir=tmp_path)
    result = tool.execute("run", {"command": "sleep 5", "timeout": 1})
    assert not result.success
    assert result.exit_code == 124
    assert "Timeout" in result.error


def test_network_dns_lookup_sem_host_erro_limpo() -> None:
    tool = NetworkTool()
    result = tool.execute("dns_lookup", {"host": ""})
    assert not result.success
    assert result.exit_code == 2


def test_network_http_check_sem_url_erro_limpo() -> None:
    tool = NetworkTool()
    result = tool.execute("http_check", {"url": ""})
    assert not result.success
    assert result.exit_code == 2


def test_network_acao_nao_suportada() -> None:
    tool = NetworkTool()
    result = tool.execute("pingar", {"host": "127.0.0.1"})
    assert not result.success
    assert result.exit_code == 2


def test_system_disk_caminho_invalido() -> None:
    tool = SystemTool()
    result = tool.execute("disk", {"path": "/caminho/que/nao/existe/xyz"})
    assert not result.success


def test_system_which_sem_binario_erro_limpo() -> None:
    tool = SystemTool()
    result = tool.execute("which", {"binary": ""})
    assert not result.success
    assert result.exit_code == 2


def test_system_env_sem_chave_erro_limpo() -> None:
    tool = SystemTool()
    result = tool.execute("env", {"key": ""})
    assert not result.success
    assert result.exit_code == 2


def test_system_acao_nao_suportada() -> None:
    tool = SystemTool()
    result = tool.execute("reiniciar", {})
    assert not result.success
    assert result.exit_code == 2


def test_shell_cwd_inexistente_erro_limpo(tmp_path: Path) -> None:
    tool = ShellTool(workdir=tmp_path)
    result = tool.execute("run", {"command": "echo oi", "cwd": "/caminho/que/nao/existe/xyz"})
    assert not result.success
    assert result.exit_code == 1
