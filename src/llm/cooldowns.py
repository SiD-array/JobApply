"""SQLite-backed shared cooldown/circuit-breaker and LLM call log store."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

DEFAULT_DB_PATH = Path("data/llm_gateway.db")


class CooldownStore:
    """Tracks per-provider cooldowns (with exponential backoff) and call logs in SQLite."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS provider_cooldowns (
                    provider TEXT PRIMARY KEY,
                    until_ts REAL NOT NULL,
                    consecutive_failures INTEGER NOT NULL DEFAULT 0,
                    last_error_class TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_call_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    task TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model_requested TEXT NOT NULL,
                    model_served TEXT,
                    latency_ms INTEGER NOT NULL,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    success INTEGER NOT NULL,
                    error TEXT
                )
                """
            )

    def is_cooling_down(self, provider: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        with self._connect() as conn:
            row = conn.execute(
                "SELECT until_ts FROM provider_cooldowns WHERE provider = ?",
                (provider,),
            ).fetchone()
        return bool(row and row[0] > now)

    def record_success(self, provider: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM provider_cooldowns WHERE provider = ?",
                (provider,),
            )

    def record_failure(
        self,
        provider: str,
        error_class: str,
        retry_after_seconds: float | None = None,
        now: float | None = None,
    ) -> float:
        now = time.time() if now is None else now
        with self._connect() as conn:
            row = conn.execute(
                "SELECT consecutive_failures FROM provider_cooldowns WHERE provider = ?",
                (provider,),
            ).fetchone()
            failures = (row[0] if row else 0) + 1
            if retry_after_seconds is not None and retry_after_seconds > 0:
                delay = float(retry_after_seconds)
            else:
                base = 60.0 if error_class == "rate_limit" else 30.0
                delay = min(base * (2 ** (failures - 1)), 3600.0)
            until_ts = now + delay
            conn.execute(
                """
                INSERT INTO provider_cooldowns (provider, until_ts, consecutive_failures, last_error_class)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(provider) DO UPDATE SET
                    until_ts = excluded.until_ts,
                    consecutive_failures = excluded.consecutive_failures,
                    last_error_class = excluded.last_error_class
                """,
                (provider, until_ts, failures, error_class),
            )
            return until_ts

    def log_call(
        self,
        *,
        task: str,
        provider: str,
        model_requested: str,
        model_served: str | None,
        latency_ms: int,
        prompt_tokens: int | None,
        completion_tokens: int | None,
        success: bool,
        error: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO llm_call_logs (
                    ts, task, provider, model_requested, model_served,
                    latency_ms, prompt_tokens, completion_tokens, success, error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    time.time(),
                    task,
                    provider,
                    model_requested,
                    model_served,
                    latency_ms,
                    prompt_tokens,
                    completion_tokens,
                    1 if success else 0,
                    error,
                ),
            )
