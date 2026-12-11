import os

import pytest

from kernelis.config import KernelisConfig


@pytest.fixture(autouse=True)
def _limpar_env(monkeypatch):
    for key in list(os.environ):
        if key.startswith("KERNELIS_"):
            monkeypatch.delenv(key, raising=False)


def test_timeout_invalido_usa_padrao_com_aviso(monkeypatch, capsys):
    monkeypatch.setenv("KERNELIS_COMMAND_TIMEOUT", "abc")
    config = KernelisConfig.from_env()
    assert config.command_timeout == 60
    assert "KERNELIS_COMMAND_TIMEOUT" in capsys.readouterr().err


def test_retries_invalido_usa_padrao_com_aviso(monkeypatch, capsys):
    monkeypatch.setenv("KERNELIS_MAX_RETRIES", "abc")
    config = KernelisConfig.from_env()
    assert config.max_retries == 2
    assert "KERNELIS_MAX_RETRIES" in capsys.readouterr().err


def test_timeout_negativo_usa_minimo(monkeypatch):
    monkeypatch.setenv("KERNELIS_COMMAND_TIMEOUT", "-5")
    assert KernelisConfig.from_env().command_timeout == 1


def test_retries_negativo_usa_minimo(monkeypatch):
    monkeypatch.setenv("KERNELIS_MAX_RETRIES", "-1")
    assert KernelisConfig.from_env().max_retries == 0


def test_provider_invalido_cai_para_ollama(monkeypatch, capsys):
    monkeypatch.setenv("KERNELIS_PROVIDER", "inexistente")
    config = KernelisConfig.from_env()
    assert config.provider == "ollama"
    assert "KERNELIS_PROVIDER" in capsys.readouterr().err


def test_policy_invalida_cai_para_confirm(monkeypatch, capsys):
    monkeypatch.setenv("KERNELIS_POLICY", "qualquer")
    config = KernelisConfig.from_env()
    assert config.policy == "confirm"
    assert "KERNELIS_POLICY" in capsys.readouterr().err


def test_log_level_invalido_cai_para_info(monkeypatch, capsys):
    monkeypatch.setenv("KERNELIS_LOG_LEVEL", "BARULHO")
    config = KernelisConfig.from_env()
    assert config.log_level == "INFO"
    assert "KERNELIS_LOG_LEVEL" in capsys.readouterr().err


def test_workdir_inexistente_e_criado(monkeypatch, tmp_path):
    novo = tmp_path / "sub" / "trabalho"
    monkeypatch.setenv("KERNELIS_WORKDIR", str(novo))
    config = KernelisConfig.from_env()
    assert config.workdir == novo
    assert novo.is_dir()
