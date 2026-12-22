# Отчёт по лабораторной работе №5 — CourseTracker

## 1. Диаграмма классов
```mermaid
classDiagram
    class Student {
        +student_id: str
        +full_name: str
        +group_id: str
        +register_time: date
        +is_active: bool

        +to_dict()
        +from_dict(d)
    }

    class Lab {
        +lab_id: str
        +lab_name: str
        +description: str
        +max_result: int
        +deadline: date
        +tags: set[str]

        +to_dict()
        +from_dict(d)
    }

    class Submission {
        +student_id: str
        +lab_id: str
        +submission_index: int
        +result: float
        +submission_date: dt
        +comment: str
        +status: SubmitStatus
    }

    class Course {
        +student_list: dict[id, Student]
        +lab_list: dict[id, Lab]
        +submission_dict: dict[(sid,lid), list[Sub]]

        +iter() -> StudentIterator
        +iter_* (генераторы)
        +register_* / accept / reject
        +report_* (генераторы строк)
        +top_students(n)
        +to_dict() / load_from_dict()
    }

    class StudentIterator {
        iter/next
    }

    class CourseService {
        +_snapshot_state
        +_restore_state
        +_restore_state
        +_manual_snapshot
    }

    class CLI {
        @transactional methods
        dispatch / handlers
    }

    StudentIterator --> Course
    CourseService --> Course
    CLI --> CourseService
    Course --> Student
    Course --> Lab
    Course --> Submission
```

## 2. Диаграмма зависимтости модулей
```mermaid
graph LR
    main --> cli
    cli --> services
    services --> models
    models --> exceptions
    main --> constants
    main --> storage
    main --> memory
    storage --> exceptions
    memory --> models
    main --> decorators
    services --> storage
    cli --> memory
```

Циклов нет: `models` не зависит ни от `services`, ни от `cli`.

## 3. Обоснование выбора коллекций

| Коллекция | Где | Почему |
|---|---|---|
| `dict[str, Student]` | `Course.student_list` | Уникальный ключ `student_id`, O(1) поиск/вставка/удаление. Проверка дубликата — за O(1). |
| `dict[str, Lab]` | `Course.lab_list` | То же для `lab_id`. |
| `dict[(sid,lid), list[Submission]]` | `Course.submission_dict` | Быстрый доступ ко всем попыткам конкретного студента по работе — O(1), внутри — список сохраняет хронологический порядок (append). |
| `list[Submission]` | значение в `submission_dict` | Упорядоченность, индексация по номеру попытки (`index - 1`). |
| `set[str]` | `Lab.tags` | Уникальность тегов, O(1) проверка вхождения, O(1) добавление. |
| `set[str]` | `completed_lab_ids` | Быстрый `in` при построении `iter_missing_labs`. |

Сравнение: `list` для студентов дал бы O(n) поиск по id, а `dict` — O(1). `set` для тегов позволяет за O(1) проверить пересечение при поиске по тегу.

## 4. Псевдокод и сложность двух алгоритмов

### 4.1. Отчёт по студенту (`student_report_lines`)
```
ВХОД: student_id

student ← student_list[id] O(1)
attempts ← 0; best_by_lab ← {} O(1)
ДЛЯ КАЖДОГО (sid, lid), subs В submission_dict: O(S)
ЕСЛИ sid == student_id:
attempts += len(subs)
accepted ← [s ДЛЯ s В subs ЕСЛИ s.status == accepted]
ЕСЛИ accepted: best_by_lab[lid] ← max(accepted, key=result)
ЕСЛИ best_by_lab непусто: O(L)
best_overall ← max(best_by_lab.values(), key=result/max_result)
percentages ← [s.result/lab.max_result ДЛЯ ...]
avg ← sum(percentages) / len(percentages)
ДЛЯ КАЖДОГО lid В lab_list: O(L)
если lid not in completed_lab_ids: missing.append(lid)
```

**Сложность:** O(S + L), где S — общее число попыток, L — число лабораторных работ. Худший случай — O(S + L), но обычно S ограничено студентом/лабом. Генератор выдаёт строки по одной, не храня весь отчёт в памяти.

### 4.2. Рейтинг `top_students(n)`
```
ВХОД: n

scores ← [] O(1)
ДЛЯ КАЖДОГО student В student_list: O(ST * S)
best_by_lab ← {}
ДЛЯ КАЖДОГО (sid,lid), subs В submission_dict:
если sid == student.student_id:
accepted ← [s | s.status == accepted]
если accepted: best_by_lab[lid] ← max(accepted, key=result)
если best_by_lab пусто: score ← 0
иначе: score ← среднее(result/max_result)
scores.append((student, score))
scores.sort(key=lambda x: -x[1]) O(ST log ST)
ВЕРНУТЬ scores[:n] O(n)
```

