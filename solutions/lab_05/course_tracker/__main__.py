from __future__ import annotations
import logging
import tracemalloc

from course_tracker.services import CourseService
from course_tracker.cli import CLI
from course_tracker import storage
from course_tracker.constants import (
    DEFAULT_DATA_DIR,
    DEFAULT_STATE_FILE,
    DEFAULT_LOG_FILE,
)
from course_tracker.exceptions import StorageError


def setup_logging() -> None:
    DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(DEFAULT_LOG_FILE),
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        encoding="utf-8",
    )


def main() -> None:
    setup_logging()
    tracemalloc.start()

    service = CourseService()
    try:
        if storage.load_state(service.course, DEFAULT_STATE_FILE):
            print(f"Состояние загружено из {DEFAULT_STATE_FILE}")
    except StorageError as e:
        print(f"Не удалось загрузить состояние: {e}")

    CLI(service).run()
    tracemalloc.stop()


if __name__ == "__main__":
    main()