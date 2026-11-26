"""Data models for HR_Hour_Counter"""

from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass(frozen=True)
class Task:
    """A task an employee can work on, with its hourly pay rate."""

    name: str
    hourly_rate: Decimal
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        """Validate the task's data when it is created."""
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
