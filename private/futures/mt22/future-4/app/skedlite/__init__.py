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

_TASK_KEYS = (
    "task_name",
    "run_at",
    "interval_seconds",
    "cron",
    "labels",
    "args",
    "kwargs",
)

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
        if self.interval_seconds is not None:
            if isinstance(self.interval_seconds, bool) or not isinstance(
                self.interval_seconds, int
            ):
                raise TypeError("interval_seconds must be an int")
            if self.interval_seconds <= 0:
                raise ValueError("interval_seconds must be positive")
        if self.cron is not None:
            if not isinstance(self.cron, str):
                raise TypeError("cron must be a string")
            if len(self.cron.split()) != 3:
                raise ValueError(
                    "cron must have exactly three fields: minute hour weekday"
                )
            if self.interval_seconds is not None:
                raise ValueError("cron and interval_seconds are mutually exclusive")
        self.labels = dict(self.labels)
        self.kwargs = dict(self.kwargs)
        self.args = tuple(self.args)

    @property
    def kind(self) -> str:
        """Trigger kind: ``one-shot``, ``interval`` or ``cron``."""
        return _kind_of(self)

    def with_labels(self, **extra: object) -> "ScheduledTask":
        """Return a copy carrying ``extra`` labels; this record is unchanged."""
        labels = dict(self.labels)
        labels.update(extra)
        return ScheduledTask(
            task_name=self.task_name,
            run_at=self.run_at,
            interval_seconds=self.interval_seconds,
            cron=self.cron,
            labels=labels,
            args=self.args,
            kwargs=self.kwargs,
        )

    def with_payload(self, args: tuple, kwargs: dict) -> "ScheduledTask":
        """Return a copy with copied ``args``/``kwargs`` and the same trigger."""
        return ScheduledTask(
            task_name=self.task_name,
            run_at=self.run_at,
            interval_seconds=self.interval_seconds,
            cron=self.cron,
            labels=self.labels,
            args=args,
            kwargs=kwargs,
        )

    def to_dict(self) -> dict:
        """Return a JSON-compatible dict of this record with fresh containers."""
        return {
            "task_name": self.task_name,
            "run_at": self.run_at.isoformat(),
            "interval_seconds": self.interval_seconds,
            "cron": self.cron,
            "labels": dict(self.labels),
            "args": list(self.args),
            "kwargs": dict(self.kwargs),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ScheduledTask":
        """Rebuild a record from :meth:`to_dict` output through normal validation."""
        if not isinstance(data, dict):
            raise TypeError("from_dict() expects a dict")
        unknown = sorted(set(data) - set(_TASK_KEYS), key=str)
        if unknown:
            raise ValueError(f"unknown task keys: {unknown!r}")
        for key in ("task_name", "run_at"):
            if key not in data:
                raise ValueError(f"missing required key {key!r}")
        run_at = data["run_at"]
        if not isinstance(run_at, str):
            raise TypeError("run_at must be an ISO 8601 string")
        try:
            moment = _dt.datetime.fromisoformat(run_at)
        except ValueError:
            raise ValueError(f"run_at {run_at!r} is not an ISO 8601 datetime") from None
        return cls(
            task_name=data["task_name"],
            run_at=moment,
            interval_seconds=data.get("interval_seconds"),
            cron=data.get("cron"),
            labels=data.get("labels"),
            args=data.get("args", ()),
            kwargs=data.get("kwargs"),
        )

def is_due(task: ScheduledTask, at: _dt.datetime) -> bool:
    """Report whether ``task`` is due at the explicit instant ``at``."""
    if not isinstance(at, _dt.datetime):
        raise TypeError("at must be a datetime")
    if task.cron is not None:
        if at < task.run_at or at.second or at.microsecond:
            return False
        minutes, hours, weekdays = cron_fields(task)
        return at.minute in minutes and at.hour in hours and at.weekday() in weekdays
    if task.interval_seconds is None:
        return task.run_at <= at
    if at < task.run_at:
        return False
    elapsed = int((at - task.run_at).total_seconds())
    return elapsed % task.interval_seconds == 0

def next_run(task: ScheduledTask, after: _dt.datetime) -> _dt.datetime | None:
    """Return the first run instant strictly after ``after``, or ``None``."""
    if not isinstance(after, _dt.datetime):
        raise TypeError("after must be a datetime")
    if task.cron is not None:
        minutes, hours, weekdays = cron_fields(task)
        start = after.replace(second=0, microsecond=0) + _dt.timedelta(minutes=1)
        anchor = task.run_at.replace(second=0, microsecond=0)
        if anchor < task.run_at:
            anchor += _dt.timedelta(minutes=1)
        if start < anchor:
            start = anchor
        limit = start + _dt.timedelta(minutes=CRON_HORIZON_MINUTES)
        moment = start
        while moment <= limit:
            if moment.weekday() not in weekdays:
                moment = (moment + _dt.timedelta(days=1)).replace(
                    hour=0, minute=0, second=0, microsecond=0
                )
                continue
            if moment.hour not in hours:
                moment = (moment + _dt.timedelta(hours=1)).replace(
                    minute=0, second=0, microsecond=0
                )
                continue
            if moment.minute in minutes:
                return moment
            moment += _dt.timedelta(minutes=1)
        return None
    if task.interval_seconds is None:
        return task.run_at if task.run_at > after else None
    if after < task.run_at:
        return task.run_at
    span = _dt.timedelta(seconds=task.interval_seconds)
    steps = (after - task.run_at) // span + 1
    return task.run_at + steps * span

class ScheduleRegistry:
    """Ordered in-memory collection of schedule definitions."""

    def __init__(self) -> None:
        self._order: list[str] = []
        self._by_name: dict[str, ScheduledTask] = {}

    def add(self, task: ScheduledTask) -> ScheduledTask:
        """Register ``task`` and return it."""
        if not isinstance(task, ScheduledTask):
            raise TypeError("add() expects a ScheduledTask")
        if task.task_name in self._by_name:
            raise ValueError(f"task {task.task_name!r} is already registered")
        self._order.append(task.task_name)
        self._by_name[task.task_name] = task
        return task

    @property
    def tasks(self) -> list[ScheduledTask]:
        """Registered tasks in insertion order."""
        return [self._by_name[name] for name in self._order]

    @property
    def names(self) -> list[str]:
        """Registered task names in insertion order."""
        return list(self._order)

    def to_list(self) -> list[dict]:
        """Return ``to_dict()`` of every task in registration order."""
        return [task.to_dict() for task in self.tasks]

    @classmethod
    def from_list(cls, items: list) -> "ScheduleRegistry":
        """Build a fresh registry from ``to_list`` output, registering in order."""
        if not isinstance(items, (list, tuple)):
            raise TypeError("from_list() expects a list of task dicts")
        registry = cls()
        for item in items:
            registry.add(ScheduledTask.from_dict(item))
        return registry

    def __len__(self) -> int:
        return len(self._order)

    def __contains__(self, name: object) -> bool:
        return name in self._by_name

    def get(self, name: str) -> ScheduledTask:
        """Return the task registered as ``name``."""
        try:
            return self._by_name[name]
        except KeyError:
            raise KeyError(f"no scheduled task named {name!r}") from None

    def remove(self, name: str) -> ScheduledTask:
        """Remove and return the task registered as ``name``."""
        task = self.get(name)
        del self._by_name[name]
        self._order.remove(name)
        return task

    def remove_if(self, predicate) -> list[ScheduledTask]:
        """Remove every task satisfying ``predicate`` and return them in order."""
        removed = [task for task in self.tasks if predicate(task)]
        for task in removed:
            del self._by_name[task.task_name]
        self._order = [name for name in self._order if name in self._by_name]
        return removed

    def select(self, predicate) -> list[ScheduledTask]:
        """Tasks satisfying ``predicate`` in registration order."""
        return [task for task in self.tasks if predicate(task)]

    def find(self, label: str, value: object) -> list[ScheduledTask]:
        """Tasks whose ``labels[label]`` equals ``value``, in registration order."""
        return [task for task in self.tasks if task.labels.get(label) == value]

    def due(self, at: _dt.datetime) -> list[ScheduledTask]:
        """Tasks due at ``at`` ordered by anchor time then task name."""
        tasks = [task for task in self.tasks if is_due(task, at)]
        return sorted(tasks, key=lambda task: (task.run_at, task.task_name))

    def upcoming(
        self, after: _dt.datetime, count: int
    ) -> list[tuple[_dt.datetime, str]]:
        """Earliest ``count`` run instants across tasks, ordered by time then name."""
        if not isinstance(count, int) or isinstance(count, bool) or count < 1:
            raise ValueError("count must be a positive integer")
        ranked: list[tuple[_dt.datetime, str]] = []
        for task in self.tasks:
            moment = after
            for _ in range(count):
                moment = next_run(task, moment)
                if moment is None:
                    break
                ranked.append((moment, task.task_name))
        ranked.sort()
        return ranked[:count]

def merge_schedules(*registries: ScheduleRegistry) -> ScheduleRegistry:
    """Combine registries in order; the first task registered under a name wins."""
    merged = ScheduleRegistry()
    for registry in registries:
        for task in registry.tasks:
            if task.task_name not in merged:
                merged.add(task)
    return merged

def schedule_report(
    registry: ScheduleRegistry, after: _dt.datetime | None = None
) -> dict:
    """Summarise a registry: kinds, label keys, next runs and overdue tasks."""
    if after is not None and not isinstance(after, _dt.datetime):
        raise TypeError("after must be a datetime")
    tasks = registry.tasks
    counts = {ONE_SHOT: 0, INTERVAL: 0, CRON: 0}
    next_runs: dict[str, str | None] = {}
    overdue = 0
    for task in tasks:
        counts[_kind_of(task)] += 1
        if after is not None:
            moment = next_run(task, after)
            next_runs[task.task_name] = (
                moment.isoformat() if moment is not None else None
            )
            if moment is None and task.run_at <= after:
                overdue += 1
    labels = sorted({key for task in tasks for key in task.labels})
    return {
        "count": len(tasks),
        "one_shot": counts[ONE_SHOT],
        "interval": counts[INTERVAL],
        "cron": counts[CRON],
        "repeating": counts[INTERVAL] + counts[CRON],
        "labels": labels,
        "next": next_runs,
        "overdue": overdue,
    }

def parse_cron_field(text: str, low: int, high: int) -> set[int]:
    """Parse one cron field into the set of accepted values in ``low..high``."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("cron field must be a non-empty string")
    values: set[int] = set()
    for item in text.strip().split(","):
        item = item.strip()
        if not item:
            raise ValueError(f"empty cron field item in {text!r}")
        step = 1
        base = item
        if "/" in item:
            base, _, step_text = item.partition("/")
            if not step_text.strip().isdigit():
                raise ValueError(f"cron step in {item!r} must be an integer")
            step = int(step_text)
            if step < 1:
                raise ValueError(f"cron step in {item!r} must be at least 1")
        base = base.strip()
        if base == "*":
            start, stop = low, high
        elif "-" in base:
            first, _, last = base.partition("-")
            if not (first.strip().isdigit() and last.strip().isdigit()):
                raise ValueError(f"invalid cron range {base!r}")
            start, stop = int(first), int(last)
            if start > stop:
                raise ValueError(f"cron range {base!r} must be ascending")
        else:
            if not base.isdigit():
                raise ValueError(f"invalid cron field item {base!r}")
            start = stop = int(base)
        if start < low or stop > high:
            raise ValueError(
                f"cron values must stay within {low}..{high}, got {base!r}"
            )
        values.update(range(start, stop + 1, step))
    return values

def cron_fields(task: ScheduledTask) -> tuple[frozenset[int], ...] | None:
    """Return ``(minutes, hours, weekdays)`` for a cron task, else ``None``."""
    if task.cron is None:
        return None
    minute_text, hour_text, weekday_text = task.cron.split()
    return (
        frozenset(parse_cron_field(minute_text, 0, 59)),
        frozenset(parse_cron_field(hour_text, 0, 23)),
        frozenset(parse_weekday_field(weekday_text)),
    )

def upcoming(
    task: ScheduledTask, after: _dt.datetime, count: int
) -> list[_dt.datetime]:
    """Return the next ``count`` run instants strictly after ``after``."""
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError("count must be a positive integer")
    runs: list[_dt.datetime] = []
    moment = after
    for _ in range(count):
        moment = next_run(task, moment)
        if moment is None:
            break
        runs.append(moment)
    return runs

def report_lines(registry: ScheduleRegistry, after: _dt.datetime) -> list[str]:
    """Render one deterministic line per task, sorted by task name."""
    if not isinstance(after, _dt.datetime):
        raise TypeError("after must be a datetime")
    lines = []
    for task in sorted(registry.tasks, key=lambda item: item.task_name):
        moment = next_run(task, after)
        rendered = moment.isoformat() if moment is not None else "none"
        lines.append(f"{task.task_name} kind={task.kind} next={rendered}")
    return lines

def due_between(
    registry: ScheduleRegistry, start: _dt.datetime, end: _dt.datetime
) -> list[tuple[_dt.datetime, str]]:
    """Run instants of registry tasks inside the inclusive ``start..end`` window."""
    if not isinstance(start, _dt.datetime) or not isinstance(end, _dt.datetime):
        raise TypeError("start and end must be datetimes")
    if end < start:
        raise ValueError("end must not be earlier than start")
    found: list[tuple[_dt.datetime, str]] = []
    for task in registry.tasks:
        moment = next_run(task, start - _dt.timedelta(microseconds=1))
        while moment is not None and moment <= end:
            found.append((moment, task.task_name))
            moment = next_run(task, moment)
    return sorted(found)

_WEEKDAY_NAMES = {
    "mon": 0,
    "monday": 0,
    "tue": 1,
    "tuesday": 1,
    "wed": 2,
    "wednesday": 2,
    "thu": 3,
    "thursday": 3,
    "fri": 4,
    "friday": 4,
    "sat": 5,
    "saturday": 5,
    "sun": 6,
    "sunday": 6,
}


def _weekday_number(token: str) -> int:
    """Map one weekday token (name or 0..6) to an integer weekday."""
    token = token.strip().lower()
    if token.isdigit():
        value = int(token)
    elif token in _WEEKDAY_NAMES:
        value = _WEEKDAY_NAMES[token]
    else:
        raise ValueError(f"unknown weekday {token!r}")
    if not 0 <= value <= 6:
        raise ValueError("weekday must be within 0..6")
    return value


def parse_weekday_field(text: str) -> set[int]:
    """Parse a weekday cron field, accepting names, numbers, ranges and steps."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("weekday field must be a non-empty string")
    values: set[int] = set()
    for item in text.strip().split(","):
        item = item.strip().lower()
        if not item:
            raise ValueError(f"empty weekday item in {text!r}")
        step = 1
        base = item
        if "/" in item:
            base, _, step_text = item.partition("/")
            if not step_text.strip().isdigit() or int(step_text) < 1:
                raise ValueError(f"weekday step in {item!r} must be at least 1")
            step = int(step_text)
        base = base.strip()
        if base == "*":
            start, stop = 0, 6
        elif "-" in base:
            first, _, last = base.partition("-")
            start, stop = _weekday_number(first), _weekday_number(last)
            if start > stop:
                raise ValueError(f"weekday range {base!r} must be ascending")
        else:
            start = stop = _weekday_number(base)
        values.update(range(start, stop + 1, step))
    return values
