"""Вывод графа зависимостей в виде ASCII-дерева (как ``cargo tree``)."""

from render import optional_mark

BRANCH = "├── "
LAST = "└── "
PIPE = "│   "
SPACE = "    "
SEEN_MARK = " (*)"
CYCLE_MARK = " (цикл)"


def format_tree(graph):
    """Строки ASCII-дерева графа от корневого узла.

    Поддерево узла раскрывается один раз, повторные вхождения
    помечаются ``(*)``; ребро, замыкающее цикл, — ``(цикл)``.
    """
    printer = TreePrinter(graph)
    printer.lines.append(str(graph.root))
    printer.visit(graph.root, "", {graph.root})
    return printer.lines


class TreePrinter:
    """Рекурсивный обход графа с накоплением строк дерева."""

    def __init__(self, graph):
        """Подготовить обход графа ``graph``."""
        self.graph = graph
        self.expanded = {graph.root}
        self.lines = []

    def visit(self, node, prefix, path):
        """Вывести детей ``node``; ``path`` — узлы текущей ветви."""
        children = self.graph.edges.get(node, [])
        for index, child in enumerate(children):
            is_last = index == len(children) - 1
            connector = LAST if is_last else BRANCH
            mark = self._mark(child, path)
            optional = optional_mark(self.graph, node, child)
            self.lines.append(
                f"{prefix}{connector}{child}{optional}{mark}")
            if not mark:
                self.expanded.add(child)
                self.visit(child, prefix + (SPACE if is_last else PIPE),
                           path | {child})

    def _mark(self, child, path):
        """Пометка узла: цикл, уже раскрыт или пустая строка."""
        if child in path:
            return CYCLE_MARK
        if child in self.expanded:
            return SEEN_MARK if self.graph.edges.get(child) else ""
        return ""
