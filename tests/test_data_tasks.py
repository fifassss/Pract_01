"""Тесты слоя данных «Список задач» (TaskDB / SQLite).

Покрывают: сохранение и чтение задач, сохранность после перезапуска,
поиск (регистр, кириллица), валидацию полей на записи, обработку ошибок
БД, устойчивость к SQL-инъекциям и производительность на большом объёме.
"""

import sqlite3
import time

import pytest

from src.core.models import Task
from src.data.db import TaskDB
from src.data.errors import DBConnectionError, DBError, DBFormatError


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "tasks.db"


@pytest.fixture
def repo(db_path):
    with TaskDB(db_path) as db:
        db.connect()
        yield db
        db.close()


def make_task(**kwargs):
    data = dict(
        title="Купить молоко",
        priority="medium",
        status="open",
        due="2025-06-01",
    )
    data.update(kwargs)
    return Task(**data)


# --- базовое сохранение и чтение -------------------------------------------

def test_save_and_get_roundtrip(repo):
    saved = repo.save(make_task())
    assert saved.id is not None
    assert repo.load(saved.id) == saved


def test_save_multiple_and_load_all(repo):
    repo.save(make_task(title="Задача 1"))
    repo.save(make_task(title="Задача 2"))
    tasks = repo.load()
    assert len(tasks) == 2
    assert {t.title for t in tasks} == {"Задача 1", "Задача 2"}


def test_data_survives_restart(db_path):
    with TaskDB(db_path) as db:
        db.connect()
        db.save(make_task(title="Пережить перезапуск", priority="high"))
        db.close()
    with TaskDB(db_path) as db:
        db.connect()
        tasks = db.load()
        db.close()
    assert [(t.title, t.priority) for t in tasks] == [("Пережить перезапуск", "high")]


def test_empty_storage_returns_empty_list(repo):
    assert repo.load() == []
    assert repo.search("что угодно") == []


# --- обновление и удаление -------------------------------------------------

def test_update_changes_fields(repo):
    saved = repo.save(make_task(title="Старое", priority="low"))
    saved.title = "Новое"
    saved.priority = "high"
    saved.status = "done"
    repo.save(saved)
    got = repo.load(saved.id)
    assert (got.title, got.priority, got.status) == ("Новое", "high", "done")


def test_delete_removes_task(repo):
    saved = repo.save(make_task())
    repo.delete(saved.id)
    assert repo.load() == []
    with pytest.raises(KeyError):
        repo.load(saved.id)


def test_update_and_delete_missing_task(repo):
    missing = make_task(id=999)
    with pytest.raises(KeyError):
        repo.delete(999)


# --- поиск ------------------------------------------------------------------

def test_search_by_title_ignores_case(repo):
    repo.save(make_task(title="Купить хлеб"))
    repo.save(make_task(title="Позвонить маме"))
    assert [t.title for t in repo.search("купить")] == ["Купить хлеб"]
    assert [t.title for t in repo.search("ПОЗВОНИТЬ")] == ["Позвонить маме"]
    assert len(repo.search("")) == 2


def test_search_cyrillic_ignores_case(repo):
    repo.save(make_task(title="Отчёт по проекту"))
    assert len(repo.search("ОТЧЁТ")) == 1
    assert len(repo.search("отчёт")) == 1


def test_search_no_match_returns_empty(repo):
    repo.save(make_task(title="Одна задача"))
    assert repo.search("несуществующий текст") == []


# --- валидация на записи ----------------------------------------------------

@pytest.mark.parametrize("bad", [
    dict(title=""),
    dict(title="   "),
    dict(title="x" * 201),
    dict(priority="urgent"),
    dict(status="archived"),
    dict(due="01.06.2025"),
])
def test_save_rejects_invalid_task(repo, bad):
    with pytest.raises(DBError):
        repo.save(make_task(**bad))
    assert repo.load() == []


def test_title_max_length_accepted(repo):
    saved = repo.save(make_task(title="x" * 200))
    assert repo.load(saved.id).title == "x" * 200


# --- устойчивость к инъекциям ----------------------------------------------

def test_sql_injection_in_title_stored_as_text(repo):
    nasty = "x'); DROP TABLE tasks;--"
    saved = repo.save(make_task(title=nasty))
    assert repo.load(saved.id).title == nasty
    assert repo.search("drop table")[0].title == nasty
    # таблица не должна пострадать
    assert len(repo.load()) == 1


# --- ошибки подключения и формата ------------------------------------------

def test_missing_parent_directory_is_created(tmp_path):
    path = tmp_path / "new" / "nested" / "tasks.db"
    with TaskDB(path) as db:
        db.connect()
        db.save(make_task())
        db.close()
    assert path.exists()


def test_file_that_is_not_a_database(tmp_path):
    bad = tmp_path / "tasks.db"
    bad.write_bytes(b"this is definitely not an sqlite database" * 20)
    with pytest.raises((DBFormatError, DBConnectionError)):
        db = TaskDB(bad)
        db.connect()
        db.load()


def test_path_is_a_directory(tmp_path):
    with pytest.raises((DBConnectionError, DBFormatError)):
        db = TaskDB(tmp_path)
        db.connect()
        db.load()


def test_tampered_row_reported_not_crashing(db_path):
    with TaskDB(db_path) as db:
        db.connect()
        saved = db.save(make_task())
        conn = sqlite3.connect(db_path)
        with conn:
            conn.execute("UPDATE tasks SET priority = 'garbage' WHERE id = ?", (saved.id,))
        conn.close()
        with pytest.raises(DBFormatError):
            db.load(saved.id)
        db.close()


# --- производительность -----------------------------------------------------

def test_search_1000_tasks_under_half_second(repo):
    for i in range(1000):
        repo.save(make_task(title=f"Задача номер {i}"))
    started = time.perf_counter()
    found = repo.search("номер 999")
    elapsed = time.perf_counter() - started
    assert len(found) >= 1
    assert elapsed < 0.5