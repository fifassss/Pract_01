# tests/test_data.py
import os, tempfile, pytest
from datetime import datetime
from src.core.models import Task
from src.data.db import TaskDB, DBConnectionError

def fresh_db():
    p = os.path.join(tempfile.mkdtemp(), "t.db")
    db = TaskDB(p); db.connect(); return db

def test_save_restart_load():
    db = fresh_db()
    t = Task(title="Купить хлеб", priority="high", created_at=datetime.now())
    db.save(t); db.close()
    db2 = TaskDB(db.path); db2.connect()          # «перезапуск»
    got = db2.load()
    assert len(got) == 1 and got[0].title == "Купить хлеб" and got[0].id == t.id
    db2.close()

def test_network_error():
    db = TaskDB("/nonexistent_dir/x.db")
    with pytest.raises(DBConnectionError):
        db.connect()

def test_empty_data():
    db = fresh_db()
    assert db.load() == []          # пустая БД — пустой список, не падение
    assert db.search("нет") == []
    db.close()
