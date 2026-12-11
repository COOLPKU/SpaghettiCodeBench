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
