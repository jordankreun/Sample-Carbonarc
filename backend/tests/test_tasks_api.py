"""API tests: happy paths for every route, then each error case from the PRD."""
import threading

import pytest

from app.store import InMemoryTaskStore


def assert_error(resp, status, code):
    assert resp.status_code == status
    assert resp.is_json
    body = resp.get_json()["error"]
    assert body["code"] == code
    assert body["message"]
    return body


# --- happy paths ---------------------------------------------------------

def test_list_starts_empty(client):
    resp = client.get("/tasks")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_create_returns_task_and_location(client):
    resp = client.post("/tasks", json={"title": "  Write report  "})
    assert resp.status_code == 201
    task = resp.get_json()
    assert task["id"] == 1
    assert task["title"] == "Write report"  # trimmed
    assert task["completed"] is False
    assert task["created_at"].endswith("Z")
    assert resp.headers["Location"].endswith("/tasks/1")


def test_create_ignores_client_owned_fields(client):
    task = client.post("/tasks", json={"title": "x", "id": 99, "completed": True}).get_json()
    assert task["id"] == 1 and task["completed"] is False


def test_full_lifecycle_and_stats(client, make_task):
    a, b, _ = make_task("a"), make_task("b"), make_task("c")
    assert [t["title"] for t in client.get("/tasks").get_json()] == ["a", "b", "c"]

    done = client.put(f"/tasks/{a['id']}/complete")
    assert done.status_code == 200 and done.get_json()["completed"] is True

    assert client.delete(f"/tasks/{b['id']}").status_code == 204

    stats = client.get("/tasks/stats").get_json()
    assert {k: stats[k] for k in ("total", "completed", "pending")} == {"total": 2, "completed": 1, "pending": 1}


def test_complete_is_idempotent(client, make_task):
    task = make_task()
    client.put(f"/tasks/{task['id']}/complete")
    resp = client.put(f"/tasks/{task['id']}/complete")
    assert resp.status_code == 200 and resp.get_json()["completed"] is True


def test_ids_are_not_reused_after_delete(client, make_task):
    first = make_task()
    client.delete(f"/tasks/{first['id']}")
    assert make_task()["id"] == first["id"] + 1


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


# --- validation ----------------------------------------------------------

@pytest.mark.parametrize("payload, message_part", [
    ({}, "required"),
    ({"title": ""}, "empty"),
    ({"title": "   "}, "empty"),
    ({"title": 123}, "string"),
    ({"title": None}, "string"),
    ({"title": "x" * 201}, "200"),
])
def test_create_rejects_bad_title(client, payload, message_part):
    body = assert_error(client.post("/tasks", json=payload), 400, "validation_error")
    assert body["field"] == "title"
    assert message_part in body["message"]


def test_create_accepts_max_length_title(client):
    assert client.post("/tasks", json={"title": "x" * 200}).status_code == 201


def test_create_rejects_malformed_json(client):
    resp = client.post("/tasks", data="{not json", content_type="application/json")
    assert_error(resp, 400, "invalid_json")


def test_create_rejects_non_object_json(client):
    assert_error(client.post("/tasks", json=["a"]), 400, "invalid_json")


def test_create_rejects_non_json_content_type(client):
    resp = client.post("/tasks", data="title=x", content_type="application/x-www-form-urlencoded")
    assert_error(resp, 415, "unsupported_media_type")


def test_create_rejects_oversized_body(client):
    resp = client.post("/tasks", data="x" * (17 * 1024), content_type="application/json")
    assert_error(resp, 413, "payload_too_large")


# --- not found / wrong method -------------------------------------------

@pytest.mark.parametrize("method, path", [
    ("put", "/tasks/999/complete"),
    ("delete", "/tasks/999"),
    ("put", "/tasks/abc/complete"),
    ("get", "/nope"),
])
def test_missing_resources_return_json_404(client, method, path):
    assert_error(getattr(client, method)(path), 404, "not_found")


def test_delete_twice_returns_404(client, make_task):
    task = make_task()
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert_error(client.delete(f"/tasks/{task['id']}"), 404, "not_found")


def test_wrong_method_returns_json_405(client):
    assert_error(client.patch("/tasks"), 405, "method_not_allowed")


def test_unexpected_error_hides_internals(client, monkeypatch):
    def boom():
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr(InMemoryTaskStore, "list", lambda self: boom())
    body = assert_error(client.get("/tasks"), 500, "internal_error")
    assert "secret" not in body["message"]


# --- store concurrency ---------------------------------------------------

def test_store_concurrent_creates_get_unique_ids():
    store = InMemoryTaskStore()
    threads = [threading.Thread(target=lambda: [store.create("t") for _ in range(100)]) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    ids = [t.id for t in store.list()]
    assert len(ids) == 800 == len(set(ids))


def test_cors_allows_frontend_origin(client):
    resp = client.get("/tasks", headers={"Origin": "http://localhost:3000"})
    assert resp.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
