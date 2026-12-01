"""Тесты построения графа рекурсивным DFS."""

import unittest

from graph import build_graph


def graph_of(edges, root="A"):
    """Построить граф по словарю имя -> строка зависимостей."""
    adjacency = {name: deps.split() for name, deps in edges.items()}
    return build_graph(root, lambda node: adjacency.get(node, []))


class BuildGraphTest(unittest.TestCase):
    """Проверки функции :func:`build_graph`."""

    def test_single(self):
        """Пакет без зависимостей."""
        graph = graph_of({"A": ""})
        self.assertEqual(graph.edges, {"A": []})
        self.assertEqual(graph.edge_count(), 0)

    def test_transitive(self):
        """Транзитивные зависимости в порядке DFS."""
        graph = graph_of({"A": "B C", "B": "D", "C": "E"})
        self.assertEqual(graph.nodes, ["A", "B", "D", "C", "E"])
        self.assertEqual(graph.cycles, [])

    def test_diamond(self):
        """Общая зависимость раскрывается один раз, это не цикл."""
        calls = []
        adjacency = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}

        def neighbors(node):
            """Зависимости узла с записью вызова."""
            calls.append(node)
            return adjacency[node]

        graph = build_graph("A", neighbors)
        self.assertEqual(sorted(calls), ["A", "B", "C", "D"])
        self.assertEqual(graph.cycles, [])
        self.assertEqual(graph.edge_count(), 4)

    def test_cycle(self):
        """Цикл A -> B -> C -> A обнаруживается, обход завершается."""
        graph = graph_of({"A": "B", "B": "C", "C": "A"})
        self.assertEqual(graph.cycles, [("C", "A")])
        self.assertEqual(graph.edges["C"], ["A"])

    def test_self_loop(self):
        """Зависимость пакета от самого себя."""
        graph = graph_of({"A": "A B"})
        self.assertEqual(graph.cycles, [("A", "A")])

    def test_several_cycles(self):
        """Несколько циклов, в том числе через общий узел."""
        graph = graph_of({"A": "B", "B": "A C", "C": "B"})
        self.assertEqual(graph.cycles, [("B", "A"), ("C", "B")])

    def test_deep_chain(self):
        """Глубокая цепочка не упирается в ограничение рекурсии."""
        import sys
        size = 3000
        limit = sys.getrecursionlimit()
        sys.setrecursionlimit(size * 2)
        try:
            graph = build_graph(0, lambda n: [n + 1] if n < size else [])
        finally:
            sys.setrecursionlimit(limit)
        self.assertEqual(len(graph.nodes), size + 1)


if __name__ == "__main__":
    unittest.main()
