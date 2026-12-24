# JobApply

A privacy-first job discovery, evaluation, and **zero-fabrication** resume tailoring pipeline.

## Architecture

1. **Multi-Provider Discovery (`src/discovery/`)**: Normalizes job postings from **Ashby, Greenhouse, Lever, LinkedIn, Simplify, and Workday**.
2. **Unified LLM Gateway (`src/llm/`)**: Single OpenAI-compatible client (`LLMClient`) with mandatory PII redaction (`src/llm/redact.py`), SQLite cooldowns (`data/llm_gateway.db`), Pydantic schema validation, and `writing_allowlist` enforcement.
   - Default chain: `freellmapi` → `groq` → `cerebras` → `openrouter` → `gemini` → `ollama` (local).
3. **Candidate Knowledge Base (`src/knowledge/`)**: Git-ignored `knowledge/private/` YAML store with atomic facts, `CHANGELOG.md`, pending-change approval queue, staleness checks, and `source_profile.json` compilation.
4. **Truthful Tailoring (`src/tailoring/`)**: Select-then-phrase pipeline with `fact_id` tracing, a Truth Validator (zero unverified numbers or dropped caveats), deterministic ATS keyword coverage, and a 1-page fit loop.
5. **PDF & Dashboard (`src/generate_pdf.py`, `dashboard/`)**: 1-page LaTeX-style ATS PDF compiler and local React dashboard.

## 5-Minute Quickstart

```powershell
# 1. Create & activate virtual environment
python -m venv myenv
.\myenv\Scripts\activate
pip install -r requirements.txt
pip install openai pydantic pyyaml pytest httpx python-dotenv

# 2. Configure environment
cp .env.example .env
# Add your API keys (GROQ_API_KEY, etc.) to .env

# 3. Seed your Candidate Knowledge Base & compile source_profile.json
python -m src.cli kb seed
python -m src.cli kb build

# 4. Check system health
python -m src.cli doctor

# 5. Launch dashboard
python -m src.cli dashboard
```

## FreeLLMAPI & Privacy

- Start FreeLLMAPI locally with `docker compose up -d freellmapi` (bound to `127.0.0.1:3001`).
- Requests routed through FreeLLMAPI fan out to third-party free-tier providers, some of which may log or train on inputs. JobApply's PII redaction (`src/llm/redact.py`) runs before every outbound call, and users must comply with each provider's terms of service.
