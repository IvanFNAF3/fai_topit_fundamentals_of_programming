"""Лабораторная работа №4, задание 4. Модель системы сдачи лабораторных работ."""

from dataclasses import dataclass


@dataclass
class Submission:
    """Работа, сданная студентом. Сравнивается по содержимому (dataclass eq)."""

    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        if not self.student_id or not self.student_id.strip():
            raise ValueError("student_id не может быть пустым")
        if not self.laboratory_id or not self.laboratory_id.strip():
            raise ValueError("laboratory_id не может быть пустым")
        if self.attempt <= 0:
            raise ValueError("attempt должен быть положительным")
        if not 0 <= self.score <= 100:
            raise ValueError("score должен быть в диапазоне [0, 100]")


class Student:
    """Студент и его приватный список сданных работ."""

    def __init__(self, student_id: str, full_name: str) -> None:
        if not self.is_valid_id(student_id):
            raise ValueError(f"Некорректный идентификатор: {student_id!r}")
        if not full_name or not full_name.strip():
            raise ValueError("full_name не может быть пустым")
        self._id = student_id
        self._full_name = full_name.strip()
        self._submissions: list[Submission] = []

    @staticmethod
    def is_valid_id(student_id: str) -> bool:
        """Идентификатор: непустой ASCII, только буквы/цифры/'-'/'_'."""
        if not student_id or not student_id.isascii():
            return False
        cleaned = student_id.replace("_", "").replace("-", "")
        return cleaned.isalnum()

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> "Student":
        """Альтернативный конструктор: нормализует ФИО из свободной строки."""
        parts = full_name.split()
        if len(parts) < 2:
            raise ValueError("full_name должен содержать минимум имя и фамилию")
        normalized = " ".join(p.capitalize() for p in parts)
        return cls(student_id, normalized)

    @property
    def student_id(self) -> str:
        return self._id

    @property
    def full_name(self) -> str:
        return self._full_name

    @property
    def submissions(self) -> tuple[Submission, ...]:
        """Неизменяемое представление внутреннего списка."""
        return tuple(self._submissions)

    def add_submission(self, submission: Submission) -> None:
        if submission.student_id != self._id:
            raise ValueError("Работа принадлежит другому студенту")
        self._submissions.append(submission)

    @property
    def average_score(self) -> float:
        if not self._submissions:
            return 0.0
        return sum(s.score for s in self._submissions) / len(self._submissions)

    def best_score(self, laboratory_id: str) -> float | None:
        scores = [s.score for s in self._submissions if s.laboratory_id == laboratory_id]
        return max(scores) if scores else None

    def sorted_submissions(self) -> list[Submission]:
        """Новая отсортированная коллекция; внутренний порядок не меняется."""
        return sorted(self._submissions, key=lambda s: (s.attempt, s.score))

    def __len__(self) -> int:
        return len(self._submissions)

    def __iter__(self):
        return iter(self._submissions)

    def __str__(self) -> str:
        return (f"Student {self._id} ({self._full_name}): "
                f"попыток {len(self._submissions)}, "
                f"средний балл {self.average_score:.2f}")

    def __repr__(self) -> str:
        return (f"Student(student_id={self._id!r}, "
                f"full_name={self._full_name!r}, "
                f"submissions={len(self._submissions)})")


class Course:
    """Курс: хранит студентов по идентификатору и принимает работы."""

    def __init__(self, name: str = "Курс") -> None:
        self.name = name
        self._students: dict[str, Student] = {}

    def add_student(self, student: Student) -> None:
        if student.student_id in self._students:
            raise ValueError(f"Студент {student.student_id!r} уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        return self._students[student_id]

    def submit(self, submission: Submission) -> None:
        try:
            student = self._students[submission.student_id]
        except KeyError:
            raise KeyError(f"Студент {submission.student_id!r} не зарегистрирован") from None
        student.add_submission(submission)

    def top_students(self, limit: int = 3) -> list[Student]:
        return sorted(
            self._students.values(),
            key=lambda s: (-s.average_score, s.student_id),
        )[:limit]

    def __contains__(self, student_id: str) -> bool:
        return student_id in self._students

    def __len__(self) -> int:
        return len(self._students)

    def __iter__(self):
        return iter(self._students.values())

    def __repr__(self) -> str:
        return f"Course(name={self.name!r}, students={len(self._students)})"


if __name__ == "__main__":
    print("=== 1. Инварианты Submission ===")
    for bad in (
        dict(student_id="", laboratory_id="L1", attempt=1, score=50),
        dict(student_id="S1", laboratory_id="", attempt=1, score=50),
        dict(student_id="S1", laboratory_id="L1", attempt=0, score=50),
        dict(student_id="S1", laboratory_id="L1", attempt=1, score=120),
    ):
        try:
            Submission(**bad)
        except ValueError as exc:
            print("отклонено:", exc)

    print("\n=== 2. Студент и работы ===")
    alice = Student.from_full_name("S001", "иван петров")
    bob = Student("S002", "Мария Смирнова")
    print(str(alice), "|", repr(alice))

    s1 = Submission("S001", "L1", 1, 70.0, "первая попытка")
    s2 = Submission("S001", "L1", 2, 90.0, "улучшено")
    s3 = Submission("S001", "L2", 1, 85.0)
    for s in (s1, s2, s3):
        alice.add_submission(s)

    print("попыток:", len(alice))                    # 3
    print("средний балл:", round(alice.average_score, 2))  # 81.67
    print("лучший по L1:", alice.best_score("L1"))   # 90.0
    print("лучший по L9:", alice.best_score("L9"))   # None
    print("submissions — кортеж:", type(alice.submissions).__name__)
    print("порядок в объекте:", [s.attempt for s in alice])
    print("отсортировано:", [(s.attempt, s.score) for s in alice.sorted_submissions()])
    print("порядок после сортировки не изменён:", [s.attempt for s in alice])

    try:
        alice.add_submission(Submission("S002", "L1", 1, 60))
    except ValueError as exc:
        print("чужая работа отклонена:", exc)

    print("\n=== 3. Сравнение Submission по содержимому ===")
    twin = Submission("S001", "L1", 1, 70.0, "первая попытка")
    print("s1 == twin:", s1 == twin)  # True
    print("s1 is twin:", s1 is twin)  # False

    print("\n=== 4. Курс и встроенные функции ===")
    course = Course("Python")
    course.add_student(alice)
    course.add_student(bob)
    course.submit(s1)
    course.submit(s2)
    course.submit(s3)
    course.submit(Submission("S002", "L1", 1, 95.0))
    course.submit(Submission("S002", "L2", 1, 88.0))

    print("len(course):", len(course))            # 2
    print("'S001' in course:", "S001" in course)  # True
    print("'S999' in course:", "S999" in course)  # False
    print("обход for student in course:")
    for student in course:
        print("  ", student)
    print("top_students():")
    for student in course.top_students():
        print("  ", student.student_id, round(student.average_score, 2))

    try:
        course.submit(Submission("S999", "L1", 1, 50))
    except KeyError as exc:
        print("незарегистрированный студент:", exc)