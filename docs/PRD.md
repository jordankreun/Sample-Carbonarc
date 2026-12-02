# PRD: Carbon Arc Task Manager

| | |
|---|---|
| Status | Final (v5.4, code frozen ~12:15 PT, one CSS fix after). v2 approved by Jordan; v3 to v5.2 changes requested by Jordan (2026-12-02), see notes in §3 |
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

Requirement priority: **P0** = required by the brief, **P1** = Jordan's added requirements (v2/v3), **P2** = nice-to-have (see §5). (These tags rank requirements; they are not the task field.)

> **v5.4 (2026-12-02, Jordan's review):** §3.1 data model and §3.2 API brought in line with the code: `recurrence`, `custom`, `scheduled_date`, the snooze route, and every query parameter.
>
> **v5.3 (2026-12-02, Jordan):** list and matrix share one page width on desktop; mobile/PWA logged as next step N-11 (D-30).
>
> **v5.2 (2026-12-02, Jordan):** search box matching title or any custom field value (FR-10g, D-29); richer search operators deferred (N-10).
>
> **v5.1 (2026-12-02, Jordan):** snoozing a recurring task moves only that occurrence; the series stays anchored to its `scheduled_date` (new `PUT /tasks/<id>/snooze`, D-28).
>
> **v5 (2026-12-02, Jordan, during construction):** pagination of both lists, 10 to 50 per page (FR-10d); a date range (Due / Created / Completed, with presets) applied to both lists and the stats (FR-10e); sort and filter by custom field values (FR-10f). Richer recurrence rules were requested and deferred to a next step (N-9, D-25). Decisions D-26 and D-27.
>
> **v4 (2026-12-02, Jordan):** custom fields: optional `custom` object of up to 20 flat key/value pairs (keys `a-z0-9_`, values string ≤ 200 / number / boolean). Editor in add/edit forms; shown as chips. `PATCH` replaces the whole object (D-24).
>
> **v3 (2026-12-02, Jordan):** priority P0–P3 replaced by an `important` yes/no flag (D-23). Urgency still comes only from the due date. Lines below are updated accordingly.
>
> **v2 (2026-12-02, Jordan's review):** added due date, priority, description, archive-on-complete, snooze, sorting, and richer stats. Every endpoint and sample `curl` in the brief still works unchanged: new fields are optional with defaults.

### 3.1 Data model

**FR-1 (P0/P1) Task shape.** Every task returned by the API is JSON:

```json
{
  "id": 1,
  "title": "Write report",
  "completed": false,
  "description": "Draft **Q4** numbers",
  "important": false,
  "due_date": "2026-12-05",
  "created_at": "2026-12-02T19:30:00Z",
  "completed_at": null,
  "overdue": false,
  "recurrence": "monthly",
  "custom": {"client": "Acme", "estimate_hours": 6, "billable": true},
  "scheduled_date": "2026-12-05"
}
```

| Field | Type | Rules | Default |
|---|---|---|---|
| `id` | int | Server-assigned, auto-increment, never reused | |
| `title` | string | Required, trimmed, 1 to 200 chars | |
| `completed` | bool | Set by `/complete` (and `/incomplete`) | `false` |
| `description` | string | Optional, ≤ 2,000 chars, Markdown text (rendering: decision D-14) | `""` |
| `important` | bool | The user's "this matters" flag (★). Strict JSON `true`/`false` | `false` |
| `due_date` | `YYYY-MM-DD` or `null` | Calendar date, no time (decision D-18) | `null` |
| `created_at` | ISO-8601 UTC | Server-set | now |
| `completed_at` | ISO-8601 UTC or `null` | Set on complete, cleared on undo | `null` |
| `overdue` | bool, derived | `due_date < today` and not completed. Not stored | |
| `recurrence` | `"daily"`, `"weekly"`, `"monthly"` or `null` | Needs a `due_date`. Completing creates the next task (N-2, D-20). Richer rules deferred (D-25) | `null` |
| `custom` | object | Custom fields: up to 20 flat key/value pairs. Keys `^[a-z0-9_]{1,40}$`; values text (trimmed, ≤ 200), finite number or `true`/`false`; no `null`, no nesting. `PATCH` replaces the whole object, `{}` clears it (D-24). Searchable, sortable, filterable (D-27, D-29) | `{}` |
| `scheduled_date` | `YYYY-MM-DD` or `null`, server-owned | The date this occurrence was scheduled for. Set from `due_date` on create and on a `PATCH` of `due_date`; snooze leaves it alone, and the next recurrence steps from it (D-28) | = `due_date` |

Stored as the in-memory `Task` dataclass (`backend/app/store.py`) or the `tasks` table (`backend/app/sqlite_store.py`: `custom` as JSON text, small migrations add `custom` and `scheduled_date` to older databases).

**FR-1a Archive.** A completed task is "archived": it leaves the main list but stays retrievable and filterable (decision D-16). Undo complete brings it back.

**FR-1b Today.** "Today" (for overdue and upcoming) is the client's local date when the client sends `?today=YYYY-MM-DD`, otherwise the server's UTC date (decision D-18).

### 3.2 Backend API (base URL `http://localhost:5000`)

**FR-2 (P0) List tasks** `GET /tasks`
- 200 with a JSON array. With no query parameters it returns **all** tasks, as the brief requires.
- Optional filters (P1):
  - `status=active|archived|all` (default `all`; the UI asks for `active`).
  - `important=true|false`.
  - `overdue=true`.
  - `due_before=YYYY-MM-DD` (upcoming: due on or before a date).
  - `q=<text>`: title or any custom field value contains it, ignoring case (FR-10g, D-29).
  - `custom_field=<name>` (has that field), with optional `custom_value=<text>` (exact, case-insensitive) (FR-10f, D-27).
  - `date_field=due_date|created_at|completed_at`, `date_from`, `date_to` (inclusive), `utc_offset=<minutes east of UTC>` (FR-10e, D-26).
- Optional `sort=due_date|important|created_at|title|custom:<name>` with `order=asc|desc`. Default `created_at` ascending (creation order, as before). For `due_date`, tasks with no due date sort last; ties put important first, then id.
- Invalid filter or sort values → `400 validation_error` naming the parameter.

**FR-3 (P0) Create task** `POST /tasks`
- Body: `{"title": "..."}` is enough (brief's sample `curl` unchanged). Optional: `description`, `important`, `due_date`, `recurrence`, `custom`.
- 201 with the created task and a `Location: /tasks/<id>` header.
- Validation (400 `validation_error` with `field`):
  - `title`: required string, non-blank after trim, ≤ 200.
  - `description`: string ≤ 2,000 (or `null` → `""`).
  - `important`: `true` or `false` only (not 1/0 or strings).
  - `due_date`: `YYYY-MM-DD` real calendar date, or `null`. Past dates are allowed (you can log something already overdue).
  - `recurrence`: `daily`, `weekly`, `monthly` or `null`; needs a `due_date`.
  - `custom`: see FR-1 (field names, value types, at most 20).
- Body not JSON → 415; malformed JSON or not an object → `400 invalid_json`.
- Unknown fields ignored; `id`, `completed`, `created_at`, `completed_at`, `scheduled_date` are server-owned and ignored.

**FR-4 (P0) Complete task** `PUT /tasks/<id>/complete` → 200 with the task, `completed: true`, `completed_at` set (archived). Idempotent (completing again keeps the original `completed_at`). For a recurring task the response also has `next_task`, created once (D-20, D-28). Unknown id → 404.

**FR-4a (P1) Undo complete** `PUT /tasks/<id>/incomplete` → 200, `completed: false`, `completed_at: null` (unarchived). Idempotent. Unknown id → 404.

**FR-5 (P0) Delete task** `DELETE /tasks/<id>` → 204; unknown id → 404.

**FR-5a (P1) Update task** `PATCH /tasks/<id>` with any subset of `title`, `description`, `important`, `due_date`, `recurrence`, `custom` (send `null` to clear the due date; changing `due_date` here also moves `scheduled_date`). Same validation as create. Empty body or no known fields → `400 validation_error`. 200 with the updated task. Completion is not patchable here; it keeps its own routes so the brief's `/complete` stays the single way in.

**FR-5b (P1) Snooze.** `PUT /tasks/<id>/snooze` with `{"due_date": "<date>"}` moves only this occurrence's `due_date`; `scheduled_date` stays, so a recurring series keeps its schedule (D-17, D-28). The UI offers **Tomorrow**, **Next week** (next Monday), and **Pick a date**, computed in the user's local time zone. Missing/invalid date → 400; unknown id → 404.

**FR-6 (P0/P1) Stats** `GET /tasks/stats` (optional `?today=`, and the same date range as FR-2: `date_field`, `date_from`, `date_to`, `utc_offset`; with none, all-time as the brief expects)
- 200 with the brief's three fields unchanged at the top level, plus `overdue` and an important / not important breakdown:

```json
{
  "total": 7, "completed": 2, "pending": 5, "overdue": 1,
  "by_importance": {
    "important":     {"total": 3, "completed": 1, "pending": 2, "overdue": 1},
    "not_important": {"total": 4, "completed": 1, "pending": 3, "overdue": 0}
  }
}
```
- Invariants: `total = completed + pending`; `overdue ≤ pending`; the two rows sum to the top level. Both rows are always present (zeros included).

**FR-7 (P1) Health** `GET /health` → 200 `{"status": "ok"}`.

**FR-8 (P0) Error shape.** Unchanged: every error is `{"error": {"code", "message", "field"?}}`; codes `invalid_json`, `validation_error`, `not_found`, `method_not_allowed`, `payload_too_large`, `unsupported_media_type`, `internal_error`.

**FR-9 (P1) CORS** for the UI origin, now including `PATCH`.

**FR-9a Routes in total (10):** `GET /health`, `GET/POST /tasks`, `GET /tasks/stats`, `GET/PATCH /tasks/<id>`, `PUT /tasks/<id>/snooze`, `PUT /tasks/<id>/complete`, `PUT /tasks/<id>/incomplete`, `DELETE /tasks/<id>`.

### 3.3 Frontend (http://localhost:3000)

**FR-10 (P0) Task list.** Shows **active** tasks by default. Each row: a star toggle (☆/★, click to mark important), title, due date ("Due Fri, Dec 5", "Due today", or **"Overdue · 2 days"** in red with an icon, not colour alone), and a short description preview. Empty state message.

**FR-10a (P1) Show archived toggle.** A toggle "Show completed (n)" reveals archived tasks in a separate, dimmed section below, each with **Restore** (undo complete) and **Delete**.

**FR-10b (P1) Sort control.** Sort by Due date (default for the UI), Important first, Newest, Title.

**FR-10c (P1) Filter chips.** All / Overdue / ★ Important / Due this week.

**FR-10d (P1, v5) Pagination.** The open list and the completed list are paged, with a "Per page" menu of 10, 15, 20, 25, 30, 40 or 50 (default 10). Paging happens in the browser over the already filtered and sorted list. Changing a filter, the sort, the date range or the page size goes back to page 1. The matrix view is not paged. (D-26)

**FR-10f (P1, v5) Sort and filter by custom field.** The Sort menu lists each custom field name; a "Field" filter picks a name and an optional value. API: `sort=custom:<name>`, `custom_field=<name>`, `custom_value=<text>`. Sort order: numbers, then text (ignoring case), then true/false; tasks without the field always last. The value filter is an exact, case-insensitive text match (`6` matches 6 and 6.0; `true` matches true). (D-27)

**FR-10g (P1, v5.2) Search.** A search box in the toolbar; `GET /tasks?q=<text>` returns tasks whose title or any custom field value contains the text, ignoring case. Combines with all other filters. (D-29)

**FR-10e (P1, v5) Date range for lists and stats.** A "Date" bar at the top right of the page (it scopes the stats too) chooses the field (Due, default; Created; Completed) and a range: All time (default), This week, Last week, This month, Last month, or Custom from/to. It applies to the open list, the completed list and the stats. API: optional `date_field`, `date_from`, `date_to`, `utc_offset` on `GET /tasks` and `GET /tasks/stats`; with none of them both stay all-time, as the brief expects. (D-26)

**FR-11 (P0/P1) Add form.** Title (required) plus an optional ★ Important checkbox, due date (date picker), and description (textarea, Markdown supported, shown under "More details" to keep quick-add fast). Enter in the title submits. Shows server validation messages.

**FR-12 (P0) Complete button** on each active task. Completing animates the row fading out of the active list into the archive (FR-10a).

**FR-12a (P1) Edit.** Click a task to edit title, importance, due date, repeat and description inline (PATCH).

**FR-12b (P1) Snooze menu** on each active task: Tomorrow / Next week / Pick a date.

**FR-13 (P0) Delete button** on each task.

**FR-14 (P0/P1) Stats panel.** Total, Completed, Pending, **Overdue**, plus a compact table with rows Important / Not important and columns pending / overdue / completed / total.

**FR-15 (P1) Loading and error states.** Unchanged: loading indicator; dismissible error banner with the server's message; UI stays usable.

**FR-16 (P0) Uses the HTTP API.** Server is the source of truth; refetch list and stats after each change.

### 3.4 Packaging

**FR-17 (P0)** `backend/Dockerfile` builds and runs the Flask API, exposed on 5000.
**FR-18 (P0)** `frontend/Dockerfile` builds and serves the React app, exposed on 3000.
**FR-19 (P0)** Root `docker-compose.yml` builds both services, wires the frontend to the backend, and the whole app starts with `docker-compose up --build`.

### 3.5 Documentation

**FR-20 (P0)** `README.md`: build and run, API reference with sample `curl` calls, assumptions, and the three answers.
**FR-21 (P1)** `docs/DECISIONS.md`: each decision with options, trade-offs and the choice.

### 3.6 Out of scope (by decision)

- Kanban boards, projects, multiple lists. This stays a single list app. (Tags were here too; free-form custom fields were added in v4 once the core was done, see D-24.)
- Due times (hour/minute) and reminders/notifications.
- Rich-text WYSIWYG editing (see D-14).
- Richer recurrence rules (N-9): requested late, deferred by Jordan as a next-step feature (D-25).

## 4. Non-functional requirements

| ID | Area | Requirement | How it's verified |
|---|---|---|---|
| NFR-1 | Runability | Fresh clone to working app with one command: `docker-compose up --build`. No host Python or Node required. | Manual run; compose file review |
| NFR-2 | Startup | Both containers healthy within ~60 s on a warm Docker cache. Frontend container starts after the API healthcheck passes. | `docker compose ps` shows healthy |
| NFR-3 | Correctness | Store operations are thread-safe (a `threading.Lock` guards the dict and id counter), so concurrent requests can't create duplicate ids or lost updates. | Code review; unit test on store |
| NFR-4 | API consistency | 100% of responses are JSON with `Content-Type: application/json` (except 204). Status codes follow REST conventions (201 create, 204 delete, 400/404/405). | pytest |
| NFR-5 | Security (baseline) | No stack traces or internals in error responses. Input length bounded (title ≤ 200 chars; request body capped via `MAX_CONTENT_LENGTH`, e.g. 16 KB). React escapes output by default, so titles can't inject HTML; descriptions are rendered as Markdown with raw HTML disabled and no `dangerouslySetInnerHTML`. Containers run as non-root where cheap. Debug mode off in Docker. | pytest for 500 shape and length; Dockerfile review |
| NFR-6 | Maintainability | Routes depend on a `TaskStore` interface, not a dict. Swapping to SQLite/Postgres means a new store class, no route changes. App factory (`create_app()`) so tests get a fresh, isolated app. | Code structure |
| NFR-7 | Testability | pytest suite runs in under 5 s with no network and no Docker: `cd backend && pytest`. Covers happy paths and every error case in FR-3 to FR-6 and FR-8. | CI-less local run |
| NFR-8 | Performance | Not a goal beyond "instant" at demo scale: each request is O(n) at worst over an in-memory dict; fine for thousands of tasks. | n/a |
| NFR-9 | Usability and accessibility | Minimal styling, readable at mobile and desktop widths. Form input has a label; buttons have accessible names ("Complete 'Write report'"); status is conveyed by text, not color alone. Keyboard-only use works. | Manual check |
| NFR-10 | Configuration | API URL and ports come from environment variables with sensible defaults; nothing hard-coded to `localhost` inside containers. | Compose file review |
| NFR-11 | Reproducibility | Pinned base images (e.g. `python:3.12-slim`, `node:20-alpine`) and pinned dependency versions (`requirements.txt`, `package-lock.json`). | File review |
| NFR-12 | Data lifetime | Data lives only for the life of the backend process; restarting the container clears it. Documented as an assumption. | README |

---

## 5. Nice-to-have requirements (time permitting)

Ordered by Jordan's priority, then value per minute. Each is independent, so we can stop anywhere.

| # | Feature | Notes | Est. |
|---|---|---|---|
| N-1 ✅ built | **Eisenhower (4-quadrant) view** | Toggle between List and Matrix. Quadrants: Do now (urgent + important), Schedule (important, not urgent), Delegate (urgent, not important), Drop/Later (neither). Urgent/important defined in D-15. Client-side grouping of the same data; no new endpoint | 25 min |
| N-2 ✅ built | **Recurring tasks** | `recurrence: null | "daily" | "weekly" | "monthly"`. Completing a recurring task archives it and creates the next one with the due date advanced (requires a due date). Monthly clamps to month end (Jan 31 → Feb 28) | 30 min |
| N-3 | Optimistic UI with rollback | Instant feel; banner on failure | 15 min |
| N-4 ✅ built | Frontend tests (Vitest + Testing Library) | Add flow, overdue badge, snooze dates | 15 min |
| N-5 | Production frontend image (nginx multi-stage, proxies `/api`) | Removes CORS and the dev server | 15 min |
| N-6 ✅ built | SQLite `TaskStore` via `STORE=sqlite` | Data survives restarts | 20 min |
| N-7 ✅ built | GitHub Actions CI running pytest | | 10 min |
| N-8 | OpenAPI spec | | 15 min |
| N-11 (next step, deferred by Jordan) | **Mobile-ready personal web app (PWA)** | Phone layout, manifest, service worker, installable; production build over HTTPS (D-30) | 45 min |
| N-10 (next step, deferred by Jordan) | **Search operators** | contains, does not contain, equals, starts with, for titles and custom fields (D-29) | 30 min |
| N-9 (next step, deferred by Jordan) | **Richer recurrence rules** | Every N days/weeks/months, nth weekday of the month (first Monday, second Monday, last Friday), first or last day of the month. See D-25 for the approach | 35 to 40 min |

Moved into core requirements in v2: undo complete (now FR-4a), filters (FR-2, FR-10c).

## 6. Decisions

Full trade-offs in `docs/DECISIONS.md`.

**v1 (decided by Jordan, 2026-12-02):** D-1 Vite, D-2 refetch stats, D-3 CORS, D-4 Vite dev server in Docker, D-5 404 on missing delete, D-6 JavaScript.

**v2 (decided by Jordan, 2026-12-02: all recommendations, in bold):**

| ID | Decision | Recommendation |
|---|---|---|
| D-14 | Description format: plain text / **Markdown rendered safely** / WYSIWYG rich text | Markdown text, rendered with `react-markdown` (raw HTML disabled, so no XSS path). Rich editing without the XSS and time cost of an HTML editor |
| D-15 | Eisenhower axes: **derived** / explicit flags | Important = the ★ flag (v3; was P0 or P1); urgent = overdue or due within 2 days. No extra fields to keep in sync |
| D-16 | Archive: **derived from `completed` (+ `completed_at`)** / separate `archived` state | Derived: one source of truth, brief's `/complete` route archives with no extra call |
| D-17 | API evolution: **optional fields + `PATCH` + `/incomplete`; snooze is a PATCH of `due_date`** / dedicated `/snooze` endpoint | Brief's routes and `curl`s unchanged; one generic update route; client computes preset dates in the user's time zone |
| D-18 | Due date: **date only, "today" from client** / full datetime | Date-only matches "due Friday"; client sends `today` so overdue is right in the user's time zone |

## 7. Acceptance criteria (traceability)

| Requirement | Check |
|---|---|
| FR-2 to FR-6, FR-4a, FR-5a | pytest happy-path test per route; sample `curl` calls from the brief all succeed against the running compose stack |
| FR-3 / FR-5a validation | pytest: title rules, `important` must be a real boolean, bad and impossible dates (2026-02-30), description length, empty PATCH |
| FR-2 filters and sort | pytest: status, important, overdue, due_before, sort orders, nulls last, bad values |
| FR-10d to FR-10f | pytest `test_date_range.py`, `test_custom_query.py` (both stores); Vitest `pager.test.jsx`, preset tests in `dates.test.js`, Toolbar custom-field tests |
| FR-6 stats | pytest: invariants hold; overdue uses `today`; both importance rows present |
| FR-4, FR-5 404s | pytest: unknown id for complete and delete |
| FR-8 | pytest: every error response has `error.code` and `error.message`; unknown route and wrong method return JSON |
| FR-10 to FR-16 | Manual click-through in browser at :3000: add, complete, delete, stats update, API-down banner |
| FR-17 to FR-19, NFR-1 | `docker-compose up --build` from a clean clone |
| FR-20 | README review |

---

## 8. Assumptions

- A1. Single process, in-memory; data resets on restart (brief allows it).
- A2. Integer ids are fine and match the sample `curl` (`/tasks/1`).
- A3. "Complete" means archived. Undo is an added route (`/incomplete`); the brief's `/complete` is unchanged.
- A6. Importance is a yes/no flag, default no (v3; replaced P0–P3).
- A7. Snooze presets: Tomorrow = today + 1; Next week = next Monday; both in the user's local time zone.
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
