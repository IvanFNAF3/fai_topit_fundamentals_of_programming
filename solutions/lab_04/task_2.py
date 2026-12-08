"""Лабораторная работа №4, задание 2. Собственный итератор StepRange."""

from __future__ import annotations

import time


class StepRangeIterator:
    """Итератор по последовательности StepRange."""

    def __init__(self, step_range: "StepRange") -> None:
        self._range = step_range
        self._current = step_range.start

    @property
    def current(self) -> int:
        """Текущее значение, которое будет выдано следующим."""
        return self._current

    def __iter__(self) -> "StepRangeIterator":
        return self

    def __next__(self) -> int:
        r = self._range
        if r.step > 0:
            if self._current >= r.stop:
                raise StopIteration
        else:
            if self._current <= r.stop:
                raise StopIteration
        value = self._current
        self._current += r.step
        return value

    def __repr__(self) -> str:
        return f"StepRangeIterator(current={self._current!r})"


class StepRange:
    """Последовательность целых чисел с произвольным ненулевым шагом.

    Не хранит список значений: память O(1) независимо от длины.
    """

    def __init__(self, start: int, stop: int, step: int = 1) -> None:
        if step == 0:
            raise ValueError("step не может быть равен нулю")
        self._start = start
        self._stop = stop
        self._step = step

    @property
    def start(self) -> int:
        return self._start

    @property
    def stop(self) -> int:
        return self._stop

    @property
    def step(self) -> int:
        return self._step

    def __iter__(self) -> StepRangeIterator:
        """Каждый вызов создаёт независимый итератор."""
        return StepRangeIterator(self)

    def __len__(self) -> int:
        """Количество элементов, вычисляемое арифметически."""
        if self._step > 0:
            if self._start >= self._stop:
                return 0
            return (self._stop - self._start + self._step - 1) // self._step
        if self._start <= self._stop:
            return 0
        return (self._start - self._stop + (-self._step) - 1) // (-self._step)

    def __contains__(self, value) -> bool:
        """Проверка принадлежности арифметикой, без перебора."""
        try:
            if self._step > 0:
                if not (self._start <= value < self._stop):
                    return False
            else:
                if not (self._stop < value <= self._start):
                    return False
            return (value - self._start) % self._step == 0
        except TypeError:
            return False

    def __repr__(self) -> str:
        return f"StepRange({self._start!r}, {self._stop!r}, {self._step!r})"


def linear_contains(step_range: StepRange, value) -> tuple[bool, int]:
    """Последовательный перебор — для сравнения с __contains__()."""
    operations = 0
    for x in step_range:
        operations += 1
        if x == value:
            return True, operations
    return False, operations


if __name__ == "__main__":
    print("=== 1. Базовые случаи ===")
    print(list(StepRange(2, 11, 3)))   # [2, 5, 8]
    print(list(StepRange(0, 5, 1)))    # [0, 1, 2, 3, 4]
    print(list(StepRange(5, 0, -1)))   # [5, 4, 3, 2, 1]
    print(list(StepRange(0, 0, 1)))    # []
    print(list(StepRange(0, 5, -1)))   # []
    print(repr(StepRange(2, 11, 3)))   # StepRange(2, 11, 3)

    try:
        StepRange(0, 5, 0)
    except ValueError as exc:
        print("Ошибка нулевого шага:", exc)

    print("\n=== 2. Два независимых итератора ===")
    numbers = StepRange(2, 11, 3)
    it1 = iter(numbers)
    it2 = iter(numbers)
    for step in range(1, 5):
        try:
            v1 = next(it1)
        except StopIteration:
            v1 = "StopIteration"
        try:
            v2 = next(it2)
        except StopIteration:
            v2 = "StopIteration"
        print(f"шаг {step}: it1 -> {v1:<14} (state={it1.current}), "
              f"it2 -> {v2:<14} (state={it2.current})")

    print("\n=== 3. __len__, __contains__, __repr__ ===")
    big = StepRange(0, 2_000_000, 2)
    print("len(StepRange(2, 11, 3))   ->", len(StepRange(2, 11, 3)))    # 3
    print("len(StepRange(5, 0, -2))   ->", len(StepRange(5, 0, -2)))    # 3 (5,3,1)
    print("8 in StepRange(2, 11, 3)   ->", 8 in StepRange(2, 11, 3))    # True
    print("7 in StepRange(2, 11, 3)   ->", 7 in StepRange(2, 11, 3))    # False
    print("0 in StepRange(5, 0, -1)   ->", 0 in StepRange(5, 0, -1))    # False
    print("'x' in StepRange(0, 5, 1)  ->", "x" in StepRange(0, 5, 1))   # False

    target = 1_999_998
    t0 = time.perf_counter()
    fast_result = target in big
    t1 = time.perf_counter()

    t2 = time.perf_counter()
    slow_result, ops = linear_contains(big, target)
    t3 = time.perf_counter()

    print(f"\n__contains__:    результат={fast_result}, время={(t1 - t0) * 1e6:.2f} мкс")
    print(f"перебор:         результат={slow_result}, время={(t3 - t2) * 1e3:.2f} мс, "
          f"операций={ops}")