**Сложность:** O(ST · S + ST log ST), где ST — число студентов. Для малых курсов приемлемо; при больших можно предвычислить `best_by_lab` один раз на студента.

## 5. Схема ссылок текущего состояния и снимка

```
ТЕКУЩЕЕ СОСТОЯНИЕ (CourseService.course)
course.student_list --> { "s001": Student{...}, ... }
course.lab_list --> { "lab_01": Lab{...}, ... }
course.submission_dict --> { ("s001","lab_01"): [Sub, Sub, ...] }

СНИМОК (undo / manual)
_snapshot_state() = copy.deepcopy(course.to_dict())
--> независимый словарь-«слепок» (только примитивы + списки)
_restore_state(snapshot) = course.load_from_dict(snapshot)
--> полностью пересоздаёт student_list / lab_list / submission_dict

Независимость: deepcopy разрывает все ссылки на исходные объекты.
После undo/restore старые объекты становятся мусором (сборщик освобождает).
```

## 6. Сравнение памяти: список vs генератор

Команда `memory profile`:

| | current | peak |
|---|---|---|
| `report_student_as_list` | O(k) | O(k) |
| `student_report_lines` (генератор) | O(1) | O(1) |

Генератор создаёт строки по одной, итерируясь по словарям курса; список же аккумулирует все строки до `join`. Для отчёта из 100 строк разница — сотни байт; для больших отчётов выигрыш генератора растёт линейно. Генератор предпочтителен, когда потребителю не нужна вся коллекция сразу (например, постраничная печать).

## 7. Иерархия исключений

```
CourseTrackerError (базовое)
├── ValidationError — нарушение инвариантов (пустое id, плохая дата, дубль тегов, результат вне диапазона)
├── NotFoundError — искомый объект отсутствует
├── EntityAlreadyExistsException — попытка регистрации с занятым id
├── StorageError — ошибки файлового I/O, невалидный JSON
└── SnapshotError — ошибки работы со снимками (зарезервировано)
```

CLI ловит `CourseTrackerError` и выводит человекочитаемое сообщение, не аварийно завершаясь.

## 8. Атомарное сохранение и транзакции

### Атомарное сохранение (`storage.atomic_write_text`)

1. Создаётся временный файл в той же директории (`tempfile.mkstemp`).
2. В него пишется контент, вызывается `f.flush()` и `os.fsync(f.fileno())` — данные гарантированно на диске.
3. `os.replace(tmp, target)` — атомарная замена в POSIX и Windows.
4. При любой ошибке временный файл удаляется.

Так достигается: читатель никогда не увидит «полу-записанный» файл, а падение процесса не портит предыдущую версию.

### Транзакции (`@transactional`)
```
wrapper(self, *args):
is_outer ← (self._tx_depth == 0)
snapshot ← deepcopy(state) если is_outer
self._tx_depth += 1
ПОПЫТКА:
result ← method(self, *args)
ИСКЛЮЧЕНИЕ:
self._tx_depth -= 1
ЕСЛИ is_outer: restore(snapshot)
raise
self._tx_depth -= 1
ЕСЛИ is_outer: _undo_stack.append(snapshot)
return result
```


- **Откат при ошибке:** если мутирующий метод бросил исключение, состояние возвращается к снимку.
- **Undo:** каждый успешный мутирующий метод кладёт снимок в `_undo_stack`; `undo()` снимает верхний и восстанавливает.
- **Вложенность:** счётчик `_tx_depth` гарантирует, что только внешняя транзакция создаёт снимок и пушит в стек — иначе импорт с 100 строками наводнил бы стек.

## 9. Таблица тестовых сценариев

