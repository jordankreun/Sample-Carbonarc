"""Request validation. Each function returns clean values or raises ApiError(400)."""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timezone

from .errors import ApiError
from .store import RECURRENCES

MAX_TITLE_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 2000

SORT_FIELDS = ("created_at", "due_date", "important", "title")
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


def important(value) -> bool:
    # Strict: only JSON true/false, not 1/0 or "yes".
    if not isinstance(value, bool):
        raise _invalid("important", "'important' must be true or false")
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


MAX_CUSTOM_FIELDS = 20
MAX_CUSTOM_STRING = 200
CUSTOM_KEY = re.compile(r"^[a-z0-9_]{1,40}$")


def custom(value) -> dict:
    """Free-form key/value pairs (D-24). Flat on purpose: keys are snake_case
    identifiers, values are a string, number or boolean. No nesting, no nulls."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise _invalid("custom", "'custom' must be an object of key/value pairs")
    if len(value) > MAX_CUSTOM_FIELDS:
        raise _invalid("custom", f"'custom' can have at most {MAX_CUSTOM_FIELDS} fields")
    clean = {}
    for key, val in value.items():
        if not CUSTOM_KEY.match(key):
            raise _invalid("custom", f"Custom field name {key[:50]!r} must be 1-40 characters of a-z, 0-9 or _")
        if isinstance(val, str):
            val = val.strip()
            if len(val) > MAX_CUSTOM_STRING:
                raise _invalid("custom", f"Custom field {key!r} must be at most {MAX_CUSTOM_STRING} characters")
        elif isinstance(val, bool):
            pass
        elif isinstance(val, (int, float)):
            if isinstance(val, float) and not math.isfinite(val):
                raise _invalid("custom", f"Custom field {key!r} must be a finite number")
        else:
            raise _invalid("custom", f"Custom field {key!r} must be a string, number or true/false")
        clean[key] = val
    return clean


FIELD_VALIDATORS = {"title": title, "description": description, "important": important,
                    "due_date": due_date, "recurrence": recurrence, "custom": custom}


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


def snooze_payload(payload) -> date:
    payload = require_object(payload)
    if payload.get("due_date") is None:
        raise _invalid("due_date", "'due_date' is required to snooze")
    return parse_date(payload["due_date"], "due_date")


def today(args) -> date:
    """The caller's 'today' (?today=YYYY-MM-DD), else the server's UTC date (D-18)."""
    raw = args.get("today")
    return parse_date(raw, "today") if raw else datetime.now(timezone.utc).date()


DATE_FIELDS = ("due_date", "created_at", "completed_at")


def list_query(args) -> dict:
    status = args.get("status", "all")
    if status not in STATUSES:
        raise _invalid("status", f"'status' must be one of: {', '.join(STATUSES)}")

    def flag(name):
        raw = args.get(name)
        if raw not in (None, "true", "false"):
            raise _invalid(name, f"'{name}' must be true or false")
        return None if raw is None else raw == "true"

    due_before = args.get("due_before")
    sort = args.get("sort", "created_at")
    if sort.startswith("custom:"):
        if not CUSTOM_KEY.match(sort[len("custom:"):]):
            raise _invalid("sort", "'sort=custom:<name>' needs a custom field name (a-z, 0-9, _)")
    elif sort not in SORT_FIELDS:
        raise _invalid("sort", f"'sort' must be one of: {', '.join(SORT_FIELDS)}, or custom:<name>")
    search = (args.get("q") or "").strip()
    if len(search) > 200:
        raise _invalid("q", "'q' must be at most 200 characters")
    custom_field = args.get("custom_field")
    if custom_field is not None and not CUSTOM_KEY.match(custom_field):
        raise _invalid("custom_field", "'custom_field' must be a custom field name (a-z, 0-9, _)")
    custom_value = args.get("custom_value")
    if custom_value is not None and custom_field is None:
        raise _invalid("custom_value", "'custom_value' needs 'custom_field'")
    order = args.get("order", "asc")
    if order not in ("asc", "desc"):
        raise _invalid("order", "'order' must be asc or desc")

    date_field = args.get("date_field", "due_date")
    if date_field not in DATE_FIELDS:
        raise _invalid("date_field", f"'date_field' must be one of: {', '.join(DATE_FIELDS)}")
    date_from = args.get("date_from")
    date_to = args.get("date_to")
    date_from = parse_date(date_from, "date_from") if date_from else None
    date_to = parse_date(date_to, "date_to") if date_to else None
    if date_from and date_to and date_from > date_to:
        raise _invalid("date_from", "'date_from' must be on or before 'date_to'")
    raw_offset = args.get("utc_offset", "0")
    try:
        utc_offset = int(raw_offset)
        if not -840 <= utc_offset <= 840:
            raise ValueError
    except ValueError:
        raise _invalid("utc_offset", "'utc_offset' must be minutes east of UTC, from -840 to 840")

    return {
        "status": status,
        "search": search.casefold() or None,
        "custom_field": custom_field,
        "custom_value": custom_value,
        "date_field": date_field,
        "date_from": date_from,
        "date_to": date_to,
        "utc_offset": utc_offset,
        "important": flag("important"),
        "overdue": flag("overdue"),
        "due_before": parse_date(due_before, "due_before") if due_before else None,
        "sort": sort,
        "descending": order == "desc",
    }
