"""Точка входа визуализатора графа зависимостей."""

import sys

from config import parse_args
from crates_index import CratesIndex
from errors import EXIT_OK, AppError, ConfigError


def run(argv, out=None):
    """Выполнить приложение с параметрами ``argv``."""
    out = out or sys.stdout
    config = parse_args(argv)
    if config.test_mode:
        raise ConfigError("тестовый режим пока не поддерживается")
    release = CratesIndex(config.repo).release(
        config.package, config.version)
    print_direct_dependencies(release, out)


def print_direct_dependencies(release, out):
    """Вывести все прямые зависимости версии пакета."""
    print(f"{release.name} {release.version}: "
          f"прямые зависимости ({len(release.deps)})", file=out)
    for dep in release.deps:
        print(f"  {dep.describe()}", file=out)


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
