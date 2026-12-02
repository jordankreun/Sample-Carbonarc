from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, url_for

from . import validation as v
from .errors import ApiError
from .queries import compute_stats, filter_tasks, sort_tasks
from .store import TaskStore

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
    return jsonify(compute_stats(_store().list(), v.today(request.args)))


@bp.get("/tasks/<int:task_id>")
def get_task(task_id: int):
    task = _store().get(task_id)
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.patch("/tasks/<int:task_id>")
def update_task(task_id: int):
    task = _store().update(task_id, v.update_payload(_json_body()))
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.put("/tasks/<int:task_id>/complete")
def complete_task(task_id: int):
    task = _store().set_completed(task_id, True)
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.put("/tasks/<int:task_id>/incomplete")
def uncomplete_task(task_id: int):
    task = _store().set_completed(task_id, False)
    if task is None:
        raise _not_found(task_id)
    return _task_json(task)


@bp.delete("/tasks/<int:task_id>")
def delete_task(task_id: int):
    if not _store().delete(task_id):
        raise _not_found(task_id)
    return "", 204
