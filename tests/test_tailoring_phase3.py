"""Golden tests for Phase 3 truthful tailoring pipeline."""

from __future__ import annotations

import pytest

from src.knowledge.seed_import import import_seed
from src.knowledge.store import KnowledgeStore
from src.tailoring import run_truthful_tailoring, select_facts_for_jd
from src.tailoring.pipeline import BulletItemSchema, TailoredBulletsResponse


class _MockLLM:
    def __init__(self, store: KnowledgeStore, inject_bad_first: bool = False):
        self.store = store
        self.inject_bad_first = inject_bad_first
        self.calls = 0

    def complete(self, messages, *, task, json_schema=None, **kwargs):
        import re

        self.calls += 1
        prompt_text = messages[0]["content"]
        items = [
            BulletItemSchema(fact_id=fid, text=txt)
            for fid, txt in re.findall(r"^- \[([^\]]+)\] (.+)$", prompt_text, re.MULTILINE)
        ]
        if self.inject_bad_first and self.calls == 1 and items:
            items[0] = BulletItemSchema(
                fact_id=items[0].fact_id,
                text=items[0].text + " Improved latency by 999%.",
            )
        return TailoredBulletsResponse(bullets=items)


@pytest.mark.parametrize(
    "track,jd",
    [
        ("aiml", "Seeking Applied AI/ML Engineer with PyTorch, Python, and edge CV experience."),
        ("swe", "Seeking Software Engineer with FastAPI, React, TypeScript, and Python."),
        ("ds", "Seeking Data Scientist with Python, NumPy, SciPy, and Pandas."),
    ],
)
def test_golden_three_tracks(tmp_path, track, jd):
    store = KnowledgeStore(tmp_path / "kb")
    import_seed(store, existing_profile_path=tmp_path / "missing.json")

    res = run_truthful_tailoring(store, jd, track=track, llm_client=_MockLLM(store))
    assert res.validation.passed is True
    assert res.validation.violations == []
    assert res.pages == 1
    assert len(res.bullets) >= 1
    assert res.validation.deterministic_ats_score > 0


def test_truth_validator_rejects_fabricated_number_and_retries(tmp_path):
    store = KnowledgeStore(tmp_path / "kb")
    import_seed(store, existing_profile_path=tmp_path / "missing.json")

    llm = _MockLLM(store, inject_bad_first=True)
    res = run_truthful_tailoring(store, "Python PyTorch", track="aiml", llm_client=llm)
    assert llm.calls == 2
    assert res.validation.passed is True


def test_one_page_fit_loop_drops_lowest_ranked_bullet(tmp_path):
    store = KnowledgeStore(tmp_path / "kb")
    import_seed(store, existing_profile_path=tmp_path / "missing.json")

    res = run_truthful_tailoring(
        store,
        "Python PyTorch FastAPI",
        track="aiml",
        llm_client=_MockLLM(store),
        measure_pages_fn=lambda bs: 2 if len(bs) > 3 else 1,
    )
    assert res.pages == 1
    assert len(res.bullets) == 3
