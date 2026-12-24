"""Unified OpenAI-compatible LLM gateway for JobApply."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

import yaml
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from pydantic import BaseModel, ValidationError

from src.llm.cooldowns import CooldownStore
from src.llm.redact import redact_messages

T = TypeVar("T", bound=BaseModel)

DEFAULT_CONFIG_PATH = Path("config/llm.yaml")


class LLMGatewayError(RuntimeError):
    """Raised when all configured providers fail for a task."""


def _extract_retry_after(err: APIStatusError) -> float | None:
    response = getattr(err, "response", None)
    if response is None:
        return None
    header = response.headers.get("retry-after") or response.headers.get("Retry-After")
    if not header:
        return None
    try:
        return float(header)
    except ValueError:
        return None


class LLMClient:
    """Single gateway for all LLM completions with PII redaction, fallback, and Pydantic validation."""

    def __init__(
        self,
        config_path: str | Path = DEFAULT_CONFIG_PATH,
        cooldown_store: CooldownStore | None = None,
        client_factory: Callable[..., Any] | None = None,
        health_check_fn: Callable[[str], bool] | None = None,
    ) -> None:
        self.config_path = Path(config_path)
        self.config = yaml.safe_load(self.config_path.read_text(encoding="utf-8"))
        self.cooldowns = cooldown_store or CooldownStore()
        self._client_factory = client_factory or (
            lambda **kwargs: OpenAI(**kwargs)
        )
        self._health_check_fn = health_check_fn or self._default_health_check
        self._freellmapi_healthy: bool | None = None

    @staticmethod
    def _default_health_check(base_url: str) -> bool:
        import httpx

        try:
            resp = httpx.get(f"{base_url.rstrip('/')}/models", timeout=2.0)
            return resp.status_code < 500
        except Exception:  # noqa: BLE001
            return False

    def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        task: str,
        json_schema: type[T] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        extra_pii: list[str] | None = None,
    ) -> str | T:
        """Execute a chat completion across the task's provider chain."""
        task_cfg = self.config.get("tasks", {}).get(task)
        if not task_cfg:
            raise ValueError(f"Unknown LLM task: {task}")

        safe_messages = redact_messages(messages, extra_literals=extra_pii)
        providers_cfg = self.config.get("providers", {})
        errors: list[str] = []

        for step in task_cfg.get("chain", []):
            provider_name = step["provider"]
            model = step["model"]
            p_cfg = providers_cfg.get(provider_name, {})

            if provider_name == "freellmapi":
                if self._freellmapi_healthy is None:
                    base_url = os.getenv("FREELLMAPI_BASE_URL", p_cfg.get("base_url", ""))
                    self._freellmapi_healthy = self._health_check_fn(base_url)
                if not self._freellmapi_healthy:
                    errors.append("freellmapi: health check failed")
                    continue

            if self.cooldowns.is_cooling_down(provider_name):
                continue

            api_key = os.getenv(p_cfg.get("api_key_env", ""), p_cfg.get("default_api_key", ""))
            if not api_key and provider_name != "ollama":
                continue

            base_url = (
                os.getenv("FREELLMAPI_BASE_URL", p_cfg["base_url"])
                if provider_name == "freellmapi"
                else p_cfg["base_url"]
            )
            client = self._client_factory(
                base_url=base_url,
                api_key=api_key or "ollama",
                timeout=p_cfg.get("timeout", 45),
                max_retries=p_cfg.get("max_retries", 1),
            )

            try:
                result = self._call_with_validation(
                    client=client,
                    messages=safe_messages,
                    task=task,
                    provider_name=provider_name,
                    model=model,
                    json_schema=json_schema,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    writing_allowlist=task_cfg.get("writing_allowlist"),
                )
                self.cooldowns.record_success(provider_name)
                return result
            except APIStatusError as exc:
                err_cls = "rate_limit" if exc.status_code == 429 else f"http_{exc.status_code}"
                self.cooldowns.record_failure(
                    provider_name, err_cls, retry_after_seconds=_extract_retry_after(exc)
                )
                errors.append(f"{provider_name}: {exc.status_code}")
            except (APITimeoutError, APIConnectionError) as exc:
                self.cooldowns.record_failure(provider_name, "network")
                errors.append(f"{provider_name}: {type(exc).__name__}")
            except Exception as exc:  # noqa: BLE001
                self.cooldowns.record_failure(provider_name, "validation_or_runtime")
                errors.append(f"{provider_name}: {exc}")

        raise LLMGatewayError(f"All providers failed for task '{task}': {'; '.join(errors)}")

    def _call_with_validation(
        self,
        *,
        client: Any,
        messages: list[dict[str, Any]],
        task: str,
        provider_name: str,
        model: str,
        json_schema: type[T] | None,
        temperature: float,
        max_tokens: int,
        writing_allowlist: list[str] | None = None,
    ) -> str | T:
        attempt_messages = list(messages)
        max_attempts = 3 if json_schema is not None else 1

        for attempt in range(1, max_attempts + 1):
            t0 = time.perf_counter()
            kwargs: dict[str, Any] = {
                "model": model,
                "messages": attempt_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if json_schema is not None:
                kwargs["response_format"] = {"type": "json_object"}

            raw_resp = client.chat.completions.with_raw_response.create(**kwargs)
            latency_ms = int((time.perf_counter() - t0) * 1000)
            served_model = raw_resp.headers.get("X-Routed-Via") or model
            if (
                provider_name == "freellmapi"
                and writing_allowlist
                and served_model not in writing_allowlist
            ):
                raise RuntimeError(
                    f"Served model '{served_model}' not in writing_allowlist"
                )
            parsed_resp = raw_resp.parse()
            content = parsed_resp.choices[0].message.content or ""
            usage = getattr(parsed_resp, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", None)
            completion_tokens = getattr(usage, "completion_tokens", None)

            if json_schema is None:
                self.cooldowns.log_call(
                    task=task,
                    provider=provider_name,
                    model_requested=model,
                    model_served=served_model,
                    latency_ms=latency_ms,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    success=True,
                )
                return content

            try:
                validated = json_schema.model_validate_json(content)
                self.cooldowns.log_call(
                    task=task,
                    provider=provider_name,
                    model_requested=model,
                    model_served=served_model,
                    latency_ms=latency_ms,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    success=True,
                )
                return validated
            except (ValidationError, json.JSONDecodeError) as val_err:
                self.cooldowns.log_call(
                    task=task,
                    provider=provider_name,
                    model_requested=model,
                    model_served=served_model,
                    latency_ms=latency_ms,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    success=False,
                    error=str(val_err)[:300],
                )
                if attempt == max_attempts:
                    raise
                attempt_messages.append({"role": "assistant", "content": content})
                attempt_messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Your previous JSON failed schema validation: {val_err}. "
                            "Return ONLY valid JSON matching the required schema."
                        ),
                    }
                )

        raise LLMGatewayError("Unreachable validation loop exit")
