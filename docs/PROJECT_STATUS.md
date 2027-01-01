# JobApply — Project Status

**Repository**: `https://github.com/SiD-array/JobApply`  
**Branch**: `main`  
**Last Updated**: 2027-01-01  

---

## Summary

JobApply is a privacy-first job discovery, evaluation, and zero-fabrication resume tailoring platform. All core v2 phases (Security & Hygiene, Unified LLM Gateway, Candidate Knowledge Base, Truthful Tailoring, FreeLLMAPI integration, and Unified CLI/CI) are implemented and merged into `main`.

---

## Component Status

| Component | Location | Status | Notes |
| :--- | :--- | :--- | :--- |
| **Security & Hygiene** | `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `scripts/check_pii.py`, `knowledge/example/` | Done | Real PII/runtime files untracked; pre-commit PII/secret checks in place. |
| **Unified LLM Gateway** | `src/llm/` (`client.py`, `cooldowns.py`, `redact.py`), `config/llm.yaml` | Done | OpenAI-compatible SDK across `freellmapi -> groq -> cerebras -> openrouter -> gemini -> ollama`; SQLite cooldowns & call logs in `data/llm_gateway.db`; mandatory PII redaction; Pydantic validation retries. |
| **Candidate Knowledge Base** | `src/knowledge/` (`models.py`, `store.py`, `seed_import.py`, `updater.py`, `cli.py`) | Done | Git-ignored `knowledge/private/` YAML store with local git history, `CHANGELOG.md`, pending-change approval queue, staleness checks, and `source_profile.json` compilation. |
| **Truthful Tailoring** | `src/tailoring/` (`selector.py`, `truth_validator.py`, `pipeline.py`) | Done | Select-then-phrase pipeline selecting top 3 projects + experience bullets, Truth Validator (`fact_id` tracing, zero unverified numbers, caveat preservation), deterministic ATS coverage, and 1-page fit loop. |
| **PDF & Cover Letter** | `src/generate_pdf.py`, `src/generate_cover_letter.py` | Done | 1-page Jinja2 + Playwright Chromium PDF compiler (`apply --pdf`) and cover letter generator. |
| **FreeLLMAPI Integration** | `docker-compose.yml`, `src/llm/client.py`, `config/llm.yaml` | Done | Local Docker service on `127.0.0.1:3001`, `/v1/models` health-check fallback, and `writing_allowlist` enforcement on `X-Routed-Via`. |
| **Unified CLI & CI** | `src/cli.py`, `.github/workflows/ci.yml`, `pytest.ini` | Done | `python -m src.cli {doctor,apply,kb,dashboard}` and GitHub Actions CI (`python -m pytest -q`). |
| **Web Dashboard** | `dashboard/serve.py`, `dashboard/index.html` | Done | Local SPA on port `3000` with Job Tracker, Overview, Insights, Resumes, and Knowledge & LLM tabs. |
| **Job Discovery** | `src/discovery/` | Existing | Multi-provider discovery across Ashby, Greenhouse, Lever, LinkedIn, Simplify, and Workday. |
| **Playwright Auto-Filler & n8n** | `src/apply_playwright.py`, `workflows/n8n_workflow.json` | Existing | Headful Playwright ATS form auto-filler and n8n workflow definition. |

---

## Verification

- **Automated Test Suite**: `22 passed` via `pytest -q` (`tests/test_llm_gateway.py`, `tests/test_knowledge_base.py`, `tests/test_tailoring_phase3.py`, `tests/test_freellmapi.py`, `tests/test_cli.py`, `tests/test_tailor_safeguards.py`).
- **CLI Diagnostics**: `python -m src.cli doctor` verifies `.env` keys, FreeLLMAPI health, `knowledge/private/`, and `source_profile.json`.
- **End-to-End Tailoring**: `python -m src.cli apply samples/ai_engineer_job.json --track aiml --pdf` produces a 1-page tailored PDF in `output_resumes/` with 0 Truth Validator violations.
