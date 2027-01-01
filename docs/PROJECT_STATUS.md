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

## Verification & Observed Test Results

### 1. Automated Unit & Integration Suite
- **Command**: `.\myenv\Scripts\pytest.exe -q`
- **Result**: `22 passed in 23.83s`
- **Covered Suites**:
  - `tests/test_llm_gateway.py` (PII redaction before transport, 429 `Retry-After` cooldown & fallback, Pydantic validation 2× retry/repair)
  - `tests/test_knowledge_base.py` (seed import, pending approval/rejection + `CHANGELOG.md`, staleness checks, `source_profile.json` compilation)
  - `tests/test_tailoring_phase3.py` (golden tests for `aiml` / `swe` / `ds` tracks, fabricated-number rejection & retry, 1-page fit loop)
  - `tests/test_freellmapi.py` (FreeLLMAPI `/v1/models` outage fallback, `writing_allowlist` rejection & retry)
  - `tests/test_cli.py` (`doctor`, `apply` missing-file handling)
  - `tests/test_tailor_safeguards.py` (JSON sanitization, hallucination guards, resume merge logic)

### 2. CLI Environment Diagnostics
- **Command**: `.\myenv\Scripts\python.exe -m src.cli doctor`
- **Observed Output**:
  ```text
  JobApply Doctor
  ----------------------------------------
    FREELLMAPI_API_KEY: missing
    GROQ_API_KEY: SET
    CEREBRAS_API_KEY: missing
    OPENROUTER_API_KEY: SET
    FreeLLMAPI (http://localhost:3001/v1): DOWN (will fall back)
    Knowledge Base (knowledge/private/): OK
    Compiled source_profile.json: OK
  ```

### 3. End-to-End Sample Tailoring & PDF Generation
- **Sample**: `samples/ai_engineer_job.json` (`--track aiml`)
- **Command**: `.\myenv\Scripts\python.exe -m src.cli apply samples\ai_engineer_job.json --track aiml --pdf`
- **Observed Output**:
  ```text
  Tailored 7 bullets (1 page, 0 violations)
  Deterministic ATS coverage: 29.4%
    [bsh-tdms-1] Converted MATLAB TDMS processing pipeline to Python (nptdms, SciPy, NumPy, pandas, openpyxl), unifying merge and Excel-export steps and cutting processing time by 75% (from 2 hours to 30 minutes).
    [verzeo-2] Built content-based movie recommender over 5,000+ records returning top-5 results in less than 1 second per query, and dashboards cutting manual analysis/reporting effort by 50%.
    [bsh-tdms-2] Processed 1,000+ TDMS files (average 1.5 GB each) across multi-campaign lab experiments, validating model performance within the ±500 g RMSE target.
    [bsh-f2c-1] Built Fabric2Care edge CV + IoT wash-cycle recommendation system with MobileNetV3-Small across 81,510 TextileNet images, achieving 82.3% validation accuracy and 100% recall on non-washable items.
    [proj-cg-1] Cut cost overrun from 412% to 0% via complexity-aware task routing with agentic circuit breakers achieving 100% budget-enforcement accuracy across 50+ iterations at 0.06 ms latency.
    [proj-rna-1] Analyzed 5 TCGA tumor types (801 samples, 20,531 genes) with top 1,000 ANOVA-selected genes and Regularized Logistic Regression achieving 100% F1-Macro on test (ANOVA selection done on full cohort before CV).
    [proj-cw-1] Built RL EV-charging scheduler using Gymnasium + PPO with an interactive React dashboard.
  ```
- **PDF Output**: `output_resumes/tailored_aiml_Resume.pdf` (1 page, compiled via Jinja2 + Playwright Chromium).
  *(Note: Subsequent update `29920be` updated `src/tailoring/selector.py` to select the top 3 projects with all their verified bullets; `pytest` passed `22 passed in 23.98s` after that change.)*

### 4. PII & Secret Scan
- **Command**: `.\myenv\Scripts\python.exe scripts\check_pii.py docs\PROJECT_STATUS.md`
- **Result**: Exit code `0` (no PII or webhook secrets detected).
