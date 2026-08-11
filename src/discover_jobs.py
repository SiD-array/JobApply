#!/usr/bin/env python3
"""
Stage 1: Job Discovery, Tailoring & Direct-to-Dashboard Pipeline
Discovers jobs from configured providers, writes them immediately to the
dashboard, then tailors each resume with GitHub-synced projects + LLM and
compiles a per-job ATS PDF in background threads.
"""

import sys
import os
import json
import copy
import argparse
import datetime
import threading
import subprocess
from typing import List

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dotenv import load_dotenv
load_dotenv()

from src.discovery.models import SearchQuery, Job
from src.discovery.engine import DiscoveryEngine

# ── Project root & paths ──────────────────────────────────────────────────────
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE_PROFILE_PATH = os.path.join(PROJECT_ROOT, "source_profile.json")
APPS_FILE = os.path.join(PROJECT_ROOT, "output_resumes", "applications.json")
RESUMES_DIR = os.path.join(PROJECT_ROOT, "output_resumes")
VENV_PYTHON = os.path.join(PROJECT_ROOT, "venv", "Scripts", "python.exe")
if not os.path.exists(VENV_PYTHON):
    VENV_PYTHON = sys.executable

# ── Shared lock for safe applications.json writes ─────────────────────────────
_apps_lock = threading.Lock()


