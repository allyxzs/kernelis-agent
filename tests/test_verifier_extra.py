from pathlib import Path

from kernelis.core.verifier import VerificationSpec, Verifier
from kernelis.tools.base import ToolResult


def test_exit_code_expected_invalido_nao_explode():
    verifier = Verifier()
    spec = VerificationSpec(type="exit_code", expected="abc")
    result = verifier.verify(spec, ToolResult(success=True, exit_code=0))
    assert not result.passed
    assert "inválido" in result.message


def test_stdout_regex_invalido_nao_explode():
    verifier = Verifier()
    spec = VerificationSpec(type="stdout_regex", expected="[a-")
    result = verifier.verify(spec, ToolResult(success=True, output="abc"))
    assert not result.passed
    assert "inválida" in result.message


def test_port_open_sem_porta_nao_explode():
    verifier = Verifier()
    spec = VerificationSpec(type="port_open", target="localhost")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "inválida" in result.message


def test_port_open_porta_invalida_nao_explode():
    verifier = Verifier()
    spec = VerificationSpec(type="port_open", target="localhost:abc")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "inválida" in result.message


def test_port_open_porta_fechada():
    verifier = Verifier()
    spec = VerificationSpec(type="port_open", target="127.0.0.1:59999")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "fechada" in result.message


def test_file_contains_binario_nao_explode(tmp_path: Path):
    (tmp_path / "bin.dat").write_bytes(b"\x00\xff\xfe\xfd")
    verifier = Verifier(base_dir=tmp_path)
    spec = VerificationSpec(type="file_contains", target="bin.dat", expected="x")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "UTF-8" in result.message


def test_file_contains_fora_do_workdir_rejeitado(tmp_path: Path):
    fora = tmp_path.parent / "fora.txt"
    fora.write_text("segredo", encoding="utf-8")
    verifier = Verifier(base_dir=tmp_path)
    spec = VerificationSpec(type="file_contains", target=str(fora), expected="segredo")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "fora do diretório" in result.message


def test_file_exists_fora_do_workdir_rejeitado(tmp_path: Path):
    fora = tmp_path.parent / "fora.txt"
    fora.write_text("segredo", encoding="utf-8")
    verifier = Verifier(base_dir=tmp_path)
    spec = VerificationSpec(type="file_exists", target=str(fora))
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "fora do diretório" in result.message


def test_http_status_expected_invalido_nao_explode():
    verifier = Verifier()
    spec = VerificationSpec(type="http_status", target="http://127.0.0.1", expected="abc")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "inválido" in result.message


def test_stdout_regex_valido_pass():
    verifier = Verifier()
    spec = VerificationSpec(type="stdout_regex", expected=r"pronto em \d+s")
    result = verifier.verify(spec, ToolResult(success=True, output="pronto em 3s"))
    assert result.passed


def test_file_contains_arquivo_ausente(tmp_path: Path):
    verifier = Verifier(base_dir=tmp_path)
    spec = VerificationSpec(type="file_contains", target="ausente.txt", expected="x")
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "ausente" in result.message


def test_json_valid_invalido():
    verifier = Verifier()
    spec = VerificationSpec(type="json_valid")
    result = verifier.verify(spec, ToolResult(success=True, output="{não json"))
    assert not result.passed
    assert "inválido" in result.message


def test_http_status_local_ok(servidor_local):
    verifier = Verifier()
    spec = VerificationSpec(
        type="http_status", target=f"http://127.0.0.1:{servidor_local}/", expected=200
    )
    result = verifier.verify(spec, ToolResult(success=True))
    assert result.passed
    assert "HTTP 200" in result.message


def test_http_status_local_divergente(servidor_local):
    verifier = Verifier()
    spec = VerificationSpec(
        type="http_status", target=f"http://127.0.0.1:{servidor_local}/", expected=404
    )
    result = verifier.verify(spec, ToolResult(success=True))
    assert not result.passed
    assert "esperado=404" in result.message
