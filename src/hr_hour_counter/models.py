"""Data models for HR_Hour_Counter"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import pairwise
from uuid import UUID, uuid4


@dataclass(frozen=True)
class Task:
    """A task an employee can work on, with its hourly pay rate."""

    name: str
    hourly_rate: Decimal
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the task's data when it is created."""
        if not isinstance(self.name, str):
            raise TypeError("Task name must be str")
        if not self.name.strip():
            raise ValueError("Task name cannot be empty")
        if not isinstance(self.hourly_rate, Decimal):
            raise TypeError(
                f"hourly_rate must be a Decimal, got {type(self.hourly_rate).__name__}"
            )
        if not self.hourly_rate.is_finite():
            raise ValueError("hourly_rate must be a finite number")
        if self.hourly_rate < 0:
            raise ValueError("hourly_rate cannot be negative")


@dataclass(frozen=True)
class WorkSegment:
    """One continuous stretch of work on a single task."""

    task: Task
    start: datetime
    end: datetime
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the work segment's data when it is created."""
        if not isinstance(self.task, Task):
            raise TypeError(f"task must be Task, got {type(self.task).__name__}")
        if not isinstance(self.start, datetime):
            raise TypeError(f"start must be datetime, got {type(self.start).__name__}")
        if not isinstance(self.end, datetime):
            raise TypeError(f"end must be datetime, got {type(self.end).__name__}")
        if self.start.tzinfo is None:
            raise ValueError("start must be timezone-aware")
        if self.end.tzinfo is None:
            raise ValueError("end must be timezone-aware")
        if self.end <= self.start:
            raise ValueError("end must be after start")

    def duration(self) -> timedelta:
        """Return how long the segment lasted, as timedelta."""
        return self.end - self.start


@dataclass(frozen=True)
class Employee:
    """An employee, with name and unique id."""

    name: str
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the employee's data when it is created."""
        if not isinstance(self.name, str):
            raise TypeError("Employee's name must be a string")
        if not self.name.strip():
            raise ValueError("Employee's name cannot be empty")


@dataclass(frozen=True)
class Shift:
    """One employee's work session, made of one or more work segments."""

    employee: Employee
    segments: tuple[WorkSegment, ...]
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the shift's data when it is created."""
        if not isinstance(self.employee, Employee):
            raise TypeError("employee must be Employee type")
        if not isinstance(self.segments, tuple):
            raise TypeError("segments must be a tuple")
        if not self.segments:
            raise ValueError("segments cannot be empty")
        for segment in self.segments:
            if not isinstance(segment, WorkSegment):
                raise TypeError("Items in segments must be type WorkSegment")
        for previous, current in pairwise(self.segments):
            if current.start < previous.end:
                raise ValueError("segments must be in time order and must not overlap")

    def worked_time(self) -> timedelta:
        """Return the total time worked (breaks excluded), as a timedelta."""

        total = timedelta()
        for segment in self.segments:
            total += segment.duration()
        return total
