from dataclasses import dataclass, field
from datetime import datetime
from typing import Self

from hr_hour_counter.models import Employee, Task, WorkSegment


@dataclass
class ActiveShift:
    """One employee's shift while it is still running; becomes a Shift at clock-out."""

    employee: Employee
    current_task: Task | None
    current_start: datetime | None
    segments: list[WorkSegment] = field(default_factory=list)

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
