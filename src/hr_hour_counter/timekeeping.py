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

    @classmethod
    def clock_in(cls, employee: Employee, task: Task, now: datetime) -> Self:
        """Start a new shift: the employee begins working on a task at 'now'."""
        return cls(employee=employee, current_task=task, current_start=now)
