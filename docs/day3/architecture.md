# Архитектура «Список задач» (день 3)

## Слои

| Слой | Модуль | Ответственность |
|---|---|---|
| UI | src/ui (дни 5-6) | окна, список задач, фильтры, кнопки |
| Ядро | src/core | валидация, приоритеты, статусы, поиск, CRUD задач |
| Данные | src/data (день 4) | SQLite, CRUD задач |

Зависимости идут только вниз: UI -> ядро -> данные. Ядро не импортирует tkinter и sqlite3, поэтому тестируется отдельно (требование ТЗ раздел 5).

## Диаграмма классов

```mermaid
classDiagram
    class Task {
        +int id
        +str title
        +str description
        +str priority
        +str status
        +str due_date
    }
    class tasks {
        +validate_task(task) None
        +add_task(task) Task
        +set_status(task_id, status) Task
        +delete_task(task_id) None
    }
    class search {
        +filter_tasks(tasks, query) list
    }
    class storage {
        +init_storage(path) None
        +load_tasks() list
        +save_tasks(tasks) None
    }
    search ..> Task
    search ..> Task : ищет по полю title
    storage ..> Task : сохраняет задачи
```

Модули ядра реализованы как наборы функций, а не классов: состояния у них нет. Единственная сущность с данными - Task (dataclass).

## Контракт интерфейсов

Названия и сигнатуры обязательны для разработчика, UI и слоя данных.

| Модуль | Элемент | Поведение |
|---|---|---|
| models | `Task(id=None, title="", description="", priority="medium", status="todo", due_date=None)` | dataclass |
| tasks | `validate_task(task) -> None` | title не пустой; priority из low/medium/high; status из todo/doing/done; иначе ValueError |
| tasks | `add_task(task) -> Task` | валидирует и возвращает задачу с присвоенным id |
| tasks | `set_status(task_id, status) -> Task` | меняет статус; недопустимый статус -> ValueError; нет задачи -> KeyError |
| tasks | `delete_task(task_id) -> None` | удаляет задачу; нет задачи -> KeyError |
| search | `filter_tasks(tasks, query) -> list[Task]` | подстрока в title без учёта регистра; пустой запрос - весь список |
| storage | `init_storage(path)`, `load_tasks()`, `save_tasks(tasks)` | создаёт файл хранилища при первом запуске; чтение и запись задач |

## Что хранит БД (для дня 4)

В таблице задач лежат поля id, title, description, priority, status, due_date. Отдельного мастер-пароля и шифрования нет - это не парольный менеджер.

## Соответствие требованиям

| Требование | Где реализовано |
|---|---|
| M1 создание задачи | tasks.add_task |
| M2 валидация ввода | tasks.validate_task |
| M3 приоритет | models.Task (priority) |
| M5 поиск | search.filter_tasks |
| M6 удаление | tasks.delete_task |
| S2 смена статуса | tasks.set_status |
