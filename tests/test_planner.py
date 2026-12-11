import pytest

from kernelis.core.planner import ExecutionPlan, TaskPlanner
from kernelis.llm.providers import MockLLMProvider


def test_plan_mock_usa_objetivo_real():
    planner = TaskPlanner(MockLLMProvider())
    plan = planner.plan("Inspecionar ambiente local", {"system": "Diagnóstico"})
    assert plan.objective == "Inspecionar ambiente local"
    assert "Ferramentas disponíveis" not in plan.objective


def test_extract_json_invalido_erro_limpo():
    with pytest.raises(ValueError, match="JSON válido"):
        TaskPlanner._extract_json("isto não é json {[")


def test_extract_json_nao_objeto_erro_limpo():
    with pytest.raises(ValueError, match="não um objeto"):
        TaskPlanner._extract_json("[1, 2, 3]")


def test_extract_json_com_fence_aninhado():
    fenced = (
        '```json\n{"objective": "x", "steps": [{"id": "s1", "tool": "system", '
        '"action": "info", "params": {}, "verify": {"type": "exit_code", '
        '"expected": 0}}]}\n```'
    )
    data = TaskPlanner._extract_json(fenced)
    assert data["objective"] == "x"
    assert data["steps"][0]["id"] == "s1"


def test_from_dict_sem_tool_erro_limpo():
    with pytest.raises(ValueError, match="não informa 'tool'"):
        ExecutionPlan.from_dict({"objective": "x", "steps": [{"id": "s1", "action": "info"}]})


def test_from_dict_sem_action_erro_limpo():
    with pytest.raises(ValueError, match="não informa 'action'"):
        ExecutionPlan.from_dict({"objective": "x", "steps": [{"id": "s1", "tool": "system"}]})


def test_from_dict_dados_nao_dict_erro_limpo():
    with pytest.raises(ValueError, match="precisa ser um objeto"):
        ExecutionPlan.from_dict(["não", "é", "um", "plano"])  # type: ignore[arg-type]


def test_from_dict_steps_nao_lista_erro_limpo():
    with pytest.raises(ValueError, match="'steps' como lista"):
        ExecutionPlan.from_dict({"objective": "x", "steps": "s1"})  # type: ignore[arg-type]


def test_from_dict_etapa_nao_dict_erro_limpo():
    with pytest.raises(ValueError, match="precisa ser um objeto"):
        ExecutionPlan.from_dict({"objective": "x", "steps": ["s1"]})


def test_from_dict_params_nao_dict_erro_limpo():
    with pytest.raises(ValueError, match="'params' inválido"):
        ExecutionPlan.from_dict(
            {
                "objective": "x",
                "steps": [
                    {
                        "id": "s1",
                        "tool": "system",
                        "action": "info",
                        "params": ["não", "dict"],
                    }
                ],
            }
        )


def test_from_dict_verify_nao_dict_erro_limpo():
    with pytest.raises(ValueError, match="'verify' inválido"):
        ExecutionPlan.from_dict(
            {
                "objective": "x",
                "steps": [
                    {
                        "id": "s1",
                        "tool": "system",
                        "action": "info",
                        "verify": ["não", "dict"],
                    }
                ],
            }
        )


def test_from_dict_on_error_invalido_cai_para_stop():
    plan = ExecutionPlan.from_dict(
        {
            "objective": "x",
            "steps": [
                {
                    "id": "s1",
                    "tool": "system",
                    "action": "info",
                    "on_error": "qualquer",
                }
            ],
        }
    )
    assert plan.steps[0].on_error == "stop"
