"""Лабораторная работа №4, задание 3. Генераторы и ленивый конвейер."""

from collections import deque
import tracemalloc


def read_measurements(lines):
    """Преобразует непустые строки в вещественные числа."""
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        yield float(stripped)


def filter_range(values, minimum: float, maximum: float):
    """Пропускает только значения из закрытого диапазона [minimum, maximum]."""
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values, window_size: int):
    """Выдаёт скользящее среднее для заданного размера окна."""
    if window_size <= 0:
        raise ValueError("window_size должен быть положительным")
    window: deque[float] = deque(maxlen=window_size)
    for value in values:
        window.append(value)
        if len(window) == window_size:
            yield sum(window) / window_size


def take(n: int, iterable):
    """Лениво выдаёт первые n элементов iterable."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    iterator = iter(iterable)
    for _ in range(n):
        try:
            yield next(iterator)
        except StopIteration:
            return


def drop(n: int, iterable):
    """Пропускает первые n элементов и лениво выдаёт остальные."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    iterator = iter(iterable)
    for _ in range(n):
        try:
            next(iterator)
        except StopIteration:
            return
    yield from iterator


def batch(iterable, size: int):
    """Группирует элементы в списки длиной не более size."""
    if size <= 0:
        raise ValueError("size должен быть положительным")
    iterator = iter(iterable)
    while True:
        chunk = []
        try:
            for _ in range(size):
                chunk.append(next(iterator))
        except StopIteration:
            if chunk:
                yield chunk
            return
        yield chunk


def build_pipeline(lines):
    """Собирает конвейер: строки -> числа -> фильтр [10, 20] -> среднее по 2."""
    numbers = read_measurements(lines)
    filtered = filter_range(numbers, 10.0, 20.0)
    return moving_average(filtered, 2)


def eager_pipeline(lines) -> list[float]:
    """«Жадный» вариант того же конвейера — для сравнения памяти."""
    numbers = [float(line) for line in lines if line.strip()]
    filtered = [v for v in numbers if 10.0 <= v <= 20.0]
    result = []
    window = []
    for value in filtered:
        window.append(value)
        if len(window) > 2:
            window.pop(0)
        if len(window) == 2:
            result.append(sum(window) / 2)
    return result


if __name__ == "__main__":
    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]

    print("=== 1. Ленивый конвейер ===")
    pipeline = build_pipeline(raw_lines)
    first = next(pipeline)
    second = next(pipeline)
    print("первые два значения:", first, second)      # 11.25 12.0
    rest = list(pipeline)
    print("остаток:", rest)                          # [12.25]

    try:
        next(pipeline)
    except StopIteration:
        print("исчерпанный генератор: StopIteration")
    print("повторный обход исчерпанного:", list(pipeline))  # []

    print("новый конвейер:", list(build_pipeline(raw_lines)))  # [11.25, 12.0, 12.25]

    print("\n=== 2. take / drop / batch ===")
    print("take(2):", list(take(2, build_pipeline(raw_lines))))
    print("drop(1):", list(drop(1, build_pipeline(raw_lines))))
    print("batch(2):", list(batch(build_pipeline(raw_lines), 2)))

    print("\n=== 3. Включения и генераторное выражение ===")
    squares_of_evens = [x * x for x in range(1, 21) if x % 2 == 0]
    lengths = {len(s) for s in ["", "a", "bb", "ccc", ""] if s}
    squares_dict = {n: n * n for n in range(1, 11)}
    total = sum(x * x for x in range(1_000_000))

    print("квадраты чётных 1..20:", squares_of_evens)
    print("длины непустых строк:", lengths)
    print("словарь квадратов:", squares_dict)
    print("сумма квадратов 1..10^6:", total)

    print("\n=== 4. tracemalloc: ленивый vs жадный ===")
    big = [str((i % 30) + 1) for i in range(100_000)]

    tracemalloc.start()
    lazy_count = sum(1 for _ in build_pipeline(big))
    _, lazy_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    eager_result = eager_pipeline(big)
    _, eager_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"ленивый конвейер: элементов={lazy_count}, пик={lazy_peak / 1024:.1f} КиБ")
    print(f"жадный конвейер:  элементов={len(eager_result)}, пик={eager_peak / 1024:.1f} КиБ")