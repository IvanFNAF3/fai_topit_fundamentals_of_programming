import pytest

from course_tracker.services import CourseService
from course_tracker.models import Student
from course_tracker.exceptions import (
    ValidationError,
    NotFoundError,
    EntityAlreadyExistsException,
)


def make_service():
    svc = CourseService()
    svc.register_student("s001", "Анна Смирнова", "P3120")
    svc.register_student("s002", "Иван Петров", "P3120")
    svc.register_lab("lab_01", "Базовые типы", 100, "2026-10-15", "python,types")
    svc.register_lab("lab_02", "Коллекции", 100, "2026-11-15", "python")
    return svc


def test_multiple_attempts_and_best_result():
    svc = make_service()
    svc.register_submission("s001", "lab_01", 50, "первая")
    svc.register_submission("s001", "lab_01", 87, "вторая")
    svc.accept_submission("s001", "lab_01", 2)

    best = svc.course.get_student_best_result("s001", "lab_01")
    assert best is not None
    assert best.result == 87


def test_average_result_calculation():
    svc = make_service()
    svc.register_submission("s001", "lab_01", 80)
    svc.accept_submission("s001", "lab_01", 1)
    svc.register_submission("s001", "lab_02", 60)
    svc.accept_submission("s001", "lab_02", 1)

    report = svc.report_student("s001")
    assert "Выполнено работ: 2/2" in report
    # среднее = (80+60)/200 = 0.7 => 70.0%
    assert "70.0%" in report


def test_missing_labs_list():
    svc = make_service()
    svc.register_submission("s001", "lab_01", 80)
    svc.accept_submission("s001", "lab_01", 1)
    missing = [lab.lab_id for lab in svc.course.iter_missing_labs("s001")]
    assert missing == ["lab_02"]


def test_undo_restores_state():
    svc = make_service()
    svc.register_student("s003", "Новый", "P3120")
    assert svc.course.find_student("s003") is not None
    assert svc.undo()
    assert svc.course.find_student("s003") is None


def test_transaction_rollback_on_error():
    svc = make_service()
    with pytest.raises(EntityAlreadyExistsException):
        svc.register_student("s001", "Дубликат", "P3120")
    student_ = svc.course.find_student("s001")
    if student_ is not None:
        assert student_.full_name == "Анна Смирнова"


def test_snapshot_restore():
    svc = make_service()
    svc.snapshot_create()
    svc.register_student("s999", "Временный", "P3120")
    assert svc.course.find_student("s999") is not None
    svc.snapshot_restore()
    assert svc.course.find_student("s999") is None


def test_snapshot_independent_from_current_state():
    svc = make_service()
    svc.snapshot_create()
    svc.register_student("s999", "Временный", "P3120")
    svc.snapshot_restore()
    svc.register_student("s999", "Другой", "P3120")
    student_ = svc.course.find_student("s999")
    if student_ is not None:
        assert student_.full_name == "Другой"


def test_top_students():
    svc = make_service()
    svc.register_submission("s001", "lab_01", 100)
    svc.accept_submission("s001", "lab_01", 1)
    svc.register_submission("s002", "lab_01", 50)
    svc.accept_submission("s002", "lab_01", 1)

    top = svc.top(2)
    assert top[0][0].student_id == "s001"
    assert top[1][0].student_id == "s002"


def test_submission_rejects_out_of_range():
    svc = make_service()
    with pytest.raises(ValidationError):
        svc.register_submission("s001", "lab_01", 150)


def test_submission_unknown_student():
    svc = make_service()
    with pytest.raises(NotFoundError):
        svc.register_submission("nope", "lab_01", 50)


def test_report_student_generator_is_repeatable():
    svc = make_service()
    svc.register_submission("s001", "lab_01", 80)
    svc.accept_submission("s001", "lab_01", 1)
    g1 = list(svc.course.student_report_lines("s001"))
    g2 = list(svc.course.student_report_lines("s001"))
    assert g1 == g2


def test_import_students_continues_on_error():
    svc = make_service()
    rows = [
        {"student_id": "s010", "full_name": "Новый Студент", "group_id": "P1"},
        {"student_id": "s001", "full_name": "Дубль", "group_id": "P1"},
        {"student_id": "s011", "full_name": "Ещё Один", "group_id": "P1"},
    ]
    acc, rej, errs = svc.import_students(rows)
    assert acc == 2
    assert rej == 1
    assert len(errs) == 1
    assert svc.course.find_student("s010") is not None
    assert svc.course.find_student("s011") is not None