def _load_apps() -> list:
    if os.path.exists(APPS_FILE):
        try:
            with open(APPS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            pass
    return []


def _save_apps(apps: list):
    """Atomically write applications.json — writes to .tmp then renames to prevent corruption."""
    os.makedirs(RESUMES_DIR, exist_ok=True)
    tmp_path = APPS_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(apps, f, indent=2, ensure_ascii=False)
    # Safety: never overwrite non-empty data with an empty list
    if len(apps) == 0 and os.path.exists(APPS_FILE):
        existing = _load_apps()
        if len(existing) > 0:
            os.remove(tmp_path)
            print("[SAFETY] Blocked overwrite of non-empty applications.json with empty list.", file=sys.stderr)
            return
    os.replace(tmp_path, APPS_FILE)


def _patch_app(job_id: str, updates: dict):
    """Thread-safe patch of a single application record."""
    with _apps_lock:
        apps = _load_apps()
        for a in apps:
            if str(a.get("job_id", "")) == str(job_id):
                a.update(updates)
                break
        _save_apps(apps)


# ── Per-job tailoring worker ──────────────────────────────────────────────────
def _tailor_and_pdf_worker(job_dict: dict, proj_manager, profile_data: dict):
    """
    Runs in its own thread for each newly discovered job:
      1. Select best 3 GitHub projects for this job's description
      2. Run LLM tailoring (Groq → Gemini → Ollama fallback)
      3. Compile a per-job ATS PDF via subprocess (Playwright needs its own process)
      4. Patch the applications.json entry with the results
    """
    job_id  = str(job_dict.get("job_id", ""))
    company = job_dict.get("company", "")
    title   = job_dict.get("title", "")
    print(f"[TAILOR] Starting: {title} @ {company} ({job_id})")

    try:
        from src.tailor_llm import ResumeTailor

        # 1. Build profile with job-specific best projects
        enriched_profile = copy.deepcopy(profile_data)
        if proj_manager is not None:
            try:
                best_projects = proj_manager.select_best_projects(job_dict, limit=3)
                if best_projects:
                    enriched_profile["projects"] = best_projects
                    print(f"[TAILOR] Injected {len(best_projects)} GitHub projects for {company}")
            except Exception as e:
                print(f"[TAILOR WARNING] Project selection failed for {company}: {e}", file=sys.stderr)

        # 2. LLM tailoring — Groq first (fast), then fallback chain
        tailor = ResumeTailor(provider="groq")
        result = tailor.tailor_resume(enriched_profile, job_dict)

        tailored_profile = result.get("tailoredProfile", enriched_profile)

        # Extract human-readable summary (tailor sets profile["summary"])
        summary_text = tailored_profile.get("summary", "")
        if not summary_text and isinstance(tailored_profile.get("professional_summary"), str):
            summary_text = tailored_profile["professional_summary"]

        # Pull matched keywords from ATS coverage list
        matched_kws = [item["keyword"] for item in result.get("atsKeywordCoverage", [])]
        if not matched_kws:
            matched_kws = (tailored_profile.get("core_skills") or [])[:12]

        ats_score = result.get("estimatedAtsScore", 0)
        print(f"[TAILOR] ATS score for {company}: {ats_score}%")

        # 3. Save tailored profile JSON for PDF compiler
        tailored_json_path = os.path.join(RESUMES_DIR, f"{job_id}_profile.json")
        with open(tailored_json_path, "w", encoding="utf-8") as f:
            json.dump(tailored_profile, f, indent=2, ensure_ascii=False)

        # 4. Compile per-job PDF as a subprocess (Playwright needs its own event loop)
        pdf_filename = f"{job_id}_Resume.pdf"
        pdf_path     = os.path.join(RESUMES_DIR, pdf_filename)
        try:
            pdf_script = os.path.join(PROJECT_ROOT, "src", "generate_pdf.py")
            proc = subprocess.run(
                [VENV_PYTHON, pdf_script,
                 "--profile", tailored_json_path,
                 "--output",  pdf_path,
                 "--job-id",  job_id],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=120
            )
            if proc.returncode == 0:
                print(f"[PDF] Compiled: {pdf_filename}")
            else:
                print(f"[PDF WARNING] generate_pdf.py returned code {proc.returncode}: {proc.stderr[:200]}", file=sys.stderr)
                pdf_path = ""
        except subprocess.TimeoutExpired:
            print(f"[PDF WARNING] PDF compilation timed out for {company}", file=sys.stderr)
            pdf_path = ""
        except Exception as pdf_err:
            print(f"[PDF WARNING] PDF compilation failed for {company}: {pdf_err}", file=sys.stderr)
            pdf_path = ""

        # 5. Patch the dashboard record atomically
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        _patch_app(job_id, {
            "tailored_summary":  summary_text,
            "matched_keywords":  matched_kws,
            "match_score":       ats_score,
            "pdf_path":          pdf_path,
            "tailoring_status":  "done" if pdf_path else "error",
            "updated_at":        now_iso,
        })
        print(f"[TAILOR DONE] {title} @ {company}")

    except Exception as e:
        print(f"[TAILOR ERROR] {company} ({job_id}): {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        _patch_app(job_id, {"tailoring_status": "error"})


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Multi-Provider Job Discovery & Tailoring Pipeline")
    parser.add_argument(
        "--keywords", nargs="+",
        default=[
            "ML Engineering New Grad",
            "AI Engineering New Grad",
            "Data Engineer New Grad",
            "Software Engineer New Grad",
            "AI Research Engineer"
        ],
        help="Search keywords"
    )
    parser.add_argument("--location",      default="United States",                 help="Search location")
    parser.add_argument("--providers",     nargs="+",
                        choices=["linkedin", "simplify", "greenhouse", "lever", "ashby", "workday"],
                        help="Filter specific providers")
    parser.add_argument("--limit",         type=int,  default=5,                    help="Limit per provider")
    parser.add_argument("--webhook",       nargs="?", const="none", default="none", help="n8n Webhook URL (none to skip)")
    parser.add_argument("--output",        default="samples/discovered_jobs.json",  help="Raw discovered jobs cache path")
    parser.add_argument("--max-age-hours", type=int,  default=12,                   help="Filter jobs posted within last X hours")
    parser.add_argument("--target-passed", type=int,  default=0,                    help="Loop until X jobs pass evaluation")
    parser.add_argument("--profile",       default="source_profile.json",           help="Candidate source profile JSON path")
    parser.add_argument("--no-tailor",     action="store_true",                     help="Skip tailoring (debug mode)")
    args = parser.parse_args()

    engine = DiscoveryEngine()

    # Load source profile (always needed for tailoring)
    profile_data = {}
    if os.path.exists(args.profile):
        with open(args.profile, "r", encoding="utf-8") as f:
            profile_data = json.load(f)
    else:
        print(f"[WARNING] Source profile not found at {args.profile}. Tailoring will be skipped.", file=sys.stderr)

    # ── Optional evaluation gate when --target-passed is set ──────────────────
    if args.target_passed > 0:
        import copy as _copy
        from src.evaluator import AIEvaluator
        from src.github_projects import GitHubProjectsManager
        evaluator    = AIEvaluator(provider="groq")
        proj_manager = GitHubProjectsManager(provider="groq")

    # ── Discovery loop ────────────────────────────────────────────────────────
    limit    = args.limit
    jobs:    List[Job] = []
    attempts = 0

    while attempts < 3:
        query = SearchQuery(
            keywords=args.keywords,
            location=args.location,
            limit_per_provider=limit,
            max_age_hours=args.max_age_hours
        )
        discovered = engine.discover_jobs(query, active_providers=args.providers)

        if args.target_passed > 0:
            print(f"\n[AI GATE] Evaluating {len(discovered)} jobs — target: {args.target_passed} passing")
            passed_jobs: List[Job] = []
            for j in discovered:
                j_dict    = j.to_dict()
                tmp_prof  = _copy.deepcopy(profile_data)
                tmp_prof["projects"] = proj_manager.select_best_projects(j_dict, limit=3)
                res = evaluator.evaluate_job(tmp_prof, j_dict, threshold=70.0)
                if res.get("passed"):
                    j.score        = res.get("score")
                    j.passed       = True
                    j.matched_skills = res.get("matchedSkills") or res.get("matched_skills") or []
                    j.missing_skills = res.get("missingSkills") or res.get("missing_skills") or []
                    passed_jobs.append(j)
                    print(f"  + PASS ({res.get('score')}%): {j.title} @ {j.company}")
                if len(passed_jobs) >= args.target_passed:
                    break

            print(f"[AI GATE] Found {len(passed_jobs)}/{args.target_passed} passing jobs.")
            if len(passed_jobs) >= args.target_passed:
                jobs = passed_jobs
                break
            else:
                limit    *= 2
                attempts += 1
                print(f"[WARNING] Increasing batch size to {limit} per provider and retrying…")
        else:
            jobs = discovered
            break

    # ── Save raw discovered jobs cache ────────────────────────────────────────
    jobs_dict = [j.to_dict() for j in jobs]
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(jobs_dict, f, indent=2)
    print(f"\n[SAVED] {len(jobs)} jobs cached to: {args.output}")

    # ── Write new jobs to dashboard tracker immediately ───────────────────────
    now_iso  = datetime.datetime.now(datetime.timezone.utc).isoformat()
    new_jobs = []   # jobs that are genuinely new (not yet in applications.json)

    with _apps_lock:
        existing_apps = _load_apps()
        existing_ids  = {str(a.get("job_id", "")) for a in existing_apps}

        for jd in jobs_dict:
            jid = str(jd.get("job_id", ""))
            if not jid or jid in existing_ids:
                continue

            # Stub record — appears in dashboard immediately; tailoring fills it in
            existing_apps.append({
                "job_id":           jid,
                "title":            jd.get("title", ""),
                "company":          jd.get("company", ""),
                "location":         jd.get("location", "Remote / USA"),
                "apply_url":        jd.get("apply_url") or jd.get("url", ""),
                "career_url":       f"https://www.google.com/search?q={jd.get('company','').replace(' ','%20')}+careers",
                "match_score":      int(jd.get("score") or 0),
                "status":           "New",
                "source":           jd.get("source", ""),
                "tailored_summary": "",
                "matched_keywords": jd.get("matched_skills") or [],
                "pdf_path":         "",
                "tailoring_status": "pending",    # "pending" | "done" | "error"
                "created_at":       now_iso,
                "updated_at":       now_iso,
            })
            existing_ids.add(jid)
            new_jobs.append(jd)

        _save_apps(existing_apps)

    print(f"[DASHBOARD] Added {len(new_jobs)} new job(s) instantly. Total: {len(existing_apps)}.")

    # ── Sync GitHub projects library once per run ─────────────────────────────
    if new_jobs and not args.no_tailor and profile_data:
        print("\n[GITHUB] Syncing projects library (checking for new commits)…")
        try:
            from src.github_projects import GitHubProjectsManager
            proj_manager = GitHubProjectsManager(provider="groq")
            proj_manager.update_projects_library()
        except Exception as e:
            print(f"[GITHUB WARNING] Sync failed: {e}", file=sys.stderr)
            proj_manager = None

        # ── Launch per-job tailoring threads ──────────────────────────────────
        threads = []
        for jd in new_jobs:
            if args.no_tailor or not profile_data:
                break
            t = threading.Thread(
                target=_tailor_and_pdf_worker,
                args=(jd, proj_manager, profile_data),
                daemon=False,   # non-daemon so process waits for all threads
                name=f"tailor-{jd.get('job_id','unknown')}"
            )
            t.start()
            threads.append(t)

        if threads:
            print(f"\n[TAILOR] Running tailoring for {len(threads)} new job(s) — please wait…")
            for t in threads:
                t.join()
            print("[TAILOR] All tailoring workers completed.")
    elif args.no_tailor:
        print("[TAILOR] Skipped (--no-tailor flag set).")
    elif not profile_data:
        print("[TAILOR] Skipped (source profile not found).")
    else:
        print("[TAILOR] No new jobs to tailor.")


if __name__ == "__main__":
    main()
