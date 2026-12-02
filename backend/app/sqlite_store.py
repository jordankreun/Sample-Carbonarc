"""SQLite-backed TaskStore (nice-to-have N-6): same interface, data survives restarts.

Routes don't change at all; ``create_app`` picks the store from ``STORE``.
Filtering, sorting and stats still run in Python over ``list()`` (fine at this
scale); a bigger app would push those into SQL.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import date

from .store import EDITABLE_FIELDS, Task, TaskStore, utc_now_iso

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,  -- AUTOINCREMENT: ids never reused
    title        TEXT    NOT NULL,
    completed    INTEGER NOT NULL DEFAULT 0,
    description  TEXT    NOT NULL DEFAULT '',
    important    INTEGER NOT NULL DEFAULT 0 CHECK (important IN (0, 1)),
    due_date     TEXT,
    created_at   TEXT    NOT NULL,
    completed_at TEXT,
    recurrence   TEXT,
    custom       TEXT    NOT NULL DEFAULT '{}',  -- JSON object
    scheduled_date TEXT  -- recurring series anchor; snooze moves due_date only (D-28)
)
"""
COLUMNS = ("id, title, completed, description, important, due_date, created_at, completed_at, recurrence, custom, "
           "scheduled_date")


def _row_to_task(row) -> Task:
    (id_, title, completed, description, important, due, created_at, completed_at, recurrence, custom,
     scheduled) = row
    return Task(id=id_, title=title, completed=bool(completed), description=description,
                important=bool(important), due_date=date.fromisoformat(due) if due else None,
                created_at=created_at, completed_at=completed_at, recurrence=recurrence,
                custom=json.loads(custom or "{}"),
                scheduled_date=date.fromisoformat(scheduled) if scheduled else None)


def _to_db(key, value):
    if key in ("due_date", "scheduled_date") and value is not None:
        return value.isoformat()
    if key == "custom":
        return json.dumps(value)
    return int(value) if isinstance(value, bool) else value


class SqliteTaskStore(TaskStore):
    def __init__(self, path: str = "tasks.db") -> None:
        # One connection shared across threads, serialised by our own lock.
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute(SCHEMA)
            # Tiny migration for databases created before custom fields existed.
            cols = {r[1] for r in self._conn.execute("PRAGMA table_info(tasks)")}
            if "custom" not in cols:
                self._conn.execute("ALTER TABLE tasks ADD COLUMN custom TEXT NOT NULL DEFAULT '{}'")
            if "scheduled_date" not in cols:
                self._conn.execute("ALTER TABLE tasks ADD COLUMN scheduled_date TEXT")
                self._conn.execute("UPDATE tasks SET scheduled_date = due_date")

    def _fetch(self, task_id: int) -> Task | None:
        row = self._conn.execute(f"SELECT {COLUMNS} FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return _row_to_task(row) if row else None

    def list(self) -> list[Task]:
        with self._lock:
            rows = self._conn.execute(f"SELECT {COLUMNS} FROM tasks ORDER BY id").fetchall()
        return [_row_to_task(r) for r in rows]

    def create(self, title, description="", important=False, due_date=None, recurrence=None,
               custom=None) -> Task:
        with self._lock, self._conn:
            cur = self._conn.execute(
                "INSERT INTO tasks (title, description, important, due_date, created_at, recurrence, custom, "
                "scheduled_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (title, description, int(important), _to_db("due_date", due_date), utc_now_iso(), recurrence,
                 json.dumps(custom or {}), _to_db("due_date", due_date)),
            )
            return self._fetch(cur.lastrowid)

    def get(self, task_id: int) -> Task | None:
        with self._lock:
            return self._fetch(task_id)

    def update(self, task_id: int, changes: dict) -> Task | None:
        unknown = set(changes) - set(EDITABLE_FIELDS)
        if unknown:
            raise ValueError(f"Not editable: {sorted(unknown)}")
        # Column names come from the EDITABLE_FIELDS allow-list, values are bound parameters.
        assignments = ", ".join(f"{key} = ?" for key in changes)
        with self._lock, self._conn:
            if self._fetch(task_id) is None:
                return None
            self._conn.execute(f"UPDATE tasks SET {assignments} WHERE id = ?",
                               [_to_db(k, v) for k, v in changes.items()] + [task_id])
            return self._fetch(task_id)

    def set_completed(self, task_id: int, completed: bool) -> tuple[Task | None, bool]:
        with self._lock, self._conn:
            task = self._fetch(task_id)
            if task is None:
                return None, False
            changed = task.completed != completed
            if changed:
                self._conn.execute("UPDATE tasks SET completed = ?, completed_at = ? WHERE id = ?",
                                   (int(completed), utc_now_iso() if completed else None, task_id))
            return self._fetch(task_id), changed

    def delete(self, task_id: int) -> bool:
        with self._lock, self._conn:
            return self._conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount > 0
