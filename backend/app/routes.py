from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, url_for

from .errors import ApiError
from .store import TaskStore

bp = Blueprint("tasks", __name__)

MAX_TITLE_LENGTH = 200


def _store() -> TaskStore:
    return current_app.extensions["task_store"]


def _not_found(task_id: int) -> ApiError:
    return ApiError(404, "not_found", f"Task {task_id} not found")


def _validate_title(payload) -> str:
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_json", "Request body must be a JSON object")
    if "title" not in payload:
        raise ApiError(400, "validation_error", "'title' is required", field="title")
    title = payload["title"]
    if not isinstance(title, str):
        raise ApiError(400, "validation_error", "'title' must be a string", field="title")
    title = title.strip()
    if not title:
        raise ApiError(400, "validation_error", "'title' must not be empty", field="title")
    if len(title) > MAX_TITLE_LENGTH:
        raise ApiError(
            400, "validation_error",
            f"'title' must be at most {MAX_TITLE_LENGTH} characters", field="title",
        )
    return title


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/tasks")
def list_tasks():
    return jsonify([t.to_dict() for t in _store().list()])


@bp.post("/tasks")
def create_task():
    if not request.is_json:
        raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json")
    payload = request.get_json(silent=True)
    if payload is None:
        raise ApiError(400, "invalid_json", "Request body is not valid JSON")
    task = _store().create(_validate_title(payload))
    resp = jsonify(task.to_dict())
    resp.status_code = 201
    resp.headers["Location"] = url_for("tasks.list_tasks") + f"/{task.id}"
    return resp


# Registered before /tasks/<int:task_id> routes; <int:> also keeps "stats" from matching an id.
@bp.get("/tasks/stats")
def task_stats():
    return jsonify(_store().stats())


@bp.put("/tasks/<int:task_id>/complete")
def complete_task(task_id: int):
    task = _store().set_completed(task_id, True)
    if task is None:
        raise _not_found(task_id)
    return jsonify(task.to_dict())


@bp.delete("/tasks/<int:task_id>")
def delete_task(task_id: int):
    if not _store().delete(task_id):
        raise _not_found(task_id)
    return "", 204
