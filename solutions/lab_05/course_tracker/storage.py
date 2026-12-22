from __future__ import annotations
import csv
import json
import os
import tempfile
from pathlib import Path

from course_tracker.exceptions import StorageError
from course_tracker.models import Course


def atomic_write_text(path: Path, content: str) -> None:
    """
    Атомарная запись: пишем во временный файл в той же директории,
    сбрасываем на диск, затем переименовываем. При ошибке — удаляем
    временный файл.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name, suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception as e:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise StorageError(f"Не удалось сохранить файл {path}: {e}") from e


def save_state(course: Course, path: Path) -> None:
    content = json.dumps(course.to_dict(), ensure_ascii=False, indent=2)
    atomic_write_text(path, content)


def load_state(course: Course, path: Path) -> bool:
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise StorageError(f"Не удалось загрузить {path}: {e}") from e
    course.load_from_dict(data)
    return True


# ---------- CSV импорт ----------

def read_students_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def read_submissions_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


# ---------- Экспорт отчёта ----------

def export_report_json(path: Path, report: dict) -> None:
    atomic_write_text(path, json.dumps(report, ensure_ascii=False, indent=2))


def export_report_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        atomic_write_text(path, "")
        return

    fieldnames: list[str] = []
    for row in rows:
        for k in row.keys():
            if k not in fieldnames:
                fieldnames.append(k)

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name, suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
    except Exception as e:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise StorageError(f"Не удалось записать CSV {path}: {e}") from e