import os

import pytest

from kernelis.llm.base import LLMProviderError
from kernelis.llm.providers import OpenAICompatibleProvider


@pytest.fixture(autouse=True)
def _sem_proxy(monkeypatch):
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
    assert not any(key in os.environ for key in ("HTTP_PROXY", "http_proxy"))


def test_provedor_indisponivel_erro_limpo():
    provider = OpenAICompatibleProvider(
        base_url="http://127.0.0.1:9/v1",
        api_key="x",
        model="mock",
        timeout=3.0,
    )
    with pytest.raises(LLMProviderError, match="Não foi possível falar com o provedor"):
        provider.complete("sistema", "usuário")


def test_provedor_resposta_invalida_erro_limpo(monkeypatch):
    import httpx

    def fake_post(*args, **kwargs):
        request = httpx.Request("POST", "http://127.0.0.1:9/v1/chat/completions")
        return httpx.Response(200, json={"sem": "choices"}, request=request)

    monkeypatch.setattr(httpx, "post", fake_post)
    provider = OpenAICompatibleProvider(
        base_url="http://127.0.0.1:9/v1",
        api_key="x",
        model="mock",
        timeout=3.0,
    )
    with pytest.raises(LLMProviderError, match="formato inesperado"):
        provider.complete("sistema", "usuário")
