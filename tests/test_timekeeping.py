"""Test for the timekeeping layer."""

from datetime import UTC, datetime
from decimal import Decimal

from hr_hour_counter.models import Employee, Task
from hr_hour_counter.timekeeping import ActiveShift

EMPLOYEE = Employee(name="Kevin")
TASK = Task(name="Homework", hourly_rate=Decimal("12"))
NOW = datetime(2026, 11, 26, 9, 0, tzinfo=UTC)


def test_clock_in_start_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NOW)
    assert active.employee == EMPLOYEE
    assert active.current_task == TASK
    assert active.current_start == NOW
    assert active.segments == []
