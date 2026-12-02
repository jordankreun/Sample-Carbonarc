"""Filtering, sorting and stats over a list of tasks. Pure functions, easy to test.
(A database store would push these into SQL instead.)"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from .store import Task


def filter_tasks(tasks: list[Task], q: dict, today: date) -> list[Task]:
    out = []
    for t in tasks:
        if q["status"] == "active" and t.archived:
            continue
        if q["status"] == "archived" and not t.archived:
            continue
        if q["important"] is not None and t.important != q["important"]:
            continue
        if q["overdue"] is not None and t.is_overdue(today) != q["overdue"]:
            continue
        if q["due_before"] and (t.due_date is None or t.due_date > q["due_before"]):
            continue
        if q["date_from"] or q["date_to"]:
            on = task_date(t, q["date_field"], q["utc_offset"])
            if on is None:
                continue
            if q["date_from"] and on < q["date_from"]:
                continue
            if q["date_to"] and on > q["date_to"]:
                continue
        out.append(t)
    return out


def task_date(task: Task, field: str, utc_offset_minutes: int) -> date | None:
    """The calendar day a date-range search compares (D-26). due_date is already a
    date; created_at/completed_at are UTC timestamps, turned into the caller's
    local day (2026-12-03T01:00:00Z is Dec 2 in Pacific time)."""
    if field == "due_date":
        return task.due_date
    stamp = getattr(task, field)
    if not stamp:
        return None
    at = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    return (at + timedelta(minutes=utc_offset_minutes)).date()


def sort_tasks(tasks: list[Task], field: str, descending: bool) -> list[Task]:
    if field == "due_date":
        # No due date always sorts last, whatever the order; ties: important first, then id.
        dated = sorted((t for t in tasks if t.due_date),
                       key=lambda t: (t.due_date, not t.important, t.id), reverse=descending)
        return dated + [t for t in tasks if not t.due_date]
    keys = {
        "created_at": lambda t: t.id,  # ids are monotonic, so id order == creation order
        "important": lambda t: (not t.important, t.id),  # important first
        "title": lambda t: (t.title.casefold(), t.id),
    }
    return sorted(tasks, key=keys[field], reverse=descending)


def compute_stats(tasks: list[Task], today: date) -> dict:
    def bucket(items):
        completed = sum(t.completed for t in items)
        return {
            "total": len(items),
            "completed": completed,
            "pending": len(items) - completed,
            "overdue": sum(t.is_overdue(today) for t in items),
        }

    stats = bucket(tasks)
    stats["by_importance"] = {
        "important": bucket([t for t in tasks if t.important]),
        "not_important": bucket([t for t in tasks if not t.important]),
    }
    return stats
