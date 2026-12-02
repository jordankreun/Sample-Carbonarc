# Decisions log

Every choice made while building this, with the options and trade-offs. Status: **Decided** (Jordan chose), **Proposed** (recommended, awaiting Jordan), **Applied** (done as recommended, easy to reverse).

---

## P-1. Process: AI-DLC `poc` scope — Decided (Jordan)

**Choice:** run the lightest AI-DLC path: intent → requirements → code generation → build and test, at minimal depth.
**Why:** a 2-hour box can't absorb the full lifecycle's approval gates and design documents. `poc` keeps a requirements trail (the PRD) and tests.
**Gave up:** formal domain model, NFR design and contract documents. The PRD's NFR table and API section cover the essentials.

## P-2. Process: AI-DLC stages followed by hand in the cloud session — Applied (Jordan did not object)

**What happened:** the AI-DLC engine refused to start because Claude Code's project hooks were not loaded in the cloud session (it started outside the repo folder). Hooks can only load when Claude Code starts inside the project, so this session can't fix it.
**Choice made to keep moving:** follow the same `poc` stages by hand and keep the artifacts in `docs/` (PRD = requirements stage; DECISIONS = decision trail; code + tests = code generation and build-and-test).
**Trade-off:** we lose the engine's audit log and gate enforcement; we keep the structure and the paper trail. Alternative: restart Claude Code inside the repo folder (on the laptop or a new cloud session) and run `/aidlc --scope poc` there, which costs setup time in a 2-hour box.

---

## D-1. React tooling: Vite vs Create React App — Decided (Jordan, 2026-12-02): Vite

| | Vite | CRA |
|---|---|---|
| Status | Actively maintained, React docs point to it | Deprecated by the React team (Feb 2025) |
| Speed | Dev server starts in < 1 s, build in seconds | Slow webpack builds |
| Familiarity | Very common now | Familiar to older reviewers |

**Why Vite:** current standard, faster, less config. **Cost:** env vars are `VITE_*` and read via `import.meta.env`, a small detail to explain.

## D-2. Stats: refetch vs compute on client — Decided (Jordan, 2026-12-02): refetch

- **Refetch `GET /tasks/stats` after each change:** one extra request per action; the server stays the single source of truth; exercises the endpoint the brief asks for.
- **Compute from the task list:** zero extra requests, but duplicates logic and could disagree with the server (for example, if another tab changed data).
**Why refetch:** correctness and showing the endpoint is used. At this scale, the extra request is free. Note: refetching list and stats together with `Promise.all` keeps them consistent.

## D-3. How the browser reaches the API — Decided (Jordan, 2026-12-02): CORS

| Option | Pros | Cons |
|---|---|---|
| **CORS in Flask** (allow `http://localhost:3000`), UI calls `http://localhost:5000` | Explicit, matches the brief's ports, same behaviour in and out of Docker, curl and UI hit the same URL | Must configure allowed origin; one more dependency (`flask-cors`) |
| Vite dev-server proxy (`/api` → `backend:5000`) | No CORS at all; same-origin | Only works with the dev server; hides the real topology; proxy config is in the frontend |
| nginx serves the build and proxies `/api` | Most production-like, tiny image | Most time; another config file to get right |

**Why CORS:** least magic and the easiest to explain. Important detail: the browser runs on the host, so the UI must call `localhost:5000` (the host-mapped port), not `http://backend:5000` (only resolvable inside the Docker network).

## D-4. Frontend container: dev server vs nginx — Decided (Jordan, 2026-12-02): Vite dev server (preview)

- **Dev server:** fastest to set up, hot reload. Not production-grade.
- **nginx multi-stage build:** small, production-like image; needs the API URL baked in at build time. Listed as nice-to-have N-6.

## D-5. Deleting a missing id: 404 vs 204 — Decided (Jordan, 2026-12-02): 404

The brief says "return ... 404 on missing ID". Strictly, DELETE is idempotent in *effect* either way; returning 404 tells the client the id was wrong, which is more useful here.

## D-6. JavaScript vs TypeScript — Decided (Jordan, 2026-12-02): JavaScript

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

---

# v2 decisions (Jordan's PRD review, 2026-12-02)

## D-14. Description format — Decided (Jordan, 2026-12-02): Markdown, rendered safely

| Option | Pros | Cons |
|---|---|---|
| Plain text (line breaks kept) | Zero risk, zero time | No formatting at all |
| **Markdown text, rendered with `react-markdown`** | Bold, lists, links; stored as plain text so the API stays simple; `react-markdown` builds React elements and ignores raw HTML by default, so there's no XSS path | One dependency; users type syntax rather than click buttons |
| WYSIWYG rich text (e.g. TipTap) storing HTML | Familiar editor | Stored HTML is an XSS risk: needs server-side sanitising (e.g. `bleach`/`nh3`) *and* careful rendering; 30+ min in a 2-hour box; heavier bundle |

