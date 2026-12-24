"""Select-then-phrase fact selector for truthful resume tailoring."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.knowledge.models import AtomicFact, TrackType
from src.knowledge.store import KnowledgeStore

WORD_RE = re.compile(r"[a-zA-Z0-9+#.-]{2,}")


@dataclass
class RankedFact:
    fact: AtomicFact
    section: str  # "experience:<org>" or "project:<slug>"
    score: float


def extract_jd_keywords(jd_text: str) -> set[str]:
    """Extract normalized tokens from a job description."""
    stop = {"and", "the", "for", "with", "you", "will", "our", "are", "that", "this", "from", "have"}
    tokens = {t.lower().strip(".,;:()") for t in WORD_RE.findall(jd_text)}
    return {t for t in tokens if len(t) >= 2 and t not in stop}


def score_fact(fact: AtomicFact, jd_keywords: set[str], track: TrackType) -> float:
    """Score a verified KB fact against JD keywords and target track."""
    fact_tokens = extract_jd_keywords(fact.text + " " + " ".join(fact.skills))
    overlap = len(fact_tokens & jd_keywords)
    track_bonus = 2.0 if track in fact.tracks else 0.0
    return float(overlap) + track_bonus


def select_facts_for_jd(
    store: KnowledgeStore,
    jd_text: str,
    track: TrackType = "aiml",
    max_experience_bullets: int = 4,
    max_project_bullets: int = 3,
) -> list[RankedFact]:
    """Select top verified KB facts for the given JD and track within the 1-page budget."""
    jd_kw = extract_jd_keywords(jd_text)

    exp_ranked: list[RankedFact] = []
    for slug, exp in store.load_all_experiences().items():
        for fact in exp.facts:
            if fact.status == "verified":
                exp_ranked.append(
                    RankedFact(fact=fact, section=f"experience:{slug}", score=score_fact(fact, jd_kw, track))
                )
    exp_ranked.sort(key=lambda r: r.score, reverse=True)

    proj_ranked: list[RankedFact] = []
    for slug, proj in store.load_all_projects().items():
        for fact in proj.facts:
            if fact.status == "verified":
                proj_ranked.append(
                    RankedFact(fact=fact, section=f"project:{slug}", score=score_fact(fact, jd_kw, track))
                )
    proj_ranked.sort(key=lambda r: r.score, reverse=True)

    return exp_ranked[:max_experience_bullets] + proj_ranked[:max_project_bullets]
