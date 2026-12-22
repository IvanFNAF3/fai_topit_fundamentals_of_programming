class CourseTrackerError(Exception):
    """Базовое исключение приложения."""
    pass


class ValidationError(CourseTrackerError):
    """Ошибка валидации входных данных."""
    pass


class NotFoundError(CourseTrackerError):
    """Объект не найден."""
    pass


class EntityAlreadyExistsException(CourseTrackerError):
    """Объект уже существует."""
    pass


class StorageError(CourseTrackerError):
    """Ошибка работы с хранилищем."""
    pass


class SnapshotError(CourseTrackerError):
    """Ошибка работы со снимками."""
    pass