# AIVOA Customer Complaint Management System

An AI-powered Customer Complaint Management System for API & FDF pharmaceutical
manufacturing, built for the AIVOA Round 1 Full Stack Developer assessment.

Reviewers hit for time: read **"A note on the Groq models"** below before running
this - it explains a config change you may need to make.

## Contents

- [What's implemented](#whats-implemented)
- [A note on the Groq models](#a-note-on-the-groq-models)
- [Architecture](#architecture)
- [Quick start (Docker)](#quick-start-docker)
- [Manual setup](#manual-setup)
- [Trying it out](#trying-it-out-with-the-sample-data)
- [API reference](#api-reference)
- [How the LangGraph pipeline works](#how-the-langgraph-pipeline-works)
- [Key design decisions](#key-design-decisions)
- [Tests](#tests)
- [Known limitations & possible extensions](#known-limitations--possible-extensions)
- [Suggested demo video outline](#suggested-demo-video-outline)

## What's implemented

Core workflow (from the demo video / reference UI):

- Two-panel complaint intake screen - structured form on the left, AI assistant on the right
- Drag-and-drop or paste-text intake, with AI extraction populating the form automatically
- Supported input formats: PDF, DOCX, TXT, EML
- A conversational assistant ("Ask me anything about this complaint") with per-session memory
- A complaints dashboard and a per-complaint detail view

Bonus AI features (all six from the brief, each a LangGraph node backed by Groq):

| Feature | Where it runs |
|---|---|
| Complaint Completeness Checker | During intake, right after extraction |
| AI Risk Classification (severity + priority) | During intake, gated on completeness |
| Duplicate Complaint Detection | On demand, from the complaint detail page |
| Root Cause Recommendation | On demand, from the complaint detail page |
| CAPA Recommendation | On demand, from the complaint detail page |
| Complaint Summary | On demand, from the complaint detail page |

## A note on the Groq models

The brief specifies `llama-3.1-8b-instant` and `llama-3.1-8b-instant`. While building
this, I checked Groq's current model status and found **both models have since
been deprecated by Groq** (`llama-3.1-8b-instant` in August 2025, `llama-3.3-70b-versatile`
announced June 17, 2026), with a shutdown window around August 2026. Depending on
exactly when you run this, they may already be returning a "model decommissioned"
error.

Rather than hard-code models that might not work by the time this is reviewed,
every model name is a config value (`GROQ_MODEL_FAST`, `GROQ_MODEL_REASONING` in
`.env`). It's set to the assessment's exact spec by default. **If you get a
decommissioned-model error**, swap `backend/.env` to Groq's current recommended
replacements:

```
GROQ_MODEL_FAST=openai/gpt-oss-20b
GROQ_MODEL_REASONING=openai/gpt-oss-120b
```

No code changes needed either way - see `backend/app/llm/client.py`.

## Architecture

```
┌──────────────────┐      REST/JSON       ┌───────────────────────┐
│  React + Redux    │ ───────────────────▶ │      FastAPI            │
│  (Vite, Tailwind)  │ ◀─────────────────── │                        │
└──────────────────┘                       │  ┌──────────────────┐  │
                                            │  │   LangGraph        │  │
                                            │  │  - intake_graph    │  │
                                            │  │  - analysis_graph  │  │
                                            │  │  - chat_graph      │  │
                                            │  └────────┬─────────┘  │
                                            │           │            │
                                            │           ▼            │
                                            │   ┌────────────────┐  │
                                            │   │  Groq (via       │  │
                                            │   │  langchain_groq) │  │
                                            │   └────────────────┘  │
                                            │                        │
                                            │   SQLAlchemy ──▶ Postgres │
                                            └───────────────────────┘
```

**Backend**: FastAPI + SQLAlchemy (Postgres or MySQL) + LangGraph + Groq
(`langchain_groq`).
**Frontend**: React 18, Redux Toolkit, React Router, Tailwind CSS, `lucide-react`.
**Fonts**: Inter (UI text, as specified) paired with JetBrains Mono for
batch/lot numbers and complaint IDs.

## Quick start (Docker)

Requires Docker and a [Groq API key](https://console.groq.com).

```bash
cp backend/.env.example backend/.env
# edit backend/.env and set GROQ_API_KEY

export GROQ_API_KEY=your-key-here   # or rely on backend/.env
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend docs (Swagger UI): http://localhost:8000/docs
- The backend seeds 7 realistic sample complaints on first boot (see
  `backend/app/seed.py`), so the dashboard isn't empty.

## Manual setup

**Backend**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set GROQ_API_KEY and DATABASE_URL

# needs a Postgres or MySQL instance reachable at DATABASE_URL
python -m app.seed
uvicorn app.main:app --reload
```

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env   # defaults to http://localhost:8000/api
npm run dev
```

## Trying it out with the sample data

`backend/sample_data/` has three fictional complaint documents written to
exercise different parts of the pipeline - paste their contents into "Paste
Complaint Text / Email" on the intake screen, or save one as a `.txt` and use
the drag-and-drop upload:

1. **`complaint_email_particulates.txt`** - a complete distributor email about
   particulate matter in a Paracetamol batch. The seed data includes a related
   prior complaint on the same batch, so after saving this one, running
   **Duplicate Complaint Detection** from the detail page should surface it.
2. **`complaint_letter_adverse_event.txt`** - a formal hospital letter
   reporting a suspected adverse reaction. Expect this one to classify as
   **Critical** severity / **High** priority.
3. **`complaint_portal_packaging.txt`** - a short, deliberately incomplete
   portal submission (no batch number, no quantity). This is meant to trigger
   the **Completeness Checker**'s gaps/clarifying-questions output and the
   completeness gate in `intake_graph`.

## API reference

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/complaints/extract` | Run `intake_graph` on pasted text |
| POST | `/api/complaints/parse-file` | Parse an uploaded file, then run `intake_graph` |
| POST | `/api/complaints` | Save a (reviewed) complaint |
| GET | `/api/complaints` | List complaints (`status`, `severity`, `q` filters) |
| GET | `/api/complaints/{id}` | Get one complaint |
| PUT | `/api/complaints/{id}` | Update a complaint |
| DELETE | `/api/complaints/{id}` | Delete a complaint |
| POST | `/api/complaints/{id}/analyze` | Run `analysis_graph` (duplicates, root cause, CAPA, summary) |
| POST | `/api/chat` | Message the AI assistant |
| GET | `/api/health` | Health check + current model config |

Full interactive docs at `/docs` once the backend is running.

## How the LangGraph pipeline works

Three separate graphs, each demonstrating a different LangGraph capability:

**`intake_graph`** (`app/agents/graph.py`) - runs while the form is being filled in:

```
START → extract_fields → check_completeness ─┬─▶ classify_risk → END
                                               └─▶ END  (if completeness score
                                                          is below threshold)
```

`extract_fields` and `check_completeness` use the "fast" model; `classify_risk`
uses the "reasoning" model. The conditional edge means a complaint with almost
no usable information doesn't get a confident-looking severity guess - it stops
and returns clarifying questions instead. Threshold is configurable
(`COMPLETENESS_GATE_THRESHOLD`).

**`analysis_graph`** - runs on-demand against a saved complaint:

```
START → detect_duplicates → suggest_root_cause → recommend_capa → generate_summary → END
```

Linear by design: `recommend_capa` genuinely depends on `suggest_root_cause`'s
output being in state already, and `generate_summary` pulls from all three.
(Parallelizing `detect_duplicates` / `suggest_root_cause`, which don't depend
on each other, is a reasonable next step - see below.)

**`chat_graph`** (`app/agents/chat_graph.py`) - the assistant panel's Q&A, using
a LangGraph checkpointer (`InMemorySaver`) keyed by a client-generated
`thread_id` so it remembers earlier turns in the same conversation.

Every node prompts for strict JSON and parses it defensively
(`app/llm/client.py:generate_json`) with one retry-and-repair pass, rather than
relying on `.with_structured_output()` - Groq's strict structured-output
support currently only covers the `openai/gpt-oss-*` models, and this needed to
work with whatever model is configured.

## Key design decisions

- **Two model sizes, matching the brief**: `llama-3.1-8b-instant`-class model for
  short/structured calls (extraction, completeness, summary), `llama-3.3-70b-versatile`-class
  for calls that benefit from more reasoning (risk classification, root cause,
  CAPA).
- **Postgres by default, MySQL supported**: models use only generic SQLAlchemy
  column types (including a `values_callable` fix so enum columns store the
  human-readable value, not the Python member name), so either works via
  `DATABASE_URL` alone.
- **Two-phase AI**: extraction/completeness/classification happen at intake
  time (before the record exists); duplicate/root-cause/CAPA/summary run
  afterward, against a saved record, since duplicate detection specifically
  needs other rows to compare against.
- **Defensive JSON parsing over structured-output APIs**: see above - this
  keeps the pipeline working regardless of which Groq model ends up configured.
- **AI-filled field tracking**: the frontend remembers which fields came from
  extraction (`aiFilledFields` in `intakeSlice`) so the form can visually
  distinguish them, and a field "graduates" to manually-edited the moment the
  reviewer changes it.

## Tests

Backend: `cd backend && pytest`. The LLM is mocked (`tests/conftest.py`) so
the suite runs without a Groq key - it covers the health check, full complaint
CRUD, the extract/analyze/chat endpoints, and the enum storage fix.

Frontend: no automated suite is included (kept in scope for a Round 1
assessment), but every page and the two data-heavy detail components were
render-tested against both empty and fully-populated mock state while
building this - see "Possible extensions" below.

## Known limitations & possible extensions

- No OCR - matches the brief ("production-grade OCR or document parsing is not
  required"). Scanned/image-only PDFs won't extract text.
- Chat memory (`InMemorySaver`) is process-local; a restart clears it. A
  Postgres-backed checkpointer is a drop-in swap.
- No auth - out of scope for this assessment.
- `analysis_graph`'s two independent first steps could run in parallel instead
  of sequentially.
- A real frontend test suite (Vitest + Testing Library) would be the next
  addition.
- DB schema uses `Base.metadata.create_all` rather than Alembic migrations -
  fine here, not for production.

## Suggested demo video outline

(For the 10-15 minute submission video.)

1. Frontend workflow: paste/upload a sample complaint → watch fields populate →
   review completeness/severity → save → view on dashboard.
2. Run AI Analysis on a saved complaint, walk through each of the four result
   panels.
3. Ask the assistant a couple of questions about the open complaint.
4. Code walkthrough: `app/agents/graph.py` and `app/agents/chat_graph.py` -
   explain the conditional edge and the checkpointer.
5. One node function end-to-end (e.g. `classify_risk`) - prompt, JSON parsing,
   enum normalization.
6. Mention the Groq model deprecation and how the config handles it.
