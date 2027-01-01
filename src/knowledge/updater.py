"""Update channels, staleness checks, and source_profile.json builder for the KB."""

from __future__ import annotations

import datetime as dt
import json
import uuid
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from src.knowledge.models import AtomicFact, ProposedChange
from src.knowledge.store import KnowledgeStore


class ExtractedFact(BaseModel):
    target_file: str
    text: str
    skills: list[str] = []
    tracks: list[str] = ["aiml", "swe"]


def propose_add_text(store: KnowledgeStore, free_text: str, llm_client: Any = None) -> ProposedChange:
    """Turn free text into a pending ProposedChange without writing directly to verified KB."""
    if llm_client is None:
        from src.llm import LLMClient

        llm_client = LLMClient()

    prompt = (
        "Convert this candidate update into a single atomic resume fact JSON with keys: "
        "target_file (e.g. 'experience/bsh.yaml' or 'projects/sensorlens.yaml'), text, skills (list), tracks (list of aiml/swe/ds).\n"
        f"Update: {free_text}"
    )
    extracted = llm_client.complete(
        [{"role": "user", "content": prompt}],
        task="project_bullets",
        json_schema=ExtractedFact,
    )
    change_id = f"chg-{uuid.uuid4().hex[:8]}"
    change = ProposedChange(
        id=change_id,
        target_file=extracted.target_file,
        action="add_fact",
        fact=AtomicFact(
            id=f"fact-{uuid.uuid4().hex[:8]}",
            text=extracted.text,
            skills=extracted.skills,
            tracks=extracted.tracks,  # type: ignore[arg-type]
            status="pending",
            source="user",
            verified_on=dt.date.today().isoformat(),
        ),
        reason=f"Added via kb add: {free_text[:80]}",
    )
    store.queue_change(change)
    return change


def check_staleness(store: KnowledgeStore, today: dt.date | None = None) -> list[str]:
    """Flag roles with past end dates still marked current, or facts older than 180 days."""
    today = today or dt.date.today()
    warnings: list[str] = []

    for slug, exp in store.load_all_experiences().items():
        if exp.is_current and exp.end and exp.end.lower() != "present":
            try:
                end_dt = dt.date.fromisoformat(f"{exp.end}-01") if len(exp.end) == 7 else dt.date.fromisoformat(exp.end)
                if end_dt < today:
                    warnings.append(f"Experience '{slug}' ({exp.org}) has past end date {exp.end} but is_current=True.")
            except ValueError:
                pass
        for fact in exp.facts:
            try:
                v_dt = dt.date.fromisoformat(fact.verified_on)
                if (today - v_dt).days > 180:
                    warnings.append(f"Fact '{fact.id}' in '{slug}' not re-verified in >180 days ({fact.verified_on}).")
            except ValueError:
                pass

    return warnings


def build_source_profile(store: KnowledgeStore, output_path: str | Path = "source_profile.json") -> dict[str, Any]:
    """Compile verified KB facts into source_profile.json for downstream PDF/pipeline compatibility."""
    profile = store.load_profile()
    identity = profile.get("identity", {})
    experiences = store.load_all_experiences()
    projects = store.load_all_projects()
    skills = store.load_skills()

    exp_list = []
    for exp in experiences.values():
        verified_bullets = [f.text for f in exp.facts if f.status == "verified"]
        exp_list.append(
            {
                "company": exp.org,
                "role": exp.role,
                "title": exp.role,
                "location": exp.location,
                "start_date": exp.start,
                "end_date": "Present" if exp.is_current else exp.end,
                "bullet_points": verified_bullets,
            }
        )

    proj_list = []
    for proj in projects.values():
        verified_bullets = [f.text for f in proj.facts if f.status == "verified"]
        proj_list.append(
            {
                "name": proj.name,
                "technologies": proj.tech,
                "tech_stack": ", ".join(proj.tech),
                "date": proj.date or "",
                "url": proj.live_url or proj.repo or "",
                "bullet_points": verified_bullets,
            }
        )

    edu_list = []
    for edu in profile.get("education", []):
        edu_list.append(
            {
                **edu,
                "start_date": edu.get("start_date") or edu.get("start", ""),
                "graduation_year": edu.get("graduation_year") or edu.get("end", ""),
            }
        )

    personal_info = {
        "name": identity.get("name", ""),
        "location": identity.get("location", ""),
        "email": identity.get("resume_email", ""),
        "phone": identity.get("phone", ""),
        "linkedin": identity.get("linkedin", ""),
        "github": identity.get("github", ""),
        "portfolio": identity.get("portfolio", ""),
    }

    compiled = {
        "personal_info": personal_info,
        **personal_info,
        "education": edu_list,
        "experience": exp_list,
        "projects": proj_list,
        "core_skills": [s.name for s in skills if s.fact_ids],
    }

    out = Path(output_path)
    out.write_text(json.dumps(compiled, indent=2), encoding="utf-8")
    return compiled
