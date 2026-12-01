"""Точка входа визуализатора графа зависимостей."""

import sys

from config import parse_args
from crates_index import CratesIndex
from errors import EXIT_OK, AppError
from graph import build_graph
from render import format_edges
from sources import CargoSource, GraphFileSource

RECURSION_LIMIT = 10000


def run(argv, out=None):
    """Выполнить приложение с параметрами ``argv``."""
    out = out or sys.stdout
    config = parse_args(argv)
    source = make_source(config)
    root = source.root(config.package, config.version)
    neighbors = source.dependents if config.reverse else source.dependencies
    graph = build_graph(root, neighbors)
    for line in format_edges(graph, config.reverse):
        print(line, file=out)


def make_source(config):
    """Выбрать источник данных: тестовый файл или индекс crates.io."""
    if config.test_mode:
        return GraphFileSource.load(config.repo)
    return CargoSource(CratesIndex(config.repo))


def main(argv=None):
    """Запустить приложение и вернуть код завершения."""
    sys.setrecursionlimit(RECURSION_LIMIT)
    try:
        run(sys.argv[1:] if argv is None else argv)
    except AppError as error:
        print(f"depviz: ошибка: {error}", file=sys.stderr)
        return error.exit_code
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
