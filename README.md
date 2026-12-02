# Carbon Arc Task Manager

A small task manager: a Flask REST API with an in-memory store, a React (Vite) UI, and Docker Compose to run both.

![UI screenshot](docs/screenshot.png)

- Requirements: [`docs/PRD.md`](docs/PRD.md) (functional, non-functional, nice-to-have)
- Decisions and trade-offs: [`docs/DECISIONS.md`](docs/DECISIONS.md)

## Run it

```bash
docker-compose up --build      # or: docker compose up --build
```

- UI: http://localhost:3000
- API: http://localhost:5000

The frontend waits for the API's health check before starting. If port 5000 is taken (on macOS, AirPlay Receiver uses it), pick other ports: `BACKEND_PORT=5001 FRONTEND_PORT=3001 docker-compose up --build`.

### Run without Docker

```bash
# API
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python wsgi.py                 # http://localhost:5000

# UI (second terminal)
cd frontend
npm install
npm run dev                    # http://localhost:3000
```

### Tests

```bash
cd backend && pytest           # 27 tests, < 1 s, no Docker or network needed
```

## API

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/tasks` | 200, array of tasks (by id) | |
| POST | `/tasks` | 201, the task, `Location` header | 400 `invalid_json` / `validation_error`, 413, 415 |
| PUT | `/tasks/<id>/complete` | 200, the task (idempotent) | 404 `not_found` |
| DELETE | `/tasks/<id>` | 204 | 404 `not_found` |
| GET | `/tasks/stats` | 200, `{"total", "completed", "pending"}` | |
| GET | `/health` | 200, `{"status": "ok"}` | |

Task: `{"id": 1, "title": "Write report", "completed": false, "created_at": "2026-12-02T19:12:01Z"}`

Error (every failure, including unknown routes and wrong methods):

```json
{ "error": { "code": "validation_error", "message": "'title' is required", "field": "title" } }
```

```bash
curl -X POST http://localhost:5000/tasks -H "Content-Type: application/json" -d '{"title": "Write report"}'
curl http://localhost:5000/tasks
curl -X PUT http://localhost:5000/tasks/1/complete
curl -X DELETE http://localhost:5000/tasks/1
curl http://localhost:5000/tasks/stats
```

## Structure

```
backend/
  app/__init__.py   create_app() factory: config, CORS, error handlers, routes
  app/routes.py     the HTTP layer: parse, validate, call the store, shape responses
  app/store.py      TaskStore interface + InMemoryTaskStore (dict + lock)
  app/errors.py     ApiError and the single JSON error shape
  tests/            pytest API and store tests
frontend/
  src/api.js        fetch wrapper; turns API errors into readable messages
  src/App.jsx       state, refresh-after-mutation, error banner
  src/components/   AddTaskForm, TaskList, StatsPanel, ErrorBanner
docker-compose.yml
```

## Assumptions and simplifications

- **In-memory storage.** Data lives as long as the backend process; restarting the container clears it. Gunicorn runs **one worker process** with 4 threads, because each process would otherwise have its own copy of the data. A lock in the store makes the threads safe.
- **Integer ids**, auto-incremented and never reused after a delete, matching `/tasks/1` in the brief.
- **`created_at`** is added to each task (the three required fields are unchanged), for stable ordering.
- **Titles** are trimmed and must be 1 to 200 characters. Unknown request fields are ignored; `id` and `completed` sent on create are ignored because the server owns them.
- **Complete is one-way**, as specified. Completing twice returns 200 (idempotent). Deleting a missing id returns 404, as the brief asks.
- **The browser calls the API directly** at `http://localhost:5000`, with CORS allowing `http://localhost:3000`. The browser runs on the host, so it uses the host-mapped port, not the Docker service name.
- **The frontend container runs the Vite dev server.** Quick to set up; a production build would be served by nginx (see improvements).
- No auth, no persistence, no deployment; none were asked for.

## How did you handle API errors?

**Backend.** One error shape everywhere: `{"error": {"code", "message", "field"?}}`, with a stable machine-readable `code` and a human-readable `message`.
- Validation happens in the route layer before the store is touched. Bad input raises an `ApiError(status, code, message, field)`, and one Flask error handler turns it into JSON.
- Flask's own errors (unknown route 404, wrong method 405, oversized body 413, wrong content type 415) go through a second handler, so clients never get an HTML error page.
- Anything unexpected is logged with its stack trace on the server and returned as a generic `500 internal_error`, so no internals leak.
- Status codes follow REST conventions: 201 create, 204 delete, 400 bad input, 404 unknown id, 405, 413, 415.

**Frontend.** `api.js` turns every non-2xx response into an `Error` carrying the server's `message`, and a network failure into "Can't reach the API at …". The UI shows it in a dismissible banner and stays usable. If adding a task fails, the typed text is kept so the user can fix it. Buttons are disabled while their request is in flight to prevent double submits.

## What tests would you write with more time?

- **Frontend component tests** (Vitest + Testing Library): add flow, blank input disabled, error banner on a failed request, stats match the list.
- **End-to-end tests** (Playwright) against `docker compose up`: add, complete, delete, and the API-down banner.
- **Contract tests**: an OpenAPI spec, with responses validated against it in pytest so the API and the docs can't drift.
- **Concurrency tests over HTTP**: many parallel creates and deletes against gunicorn, checking ids are unique and stats add up.
- **Property-based tests** (Hypothesis) for title validation: any string either creates a task with the trimmed title or gets a 400, never a 500.
- **Store contract tests** run against every `TaskStore` implementation, so a future SQLite store passes the same suite.

## What would you improve with 1 extra hour?

1. **Undo complete** (`PUT /tasks/<id>/incomplete`) and **All / Active / Completed filters**, the most visible gaps for a real user.
2. **Production frontend image**: a multi-stage build served by nginx, which also proxies `/api` to the backend, removing CORS and the dev server.
3. **Optimistic updates with rollback** so the UI feels instant, with the existing banner on failure.
4. **A SQLite `TaskStore`** behind an env var, so data survives restarts (the interface is already in place).
5. **CI** (GitHub Actions) running pytest and a frontend build on every push.
6. TypeScript for the frontend, to type the API shapes.

## How this was built

I used AI assistance with a structured process (AI-DLC, "poc" path): write the requirements first ([PRD](docs/PRD.md)), record each decision with its trade-offs ([DECISIONS](docs/DECISIONS.md)), then generate code and verify it with tests and a manual click-through.
