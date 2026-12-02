"""Task storage behind a small interface.

Routes depend on ``TaskStore``, not on a dict, so a database-backed store can
replace ``InMemoryTaskStore`` without touching the API layer.
"""
from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Task:
    id: int
    title: str
    completed: bool = False
    created_at: str = field(default_factory=_now_iso)

    def to_dict(self) -> dict:
        return asdict(self)


class TaskStore(ABC):
    @abstractmethod
    def list(self) -> list[Task]: ...

    @abstractmethod
    def create(self, title: str) -> Task: ...

    @abstractmethod
    def get(self, task_id: int) -> Task | None: ...

    @abstractmethod
    def set_completed(self, task_id: int, completed: bool) -> Task | None: ...

    @abstractmethod
    def delete(self, task_id: int) -> bool: ...

    @abstractmethod
    def stats(self) -> dict: ...


class InMemoryTaskStore(TaskStore):
    """Dict-backed store. A lock guards the dict and the id counter so
    concurrent requests can't produce duplicate ids or lost updates."""

    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def list(self) -> list[Task]:
        with self._lock:
            return [self._copy(t) for t in sorted(self._tasks.values(), key=lambda t: t.id)]

    def create(self, title: str) -> Task:
        with self._lock:
            task = Task(id=self._next_id, title=title)
            self._tasks[task.id] = task
            self._next_id += 1  # ids are never reused after delete
            return self._copy(task)

    def get(self, task_id: int) -> Task | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return self._copy(task) if task else None

    def set_completed(self, task_id: int, completed: bool) -> Task | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            task.completed = completed
            return self._copy(task)

    def delete(self, task_id: int) -> bool:
        with self._lock:
            return self._tasks.pop(task_id, None) is not None

    def stats(self) -> dict:
        with self._lock:
            total = len(self._tasks)
            completed = sum(1 for t in self._tasks.values() if t.completed)
        return {"total": total, "completed": completed, "pending": total - completed}

    @staticmethod
    def _copy(task: Task) -> Task:
        # Callers get copies so they can't mutate stored state without the lock.
        return Task(**asdict(task))
