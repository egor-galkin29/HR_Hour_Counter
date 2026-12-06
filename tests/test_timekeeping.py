"""Tests for the timekeeping layer."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from hr_hour_counter.models import Employee, Task
from hr_hour_counter.timekeeping import ActiveShift, ShiftStateError

EMPLOYEE = Employee(name="Kevin")
TASK = Task(name="Homework", hourly_rate=Decimal("12"))
OTHER_TASK = Task(name="Project", hourly_rate=Decimal("20"))
EIGHT_AM = datetime(2026, 11, 26, 8, 0, tzinfo=UTC)
NINE_AM = datetime(2026, 11, 26, 9, 0, tzinfo=UTC)
TEN_AM = datetime(2026, 11, 26, 10, 0, tzinfo=UTC)
NOON = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


def test_clock_in_start_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    assert active.employee == EMPLOYEE
    assert active.current_task == TASK
    assert active.current_start == NINE_AM
    assert active.segments == []
    assert not active.closed


def test_active_shift_rejects_non_employee() -> None:
    with pytest.raises(TypeError):
        ActiveShift(employee=" ", current_task=TASK, current_start=NINE_AM)


def test_active_shift_rejects_non_task() -> None:
    with pytest.raises(TypeError):
        ActiveShift(employee=EMPLOYEE, current_task=" ", current_start=NINE_AM)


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
        ActiveShift(employee=EMPLOYEE, current_task=None, current_start=NINE_AM)


def test_pause_closes_segment_and_goes_on_break() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    active.pause(NOON)

    assert active.current_task is None
    assert active.current_start is None
    assert len(active.segments) == 1
    segment = active.segments[0]
    assert segment.task == TASK
    assert segment.start == NINE_AM
    assert segment.end == NOON


def test_pause_rejects_after_clock_out() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    active.clock_out(TEN_AM)
    with pytest.raises(ShiftStateError):
        active.pause(TEN_AM)


def test_active_shift_rejects_pause_while_on_break() -> None:
    active = ActiveShift(employee=EMPLOYEE, current_task=None, current_start=None)
    with pytest.raises(ShiftStateError):
        active.pause(NOON)


def test_active_shift_rejects_pausing_before_start() -> None:
    active = ActiveShift(EMPLOYEE, TASK, NINE_AM)
    with pytest.raises(ValueError):
        active.pause(EIGHT_AM)
    assert active.current_task == TASK
    assert active.current_start == NINE_AM
    assert len(active.segments) == 0


def test_resume_updates_task_and_start() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    active.resume(OTHER_TASK, NOON)
    assert active.current_task == OTHER_TASK
    assert active.current_start == NOON
    assert len(active.segments) == 1


def test_resume_rejects_while_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    with pytest.raises(ShiftStateError):
        active.resume(OTHER_TASK, NINE_AM)


def test_resume_rejects_with_non_task() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    with pytest.raises(TypeError):
        active.resume("x", NOON)


def test_resume_rejects_naive_datetime() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    with pytest.raises(ValueError):
        active.resume(OTHER_TASK, datetime(2026, 11, 26, 12, 0))


def test_resume_rejects_now_before_end() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    with pytest.raises(ValueError):
        active.resume(OTHER_TASK, EIGHT_AM)
    assert active.current_task is None
    assert active.current_start is None


def test_resume_rejects_after_clock_out() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.clock_out(NINE_AM)
    with pytest.raises(ShiftStateError):
        active.resume(TASK, NINE_AM)


def test_clock_out_while_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    clock_out = active.clock_out(NOON)
    assert clock_out.employee == EMPLOYEE
    assert len(clock_out.segments) == 1
    assert clock_out.segments[-1].end == NOON


def test_clock_out_while_on_break() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    clock_out = active.clock_out(NOON)
    assert clock_out.employee == EMPLOYEE
    assert len(clock_out.segments) == 1
    assert clock_out.segments[-1].end == NINE_AM


def test_clock_out_after_full_day() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    active.resume(OTHER_TASK, TEN_AM)
    clock_out = active.clock_out(NOON)
    assert clock_out.employee == EMPLOYEE
    assert len(clock_out.segments) == 2
    assert clock_out.worked_time() == timedelta(hours=3)


def test_clock_out_rejects_now_before_current_start() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    with pytest.raises(ValueError):
        active.clock_out(EIGHT_AM)
    assert not active.closed
    assert active.current_task == TASK


def test_clock_out_rejects_end_shift_twice() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    active.clock_out(TEN_AM)
    with pytest.raises(ShiftStateError):
        active.clock_out(TEN_AM)


def test_switch_task_while_working() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.switch_task(OTHER_TASK, TEN_AM)
    assert active.segments[0].end == TEN_AM
    assert active.current_task == OTHER_TASK
    assert active.current_start == TEN_AM
    assert len(active.segments) == 1
    assert active.segments[0].task == TASK  # the OLD task


def test_switch_task_rejects_while_on_break() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.pause(NINE_AM)
    with pytest.raises(ShiftStateError):
        active.switch_task(OTHER_TASK, TEN_AM)


def test_switch_task_rejects_non_task() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    with pytest.raises(TypeError):
        active.switch_task("x", TEN_AM)
    assert active.current_task == TASK
    assert len(active.segments) == 0
    assert not active.closed


def test_switch_task_rejects_now_before_current_start() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, NINE_AM)
    with pytest.raises(ValueError):
        active.switch_task(OTHER_TASK, EIGHT_AM)


def test_switch_task_allows_same_task() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.switch_task(TASK, TEN_AM)
    assert len(active.segments) == 1
    assert active.current_task == TASK
    assert active.current_start == TEN_AM


def test_switch_task_rejects_after_clock_out() -> None:
    active = ActiveShift.clock_in(EMPLOYEE, TASK, EIGHT_AM)
    active.clock_out(NINE_AM)
    with pytest.raises(ShiftStateError):
        active.switch_task(OTHER_TASK, NINE_AM)
