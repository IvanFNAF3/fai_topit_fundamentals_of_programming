"""Лабораторная работа №4, задание 1. Протокол итерации."""


def consume(iterable) -> list:
    """Собирает элементы iterable, вручную используя iter() и next()."""
    result = []
    iterator = iter(iterable)
    while True:
        try:
            result.append(next(iterator))
        except StopIteration:
            break
    return result


def my_enumerate(iterable, start: int = 0):
    """Упрощённый аналог enumerate(), без использования встроенного enumerate()."""
    iterator = iter(iterable)
    index = start
    while True:
        try:
            value = next(iterator)
        except StopIteration:
            return
        yield index, value
        index += 1


def my_zip(first, second):
    """Упрощённый аналог zip(); завершается по самому короткому источнику."""
    it1 = iter(first)
    it2 = iter(second)
    while True:
        try:
            v1 = next(it1)
            v2 = next(it2)
        except StopIteration:
            return
        yield v1, v2


if __name__ == "__main__":
    print("=== 1. Базовый эксперимент ===")
    values = [10, 20, 30]
    iterator = iter(values)

    print("iterator is values     ->", iterator is values)        # False
    print("iter(iterator) is it    ->", iter(iterator) is iterator)  # True
    print("next ->", next(iterator))  # 10
    print("next ->", next(iterator))  # 20
    print("next ->", next(iterator))  # 30
    # print("next ->", next(iterator))  # StopIteration: строка намеренно закомментирована

    print("\n=== 2. consume() на разных типах ===")
    print("list:   ", consume([1, 2, 3]))             # [1, 2, 3]
    print("tuple:  ", consume((1, 2, 3)))             # [1, 2, 3]
    print("str:    ", consume("abc"))                 # ['a', 'b', 'c']
    print("range:  ", consume(range(3)))              # [0, 1, 2]

    print("\n=== 3. Частично использованный итератор ===")
    it = iter([1, 2, 3, 4])
    next(it)
    next(it)
    print("consume(it)  ->", consume(it))   # [3, 4]
    print("consume(it)  ->", consume(it))   # [] — итератор уже исчерпан

    print("\n=== 4. Повторный обход списка vs его итератора ===")
    print("consume(values) ->", consume(values))  # [10, 20, 30] — список итерируем повторно
    it2 = iter(values)
    print("consume(it2)    ->", consume(it2))     # [10, 20, 30]
    print("consume(it2)    ->", consume(it2))     # [] — итератор одноразовый

    print("\n=== 5. my_enumerate ===")
    print(list(my_enumerate(["a", "b", "c"])))            # [(0,'a'), (1,'b'), (2,'c')]
    print(list(my_enumerate("xyz", start=1)))             # [(1,'x'), (2,'y'), (3,'z')]
    print(list(my_enumerate(x * x for x in range(3))))    # [(0,0), (1,1), (2,4)]

    print("\n=== 6. my_zip ===")
    print(list(my_zip([1, 2, 3], "ab")))                  # [(1,'a'), (2,'b')]
    print(list(my_zip("abc", (10, 20, 30, 40))))          # [('a',10), ('b',20), ('c',30)]
    print(list(my_zip((i for i in range(5)), "abcde")))   # [(0,'a'), ..., (4,'e')]

    print("\n=== 7. my_enumerate / my_zip с StepRange (из task_2) ===")
    from task_2 import StepRange
    print(list(my_enumerate(StepRange(2, 11, 3))))        # [(0,2), (1,5), (2,8)]
    print(list(my_zip(StepRange(0, 5, 1), "abcdef")))     # [(0,'a'), (1,'b'), (2,'c'), (3,'d')]