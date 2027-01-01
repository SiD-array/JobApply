"""Phase 3 truthful tailoring pipeline with validation retry and 1-page fit loop."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel

from src.knowledge.models import AtomicFact, TrackType
from src.knowledge.store import KnowledgeStore
from src.tailoring.selector import select_facts_for_jd
from src.tailoring.truth_validator import (
    TailoredBullet,
    ValidationReport,
    validate_tailored_bullets,
)


class BulletItemSchema(BaseModel):
    fact_id: str
    text: str


class TailoredBulletsResponse(BaseModel):
    bullets: list[BulletItemSchema]


@dataclass
class TailoringResult:
    bullets: list[TailoredBullet]
    validation: ValidationReport
    pages: int


def run_truthful_tailoring(
    store: KnowledgeStore,
    jd_text: str,
    *,
    track: TrackType = "aiml",
    llm_client: Any = None,
    measure_pages_fn: Callable[[list[TailoredBullet]], int] | None = None,
) -> TailoringResult:
    """Select verified KB facts, rephrase via LLM, validate truth, and fit to 1 page."""
    if llm_client is None:
        from src.llm import LLMClient

        llm_client = LLMClient()

    ranked = select_facts_for_jd(store, jd_text, track=track)
    source_facts: dict[str, AtomicFact] = {r.fact.id: r.fact for r in ranked}
    skills = store.load_skills()

    facts_prompt = "\n".join(f"- [{r.fact.id}] {r.fact.text}" for r in ranked)
    base_prompt = (
        "Rephrase the following verified candidate facts to match the job description. "
        "CRITICAL: Keep every number, metric, and caveat exact. Do NOT invent any new numbers or tools. "
        "Return JSON: {\"bullets\": [{\"fact_id\": \"...\", \"text\": \"...\"}]}.\n\n"
        f"Job Description:\n{jd_text}\n\nVerified Facts:\n{facts_prompt}"
    )

    messages: list[dict[str, Any]] = [{"role": "user", "content": base_prompt}]
    tailored_bullets: list[TailoredBullet] = []
    report = ValidationReport(passed=False)

    for attempt in range(1, 4):
        resp = llm_client.complete(
            messages,
            task="tailor",
            json_schema=TailoredBulletsResponse,
        )
        tailored_bullets = [TailoredBullet(fact_id=b.fact_id, text=b.text) for b in resp.bullets]
        report = validate_tailored_bullets(tailored_bullets, source_facts, skills, jd_text)
        if report.passed:
            break
        if attempt < 3:
            messages.append(
                {
                    "role": "user",
                    "content": f"Truth validation failed: {report.violations}. Fix and return valid JSON.",
                }
            )

    if not report.passed:
        raise ValueError(f"Truth validation failed after retries: {report.violations}")

    # 1-page fit loop: drop lowest-ranked bullet until pages <= 1
    score_order = {r.fact.id: r.score for r in ranked}
    measure = measure_pages_fn or (lambda bs: 1 if len(bs) <= 15 else 2)
    pages = measure(tailored_bullets)
    while pages > 1 and len(tailored_bullets) > 1:
        lowest_idx = min(
            range(len(tailored_bullets)),
            key=lambda i: score_order.get(tailored_bullets[i].fact_id, 0.0),
        )
        tailored_bullets.pop(lowest_idx)
        pages = measure(tailored_bullets)

    report = validate_tailored_bullets(tailored_bullets, source_facts, skills, jd_text)
    return TailoringResult(bullets=tailored_bullets, validation=report, pages=pages)
