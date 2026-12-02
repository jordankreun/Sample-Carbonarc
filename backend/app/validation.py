"""Request validation. Each function returns clean values or raises ApiError(400)."""
from __future__ import annotations

from datetime import date, datetime, timezone

from .errors import ApiError
from .store import PRIORITY_LABELS, RECURRENCES

MAX_TITLE_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 2000

SORT_FIELDS = ("created_at", "due_date", "priority", "title")
STATUSES = ("all", "active", "archived")


def _invalid(field: str, message: str) -> ApiError:
    return ApiError(400, "validation_error", message, field=field)


def require_object(payload) -> dict:
    if not isinstance(payload, dict):
        raise ApiError(400, "invalid_json", "Request body must be a JSON object")
    return payload


def title(value) -> str:
    if not isinstance(value, str):
        raise _invalid("title", "'title' must be a string")
    value = value.strip()
    if not value:
        raise _invalid("title", "'title' must not be empty")
    if len(value) > MAX_TITLE_LENGTH:
        raise _invalid("title", f"'title' must be at most {MAX_TITLE_LENGTH} characters")
    return value


def description(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise _invalid("description", "'description' must be a string")
    if len(value) > MAX_DESCRIPTION_LENGTH:
        raise _invalid("description", f"'description' must be at most {MAX_DESCRIPTION_LENGTH} characters")
    return value.strip()


def priority(value) -> int:
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(value, bool) or not isinstance(value, int) or value not in PRIORITY_LABELS:
        raise _invalid("priority", "'priority' must be an integer from 0 (Immediate) to 3 (Low)")
    return value


def parse_date(value, field: str) -> date:
    if not isinstance(value, str):
        raise _invalid(field, f"'{field}' must be a date in YYYY-MM-DD format")
    try:
        if len(value) != 10:  # fromisoformat also accepts e.g. "20261205"; require the dashed form
            raise ValueError(value)
        return date.fromisoformat(value)
    except ValueError:
        raise _invalid(field, f"'{field}' must be a real date in YYYY-MM-DD format")


def due_date(value) -> date | None:
    return None if value is None else parse_date(value, "due_date")


def recurrence(value) -> str | None:
    if value is None:
        return None
    if value not in RECURRENCES:
        raise _invalid("recurrence", f"'recurrence' must be null or one of: {', '.join(RECURRENCES)}")
    return value


def check_recurrence_has_due_date(task_fields: dict) -> None:
    """A repeating task needs a due date to repeat from. Checked on the final state,
    so a PATCH can't clear the due date of a recurring task either."""
    if task_fields.get("recurrence") and not task_fields.get("due_date"):
        raise _invalid("recurrence", "A recurring task needs a 'due_date'")


FIELD_VALIDATORS = {"title": title, "description": description, "priority": priority,
                    "due_date": due_date, "recurrence": recurrence}


def create_payload(payload) -> dict:
    payload = require_object(payload)
    if "title" not in payload:
        raise _invalid("title", "'title' is required")
    fields = {name: check(payload[name]) for name, check in FIELD_VALIDATORS.items() if name in payload}
    check_recurrence_has_due_date(fields)
    return fields


def update_payload(payload) -> dict:
    payload = require_object(payload)
    changes = {name: check(payload[name]) for name, check in FIELD_VALIDATORS.items() if name in payload}
    if not changes:
        raise ApiError(400, "validation_error",
                       f"Provide at least one of: {', '.join(FIELD_VALIDATORS)}")
    return changes


def today(args) -> date:
    """The caller's 'today' (?today=YYYY-MM-DD), else the server's UTC date (D-18)."""
    raw = args.get("today")
    return parse_date(raw, "today") if raw else datetime.now(timezone.utc).date()


def list_query(args) -> dict:
    status = args.get("status", "all")
    if status not in STATUSES:
        raise _invalid("status", f"'status' must be one of: {', '.join(STATUSES)}")

    priorities = []
    for raw in args.getlist("priority"):
        try:
            priorities.append(priority(int(raw)))
        except ValueError:
            raise _invalid("priority", "'priority' must be an integer from 0 to 3")

    overdue = args.get("overdue")
    if overdue not in (None, "true", "false"):
        raise _invalid("overdue", "'overdue' must be true or false")

    due_before = args.get("due_before")
    sort = args.get("sort", "created_at")
    if sort not in SORT_FIELDS:
        raise _invalid("sort", f"'sort' must be one of: {', '.join(SORT_FIELDS)}")
    order = args.get("order", "asc")
    if order not in ("asc", "desc"):
        raise _invalid("order", "'order' must be asc or desc")

    return {
        "status": status,
        "priorities": set(priorities),
        "overdue": None if overdue is None else overdue == "true",
        "due_before": parse_date(due_before, "due_before") if due_before else None,
        "sort": sort,
        "descending": order == "desc",
    }
