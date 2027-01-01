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

    rit_grader = ExperienceEntry(
        org="Rochester Institute of Technology",
        role="Grader, CSCI-243 The Mechanics of Programming",
        location="Rochester, NY",
        start="2026-01",
        end="2026-04",
        is_current=False,
        facts=[
            AtomicFact(
                id="rit-grader-1",
                text="Graded C/systems programming assignments and provided technical feedback for CSCI-243 The Mechanics of Programming.",
                skills=["C/C++"],
                tracks=["swe"],
            ),
        ],
    )
    store.save_experience("rit_grader", rit_grader)

    verzeo = ExperienceEntry(
        org="Verzeo EduTech",
        role="Machine Learning Intern",
        location="Indore, India",
        start="2021-05",
        end="2021-07",
        is_current=False,
        facts=[
            AtomicFact(
                id="verzeo-1",
                text="Trained Naive Bayes, SVM, and Logistic Regression text classifiers achieving 71% accuracy (15% above untrained baseline) while cutting sparse features by 30% and training time by 25%.",
                metrics=[Metric(value="71%", unit="accuracy", context="15% above baseline")],
                skills=["Python", "scikit-learn"],
                tracks=["aiml", "ds"],
            ),
            AtomicFact(
                id="verzeo-2",
                text="Built content-based movie recommender over 5,000+ records returning top-5 results in <1 s per query, and dashboards cutting manual analysis/reporting effort by 50%.",
                metrics=[Metric(value="<1 s", unit="latency", context="5,000+ records")],
                skills=["Python", "Pandas"],
                tracks=["aiml", "swe", "ds"],
            ),
        ],
    )
    store.save_experience("verzeo", verzeo)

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
        date="Mar. 2026",
        facts=[
            AtomicFact(
                id="proj-cg-1",
                text="Cut cost overrun from 412% to 0% via complexity-aware task routing with agentic circuit breakers achieving 100% budget-enforcement accuracy across 50+ iterations at 0.06 ms latency.",
                metrics=[Metric(value="0.06 ms", unit="latency", context="100% budget enforcement")],
                skills=["Python", "LangGraph", "MCP", "AWS", "LocalStack", "Ollama"],
                tracks=["aiml", "swe"],
            ),
            AtomicFact(
                id="proj-cg-2",
                text="Reduced token cost-estimation error from 18.4% to <2.1% within 5 adaptive feedback cycles and cut model-routing misalignment by 35% over 50+ runs.",
                metrics=[Metric(value="<2.1%", unit="estimation_error", context="35% less routing misalignment")],
                skills=["Python", "LangGraph", "Ollama"],
                tracks=["aiml", "swe"],
            ),
            AtomicFact(
                id="proj-cg-3",
                text="Stabilized budget allocation across the multi-agent mesh within 3 control-loop iterations (<0.01% variance).",
                metrics=[Metric(value="<0.01%", unit="variance", context="3 control-loop iterations")],
                skills=["Python", "LangGraph", "MCP"],
                tracks=["aiml", "swe"],
            ),
        ],
    )
    store.save_project(cloud_gov)

    rnaseq = ProjectEntry(
        slug="rnaseq-biomarker-discovery",
        name="RNA-Seq Cancer Biomarker Discovery",
        status="shipped",
        tech=["Python", "scikit-learn", "Pandas", "NumPy", "g:Profiler"],
        live_url="https://biomarker-discovery-app.vercel.app",
        date="Dec. 2025",
        facts=[
            AtomicFact(
                id="proj-rna-1",
                text="Analyzed 5 TCGA tumor types (801 samples, 20,531 genes) with top 1,000 ANOVA-selected genes and Regularized Logistic Regression achieving 100% F1-Macro on test (ANOVA selection done on full cohort before CV).",
                metrics=[Metric(value="100%", unit="F1-Macro", context="801 samples, 50-gene HGNC panel")],
                skills=["Python", "scikit-learn", "Pandas", "NumPy"],
                tracks=["aiml", "ds"],
                caveat="ANOVA selection done on full cohort before CV",
            ),
            AtomicFact(
                id="proj-rna-2",
                text="Reduced 20,531 gene features to a 50-gene HGNC-verified biomarker panel and validated biological pathways with g:Profiler enrichment.",
                metrics=[Metric(value="50-gene", unit="panel", context="HGNC-verified from 20,531 genes")],
                skills=["Python", "scikit-learn", "Pandas"],
                tracks=["aiml", "ds"],
            ),
        ],
    )
    store.save_project(rnaseq)

    stockview = ProjectEntry(
        slug="stockview",
        name="StockView",
        status="shipped",
        tech=["React", "FastAPI", "Firebase", "XGBoost", "LightGBM", "yfinance", "VADER"],
        live_url="https://stock-view-ebon.vercel.app",
        date="Jul. 2025",
        facts=[
            AtomicFact(
                id="proj-sv-1",
                text="Built 5-model stock forecasting platform (chronological 80/20 holdout across AAPL/MSFT/TSLA/GOOGL/AMZN) with LightGBM achieving 67% directional accuracy and ~3% MAPE (peak 81.8% on AMZN, 1.31% MAPE).",
                metrics=[Metric(value="67%", unit="directional_accuracy", context="~3% MAPE")],
                skills=["React", "FastAPI", "Firebase", "XGBoost", "LightGBM", "Python"],
                tracks=["aiml", "swe", "ds"],
            ),
            AtomicFact(
                id="proj-sv-2",
                text="Integrated Z-score anomaly detection and VADER sentiment analysis into the production FastAPI backend with React/Firebase frontend.",
                skills=["React", "FastAPI", "Firebase", "Python"],
                tracks=["swe", "aiml"],
            ),
        ],
    )
    store.save_project(stockview)

    signlens = ProjectEntry(
        slug="signlens",
        name="SignLens",
        status="in_progress",
        tech=["MediaPipe", "TensorFlow", "Python"],
        facts=[
            AtomicFact(
                id="proj-sign-1",
                text="Built real-time ASL recognition pipeline using MediaPipe 126-dim hand landmarks and TensorFlow LSTM over 30-frame windows on WLASL100.",
                skills=["MediaPipe", "TensorFlow", "Python"],
                tracks=["aiml"],
            ),
        ],
    )
    store.save_project(signlens)

    fabflow = ProjectEntry(
        slug="fabflow",
        name="FabFlow",
        status="shipped",
        tech=["Python", "Gymnasium"],
        repo="https://github.com/SiD-array/FabFlow",
        facts=[
            AtomicFact(
                id="proj-fab-1",
                text="Developed reinforcement learning semiconductor fab scheduling environment and agent.",
                skills=["Python", "Gymnasium"],
                tracks=["aiml", "swe"],
            ),
        ],
    )
    store.save_project(fabflow)

    chargewise = ProjectEntry(
        slug="chargewise",
        name="ChargeWise",
        status="shipped",
        tech=["Python", "Gymnasium", "PPO", "React"],
        repo="https://github.com/SiD-array/ChargeWise",
        facts=[
            AtomicFact(
                id="proj-cw-1",
                text="Built RL EV-charging scheduler using Gymnasium + PPO with an interactive React dashboard.",
                skills=["Python", "Gymnasium", "PPO", "React"],
                tracks=["aiml", "swe"],
            ),
        ],
    )
    store.save_project(chargewise)

    store.save_skills(
        [
            SkillEvidence(name="Python", category="Languages", fact_ids=["bsh-tdms-1", "bsh-tdms-2", "proj-sl-1", "proj-cg-1", "proj-rna-1", "proj-sv-1"]),
            SkillEvidence(name="C/C++", category="Languages", fact_ids=["rit-grader-1"]),
            SkillEvidence(name="TypeScript", category="Languages", fact_ids=["proj-sl-1", "proj-sl-2"]),
            SkillEvidence(name="PyTorch", category="ML/AI", fact_ids=["bsh-f2c-1", "bsh-f2c-2"]),
            SkillEvidence(name="TensorFlow", category="ML/AI", fact_ids=["proj-sign-1"]),
            SkillEvidence(name="scikit-learn", category="ML/AI", fact_ids=["verzeo-1", "proj-rna-1"]),
            SkillEvidence(name="XGBoost", category="ML/AI", fact_ids=["proj-sv-1"]),
            SkillEvidence(name="LightGBM", category="ML/AI", fact_ids=["proj-sv-1"]),
            SkillEvidence(name="OpenCV", category="ML/AI", fact_ids=["bsh-f2c-1", "bsh-f2c-2"]),
            SkillEvidence(name="MediaPipe", category="ML/AI", fact_ids=["proj-sign-1"]),
            SkillEvidence(name="LangGraph", category="ML/AI", fact_ids=["proj-cg-1"]),
            SkillEvidence(name="Gymnasium", category="ML/AI", fact_ids=["proj-fab-1", "proj-cw-1"]),
            SkillEvidence(name="FastAPI", category="Web/Backend", fact_ids=["bsh-f2c-1", "proj-sl-1", "proj-sl-2", "proj-sv-1"]),
            SkillEvidence(name="React", category="Web/Backend", fact_ids=["proj-sl-1", "proj-sl-2", "proj-sv-1", "proj-cw-1"]),
            SkillEvidence(name="Pandas", category="Data", fact_ids=["bsh-tdms-1", "verzeo-2", "proj-rna-1"]),
            SkillEvidence(name="NumPy", category="Data", fact_ids=["bsh-tdms-1", "bsh-tdms-2", "proj-sl-1", "proj-rna-1"]),
            SkillEvidence(name="SciPy", category="Data", fact_ids=["bsh-tdms-1", "bsh-tdms-2", "proj-sl-1"]),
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
