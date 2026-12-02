import pytest

from app import create_app
from app.sqlite_store import SqliteTaskStore
from app.store import InMemoryTaskStore


# Every API test runs against both stores, so they're held to the same contract.
@pytest.fixture(params=["memory", "sqlite"])
def store(request, tmp_path):
    if request.param == "sqlite":
        return SqliteTaskStore(str(tmp_path / "tasks.db"))
    return InMemoryTaskStore()


@pytest.fixture
def client(store):
    # A fresh app (and fresh store) per test: no shared state.
    return create_app(store).test_client()


@pytest.fixture
def make_task(client):
    def _make(title="Write report"):
        resp = client.post("/tasks", json={"title": title})
        assert resp.status_code == 201
        return resp.get_json()
    return _make
