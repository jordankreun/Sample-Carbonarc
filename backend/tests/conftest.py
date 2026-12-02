import pytest

from app import create_app


@pytest.fixture
def client():
    # A fresh app (and fresh in-memory store) per test: no shared state.
    return create_app().test_client()


@pytest.fixture
def make_task(client):
    def _make(title="Write report"):
        resp = client.post("/tasks", json={"title": title})
        assert resp.status_code == 201
        return resp.get_json()
    return _make