**Why Markdown:** gets "rich text" for readers with no HTML ever stored or injected. Length capped at 2,000 chars. A WYSIWYG toolbar that emits Markdown is a later upgrade with no API change.

## D-15. Eisenhower quadrant axes — Decided (Jordan, 2026-12-02): derived

- **Derived (recommended):** *important* = priority P0 or P1 (v3: now the ★ `important` flag, see D-23); *urgent* = overdue or due within 2 days (today, tomorrow). No new fields, so a task can't be "urgent" with a due date next month. The 2-day window is a single constant.
- **Explicit `urgent`/`important` flags:** user controls placement directly, but duplicates information already in priority and due date, and the two can contradict each other (P3 Low but flagged important).

## D-16. Archive — Decided (Jordan, 2026-12-02): derived from completion

- **Derived (recommended):** archived ⇔ `completed = true`. Adds `completed_at` (for "completed on" and sorting the archive). The brief's `PUT /complete` archives with no extra call; `PUT /incomplete` restores. One source of truth.
- **Separate `archived` state:** allows "completed but still visible" or "archived without completing", which Jordan didn't ask for; two flags that must be kept consistent.
- **Note:** `GET /tasks` with no parameters still returns *all* tasks (the brief says "List all tasks"); the UI asks for `?status=active`. Changing the default would quietly break the brief's contract.

## D-17. API evolution and snooze — Decided (Jordan, 2026-12-02): optional fields + PATCH; snooze = PATCH due_date

- `POST /tasks` accepts optional `description`, `priority`, `due_date` with defaults, so the brief's title-only `curl` works unchanged.
- **`PATCH /tasks/<id>`** for partial updates (one generic route) rather than one route per field. `PUT` would mean "replace the whole task", which forces clients to resend everything.
- Completion stays on its own routes (`/complete`, `/incomplete`), not on PATCH, so there's one way to complete and `completed_at` is always set correctly.
- **Snooze as a PATCH of `due_date`**, with the preset dates (tomorrow, next Monday, custom) computed in the browser's local time zone. Alternative: `POST /tasks/<id>/snooze {"preset": "tomorrow"}` reads nicer and keeps preset rules on the server, but the server doesn't know the user's time zone, so "tomorrow" could be wrong in the evening (PT is 8 hours behind UTC). Could revisit with a `tz` parameter.

## D-18. Due date as a calendar date — Decided (Jordan, 2026-12-02): date only, client supplies "today"

- **Date only (`YYYY-MM-DD`):** matches how people think ("due Friday"); no time-zone conversion on storage. Overdue = due before today and not completed.
- The server doesn't know the user's "today", so list and stats accept `?today=YYYY-MM-DD` from the UI; without it the server uses its UTC date (fine for `curl`).
- **Alternative: full datetime with time zone:** supports "due 3pm" but needs time pickers, tz storage and conversions. Out of scope for 2 hours.

## D-19. Priority as integers 0–3 — Superseded by D-23

0 = P0 Immediate … 3 = P3 Low, default P2 Medium. Integers sort naturally and match the "P0" label convention; labels live in one map. Alternative: strings ("high"), which need a custom sort order.

## D-20. Recurring tasks (nice-to-have N-2) — Applied

