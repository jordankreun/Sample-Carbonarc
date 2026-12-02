"""Date-range search (?date_field, ?date_from, ?date_to, ?utc_offset; D-26)."""
import pytest

import app.sqlite_store
import app.store


def complete_at(client, monkeypatch, title, when):
    for mod in (app.store, app.sqlite_store):
        monkeypatch.setattr(mod, "utc_now_iso", lambda: when)
    task = client.post("/tasks", json={"title": title}).get_json()
    client.put(f"/tasks/{task['id']}/complete")
    return task["id"]


@pytest.fixture
def done(client, monkeypatch):
    complete_at(client, monkeypatch, "nov30", "2026-11-30T12:00:00Z")
    complete_at(client, monkeypatch, "dec1", "2026-12-01T12:00:00Z")
    # 01:00 UTC on Dec 3 is still Dec 2 in Pacific time (UTC-8).
    complete_at(client, monkeypatch, "dec2-pt", "2026-12-03T01:00:00Z")
    client.post("/tasks", json={"title": "open"})


def titles(client, query):
    resp = client.get(f"/tasks?status=archived&{query}")
    assert resp.status_code == 200
    return sorted(t["title"] for t in resp.get_json())


def test_range_is_inclusive(client, done):
    assert titles(client, "date_field=completed_at&date_from=2026-12-01&date_to=2026-12-01") == ["dec1"]
    assert titles(client, "date_field=completed_at&date_from=2026-11-30&date_to=2026-12-03") == ["dec1", "dec2-pt", "nov30"]


def test_open_ended_bounds(client, done):
    assert titles(client, "date_field=completed_at&date_from=2026-12-01") == ["dec1", "dec2-pt"]
    assert titles(client, "date_field=completed_at&date_to=2026-11-30") == ["nov30"]


def test_uses_callers_time_zone(client, done):
    assert titles(client, "date_field=completed_at&date_from=2026-12-02&date_to=2026-12-02") == []
    assert titles(client, "date_field=completed_at&date_from=2026-12-02&date_to=2026-12-02&utc_offset=-480") == ["dec2-pt"]


def test_open_tasks_excluded_by_range(client, done):
    titles_all = sorted(t["title"] for t in client.get("/tasks?date_field=completed_at&date_from=2026-01-01").get_json())
    assert "open" not in titles_all


@pytest.mark.parametrize("query, field", [
    ("date_from=2026-13-01", "date_from"),
    ("date_to=yesterday", "date_to"),
    ("date_from=2026-12-02&date_to=2026-12-01", "date_from"),
    ("date_field=updated_at&date_from=2026-12-01", "date_field"),
    ("utc_offset=abc", "utc_offset"),
    ("utc_offset=900", "utc_offset"),
])
def test_bad_range_params(client, query, field):
    resp = client.get(f"/tasks?{query}")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["field"] == field


def test_due_date_range_is_default_and_covers_open_tasks(client):
    for title, due in [("a", "2026-12-01"), ("b", "2026-12-05"), ("c", None)]:
        client.post("/tasks", json={"title": title, "due_date": due})
    done = client.post("/tasks", json={"title": "d", "due_date": "2026-12-04"}).get_json()
    client.put(f"/tasks/{done['id']}/complete")
    got = sorted(t["title"] for t in client.get("/tasks?date_from=2026-12-02&date_to=2026-12-31").get_json())
    assert got == ["b", "d"]  # undated "c" never matches a date range
    active = [t["title"] for t in client.get("/tasks?status=active&date_to=2026-12-02").get_json()]
    assert active == ["a"]


def test_created_at_range(client, monkeypatch):
    for mod in (app.store, app.sqlite_store):
        monkeypatch.setattr(mod, "utc_now_iso", lambda: "2026-11-20T10:00:00Z")
    client.post("/tasks", json={"title": "old"})
    for mod in (app.store, app.sqlite_store):
        monkeypatch.setattr(mod, "utc_now_iso", lambda: "2026-12-02T10:00:00Z")
    client.post("/tasks", json={"title": "new"})
    got = [t["title"] for t in client.get("/tasks?date_field=created_at&date_from=2026-12-01").get_json()]
    assert got == ["new"]


def test_stats_follow_the_date_range(client):
    for due in ("2026-11-20", "2026-12-01", "2026-12-03"):
        client.post("/tasks", json={"title": due, "due_date": due})
    client.post("/tasks", json={"title": "undated"})
    all_time = client.get("/tasks/stats?today=2026-12-02").get_json()
    assert (all_time["total"], all_time["overdue"]) == (4, 2)
    week = client.get("/tasks/stats?today=2026-12-02&date_from=2026-11-30&date_to=2026-12-06").get_json()
    assert (week["total"], week["pending"], week["overdue"]) == (2, 2, 1)
    assert client.get("/tasks/stats?date_from=bad").status_code == 400
