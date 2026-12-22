from __future__ import annotations
import sys
import tracemalloc

from course_tracker.models import Course


def format_memory_summary(course: Course) -> str:
    student_count = len(course.student_list)
    lab_count = len(course.lab_list)
    submission_count = sum(len(v) for v in course.submission_dict.values())

    students_size = sys.getsizeof(course.student_list)
    labs_size = sys.getsizeof(course.lab_list)
    submissions_size = sys.getsizeof(course.submission_dict)
    for v in course.submission_dict.values():
        submissions_size += sys.getsizeof(v)

    current, peak = tracemalloc.get_traced_memory()

    lines = [
        f"Студенты: {student_count}",
        f"Работы: {lab_count}",
        f"Попытки: {submission_count}",
        f"Размер student_list: {students_size} байт",
        f"Размер lab_list: {labs_size} байт",
        f"Размер submission_dict: {submissions_size} байт",
        f"Текущая память: {current} байт ({current / 1024:.1f} KiB)",
        f"Пиковая память: {peak} байт ({peak / 1024:.1f} KiB)",
    ]
    return "\n".join(lines)


def compare_list_vs_generator(course: Course, student_id: str) -> str:
    """
    Сравнивает пиковое потребление памяти при построении отчёта
    списком (report_student_as_list) и генератором (student_report_lines).
    """
    # baseline
    tracemalloc.reset_peak()

    # список
    tracemalloc.reset_peak()
    list_report = course.report_student_as_list(student_id)
    list_current, list_peak = tracemalloc.get_traced_memory()
    del list_report

    # генератор
    tracemalloc.reset_peak()
    gen_iter = course.student_report_lines(student_id)
    for _ in gen_iter:
        pass
    gen_current, gen_peak = tracemalloc.get_traced_memory()
    del gen_iter

    return "\n".join([
        "Сравнение памяти: отчёт списком vs генератором",
        f"  list:      current={list_current} B, peak={list_peak} B",
        f"  generator: current={gen_current} B, peak={gen_peak} B",
        "  Генератор не хранит все строки в памяти одновременно,",
        "  поэтому пиковое потребление должно быть ниже.",
    ])