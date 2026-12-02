"""?q= search over titles and custom field values (D-29)."""
import pytest


@pytest.fixture
def tasks(client):
    for title, custom in [("Send Acme invoice", {}), ("Board deck", {"client": "ACME Corp"}),
                          ("Plan roadmap", {"estimate": 6}), ("Gym", {"billable": False})]:
        client.post("/tasks", json={"title": title, "custom": custom})


def titles(client, query):
    resp = client.get(f"/tasks?{query}")
    assert resp.status_code == 200
    return [t["title"] for t in resp.get_json()]


def test_matches_title_and_custom_values_case_insensitive(client, tasks):
    assert titles(client, "q=acme") == ["Send Acme invoice", "Board deck"]


def test_matches_numbers_and_bools_as_text(client, tasks):
    assert titles(client, "q=6") == ["Plan roadmap"]
    assert titles(client, "q=false") == ["Gym"]


def test_blank_query_matches_everything_and_combines_with_filters(client, tasks):
    assert len(titles(client, "q=%20%20")) == 4
    assert titles(client, "q=acme&custom_field=client") == ["Board deck"]


def test_search_does_not_match_field_names(client, tasks):
    assert titles(client, "q=client") == []


def test_query_too_long(client):
    resp = client.get("/tasks?q=" + "x" * 201)
    assert resp.status_code == 400 and resp.get_json()["error"]["field"] == "q"
