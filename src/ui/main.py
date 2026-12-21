"""
Простенький UI приложения «Список задач» (дни 5-6).
Запуск:          python task_list_ui.py
Зависимости:     только стандартная библиотека (tkinter, sqlite3).
Файл самодостаточен. Логика внутри разделена по слоям, чтобы потом
легко разнести по src/core, src/data, src/ui:
  - ЯДРО      -> приоритеты, проверка, дедлайны, поиск/фильтр, сортировка, статистика
  - ДАННЫЕ    -> класс Storage (SQLite: tasks.db)
  - ИНТЕРФЕЙС -> таблица задач, диалог задачи, отметка выполнения
"""
import sqlite3
import tkinter as tk
from dataclasses import dataclass
from datetime import date, datetime
from tkinter import messagebox, ttk
from typing import List, Optional

# ============================ ЯДРО (src/core) ============================
PRIORITIES = {1: "Низкий", 2: "Средний", 3: "Высокий"}
STATUS_ACTIVE = "active"
STATUS_DONE = "done"


@dataclass
class Task:
    id: Optional[int] = None
    title: str = ""
    description: str = ""
    priority: int = 2        # 1 = низкий, 2 = средний, 3 = высокий
    due: str = ""           # 'ГГГГ-ММ-ДД' или пусто
    done: bool = False
    created_at: str = ""


def normalize_title(title: str) -> str:
    return (title or "").strip()


def validate_title(title: str) -> None:
    if not normalize_title(title):
        raise ValueError("Название задачи не может быть пустым")


def priority_label(priority: int) -> str:
    return PRIORITIES.get(priority, "Средний")


def parse_due(due: str) -> Optional[date]:
    """Принимает 'ГГГГ-ММ-ДД' или пусто. Возвращает date или None."""
    due = (due or "").strip()
    if not due:
        return None
    return datetime.strptime(due, "%Y-%m-%d").date()


def is_overdue(task: "Task", today: Optional[date] = None) -> bool:
    """Просрочена ли активная задача (дедлайн в прошлом)."""
    today = today or date.today()
    try:
        d = parse_due(task.due)
    except ValueError:
        return False
    return d is not None and not task.done and d < today


def sort_tasks(tasks: List[Task]) -> List[Task]:
    """Сначала невыполненные, затем по приоритету (высокий раньше), затем по дедлайну."""
    def key(t: Task):
        return (t.done, -t.priority, t.due or "9999-99-99")
    return sorted(tasks, key=key)


def filter_tasks(tasks: List[Task], query: str = "", status_filter: str = "all") -> List[Task]:
    q = (query or "").strip().lower()
    out = []
    for t in tasks:
        if status_filter == STATUS_DONE and not t.done:
            continue
        if status_filter == STATUS_ACTIVE and t.done:
            continue
        if q and q not in t.title.lower() and q not in t.description.lower():
            continue
        out.append(t)
    return out


def count_stats(tasks: List[Task]):
    """Возвращает (всего, выполнено, осталось)."""
    total = len(tasks)
    done = sum(1 for t in tasks if t.done)
    return total, done, total - done


# ============================ ДАННЫЕ (src/data) ============================
class Storage:
    def __init__(self, path="tasks.db"):
        self.conn = sqlite3.connect(path)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS tasks("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "title TEXT NOT NULL,"
            "description TEXT,"
            "priority INTEGER DEFAULT 2,"
            "due TEXT,"
            "done INTEGER DEFAULT 0,"
            "created_at TEXT)"
        )
        self.conn.commit()

    def list_tasks(self) -> List[Task]:
        rows = self.conn.execute(
            "SELECT id, title, description, priority, due, done, created_at FROM tasks"
        ).fetchall()
        return [Task(id=r[0], title=r[1], description=r[2] or "", priority=r[3],
                     due=r[4] or "", done=bool(r[5]), created_at=r[6] or "")
                for r in rows]

    def add_task(self, t: Task) -> Task:
        cur = self.conn.execute(
            "INSERT INTO tasks(title, description, priority, due, done, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (t.title, t.description, t.priority, t.due, int(t.done), t.created_at))
        self.conn.commit()
        t.id = cur.lastrowid
        return t

    def update_task(self, t: Task):
        self.conn.execute(
            "UPDATE tasks SET title=?, description=?, priority=?, due=?, done=? WHERE id=?",
            (t.title, t.description, t.priority, t.due, int(t.done), t.id))
        self.conn.commit()

    def delete_task(self, task_id: int):
        self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
        self.conn.commit()

    def set_done(self, task_id: int, done: bool):
        self.conn.execute("UPDATE tasks SET done=? WHERE id=?", (int(done), task_id))
        self.conn.commit()


# ============================ ИНТЕРФЕЙС (src/ui) ============================
class TaskDialog(tk.Toplevel):
    """Добавление / редактирование задачи."""
    def __init__(self, master, task: Optional[Task] = None):
        super().__init__(master)
        self.title("Задача")
        self.resizable(False, False)
        self.result = None
        t = task or Task()
        self.v = {
            "title": tk.StringVar(value=t.title),
            "description": tk.StringVar(value=t.description),
            "priority": tk.StringVar(value=priority_label(t.priority)),
            "due": tk.StringVar(value=t.due),
        }
        row = ttk.Frame(self)
        row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="Название:", width=11).pack(side="left")
        ttk.Entry(row, textvariable=self.v["title"], width=32).pack(side="left")

        row = ttk.Frame(self)
        row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="Описание:", width=11).pack(side="left")
        ttk.Entry(row, textvariable=self.v["description"], width=32).pack(side="left")

        row = ttk.Frame(self)
        row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="Приоритет:", width=11).pack(side="left")
        ttk.Combobox(row, textvariable=self.v["priority"], width=29, state="readonly",
                     values=list(PRIORITIES.values())).pack(side="left")

        row = ttk.Frame(self)
        row.pack(fill="x", padx=14, pady=4)
        ttk.Label(row, text="Дедлайн:", width=11).pack(side="left")
        ttk.Entry(row, textvariable=self.v["due"], width=32).pack(side="left")
        ttk.Label(self, text="Формат дедлайна: ГГГГ-ММ-ДД (можно пусто)",
                  foreground="#888888").pack(padx=14, anchor="w")

        bar = ttk.Frame(self)
        bar.pack(pady=12)
        ttk.Button(bar, text="Сохранить", command=self._ok).pack(side="left", padx=6)
        ttk.Button(bar, text="Отмена", command=self.destroy).pack(side="left", padx=6)

        self.transient(master)
        self.grab_set()

    def _ok(self):
        title = normalize_title(self.v["title"].get())
        if not title:
            messagebox.showwarning("Задача", "Заполните поле «Название»")
            return
        due = self.v["due"].get().strip()
        if due:
            try:
                parse_due(due)
            except ValueError:
                messagebox.showwarning("Задача", "Дедлайн в формате ГГГГ-ММ-ДД")
                return
        label = self.v["priority"].get()
        priority = next((k for k, v in PRIORITIES.items() if v == label), 2)
        self.result = Task(title=title,
                           description=self.v["description"].get().strip(),
                           priority=priority, due=due)
        self.destroy()


