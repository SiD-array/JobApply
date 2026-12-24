"""Pydantic models for the Candidate Knowledge Base (KB)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FactStatus = Literal["verified", "pending", "retired"]
TrackType = Literal["aiml", "swe", "ds"]


class Metric(BaseModel):
    value: str
    unit: str = ""
    context: str = ""


class AtomicFact(BaseModel):
    id: str
    text: str
    metrics: list[Metric] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    tracks: list[TrackType] = Field(default_factory=lambda: ["aiml", "swe"])
    status: FactStatus = "verified"
    source: str = "user"
    verified_on: str = "2026-12-10"
    supersedes: str | None = None
    caveat: str | None = None


class ExperienceEntry(BaseModel):
    org: str
    role: str
    location: str
    start: str
    end: str
    is_current: bool = False
    summary: str = ""
    facts: list[AtomicFact] = Field(default_factory=list)


class ProjectEntry(BaseModel):
    slug: str
    name: str
    status: str = "shipped"
    tech: list[str] = Field(default_factory=list)
    live_url: str | None = None
    repo: str | None = None
    date: str | None = None
    facts: list[AtomicFact] = Field(default_factory=list)


class SkillEvidence(BaseModel):
    name: str
    category: str
    fact_ids: list[str] = Field(default_factory=list)


class ProposedChange(BaseModel):
    id: str
    target_file: str
    action: Literal["add_fact", "update_fact", "retire_fact", "add_skill"]
    fact: AtomicFact | None = None
    reason: str = ""
    status: Literal["pending", "approved", "rejected"] = "pending"
