# TravelSmarter AI Advisor — Assessment Demo

> **Pillar implemented:** Redemption only.  
> Stack: Next.js · FastAPI · Supabase · Gemini

---

## 1. Flow Trace

```
Browser (Redemption card → "Ask advisor")
  │
  ▼ POST /api/advisor  { pillar: "redemption", user_id: "111...1" }
  │
FastAPI  app/api/advisor.py
  │
  ├── get_user_points(user_id)        ─── Supabase: user_points table
  ├── get_redemption_options()        ─── Supabase: redemption_options table
  │
  ├── build_evidence()                ─── Assembles EvidenceBlock
  ├── compute_analysis()              ─── Deterministic ranking (no AI)
  │     • Filter affordable options
  │     • value_per_point = cash_value / points_required
  │     • Pick highest value_per_point
  │     • remaining_points = balance − points_required
  │
  ├── rewrite_with_gemini()           ─── Gemini 1.5 Flash (formatting only)
  │     or build_fallback_answer()    ─── Deterministic fallback
  │
  └── AdvisorResponse (JSON)
        • answer   — title, summary, sections[]
        • evidence — points_balance, redemption_options[]
        • analysis — best_option, value_per_point, remaining_points
  │
  ▼
Browser renders:
  • AnswerPanel   — title, summary, bullet sections
  • EvidencePanel — balance, options with value/pt, analysis summary
```

---

## 2. Diagnosis — Why Generic Answers Fail

A naïve LLM approach (pass user question → LLM → render) produces weak answers because:

| Problem | Effect |
|---|---|
| No grounding in real data | Invented points balances, prices, or rules |
| No calculation | LLM may rank options incorrectly |
| Hallucinated availability | User books unavailable flight |
| No caveats | User assumes taxes and dates are included |
| Verbose developer language | Traveller confused by technical phrasing |

---

## 3. Patch — What This Implementation Does Instead

1. **Deterministic domain layer** (`redemption_service.py`) owns all decisions.  
   Gemini never sees a raw question — it only reformats computed output.
2. **Tool-scoped data reads** (`supabase_tools.py`) fetch only the two tables needed.  
   `tool_policy` is declared in the response so the caller can audit it.
3. **value_per_point ranking** — objective, reproducible, auditable.
4. **Mandatory caveats section** — always emitted by both the Gemini path and the fallback.
5. **Gemini prompt constraints** — explicit instruction not to invent data; structured JSON output; falls back to deterministic answer on any failure.

---

## 4. Quality Rubric

| Dimension | Score | Rationale |
|---|---|---|
| Groundedness | ✅ High | All figures come from Supabase tool reads |
| Recommendation correctness | ✅ High | Deterministic ranking; Gemini cannot override |
| Traveller clarity | ✅ High | Gemini rewrites in plain language |
| Robustness | ✅ High | Deterministic fallback on Gemini failure |
| Caveats/honesty | ✅ High | Always includes limitations section |
| Latency | ⚠️ Medium | Gemini adds ~1–2 s; acceptable for demo |
| Coverage | ⚠️ Demo scope | Only Redemption is wired end-to-end |

---

## 5. Risk Assessment

| Risk | Likelihood | Mitigation |
|---|---|---|
| Gemini invents data | Low | Prompt explicitly forbids it; fallback available |
| Supabase credentials leaked | Medium | Use service-role key server-side only; never expose to browser |
| Stale availability data | Medium | Disclaimer in caveats section; add cache TTL in production |
| SQL injection | Low | Supabase Python client uses parameterised queries |
| CORS misconfiguration | Low | `allow_origins=["*"]` is demo-only; restrict to frontend domain in prod |
| Points balance race condition | Low | Read-only; no writes in this demo |

---

## 6. How to Run the Frontend

```bash
cd opvia-ui

# 1. Install dependencies
npm install

# 2. Create environment file
cp .env.local.example .env.local
# Edit .env.local — set NEXT_PUBLIC_API_BASE_URL=http://localhost:8000

# 3. Start dev server
npm run dev
# → http://localhost:3000
```

---

## 7. How to Run the Backend

```bash
cd opvia-api

# 1. Create and activate virtualenv
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set environment variables
cp .env.example .env
# Edit .env:
#   SUPABASE_URL=https://your-project.supabase.co
#   SUPABASE_SERVICE_KEY=your-service-role-key
#   GEMINI_API_KEY=your-gemini-api-key  (optional — fallback used if missing)

# 4. Run database migration
# Open Supabase SQL Editor → paste and run migrations/001_initial_schema.sql

# 5. Start the API
uvicorn main:app --reload --port 8000
# → http://localhost:8000
# → http://localhost:8000/docs (Swagger UI)
```

---

## 8. How to Run Tests

```bash
cd opvia-api
source .venv/bin/activate

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test
pytest tests/test_redemption_service.py::test_picks_highest_value_affordable_option
```

Tests are pure unit tests — no Supabase or Gemini connection required.

---

## 9. Environment Variables

### Backend (`opvia-api/.env`)

| Variable | Required | Description |
|---|---|---|
| `SUPABASE_URL` | Yes | Your Supabase project URL |
| `SUPABASE_SERVICE_KEY` | Yes | Service-role key (not anon key) |
| `GEMINI_API_KEY` | No | Gemini API key — if omitted, deterministic fallback is used |

### Frontend (`opvia-ui/.env.local`)

| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | Yes | Base URL of the FastAPI backend (e.g. `http://localhost:8000`) |
