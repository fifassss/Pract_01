# Тест-кейсы ядра (день 3) — «Список задач»

Метод: чёрный ящик, функциональное тестирование и граничные значения. Колонки «Факт» и «Статус» заполняются после слияния ветки разработчика.

Покрываемые модули ядра: `models.py` (модель Task), `priority.py`, `status.py`, `search.py`, `tasks.py`, `storage.py`.

| ID | Требование | Предусловие | Шаги | Ожидаемый результат | Факт | Статус |
|---|---|---|---|---|---|---|
| TC-01 | Модель Task | ядро импортируется | `Task(id=1, title="Купить молоко")` | создаётся: priority="medium", status="open", due=None, done=False | | |
| TC-02 | Модель Task (title) | | `Task(id=1, title="a"*200)` | принимается, title из 200 символов | | |
| TC-03 | Модель Task (title) | | `Task(id=1, title="a"*201)` | ValueError (упоминает «200») | | |
| TC-04 | Модель Task (title) | | `Task(id=1, title="")` | ValueError («название») | | |
| TC-05 | Модель Task (title) | | `Task(id=1, title="   ")` | ValueError («название») | | |
| TC-06 | Модель Task (title) | | `Task(id=1, title=None)` | ValueError («название») | | |
| TC-07 | Модель Task (priority) | | `Task(id=1, title="t", priority="high")` | принимается, priority="high" | | |
| TC-08 | Модель Task (priority) | | `Task(id=1, title="t", priority="urgent")` | ValueError («приоритет») | | |
| TC-09 | Модель Task (status) | | `Task(id=1, title="t", status="done")` | принимается, done=True | | |
| TC-10 | Модель Task (status) | | `Task(id=1, title="t", status="closed")` | ValueError («статус») | | |
| TC-11 | Модель Task (due) | | `Task(id=1, title="t", due="2026-12-01")` | принимается, due сохранён (ISO) | | |
| TC-12 | Модель Task (due) | | `Task(id=1, title="t", due="01.12.2026")` | ValueError («срок») | | |
| TC-13 | Модель Task (due) | | `Task(id=1, title="t", due="2026-13-01")` | ValueError («срок») | | |
| TC-14 | Модель Task (due) | | `Task(id=1, title="t", due="not-a-date")` | ValueError («срок») | | |
| TC-15 | Приоритет | | `set(PRIORITIES)` | равно {"low", "medium", "high"} | | |
| TC-16 | Приоритет | | `normalize_priority(" HIGH ")` и `normalize_priority("Low")` | "high" и "low" (нормализация регистра/пробелов) | | |
| TC-17 | Приоритет | | `normalize_priority("urgent")` | ValueError | | |
| TC-18 | Приоритет | | `is_valid_priority("medium")` и `is_valid_priority("nope")` | True и False | | |
| TC-19 | Приоритет | задачи с приоритетами low/high/medium | `sort_by_priority(задачи)` | порядок high → medium → low (id [2,3,1]) | | |
| TC-20 | Статус | | `normalize_status(" DONE ")` и `normalize_status("Open")` | "done" и "open" | | |
| TC-21 | Статус | | `is_valid_status("open")` и `is_valid_status("archived")` | True и False | | |
| TC-22 | Статус | | `is_done(status="done")` и `is_done(status="open")` | True и False | | |
| TC-23 | Поиск | задачи «Купить молоко», «Позвонить маме» | `filter_tasks(задачи, "МОЛОКО")` | одна задача — «Купить молоко» (без учёта регистра, кириллица) | | |
| TC-24 | Поиск | те же задачи | `filter_tasks(задачи, "маме")` | одна задача — «Позвонить маме» | | |
| TC-25 | Поиск | те же задачи | `filter_tasks(задачи, "")` | обе задачи | | |
| TC-26 | Поиск | те же задачи | `filter_tasks(задачи, "zzz")` | пустой список | | |
| TC-27 | Поиск | задачи с due 2026-12-01 и 2027-01-15 | `filter_tasks(задачи, "2026-12")` | задача с due 2026-12-01 (поиск по сроку) | | |
| TC-28 | Задачи (CRUD) | пустой список | `add_task([], "Первая")`, `add_task([], "Вторая")` | id = 1 и id = 2, в списке 2 задачи, id уникальны | | |
| TC-29 | Задачи (CRUD) | | `add_task([], "")` | ValueError (валидация title на добавлении) | | |
| TC-30 | Задачи (CRUD) | задача создана | `update_task(задачи, id, title="Новая", priority="high")` | title и priority обновлены в самой задаче | | |
| TC-31 | Задачи (CRUD) | | `update_task(задачи, None, title="x")` | ValueError (id не задан) | | |
| TC-32 | Задачи (CRUD) | задача создана | `update_task(задачи, 999, title="x")` | KeyError (задача не найдена) | | |
| TC-33 | Задачи (CRUD) | задача создана | `mark_done(задачи, id)` | status="done", is_done=True | | |
| TC-34 | Задачи (CRUD) | пустой список | `mark_done([], 1)` | KeyError | | |
| TC-35 | Задачи (CRUD) | задача создана | `delete_task(задачи, id)` | задача удалена, список пуст | | |
| TC-36 | Задачи (CRUD) | пустой список | `delete_task([], 1)` | KeyError | | |
| TC-37 | Хранилище | | `save_tasks(задачи, path)` затем `load_tasks(path)` | заголовки задач восстановлены (roundtrip) | | |
| TC-38 | Хранилище | файла нет | `load_tasks(несуществующий path)` | пустой список | | |
| TC-39 | Хранилище | файл содержит «{ не json» | `load_tasks(битый path)` | StorageError | | |
| TC-40 | NFR | | добавление 1000 задач и `sort_by_priority` по ним | выполняется быстро (ориентир < 0,5 с), без зависаний | | |
