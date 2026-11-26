"""Tests for the data models."""

from decimal import Decimal
import pytest
from hr_hour_counter.models import Task


def test_task_created_with_valid_data() -> None:
    task = Task(name="Homework", hourly_rate=Decimal("12.50"))
    assert task.name == "Homework"
    assert task.hourly_rate == Decimal("12.50")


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
