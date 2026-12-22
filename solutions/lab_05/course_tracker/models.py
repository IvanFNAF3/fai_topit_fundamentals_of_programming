from datetime import date, datetime
from typing import Iterator

from course_tracker.exceptions import (
    ValidationError,
    NotFoundError,
    EntityAlreadyExistsException,
)
from course_tracker.constants import SubmitStatus


class Student:
    def __init__(self, student_id: str, full_name: str, group_id: str):
        if not student_id or not student_id.strip():
            raise ValidationError("ID студента не должен быть пустым!")
        if " " in student_id:
            raise ValidationError("ID студента не должен содержать пробелов!")
        if not full_name or not full_name.strip():
            raise ValidationError("Полное имя студента не должно быть пустым!")
        if not group_id or not group_id.strip():
            raise ValidationError("Учебная группа не должна быть пустой!")

        self.student_id: str = student_id.strip()
        self.full_name: str = full_name.strip()
        self.group_id: str = group_id.strip()
        self.register_time: date = date.today()
        self.is_active: bool = True

    def __str__(self) -> str:
        status = "активен(на)" if self.is_active else "неактивен(на)"
        return f"{self.student_id}  {self.full_name}  {self.group_id}  ({status})"

    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "full_name": self.full_name,
            "group_id": self.group_id,
            "register_time": self.register_time.isoformat(),
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Student":
        s = cls(data["student_id"], data["full_name"], data["group_id"])
        s.register_time = date.fromisoformat(data["register_time"])
        s.is_active = bool(data.get("is_active", True))
        return s


