# Диаграммы последовательности (день 3) — Список задач

## Сценарий 1. Первый запуск: инициализация хранилища (US-1, M1)

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant UI
    participant S as core.storage
    participant D as Данные
    U->>UI: открыть приложение (первый запуск)
    UI->>S: init_storage(path)
    S->>D: создать tasks.json, если файла нет
    D-->>S: готово
    S-->>UI: хранилище готово
```

## Сценарий 2. Добавление задачи (US-2, M2)

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant UI
    participant T as core.tasks
    participant D as Данные
    U->>UI: заполнить задачу (заголовок, приоритет, статус)
    UI->>T: validate_task(данные)
    T-->>UI: ok или ошибка валидации
    U->>UI: сохранить задачу
    UI->>T: add_task(задача)
    T->>D: сохранить Task
    D-->>T: готово
```

## Сценарий 3. Поиск и показ задачи (US-6, US-7, M6, M7)

```mermaid
sequenceDiagram
    actor U as Пользователь
    participant UI
    participant F as core.search
    participant T as core.tasks
    U->>UI: ввод строки поиска
    UI->>F: filter_tasks(задачи, строка)
    F-->>UI: отфильтрованный список
    U->>UI: открыть задачу
    UI->>T: get_task(id)
    T-->>UI: детали задачи (заголовок, приоритет, статус)
```
