from dataclasses import dataclass, field
from datetime import datetime
from typing import Self

from hr_hour_counter.models import Employee, Shift, Task, WorkSegment


class ShiftStateError(Exception):
    """Raised when an action is not allowed in the shift's current state."""


@dataclass
class ActiveShift:
    """One employee's shift while it is still running; becomes a Shift at clock-out."""

    employee: Employee
    current_task: Task | None
    current_start: datetime | None
    segments: list[WorkSegment] = field(default_factory=list)
    closed: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        """Validate field types, timezone, and that task and start are set together."""
        if not isinstance(self.employee, Employee):
            raise TypeError("'employee' must be type Employee")
        if not isinstance(self.current_task, Task) and self.current_task is not None:
            raise TypeError("'current_task' must be either type Task or None")
        if (
            not isinstance(self.current_start, datetime)
            and self.current_start is not None
        ):
            raise TypeError("'current_start' must be either type datetime or None")
        if self.current_start is not None and self.current_start.tzinfo is None:
            raise ValueError("'current_start' must have timezone")
        if (self.current_task is None) != (self.current_start is None):
            raise ValueError("Both task and start must have value or both be none")

    @classmethod
    def clock_in(cls, employee: Employee, task: Task, now: datetime) -> Self:
        """Start a new shift: the employee begins working on a task at 'now'."""
        return cls(employee=employee, current_task=task, current_start=now)

    def pause(self, now: datetime) -> None:
        """Close the running segment at now and go on break."""

        self._require_open()
        if self.current_task is None:
            raise ShiftStateError("Cannot pause: already on break")
        segment = WorkSegment(task=self.current_task, start=self.current_start, end=now)
        self.segments.append(segment)
        self.current_task = None
        self.current_start = None

    def resume(self, task: Task, now: datetime) -> None:
        """Open new segment at now and leave the break."""

        self._require_open()
        if self.current_start is not None:
            raise ShiftStateError("Cannot resume: already working")
        if not isinstance(task, Task):
            raise TypeError("'task' must be type Task")
        if not isinstance(now, datetime):
            raise TypeError("'now' must be type datetime")
        if now.tzinfo is None:
            raise ValueError("'now' must be aware: must have timezone info")
        if self.segments and self.segments[-1].end > now:
            raise ValueError("'now' must be after 'end' of last segment")

        self.current_task = task
        self.current_start = now

    def clock_out(self, now: datetime) -> Shift:
        """Close the shift at `now` and return it as a finished Shift."""

        self._require_open()
        if self.current_task is not None:
            self.pause(now)
        shift = Shift(employee=self.employee, segments=tuple(self.segments))
        self.closed = True
        return shift

    def switch_task(self, task: Task, now: datetime) -> None:
        """Close the current segment at `now` and start a new one on `task`."""

        self._require_open()
        if self.current_task is None:
            raise ShiftStateError("Must be working before switching tasks")
        if not isinstance(task, Task):
            raise TypeError("'task' must be type Task")
        self.pause(now)
        self.resume(task, now)

    def _require_open(self) -> None:
        """Raise ShiftStateError if the shift is already clocked out."""

        if self.closed:
            raise ShiftStateError("Shift is already clocked out")
