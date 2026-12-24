"""Candidate Knowledge Base store with local git versioning and changelog."""

from __future__ import annotations

import datetime as dt
import subprocess
from pathlib import Path
from typing import Any

import yaml

from src.knowledge.models import (
    AtomicFact,
    ExperienceEntry,
    ProjectEntry,
    ProposedChange,
    SkillEvidence,
)


class KnowledgeStore:
    """Manages YAML files in knowledge/private/ (or a custom root) with local git history."""

    def __init__(self, root: str | Path = "knowledge/private") -> None:
        self.root = Path(root)
        self.exp_dir = self.root / "experience"
        self.proj_dir = self.root / "projects"
        self.changelog_path = self.root / "CHANGELOG.md"
        self.pending_path = self.root / "pending_changes.yaml"

    def ensure_initialized(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.exp_dir.mkdir(parents=True, exist_ok=True)
        self.proj_dir.mkdir(parents=True, exist_ok=True)
        if not self.changelog_path.exists():
            self.changelog_path.write_text("# Knowledge Base Changelog\n\n", encoding="utf-8")
        if not (self.root / ".git").exists():
            subprocess.run(["git", "init"], cwd=self.root, capture_output=True, check=False)

    def _write_yaml(self, path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")

    def _read_yaml(self, path: Path, default: Any = None) -> Any:
        if not path.exists():
            return default
        return yaml.safe_load(path.read_text(encoding="utf-8")) or default

    def append_changelog(self, summary: str) -> None:
        ts = dt.date.today().isoformat()
        with self.changelog_path.open("a", encoding="utf-8") as f:
            f.write(f"- **{ts}**: {summary}\n")

    def commit_local(self, message: str) -> None:
        if not (self.root / ".git").exists():
            return
        subprocess.run(["git", "add", "."], cwd=self.root, capture_output=True, check=False)
        subprocess.run(
            ["git", "commit", "-m", message],
            cwd=self.root,
            capture_output=True,
            check=False,
        )

    def save_profile(self, profile: dict[str, Any]) -> None:
        self._write_yaml(self.root / "profile.yaml", profile)

    def load_profile(self) -> dict[str, Any]:
        return self._read_yaml(self.root / "profile.yaml", {})

    def save_rules(self, rules: dict[str, Any]) -> None:
        self._write_yaml(self.root / "rules.yaml", rules)

    def load_rules(self) -> dict[str, Any]:
        return self._read_yaml(self.root / "rules.yaml", {})

    def save_skills(self, skills: list[SkillEvidence]) -> None:
        self._write_yaml(self.root / "skills.yaml", [s.model_dump() for s in skills])

    def load_skills(self) -> list[SkillEvidence]:
        raw = self._read_yaml(self.root / "skills.yaml", [])
        return [SkillEvidence(**item) for item in raw]

    def save_experience(self, slug: str, entry: ExperienceEntry) -> None:
        self._write_yaml(self.exp_dir / f"{slug}.yaml", entry.model_dump())

    def load_all_experiences(self) -> dict[str, ExperienceEntry]:
        out: dict[str, ExperienceEntry] = {}
        if not self.exp_dir.exists():
            return out
        for p in sorted(self.exp_dir.glob("*.yaml")):
            out[p.stem] = ExperienceEntry(**self._read_yaml(p, {}))
        return out

    def save_project(self, entry: ProjectEntry) -> None:
        self._write_yaml(self.proj_dir / f"{entry.slug}.yaml", entry.model_dump())

    def load_all_projects(self) -> dict[str, ProjectEntry]:
        out: dict[str, ProjectEntry] = {}
        if not self.proj_dir.exists():
            return out
        for p in sorted(self.proj_dir.glob("*.yaml")):
            out[p.stem] = ProjectEntry(**self._read_yaml(p, {}))
        return out

    def load_pending_changes(self) -> list[ProposedChange]:
        raw = self._read_yaml(self.pending_path, [])
        return [ProposedChange(**item) for item in raw]

    def save_pending_changes(self, changes: list[ProposedChange]) -> None:
        self._write_yaml(self.pending_path, [c.model_dump() for c in changes])

    def queue_change(self, change: ProposedChange) -> None:
        changes = self.load_pending_changes()
        changes.append(change)
        self.save_pending_changes(changes)

    def resolve_change(self, change_id: str, decision: str, edited_text: str | None = None) -> bool:
        changes = self.load_pending_changes()
        target = next((c for c in changes if c.id == change_id), None)
        if not target:
            return False
        if decision == "reject":
            target.status = "rejected"
            self.save_pending_changes(changes)
            return True

        if decision == "approve" and target.fact is not None:
            if edited_text:
                target.fact.text = edited_text
            target.fact.status = "verified"
            target.fact.verified_on = dt.date.today().isoformat()
            if target.action == "add_skill" or target.target_file == "skills.yaml":
                self._apply_skill(target.fact)
            else:
                self._apply_fact(target.target_file, target.fact)
            target.status = "approved"
            self.save_pending_changes(changes)
            self.append_changelog(f"Approved {target.fact.id} in {target.target_file}")
            self.commit_local(f"kb: approve {target.fact.id}")
            return True
        return False

    def _apply_skill(self, fact: AtomicFact) -> None:
        skills = self.load_skills()
        existing_names = {s.name for s in skills}
        for skill_name in fact.skills:
            if skill_name not in existing_names:
                skills.append(
                    SkillEvidence(
                        name=skill_name,
                        category="Cloud/Tools",
                        fact_ids=[fact.id],
                    )
                )
        self.save_skills(skills)

    def _apply_fact(self, target_file: str, fact: AtomicFact) -> None:
        path = self.root / target_file
        data = self._read_yaml(path, {})
        facts = data.get("facts", [])
        replaced = False
        for idx, existing in enumerate(facts):
            if existing.get("id") == fact.id:
                facts[idx] = fact.model_dump()
                replaced = True
                break
        if not replaced:
            facts.append(fact.model_dump())
        data["facts"] = facts
        self._write_yaml(path, data)
