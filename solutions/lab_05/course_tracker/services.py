from __future__ import annotations
import copy
import functools
import logging
from typing import Callable

from course_tracker.models import Course, Student, Lab, Submission
from course_tracker.exceptions import NotFoundError

logger = logging.getLogger("course_tracker")


def transactional(method: Callable) -> Callable:
    """
    Декоратор для мутирующих методов сервиса.
    - Снимает снимок состояния перед вызовом.
    - При ошибке откатывает состояние.
    - При успехе сохраняет снимок в стек undo.
    Вложенные транзакции поддерживаются через счётчик глубины.
    """
    @functools.wraps(method)
    def wrapper(self: "CourseService", *args, **kwargs):
        is_outer = self._tx_depth == 0
        snapshot = self._snapshot_state() if is_outer else None
        self._tx_depth += 1
        try:
            result = method(self, *args, **kwargs)
        except Exception:
            self._tx_depth -= 1
            if is_outer and snapshot is not None:
                self._restore_state(snapshot)
                logger.exception("Transaction rollback in %s", method.__name__)
            raise
        self._tx_depth -= 1
        if is_outer and snapshot is not None:
            self._undo_stack.append(snapshot)
            logger.info("Transaction committed in %s", method.__name__)
        return result
    return wrapper


class CourseService:
    """Сервисный слой: бизнес-операции, транзакции, снимки, undo."""

    def __init__(self, course: Course | None = None) -> None:
        self.course: Course = course or Course()
        self._undo_stack: list[dict] = []
        self._manual_snapshot: dict | None = None
        self._tx_depth: int = 0

    # ---- внутреннее ----

    def _snapshot_state(self) -> dict:
        return copy.deepcopy(self.course.to_dict())

    def _restore_state(self, snapshot: dict) -> None:
        self.course.load_from_dict(snapshot)

    # ---- мутирующие команды ----

    @transactional
    def register_student(self, student_id: str, full_name: str, group_id: str) -> Student:
        return self.course.register_student(student_id, full_name, group_id)

    @transactional
    def register_lab(self, *args, **kwargs) -> Lab:
        return self.course.register_lab(*args, **kwargs)

    @transactional
    def register_submission(
        self, student_id: str, lab_id: str, result: float, comment: str = ""
    ) -> Submission:
        return self.course.register_submission(student_id, lab_id, result, comment)

    @transactional
    def accept_submission(
        self, student_id: str, lab_id: str, index: int, comment: str = ""
    ) -> Submission:
        return self.course.accept_submission(student_id, lab_id, index, comment)

    @transactional
    def reject_submission(
        self, student_id: str, lab_id: str, index: int, comment: str = ""
    ) -> Submission:
        return self.course.reject_submission(student_id, lab_id, index, comment)

    @transactional
    def change_active_of_student(self, student_id: str, active: bool) -> Student:
        return self.course.change_active_of_student(student_id, active)

    @transactional
    def import_students(self, rows: list[dict]) -> tuple[int, int, list[str]]:
        accepted = 0
        rejected = 0
        errors: list[str] = []
        for i, row in enumerate(rows):
            try:
                self.course.register_student(
                    row["student_id"], row["full_name"], row["group_id"]
                )
                accepted += 1
            except Exception as e:
                rejected += 1
                errors.append(f"строка {i + 1}: {e}")
        return accepted, rejected, errors

    @transactional
    def import_submissions(self, rows: list[dict]) -> tuple[int, int, list[str]]:
        accepted = 0
        rejected = 0
        errors: list[str] = []
        for i, row in enumerate(rows):
            try:
                sub = self.course.register_submission(
                    row["student_id"],
                    row["lab_id"],
                    float(row["result"]),
                    row.get("comment", ""),
                )
                status = row.get("status", "submitted")
                if status == "accepted":
                    self.course.accept_submission(
                        row["student_id"], row["lab_id"], sub.submission_index
                    )
                elif status == "rejected":
                    self.course.reject_submission(
                        row["student_id"], row["lab_id"], sub.submission_index
                    )
                accepted += 1
            except Exception as e:
                rejected += 1
                errors.append(f"строка {i + 1}: {e}")
        return accepted, rejected, errors

    # ---- undo ----

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        snapshot = self._undo_stack.pop()
        self._restore_state(snapshot)
        return True

    # ---- ручные снимки ----

    def snapshot_create(self) -> None:
        self._manual_snapshot = self._snapshot_state()

    def snapshot_restore(self) -> bool:
        if self._manual_snapshot is None:
            return False
        self._restore_state(self._manual_snapshot)
        return True

    # ---- read-only ----

    def get_list_students(self, filter: str = "", sort: str = "full_name") -> list[Student]:
        return self.course.get_list_students(filter, sort)

    def get_list_labs(self, filter: str = "") -> list[Lab]:
        return self.course.get_list_labs(filter)

    def report_student(self, student_id: str) -> str:
        return self.course.report_student(student_id)

    def report_student_as_list(self, student_id: str) -> list[str]:
        return self.course.report_student_as_list(student_id)

    def report_student_as_generator(self, student_id: str):
        return self.course.student_report_lines(student_id)

    def report_group(self) -> str:
        return "\n".join(self.course.report_group_lines())

    def report_lab(self, lab_id: str) -> str:
        return "\n".join(self.course.report_lab_lines(lab_id))

    def report_missing(self) -> str:
        return "\n".join(self.course.report_missing_lines())

    def top(self, n: int = 5) -> list[tuple[Student, float]]:
        return self.course.top_students(n)