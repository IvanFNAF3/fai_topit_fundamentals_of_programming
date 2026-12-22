from __future__ import annotations
import shlex
from pathlib import Path
from typing import Callable

from course_tracker.services import CourseService
from course_tracker import storage
from course_tracker import memory as memmod
from course_tracker.decorators import log_command
from course_tracker.constants import (
    help_command,
    DEFAULT_STATE_FILE,
)
from course_tracker.exceptions import CourseTrackerError


class CLI:
    def __init__(self, service: CourseService) -> None:
        self.service = service

    # ---- основной цикл ----

    def run(self) -> None:
        print("CourseTracker 1.0")
        print("Введите help для просмотра команд.")
        while True:
            try:
                line = input("course-tracker> ")
            except EOFError:
                print()
                self._save_on_exit()
                print("Работа завершена.")
                break

            try:
                tokens = shlex.split(line)
            except ValueError as e:
                print(f"Ошибка разбора строки: {e}")
                continue

            if not tokens:
                continue

            if tokens[0] == "exit":
                self._save_on_exit()
                print("Работа завершена.")
                break

            try:
                self.dispatch(tokens)
            except CourseTrackerError as e:
                print(f"Ошибка: {e}")
            except Exception as e:
                print(f"Непредвиденная ошибка: {e}")

    def _save_on_exit(self) -> None:
        try:
            storage.save_state(self.service.course, DEFAULT_STATE_FILE)
            print("Данные сохранены.")
        except CourseTrackerError as e:
            print(f"Ошибка сохранения: {e}")

    @log_command
    def dispatch(self, tokens: list[str]) -> None:
        cmd = tokens[0]
        args = tokens[1:]
        handler = self._command_table().get(cmd)
        if handler is None:
            print(f"Команда {cmd} не найдена. Введите help для просмотра команд.")
            return
        handler(args)

    def _command_table(self) -> dict[str, Callable[[list[str]], None]]:
        return {
            "help": self._cmd_help,
            "student": self._cmd_student,
            "lab": self._cmd_lab,
            "submit": self._cmd_submit,
            "submission": self._cmd_submission,
            "history": self._cmd_history,
            "report": self._cmd_report,
            "top": self._cmd_top,
            "save": self._cmd_save,
            "import": self._cmd_import,
            "export": self._cmd_export,
            "snapshot": self._cmd_snapshot,
            "undo": self._cmd_undo,
            "memory": self._cmd_memory,
            "verify": self._cmd_verify,
        }

    # ---- обработчики команд ----

    def _cmd_help(self, args: list[str]) -> None:
        print(help_command)

    def _cmd_student(self, args: list[str]) -> None:
        if not args:
            print("Синтаксис: student <add|list|show|deactivate|activate|search> ...")
            return
        sub, rest = args[0], args[1:]

        if sub == "add":
            if len(rest) != 3:
                print('Синтаксис: student add <id> "<имя>" <группа>')
                return
            self.service.register_student(rest[0], rest[1], rest[2])
            print(f"Студент {rest[0]} добавлен.")

        elif sub == "list":
            sort = rest[0] if rest else "full_name"
            for s in self.service.get_list_students(sort=sort):
                print(s)

        elif sub == "show":
            if len(rest) != 1:
                print("Синтаксис: student show <id>")
                return
            st = self.service.course.find_student(rest[0])
            if st is None:
                print(f"Студент с id {rest[0]} не найден.")
                return
            print(f"Id: {st.student_id}")
            print(f"Полное имя: {st.full_name}")
            print(f"Группа: {st.group_id}")
            print(f"Дата регистрации: {st.register_time.isoformat()}")
            print(f"Статус: {'активен(на)' if st.is_active else 'неактивен(на)'}")

        elif sub == "deactivate":
            if len(rest) != 1:
                print("Синтаксис: student deactivate <id>")
                return
            self.service.change_active_of_student(rest[0], False)
            print(f"Студент {rest[0]} деактивирован.")

        elif sub == "activate":
            if len(rest) != 1:
                print("Синтаксис: student activate <id>")
                return
            self.service.change_active_of_student(rest[0], True)
            print(f"Студент {rest[0]} активирован.")

        elif sub == "search":
            if len(rest) != 1:
                print("Синтаксис: student search <query>")
                return
            found = self.service.get_list_students(filter=rest[0])
            if not found:
                print("Ничего не найдено.")
            for s in found:
                print(s)

        else:
            print(f"Неизвестная подкоманда student: {sub}")

    def _cmd_lab(self, args: list[str]) -> None:
        if not args:
            print("Синтаксис: lab <add|list|show|search> ...")
            return
        sub, rest = args[0], args[1:]

        if sub == "add":
            if len(rest) < 4:
                print(
                    'Синтаксис: lab add <id> "<название>" <макс.балл> '
                    "<YYYY-MM-DD> [теги] [описание]"
                )
                return
            lab_id = rest[0]
            lab_name = rest[1]
            try:
                max_result = int(rest[2])
            except ValueError:
                print("Максимальный балл должен быть числом.")
                return
            deadline = rest[3]
            tags = rest[4] if len(rest) > 4 else ""
            description = rest[5] if len(rest) > 5 else ""
            self.service.register_lab(
                lab_id, lab_name, max_result, deadline, tags, description
            )
            print(f"Лабораторная работа {lab_id} добавлена.")

        elif sub == "list":
            labs = self.service.get_list_labs()
            if not labs:
                print("Лабораторных работ нет.")
                return
            for lab in labs:
                print(
                    f"{lab.lab_id}  {lab.lab_name}  "
                    f"{lab.max_result}  {lab.deadline.isoformat()}"
                )

        elif sub == "show":
            if len(rest) != 1:
                print("Синтаксис: lab show <id>")
                return
            lab = self.service.course.find_lab(rest[0])
            if lab is None:
                print(f"Лабораторная работа с id {rest[0]} не найдена.")
                return
            print(lab)

        elif sub == "search":
            if len(rest) != 1:
                print("Синтаксис: lab search <query>")
                return
            found = self.service.get_list_labs(filter=rest[0])
            if not found:
                print("Ничего не найдено.")
            for lab in found:
                print(f"{lab.lab_id}  {lab.lab_name}")

        else:
            print(f"Неизвестная подкоманда lab: {sub}")

    def _cmd_submit(self, args: list[str]) -> None:
        if len(args) < 3 or len(args) > 4:
            print('Синтаксис: submit <student_id> <lab_id> <score> ["комментарий"]')
            return
        student_id, lab_id, score_str = args[0], args[1], args[2]
        comment = args[3] if len(args) == 4 else ""
        try:
            score = float(score_str)
        except ValueError:
            print("Оценка должна быть числом.")
            return
        sub = self.service.register_submission(student_id, lab_id, score, comment)
        print(f"Сохранена попытка № {sub.submission_index}.")

    def _cmd_submission(self, args: list[str]) -> None:
        if not args:
            print(
                "Синтаксис: submission <accept|reject> "
                '<student_id> <lab_id> <index> ["комментарий"]'
            )
            return
        action, rest = args[0], args[1:]
        if action not in ("accept", "reject"):
            print(f"Неизвестное действие: {action}")
            return
        if len(rest) < 3 or len(rest) > 4:
            print(
                "Синтаксис: submission <accept|reject> "
                '<student_id> <lab_id> <index> ["комментарий"]'
            )
            return
        student_id, lab_id, idx_str = rest[0], rest[1], rest[2]
        comment = rest[3] if len(rest) == 4 else ""
        try:
            idx = int(idx_str)
        except ValueError:
            print("Номер попытки должен быть целым числом.")
            return
        if action == "accept":
            self.service.accept_submission(student_id, lab_id, idx, comment)
            print("Попытка принята.")
        else:
            self.service.reject_submission(student_id, lab_id, idx, comment)
            print("Попытка отклонена.")

    def _cmd_history(self, args: list[str]) -> None:
        if len(args) != 1:
            print("Синтаксис: history <student_id>")
            return
        subs = self.service.course.get_student_submission_history(args[0])
        if not subs:
            print("Попыток нет.")
            return
        for s in subs:
            print(s)

    def _cmd_report(self, args: list[str]) -> None:
        if not args:
            print("Синтаксис: report <student|group|lab|missing> ...")
            return
        kind = args[0]
        if kind == "student":
            if len(args) != 2:
                print("Синтаксис: report student <id>")
                return
            print(self.service.report_student(args[1]))
        elif kind == "group":
            print(self.service.report_group())
        elif kind == "lab":
            if len(args) != 2:
                print("Синтаксис: report lab <id>")
                return
            print(self.service.report_lab(args[1]))
        elif kind == "missing":
            print(self.service.report_missing())
        else:
            print(f"Неизвестный отчёт: {kind}")

    def _cmd_top(self, args: list[str]) -> None:
        n = 5
        if args:
            try:
                n = int(args[0])
            except ValueError:
                print("Число должно быть целым.")
                return
        top = self.service.top(n)
        for i, (st, avg) in enumerate(top, start=1):
            print(f"{i}. {st.full_name} ({st.student_id}) — {avg * 100:.1f}%")

    def _cmd_save(self, args: list[str]) -> None:
        storage.save_state(self.service.course, DEFAULT_STATE_FILE)
        print("Данные сохранены.")

    def _cmd_import(self, args: list[str]) -> None:
        if len(args) != 2:
            print("Синтаксис: import <students|submissions> <path.csv>")
            return
        kind, path_str = args
        path = Path(path_str)
        if not path.exists():
            print(f"Файл {path} не найден.")
            return

        try:
            if kind == "students":
                rows = storage.read_students_csv(path)
                acc, rej, errs = self.service.import_students(rows)
            elif kind == "submissions":
                rows = storage.read_submissions_csv(path)
                acc, rej, errs = self.service.import_submissions(rows)
            else:
                print(f"Неизвестный тип импорта: {kind}")
                return
        except Exception as e:
            print(f"Ошибка импорта: {e}")
            return

        print(f"Принято: {acc}, отклонено: {rej}")
        for err in errs:
            print(f"  - {err}")

    def _cmd_export(self, args: list[str]) -> None:
        if len(args) != 2:
            print("Синтаксис: export <json|csv> <path>")
            return
        fmt, path_str = args
        path = Path(path_str)

        rows = []
        for st in self.service.course.student_list.values():
            rows.append({
                "student_id": st.student_id,
                "full_name": st.full_name,
                "group_id": st.group_id,
                "is_active": st.is_active,
                "report": self.service.report_student(st.student_id),
            })

        try:
            if fmt == "json":
                storage.export_report_json(path, {"students": rows})
            elif fmt == "csv":
                csv_rows = [
                    {
                        "student_id": r["student_id"],
                        "full_name": r["full_name"],
                        "group_id": r["group_id"],
                        "is_active": r["is_active"],
                    }
                    for r in rows
                ]
                storage.export_report_csv(path, csv_rows)
            else:
                print(f"Неизвестный формат: {fmt}")
                return
        except Exception as e:
            print(f"Ошибка экспорта: {e}")
            return
        print(f"Отчёт экспортирован в {path}.")

    def _cmd_snapshot(self, args: list[str]) -> None:
        if not args:
            print("Синтаксис: snapshot <create|restore>")
            return
        if args[0] == "create":
            self.service.snapshot_create()
            print("Снимок создан.")
        elif args[0] == "restore":
            if self.service.snapshot_restore():
                print("Снимок восстановлен.")
            else:
                print("Снимок не создан.")
        else:
            print(f"Неизвестное действие: {args[0]}")

    def _cmd_undo(self, args: list[str]) -> None:
        if self.service.undo():
            print("Последнее изменение отменено.")
        else:
            print("Нечего отменять.")

    def _cmd_memory(self, args: list[str]) -> None:
        if args and args[0] == "profile":
            if not self.service.course.student_list:
                print("Нет студентов для профилирования.")
                return
            sid = next(iter(self.service.course.student_list))
            print(memmod.compare_list_vs_generator(self.service.course, sid))
        else:
            print(memmod.format_memory_summary(self.service.course))

    def _cmd_verify(self, args: list[str]) -> None:
        c = self.service.course
        ok = True
        for (sid, lid), subs in c.submission_dict.items():
            if sid not in c.student_list:
                print(f"Проблема: попытка ссылается на несуществующего студента {sid}")
                ok = False
            if lid not in c.lab_list:
                print(f"Проблема: попытка ссылается на несуществующую работу {lid}")
                ok = False
            for sub in subs:
                lab = c.lab_list.get(lid)
                if lab and (sub.result < 0 or sub.result > lab.max_result):
                    print(
                        f"Проблема: результат {sub.result} вне диапазона "
                        f"[0, {lab.max_result}]"
                    )
                    ok = False
        if ok:
            print("Проверка пройдена: состояние корректно.")