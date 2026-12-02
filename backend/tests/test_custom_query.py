"""Sort and filter by custom field values (D-27)."""
import pytest


@pytest.fixture
def tasks(client):
    rows = [("a", {"estimate": 5, "client": "acme"}), ("b", {"estimate": 1.5, "client": "Globex"}),
            ("c", {"estimate": "large", "client": "ACME"}), ("d", {"estimate": True}),
            ("e", {}), ("f", {"estimate": 12, "billable": False})]
    for title, custom in rows:
        assert client.post("/tasks", json={"title": title, "custom": custom}).status_code == 201


def titles(client, query):
    resp = client.get(f"/tasks?{query}")
    assert resp.status_code == 200, resp.get_json()
    return [t["title"] for t in resp.get_json()]


def test_sort_numbers_then_text_then_bools_missing_last(client, tasks):
    assert titles(client, "sort=custom:estimate") == ["b", "a", "f", "c", "d", "e"]
    # Descending reverses the values but missing still goes last.
    assert titles(client, "sort=custom:estimate&order=desc") == ["d", "c", "f", "a", "b", "e"]


def test_text_sort_ignores_case(client, tasks):
    assert titles(client, "sort=custom:client") == ["a", "c", "b", "d", "e", "f"]


def test_filter_by_field_presence_and_value(client, tasks):
    assert titles(client, "custom_field=billable") == ["f"]
    assert titles(client, "custom_field=client&custom_value=ACME") == ["a", "c"]
    assert titles(client, "custom_field=estimate&custom_value=5") == ["a"]
    assert titles(client, "custom_field=estimate&custom_value=true") == ["d"]
    assert titles(client, "custom_field=billable&custom_value=false") == ["f"]


def test_filter_and_sort_together(client, tasks):
    assert titles(client, "custom_field=client&sort=custom:estimate&order=desc") == ["c", "a", "b"]


@pytest.mark.parametrize("query, field", [
    ("sort=custom:", "sort"),
    ("sort=custom:Bad-Name", "sort"),
    ("custom_field=Not OK", "custom_field"),
    ("custom_value=x", "custom_value"),
])
def test_bad_custom_query(client, query, field):
    resp = client.get(f"/tasks?{query}")
    assert resp.status_code == 400 and resp.get_json()["error"]["field"] == field
