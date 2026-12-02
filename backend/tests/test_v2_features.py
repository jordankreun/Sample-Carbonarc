"""v2 features: description, important flag, due dates, archive, PATCH/snooze, filters, sort, stats."""
import pytest

TODAY = "2026-12-02"


def create(client, **fields):
    resp = client.post("/tasks", json={"title": "t", **fields})
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()


def ids(resp):
    return [t["id"] for t in resp.get_json()]


# --- create defaults and new fields -------------------------------------

def test_title_only_create_gets_defaults(client):
    task = create(client)
    assert task["description"] == ""
    assert task["important"] is False
    assert task["due_date"] is None
    assert task["completed_at"] is None
    assert task["overdue"] is False


def test_create_with_all_fields(client):
    task = create(client, description="**bold**", important=True, due_date="2026-12-05")
    assert (task["description"], task["important"], task["due_date"]) == ("**bold**", True, "2026-12-05")


@pytest.mark.parametrize("field, value", [
    ("important", 1), ("important", 0), ("important", "true"), ("important", None),
    ("due_date", "2026-02-30"), ("due_date", "12/05/2026"), ("due_date", "20261205"), ("due_date", 20261205),
    ("description", 5), ("description", "x" * 2001),
])
def test_create_rejects_bad_optional_fields(client, field, value):
    resp = client.post("/tasks", json={"title": "t", field: value})
    assert resp.status_code == 400
    assert resp.get_json()["error"]["field"] == field


def test_overdue_uses_callers_today(client):
    task = create(client, due_date="2026-12-01")
    assert client.get(f"/tasks/{task['id']}?today=2026-12-01").get_json()["overdue"] is False
    assert client.get(f"/tasks/{task['id']}?today=2026-12-02").get_json()["overdue"] is True


def test_completed_task_is_never_overdue(client):
    task = create(client, due_date="2020-01-01")
    assert client.put(f"/tasks/{task['id']}/complete").get_json()["overdue"] is False


def test_bad_today_is_rejected(client):
    assert client.get("/tasks/stats?today=tomorrow").status_code == 400


# --- archive (complete / incomplete) -----------------------------------

def test_complete_sets_completed_at_and_archives(client):
    a, b = create(client), create(client)
    done = client.put(f"/tasks/{a['id']}/complete").get_json()
    assert done["completed_at"]
    assert ids(client.get("/tasks?status=active")) == [b["id"]]
    assert ids(client.get("/tasks?status=archived")) == [a["id"]]
    assert ids(client.get("/tasks")) == [a["id"], b["id"]]  # brief: "list all tasks"


def test_complete_twice_keeps_first_completed_at(client):
    task = create(client)
    first = client.put(f"/tasks/{task['id']}/complete").get_json()["completed_at"]
    assert client.put(f"/tasks/{task['id']}/complete").get_json()["completed_at"] == first


def test_incomplete_restores(client):
    task = create(client)
    client.put(f"/tasks/{task['id']}/complete")
    restored = client.put(f"/tasks/{task['id']}/incomplete").get_json()
    assert restored["completed"] is False and restored["completed_at"] is None
    assert client.put("/tasks/999/incomplete").status_code == 404


# --- PATCH / snooze ------------------------------------------------------

def test_patch_updates_only_given_fields(client):
    task = create(client, important=False, due_date="2026-12-01")
    resp = client.patch(f"/tasks/{task['id']}", json={"important": True, "title": "  New  "})
    body = resp.get_json()
    assert resp.status_code == 200
    assert (body["title"], body["important"], body["due_date"]) == ("New", True, "2026-12-01")


def test_snooze_is_a_due_date_patch_and_null_clears(client):
    task = create(client, due_date="2026-12-01")
    snoozed = client.patch(f"/tasks/{task['id']}?today={TODAY}", json={"due_date": "2026-12-03"}).get_json()
    assert snoozed["due_date"] == "2026-12-03" and snoozed["overdue"] is False
    cleared = client.patch(f"/tasks/{task['id']}", json={"due_date": None}).get_json()
    assert cleared["due_date"] is None


def test_patch_cannot_change_server_owned_fields(client):
    task = create(client)
    resp = client.patch(f"/tasks/{task['id']}", json={"completed": True, "id": 5})
    assert resp.status_code == 400  # no editable fields given


def test_patch_validation_and_404(client):
    task = create(client)
    assert client.patch(f"/tasks/{task['id']}", json={"title": ""}).status_code == 400
    assert client.patch("/tasks/999", json={"title": "x"}).status_code == 404


# --- filters and sorting ------------------------------------------------

@pytest.fixture
def seeded(client):
    return [
        create(client, title="b", important=False, due_date="2026-12-10"),
        create(client, title="A", important=True),
        create(client, title="c", important=True, due_date="2026-11-30"),
        create(client, title="d", important=True, due_date="2026-12-03"),
    ]


def test_sort_by_due_date_puts_undated_last(client, seeded):
    b, a, c, d = seeded
    assert ids(client.get("/tasks?sort=due_date")) == [c["id"], d["id"], b["id"], a["id"]]
    assert ids(client.get("/tasks?sort=due_date&order=desc")) == [b["id"], d["id"], c["id"], a["id"]]


def test_sort_by_importance_and_title(client, seeded):
    b, a, c, d = seeded
    assert ids(client.get("/tasks?sort=important")) == [a["id"], c["id"], d["id"], b["id"]]
    assert ids(client.get("/tasks?sort=title")) == [a["id"], b["id"], c["id"], d["id"]]


def test_filters(client, seeded):
    b, a, c, d = seeded
    assert ids(client.get(f"/tasks?overdue=true&today={TODAY}")) == [c["id"]]
    assert ids(client.get("/tasks?important=true")) == [a["id"], c["id"], d["id"]]
    assert ids(client.get("/tasks?important=false")) == [b["id"]]
    assert ids(client.get("/tasks?due_before=2026-12-03")) == [c["id"], d["id"]]


@pytest.mark.parametrize("query", ["status=done", "sort=colour", "order=up", "important=1", "important=yes", "sort=priority", "overdue=yes", "due_before=soon"])
def test_bad_query_params_are_400(client, query):
    assert client.get(f"/tasks?{query}").status_code == 400


# --- stats -------------------------------------------------------------

def test_stats_breakdown(client, seeded):
    b, a, c, d = seeded
    client.put(f"/tasks/{d['id']}/complete")
    stats = client.get(f"/tasks/stats?today={TODAY}").get_json()
    assert (stats["total"], stats["completed"], stats["pending"], stats["overdue"]) == (4, 1, 3, 1)
    assert stats["by_importance"]["important"] == {"total": 3, "completed": 1, "pending": 2, "overdue": 1}
    assert stats["by_importance"]["not_important"] == {"total": 1, "completed": 0, "pending": 1, "overdue": 0}
    for key in ("total", "completed", "pending", "overdue"):
        assert sum(row[key] for row in stats["by_importance"].values()) == stats[key]


def test_stats_buckets_present_when_empty(client):
    stats = client.get("/tasks/stats").get_json()
    assert set(stats["by_importance"]) == {"important", "not_important"}
    assert stats["by_importance"]["important"]["total"] == 0
