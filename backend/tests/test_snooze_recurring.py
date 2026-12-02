"""Snoozing a recurring task keeps the series anchored (D-28)."""


def make(client, due, rule):
    return client.post("/tasks", json={"title": "Rent", "due_date": due, "recurrence": rule}).get_json()


def test_snooze_moves_due_date_but_not_schedule(client):
    t = make(client, "2026-12-01", "monthly")
    body = client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "2026-12-08"}).get_json()
    assert (body["due_date"], body["scheduled_date"]) == ("2026-12-08", "2026-12-01")


def test_next_occurrence_follows_schedule_not_snooze(client):
    t = make(client, "2026-12-01", "monthly")
    client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "2026-12-08"})
    nxt = client.put(f"/tasks/{t['id']}/complete?today=2026-12-08").get_json()["next_task"]
    assert (nxt["due_date"], nxt["scheduled_date"]) == ("2027-01-01", "2027-01-01")


def test_weekly_keeps_its_weekday_after_snooze(client):
    t = make(client, "2026-11-30", "weekly")  # Monday
    client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "2026-12-02"})  # Wednesday
    nxt = client.put(f"/tasks/{t['id']}/complete?today=2026-12-02").get_json()["next_task"]
    assert nxt["due_date"] == "2026-12-07"  # next Monday


def test_snooze_past_next_occurrence_skips_it(client):
    # Due Dec 1, snoozed to Jan 10: this occurrence covers the Jan 1 slot too,
    # so completing it (even early) schedules Feb 1, never a date before the snooze.
    t = make(client, "2026-12-01", "monthly")
    client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "2027-01-10"})
    nxt = client.put(f"/tasks/{t['id']}/complete?today=2026-12-20").get_json()["next_task"]
    assert nxt["due_date"] == "2027-02-01"


def test_editing_due_date_reschedules_the_series(client):
    t = make(client, "2026-12-01", "monthly")
    body = client.patch(f"/tasks/{t['id']}", json={"due_date": "2026-12-15"}).get_json()
    assert body["scheduled_date"] == "2026-12-15"
    nxt = client.put(f"/tasks/{t['id']}/complete?today=2026-12-15").get_json()["next_task"]
    assert nxt["due_date"] == "2027-01-15"


def test_snooze_errors(client):
    t = make(client, "2026-12-01", "monthly")
    assert client.put(f"/tasks/{t['id']}/snooze", json={}).status_code == 400
    assert client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "soon"}).get_json()["error"]["field"] == "due_date"
    assert client.put("/tasks/999/snooze", json={"due_date": "2026-12-08"}).status_code == 404


def test_snooze_non_recurring_task(client):
    t = client.post("/tasks", json={"title": "x", "due_date": "2026-12-01"}).get_json()
    body = client.put(f"/tasks/{t['id']}/snooze", json={"due_date": "2026-12-03"}).get_json()
    assert body["due_date"] == "2026-12-03"
