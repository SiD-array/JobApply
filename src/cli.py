"""Unified JobApply CLI (`python -m src.cli ...`)."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.knowledge.cli import main as kb_main
from src.knowledge.store import KnowledgeStore
from src.llm.client import LLMClient
from src.tailoring import run_truthful_tailoring


def _cmd_doctor() -> int:
    print("JobApply Doctor")
    print("-" * 40)
    env_keys = ["FREELLMAPI_API_KEY", "GROQ_API_KEY", "CEREBRAS_API_KEY", "OPENROUTER_API_KEY"]
    for k in env_keys:
        status = "SET" if os.getenv(k) else "missing"
        print(f"  {k}: {status}")

    freellm_url = os.getenv("FREELLMAPI_BASE_URL", "http://localhost:3001/v1")
    healthy = LLMClient._default_health_check(freellm_url)
    print(f"  FreeLLMAPI ({freellm_url}): {'UP' if healthy else 'DOWN (will fall back)'}")

    kb_ok = Path("knowledge/private/profile.yaml").exists()
    print(f"  Knowledge Base (knowledge/private/): {'OK' if kb_ok else 'NOT SEEDED'}")
    print(f"  Compiled source_profile.json: {'OK' if Path('source_profile.json').exists() else 'MISSING'}")
    return 0


def _cmd_apply(jd_path: str, track: str, kb_root: str, render_pdf: bool = False) -> int:
    jd_file = Path(jd_path)
    if not jd_file.exists():
        print(f"Error: JD file not found: {jd_path}", file=sys.stderr)
        return 1
    jd_text = jd_file.read_text(encoding="utf-8")
    store = KnowledgeStore(kb_root)
    res = run_truthful_tailoring(store, jd_text, track=track)  # type: ignore[arg-type]
    print(f"Tailored {len(res.bullets)} bullets ({res.pages} page, 0 violations)")
    print(f"Deterministic ATS coverage: {res.validation.deterministic_ats_score}%")
    for b in res.bullets:
        print(f"  [{b.fact_id}] {b.text}")

    if render_pdf:
        from src.generate_pdf import compile_pdf_playwright, render_html
        from src.knowledge.updater import build_source_profile

        profile_data = build_source_profile(store, "source_profile.json")
        bullet_by_id = {b.fact_id: b.text for b in res.bullets}

        # Map tailored bullets to their exact owning experience/project and drop unselected entries
        exp_map = {e.org: {f.id for f in e.facts} for e in store.load_all_experiences().values()}
        filtered_exp = []
        for exp in profile_data.get("experience", []):
            owned_ids = exp_map.get(exp["company"], set())
            matched = [bullet_by_id[fid] for fid in owned_ids if fid in bullet_by_id]
            if matched:
                exp["bullet_points"] = matched
                filtered_exp.append(exp)
        profile_data["experience"] = filtered_exp

        proj_map = {p.name: {f.id for f in p.facts} for p in store.load_all_projects().values()}
        filtered_proj = []
        for proj in profile_data.get("projects", []):
            owned_ids = proj_map.get(proj["name"], set())
            matched = [bullet_by_id[fid] for fid in owned_ids if fid in bullet_by_id]
            if matched:
                proj["bullet_points"] = matched
                filtered_proj.append(proj)
        profile_data["projects"] = filtered_proj

        out_dir = Path("output_resumes")
        out_dir.mkdir(parents=True, exist_ok=True)
        out_pdf = out_dir / f"tailored_{track}_Resume.pdf"
        html = render_html(profile_data)
        compile_pdf_playwright(html, str(out_pdf))
        print(f"Generated PDF: {out_pdf}")
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="jobapply", description="JobApply Unified CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="Check environment, FreeLLMAPI, and Knowledge Base")

    apply_p = sub.add_parser("apply", help="Tailor resume bullets truthfully for a JD")
    apply_p.add_argument("jd_path", help="Path to job description (.json or .txt)")
    apply_p.add_argument("--track", default="aiml", choices=["aiml", "swe", "ds"])
    apply_p.add_argument("--kb-root", default="knowledge/private")
    apply_p.add_argument("--pdf", action="store_true", help="Compile 1-page tailored PDF into output_resumes/")

    sub.add_parser("dashboard", help="Launch local web dashboard")

    kb_p = sub.add_parser("kb", help="Manage Candidate Knowledge Base")
    kb_p.add_argument("kb_args", nargs=argparse.REMAINDER)

    args = parser.parse_args(argv)
    if args.cmd == "doctor":
        return _cmd_doctor()
    if args.cmd == "apply":
        return _cmd_apply(args.jd_path, args.track, args.kb_root, render_pdf=args.pdf)
    if args.cmd == "dashboard":
        subprocess.run([sys.executable, "dashboard/serve.py"], check=False)
        return 0
    if args.cmd == "kb":
        return kb_main(args.kb_args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
