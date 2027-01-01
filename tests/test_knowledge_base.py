"""Unit tests for the Candidate Knowledge Base (Phase 2)."""

from __future__ import annotations

import datetime as dt
import json

from src.knowledge.models import AtomicFact, ExperienceEntry, ProposedChange
from src.knowledge.seed_import import import_seed
from src.knowledge.store import KnowledgeStore
from src.knowledge.updater import build_source_profile, check_staleness


def test_seed_import_and_build_profile(tmp_path):
    kb_root = tmp_path / "kb"
    store = KnowledgeStore(kb_root)
    import_seed(store, existing_profile_path=tmp_path / "missing.json")

    assert (kb_root / "profile.yaml").exists()
    assert (kb_root / "experience" / "bsh.yaml").exists()
    assert (kb_root / "projects" / "sensorlens.yaml").exists()
    assert (kb_root / "CHANGELOG.md").exists()

    out_json = tmp_path / "source_profile.json"
    compiled = build_source_profile(store, out_json)
    assert compiled["email"] == "sid.work0403@gmail.com"
    assert len(compiled["experience"]) == 3
    assert len(compiled["projects"]) == 7
    bsh_exp = next(e for e in compiled["experience"] if "BSH" in e["company"])
    assert bsh_exp["end_date"] == "2026-10"
    assert json.loads(out_json.read_text(encoding="utf-8"))["name"] == "Siddharth Bhople"


def test_pending_change_approve_and_reject(tmp_path):
    store = KnowledgeStore(tmp_path / "kb")
    import_seed(store, existing_profile_path=tmp_path / "missing.json")

    chg = ProposedChange(
        id="chg-test1",
        target_file="projects/sensorlens.yaml",
        action="add_fact",
        fact=AtomicFact(id="proj-sl-3", text="Added PCHIP monotonicity repair.", status="pending"),
        reason="Test addition",
    )
    store.queue_change(chg)
    assert store.resolve_change("chg-test1", "approve") is True

    projects = store.load_all_projects()
    fact_ids = [f.id for f in projects["sensorlens"].facts]
    assert "proj-sl-3" in fact_ids
    assert "Approved proj-sl-3" in store.changelog_path.read_text(encoding="utf-8")


def test_staleness_check_flags_past_current_role(tmp_path):
    store = KnowledgeStore(tmp_path / "kb")
    store.ensure_initialized()
    store.save_experience(
        "old",
        ExperienceEntry(
            org="OldCo",
            role="Intern",
            location="NY",
            start="2025-05",
            end="2025-08",
            is_current=True,
            facts=[],
        ),
    )
    warnings = check_staleness(store, today=dt.date(2026, 12, 10))
    assert len(warnings) == 1
    assert "is_current=True" in warnings[0]
