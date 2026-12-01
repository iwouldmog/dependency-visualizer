"""Точка входа визуализатора графа зависимостей."""

import sys

from config import format_config, parse_args
from errors import EXIT_OK, AppError


def run(argv, out=None):
    """Выполнить приложение с параметрами ``argv``."""
    out = out or sys.stdout
    config = parse_args(argv)
    for line in format_config(config):
        print(line, file=out)


def main(argv=None):
    """Запустить приложение и вернуть код завершения."""
    try:
        run(sys.argv[1:] if argv is None else argv)
    except AppError as error:
        print(f"depviz: ошибка: {error}", file=sys.stderr)
        return error.exit_code
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
