# Architecture

Two containers started by `docker-compose up --build`: a Flask API on :5000 and a React (Vite) UI on :3000. The browser talks to the API directly (CORS allows :3000). About 1,700 lines of app code.

```mermaid
flowchart LR
  subgraph Browser["Browser (React, :3000)"]
    App["App.jsx<br/>state, refresh after every change"]
    Comps["components/*"]
    Api["api.js<br/>fetch wrapper, adds today"]
    App --> Comps
    App --> Api
  end
  subgraph Backend["Flask API (:5000, gunicorn 1 worker x 4 threads)"]
    Routes["routes.py<br/>HTTP layer"]
    Val["validation.py<br/>bodies and query params"]
    Q["queries.py<br/>filter, sort, stats (pure)"]
    Store["TaskStore interface (store.py)"]
    Mem["InMemoryTaskStore<br/>dict + lock (default)"]
    Sql["SqliteTaskStore<br/>STORE=sqlite"]
    Err["errors.py<br/>one JSON error shape"]
    Routes --> Val
    Routes --> Q
    Routes --> Store
    Store --> Mem
    Store --> Sql
    Val -. ApiError .-> Err
  end
  Api -- "JSON over HTTP" --> Routes
```

Text version: browser → `api.js` → `routes.py` → `validation.py` (reject bad input with a 400) → `TaskStore` (memory or SQLite) → `queries.py` (filter, sort, stats) → JSON back. Any `ApiError` or Flask error goes through `errors.py` and becomes `{"error": {"code", "message", "field"}}`.

## Request flow (example: `GET /tasks?status=active&sort=due_date`)

1. `api.js` adds `today=<local date>` (plus the date-range params when one is set) and calls the API.
2. `routes.py` reads `today`, then `validation.list_query()` checks every query param and returns a typed dict, or raises `ApiError(400, field=...)`.
3. `store.list()` returns copies of all tasks (the in-memory store holds a lock; SQLite runs one query).
4. `queries.filter_tasks()` and `queries.sort_tasks()` apply status, flags, date range and custom-field filters, then the sort.
5. Each `Task.to_dict(today)` adds the derived `overdue` flag; the route returns JSON.

There is no separate service layer: routes call the store and the pure query functions directly, which is enough at this size. Writes (`POST`, `PATCH`) go route → `validation.create_payload()` / `update_payload()` → `store.create()` / `store.update()`.

## Backend modules

| File | Responsibility |
|---|---|
| `app/__init__.py` | `create_app(store)` factory: picks the store from `STORE`, CORS, 16 KB body limit, error handlers, blueprint |
| `app/routes.py` | The 10 routes: `/health`, `GET/POST /tasks`, `/tasks/stats`, `GET/PATCH /tasks/<id>`, `/snooze`, `/complete`, `/incomplete`, `DELETE` |
| `app/validation.py` | Field validators (title, description, important, due_date, recurrence, custom) and query-param parsing (filters, sort, date range, custom field) |
| `app/queries.py` | Pure functions: `filter_tasks`, `sort_tasks`, `compute_stats`, date-range and custom-field matching |
| `app/store.py` | `Task` model, `TaskStore` interface, `InMemoryTaskStore`, recurrence date maths |
| `app/sqlite_store.py` | `SqliteTaskStore`: same interface, JSON column for custom fields, small migration |
| `app/errors.py` | `ApiError` and the handlers that turn every error into JSON |
| `wsgi.py` | Entry point for gunicorn and `python wsgi.py` |

## Frontend modules

```
main.jsx
└── App.jsx                 view state (filter, sort, list/matrix, custom filter), date range,
    │                       archive toggle; refetches lists + stats after every change
    ├── ErrorBanner         shows API errors; dismissible
    ├── StatsPanel          totals + importance breakdown (follows the date range)
    ├── AddTaskForm         title, ★, due date, repeat, Markdown description, CustomFieldsEditor
    ├── Toolbar             filter chips, sort (incl. custom fields), custom-field filter, list/matrix
    ├── DateRangeBar        Due / Created / Completed + presets or custom from/to
    ├── TaskList + Pager    open tasks, 10 to 50 per page
    │   └── TaskItem        ★ toggle, complete, snooze menu, edit form, delete, Markdown, field chips
    ├── MatrixView          Eisenhower quadrants (not paged)
    └── TaskList + Pager    completed tasks (when "Show completed" is on), restore
```

Helpers: `api.js` (every call, errors become messages), `dates.js` (local dates, snooze and range presets, due labels), `importance.js` (important flag, repeat options).

## Where each feature lives

| Feature | Backend | Frontend | Decision |
|---|---|---|---|
| Brief CRUD + stats | `routes.py`, `store.py` | `App.jsx`, `TaskItem`, `StatsPanel` | D-2, D-5, D-7, D-8, D-9 |
| Validation and JSON errors | `validation.py`, `errors.py` | `api.js`, `ErrorBanner` | D-10 |
| Due dates, overdue | `store.Task.is_overdue`, `?today` | `dates.js` | D-18 |
| Important flag | `validation.important`, `queries` | `TaskItem` ★, `StatsPanel` | D-23 |
| Markdown description | stored as text | `Markdown.jsx` (raw HTML off) | D-14 |
| Archive on complete, restore | `/complete`, `/incomplete` | archive toggle in `App.jsx` | D-16 |
| Snooze | `PUT /snooze` (moves `due_date`, keeps `scheduled_date`) | `TaskItem` snooze menu, `dates.snoozePresets` | D-17, D-28 |
| Filters and sort | `validation.list_query`, `queries` | `Toolbar` | D-17 |
| Eisenhower matrix | (client-side grouping) | `MatrixView` | D-15 |
| Recurring tasks | `store.next_due_date`, `/complete` | repeat select | D-20 (richer rules deferred: D-25) |
| SQLite store | `sqlite_store.py` | none | D-22 |
| Custom fields | `validation.custom`, JSON column | `CustomFieldsEditor`, chips | D-24 |
| Pagination | none (client-side) | `Pager.jsx` | D-26 |
| Date range for lists and stats | `queries.task_date`, `date_*` params | `DateRangeBar`, `dates.presetRange` | D-26 |
| Custom-field sort and filter | `queries.sort_tasks`, `custom_matches` | `Toolbar` | D-27 |
| Search (title + custom values) | `queries.search_matches`, `?q` | `Toolbar` search box | D-29 |

## Tests and delivery

- `backend/tests/`: pytest, every API test parametrised over both stores.
- `frontend/src/test/`: Vitest + Testing Library.
- `.github/workflows/ci.yml`: backend tests, frontend tests and build, Docker compose smoke test of the brief's `curl` calls.
