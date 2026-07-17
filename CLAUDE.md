# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

An AI-driven interview prep platform. Candidates upload a resume and/or job description; a LangGraph agent generates interview questions (from retrieved resume/JD content, live web research, and resume↔JD skill gaps), candidates answer them, and an LLM grades the answers. Employers can create shared assessments and review candidate results.

## Commands

### Running the full stack (Docker — primary way to run this project)
```bash
docker compose up --build
```
Requires a root `.env` with `SECRET_KEY`, `DATABASE_URL`, `GROQ_API_KEY`, `ANTHROPIC_API_KEY`, `TAVILY_API_KEY` (see Known issues — the checked-in `.env.example` is stale, don't trust it blindly). Services: `backend` (:8000), `frontend` (:3000), `mlflow` (:5000), `chroma` (:8001 external / 8000 internal), `redis` (:6379), `db`/CockroachDB (:26257 SQL, :8080 admin UI).

### Backend (`backend/`)
```bash
pip install -r requirements.txt        # local dev, outside Docker
uvicorn main:app --reload              # run API directly (needs Redis/CockroachDB/etc. reachable)
pytest                                  # run full test suite (config in pytest.ini: testpaths=tests)
pytest tests/test_grading.py::test_name  # run a single test
```
Tests run against an in-memory SQLite DB (`tests/conftest.py`) and mock all LLM calls — no external services (CockroachDB, Redis, Groq, Gemini, vector stores) are needed to run the suite.

### Frontend (`frontend/`)
```bash
npm install
npm run dev       # Vite dev server on :5173, proxies /api -> http://localhost:8000
npm run build
npm run preview
```
There is no `lint` or `test` script configured (no ESLint/Vitest setup present despite the devcontainer installing the ESLint extension).

## Architecture

### Backend layering
`app/api/routes` (thin FastAPI routers) → `app/controllers` (business logic) → `app/repositories` (SQLAlchemy queries) → `app/models` (ORM) / `app/schemas` (Pydantic). All routes are under `/api/v1` except `GET /health`. Routers: `auth`, `interview`, `employer` (all endpoints gated by a `require_employer` role dependency), `settings` (runtime vector-store toggle).

Core models (`app/models/user.py`): `User` (candidate/employer role), `Document`, `InterviewSession` (status state machine: `uploading → analyzing → generating → ready/error`), `Question`, `Attempt`/`AttemptAnswer`, `SessionParticipant`.

Auth is JWT access/refresh (`python-jose`, `passlib`/bcrypt), with a Redis-backed blacklist for logout. DB is CockroachDB via SQLAlchemy (`sqlalchemy-cockroachdb`); tables are created directly from models at app startup (`Base.metadata.create_all`) — `alembic` is a dependency but check whether migrations are actually wired up before assuming they run.

### Agent pipeline (`backend/agent/`) — LangGraph state machine
This is the core of the app. `agent/graph.py` builds a `StateGraph` over `InterviewState` (`agent/state.py`):
```
START → analyzer → planner → {rag_node, web_node, gap_node}  (parallel fan-out)
                                  → deduplicator (fan-in) → critic
critic --(score ≥ 7 OR retries exhausted)--> finalizer → END
critic --(score < 7, retries < 2)--> planner   (loop back and regenerate)
```
- `analyzer` — Groq LLM extracts `{role, level, skills, tech_stack, gaps}` from resume/JD text.
- `planner` — deterministic (non-LLM) heuristic that decides how many questions to pull from each source; increases counts on retry.
- `rag_node` / `web_node` / `gap_node` run in parallel: RAG uses the `faiss_search` tool scoped to the session's `document_ids`; web uses the `web_search` tool (Tavily, degrades to `[]` if `TAVILY_API_KEY` is unset); gap only runs when both a resume and JD were uploaded and skill gaps were found. All three call the shared `generate_questions()` (Gemini, structured output).
- `deduplicator` — exact-text dedup, then semantic dedup via MiniLM embedding cosine similarity (> 0.88 dropped).
- `critic` — Groq LLM scores the question set 1-10; defaults to accepting (score 7.0) if the LLM call itself fails.
- `finalizer` — persists `Question` rows (deletes any prior questions for the session first, so reruns are safe), marks the session `ready`.

`run_agent()` is invoked from `interview_controller.py` inside a FastAPI `BackgroundTask` after `POST /api/v1/interview/generate/{session_id}`, with `recursion_limit=50`. Every node and the root graph run are wrapped in `@mlflow.trace(...)` spans (autolog is also enabled for langchain/groq/gemini in `main.py`) — MLflow here is purely for tracing/observability, not for metric/param logging.

LLM wrappers live in `app/services/llm.py`: Groq for extraction/critique/grading, Claude (Anthropic SDK) for question generation, via thin `groq_json()`/`claude_structured()` helpers. Provider models are env-configurable through `app/core/config.py` (`GROQ_MODEL`, default `llama-3.3-70b-versatile`; `ANTHROPIC_MODEL`, default `claude-opus-4-8`). `claude_structured()` uses `client.messages.parse()` with a Pydantic schema — no sampling params (rejected on current Claude models) and no `thinking` config (omitted so any model tier can be set via env).

### Vector store abstraction
Backend supports three interchangeable vector store backends behind `app/services/vectors.py`, selected by `VECTOR_STORE` env var (`faiss` | `chroma` | `s3`) — note the docker-compose comment only mentions faiss/s3, but `chroma` is a real third option backed by the `chroma` container. The active backend can also be flipped at runtime (no restart) via `POST /api/v1/settings/vector-store/{mode}`; this override is in-memory only (`app/core/runtime_settings.py`) and resets on process restart.
- `faiss_service.py` — local `IndexFlatIP`, pickled to disk.
- `chroma_service.py` — talks to the separate `chroma` container over REST.
- `s3_vectors_service.py` — AWS S3 Vectors via boto3, auto-provisions bucket/index.

All three share the same MiniLM (`all-MiniLM-L6-v2`, 384-dim) embedding model, also reused by the agent's semantic deduplication step.

Note: `chromadb` is deliberately **not** in `requirements.txt` — it pins a `protobuf`/`tokenizers` range that conflicts with `google-generativeai`/`sentence-transformers`. Chroma is only ever accessed via its REST API over `httpx`.

### Frontend (`frontend/src/`)
React 18 + Vite + React Router v6 + Zustand (with `persist` for auth) + Tailwind. Flat `pages/` per route (`DashboardPage`, `InterviewPage`, `EmployerDashboard`, `JoinPage`, etc.), `components/layout` + `components/ui` + a few flat shared components, `store/` (Zustand), `api/` (per-domain axios wrappers), `utils/`.

`api/axios.js` is the single shared client (`baseURL: '/api/v1'`). Its response interceptor implements silent JWT refresh: on 401/403 it queues concurrent failed requests, performs one refresh call, replays the queue on success, or logs out and hard-redirects to `/login` on failure.

## Known inconsistencies (don't trust these without checking first)
- **`frontend/README.md` is stale** — it describes an older/different app ("DocQA" document Q&A chat with SSE streaming, MCQ/checkbox question types) that doesn't match the current `src/` code at all. Don't use it as a source of truth for frontend structure or features.
- **Root `.env.example` is stale** — references vars (`S3_BUCKET_NAME`, OpenSearch) that don't exist in `app/core/config.py`'s actual `Settings`. Regenerate it from `config.py` rather than trusting it.
- **`frontend/docker-compose.yml` is a leftover/dead file** — references a different image and env vars (`docqa-backend:latest`, `JWT_SECRET`, `GOOGLE_API_KEY`, `OPENSEARCH_ENDPOINT`) inconsistent with the real backend. The root `docker-compose.yml` is the one actually used.
- `nginx.conf`'s SSE-oriented proxy settings (`proxy_buffering off`, 300s read timeout) don't correspond to any current SSE endpoint in the backend — likely inherited from the same earlier app version as the stale README.
