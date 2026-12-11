import json
import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from kernelis import KernelisAgent, KernelisConfig
from kernelis.cli import app
from kernelis.core.planner import ExecutionPlan
from kernelis.llm.base import LLMProvider

runner = CliRunner()


@pytest.fixture(autouse=True)
def _limpar_env(monkeypatch):
    for key in list(os.environ):
        if key.startswith("KERNELIS_"):
            monkeypatch.delenv(key, raising=False)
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


def test_run_provedor_indisponivel_exit_2(monkeypatch):
    monkeypatch.setenv("KERNELIS_BASE_URL", "http://127.0.0.1:9/v1")
    result = runner.invoke(app, ["run", "Inspecionar ambiente", "--auto"])
    assert result.exit_code == 2
    assert "Provedor LLM indisponível" in result.output
    assert "Traceback" not in result.output


class _ProvedorJsonInvalido(LLMProvider):
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        return "isto não é json {["


def test_run_plano_invalido_exit_2(monkeypatch):
    import kernelis.core.agent as agent_mod

    monkeypatch.setattr(agent_mod, "build_provider", lambda config: _ProvedorJsonInvalido())
    result = runner.invoke(app, ["run", "Inspecionar ambiente", "--auto"])
    assert result.exit_code == 2
    assert "Plano inválido" in result.output
    assert "Traceback" not in result.output


def test_playbook_yaml_sintaxe_invalida_exit_2(tmp_path: Path):
    invalido = tmp_path / "invalido.yaml"
    invalido.write_text("objective: [chave sem fechar\n", encoding="utf-8")
    result = runner.invoke(app, ["playbook", str(invalido), "--auto"])
    assert result.exit_code == 2
    assert "Playbook inválido" in result.output
    assert "Traceback" not in result.output


def test_playbook_etapa_sem_tool_exit_2(tmp_path: Path):
    ruim = tmp_path / "ruim.yaml"
    ruim.write_text(
        'objective: "x"\nsteps:\n  - id: s1\n    action: info\n',
        encoding="utf-8",
    )
    result = runner.invoke(app, ["playbook", str(ruim), "--auto"])
    assert result.exit_code == 2
    assert "não informa 'tool'" in result.output


def test_run_mock_com_json_out(tmp_path: Path):
    saida = tmp_path / "relatorio.json"
    result = runner.invoke(
        app, ["run", "Inspecionar ambiente", "--mock", "--auto", "--json-out", str(saida)]
    )
    assert result.exit_code == 0
    assert saida.exists()
    assert "Relatório JSON salvo" in result.output


def test_agent_run_metodo_mock(tmp_path: Path):
    config = KernelisConfig(provider="mock", policy="autonomous", workdir=tmp_path)
    agent = KernelisAgent(config=config)
    report = agent.run("Inspecionar ambiente local")
    assert report.success
    assert report.objective == "Inspecionar ambiente local"
    assert len(report.steps) == 1


def test_confirm_recusado_registra_falha(tmp_path: Path):
    config = KernelisConfig(provider="mock", policy="confirm", workdir=tmp_path)
    agent = KernelisAgent(config=config)
    plan = ExecutionPlan.from_dict(
        {
            "objective": "x",
            "steps": [
                {
                    "id": "s1",
                    "description": "Recusada",
                    "tool": "system",
                    "action": "info",
                    "on_error": "continue",
                    "verify": {"type": "json_valid", "expected": True},
                },
                {
                    "id": "s2",
                    "description": "Aceita",
                    "tool": "system",
                    "action": "info",
                    "verify": {"type": "json_valid", "expected": True},
                },
            ],
        }
    )
    recusas = {"s1": False, "s2": True}
    report = agent.execute_plan(plan, confirm_callback=lambda step: recusas[step.id])
    assert not report.success
    assert len(report.steps) == 2
    assert report.steps[0].result.exit_code == 130
    assert "cancelado pelo operador" in report.steps[0].verification.message
    assert report.steps[1].verification.passed


def test_workdir_arquivo_no_caminho_cai_para_cwd(monkeypatch, tmp_path, capsys):
    arquivo = tmp_path / "um-arquivo"
    arquivo.write_text("x", encoding="utf-8")
    monkeypatch.setenv("KERNELIS_WORKDIR", str(arquivo / "sub"))
    config = KernelisConfig.from_env()
    assert config.workdir == Path.cwd()
    assert "Não foi possível criar" in capsys.readouterr().err


def test_run_mock_falha_na_verificacao_exit_1(monkeypatch):
    import kernelis.core.agent as agent_mod
    from kernelis.llm.base import LLMProvider

    class _ProvedorPlanoFalho(LLMProvider):
        def complete(self, system_prompt: str, user_prompt: str) -> str:
            return json.dumps(
                {
                    "objective": "x",
                    "steps": [
                        {
                            "id": "s1",
                            "description": "Eco que não bate",
                            "tool": "shell",
                            "action": "run",
                            "params": {"command": "echo oi"},
                            "verify": {"type": "stdout_contains", "expected": "nunca-vai-bater"},
                        }
                    ],
                }
            )

    monkeypatch.setattr(agent_mod, "build_provider", lambda config: _ProvedorPlanoFalho())
    result = runner.invoke(app, ["run", "Teste de falha", "--auto"])
    assert result.exit_code == 1
    assert "FALHA" in result.output or "FALHOU" in result.output


def test_run_confirm_recusa_interativa(monkeypatch):
    monkeypatch.setenv("KERNELIS_POLICY", "confirm")
    result = runner.invoke(app, ["run", "Inspecionar ambiente", "--mock"], input="n\n")
    assert result.exit_code == 1
    assert "FALHOU" in result.output or "recusada" in result.output.lower()


def test_run_confirm_aceita_interativa(monkeypatch):
    monkeypatch.setenv("KERNELIS_POLICY", "confirm")
    result = runner.invoke(app, ["run", "Inspecionar ambiente", "--mock"], input="y\n")
    assert result.exit_code == 0
    assert "TAREFA CONCLUÍDA E VERIFICADA" in result.output
