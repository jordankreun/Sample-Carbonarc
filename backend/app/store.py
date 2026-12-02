"""Task storage behind a small interface.

Routes depend on ``TaskStore``, not on a dict, so a database-backed store can
replace ``InMemoryTaskStore`` without touching the API layer.
"""
from __future__ import annotations

import calendar
import threading
from abc import ABC, abstractmethod
import copy
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone

RECURRENCES = ("daily", "weekly", "monthly")


def advance(d: date, recurrence: str) -> date:
    """One step of a recurrence. Monthly clamps to the month's last day (Jan 31 -> Feb 28)."""
    if recurrence == "daily":
        return d + timedelta(days=1)
    if recurrence == "weekly":
        return d + timedelta(weeks=1)
    year, month = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def next_due_date(due: date, recurrence: str, today: date) -> date:
    """Next occurrence after completing: step from the old due date until it is
    after today, so finishing an overdue daily task doesn't create another
    overdue task (DECISIONS D-20)."""
    nxt = advance(due, recurrence)
    while nxt <= today:
        nxt = advance(nxt, recurrence)
    return nxt


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Task:
    id: int
    title: str
    completed: bool = False
    description: str = ""
    important: bool = False
    due_date: date | None = None
    created_at: str = field(default_factory=lambda: utc_now_iso())  # looked up at call time
    completed_at: str | None = None
    recurrence: str | None = None
    custom: dict = field(default_factory=dict)
    # The date a recurring occurrence was scheduled for. Snoozing moves due_date
    # only, so the series stays anchored to this date (D-28).
    scheduled_date: date | None = None

    @property
    def archived(self) -> bool:
        # Archive is derived from completion (DECISIONS D-16).
        return self.completed

    def is_overdue(self, today: date) -> bool:
        return not self.completed and self.due_date is not None and self.due_date < today

    def to_dict(self, today: date) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
            "description": self.description,
            "important": self.important,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "overdue": self.is_overdue(today),
            "recurrence": self.recurrence,
            "custom": dict(self.custom),
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
        }


# Fields a client may change through PATCH. Completion has its own routes.
EDITABLE_FIELDS = ("title", "description", "important", "due_date", "recurrence", "custom", "scheduled_date")


class TaskStore(ABC):
    @abstractmethod
    def list(self) -> list[Task]: ...

    @abstractmethod
    def create(self, title: str, description: str = "", important: bool = False,
               due_date: date | None = None, recurrence: str | None = None,
               custom: dict | None = None) -> Task: ...

    @abstractmethod
    def get(self, task_id: int) -> Task | None: ...

    @abstractmethod
    def update(self, task_id: int, changes: dict) -> Task | None: ...

    @abstractmethod
    def set_completed(self, task_id: int, completed: bool) -> tuple[Task | None, bool]:
        """Returns (task, changed). Only one caller ever sees changed=True for a
        given transition, so follow-up work (like the next recurrence) runs once."""

    @abstractmethod
    def delete(self, task_id: int) -> bool: ...


def _copy(task: Task) -> Task:
    return replace(task, custom=copy.deepcopy(task.custom))


class InMemoryTaskStore(TaskStore):
    """Dict-backed store. A lock guards the dict and the id counter so
    concurrent requests can't produce duplicate ids or lost updates.
    Callers always get copies, so they can't mutate stored state unlocked."""

    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def list(self) -> list[Task]:
        with self._lock:
            return [_copy(t) for t in sorted(self._tasks.values(), key=lambda t: t.id)]

    def create(self, title, description="", important=False, due_date=None, recurrence=None,
               custom=None) -> Task:
        with self._lock:
            task = Task(id=self._next_id, title=title, description=description,
                        important=important, due_date=due_date, recurrence=recurrence,
                        custom=dict(custom or {}), scheduled_date=due_date)
            self._tasks[task.id] = task
            self._next_id += 1  # ids are never reused after delete
            return _copy(task)

    def get(self, task_id: int) -> Task | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return _copy(task) if task else None

    def update(self, task_id: int, changes: dict) -> Task | None:
        unknown = set(changes) - set(EDITABLE_FIELDS)
        if unknown:
            raise ValueError(f"Not editable: {sorted(unknown)}")
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            for key, value in changes.items():
                setattr(task, key, value)
            return _copy(task)

    def set_completed(self, task_id: int, completed: bool) -> tuple[Task | None, bool]:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None, False
            changed = task.completed != completed
            if changed:
                # Keep the first completion time on a repeat complete.
                task.completed_at = utc_now_iso() if completed else None
                task.completed = completed
            return _copy(task), changed

    def delete(self, task_id: int) -> bool:
        with self._lock:
            return self._tasks.pop(task_id, None) is not None
