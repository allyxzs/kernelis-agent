from pathlib import Path

from typer.testing import CliRunner

from kernelis.cli import app

runner = CliRunner()


def test_version_flag():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "Kernelis v0.3.0" in result.output


def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "Kernelis v0.3.0" in result.output


def test_modulo_direto_funciona():
    import subprocess
    import sys

    proc = subprocess.run(
        [sys.executable, "-m", "kernelis", "--version"],
        capture_output=True,
        text=True,
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    assert proc.returncode == 0
    assert "Kernelis v0.3.0" in proc.stdout


def test_run_objetivo_vazio_exit_2():
    result = runner.invoke(app, ["run", "", "--mock", "--auto"])
    assert result.exit_code == 2
    assert "não pode estar vazio" in result.output


def test_run_mock_auto_ok():
    result = runner.invoke(app, ["run", "Inspecionar ambiente", "--mock", "--auto"])
    assert result.exit_code == 0
    assert "TAREFA CONCLUÍDA E VERIFICADA" in result.output
    assert "Inspecionar ambiente" in result.output


def test_doctor_ok():
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "Sistema" in result.output
    assert "Disco" in result.output


def test_playbook_vazio_exit_2(tmp_path: Path):
    vazio = tmp_path / "vazio.yaml"
    vazio.write_text("", encoding="utf-8")
    result = runner.invoke(app, ["playbook", str(vazio), "--auto"])
    assert result.exit_code == 2
    assert "Playbook inválido" in result.output


def test_playbook_lista_exit_2(tmp_path: Path):
    lista = tmp_path / "lista.yaml"
    lista.write_text("- id: s1\n  tool: system\n  action: info\n", encoding="utf-8")
    result = runner.invoke(app, ["playbook", str(lista), "--auto"])
    assert result.exit_code == 2
    assert "Playbook inválido" in result.output


def test_playbook_exemplo_ok(tmp_path: Path):
    exemplo = Path(__file__).resolve().parent.parent / "examples" / "tasks.yaml"
    result = runner.invoke(
        app,
        [
            "playbook",
            str(exemplo),
            "--auto",
            "--json-out",
            str(tmp_path / "report.json"),
        ],
    )
    assert result.exit_code == 0
    assert "TAREFA CONCLUÍDA E VERIFICADA" in result.output
    assert (tmp_path / "report.json").exists()
