"""Лабораторная работа №4, задание 5. Расширяемый журнал учебного курса."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime


class CourseEvent(ABC):
    """Абстрактное событие учебного курса."""

    def __init__(self, student_id: str) -> None:
        if not student_id or not student_id.strip():
            raise ValueError("student_id не может быть пустым")
        self._student_id = student_id
        self._created_at = datetime.now()

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Идентификатор студента, к которому относится событие."""

    @property
    def created_at(self) -> datetime:
        """Момент создания события."""
        return self._created_at

    @abstractmethod
    def describe(self) -> str:
        """Человекочитаемое описание события."""

    def __repr__(self) -> str:
        return (f"{type(self).__name__}(student_id={self._student_id!r}, "
                f"created_at={self._created_at!r})")


class SubmissionEvent(CourseEvent):
    """Сдача лабораторной работы."""

    def __init__(self, student_id: str, laboratory_id: str,
                 attempt: int, score: float) -> None:
        super().__init__(student_id)
        self.laboratory_id = laboratory_id
        self.attempt = attempt
        self.score = score

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        return (f"{self._student_id}: сдача {self.laboratory_id}, "
                f"попытка {self.attempt}, {self.score:.1f} баллов")


class AttendanceEvent(CourseEvent):
    """Посещение занятия."""

    def __init__(self, student_id: str, topic: str, present: bool = True) -> None:
        super().__init__(student_id)
        self.topic = topic
        self.present = present

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        status = "присутствовал(а)" if self.present else "отсутствовал(а)"
        return f"{self._student_id}: {status} на занятии «{self.topic}»"


class CommentEvent(CourseEvent):
    """Текстовая обратная связь."""

    def __init__(self, student_id: str, text: str) -> None:
        super().__init__(student_id)
        self.text = text

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        return f"{self._student_id}: комментарий «{self.text}»"


class DeadlineEvent(CourseEvent):
    """Дедлайн по лабораторной (расширение без изменения render_timeline)."""

    def __init__(self, student_id: str, laboratory_id: str, deadline: str) -> None:
        super().__init__(student_id)
        self.laboratory_id = laboratory_id
        self.deadline = deadline

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        return f"{self._student_id}: дедлайн {self.laboratory_id} — {self.deadline}"


class CourseJournal:
    """Журнал событий курса в порядке добавления."""

    def __init__(self, events=None) -> None:
        self._events: list[CourseEvent] = []
        if events:
            for event in events:
                self.add(event)

    def add(self, event: CourseEvent) -> None:
        if not isinstance(event, CourseEvent):
            raise TypeError("журнал принимает только CourseEvent")
        self._events.append(event)

    def __len__(self) -> int:
        return len(self._events)

    def __iter__(self):
        return iter(self._events)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return CourseJournal(self._events[index])
        return self._events[index]

    def __str__(self) -> str:
        return f"CourseJournal: {len(self._events)} событий"

    def __repr__(self) -> str:
        return f"CourseJournal({self._events!r})"

    def events_for_student(self, student_id: str):
        """Ленивый генератор событий одного студента."""
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type):
        """Ленивый генератор событий заданного типа (или его наследников)."""
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict:
        """Агрегированная статистика; внутренний список не раскрывается."""
        by_type: dict[str, int] = {}
        scores: list[float] = []
        for event in self._events:
            name = type(event).__name__
            by_type[name] = by_type.get(name, 0) + 1
            if isinstance(event, SubmissionEvent):
                scores.append(event.score)
        return {
            "total_events": len(self._events),
            "by_type": dict(by_type),
            "students": len({e.student_id for e in self._events}),
            "submissions": len(scores),
            "average_score": (sum(scores) / len(scores)) if scores else 0.0,
        }


def render_timeline(events) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события."""
    lines = []
    for event in events:
        lines.append(f"{event.created_at:%H:%M:%S}  {event.describe()}")
    return "\n".join(lines)


class ScoreView:
    """Ленивое представление результатов сдачи; поддерживает повторный обход."""

    def __init__(self, journal: CourseJournal) -> None:
        self._journal = journal

    def __iter__(self):
        for event in self._journal:
            if isinstance(event, SubmissionEvent):
                yield event.score

    def __len__(self) -> int:
        return sum(1 for _ in self)


class FilteredJournalView:
    """Ленивое представление журнала, отфильтрованное предикатом."""

    def __init__(self, journal: CourseJournal, predicate) -> None:
        self._journal = journal
        self._predicate = predicate

    def __iter__(self):
        for event in self._journal:
            if self._predicate(event):
                yield event

    def __len__(self) -> int:
        return sum(1 for _ in self)


def is_submission(event: CourseEvent) -> bool:
    """Именованный предикат для FilteredJournalView."""
    return isinstance(event, SubmissionEvent)


if __name__ == "__main__":
    print("=== 1. Журнал событий ===")
    journal = CourseJournal()
    events = [
        SubmissionEvent("S001", "L1", 1, 70.0),
        SubmissionEvent("S001", "L1", 2, 90.0),      # вторая попытка той же работы
        AttendanceEvent("S001", "Итераторы"),
        CommentEvent("S001", "Нужно больше практики"),
        SubmissionEvent("S002", "L1", 1, 85.0),
        AttendanceEvent("S002", "Итераторы", present=False),
        SubmissionEvent("S002", "L2", 1, 78.0),
        CommentEvent("S002", "Хороший прогресс"),
        SubmissionEvent("S003", "L1", 1, 95.0),
        AttendanceEvent("S003", "Генераторы"),
        SubmissionEvent("S003", "L2", 1, 88.0),
        CommentEvent("S003", "Отличная работа"),
    ]
    for event in events:
        journal.add(event)

    print("len(journal):", len(journal))
    print("str:", str(journal))

    print("\n=== 2. Доступ по индексу и срезу ===")
    print("journal[0]:", journal[0].describe())
    print("journal[2:5]:")
    for event in journal[2:5]:
        print("  ", event.describe())

    print("\n=== 3. Выборки ===")
    print("события S001:")
    for event in journal.events_for_student("S001"):
        print("  ", event.describe())
    print("события типа SubmissionEvent:")
    for event in journal.events_by_type(SubmissionEvent):
        print("  ", event.describe())

    print("\n=== 4. Временная шкала ===")
    print(render_timeline(journal))

    print("\n=== 5. Статистика ScoreView ===")
    scores = list(ScoreView(journal))
    print("баллы:", scores)
    print("количество:", len(ScoreView(journal)))
    print("средний:", round(sum(scores) / len(scores), 2))
    print("максимальный:", max(scores))

    print("\n=== 6. summary() ===")
    print(journal.summary())

    print("\n=== 7. Расширение без изменения render_timeline ===")
    journal.add(DeadlineEvent("S001", "L2", "2025-06-01"))
    print(render_timeline(journal).splitlines()[-1])

    print("\n=== 8. FilteredJournalView ===")
    only_scores = FilteredJournalView(journal, is_submission)
    print("именованный предикат, len:", len(only_scores))
    for event in only_scores:
        print("  ", event.describe())

    only_s002 = FilteredJournalView(journal, lambda e: e.student_id == "S002")
    print("\nlambda-предикат (S002), первый проход:")
    for event in only_s002:
        print("  ", event.describe())
    print("повторный обход, количество:", len(only_s002))