| # | Файл | Тест | Что проверяет |
|---|---|---|---|
| 1 | test_models | `test_student_is_created` | создание Student, атрибуты, is_active |
| 2 | test_models | `test_student_reject_with_empty_id` | `ValidationError` на пустой id |
| 3 | test_models | `test_student_reject_with_empty_name` | пустое имя |
| 4 | test_models | `test_student_reject_id_with_space` | пробел в id |
| 5 | test_models | `test_student_same_id` | `EntityAlreadyExistsException` |
| 6 | test_models | `test_lab_is_created` | создание Lab, теги, дата |
| 7 | test_models | `test_lab_rejects_nonpositive_result` | `max_result <= 0` |
| 8 | test_models | `test_lab_rejects_duplicate_tags` | дубли тегов |
| 9 | test_models | `test_lab_rejects_bad_date` | невалидная дата |
| 10 | test_models | `test_submission_rejects_negative_result` | отрицательный результат |
| 11 | test_models | `test_submission_created` | индекс попытки по умолчанию |
| 12 | test_models | `test_submission_index_positive` | индекс > 0 |
| 13 | test_models | `test_course_submission_range_checked` | результат вне [0,max] |
| 14 | test_models | `test_custom_iterator_repeatable` | повторный обход через `__iter__` |
| 15 | test_services | `test_multiple_attempts_and_best_result` | лучший результат среди принятых |
| 16 | test_services | `test_average_result_calculation` | средний % в отчёте |
| 17 | test_services | `test_missing_labs_list` | генератор несданных работ |
| 18 | test_services | `test_undo_restores_state` | undo откатывает мутацию |
| 19 | test_services | `test_transaction_rollback_on_error` | откат при ошибке |
| 20 | test_services | `test_snapshot_restore` | ручной снимок восстанавливается |
| 21 | test_services | `test_snapshot_independent_from_current_state` | снимок не зависит от текущих изменений |
| 22 | test_services | `test_top_students` | порядок рейтинга |
| 23 | test_services | `test_submission_rejects_out_of_range` | диапазон результата в сервисе |
| 24 | test_services | `test_submission_unknown_student` | `NotFoundError` |
| 25 | test_services | `test_report_student_generator_is_repeatable` | повторный проход генератора |
| 26 | test_services | `test_import_students_continues_on_error` | импорт не останавливается на плохой строке |

## 10. Два найденных и исправленных дефекта

### Дефект 1. `find_submission` в исходном коде: отрицательный/нулевой индекс

**Как было:**
```python
if len(self.submission_dict[submission_id]) < index:
    return None
return self.submission_dict[submission_id][index - 1]
```

Проблема: при index <= 0 проверка len < index даёт False (т.к. len >= 0), после чего выполняется subs[index - 1]:

- index = 0 -> subs[-1] — вернётся последняя попытка вместо ошибки;
- index = -5 -> subs[-6] — IndexError или неверный элемент.

### Исправление:
```py
if index <= 0:
    return None
subs = self.submission_dict.get(key)
if subs is None or index > len(subs):
    return None
return subs[index - 1]
```

Как проявлялось бы: submission accept s001 lab_01 0 мог бы принять последнюю попытку, что противоречит контракту.

### Дефект 2. get_lab_list в исходном коде: pop во время итерации

Как было:

```py
for index, lab in enumerate(result):
    if lab.lab_id.lower().count(filter.lower()) > 0:
        continue
    ...
    result.pop(index)
```

Проблема: удаление элемента из списка во время for по этому же списку — классический баг: индексы смещаются, часть элементов не проверяется, а часть — пропускается. Результат поиска не соответствует ожидаемому.

Исправление — собираем отфильтрованный список заново:

```py
matched: list[Lab] = []
for lab in result:
    if (f in lab.lab_id.lower() or f in lab.lab_name.lower()
            or f in lab.description.lower()
            or any(f in tag for tag in lab.tags)):
        matched.append(lab)
return matched
```

Как проявлялось бы: при lab search python из 3 работ могла «потеряться» одна из-за смещения индексов.

## 11. Вывод о применении тем курса:

| Раздел курса | Где применен |
| --- | --- |
| Типы данных | date, datetime, set[str], dict, tuple-ключи, enum.Enum. |
| Ссылочная модель и копирование | copy.deepcopy в _snapshot_state для независимых снимков; to_dict/load_from_dict разрывают ссылки. |
| Алгоритмы и сложность | O(1) поиск через dict, O(n log n) сортировка в top_students, генераторы для потокового вывода. |
| Функции и декораторы | @log_command, @timed, @transactional (functools.wraps, *args/**kwargs). |
| Итераторы и генераторы | StudentIterator (__iter__/__next__), Course.__iter__, генераторы iter_students_sorted, iter_missing_labs, student_report_lines. |
| ООП | Student, Lab, Submission, Course, CourseService, CLI, StudentIterator, композиция сервиса над моделью. |
| Тестирование | pytest, pytest.raises, assert, pytest.approx (не понадобился, но доступен). |
| Анализ памяти | sys.getsizeof, tracemalloc.start/get_traced_memory/reset_peak, сравнение list vs generator. |