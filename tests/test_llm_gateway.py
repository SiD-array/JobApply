"""Unit tests for the unified LLM gateway (mocked transport, no network)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
from openai import APIStatusError
from pydantic import BaseModel

from src.llm import CooldownStore, LLMClient


class EvalOutput(BaseModel):
    score: int
    verdict: str


def _make_raw_response(content: str, routed_via: str | None = None):
    parsed = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
    )
    headers = {"X-Routed-Via": routed_via} if routed_via else {}
    return SimpleNamespace(headers=headers, parse=lambda: parsed)


def test_pii_redaction_before_transport(tmp_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    captured_messages = []

    def fake_create(**kwargs):
        captured_messages.append(kwargs["messages"])
        return _make_raw_response('{"score": 90, "verdict": "strong"}')

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=fake_create))
        )
    )
    store = CooldownStore(tmp_path / "gw.db")
    client = LLMClient(cooldown_store=store, client_factory=lambda **_: fake_client)

    res = client.complete(
        [{"role": "user", "content": "Contact sid.work0403@gmail.com or +1-585-555-1234"}],
        task="evaluate",
        json_schema=EvalOutput,
    )
    assert res.score == 90
    sent = captured_messages[0][0]["content"]
    assert "sid.work0403@gmail.com" not in sent
    assert "585-555-1234" not in sent
    assert "[REDACTED_EMAIL]" in sent
    assert "[REDACTED_PHONE]" in sent


def test_provider_fallback_and_429_cooldown(tmp_path, monkeypatch):
    monkeypatch.setenv("FREELLMAPI_API_KEY", "k1")
    monkeypatch.setenv("GROQ_API_KEY", "k2")

    calls = []

    def factory(**kwargs):
        base_url = kwargs["base_url"]

        def fake_create(**c_kwargs):
            calls.append(base_url)
            if "localhost:3001" in base_url:
                req = httpx.Request("POST", base_url)
                resp = httpx.Response(429, headers={"Retry-After": "120"}, request=req)
                raise APIStatusError("rate limited", response=resp, body=None)
            return _make_raw_response('{"score": 85, "verdict": "good"}', routed_via="llama-3.3-70b")

        return SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=fake_create))
            )
        )

    store = CooldownStore(tmp_path / "gw.db")
    client = LLMClient(
        cooldown_store=store,
        client_factory=factory,
        health_check_fn=lambda _: True,
    )

    res = client.complete([{"role": "user", "content": "hi"}], task="evaluate", json_schema=EvalOutput)
    assert res.score == 85
    assert len(calls) == 2
    assert store.is_cooling_down("freellmapi")
    assert not store.is_cooling_down("groq")


def test_pydantic_validation_retry_and_repair(tmp_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    responses = iter(
        [
            _make_raw_response("not json at all"),
            _make_raw_response('{"score": 77, "verdict": "ok"}'),
        ]
    )

    def fake_create(**kwargs):
        return next(responses)

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=fake_create))
        )
    )
    store = CooldownStore(tmp_path / "gw.db")
    client = LLMClient(cooldown_store=store, client_factory=lambda **_: fake_client)

    res = client.complete([{"role": "user", "content": "eval"}], task="evaluate", json_schema=EvalOutput)
    assert res.score == 77
    assert res.verdict == "ok"
