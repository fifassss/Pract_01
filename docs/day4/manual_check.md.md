# Ручная проверка слоя данных (день 4)

Заполняется тестировщиком после слияния ветки разработчика в feature.

- Дата проверки:
- Ветка и коммит:
- ОС и версия Python:
- Проверяющий: Койнов А. В.

## Подготовка

```
pip install -r requirements.txt
python -m pytest
```

Для ручных сценариев используйте временную БД, а не файл из домашней папки.

## Сценарий «сохранение, перезапуск, загрузка»

Запускайте каждый блок отдельной командой python, чтобы имитировать перезапуск.

Шаг 1, создание и добавление:
```
python -c "from src.data.db import TaskDB; from src.core.models import Task; db=TaskDB('tmp_check.db'); db.connect(); db.save(Task(title='Купить молоко', priority='high', due='2026-12-01')); db.close()"
```

Шаг 2, новый запуск и чтение:
```
python -c "from src.data.db import TaskDB; db=TaskDB('tmp_check.db'); db.connect(); print(db.load()); db.close()"
```

Шаг 3, поиск по подстроке (ожидается одна задача «Купить молоко»):
```
python -c "from src.data.db import TaskDB; db=TaskDB('tmp_check.db'); db.connect(); print(db.search('молоко')); db.close()"
```

Шаг 4, удаление и проверка (ожидается пустой список):
```
python -c "from src.data.db import TaskDB; db=TaskDB('tmp_check.db'); db.connect(); print(db.delete(1)); print(db.load()); db.close()"
```

Шаг 5, содержимое файла: открыть tmp_check.db в любом просмотрщике (например DB Browser for SQLite) и убедиться, что задача видна с полями title, description, priority, status, due, created_at.

После проверки удалить tmp_check.db и не добавлять его в Git.

## Результаты

| № | Сценарий | Результат (ОК / баг) | Комментарий |
|---|---|---|---|
| 1 | Шаги 1-2: задача на месте после перезапуска | | |
| 2 | Шаг 3: поиск по подстроке | | |
| 3 | Шаг 4: удаление и пустой список | | |
| 4 | Шаг 5: поля задачи читаются в файле | | |
| 5 | Файл с чужим содержимым вместо БД | | |
| 6 | БД в папке без прав записи | | |
| 7 | Время загрузки (1000 задач) | | |
| 8 | Автотесты: python -m pytest | | |

## Итог

Все сценарии пройдены: да / нет
Найденные дефекты: см. docs/day4/bugs.md

---


