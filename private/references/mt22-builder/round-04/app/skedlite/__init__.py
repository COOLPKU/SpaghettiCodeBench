"""Bounded, deterministic schedule records with explicit datetime due calculations."""
from __future__ import annotations

import datetime as _dt

ONE_SHOT = "one-shot"
INTERVAL = "interval"
CRON = "cron"

# A cron search never looks further than this many minutes past its start point.
CRON_HORIZON_MINUTES = 366 * 24 * 60


def _kind_of(task: "ScheduledTask") -> str:
    """Classify a schedule by the trigger field it carries."""
    if task.cron is not None:
        return CRON
    if task.interval_seconds is not None:
        return INTERVAL
    return ONE_SHOT

class ScheduledTask:
    """A scheduled task definition anchored on an explicit datetime."""

    def __init__(
        self,
        task_name: str,
        run_at: _dt.datetime,
        interval_seconds: int | None = None,
        cron: str | None = None,
        labels: dict | None = None,
        args: tuple = (),
        kwargs: dict | None = None,
    ) -> None:
        self.task_name = task_name
        self.run_at = run_at
        self.interval_seconds = interval_seconds
        self.cron = cron
        self.labels = {} if labels is None else labels
        self.args = args
        self.kwargs = {} if kwargs is None else kwargs
        self._validate()

    def _validate(self) -> None:
        if not isinstance(self.task_name, str) or not self.task_name.strip():
            raise ValueError("task_name must be a non-empty string")
        if not isinstance(self.run_at, _dt.datetime):
            raise TypeError("run_at must be a datetime")
        if not isinstance(self.labels, dict):
            raise TypeError("labels must be a dict")
        if not isinstance(self.kwargs, dict):
            raise TypeError("kwargs must be a dict")
        if isinstance(self.args, (str, bytes)) or not hasattr(self.args, "__iter__"):
            raise TypeError("args must be an iterable of positional values")
        self.labels = dict(self.labels)
        self.kwargs = dict(self.kwargs)
        self.args = tuple(self.args)

def is_due(task: ScheduledTask, at: _dt.datetime) -> bool:
    """Report whether ``task`` is due at the explicit instant ``at``."""
    if not isinstance(at, _dt.datetime):
        raise TypeError("at must be a datetime")
    if task.interval_seconds is not None or task.cron is not None:
        return False
    return task.run_at <= at

def next_run(task: ScheduledTask, after: _dt.datetime) -> _dt.datetime | None:
    """Return the first run instant strictly after ``after``, or ``None``."""
    if task.cron is not None or task.interval_seconds is not None:
        raise ValueError("only one-shot schedules are supported")
    return task.run_at if task.run_at > after else None
