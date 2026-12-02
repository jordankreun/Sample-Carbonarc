import threading

from app.sqlite_store import SqliteTaskStore


def test_data_survives_a_new_store_on_the_same_file(tmp_path):
    path = str(tmp_path / "tasks.db")
    first = SqliteTaskStore(path)
    task = first.create("Persist me", important=True)
    first.set_completed(task.id, True)

    reopened = SqliteTaskStore(path)
    [loaded] = reopened.list()
    assert (loaded.title, loaded.important, loaded.completed) == ("Persist me", True, True)


def test_ids_not_reused_after_delete(tmp_path):
    store = SqliteTaskStore(str(tmp_path / "tasks.db"))
    a = store.create("a")
    store.delete(a.id)
    assert store.create("b").id == a.id + 1


def test_concurrent_creates_get_unique_ids(tmp_path):
    store = SqliteTaskStore(str(tmp_path / "tasks.db"))
    threads = [threading.Thread(target=lambda: [store.create("t") for _ in range(50)]) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    ids = [t.id for t in store.list()]
    assert len(ids) == 200 == len(set(ids))


def test_migrates_database_without_custom_column(tmp_path):
    import sqlite3
    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, "
                 "completed INTEGER NOT NULL DEFAULT 0, description TEXT NOT NULL DEFAULT '', "
                 "important INTEGER NOT NULL DEFAULT 0, due_date TEXT, created_at TEXT NOT NULL, "
                 "completed_at TEXT, recurrence TEXT)")
    conn.execute("INSERT INTO tasks (title, created_at, due_date) VALUES ('old', '2026-12-01T00:00:00Z', '2026-12-05')")
    conn.commit()
    conn.close()
    [task] = SqliteTaskStore(path).list()
    assert (task.title, task.custom) == ("old", {})
    assert str(task.scheduled_date) == "2026-12-05"  # backfilled from due_date
