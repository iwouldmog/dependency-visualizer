"""Исключения и коды завершения приложения."""

EXIT_OK = 0
EXIT_CONFIG_ERROR = 2
EXIT_REPOSITORY_ERROR = 3


class AppError(Exception):
    """Базовая ошибка приложения с собственным кодом завершения."""

    exit_code = 1


class ConfigError(AppError):
    """Ошибка в параметрах командной строки."""

    exit_code = EXIT_CONFIG_ERROR


class RepositoryError(AppError):
    """Ошибка получения данных из репозитория пакетов."""

    exit_code = EXIT_REPOSITORY_ERROR
