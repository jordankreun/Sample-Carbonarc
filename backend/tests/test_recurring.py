"""Recurring tasks (nice-to-have N-2)."""
from datetime import date

import pytest

from app.store import advance, next_due_date


@pytest.mark.parametrize("start, rule, expected", [
    ("2026-12-02", "daily", "2026-12-03"),
    ("2026-12-31", "daily", "2027-01-01"),
    ("2026-12-02", "weekly", "2026-12-09"),
    ("2026-01-31", "monthly", "2026-02-28"),   # clamps to month end
    ("2028-01-31", "monthly", "2028-02-29"),   # leap year
    ("2026-12-15", "monthly", "2027-01-15"),   # year rollover
])
def test_advance(start, rule, expected):
    assert advance(date.fromisoformat(start), rule).isoformat() == expected


def test_next_due_date_skips_past_occurrences():
    # Daily task 5 days overdue, completed today: next one is tomorrow, not 4 days ago.
    assert next_due_date(date(2026, 11, 27), "daily", date(2026, 12, 2)) == date(2026, 12, 3)
    # On time: just one step.
    assert next_due_date(date(2026, 12, 2), "weekly", date(2026, 12, 2)) == date(2026, 12, 9)


def test_completing_recurring_task_creates_next(client):
    task = client.post("/tasks", json={"title": "Standup notes", "important": True, "due_date": "2026-12-02",
                                       "recurrence": "daily", "description": "d"}).get_json()
    body = client.put(f"/tasks/{task['id']}/complete?today=2026-12-02").get_json()
    assert body["completed"] is True
    nxt = body["next_task"]
    assert (nxt["title"], nxt["important"], nxt["description"], nxt["recurrence"], nxt["due_date"], nxt["completed"]) == \
        ("Standup notes", True, "d", "daily", "2026-12-03", False)
    # Completing again must not create another one.
    again = client.put(f"/tasks/{task['id']}/complete?today=2026-12-02").get_json()
    assert "next_task" not in again
    assert len(client.get("/tasks").get_json()) == 2


def test_non_recurring_complete_has_no_next_task(client):
    task = client.post("/tasks", json={"title": "once"}).get_json()
    assert "next_task" not in client.put(f"/tasks/{task['id']}/complete").get_json()


def test_recurrence_requires_due_date(client):
    resp = client.post("/tasks", json={"title": "x", "recurrence": "daily"})
    assert resp.status_code == 400 and resp.get_json()["error"]["field"] == "recurrence"
    task = client.post("/tasks", json={"title": "x", "recurrence": "weekly", "due_date": "2026-12-02"}).get_json()
    # Can't clear the due date of a recurring task...
    assert client.patch(f"/tasks/{task['id']}", json={"due_date": None}).status_code == 400
    # ...but can clear both together.
    assert client.patch(f"/tasks/{task['id']}", json={"due_date": None, "recurrence": None}).status_code == 200


def test_bad_recurrence_value(client):
    resp = client.post("/tasks", json={"title": "x", "due_date": "2026-12-02", "recurrence": "hourly"})
    assert resp.status_code == 400