class Lab:
    def __init__(
        self,
        lab_id: str,
        lab_name: str,
        max_result: int,
        deadline: str,
        tags: str = "",
        description: str = "",
    ):
        if not lab_id or not lab_id.strip():
            raise ValidationError("ID лабораторной работы не должен быть пустым!")
        if " " in lab_id:
            raise ValidationError("ID лабораторной работы не должен содержать пробелов!")
        if not lab_name or not lab_name.strip():
            raise ValidationError("Название лабораторной работы не должно быть пустым!")
        if max_result <= 0:
            raise ValidationError("Максимальный результат должен быть положительным!")

        self.lab_id: str = lab_id.strip()
        self.lab_name: str = lab_name.strip()
        self.description: str = description or ""
        self.max_result: int = max_result
        self.tags: set[str] = set()

        try:
            self.deadline: date = date.fromisoformat(deadline)
        except (ValueError, TypeError):
            raise ValidationError(
                "Дата не соответствует формату YYYY-mm-dd. Пример: 2026-12-15"
            )

        if tags:
            seen: set[str] = set()
            for raw in tags.split(","):
                normalized = raw.strip().lower()
                if not normalized:
                    raise ValidationError("Тэги не должны быть пустыми!")
                if normalized in seen:
                    raise ValidationError("Тэги не должны повторяться!")
                seen.add(normalized)
                self.tags.add(normalized)

    def __str__(self) -> str:
        return (
            f"Id: {self.lab_id}\n"
            f"Название: {self.lab_name}\n"
            f"Описание: {self.description}\n"
            f"Максимальный балл: {self.max_result}\n"
            f"Дедлайн: {self.deadline.isoformat()}\n"
            f"Тэги: {', '.join(sorted(self.tags))}"
        )

    def to_dict(self) -> dict:
        return {
            "lab_id": self.lab_id,
            "lab_name": self.lab_name,
            "description": self.description,
            "max_result": self.max_result,
            "deadline": self.deadline.isoformat(),
            "tags": sorted(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Lab":
        tags = ",".join(data.get("tags", []))
        return cls(
            data["lab_id"],
            data["lab_name"],
            data["max_result"],
            data["deadline"],
            tags=tags,
            description=data.get("description", ""),
        )


class Submission:
    def __init__(
        self,
        student_id: str,
        lab_id: str,
        result: float,
        comment: str = "",
        submission_index: int = 1,
        submission_date: datetime | None = None,
    ):
        if not student_id:
            raise ValidationError("ID студента не может быть пустым!")
        if not lab_id:
            raise ValidationError("ID лабораторной работы не может быть пустым!")
        if submission_index <= 0:
            raise ValidationError("Номер попытки должен быть положительным целым числом!")
        if result < 0:
            raise ValidationError("Результат не может быть отрицательным!")

        self.student_id: str = student_id
        self.lab_id: str = lab_id
        self.result: float = float(result)
        self.comment: str = comment or ""
        self.submission_index: int = submission_index
        self.submission_date: datetime = submission_date or datetime.now()
        self.status: SubmitStatus = SubmitStatus.submitted

    def __str__(self) -> str:
        return (
            f"Попытка #{self.submission_index} [{self.status.name}] "
            f"result={self.result} date={self.submission_date.isoformat()} "
            f"comment={self.comment!r}"
        )

    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "lab_id": self.lab_id,
            "submission_index": self.submission_index,
            "result": self.result,
            "submission_date": self.submission_date.isoformat(),
            "comment": self.comment,
            "status": self.status.name,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Submission":
        s = cls(
            data["student_id"],
            data["lab_id"],
            data["result"],
            data.get("comment", ""),
            data["submission_index"],
            datetime.fromisoformat(data["submission_date"]),
        )
        try:
            s.status = SubmitStatus[data.get("status", "submitted")]
        except KeyError:
            s.status = SubmitStatus.submitted
        return s


class StudentIterator:
    """Пользовательский итератор по студентам (повторный и независимый обход)."""

    def __init__(self, course: "Course"):
        self._course = course
        self._ids: list[str] = list(course.student_list.keys())
        self._index: int = 0

    def __iter__(self) -> "StudentIterator":
        return self

    def __next__(self) -> Student:
        if self._index >= len(self._ids):
            raise StopIteration
        sid = self._ids[self._index]
        self._index += 1
        return self._course.student_list[sid]


class Course:
    def __init__(self) -> None:
        self.student_list: dict[str, Student] = {}
        self.lab_list: dict[str, Lab] = {}
        self.submission_dict: dict[tuple[str, str], list[Submission]] = {}

    # ---------- Итераторы и генераторы ----------

    def __iter__(self) -> StudentIterator:
        return StudentIterator(self)

    def iter_students_sorted(self, key: str = "full_name") -> Iterator[Student]:
        keyfunc = {
            "full_name": lambda s: s.full_name.lower(),
            "group_id": lambda s: s.group_id.lower(),
            "student_id": lambda s: s.student_id.lower(),
        }.get(key, lambda s: s.full_name.lower())
        for student in sorted(self.student_list.values(), key=keyfunc):
            yield student

    def iter_labs(self) -> Iterator[Lab]:
        for lab in self.lab_list.values():
            yield lab

    def iter_missing_labs(self, student_id: str) -> Iterator[Lab]:
        completed = self.completed_lab_ids(student_id)
        for lab in self.lab_list.values():
            if lab.lab_id not in completed:
                yield lab

    def iter_student_submissions(self, student_id: str) -> Iterator[Submission]:
        all_subs: list[Submission] = []
        for (sid, _lid), subs in self.submission_dict.items():
            if sid == student_id:
                all_subs.extend(subs)
        all_subs.sort(key=lambda s: s.submission_date)
        for sub in all_subs:
            yield sub

    # ---------- Поиск ----------

    def find_student(self, student_id: str) -> Student | None:
        return self.student_list.get(student_id)

    def find_lab(self, lab_id: str) -> Lab | None:
        return self.lab_list.get(lab_id)

    def find_submission(
        self, student_id: str, lab_id: str, index: int
    ) -> Submission | None:
        if index <= 0:
            return None
        key = (student_id, lab_id)
        subs = self.submission_dict.get(key)
        if subs is None or index > len(subs):
            return None
        return subs[index - 1]

    # ---------- Регистрация ----------

    def register_student(self, student_id: str, full_name: str, group_id: str) -> Student:
        student = Student(student_id, full_name, group_id)
        if student.student_id in self.student_list:
            raise EntityAlreadyExistsException(
                f"Студент с id {student.student_id} уже существует!"
            )
        self.student_list[student.student_id] = student
        return student

    def register_lab(
        self,
        lab_id: str,
        lab_name: str,
        max_result: int,
        deadline: str,
        tags: str = "",
        description: str = "",
    ) -> Lab:
        lab = Lab(lab_id, lab_name, max_result, deadline, tags, description)
        if lab.lab_id in self.lab_list:
            raise EntityAlreadyExistsException(
                f"Лабораторная работа с id {lab_id} уже существует!"
            )
        self.lab_list[lab_id] = lab
        return lab

    def register_submission(
        self, student_id: str, lab_id: str, result: float, comment: str = ""
    ) -> Submission:
        if self.find_student(student_id) is None:
            raise NotFoundError(f"Студент с id {student_id} не найден!")
        lab = self.find_lab(lab_id)
        if lab is None:
            raise NotFoundError(f"Лабораторная работа с id {lab_id} не найдена!")
        if result < 0 or result > lab.max_result:
            raise ValidationError(
                f"Результат должен быть в диапазоне [0, {lab.max_result}]!"
            )

        key = (student_id, lab_id)
        index = len(self.submission_dict.get(key, [])) + 1
        submission = Submission(student_id, lab_id, result, comment, index)
        self.submission_dict.setdefault(key, []).append(submission)
        return submission

    def accept_submission(
        self, student_id: str, lab_id: str, index: int, comment: str = ""
    ) -> Submission:
        sub = self.find_submission(student_id, lab_id, index)
        if sub is None:
            raise NotFoundError(
                f"Попытка №{index} у студента {student_id} для работы {lab_id} не найдена!"
            )
        sub.status = SubmitStatus.accepted
        if comment:
            sub.comment = comment
        return sub

    def reject_submission(
        self, student_id: str, lab_id: str, index: int, comment: str = ""
    ) -> Submission:
        sub = self.find_submission(student_id, lab_id, index)
        if sub is None:
            raise NotFoundError(
                f"Попытка №{index} у студента {student_id} для работы {lab_id} не найдена!"
            )
        sub.status = SubmitStatus.rejected
        if comment:
            sub.comment = comment
        return sub

    def change_active_of_student(self, student_id: str, active: bool) -> Student:
        student = self.find_student(student_id)
        if student is None:
            raise NotFoundError(f"Студент с id {student_id} не найден!")
        student.is_active = active
        return student

    # ---------- Запросы ----------

    def get_list_students(self, filter: str = "", sort: str = "full_name") -> list[Student]:
        result = list(self.student_list.values())
        if filter:
            f = filter.lower()
            result = [
                s for s in result
                if f in s.student_id.lower()
                or f in s.full_name.lower()
                or f in s.group_id.lower()
            ]
        keyfunc = {
            "full_name": lambda s: s.full_name.lower(),
            "group_id": lambda s: s.group_id.lower(),
            "student_id": lambda s: s.student_id.lower(),
        }.get(sort, lambda s: s.full_name.lower())
        return sorted(result, key=keyfunc)

    def get_list_labs(self, filter: str = "") -> list[Lab]:
        result = list(self.lab_list.values())
        if not filter:
            return result
        f = filter.lower()
        matched: list[Lab] = []
        for lab in result:
            if (
                f in lab.lab_id.lower()
                or f in lab.lab_name.lower()
                or f in lab.description.lower()
                or any(f in tag for tag in lab.tags)
            ):
                matched.append(lab)
        return matched

    def completed_lab_ids(self, student_id: str) -> set[str]:
        completed: set[str] = set()
        for (sid, lid), subs in self.submission_dict.items():
            if sid != student_id:
                continue
            if any(s.status == SubmitStatus.accepted for s in subs):
                completed.add(lid)
        return completed

    def get_student_best_result(self, student_id: str, lab_id: str) -> Submission | None:
        subs = self.submission_dict.get((student_id, lab_id), [])
        accepted = [s for s in subs if s.status == SubmitStatus.accepted]
        if not accepted:
            return None
        return max(accepted, key=lambda s: s.result)

    def get_student_submission_history(self, student_id: str) -> list[Submission]:
        return list(self.iter_student_submissions(student_id))

    # ---------- Отчёты (генераторы строк) ----------

    def student_report_lines(self, student_id: str) -> Iterator[str]:
        student = self.find_student(student_id)
        if student is None:
            yield f"Ошибка: студент с id {student_id} не найден!"
            return

        yield student.full_name
        total_labs = len(self.lab_list)
        completed = self.completed_lab_ids(student_id)
        yield f"Выполнено работ: {len(completed)}/{total_labs}"

        attempts = 0
        best_by_lab: dict[str, Submission] = {}
        for (sid, lid), subs in self.submission_dict.items():
            if sid != student_id:
                continue
            attempts += len(subs)
            best = self.get_student_best_result(student_id, lid)
            if best is not None:
                best_by_lab[lid] = best

        if best_by_lab:
            best_overall = max(
                best_by_lab.values(),
                key=lambda s: s.result / self.lab_list[s.lab_id].max_result,
            )
            lab = self.lab_list[best_overall.lab_id]
            yield f"Лучший результат: {best_overall.result:.2f}/{lab.max_result} ({lab.lab_id})"

            percentages = [
                s.result / self.lab_list[lid].max_result
                for lid, s in best_by_lab.items()
            ]
            avg = sum(percentages) / len(percentages)
            yield f"Средний результат: {avg * 100:.1f}%"
        else:
            yield "Лучший результат: —"
            yield "Средний результат: —"

        yield f"Количество попыток: {attempts}"

        yield "Прогресс по работам:"
        for lid, sub in sorted(best_by_lab.items()):
            lab = self.lab_list[lid]
            yield f"  {lid} {lab.lab_name} {sub.result}/{lab.max_result}"

        missing = [lid for lid in self.lab_list if lid not in completed]
        yield f"Несданные работы: {', '.join(missing) if missing else '—'}"

    def report_student(self, student_id: str) -> str:
        return "\n".join(self.student_report_lines(student_id))

    def report_student_as_list(self, student_id: str) -> list[str]:
        return list(self.student_report_lines(student_id))

    def report_group_lines(self) -> Iterator[str]:
        groups: dict[str, list[Student]] = {}
        for s in self.student_list.values():
            groups.setdefault(s.group_id, []).append(s)

        yield "Отчёт по группам:"
        for gid, students in sorted(groups.items()):
            total_pct = 0.0
            counted = 0
            for st in students:
                best_by_lab: dict[str, Submission] = {}
                for (sid, lid), subs in self.submission_dict.items():
                    if sid != st.student_id:
                        continue
                    accepted = [s for s in subs if s.status == SubmitStatus.accepted]
                    if accepted:
                        best_by_lab[lid] = max(accepted, key=lambda s: s.result)
                for lid, sub in best_by_lab.items():
                    total_pct += sub.result / self.lab_list[lid].max_result
                    counted += 1
            avg = (total_pct / counted * 100) if counted else 0.0
            yield f"  {gid}: студентов={len(students)}, средний результат={avg:.1f}%"

    def report_lab_lines(self, lab_id: str) -> Iterator[str]:
        lab = self.find_lab(lab_id)
        if lab is None:
            yield f"Ошибка: лабораторная работа с id {lab_id} не найдена!"
            return

        yield f"Отчёт по лабораторной работе {lab.lab_id} — {lab.lab_name}"
        yield f"Максимальный результат: {lab.max_result}"
        yield f"Дедлайн: {lab.deadline.isoformat()}"

        attempts = 0
        accepted_students: set[str] = set()
        for (sid, lid), subs in self.submission_dict.items():
            if lid != lab_id:
                continue
            attempts += len(subs)
            for sub in subs:
                if sub.status == SubmitStatus.accepted:
                    accepted_students.add(sid)

        yield f"Всего попыток: {attempts}"
        yield f"Приняли: {len(accepted_students)}/{len(self.student_list)}"

    def report_missing_lines(self) -> Iterator[str]:
        yield "Студенты с несданными работами:"
        any_missing = False
        for student in self.student_list.values():
            missing = [lab.lab_id for lab in self.iter_missing_labs(student.student_id)]
            if missing:
                any_missing = True
                yield f"  {student.student_id} {student.full_name}: {', '.join(missing)}"
        if not any_missing:
            yield "  (все работы сданы)"

    def top_students(self, n: int = 5) -> list[tuple[Student, float]]:
        scores: list[tuple[Student, float]] = []
        for student in self.student_list.values():
            best_by_lab: dict[str, Submission] = {}
            for (sid, lid), subs in self.submission_dict.items():
                if sid != student.student_id:
                    continue
                accepted = [s for s in subs if s.status == SubmitStatus.accepted]
                if accepted:
                    best_by_lab[lid] = max(accepted, key=lambda s: s.result)
            if not best_by_lab:
                scores.append((student, 0.0))
                continue
            total = sum(
                sub.result / self.lab_list[lid].max_result
                for lid, sub in best_by_lab.items()
            )
            scores.append((student, total / len(best_by_lab)))
        scores.sort(key=lambda x: -x[1])
        return scores[:n]

    # ---------- Сериализация ----------

    def to_dict(self) -> dict:
        return {
            "students": [s.to_dict() for s in self.student_list.values()],
            "labs": [lab.to_dict() for lab in self.lab_list.values()],
            "submissions": [
                s.to_dict()
                for subs in self.submission_dict.values()
                for s in subs
            ],
        }

    def load_from_dict(self, data: dict) -> None:
        self.student_list.clear()
        self.lab_list.clear()
        self.submission_dict.clear()

        for sd in data.get("students", []):
            try:
                s = Student.from_dict(sd)
                self.student_list[s.student_id] = s
            except (ValidationError, KeyError):
                continue

        for ld in data.get("labs", []):
            try:
                lab = Lab.from_dict(ld)
                self.lab_list[lab.lab_id] = lab
            except (ValidationError, KeyError):
                continue

        for subd in data.get("submissions", []):
            try:
                sub = Submission.from_dict(subd)
                self.submission_dict.setdefault(
                    (sub.student_id, sub.lab_id), []
                ).append(sub)
            except (ValidationError, KeyError):
                continue

        for subs in self.submission_dict.values():
            subs.sort(key=lambda s: s.submission_index)