- `recurrence`: `null | "daily" | "weekly" | "monthly"`, and a recurring task must have a due date (checked on the final state, so PATCH can't strip it).
- **Completing** a recurring task archives it and creates a fresh copy (same title, description, priority, recurrence) with the next due date. The `/complete` response is unchanged plus an additive `next_task` field.
- **Next due date** steps from the old due date until it is after today. So finishing a daily task that is 5 days overdue gives one due tomorrow, not five overdue copies. Alternative: step once from the old date (strict schedule, like "every" in some apps), which keeps the cadence but can create a task that is already overdue.
- Monthly clamps to the month's last day (Jan 31 → Feb 28), and the next month steps from the clamped date (Feb 28 → Mar 28). Alternative: remember the original day of month; more state for an edge case.
- **Exactly once:** the store reports whether a call actually changed the task, so completing twice, or two concurrent completes, create only one next task.
- Restoring a completed recurring task does not delete the copy already created. Simple and predictable; noted as a known limitation.
- Alternative design: one task that rolls its due date forward instead of creating copies. Fewer rows, but loses the history of completed occurrences in the archive.

## D-21. Testing approach and CI (N-4, N-7) — Decided (Jordan: "Tests + CI, then SQLite")

- **Backend (pytest, 139 tests):** API tests through Flask's test client (fast, no network), plus pure-function tests for dates and recurrence. Every API test runs **against both stores** via a parametrised fixture, so the in-memory and SQLite stores are held to one contract.
- **Frontend (Vitest + Testing Library, 12 tests):** user-level behaviour (type, click, read text), not implementation details; fake timers for date edge cases (year end, "next week" on a Monday); a test that hostile Markdown (raw `<img onerror>`, `javascript:` links) doesn't render.
- **CI (GitHub Actions):** three jobs: pytest, frontend tests + build, and a Docker job that runs `docker compose up --build --wait` and replays the brief's `curl` calls. Trade-off: the Docker job is the slowest (~1–2 min) but is the only check of the actual deliverable command.
- Not done: browser end-to-end tests in CI (Playwright). I used Playwright by hand during development; wiring it into CI is next.

## D-22. SQLite store (N-6) — Applied, opt-in

- `STORE=memory` (default) or `STORE=sqlite`. **Default stays in-memory** because the brief says in-memory is fine and reviewers expect a clean slate on each run. `STORE=sqlite docker compose up --build` keeps data in a named volume across restarts.
- Same `TaskStore` interface: **no route changed**, which is the payoff of D-8.
- Standard library `sqlite3`, no ORM: zero new dependencies, and the SQL is short enough to read. Trade-off: no migrations; the schema is created if missing. An ORM (SQLAlchemy) plus migrations (Alembic) is the move for a real database.
- One connection shared across threads behind a lock (same concurrency model as the memory store). Fine for one process; a real deployment would use a connection per request and Postgres.
- `AUTOINCREMENT` keeps ids from being reused after delete, matching the in-memory behaviour.
- Filtering, sorting and stats still run in Python over all rows; at scale they'd move into SQL `WHERE`/`ORDER BY`/`GROUP BY`.

## D-23. Two-level importance instead of P0–P3 — Decided (Jordan, 2026-12-02)

Jordan asked to simplify priority to "urgent / not urgent". The catch: the matrix (D-15) already derives *urgent* from the due date, so a manual urgent flag would give urgency two meanings that can disagree (flagged "not urgent" but due today) and leave the matrix with nothing to say what's *important*.

| Option | Effect |
|---|---|
| **`important` yes/no; urgency stays derived from the due date (chosen)** | Simple two-level choice; each axis has exactly one source; matrix unchanged in meaning |
| `urgent` yes/no replacing priority | Matches the original wording, but conflicts with date-based urgency and removes the matrix's important axis |
| Keep P0–P3 | No work, common convention (bug trackers), but four levels for a personal list is more than people use |

**Changes:** `priority` (int) → `important` (bool, strict JSON `true`/`false`, default `false`); `?important=true|false` filter; `sort=important` (important first); stats `by_importance: {important, not_important}`; UI star toggle (click ☆/★ on a task), checkbox in add/edit, "★ Important" filter chip. ~20 minutes including tests.
**Trade-off accepted:** less granularity (no "high vs immediate"). The due date carries the time pressure instead.

## D-24. Custom fields — Decided (Jordan: "Let's build the custom fields", 2026-12-02)

**Scope change, on purpose.** PRD §3.6 put tags and multiple lists out of scope to protect the 2-hour box. Jordan asked for custom fields after the core and nice-to-haves were done and tested, with ~50 minutes left before the 12:30 freeze, so it fits without risking the required features. It's additive: the brief's routes and curl calls are untouched.

**Shape:** optional `custom` object on each task, default `{}`.
- Flat key/value pairs, at most 20 per task.
- Keys `^[a-z0-9_]{1,40}$` (predictable, safe to show and to query later; the UI turns "Client Name" into `client_name` as you type).
- Values are a string (trimmed, ≤ 200 chars), number (finite) or boolean. No nulls, no nesting, so a field can always render as one chip and a future SQL filter stays simple.
- The UI sends values as text; other API clients can send numbers and booleans. Copied onto the next occurrence of a recurring task.

**PATCH semantics: replace the whole `custom` object (chosen).**
| Option | Pros | Cons |
|---|---|---|
| **Replace** (`{"custom": {...}}` sets exactly these fields) | One rule, matches how the editor works (it always has the full set), easy to test; `{}` clears all | To change one field a client must send them all (possible lost update if two clients edit at once) |
| Merge per RFC 7396 JSON Merge Patch (`{"custom": {"sprint": null}}` deletes one key) | Change one key without resending the rest | `null` now means "delete", which conflicts with our "no null values" rule; more cases to test; overkill for one editor |
If concurrent editing mattered, I'd add merge semantics plus an `ETag`/`If-Match` check.

**Storage:** in memory, a dict (store hands out deep copies so callers can't mutate stored state). In SQLite, a JSON `TEXT` column, with a one-line migration (`ALTER TABLE ... ADD COLUMN`) for databases created before this.

**Not done (the "next step" answer):** typed, reusable field *definitions* (a schema per field: name, type such as dropdown or pick list, allowed values, required), so a field like "client" and its values (e.g. "Bob") are offered again on the next task, and showing fields in stats. (Filtering and sorting by a custom field were built later, D-27.) Free-form fields come first because they need no schema UI; definitions would come once we know which fields people actually use.

## D-25. Richer recurrence rules — Deferred (Jordan, 2026-12-02: "put it as a next step feature request")

**Ask:** recur every 2 weeks, on the first (or second) Monday of the month, the first Friday, the first or last day of the month.

**Why deferred:** requested at 11:42 PT, 48 minutes before the 12:30 freeze. It touches the data model, date maths, the picker and migration, so it was the riskiest thing to add late. The current `daily | weekly | monthly` stays.

| Option | Pros | Cons |
|---|---|---|
| **Structured rule, dateutil computes (recommended for later)** `{"freq", "interval", "weekday", "nth", "monthday"}` | Small API that is easy to validate and document; date maths from `python-dateutil`'s `rrule`, a well-tested library | Adds one dependency |
| Own structured rule, own maths | No dependency | Hand-written nth-weekday and month-end logic, more edge-case bugs |
| Raw RFC 5545 RRULE strings + dateutil | The standard; portable to calendars | Must restrict which RRULE parts are allowed; harder to validate and explain; the UI still has to build them |
| Presets only (interval + fixed presets) | Fastest | Not extensible |

**Planned design:**
- API: a rule object as above. `interval` is 1 to 99, `nth` is 1 to 4 or -1 (last), `monthday` is 1 to 28 or -1 (last day). The strings `daily`, `weekly` and `monthly` stay as shorthand, so the brief's calls and existing tasks keep working.
- Maths: `rrule(..., dtstart=due).after(max(due, today))`, so steps are counted from the old due date (every 2 weeks keeps its rhythm) and the next task is never already overdue (as in D-20). A plain monthly rule keeps clamping to the month end, because `rrule` would skip months without a 31st.
- Storage: SQLite stores the rule as JSON in the existing `recurrence` column; rows with the old strings are read as shorthand, so no migration step is needed.
- Picker: one "Repeats" menu with choices worked out from the due date, the way calendar apps do it (for Mon Dec 7: "Every week on Monday", "Monthly on the first Monday", "Monthly on the last day"), plus an "every N" number. No free-form rule builder.
- Tests: next-date cases for each rule type, including a 5th Monday, Feb 29 and month-end rollover, run on both stores.

## D-26. Pagination and a date range for lists and stats — Decided (Jordan picked "Client-side pages, server date range", 2026-12-02)

**Ask:** pagination on the open and completed lists (10 to 50 per page, default 10); a date range search on all tasks; stats that follow the range, with presets (this week, last week, this month, last month).

| Option | Pros | Cons |
|---|---|---|
| **Client-side pages, server date range (chosen)** | No API change for paging; the brief's `GET /tasks` is unchanged; about 25 min | The browser loads every task, fine at demo scale |
| Server-side pages (`?page&limit`, returns items plus total) | Scales to large lists | Changes the response shape or needs an envelope; about 40 min, too tight for the freeze |
| Client-side pages only, no range | Fastest | Drops the date search |

**Choices inside it:**
- **Which date?** A selector: Due (default, the date that matters for open tasks), Created, or Completed. Tasks with no value for that field (undated tasks, open tasks for Completed) are left out while a range is set.
- **Time zones:** presets are computed in the browser's time zone (as in D-17/D-18), weeks start on Monday (as the "Next week" snooze does). The browser sends `utc_offset` so the server turns `created_at`/`completed_at` (UTC) into the user's local day.
- **Default range is "All time", not "This week".** With This week as the default, undated tasks and anything overdue from earlier weeks would disappear from the main list on first load, which hides the most urgent work. This week is one click away.
- **Stats under a range:** they count the tasks whose chosen date falls in the range. "Pending" and "Overdue" are as of today, not as of the end of the range. `GET /tasks/stats` with no params stays all-time, as the brief expects.
- **Pagination and the rest:** filters, sort and the range apply to the whole list first; then the page is cut. Changing any of them goes back to page 1. If the list shrinks (for example completing the last task on the last page) the page moves back into range. The matrix view is not paged, because each quadrant needs every task.

**Next step:** server-side paging (`?page`/`?limit` with a total) once lists get large.

## D-27. Sort and filter by custom field values — Applied (Jordan asked, 2026-12-02)

Custom values are untyped (D-24), so mixed types need a fixed order.

| Option | Pros | Cons |
|---|---|---|
| **Server-side, like the other filters (chosen)** `sort=custom:<name>`, `custom_field`, `custom_value` | The UI and `curl` see the same results; tested in pytest on both stores | Three more query params |
| Client-side only | No API change | Sorting would only apply to what the browser has, and curl users can't use it |

- **Sort order:** numbers, then text (ignoring case), then true/false. Tasks without the field are always last, in either direction (as with undated tasks in D-17).
- **Filter:** `custom_field` alone means "has this field"; with `custom_value` it's an exact, case-insensitive match on the value as text, so `6` matches 6 and 6.0, and `true` matches true. No ranges or "contains" yet.
- **UI:** the Sort menu gets a "Custom field" group, and a "Field" menu plus value box filter the open list. The menus list every field name seen so far.
- **Next step:** typed field definitions (D-24) would allow numeric ranges and proper date fields.

## D-28. Snoozing a recurring task keeps the series on schedule — Applied (Jordan asked, 2026-12-02)

**Before:** snooze was a `PATCH` of `due_date`, and the next occurrence was computed from `due_date`, so snoozing a monthly task due on the 1st by a week moved the whole series to the 8th.

**Now:** each task has a `scheduled_date`. Snooze (`PUT /tasks/<id>/snooze {"due_date": ...}`) moves only `due_date`; editing the due date with `PATCH` moves both (it reschedules the series). Completing a recurring task steps from `scheduled_date`, so a task due on the 1st, snoozed to the 8th, still comes back on the 1st of next month.

**Snoozed past the next occurrence:** the next task is the first scheduled date after both today and the snoozed date. Example: due Dec 1, snoozed to Jan 10, done Dec 20: next is Feb 1. The snoozed task stands in for the Jan 1 slot, so you never get a new task dated before the one you just finished.

| Option | Pros | Cons |
|---|---|---|
| **Separate scheduled date + snooze endpoint (chosen)** | Series never drifts; edit and snooze mean different things, explicitly | One more field and one more route |
| Keep `PATCH`, add a `snooze: true` flag | No new route | A flag that changes what a field update means is easy to misuse |
| Recompute from `created_at` and the rule | No new field | Breaks when the user edits the due date on purpose |

SQLite migration adds the column and backfills it from `due_date`. Known limitation (unchanged): monthly steps clamp to month end from the previous occurrence, so Jan 31 → Feb 28 → Mar 28; the richer rules in D-25 would fix that.

## D-29. Search titles and custom field values — Applied now; richer operators deferred (Jordan, 2026-12-02)

**Built now:** `GET /tasks?q=<text>` matches tasks whose title or any custom field value contains the text, ignoring case (numbers and true/false are matched as text). A search box sits at the start of the toolbar and sends the search after a short pause in typing. It combines with every other filter, the sort, the date range and pagination.

- Field names are not searched, only values, so `q=client` doesn't match every task that has a `client` field. Descriptions are not searched yet.
- Server-side, like the other filters, so the API and the UI agree.

**Deferred to a next step (Jordan):** search operators for titles and custom fields: contains, does not contain, equals, starts with (and possibly numeric greater/less than once fields are typed, D-24). Planned shape: `?where=<field>:<op>:<value>` (repeatable, `field` = `title` or a custom field name) with a small "Add condition" builder in the UI. Not built because it needs a query grammar, URL encoding rules and a builder UI, which doesn't fit before the freeze.

## D-30. One page width for list and matrix; mobile/PWA as a next step — Applied (Jordan, 2026-12-02)

- **Width:** the list and the matrix now share one max width (1000 px) on desktop, so switching views no longer makes the page jump. The matrix still fits two quadrants side by side; the list gets more room for task actions.
- **Next step (deferred by Jordan): mobile readiness and a personal web app on the phone.** Today the layout wraps at phone width but isn't tuned for touch. Plan: phone-first spacing and a single-column matrix under ~600 px; a web app manifest and service worker so it installs to the home screen (PWA); the nginx production build (README next step 2) served over HTTPS with the API on the same origin, plus `STORE=sqlite` so data survives. Offline edits would need a sync queue, which is out of scope for the first version.

