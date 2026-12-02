# Decisions log

Every choice made while building this, with the options and trade-offs. Status: **Decided** (Jordan chose), **Proposed** (recommended, awaiting Jordan), **Applied** (done as recommended, easy to reverse).

---

## P-1. Process: AI-DLC `poc` scope — Decided (Jordan)

**Choice:** run the lightest AI-DLC path: intent → requirements → code generation → build and test, at minimal depth.
**Why:** a 2-hour box can't absorb the full lifecycle's approval gates and design documents. `poc` keeps a requirements trail (the PRD) and tests.
**Gave up:** formal domain model, NFR design and contract documents. The PRD's NFR table and API section cover the essentials.

## P-2. Process: AI-DLC stages followed by hand in the cloud session — Proposed

**What happened:** the AI-DLC engine refused to start because Claude Code's project hooks were not loaded in the cloud session (it started outside the repo folder). Hooks can only load when Claude Code starts inside the project, so this session can't fix it.
**Choice made to keep moving:** follow the same `poc` stages by hand and keep the artifacts in `docs/` (PRD = requirements stage; DECISIONS = decision trail; code + tests = code generation and build-and-test).
**Trade-off:** we lose the engine's audit log and gate enforcement; we keep the structure and the paper trail. Alternative: restart Claude Code inside the repo folder (on the laptop or a new cloud session) and run `/aidlc --scope poc` there, which costs setup time in a 2-hour box.

---

## D-1. React tooling: Vite vs Create React App — Proposed: Vite

| | Vite | CRA |
|---|---|---|
| Status | Actively maintained, React docs point to it | Deprecated by the React team (Feb 2025) |
| Speed | Dev server starts in < 1 s, build in seconds | Slow webpack builds |
| Familiarity | Very common now | Familiar to older reviewers |

**Why Vite:** current standard, faster, less config. **Cost:** env vars are `VITE_*` and read via `import.meta.env`, a small detail to explain.

## D-2. Stats: refetch vs compute on client — Proposed: refetch

- **Refetch `GET /tasks/stats` after each change:** one extra request per action; the server stays the single source of truth; exercises the endpoint the brief asks for.
- **Compute from the task list:** zero extra requests, but duplicates logic and could disagree with the server (for example, if another tab changed data).
**Why refetch:** correctness and showing the endpoint is used. At this scale, the extra request is free. Note: refetching list and stats together with `Promise.all` keeps them consistent.

## D-3. How the browser reaches the API — Proposed: CORS

| Option | Pros | Cons |
|---|---|---|
| **CORS in Flask** (allow `http://localhost:3000`), UI calls `http://localhost:5000` | Explicit, matches the brief's ports, same behaviour in and out of Docker, curl and UI hit the same URL | Must configure allowed origin; one more dependency (`flask-cors`) |
| Vite dev-server proxy (`/api` → `backend:5000`) | No CORS at all; same-origin | Only works with the dev server; hides the real topology; proxy config is in the frontend |
| nginx serves the build and proxies `/api` | Most production-like, tiny image | Most time; another config file to get right |

**Why CORS:** least magic and the easiest to explain. Important detail: the browser runs on the host, so the UI must call `localhost:5000` (the host-mapped port), not `http://backend:5000` (only resolvable inside the Docker network).

## D-4. Frontend container: dev server vs nginx — Proposed: Vite dev server (preview)

- **Dev server:** fastest to set up, hot reload. Not production-grade.
- **nginx multi-stage build:** small, production-like image; needs the API URL baked in at build time. Listed as nice-to-have N-6.

## D-5. Deleting a missing id: 404 vs 204 — Proposed: 404

The brief says "return ... 404 on missing ID". Strictly, DELETE is idempotent in *effect* either way; returning 404 tells the client the id was wrong, which is more useful here.

## D-6. JavaScript vs TypeScript — Proposed: JavaScript

The brief says "JavaScript frontend (React)". TS would add type safety for the API shape, at the cost of setup time; listed under "what I'd improve".

## D-7. Integer auto-increment ids — Applied

Matches the sample `curl` (`/tasks/1`). Ids are never reused after delete, so a stale client can't act on a different task by accident. Alternative: UUIDs (no guessing, safe across processes), but uglier URLs and unnecessary in one process.

## D-8. Store behind an interface, guarded by a lock — Applied

`TaskStore` (abstract) with `InMemoryTaskStore` (dict + `threading.Lock`). Flask's dev server and gunicorn can serve requests on several threads; the lock prevents duplicate ids and lost updates. Routes only see the interface, so a SQLite store is a new class, not a rewrite.

## D-9. App factory + blueprint — Applied

`create_app()` builds a fresh app with its own store, so each test is isolated with no global state to reset.

## D-10. Lenient input, strict output — Applied

Unknown request fields are ignored; client-sent `id`/`completed` on create are ignored (the server owns them). Response shape is fixed. Alternative: reject unknown fields with 400 (stricter, but more friction).

## D-11. Gunicorn with 1 worker, 4 threads — Applied

The store lives in process memory, so several worker processes would each hold different data (a task created on one wouldn't appear on another). One process with threads keeps a single store; the lock makes the threads safe. A shared database would lift this limit. Alternative: Flask's dev server (simpler, but warns it is not for production).

## D-12. Compose: health check gates the frontend — Applied

`backend` has a health check on `/health`; `frontend` uses `depends_on: condition: service_healthy`, so the UI never starts against an API that isn't up. Cost: a few seconds on startup.

## D-13. Ports configurable via env — Applied

`BACKEND_PORT` / `FRONTEND_PORT` default to 5000 / 3000 as the brief requires, but can be changed if a port is taken (macOS AirPlay uses 5000). CORS origin and the UI's API URL follow those variables automatically.
