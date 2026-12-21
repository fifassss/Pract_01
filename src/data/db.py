# src/data/db.py
class TaskDB:
    def __init__(self, path: str = "tasks.db"): ...
    def connect(self) -> None: ...      # открывает соединение, создаёт схему
    def close(self) -> None: ...        # гарантированное закрытие
    def save(self, task: Task) -> Task: ...        # INSERT/UPDATE, возвращает Task с id
    def load(self, task_id: int | None = None) -> list[Task]: ...  # одна или все
    def search(self, query: str) -> list[Task]: ... # LIKE по title/description
    def delete(self, task_id: int) -> bool: ...     # True если удалена



import sqlite3, logging
from contextlib import contextmanager
from src.core.models import Task

log = logging.getLogger("data")

class DBError(Exception):
    """Базовое исключение слоя данных."""

class DBConnectionError(DBError): ...   # не удалось открыть файл/БД
class DBFormatError(DBError): ...       # неверная схема / битые данные

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'open',
    due TEXT DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""

class TaskDB:
    def __init__(self, path: str = "tasks.db"):
        self.path = path
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        try:
            self._conn = sqlite3.connect(self.path, timeout=5.0)
            self._conn.row_factory = sqlite3.Row
            self._conn.executescript(_SCHEMA)
            self._conn.commit()
            log.info("БД открыта: %s", self.path)
        except sqlite3.Error as e:            # нет файла, нет прав, диск
            raise DBConnectionError(f"Не удалось открыть БД {self.path}: {e}") from e

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
            log.info("БД закрыта")

    @contextmanager
    def _tx(self):
        if self._conn is None:
            raise DBConnectionError("БД не открыта, вызовите connect()")
        try:
            yield self._conn
            self._conn.commit()
        except sqlite3.Error as e:
            self._conn.rollback()
            log.error("Ошибка транзакции: %s", e)
            raise DBError(f"Ошибка БД: {e}") from e

    def save(self, task: Task) -> Task:
        with self._tx() as c:
            if task.id is None:
                cur = c.execute(
                    "INSERT INTO tasks(title,description,priority,status,due,created_at) "
                    "VALUES(?,?,?,?,?,?)",
                    (task.title, task.description, task.priority,
                     task.status, task.due, task.created_at.isoformat()))
                task.id = cur.lastrowid
            else:
                c.execute(
                    "UPDATE tasks SET title=?,description=?,priority=?,status=?,due=? WHERE id=?",
                    (task.title, task.description, task.priority,
                     task.status, task.due, task.id))
            log.info("Сохранена задача id=%s", task.id)
            return task

    def load(self, task_id: int | None = None):
        with self._tx() as c:
            if task_id is not None:
                row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
                return _row_to_task(row) if row else None
            rows = c.execute("SELECT * FROM tasks ORDER BY id").fetchall()
            return [_row_to_task(r) for r in rows]

    def search(self, query: str) -> list[Task]:
        q = f"%{query.lower()}%"
        with self._tx() as c:
            rows = c.execute(
                "SELECT * FROM tasks WHERE lower(title) LIKE ? OR lower(description) LIKE ? "
                "ORDER BY id", (q, q)).fetchall()
            return [_row_to_task(r) for r in rows]

    def delete(self, task_id: int) -> bool:
        with self._tx() as c:
            cur = c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            log.info("Удаление id=%s -> %s", task_id, bool(cur.rowcount))
            return cur.rowcount > 0

def _row_to_task(row: sqlite3.Row) -> Task:
    from datetime import datetime
    return Task(id=row["id"], title=row["title"], description=row["description"],
                priority=row["priority"], status=row["status"], due=row["due"],
                created_at=datetime.fromisoformat(row["created_at"]))
