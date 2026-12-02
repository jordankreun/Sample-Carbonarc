"""Custom fields (D-24): free-form, flat key/value pairs on each task."""
import pytest


def create(client, **fields):
    resp = client.post("/tasks", json={"title": "t", **fields})
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()


def test_defaults_to_empty_object(client):
    assert create(client)["custom"] == {}


def test_create_with_custom_fields(client):
    task = create(client, custom={"client": " Acme ", "estimate_hours": 2.5, "billable": True, "count": 3})
    assert task["custom"] == {"client": "Acme", "estimate_hours": 2.5, "billable": True, "count": 3}
    assert client.get(f"/tasks/{task['id']}").get_json()["custom"] == task["custom"]


@pytest.mark.parametrize("custom", [
    ["a"],                                   # not an object
    {"Client": "x"},                         # uppercase key
    {"has space": "x"},
    {"": "x"},
    {"k" * 41: "x"},                         # key too long
    {"k": None},                             # no nulls
    {"k": ["a"]},                            # no nesting
    {"k": {"a": 1}},
    {"k": "x" * 201},                        # value too long
    {f"k{i}": i for i in range(21)},         # too many fields
])
def test_rejects_invalid_custom(client, custom):
    resp = client.post("/tasks", json={"title": "t", "custom": custom})
    assert resp.status_code == 400
    assert resp.get_json()["error"]["field"] == "custom"


def test_accepts_limits(client):
    custom = {f"k{i}": "x" * 200 for i in range(20)}
    custom["k0"] = "y" * 200
    assert create(client, custom=custom)["custom"]["k0"] == "y" * 200


def test_patch_replaces_whole_object(client):
    task = create(client, custom={"client": "Acme", "sprint": 4})
    body = client.patch(f"/tasks/{task['id']}", json={"custom": {"client": "Globex"}}).get_json()
    assert body["custom"] == {"client": "Globex"}  # "sprint" removed: PATCH replaces `custom` as a whole
    cleared = client.patch(f"/tasks/{task['id']}", json={"custom": {}}).get_json()
    assert cleared["custom"] == {}


def test_patching_other_fields_keeps_custom(client):
    task = create(client, custom={"client": "Acme"})
    body = client.patch(f"/tasks/{task['id']}", json={"title": "renamed"}).get_json()
    assert body["custom"] == {"client": "Acme"}


def test_returned_custom_is_a_copy(client):
    # Changing a response can't change stored state (store hands out copies).
    task = create(client, custom={"a": "1"})
    task["custom"]["a"] = "changed"
    assert client.get(f"/tasks/{task['id']}").get_json()["custom"] == {"a": "1"}


def test_recurring_copy_keeps_custom(client):
    task = create(client, custom={"client": "Acme"}, due_date="2026-12-02", recurrence="daily")
    nxt = client.put(f"/tasks/{task['id']}/complete?today=2026-12-02").get_json()["next_task"]
    assert nxt["custom"] == {"client": "Acme"}
