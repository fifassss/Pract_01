import pytest

from src.core.generator import MAX_BATCH, MAX_ID, MIN_BATCH, generate_ids
from src.core.models import Task
from src.core.search import filter_tasks
from src.core.priority import task_priority
from src.ui.validation import (DISPLAY_LIMIT, fit_for_display, parse_estimate,
                               validate_task)


@pytest.mark.parametrize("kwargs", [
    {"title": "a" * 36},
    {"title": "abcdefghijklmnopqrstuvwxyz"},
    {"title": "123456"},
    {},
])
def test_priority_single_field_is_low(kwargs):
    assert task_priority(**kwargs) == "low"


def test_priority_two_fields_is_medium():
    assert task_priority("Купить молоко", "магазин") == "medium"


def test_priority_many_fields_is_high():
    assert task_priority("Отчёт", notes="подробно", due="2026-12-25", tags="работа") == "high"


@pytest.mark.parametrize("count", [MIN_BATCH, 10, MAX_BATCH])
def test_generator_returns_requested_count(count):
    assert len(generate_ids(count)) == count


def test_generator_ids_are_unique_and_positive():
    ids = generate_ids(50)
    assert len(set(ids)) == 50
    assert all(i >= 1 for i in ids)


def test_generator_uses_only_free_ids():
    taken = {1, 2, 3, 4, 5}
    ids = generate_ids(10, taken=taken)
    assert not (set(ids) & taken)


@pytest.mark.parametrize("count", [MIN_BATCH - 1, MAX_BATCH + 1])
def test_generator_rejects_count_out_of_range(count):
    with pytest.raises(ValueError):
        generate_ids(count)


def test_generator_rejects_when_no_free_ids():
    with pytest.raises(ValueError):
        generate_ids(MAX_BATCH, taken=range(1, MAX_ID + 1))


TASKS = [
    Task(1, "Купить молоко", "магазин"),
    Task(2, "Отчёт", "работа"),
    Task(3, "Позвонить маме", "семья"),
]


@pytest.mark.parametrize("query, expected_ids", [
    ("Купить", [1]),
    ("КУПИТЬ", [1]),
    ("МОЛОКО", [1]),
    ("отчёт", [2]),
    ("оТЧЁТ", [2]),
    ("", [1, 2, 3]),
    ("   ", [1, 2, 3]),
    ("nothing", []),
])
def test_filter_tasks_matches_title_or_notes_case_insensitive(query, expected_ids):
    assert [t.id for t in filter_tasks(TASKS, query)] == expected_ids


def test_filter_tasks_does_not_modify_input():
    original = list(TASKS)
    filter_tasks(TASKS, "купить")
    assert TASKS == original


@pytest.mark.parametrize("text, value", [("1", 1), ("64", 64), (" 16 ", 16)])
def test_parse_estimate_accepts_range(text, value):
    assert parse_estimate(text) == (value, None)


@pytest.mark.parametrize("text", ["0", "65", "-1", "999"])
def test_parse_estimate_rejects_out_of_range(text):
    value, error = parse_estimate(text)
    assert value is None and error is not None


@pytest.mark.parametrize("text", ["", "abc", "1.5"])
def test_parse_estimate_rejects_non_integer(text):
    value, error = parse_estimate(text)
    assert value is None and error is not None


def test_validate_task_requires_title_and_due():
    assert validate_task("  ", "") == {
        "title": "Укажите название задачи.",
        "due": "Выберите срок.",
    }


def test_validate_task_accepts_valid_input():
    assert validate_task("Купить молоко", "2026-12-25") == {}


def test_fit_for_display_keeps_short_text():
    assert fit_for_display("короткий") == "короткий"
    assert fit_for_display("a" * DISPLAY_LIMIT) == "a" * DISPLAY_LIMIT


def test_fit_for_display_cuts_long_text_and_reports_size():
    result = fit_for_display("S" * 5000)
    assert result.startswith("S" * DISPLAY_LIMIT)
    assert len(result) < 300
    assert "ещё 4800 симв." in result
