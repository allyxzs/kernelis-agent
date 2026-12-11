"""Configuração centralizada do Kernelis."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

ExecutionPolicy = Literal["safe", "confirm", "autonomous"]
ProviderType = Literal["openai", "ollama", "mock"]

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def _warn(message: str) -> None:
    print(f"kernelis: aviso: {message}", file=sys.stderr)


def _env_int(name: str, default: int, minimum: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        _warn(f"{name}={raw!r} não é um número inteiro; usando o padrão {default}.")
        return default
    if value < minimum:
        _warn(f"{name}={value} é menor que o mínimo {minimum}; usando {minimum}.")
        return minimum
    return value


@dataclass
class KernelisConfig:
    """Parâmetros de execução, modelo e segurança do agente Kernelis."""

    provider: ProviderType = "ollama"
    model: str = "qwen2.5-coder:14b"
    base_url: str = "http://localhost:11434/v1"
    api_key: str = "ollama"
    policy: ExecutionPolicy = "confirm"
    command_timeout: int = 60
    max_retries: int = 2
    workdir: Path = field(default_factory=lambda: Path.cwd())
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env_file: str | Path | None = None) -> "KernelisConfig":
        if env_file:
            load_dotenv(env_file)
        else:
            load_dotenv()

        provider = os.getenv("KERNELIS_PROVIDER", "ollama").lower()
        if provider not in ("openai", "ollama", "mock"):
            _warn(f"KERNELIS_PROVIDER={provider!r} desconhecido; usando 'ollama'.")
            provider = "ollama"

        policy = os.getenv("KERNELIS_POLICY", "confirm").lower()
        if policy not in ("safe", "confirm", "autonomous"):
            _warn(f"KERNELIS_POLICY={policy!r} desconhecida; usando 'confirm'.")
            policy = "confirm"

        log_level = os.getenv("KERNELIS_LOG_LEVEL", "INFO").upper()
        if log_level not in LOG_LEVELS:
            _warn(f"KERNELIS_LOG_LEVEL={log_level!r} desconhecido; usando 'INFO'.")
            log_level = "INFO"

        workdir = Path(os.getenv("KERNELIS_WORKDIR", ".")).resolve()
        if not workdir.exists():
            try:
                workdir.mkdir(parents=True, exist_ok=True)
            except OSError:
                _warn(
                    f"Não foi possível criar o diretório de trabalho {workdir}; "
                    "usando o diretório atual."
                )
                workdir = Path.cwd()

        return cls(
            provider=provider,  # type: ignore[arg-type]
            model=os.getenv("KERNELIS_MODEL", "qwen2.5-coder:14b"),
            base_url=os.getenv("KERNELIS_BASE_URL", "http://localhost:11434/v1"),
            api_key=os.getenv("KERNELIS_API_KEY", "ollama"),
            policy=policy,  # type: ignore[arg-type]
            command_timeout=_env_int("KERNELIS_COMMAND_TIMEOUT", 60, 1),
            max_retries=_env_int("KERNELIS_MAX_RETRIES", 2, 0),
            workdir=workdir,
            log_level=log_level,
        )
