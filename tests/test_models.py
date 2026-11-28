"""Tests for the data models."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from hr_hour_counter.models import Employee, Shift, Task, WorkSegment

TASK = Task(name="Homework", hourly_rate=Decimal("12"))
START = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)
END = datetime(2026, 11, 25, 17, 0, tzinfo=UTC)
EMPLOYEE = Employee(name="Kevin")


def make_segment(start_hour: int, end_hour: int) -> WorkSegment:
    """Create a segment on Nov 25, 2026 between two whole hours (UTC)."""
    return WorkSegment(
        task=TASK,
        start=datetime(2026, 11, 25, start_hour, 0, tzinfo=UTC),
        end=datetime(2026, 11, 25, end_hour, 0, tzinfo=UTC),
    )


# Task tests
def test_task_created_with_valid_data() -> None:
    task = Task(name="Homework", hourly_rate=Decimal("12.50"))
    assert task.name == "Homework"
    assert task.hourly_rate == Decimal("12.50")


def test_task_rejects_wrong_type_name() -> None:
    with pytest.raises(TypeError):
        Task(name=12, hourly_rate=Decimal("12.50"))


def test_task_rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        Task(name="  ", hourly_rate=Decimal("10"))


def test_task_rejects_float_rate() -> None:
    with pytest.raises(TypeError):
        Task(name="Homework", hourly_rate=12.5)


def test_task_rejects_negative_rate() -> None:
    with pytest.raises(ValueError):
        Task(name="Homework", hourly_rate=Decimal("-5"))


def test_task_rejects_nan_rate() -> None:
    with pytest.raises(ValueError):
        Task(name="Homework", hourly_rate=Decimal("NaN"))


def test_each_task_gets_unique_id() -> None:
    task1 = Task(name="Homework", hourly_rate=Decimal("10"))
    task2 = Task(name="Homework", hourly_rate=Decimal("10"))
    assert task1.id != task2.id


# WorkSegment tests
def test_segment_created_with_valid_data() -> None:
    segment = WorkSegment(task=TASK, start=START, end=END)
    assert segment.task == TASK
    assert segment.start == START
    assert segment.end == END


def test_segment_reject_wrong_task() -> None:
    with pytest.raises(TypeError):
        WorkSegment(task=" ", start=START, end=END)


def test_segment_reject_non_datetime_start() -> None:
    with pytest.raises(TypeError):
        WorkSegment(task=TASK, start="", end=END)


def test_segment_reject_non_datetime_end() -> None:
    with pytest.raises(TypeError):
        WorkSegment(task=TASK, start=START, end="")


def test_segment_reject_naive_start() -> None:
    with pytest.raises(ValueError):
        WorkSegment(task=TASK, start=datetime(2026, 11, 25, 9, 0), end=END)


def test_segment_reject_naive_end() -> None:
    with pytest.raises(ValueError):
        WorkSegment(task=TASK, start=START, end=datetime(2026, 11, 25, 9, 0))


def test_segment_reject_end_before_start() -> None:
    with pytest.raises(ValueError):
        WorkSegment(
            task=TASK,
            start=START,
            end=datetime(2026, 11, 25, 8, 0, tzinfo=UTC),
        )


def test_segment_reject_end_equals_start() -> None:
    with pytest.raises(ValueError):
        WorkSegment(task=TASK, start=START, end=START)


def test_segment_overnight_shift() -> None:
    start = datetime(2026, 11, 25, 22, 0, tzinfo=UTC)
    end = datetime(2026, 11, 26, 6, 0, tzinfo=UTC)
    segment = WorkSegment(task=TASK, start=start, end=end)
    assert segment.start == start
    assert segment.end == end


# WorkSegment.duration test
def test_segment_duration_normal_shift() -> None:
    segment = WorkSegment(task=TASK, start=START, end=END)
    assert segment.duration() == timedelta(hours=8)


def test_segment_duration_overnight_shift() -> None:
    start = datetime(2026, 11, 25, 22, 0, tzinfo=UTC)
    end = datetime(2026, 11, 26, 6, 0, tzinfo=UTC)
    segment = WorkSegment(task=TASK, start=start, end=end)
    assert segment.duration() == timedelta(hours=8)


def test_segment_duration_partial_hour() -> None:
    start = datetime(2026, 11, 25, 9, 0, tzinfo=UTC)
    end = datetime(2026, 11, 25, 9, 45, tzinfo=UTC)
    segment = WorkSegment(task=TASK, start=start, end=end)
    assert segment.duration() == timedelta(minutes=45)


# Employee tests
def test_employee_created_with_valid_data() -> None:
    employee = Employee(name="Kevin")
    assert employee.name == "Kevin"


def test_employee_rejects_wrong_type_name() -> None:
    with pytest.raises(TypeError):
        Employee(name=12)


def test_employee_rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        Employee(name=" ")


def test_each_employee_gets_unique_id() -> None:
    employee1 = Employee(name="Kevin")
    employee2 = Employee(name="Kevin")
    assert employee1.id != employee2.id


# Shift tests
def test_shift_one_segment() -> None:
    segment = make_segment(start_hour=9, end_hour=12)
    segments = (segment,)
    shift = Shift(employee=EMPLOYEE, segments=segments)
    assert shift.employee == EMPLOYEE
    assert shift.segments == segments


def test_shift_two_segments_gap() -> None:
    segment1 = make_segment(start_hour=9, end_hour=12)
    segment2 = make_segment(start_hour=13, end_hour=14)
    segments = (segment1, segment2)
    shift = Shift(employee=EMPLOYEE, segments=segments)
    assert shift.segments == segments


def test_shift_two_segments_touching() -> None:
    segment1 = make_segment(start_hour=9, end_hour=12)
    segment2 = make_segment(start_hour=12, end_hour=14)
    segments = (segment1, segment2)
    shift = Shift(employee=EMPLOYEE, segments=segments)
    assert shift.segments == segments


def test_shift_rejects_not_employee() -> None:
    with pytest.raises(TypeError):
        Shift(employee=None, segments=(make_segment(9, 12),))


def test_shift_rejects_segments_list() -> None:
    with pytest.raises(TypeError):
        Shift(employee=EMPLOYEE, segments=[make_segment(9, 12)])


def test_shift_rejects_empty_tuple() -> None:
    with pytest.raises(ValueError):
        Shift(employee=EMPLOYEE, segments=tuple())


def test_shift_rejects_tuple_with_non_segment() -> None:
    with pytest.raises(TypeError):
        Shift(employee=EMPLOYEE, segments=(make_segment(9, 12), "x"))


def test_shift_rejects_overlapping_segments() -> None:
    with pytest.raises(ValueError):
        Shift(employee=EMPLOYEE, segments=(make_segment(9, 12), make_segment(11, 14)))


def test_shift_rejects_wrong_order_segments() -> None:
    with pytest.raises(ValueError):
        Shift(employee=EMPLOYEE, segments=(make_segment(20, 22), make_segment(11, 14)))


def test_shift_rejects_overlapping_after_first_segment() -> None:
    with pytest.raises(ValueError):
        Shift(
            employee=EMPLOYEE,
            segments=(make_segment(9, 11), make_segment(14, 16), make_segment(15, 18)),
        )


# Shift.worked_time tests
def test_worked_time_one_segment() -> None:
    segment = make_segment(9, 12)
    shift = Shift(employee=EMPLOYEE, segments=(segment,))
    assert shift.worked_time() == timedelta(hours=3)


def test_worked_time_one_hour_break() -> None:
    segments = (
        make_segment(9, 12),
        make_segment(13, 17),
    )
    shift = Shift(employee=EMPLOYEE, segments=segments)
    assert shift.worked_time() == timedelta(hours=7)


def test_worked_time_touching_segments() -> None:
    segments = (
        make_segment(9, 12),
        make_segment(12, 14),
    )
    shift = Shift(employee=EMPLOYEE, segments=segments)
    assert shift.worked_time() == timedelta(hours=5)


def test_worked_time_overnight_shift() -> None:
    start = datetime(2026, 11, 25, 22, 0, tzinfo=UTC)
    end = datetime(2026, 11, 26, 2, 0, tzinfo=UTC)
    segment = WorkSegment(task=TASK, start=start, end=end)
    shift = Shift(employee=EMPLOYEE, segments=(segment,))
    assert shift.worked_time() == timedelta(hours=4)
