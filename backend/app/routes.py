from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, url_for

from . import validation as v
from .errors import ApiError
from .queries import compute_stats, filter_tasks, sort_tasks
from .store import TaskStore, next_due_date

bp = Blueprint("tasks", __name__)


def _store() -> TaskStore:
    return current_app.extensions["task_store"]


def _not_found(task_id: int) -> ApiError:
    return ApiError(404, "not_found", f"Task {task_id} not found")


def _json_body():
    if not request.is_json:
        raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json")
    payload = request.get_json(silent=True)
    if payload is None:
        raise ApiError(400, "invalid_json", "Request body is not valid JSON")
    return payload


def _task_json(task, status=200):
    resp = jsonify(task.to_dict(v.today(request.args)))
    resp.status_code = status
    return resp


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/tasks")
def list_tasks():
    today = v.today(request.args)
    q = v.list_query(request.args)
    tasks = sort_tasks(filter_tasks(_store().list(), q, today), q["sort"], q["descending"])
    return jsonify([t.to_dict(today) for t in tasks])


@bp.post("/tasks")
def create_task():
    task = _store().create(**v.create_payload(_json_body()))
    resp = _task_json(task, 201)
    resp.headers["Location"] = url_for("tasks.list_tasks") + f"/{task.id}"
    return resp


# <int:task_id> means "stats" can never be read as an id.
@bp.get("/tasks/stats")
def task_stats():
    # Takes the same optional date range as GET /tasks (D-26); with no params it
    # is all-time, as the brief expects. Overdue/pending are as of today.
    today = v.today(request.args)
    q = v.list_query(request.args)
    return jsonify(compute_stats(filter_tasks(_store().list(), q, today), today))


@bp.get("/tasks/<int:task_id>")
def get_task(task_id: int):
    task = _store().get(task_id)
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.patch("/tasks/<int:task_id>")
def update_task(task_id: int):
    changes = v.update_payload(_json_body())
    current = _store().get(task_id)
    if current is None:
        raise _not_found(task_id)
    v.check_recurrence_has_due_date({"due_date": current.due_date, "recurrence": current.recurrence, **changes})
    if "due_date" in changes:
        # Editing the due date reschedules the series; snoozing (below) does not.
        changes["scheduled_date"] = changes["due_date"]
    task = _store().update(task_id, changes)
    if task is None:  # deleted in between
        raise _not_found(task_id)
    return _task_json(task)


@bp.put("/tasks/<int:task_id>/snooze")
def snooze_task(task_id: int):
    """Move this occurrence's due date without moving a recurring series (D-28)."""
    due = v.snooze_payload(_json_body())
    if _store().get(task_id) is None:
        raise _not_found(task_id)
    task = _store().update(task_id, {"due_date": due})
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.put("/tasks/<int:task_id>/complete")
def complete_task(task_id: int):
    task, changed = _store().set_completed(task_id, True)
    if task is None:
        raise _not_found(task_id)
    resp = _task_json(task)
    if changed and task.recurrence and task.due_date:
        # Completing a recurring task archives this one and schedules the next (N-2).
        # Step from the scheduled date, not a snoozed due date, so the series
        # keeps its rhythm; skip any occurrence the snooze or today already passed (D-28).
        today = v.today(request.args)
        anchor = task.scheduled_date or task.due_date
        nxt_due = next_due_date(anchor, task.recurrence, max(today, task.due_date))
        nxt = _store().create(task.title, task.description, task.important, nxt_due, task.recurrence,
                              task.custom)
        body = resp.get_json()
        body["next_task"] = nxt.to_dict(today)
        resp = jsonify(body)
    return resp


@bp.put("/tasks/<int:task_id>/incomplete")
def uncomplete_task(task_id: int):
    task, _ = _store().set_completed(task_id, False)
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.delete("/tasks/<int:task_id>")
def delete_task(task_id: int):
    if not _store().delete(task_id):
        raise _not_found(task_id)
    return "", 204
