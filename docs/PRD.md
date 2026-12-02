# PRD: Carbon Arc Task Manager

| | |
|---|---|
| Status | Draft for Jordan's review |
| Date | 2026-12-02 |
| Time box | ~2 hours total (started ~11:03 AM PT) |
| Process | AI-DLC `poc` scope: intent → requirements (this doc) → code generation → build and test |

---

## 1. Intent

Build a small, working, end-to-end task manager that shows how I structure a backend, a frontend and their packaging, not how much I can polish. A reviewer should be able to clone the repo, run `docker-compose up --build`, and use the app at `http://localhost:3000` within a couple of minutes, with the API at `http://localhost:5000` behaving exactly like the sample `curl` calls in the brief.

### 1.1 Goals
- G1. Meet every minimum requirement in the brief, verifiably (each one maps to a test or a manual check in §7).
- G2. Make the API predictable: one task shape, one error shape, correct status codes.
- G3. Keep the code easy to read and easy to extend (the storage can be swapped without touching routes).
- G4. Leave a clear trail of decisions and trade-offs (`docs/DECISIONS.md`) that I can defend.

### 1.2 Non-goals
- Persistence across restarts (the brief says in-memory is fine).
- Authentication, users, multi-tenancy.
- Production deployment, CI/CD, observability stacks.
- Visual polish beyond clean, minimal, accessible styling.

### 1.3 Users
- **Reviewer (primary):** runs the app with one command, clicks through the UI, hits the API with `curl`, reads the code and README.
- **End user (notional):** someone keeping a short to-do list in a browser.

---

## 2. Scope at a glance

| Component | In scope |
|---|---|
| `backend/` | Flask app, in-memory store behind a small interface, 5 required routes, validation, JSON errors, pytest tests, Dockerfile |
| `frontend/` | React app: list, add form, complete and delete buttons, stats panel, loading and error states, Dockerfile |
| Root | `docker-compose.yml`, `README.md` (run instructions, assumptions, 3 answers), `docs/` |

---

## 3. Functional requirements

Priority: **P0** = required by the brief, **P1** = strongly expected / cheap quality, **P2** = nice-to-have (see §5).

### 3.1 Data model

**FR-1 (P0) Task shape.** Every task returned by the API is JSON:

```json
{ "id": 1, "title": "Write report", "completed": false, "created_at": "2026-12-02T19:30:00Z" }
```

