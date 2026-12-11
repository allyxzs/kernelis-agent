from pathlib import Path

from kernelis import KernelisAgent, KernelisConfig
from kernelis.core.planner import ExecutionPlan
from kernelis.tools.base import BaseTool, ToolResult


class ExplodingTool(BaseTool):
    """Ferramenta de teste que sempre explode."""

    name = "explosiva"
    description = "Explode de propósito."

    def execute(self, action: str, params: dict) -> ToolResult:
        raise RuntimeError("kaboom interno")


def _plano_ferramenta_desconhecida(on_error: str) -> ExecutionPlan:
    return ExecutionPlan.from_dict(
        {
            "objective": "Plano com ferramenta inexistente",
            "steps": [
                {
                    "id": "s1",
                    "description": "Ferramenta que não existe",
                    "tool": "inexistente",
                    "action": "fazer",
                    "on_error": on_error,
                    "verify": {"type": "exit_code", "expected": 0},
                },
                {
                    "id": "s2",
                    "description": "Inspecionar sistema",
                    "tool": "system",
                    "action": "info",
                    "verify": {"type": "json_valid", "expected": True},
                },
            ],
        }
    )


def test_ferramenta_desconhecida_vira_falha_isolada_e_continua(tmp_path: Path):
    config = KernelisConfig(provider="mock", policy="autonomous", workdir=tmp_path)
    agent = KernelisAgent(config=config)
    report = agent.execute_plan(_plano_ferramenta_desconhecida("continue"))
    assert not report.success
    assert len(report.steps) == 2
    assert report.steps[0].result.exit_code == 2
    assert "não registrada" in report.steps[0].result.error
    assert report.steps[0].verification.passed is False
    assert report.steps[1].verification.passed
    assert len(agent.memory.events) == 2


def test_ferramenta_desconhecida_para_quando_on_error_stop(tmp_path: Path):
    config = KernelisConfig(provider="mock", policy="autonomous", workdir=tmp_path)
    agent = KernelisAgent(config=config)
    report = agent.execute_plan(_plano_ferramenta_desconhecida("stop"))
    assert not report.success
    assert len(report.steps) == 1


def test_ferramenta_que_explode_nao_mata_execucao(tmp_path: Path):
    config = KernelisConfig(provider="mock", policy="autonomous", workdir=tmp_path)
    agent = KernelisAgent(config=config)
    agent.registry.register(ExplodingTool())
    plan = ExecutionPlan.from_dict(
        {
            "objective": "Ferramenta que explode",
            "steps": [
                {
                    "id": "s1",
                    "description": "Explode",
                    "tool": "explosiva",
                    "action": "boom",
                    "on_error": "continue",
                    "verify": {"type": "exit_code", "expected": 0},
                },
                {
                    "id": "s2",
                    "description": "Inspecionar sistema",
                    "tool": "system",
                    "action": "info",
                    "verify": {"type": "json_valid", "expected": True},
                },
            ],
        }
    )
    report = agent.execute_plan(plan)
    assert not report.success
    assert len(report.steps) == 2
    assert "kaboom interno" in report.steps[0].result.error
    assert report.steps[1].verification.passed
