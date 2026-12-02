# Carbon Arc Task Manager

A small task manager: a Flask REST API with an in-memory store, a React (Vite) UI, and Docker Compose to run both.

Beyond the brief: an important flag (★), due dates with overdue flags, Markdown descriptions, completed tasks archived (with restore), snooze (tomorrow / next week / pick a date; a recurring series stays on schedule), sorting, filters and search, stats broken down by importance, a date range (this week, last month, custom…) that scopes the lists and the stats, pagination, an Eisenhower (urgent / important) matrix view, recurring tasks (daily / weekly / monthly), and custom fields (your own key/value pairs per task, sortable and filterable).

![UI screenshot](docs/screenshot.png)

- Requirements: [`docs/PRD.md`](docs/PRD.md) (functional, non-functional, nice-to-have)
- Decisions and trade-offs: [`docs/DECISIONS.md`](docs/DECISIONS.md)
- Architecture map (modules, request flow, where each feature lives): [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- How AI-DLC was applied (stages, deviations, audit trail, test report): [`docs/AIDLC.md`](docs/AIDLC.md)

## Run it

```bash
docker-compose up --build      # or: docker compose up --build
```

- UI: http://localhost:3000
- API: http://localhost:5000

The frontend waits for the API's health check before starting.

Data is in memory by default (it resets when the backend restarts). To keep it across restarts, use the SQLite store: `STORE=sqlite docker-compose up --build` (stored in a Docker volume; `docker-compose down -v` clears it). If port 5000 is taken (on macOS, AirPlay Receiver uses it), pick other ports: `BACKEND_PORT=5001 FRONTEND_PORT=3001 docker-compose up --build`.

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
cd backend && pytest           # 242 tests (every API test runs on both stores), ~1.5 s
cd frontend && npm test        # 28 Vitest + Testing Library tests
```

## API

All the brief's routes and sample `curl` calls work unchanged; everything added is optional.

| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/tasks` | 200, array of tasks | 400 bad query param |
| POST | `/tasks` | 201, the task, `Location` header | 400 `invalid_json` / `validation_error`, 413, 415 |
| GET | `/tasks/<id>` | 200, the task | 404 |
| PATCH | `/tasks/<id>` | 200, the task (any of `title`, `description`, `important`, `due_date`, `recurrence`, `custom`; `null` clears the due date) | 400, 404 |
| PUT | `/tasks/<id>/snooze` | 200, the task, body `{"due_date": "YYYY-MM-DD"}`: moves this occurrence only; a recurring series keeps its `scheduled_date` | 400, 404 |
| PUT | `/tasks/<id>/complete` | 200, completes and archives (idempotent); for a recurring task also returns `next_task` | 404 |
| PUT | `/tasks/<id>/incomplete` | 200, restores from the archive | 404 |
| DELETE | `/tasks/<id>` | 204 | 404 |
| GET | `/tasks/stats` | 200, totals plus `overdue` and `by_importance` | |
| GET | `/health` | 200, `{"status": "ok"}` | |

`GET /tasks` query parameters (all optional): `status=all|active|archived` (default `all`, as the brief says "list all"), `important=true|false`, `overdue=true|false`, `due_before=YYYY-MM-DD`, `sort=created_at|due_date|important|title|custom:<name>`, `q=<text>` (title or any custom field value contains it, ignoring case), `custom_field=<name>` (has that field), `custom_value=<text>` (exact, case-insensitive), `order=asc|desc`, and a date range: `date_field=due_date|created_at|completed_at` (default `due_date`), `date_from=YYYY-MM-DD`, `date_to=YYYY-MM-DD` (inclusive), `utc_offset=<minutes east of UTC>` (so timestamps are compared as the caller's local day). `GET /tasks/stats` accepts the same date range; with no parameters both stay all-time. Every read accepts `today=YYYY-MM-DD` so "overdue" uses the caller's calendar day (the server falls back to its UTC date).

Task:

```json
{"id": 1, "title": "Write report", "completed": false, "description": "Draft **Q4**",
 "important": true, "due_date": "2026-12-05", "created_at": "2026-12-02T19:12:01Z",
 "completed_at": null, "overdue": false, "recurrence": null,
 "custom": {"client": "Acme", "estimate_hours": 6, "billable": true},
 "scheduled_date": "2026-12-05"}
```

Stats:

```json
{"total": 5, "completed": 1, "pending": 4, "overdue": 1,
 "by_importance": {"important": {"total": 2, "completed": 0, "pending": 2, "overdue": 1},
                   "not_important": {"total": 3, "completed": 1, "pending": 2, "overdue": 0}}}
```

Error (every failure, including unknown routes and wrong methods):

```json
{ "error": { "code": "validation_error", "message": "'important' must be true or false", "field": "important" } }
```

```bash
curl -X POST http://localhost:5000/tasks -H "Content-Type: application/json" -d '{"title": "Write report"}'
curl -X POST http://localhost:5000/tasks -H "Content-Type: application/json" -d '{"title": "Ship it", "important": true, "due_date": "2026-12-05"}'
curl http://localhost:5000/tasks
curl "http://localhost:5000/tasks?status=active&sort=due_date"
curl -X PUT http://localhost:5000/tasks/1/snooze -H "Content-Type: application/json" -d '{"due_date": "2026-12-09"}'
curl -X PUT http://localhost:5000/tasks/1/complete
curl -X DELETE http://localhost:5000/tasks/1
curl http://localhost:5000/tasks/stats
```

## Structure

```
backend/
  app/__init__.py   create_app() factory: config, CORS, error handlers, routes
  app/routes.py     the HTTP layer: parse, validate, call the store, shape responses
  app/validation.py request body and query-parameter validation
  app/queries.py    filtering, sorting and stats (pure functions)
  app/store.py      Task model, TaskStore interface + InMemoryTaskStore (dict + lock)
  app/sqlite_store.py  SqliteTaskStore (same interface, STORE=sqlite)
  app/errors.py     ApiError and the single JSON error shape
  tests/            pytest API and store tests
frontend/
  src/api.js        fetch wrapper; sends the local "today"; turns API errors into messages
  src/dates.js      local-date helpers, snooze presets, "due"/"overdue" labels
  src/App.jsx       state, refresh-after-mutation, archive toggle, list/matrix switch
  src/components/   AddTaskForm, TaskItem (snooze, edit), TaskList, MatrixView, CustomFieldsEditor,
                    StatsPanel, Toolbar, Markdown, ErrorBanner
docker-compose.yml
```

## Assumptions and simplifications

The main assumptions I made:

- **It's a personal task tracker, not a shared one.** I kept it lightweight on purpose. I'm not trying to rebuild Asana, so there are no users, no ownership or multiple owners, and no dependencies between people.
- **Due dates are fixed dates.** This is task management, not project management. There are no start and end dates, no task dependencies, no waterfalls and no Gantt charts. I treated it as a lightweight punch list, which is also why the Eisenhower matrix fits.
- **I didn't spend much time on the database, per the brief.** Data is in memory by default, and I added an optional SQLite store (`STORE=sqlite`) so it can survive restarts. Any SQL database (Postgres, MySQL, SQL Server and so on) would plug into the same store interface, so data doesn't have to live in memory and more people could use it later if I build out users and ownership.
- **It's built for a desktop web browser.** I didn't scope or test mobile views. A phone-ready, installable version is listed as a next step.

Smaller details:

- **In-memory storage by default.** Data lives as long as the backend process; restarting the container clears it. An optional SQLite store (`STORE=sqlite`) implements the same interface. Gunicorn runs **one worker process** with 4 threads, because each process would otherwise have its own copy of the data. A lock in the store makes the threads safe.
- **Integer ids**, auto-incremented and never reused after a delete, matching `/tasks/1` in the brief.
- **`created_at`** is added to each task (the three required fields are unchanged), for stable ordering.
- **Titles** are trimmed and must be 1 to 200 characters. Unknown request fields are ignored; `id` and `completed` sent on create are ignored because the server owns them.
- **Completing a task archives it.** It leaves the main list and appears under "Show completed", where it can be restored (`/incomplete`). Completing twice returns 200 and keeps the first `completed_at`. Deleting a missing id returns 404, as the brief asks.
- **Importance is a yes/no flag** (★, default no). An earlier version had four priority levels (P0 to P3); I simplified it to two so each task has one way to be important (the flag) and one way to be urgent (its due date). See DECISIONS D-23.
- **Due dates are calendar dates** (no time of day). Overdue means due before today and not completed. The UI sends the user's local date so this is right in their time zone.
- **Snooze** sets a new due date: Tomorrow, Next week (next Monday), or a picked date, computed in the browser's time zone. For a recurring task it moves only that occurrence: the next one still lands on the original schedule (a task due on the 1st, snoozed a week, comes back on the 1st). See D-28.
- **Descriptions are Markdown**, up to 2,000 characters, rendered with raw HTML ignored, so a description can't inject script.
- **Recurring tasks** (`daily`, `weekly`, `monthly`) need a due date. Completing one archives it and creates the next with the due date moved past today; monthly clamps to month end.
- **Custom fields:** up to 20 per task; names are lowercase `a-z`, `0-9`, `_` (up to 40 characters); values are text (up to 200), numbers or true/false. `PATCH` with `custom` replaces the whole set; `{}` clears it.
- **Pagination** happens in the browser (10 per page by default, up to 50) over the already filtered and sorted list; the matrix view isn't paged. **Date range** (Due / Created / Completed; All time, This week, Last week, This month, Last month or custom) applies to both lists and the stats; pending and overdue are as of today. See DECISIONS D-26.
- **Custom field sort:** numbers, then text, then true/false; tasks without the field last (D-27).
- **Matrix view:** important = starred; urgent = overdue or due within 2 days (derived from the due date, not stored).
- **The browser calls the API directly** at `http://localhost:5000`, with CORS allowing `http://localhost:3000`. The browser runs on the host, so it uses the host-mapped port, not the Docker service name.
- **The frontend container runs the Vite dev server.** Quick to set up; a production build would be served by nginx (see improvements).
- No auth and no deployment; neither was asked for.

## How did you handle API errors?

**Backend.** One error shape everywhere: `{"error": {"code", "message", "field"?}}`, with a stable machine-readable `code` and a human-readable `message`.
- Validation happens in the route layer before the store is touched. Bad input raises an `ApiError(status, code, message, field)`, and one Flask error handler turns it into JSON.
- Flask's own errors (unknown route 404, wrong method 405, oversized body 413, wrong content type 415) go through a second handler, so clients never get an HTML error page.
- Anything unexpected is logged with its stack trace on the server and returned as a generic `500 internal_error`, so no internals leak.
- Status codes follow REST conventions: 201 create, 204 delete, 400 bad input, 404 unknown id, 405, 413, 415.

**Validation errors name the field** (`"field": "important"`) and query parameters are validated too (`?sort=colour` is a 400, not silently ignored).

**Frontend.** `api.js` turns every non-2xx response into an `Error` carrying the server's `message`, and a network failure into "Can't reach the API at …". The UI shows it in a dismissible banner and stays usable. If adding a task fails, the typed text is kept so the user can fix it. Buttons are disabled while their request is in flight to prevent double submits.

## What tests would you write with more time?

- **More frontend tests**: the App-level flow with a mocked API (error banner on a failed request, list and stats refresh together), the edit form, and filters/sort wiring. (Component and date tests exist; see `frontend/src/test/`.)
- **Overdue around midnight in different time zones**, with a fake clock and `TZ` set (e.g. a PT user at 11pm when UTC is already tomorrow).
- **End-to-end tests in the repo** (Playwright) against `docker compose up`: add, complete, delete, and the API-down banner. A 33-check browser run was done by hand for the final check (see docs/AIDLC.md), but it isn't committed or run in CI yet.
- **Contract tests**: an OpenAPI spec, with responses validated against it in pytest so the API and the docs can't drift.
- **Concurrency tests over HTTP**: many parallel creates and deletes against gunicorn, checking ids are unique and stats add up.
- **Property-based tests** (Hypothesis) for title validation: any string either creates a task with the trimmed title or gets a 400, never a 500.
- **SQLite failure modes**: a locked or read-only database file should return a clean 500, not hang.

## What would you improve with 1 extra hour?

1. **Server-side pagination** (`?page`/`?limit` with a total) for large lists; paging is in the browser today.
2. **Production frontend image**: a multi-stage build served by nginx, which also proxies `/api` to the backend, removing CORS and the dev server.
3. **Optimistic updates with rollback** so the UI feels instant, with the existing banner on failure.
4. **Browser end-to-end tests in CI** (Playwright against the compose stack); CI today runs pytest, Vitest, and a Docker smoke test of the brief's `curl` calls.
5. **Push filtering and stats into SQL** for the SQLite store, and add migrations.
6. **Typed, reusable custom fields.** Field types such as dropdowns and pick lists (for example a task category), and field definitions that are saved once and reused. Today, if one task has the field "client" with the value "Bob", neither the field nor the value is offered on the next task. Typed fields would also allow numeric and date-range filters.
7. **Richer recurrence rules** (requested, deferred): every N weeks, the nth weekday of the month (first Monday, last Friday), first or last day of the month. Plan: a small rule object validated by the API, dates computed with `python-dateutil`'s `rrule`, the current `daily`/`weekly`/`monthly` kept as shorthand, and a picker that offers choices worked out from the due date. See DECISIONS D-25.
8. **Search operators** for titles and custom fields: contains, does not contain, equals, starts with (D-29). Today's search is "contains" only.
9. **Mobile-ready personal web app (PWA):** a responsive layout tuned for phones, a web app manifest and a service worker so it installs to the home screen, plus a production build and HTTPS host so the phone can reach it (D-30).
10. TypeScript for the frontend, to type the API shapes.

## How this was built

I used AI assistance with a structured process (AI-DLC, "poc" path): write the requirements first ([PRD](docs/PRD.md)), record each decision with its trade-offs ([DECISIONS](docs/DECISIONS.md)), then generate code and verify it with tests and a manual click-through.
