# CourseTracker

Консольное приложение для управления учебным курсом: студенты, лабораторные работы, попытки сдачи, статистика, импорт/экспорт, снимки состояния, undo и анализ памяти.

## Требования

- Python 3.10+
- pytest (для тестов)

## Создание виртуального окружения

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
.venv\Scripts\activate       # Windows
```

## Установка зависимостей

```bash
pip install pytest
```

## Запуск

```bash
python -m course_tracker
```

Состояние автоматически загружается из `data/state.json` при старте и сохраняется при exit. Лог пишется в `data/course_tracker.log`.

## Команды

### Основные
| Команда | Описание |
| --- | --- |
| `help` | Показывает список доступных команд |
| `exit` | Сохранить состояние и выйти |

### Студенты
| Команда | Описание |
| --- | --- |
| `student add <id> "<имя>" <группа>` | Регистрация студента |
| `student list [sort]` | Список (sort: full_name, group_id, student_id) |
| `student show <id>` | Данные студента |
| `student deactivate <id>` | Деактивировать студента |
| `student activate <id>` | Активировать студента |
| `student search <query>` | Поиск (id/имя/группа, регистронезависимо) |

### Лабораторные работы
| Команда | Описание |
| --- | --- |
| `lab add <id> "<название>" <max> <deadline> [теги] [описание]` | Создать |
| `lab list` | Список |
| `lab show <id>` | Данные |
| `lab search <query>` | Поиск (id/имя/группа, регистронезависимо) |

### Попытки
| Команда | Описание |
| --- | --- |
| `submit <sid> <lid> <score> ["комментарий"]` | Регистрация попытки |
| `submission accept <sid> <lid> <index> ["комментарий"]` | Принять попытку |
| `submission reject <sid> <lid> <index> ["комментарий"]` | Отклонить попытку |
| `history <sid>` | История попыток |

### Отчеты
| Команда | Описание |
| --- | --- |
| `report student <id>` | Отчет по студенту |
| `report group` | Отчет по группам |
| `report lab <id>` | Отчет по лабораторной |
| `report missing` | Список несданных работ |
| `top <n>` | Рейтинг студентов |

### Импорт и экспорт
| Команда | Описание |
| --- | --- |
| `import students <path.csv>` | Импорт студентов |
| `import submissions <path.csv>` | Импорт попыток |
| `export json <path>` | Экспорт отчёта в JSON |
| `export csv <path>` | Экспорт отчёта в CSV |
| `save` | Сохранить состояние |

### История и отмена
| Команда | Описание |
| --- | --- |
| `snapshot create` | Ручной снимок |
| `snapshot restore` | Восстановить ручной снимок |
| `undo` | Отменить последнее изменение |

### Анализ памяти
| Команда | Описание |
| --- | --- |
| `memory` | Статистика памяти |
| `memory profile` | Сравнение памяти: list vs generator |
| `verify` | Проверка целостности состояния |

## Формат CSV для импорта

### students.csv
```
student_id,full_name,group_id
s001,"Анна Смирнова",P3120
s002,"Иван Петров",P3120
```

### submissions.csv
```
student_id,lab_id,result,comment,status
s001,lab_01,87.5,"Первая попытка",accepted
s002,lab_01,50,"",submitted
```

`status` — `submitted` (по умолчанию), `accepted`, `rejected`.

## Форматы JSON:
### Для импорта data/state.json
```json
{
  "students": [...],
  "labs": [...],
  "submissions": [...]
}
```

### Для экспорта
```json
{
  "students": [
    {"student_id": "...", "full_name": "...", "group_id": "...", "is_active": true, "report": "..."}
  ]
}
```
## Запуск тестов

```bash
pytest -v
```

## Архитектура
```
course_tracker/
├── __main__.py      # точка входа, логирование, tracemalloc
├── constants.py     # константы, SubmitStatus, help
├── exceptions.py    # иерархия исключений
├── models.py        # Student, Lab, Submission, Course + итераторы/генераторы
├── services.py      # CourseService: транзакции, undo, снимки
├── storage.py       # JSON/CSV, атомарная запись
├── memory.py        # анализ памяти
├── decorators.py    # @log_command, @timed
└── cli.py           # интерактивный цикл, таблица команд
```

Слои:

- models — доменные сущности и инварианты.
- services — бизнес-операции, транзакции (снимок → операция → откат/коммит), undo, ручные снимки.
- storage — сериализация, атомарная запись, CSV.
- cli — только ввод/вывод и вызов сервиса.
- memory, decorators — сквозные механизмы.

## Известные ограничения

- Undo и ручной снимок живут только в памяти текущего процесса; на диск не сохраняются.
- Импорт CSV не поддерживает вложенные кавычки/переносы строк в полях (стандартный csv.DictReader).
- При экспорте export csv в отчёт попадают только студенты, без попыток.
- memory profile сравнивает память для одного (первого) студента.