class MainWindow:
    def __init__(self, root, storage: Storage):
        self.root, self.storage = root, storage
        root.title("Список задач")
        root.geometry("840x500")

        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Поиск:").pack(side="left")
        self.search = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.search, width=22)
        ent.pack(side="left", padx=6)
        ent.bind("<KeyRelease>", lambda _e: self.refresh())

        ttk.Label(top, text="Статус:").pack(side="left", padx=(10, 2))
        self.status = tk.StringVar(value="Все")
        cb = ttk.Combobox(top, textvariable=self.status, width=12, state="readonly",
                          values=("Все", "Активные", "Выполненные"))
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        for text, cmd in (("Добавить", self.add), ("Изменить", self.edit),
                          ("Удалить", self.delete), ("Выполнено", self.toggle_done)):
            ttk.Button(top, text=text, command=cmd).pack(side="left", padx=4)

        cols = ("title", "priority", "due", "status")
        heads = {"title": ("Название", 320), "priority": ("Приоритет", 110),
                 "due": ("Дедлайн", 120), "status": ("Статус", 130)}
        self.tree = ttk.Treeview(root, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=heads[c][0])
            self.tree.column(c, width=heads[c][1], anchor="w")
        self.tree.tag_configure("done", foreground="#888888")
        self.tree.pack(fill="both", expand=True, padx=8, pady=(8, 0))
        self.tree.bind("<Double-1>", lambda _e: self.edit())

        self.stats = ttk.Label(root, text="", padding=(10, 6))
        self.stats.pack(fill="x")

        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        all_tasks = self.storage.list_tasks()
        status_map = {"Все": "all", "Активные": STATUS_ACTIVE, "Выполненные": STATUS_DONE}
        visible = filter_tasks(sort_tasks(all_tasks), self.search.get(),
                               status_map.get(self.status.get(), "all"))
        for t in visible:
            if t.done:
                status_text = "Выполнено"
            elif is_overdue(t):
                status_text = "Просрочено"
            else:
                status_text = "Активно"
            self.tree.insert("", "end", iid=str(t.id),
                             values=(t.title, priority_label(t.priority),
                                     t.due or "—", status_text),
                             tags=("done",) if t.done else ())
        total, done, pending = count_stats(all_tasks)
        self.stats.config(text=f"Всего: {total}    Выполнено: {done}    Осталось: {pending}")

    def _selected(self) -> Optional[Task]:
        sel = self.tree.selection()
        if not sel:
            return None
        for t in self.storage.list_tasks():
            if t.id == int(sel[0]):
                return t
        return None

    def add(self):
        dlg = TaskDialog(self.root)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        dlg.result.created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.storage.add_task(dlg.result)
        self.refresh()

    def edit(self):
        t = self._selected()
        if not t:
            messagebox.showinfo("Задача", "Выберите задачу в таблице")
            return
        dlg = TaskDialog(self.root, t)
        self.root.wait_window(dlg)
        if not dlg.result:
            return
        dlg.result.id = t.id
        dlg.result.done = t.done
        dlg.result.created_at = t.created_at
        self.storage.update_task(dlg.result)
        self.refresh()

    def delete(self):
        t = self._selected()
        if not t:
            messagebox.showinfo("Задача", "Выберите задачу в таблице")
            return
        if messagebox.askyesno("Удалить", f"Удалить «{t.title}»?"):
            self.storage.delete_task(t.id)
            self.refresh()

    def toggle_done(self):
        t = self._selected()
        if not t:
            messagebox.showinfo("Задача", "Выберите задачу в таблице")
            return
        self.storage.set_done(t.id, not t.done)
        self.refresh()


def main():
    storage = Storage("tasks.db")
    root = tk.Tk()
    MainWindow(root, storage)
    root.mainloop()


if __name__ == "__main__":
    main()
