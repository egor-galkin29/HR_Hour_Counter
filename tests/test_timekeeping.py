"""Tests for the timekeeping layer."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from hr_hour_counter.models import Employee, Task
from hr_hour_counter.timekeeping import ActiveShift, ShiftStateError

EMPLOYEE = Employee(name="Kevin")
TASK = Task(name="Homework", hourly_rate=Decimal("12"))
OTHER_TASK = Task(name="Project", hourly_rate=Decimal("20"))
NOW = datetime(2026, 11, 26, 9, 0, tzinfo=UTC)
EARLIER = datetime(2026, 11, 26, 8, 0, tzinfo=UTC)
LATER = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def test_clock_in_start_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NOW)
    assert active.employee == EMPLOYEE
    assert active.current_task == TASK
    assert active.current_start == NOW
    assert active.segments == []


def test_active_shift_rejects_non_employee() -> None:
    with pytest.raises(TypeError):
        ActiveShift(employee=" ", current_task=TASK, current_start=NOW)


def test_active_shift_rejects_non_task() -> None:
    with pytest.raises(TypeError):
        ActiveShift(employee=EMPLOYEE, current_task=" ", current_start=NOW)


def test_active_shift_rejects_non_datetime_start() -> None:
    with pytest.raises(TypeError):
        ActiveShift(employee=EMPLOYEE, current_task=TASK, current_start=" ")


def test_active_shift_rejects_naive_start() -> None:
    with pytest.raises(ValueError):
        ActiveShift(
            employee=EMPLOYEE,
            current_task=TASK,
            current_start=datetime(2026, 11, 26, 9, 0),
        )


def test_active_shift_allows_on_break() -> None:
    active = ActiveShift(employee=EMPLOYEE, current_task=None, current_start=None)
    assert active.current_task is None
    assert active.current_start is None


def test_active_shift_rejects_task_no_start() -> None:
    with pytest.raises(ValueError):
        ActiveShift(employee=EMPLOYEE, current_task=TASK, current_start=None)


def test_active_shift_rejects_start_no_task() -> None:
    with pytest.raises(ValueError):
        ActiveShift(employee=EMPLOYEE, current_task=None, current_start=NOW)


def test_pause_closes_segment_and_goes_on_break() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NOW)
    active.pause(LATER)

    assert active.current_task is None
    assert active.current_start is None
    assert len(active.segments) == 1
    segment = active.segments[0]
    assert segment.task == TASK
    assert segment.start == NOW
    assert segment.end == LATER


def test_active_shift_rejects_pause_while_on_break() -> None:
    active = ActiveShift(employee=EMPLOYEE, current_task=None, current_start=None)
    with pytest.raises(ShiftStateError):
        active.pause(LATER)


def test_active_shift_rejects_pausing_before_start() -> None:
    active = ActiveShift(EMPLOYEE, TASK, NOW)
    with pytest.raises(ValueError):
        active.pause(EARLIER)
    assert active.current_task == TASK
    assert active.current_start == NOW
    assert len(active.segments) == 0


def test_resume_updates_task_and_start() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EARLIER)
    active.pause(NOW)
    active.resume(OTHER_TASK, LATER)
    assert active.current_task == OTHER_TASK
    assert active.current_start == LATER
    assert len(active.segments) == 1


def test_resume_rejects_while_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EARLIER)
    with pytest.raises(ShiftStateError):
        active.resume(OTHER_TASK, NOW)


def test_resume_rejects_with_non_task() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EARLIER)
    active.pause(NOW)
    with pytest.raises(TypeError):
        active.resume("x", LATER)


def test_resume_rejects_naive_datetime() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EARLIER)
    active.pause(NOW)
    with pytest.raises(ValueError):
        active.resume(OTHER_TASK, datetime(2026, 11, 26, 12, 0))


def test_resume_rejects_now_before_end() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EARLIER)
    active.pause(NOW)
    with pytest.raises(ValueError):
        active.resume(OTHER_TASK, EARLIER)
    assert active.current_task is None
    assert active.current_start is None
