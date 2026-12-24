"""Truth validator and deterministic ATS coverage scorer."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.knowledge.models import AtomicFact, SkillEvidence
from src.tailoring.selector import extract_jd_keywords

NUMBER_RE = re.compile(r"\d+(?:\.\d+)?%?")


@dataclass
class TailoredBullet:
    fact_id: str
    text: str


@dataclass
class ValidationReport:
    passed: bool
    violations: list[str] = field(default_factory=list)
    deterministic_ats_score: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)


def _extract_numbers(text: str) -> set[str]:
    return set(NUMBER_RE.findall(text))


def validate_tailored_bullets(
    bullets: list[TailoredBullet],
    source_facts: dict[str, AtomicFact],
    verified_skills: list[SkillEvidence],
    jd_text: str,
) -> ValidationReport:
    """Verify every tailored bullet against its source KB fact and compute deterministic ATS score."""
    violations: list[str] = []
    allowed_skill_names = {s.name.lower() for s in verified_skills if s.fact_ids}

    for b in bullets:
        src = source_facts.get(b.fact_id)
        if src is None:
            violations.append(f"Unknown fact_id '{b.fact_id}'.")
            continue

        # 1. Zero fabricated numbers
        src_nums = _extract_numbers(src.text)
        out_nums = _extract_numbers(b.text)
        extra_nums = out_nums - src_nums
        if extra_nums:
            violations.append(
                f"Fact '{b.fact_id}' introduced unverified numbers: {sorted(extra_nums)}"
            )

        # 2. Caveat preservation
        if src.caveat and src.caveat.lower() not in b.text.lower():
            violations.append(
                f"Fact '{b.fact_id}' dropped required caveat: '{src.caveat}'"
            )

    # Deterministic ATS keyword coverage
    jd_kw = extract_jd_keywords(jd_text)
    combined_out = " ".join(b.text for b in bullets)
    out_kw = extract_jd_keywords(combined_out) | allowed_skill_names
    matched = sorted(jd_kw & out_kw)
    missing = sorted(jd_kw - out_kw)
    ats_score = round((len(matched) / len(jd_kw)) * 100.0, 1) if jd_kw else 100.0

    return ValidationReport(
        passed=len(violations) == 0,
        violations=violations,
        deterministic_ats_score=ats_score,
        matched_keywords=matched,
        missing_keywords=missing,
    )
