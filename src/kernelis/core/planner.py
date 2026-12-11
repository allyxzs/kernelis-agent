"""Planejador de tarefas técnicas do Kernelis."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from kernelis.core.verifier import VerificationSpec
from kernelis.llm.base import LLMProvider
from kernelis.prompts.system import SYSTEM_PROMPT

ErrorStrategy = Literal["stop", "continue"]


@dataclass
class PlanStep:
    id: str
    description: str
    tool: str
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    verify: VerificationSpec = field(default_factory=VerificationSpec)
    on_error: ErrorStrategy = "stop"


@dataclass
class ExecutionPlan:
    objective: str
    steps: list[PlanStep] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExecutionPlan":
        if not isinstance(data, dict):
            raise ValueError(
                "O plano precisa ser um objeto com 'objective' e 'steps' "
                f"(recebido: {type(data).__name__})."
            )
        raw_steps = data.get("steps", [])
        if not isinstance(raw_steps, list):
            raise ValueError(
                f"O plano precisa ter 'steps' como lista (recebido: {type(raw_steps).__name__})."
            )
        steps: list[PlanStep] = []
        for idx, raw in enumerate(raw_steps, start=1):
            if not isinstance(raw, dict):
                raise ValueError(
                    f"A etapa #{idx} do plano precisa ser um objeto "
                    f"(recebido: {type(raw).__name__})."
                )
            step_id = str(raw.get("id", f"step-{idx}"))
            tool = raw.get("tool")
            action = raw.get("action")
            if not isinstance(tool, str) or not tool.strip():
                raise ValueError(f"A etapa '{step_id}' do plano não informa 'tool'.")
            if not isinstance(action, str) or not action.strip():
                raise ValueError(f"A etapa '{step_id}' do plano não informa 'action'.")
            raw_verify = raw.get("verify") or {}
            if not isinstance(raw_verify, dict):
                raise ValueError(
                    f"A etapa '{step_id}' do plano tem 'verify' inválido "
                    f"(recebido: {type(raw_verify).__name__})."
                )
            verify = VerificationSpec(
                type=str(raw_verify.get("type", "exit_code")),
                expected=raw_verify.get("expected", 0),
                target=str(raw_verify.get("target", "")),
            )
            on_error = str(raw.get("on_error", "stop")).lower()
            if on_error not in ("stop", "continue"):
                on_error = "stop"
            params = raw.get("params") or {}
            if not isinstance(params, dict):
                raise ValueError(
                    f"A etapa '{step_id}' do plano tem 'params' inválido "
                    f"(recebido: {type(params).__name__})."
                )
            steps.append(
                PlanStep(
                    id=step_id,
                    description=str(raw.get("description", "")),
                    tool=tool.strip(),
                    action=action.strip(),
                    params=dict(params),
                    verify=verify,
                    on_error=on_error,  # type: ignore[arg-type]
                )
            )
        return cls(objective=str(data.get("objective", "")), steps=steps)


class TaskPlanner:
    """Converte objetivos em planos estruturados com critérios de verificação."""

    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        cleaned = text.strip()
        fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
        if fence:
            cleaned = fence.group(1)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "O provedor LLM não retornou um plano JSON válido "
                f"({exc}). Tente de novo ou use --mock."
            ) from exc
        if not isinstance(parsed, dict):
            raise ValueError(
                "O provedor LLM retornou JSON, mas não um objeto de plano "
                f"(recebido: {type(parsed).__name__})."
            )
        return parsed

    def plan(self, objective: str, available_tools: dict[str, str]) -> ExecutionPlan:
        tools_summary = "\n".join(f"- {name}: {desc}" for name, desc in available_tools.items())
        prompt = (
            f"Objetivo técnico:\n{objective}\n\n"
            f"Ferramentas disponíveis:\n{tools_summary}\n\n"
            "Gere o plano em JSON válido com verificação para cada etapa."
        )
        raw_response = self.provider.complete(SYSTEM_PROMPT, prompt)
        data = self._extract_json(raw_response)
        # O objetivo do relatório é o objetivo pedido, nunca o texto
        # cru do prompt ou o que o LLM decidir ecoar.
        data["objective"] = objective
        return ExecutionPlan.from_dict(data)
