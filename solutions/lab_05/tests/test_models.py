import pytest
from datetime import date

from course_tracker.models import Student, Submission, Lab, Course
from course_tracker.exceptions import (
    ValidationError,
    EntityAlreadyExistsException,
)


def test_student_is_created():
    student = Student("s001", "Анна Смирнова", "P3120")
    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group_id == "P3120"
    assert student.is_active is True


def test_student_reject_with_empty_id():
    with pytest.raises(ValidationError):
        Student("", "Иван", "R1")


def test_student_reject_with_empty_name():
    with pytest.raises(ValidationError):
        Student("s002", "   ", "R1")


def test_student_reject_id_with_space():
    with pytest.raises(ValidationError):
        Student("s 001", "Анна", "R1")


def test_student_same_id():
    course = Course()
    course.register_student("s001", "Анна", "P3120")
    with pytest.raises(EntityAlreadyExistsException):
        course.register_student("s001", "Другая", "P3120")


def test_lab_is_created():
    lab = Lab("lab_01", "Лабораторная №1", 100, "2026-12-31", "python,test", "Создать проект")
    assert lab.lab_id == "lab_01"
    assert lab.lab_name == "Лабораторная №1"
    assert lab.max_result == 100
    assert lab.deadline == date.fromisoformat("2026-12-31")
    assert lab.tags == {"python", "test"}
    assert lab.description == "Создать проект"


def test_lab_rejects_nonpositive_result():
    with pytest.raises(ValidationError):
        Lab("a", "A", -53, "2015-10-11")


def test_lab_rejects_duplicate_tags():
    with pytest.raises(ValidationError):
        Lab("a", "A", 100, "2026-10-10", "python,python")


def test_lab_rejects_bad_date():
    with pytest.raises(ValidationError):
        Lab("a", "A", 100, "not-a-date")


def test_submission_rejects_negative_result():
    with pytest.raises(ValidationError):
        Submission("s001", "lab_01", -5)


def test_submission_created():
    sub = Submission("s001", "lab_01", 50)
    assert sub.submission_index == 1
    assert sub.result == 50


def test_submission_index_positive():
    with pytest.raises(ValidationError):
        Submission("s001", "lab_01", 50, submission_index=0)


def test_course_submission_range_checked():
    course = Course()
    course.register_student("s001", "A", "G1")
    course.register_lab("lab_01", "L", 100, "2026-12-31")
    with pytest.raises(ValidationError):
        course.register_submission("s001", "lab_01", 150)


def test_custom_iterator_repeatable():
    course = Course()
    course.register_student("s001", "A", "G1")
    course.register_student("s002", "B", "G1")
    first = [s.student_id for s in course]
    second = [s.student_id for s in course]
    assert first == second
    assert set(first) == {"s001", "s002"}