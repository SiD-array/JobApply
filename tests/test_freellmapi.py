"""Unit tests for FreeLLMAPI health check fallback and writing_allowlist."""

from __future__ import annotations

from types import SimpleNamespace

from pydantic import BaseModel

from src.llm import CooldownStore, LLMClient


class _Out(BaseModel):
    ok: bool


def _raw(content: str, routed_via: str | None = None):
    parsed = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=5, completion_tokens=3),
    )
    headers = {"X-Routed-Via": routed_via} if routed_via else {}
    return SimpleNamespace(headers=headers, parse=lambda: parsed)


def test_freellmapi_outage_falls_through_to_groq(tmp_path, monkeypatch):
    monkeypatch.setenv("FREELLMAPI_API_KEY", "k1")
    monkeypatch.setenv("GROQ_API_KEY", "k2")

    seen_urls = []

    def factory(**kwargs):
        seen_urls.append(kwargs["base_url"])
        return SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    with_raw_response=SimpleNamespace(create=lambda **_: _raw('{"ok": true}'))
                )
            )
        )

    client = LLMClient(
        cooldown_store=CooldownStore(tmp_path / "gw.db"),
        client_factory=factory,
        health_check_fn=lambda _: False,
    )
    res = client.complete([{"role": "user", "content": "hi"}], task="evaluate", json_schema=_Out)
    assert res.ok is True
    assert len(seen_urls) == 1
    assert "groq.com" in seen_urls[0]


def test_writing_allowlist_rejects_weak_model_and_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv("FREELLMAPI_API_KEY", "k1")
    monkeypatch.setenv("GROQ_API_KEY", "k2")

    seen_urls = []

    def factory(**kwargs):
        base_url = kwargs["base_url"]
        seen_urls.append(base_url)

        def create(**_):
            if "localhost:3001" in base_url:
                return _raw('{"ok": true}', routed_via="tiny-weak-model-1b")
            return _raw('{"ok": true}', routed_via="llama-3.3-70b-versatile")

        return SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))
            )
        )

    client = LLMClient(
        cooldown_store=CooldownStore(tmp_path / "gw.db"),
        client_factory=factory,
        health_check_fn=lambda _: True,
    )
    res = client.complete([{"role": "user", "content": "tailor"}], task="tailor", json_schema=_Out)
    assert res.ok is True
    assert len(seen_urls) == 2
    assert "groq.com" in seen_urls[1]
