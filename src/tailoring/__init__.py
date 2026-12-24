"""Truthful resume and cover letter tailoring package (Phase 3)."""

from src.tailoring.pipeline import TailoringResult, run_truthful_tailoring
from src.tailoring.selector import RankedFact, select_facts_for_jd
from src.tailoring.truth_validator import (
    TailoredBullet,
    ValidationReport,
    validate_tailored_bullets,
)

__all__ = [
    "RankedFact",
    "TailoredBullet",
    "TailoringResult",
    "ValidationReport",
    "run_truthful_tailoring",
    "select_facts_for_jd",
    "validate_tailored_bullets",
]
