"""Построение графа зависимостей обходом в глубину (DFS)."""

from dataclasses import dataclass, field


@dataclass
class Graph:
    """Граф зависимостей, достижимых из корневого пакета.

    ``edges`` — словарь узел -> список прямых зависимостей в порядке
    обхода DFS; ``cycles`` — обратные рёбра (замыкающие цикл);
    ``optional`` — рёбра к необязательным (optional) зависимостям.
    """

    root: object
    edges: dict = field(default_factory=dict)
    cycles: list = field(default_factory=list)
    optional: set = field(default_factory=set)

    @property
    def nodes(self):
        """Узлы графа в порядке их обнаружения при обходе."""
        return list(self.edges)

    def edge_count(self):
        """Число рёбер графа."""
        return sum(len(children) for children in self.edges.values())


def build_graph(root, neighbors):
    """Построить граф рекурсивным DFS от ``root``.

    ``neighbors(node)`` возвращает прямые зависимости узла. Каждый
    узел раскрывается один раз. Ребро в узел, который находится на
    текущем пути обхода, — циклическая зависимость: оно сохраняется в
    ``graph.cycles``, а повторный вход в узел не выполняется.
    """
    graph = Graph(root)
    on_path = set()

    def visit(node):
        """Раскрыть узел и рекурсивно — его новые зависимости."""
        on_path.add(node)
        graph.edges[node] = []
        for child in neighbors(node):
            graph.edges[node].append(child)
            if child in on_path:
                graph.cycles.append((node, child))
            elif child not in graph.edges:
                visit(child)
        on_path.discard(node)

    visit(root)
    return graph
