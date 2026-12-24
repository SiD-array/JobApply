"""Seed importer for Siddharth Bhople's Candidate Knowledge Base."""

from __future__ import annotations

from pathlib import Path

from src.knowledge.models import (
    AtomicFact,
    ExperienceEntry,
    Metric,
    ProjectEntry,
    ProposedChange,
    SkillEvidence,
)
from src.knowledge.store import KnowledgeStore


def import_seed(store: KnowledgeStore, existing_profile_path: str | Path = "source_profile.json") -> None:
    """Populate knowledge/private/ with verified seed facts and pending confirmation items."""
    store.ensure_initialized()

    phone = ""
    p_path = Path(existing_profile_path)
    if p_path.exists():
        import json

        try:
            phone = json.loads(p_path.read_text(encoding="utf-8")).get("phone", "")
        except Exception:  # noqa: BLE001
            phone = ""

    store.save_profile(
        {
            "identity": {
                "name": "Siddharth Bhople",
                "location": "Rochester, NY, USA",
                "resume_email": "sid.work0403@gmail.com",
                "profile_email": "sidb9451@gmail.com",
                "phone": phone,
                "linkedin": "linkedin.com/in/siddharth-bhople/",
                "github": "github.com/SiD-array",
                "portfolio": "sid-array.github.io/portfolio/",
            },
            "targets": {
                "role_type": "full-time new-grad (post-May 2027)",
                "tracks": ["aiml", "swe", "ds"],
                "locations": ["United States", "European Union", "Switzerland"],
            },
            "education": [
                {
                    "institution": "Rochester Institute of Technology",
                    "location": "Rochester, NY",
                    "degree": "MS Computer Science",
                    "start": "2024-08",
                    "end": "2027-05",
                    "gpa": "3.82",
                },
                {
                    "institution": "IPS Academy (Institute of Engineering and Science)",
                    "location": "Indore, India",
                    "degree": "BTech Computer Science (& IT)",
                    "start": "2020-12",
                    "end": "2024-06",
                },
            ],
        }
    )

    store.save_rules(
        {
            "max_pages": 1,
            "style": "Jake's Resume LaTeX (single column, Computer Modern)",
            "tracks": ["aiml", "swe"],
            "use_resume_email": "sid.work0403@gmail.com",
            "never_present_for_ended_roles": True,
        }
    )

    bsh = ExperienceEntry(
        org="BSH Hausgeräte GmbH (Bosch Group)",
        role="AI/ML Engineering Intern, Pre-Development (DAAD RISE Professional Scholar)",
        location="Berlin, Germany",
        start="2026-05",
        end="2026-10",
        is_current=False,
        facts=[
            AtomicFact(
                id="bsh-tdms-1",
                text="Converted MATLAB TDMS processing pipeline to Python (nptdms, SciPy, NumPy, pandas, openpyxl), unifying merge and Excel-export steps and cutting processing time by ~75% (2 hours to 30 minutes).",
                metrics=[Metric(value="~75%", unit="time_reduction", context="2h -> 30m")],
                skills=["Python", "NumPy", "SciPy", "Pandas", "nptdms"],
                tracks=["aiml", "swe", "ds"],
            ),
            AtomicFact(
                id="bsh-tdms-2",
                text="Processed 1,000+ TDMS files (avg. 1.5 GB each) across multi-campaign lab experiments, validating model performance within the ±500 g RMSE target.",
                metrics=[Metric(value="1,000+", unit="files", context="avg 1.5 GB, ±500 g RMSE")],
                skills=["Python", "NumPy", "SciPy"],
                tracks=["aiml", "ds"],
            ),
            AtomicFact(
                id="bsh-f2c-1",
                text="Built Fabric2Care edge CV + IoT wash-cycle recommendation system with MobileNetV3-Small across 81,510 TextileNet images, achieving 82.3% validation accuracy and 100% recall on non_washable items.",
                metrics=[Metric(value="82.3%", unit="val_accuracy", context="100% recall on non_washable")],
                skills=["PyTorch", "OpenCV", "FastAPI", "n8n"],
                tracks=["aiml"],
            ),
            AtomicFact(
                id="bsh-f2c-2",
                text="Reduced compute ~200x vs. detection/segmentation models (~12 GFLOPs/45 MB to ~0.06 GFLOPs/2.5 MB, <15 ms CPU latency, <$5 BOM) and designed 50/50 hybrid global+patch fusion.",
                metrics=[Metric(value="~200x", unit="compute_reduction", context="<15 ms CPU latency")],
                skills=["PyTorch", "OpenCV"],
                tracks=["aiml", "swe"],
            ),
        ],
    )
    store.save_experience("bsh", bsh)

    sensorlens = ProjectEntry(
        slug="sensorlens",
        name="SensorLens",
        status="shipped",
        tech=["React", "TypeScript", "Apache ECharts", "FastAPI", "Python", "NumPy", "SciPy"],
        live_url="https://sensor-lens.vercel.app",
        facts=[
            AtomicFact(
                id="proj-sl-1",
                text="Built industrial telemetry analytics platform with multi-reference tolerance corridors, 5 correlation metrics (Pearson, Spearman, Kendall Tau, FastDTW, Mutual Information), and 6-model ML Studio.",
                skills=["React", "TypeScript", "FastAPI", "Python", "NumPy", "SciPy", "Apache ECharts"],
                tracks=["aiml", "swe", "ds"],
            ),
            AtomicFact(
                id="proj-sl-2",
                text="Removed 1024 KB upload limit to handle multi-MB runs with tens of thousands of points; 19/19 backend tests passing and frontend builds in <900 ms.",
                metrics=[Metric(value="19/19", unit="tests_passing")],
                skills=["FastAPI", "Python", "React", "TypeScript"],
                tracks=["swe"],
            ),
        ],
    )
    store.save_project(sensorlens)

    cloud_gov = ProjectEntry(
        slug="autonomous-cloud-governance",
        name="Autonomous Cloud Governance",
        status="shipped",
        tech=["Python", "LangGraph", "MCP", "AWS", "LocalStack", "Ollama", "React", "TypeScript"],
        live_url="https://autonomous-cloud-governance.vercel.app",
        facts=[
            AtomicFact(
                id="proj-cg-1",
                text="Cut cost overrun from 412% to 0% via complexity-aware task routing with agentic circuit breakers achieving 100% budget-enforcement accuracy across 50+ iterations at 0.06 ms latency.",
                metrics=[Metric(value="0.06 ms", unit="latency", context="100% budget enforcement")],
                skills=["Python", "LangGraph", "MCP", "AWS", "LocalStack", "Ollama"],
                tracks=["aiml", "swe"],
            ),
        ],
    )
    store.save_project(cloud_gov)

    store.save_skills(
        [
            SkillEvidence(name="Python", category="Languages", fact_ids=["bsh-tdms-1", "bsh-tdms-2", "proj-sl-1", "proj-cg-1"]),
            SkillEvidence(name="PyTorch", category="ML/AI", fact_ids=["bsh-f2c-1", "bsh-f2c-2"]),
            SkillEvidence(name="FastAPI", category="Web/Backend", fact_ids=["bsh-f2c-1", "proj-sl-1", "proj-sl-2"]),
            SkillEvidence(name="React", category="Web/Backend", fact_ids=["proj-sl-1", "proj-sl-2"]),
            SkillEvidence(name="TypeScript", category="Languages", fact_ids=["proj-sl-1", "proj-sl-2"]),
            SkillEvidence(name="LangGraph", category="ML/AI", fact_ids=["proj-cg-1"]),
        ]
    )

    # Pending confirmation items from Seed Section 8
    store.save_pending_changes(
        [
            ProposedChange(
                id="confirm-docker",
                target_file="skills.yaml",
                action="add_skill",
                fact=AtomicFact(
                    id="skill-docker-confirm",
                    text="Confirm whether Docker was used in a verified project.",
                    skills=["Docker"],
                    status="pending",
                ),
                reason="Listed under Needs Confirmation in seed.",
            )
        ]
    )
    store.append_changelog("Imported initial Candidate Knowledge Base seed.")
    store.commit_local("kb: initial seed import")
