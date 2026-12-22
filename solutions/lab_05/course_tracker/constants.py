import enum
from pathlib import Path

DEFAULT_DATA_DIR = Path("data")
DEFAULT_STATE_FILE = DEFAULT_DATA_DIR / "state.json"
DEFAULT_LOG_FILE = DEFAULT_DATA_DIR / "course_tracker.log"
DEFAULT_EXPORT_DIR = Path("exports")


class SubmitStatus(enum.Enum):
    submitted = 0
    accepted = 1
    rejected = 2


help_command: str = """
Основные команды:
  help                                        Показывает список команд
  exit                                        Сохраняет состояние и выходит

Студенты:
  student add <id> "<имя>" <группа>           Регистрирует студента
  student list [sort]                         Список студентов (sort: full_name|group_id|student_id)
  student show <id>                           Показывает данные студента
  student deactivate <id>                     Деактивирует студента
  student activate <id>                       Активирует студента
  student search <query>                      Поиск студентов (id/имя/группа)

Лабораторные работы:
  lab add <id> "<название>" <макс.балл> <YYYY-MM-DD> [теги] [описание]
  lab list
  lab show <id>
  lab search <query>

Попытки:
  submit <student_id> <lab_id> <score> ["комментарий"]
  submission accept <student_id> <lab_id> <index> ["комментарий"]
  submission reject <student_id> <lab_id> <index> ["комментарий"]
  history <student_id>

Отчёты:
  report student <id>
  report group
  report lab <id>
  report missing
  top <n>

Импорт/экспорт:
  import students <path.csv>
  import submissions <path.csv>
  export json <path>
  export csv <path>
  save

Снимки и отмена:
  snapshot create
  snapshot restore
  undo

Анализ памяти:
  memory
  memory profile

Проверка:
  verify
"""