"""Точка входа визуализатора графа зависимостей."""

import sys

from config import parse_args
from crates_index import CratesIndex
from errors import EXIT_OK, AppError
from mermaid import save_image, to_mermaid
from render import format_edges
from sources import CargoSource, GraphFileSource
from tree import format_tree

RECURSION_LIMIT = 10000


def run(argv, out=None):
    """Выполнить приложение с параметрами ``argv``."""
    out = out or sys.stdout
    config = parse_args(argv)
    source = make_source(config)
    root = source.root(config.package, config.version)
    graph = source.build(root, config.reverse)
    show_graph(graph, config, out)


def show_graph(graph, config, out):
    """Вывести граф в форматах, выбранных параметрами."""
    if config.ascii_tree:
        lines = format_tree(graph)
    else:
        lines = format_edges(graph, config.reverse)
    print("\n".join(lines), file=out)
    diagram = to_mermaid(graph, config.reverse)
    if config.mermaid:
        print(diagram, file=out)
    if config.image:
        kind = "Обратные зависимости" if config.reverse else "Зависимости"
        save_image(diagram, f"{kind} {graph.root}", config.image,
                   config.show)
        print(f"Изображение графа: {config.image}", file=out)


def make_source(config):
    """Выбрать источник данных: тестовый файл или индекс crates.io."""
    if config.test_mode:
        return GraphFileSource.load(config.repo)
    return CargoSource(CratesIndex(config.repo), config.all_features)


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
