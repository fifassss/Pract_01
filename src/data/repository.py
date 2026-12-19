# src/data/repository.py — адаптер TaskDB под протокол ядра
from src.core import tasks as core_tasks

def make_repo(db):
    """Привязывает in-memory операции ядра к TaskDB, не меняя контракт ядра."""
    def persist(task):           # после add/set_status/close — сохранить
        return db.save(task)
    def refresh():               # list_tasks() читает из БД
        return db.load()
    return persist, refresh