- `id`: integer, assigned by the server, auto-incrementing from 1, never reused after delete within a process lifetime.
- `title`: string, trimmed of surrounding whitespace.
- `completed`: boolean, `false` on create.
- `created_at`: ISO-8601 UTC string, set by the server. (Additive field; the brief's three fields are unchanged. Lets the UI sort and gives tests a stable order.)

### 3.2 Backend API (base URL `http://localhost:5000`)

**FR-2 (P0) List tasks** `GET /tasks`
- 200 with a JSON array of tasks, ordered by `id` ascending (creation order).
- Empty store returns `[]`.

**FR-3 (P0) Create task** `POST /tasks`
- Body: `{"title": "<string>"}` with `Content-Type: application/json`.
- 201 with the created task. `Location: /tasks/<id>` header.
- Validation (400 with the error shape in FR-8):
  - Body missing, not JSON, or not a JSON object → `400 invalid_json`.
  - `title` missing → `400 validation_error`, `field: "title"`.
  - `title` not a string → `400 validation_error`.
  - `title` empty or whitespace only after trimming → `400 validation_error`.
  - `title` longer than 200 characters after trimming → `400 validation_error`.
- Unknown extra fields are ignored (lenient input, strict output).
- Client-supplied `id` or `completed` are ignored; the server owns them.

**FR-4 (P0) Complete task** `PUT /tasks/<id>/complete`
- 200 with the updated task, `completed: true`.
- Idempotent: completing an already completed task returns 200 with the same task.
- `<id>` not an integer → 404 (Flask's `<int:id>` converter does not match) with the JSON error shape.
- Unknown id → `404 not_found`.
- No request body required; any body is ignored.

**FR-5 (P0) Delete task** `DELETE /tasks/<id>`
- 204 No Content on success.
- Unknown id → `404 not_found` (deleting twice returns 404 the second time; see DECISIONS for 204-vs-404 trade-off).

**FR-6 (P0) Stats** `GET /tasks/stats`
- 200 with `{"total": n, "completed": c, "pending": p}` where `total = completed + pending`.
- Computed from the store on each request (no cached counters to drift).
- Route must not be shadowed by `/tasks/<id>` (it is not, because ids are `<int:...>`).

**FR-7 (P1) Health** `GET /health`
- 200 `{"status": "ok"}`. Used by the compose healthcheck so the frontend waits for a live API.

**FR-8 (P0) Error shape.** Every error response, including Flask's own 404/405/500, is JSON:

```json
{ "error": { "code": "not_found", "message": "Task 42 not found" } }
```

Validation errors add `"field": "title"`. Codes used: `invalid_json` (400), `validation_error` (400), `not_found` (404), `method_not_allowed` (405), `unsupported_media_type` (415, if body is not JSON content type), `internal_error` (500, no stack trace leaked).

**FR-9 (P1) CORS / cross-origin.** The browser UI on port 3000 can call the API (mechanism is an open decision, see §6 D-3).

### 3.3 Frontend (http://localhost:3000)

**FR-10 (P0) Task list.** Shows every task with its title and a clear completion status (checkbox-style indicator plus strikethrough text for completed). Empty state message when there are no tasks.

**FR-11 (P0) Add form.** Text input plus "Add" button. Submits on Enter. Trims input; button disabled while the input is blank or a request is in flight. Clears the input on success and keeps focus for fast entry. Shows the server's validation message if the API rejects it (for example, too long).

**FR-12 (P0) Complete button** on each pending task. Completed tasks show the status instead of the button (or a disabled button).

**FR-13 (P0) Delete button** on each task.

**FR-14 (P0) Stats panel.** Visible section with Total, Completed, Pending. Always matches the list after any action.

**FR-15 (P1) Loading and error states.** Initial load indicator. If the API is unreachable or returns an error, show a dismissible, human-readable banner (not a silent failure or a console-only error). The UI stays usable after an error.

**FR-16 (P0) Uses the HTTP API.** All state comes from the backend; the UI keeps no tasks of its own beyond a render cache. Reloading the page shows the same data.

### 3.4 Packaging

**FR-17 (P0)** `backend/Dockerfile` builds and runs the Flask API, exposed on 5000.
**FR-18 (P0)** `frontend/Dockerfile` builds and serves the React app, exposed on 3000.
**FR-19 (P0)** Root `docker-compose.yml` builds both services, wires the frontend to the backend, and the whole app starts with `docker-compose up --build` (also works with `docker compose`).

### 3.5 Documentation

**FR-20 (P0)** `README.md` covers: how to build and run (Docker and local), API reference with the sample `curl` calls, assumptions and simplifications, and answers to: how API errors are handled, what tests I'd write with more time, what I'd improve with an extra hour.
**FR-21 (P1)** `docs/DECISIONS.md` lists each decision, the options, the trade-offs and the choice.

---

## 4. Non-functional requirements

| ID | Area | Requirement | How it's verified |
|---|---|---|---|
| NFR-1 | Runability | Fresh clone to working app with one command: `docker-compose up --build`. No host Python or Node required. | Manual run; compose file review |
| NFR-2 | Startup | Both containers healthy within ~60 s on a warm Docker cache. Frontend container starts after the API healthcheck passes. | `docker compose ps` shows healthy |
| NFR-3 | Correctness | Store operations are thread-safe (a `threading.Lock` guards the dict and id counter), so concurrent requests can't create duplicate ids or lost updates. | Code review; unit test on store |
| NFR-4 | API consistency | 100% of responses are JSON with `Content-Type: application/json` (except 204). Status codes follow REST conventions (201 create, 204 delete, 400/404/405). | pytest |
| NFR-5 | Security (baseline) | No stack traces or internals in error responses. Input length bounded (title ≤ 200 chars; request body capped via `MAX_CONTENT_LENGTH`, e.g. 16 KB). React escapes output by default, so titles can't inject HTML. Containers run as non-root where cheap. Debug mode off in Docker. | pytest for 500 shape and length; Dockerfile review |
| NFR-6 | Maintainability | Routes depend on a `TaskStore` interface, not a dict. Swapping to SQLite/Postgres means a new store class, no route changes. App factory (`create_app()`) so tests get a fresh, isolated app. | Code structure |
| NFR-7 | Testability | pytest suite runs in under 5 s with no network and no Docker: `cd backend && pytest`. Covers happy paths and every error case in FR-3 to FR-6 and FR-8. | CI-less local run |
| NFR-8 | Performance | Not a goal beyond "instant" at demo scale: each request is O(n) at worst over an in-memory dict; fine for thousands of tasks. | n/a |
| NFR-9 | Usability and accessibility | Minimal styling, readable at mobile and desktop widths. Form input has a label; buttons have accessible names ("Complete 'Write report'"); status is conveyed by text, not color alone. Keyboard-only use works. | Manual check |
| NFR-10 | Configuration | API URL and ports come from environment variables with sensible defaults; nothing hard-coded to `localhost` inside containers. | Compose file review |
| NFR-11 | Reproducibility | Pinned base images (e.g. `python:3.12-slim`, `node:20-alpine`) and pinned dependency versions (`requirements.txt`, `package-lock.json`). | File review |
| NFR-12 | Data lifetime | Data lives only for the life of the backend process; restarting the container clears it. Documented as an assumption. | README |

---

## 5. Nice-to-have requirements (time permitting)

Ordered by value per minute. Each is independent, so we can stop anywhere.

| # | Feature | Value | Est. | Notes |
|---|---|---|---|---|
| N-1 | **Undo complete** (`PUT /tasks/<id>/incomplete` or a toggle) | Real-world need; shows API design thinking | 10 min | Keep `/complete` exactly as specified; add a sibling route rather than changing it |
| N-2 | **Filters** All / Active / Completed in the UI | Common UX, client-only | 10 min | Could also be `GET /tasks?completed=true` server-side |
| N-3 | **Optimistic UI with rollback** | Snappy feel; shows state-management maturity | 15 min | Roll back and show the error banner if the API fails |
| N-4 | **Edit title** `PATCH /tasks/<id>` | Completes CRUD | 15 min | Same validation as create |
| N-5 | **Frontend tests** (Vitest + Testing Library) for the add flow and stats | Shows testing beyond the API | 15 min | |
| N-6 | **Multi-stage nginx build** for the frontend | Production-like, small image | 15 min | Ties to decision D-3 |
| N-7 | **Pluggable SQLite store** via env var `STORE=sqlite` | Proves the store interface pays off; data survives restarts | 20 min | |
| N-8 | **GitHub Actions CI** running pytest | Signals good habits | 10 min | |
| N-9 | Request logging with request ids | Operability | 10 min | |
| N-10 | OpenAPI spec (`docs/openapi.yaml`) | API contract for reviewers | 15 min | |

Recommendation: N-1, N-2 and N-3 if time allows, since reviewers see them immediately in the UI.

---

## 6. Open decisions (need Jordan's call)

Full trade-offs in `docs/DECISIONS.md`. Recommendation in **bold**.

| ID | Decision | Options | Recommendation |
|---|---|---|---|
| D-1 | React tooling | **Vite** / Create React App | Vite: CRA is deprecated (React docs no longer recommend it), Vite builds in seconds |
| D-2 | Stats in the UI | **Refetch `/tasks/stats` after each change** / compute on client | Refetch: server is the single source of truth, and it exercises the stats endpoint the brief asks for |
| D-3 | How the browser reaches the API | **Flask CORS for `http://localhost:3000`, UI calls `http://localhost:5000`** / dev-server proxy / nginx serving the build and proxying `/api` | CORS: explicit, matches the brief's ports, works the same in and out of Docker, fewest moving parts |
| D-4 | Frontend container | **Vite dev server** / nginx serving a static build | Dev server for speed now; nginx is N-6 |
| D-5 | Delete of a missing id | **404** / idempotent 204 | 404: the brief explicitly says "404 on missing ID" |
| D-6 | Language for the UI | **JavaScript (JSX)** / TypeScript | JS: brief says JavaScript, fewer files in 2 hours; TS mentioned as an improvement |

---

## 7. Acceptance criteria (traceability)

| Requirement | Check |
|---|---|
| FR-2 to FR-6 | pytest happy-path test per route; sample `curl` calls from the brief all succeed against the running compose stack |
| FR-3 validation | pytest: missing title, empty, whitespace, non-string, too long, non-JSON body |
| FR-4, FR-5 404s | pytest: unknown id for complete and delete |
| FR-8 | pytest: every error response has `error.code` and `error.message`; unknown route and wrong method return JSON |
| FR-10 to FR-16 | Manual click-through in browser at :3000: add, complete, delete, stats update, API-down banner |
| FR-17 to FR-19, NFR-1 | `docker-compose up --build` from a clean clone |
| FR-20 | README review |

---

## 8. Assumptions

- A1. Single process, in-memory; data resets on restart (brief allows it).
- A2. Integer ids are fine and match the sample `curl` (`/tasks/1`).
- A3. "Complete" is one-way in the required API; undo is an addition (N-1), not a change.
- A4. Reviewers run Docker Desktop or Docker Engine with Compose v2; `docker-compose` v1 syntax still works with the file.
- A5. Ports 3000 and 5000 are free on the host. (macOS AirPlay Receiver uses 5000; README notes how to free it.)

## 9. Risks

| Risk | Mitigation |
|---|---|
| Port 5000 taken on macOS by AirPlay | README note; port is configurable via env |
| Frontend can't reach backend inside Docker | Browser calls the host-mapped port (`localhost:5000`), not the service name; CORS allows `localhost:3000` |
| Running out of the 2-hour box | P0 first, nice-to-haves strictly ordered and independent |

## 10. Build plan (time boxes)

| Step | Budget |
|---|---|
| PRD and decisions (this doc) | 15 min |
| Backend + tests | 30 min |
| Frontend | 30 min |
| Docker + compose + smoke test | 15 min |
| README | 10 min |
| Nice-to-haves | remaining |
