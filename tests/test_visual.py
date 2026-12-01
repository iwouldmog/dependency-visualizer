"""Тесты ASCII-дерева и представления на языке Mermaid."""

import os
import tempfile
import unittest
from unittest import mock

import mermaid
from graph import build_graph
from mermaid import save_image, to_html, to_mermaid
from render import format_edges
from tree import format_tree


def graph_of(edges, root="A"):
    """Построить граф по словарю имя -> строка зависимостей."""
    adjacency = {name: deps.split() for name, deps in edges.items()}
    return build_graph(root, lambda node: adjacency.get(node, []))


class TreeTest(unittest.TestCase):
    """Проверки :func:`format_tree`."""

    def test_tree(self):
        """Ветви, повторы (*) и циклы."""
        graph = graph_of({"A": "B C", "B": "D", "C": "D E", "D": "B",
                          "E": ""})
        self.assertEqual(format_tree(graph), [
            "A",
            "├── B",
            "│   └── D",
            "│       └── B (цикл)",
            "└── C",
            "    ├── D (*)",
            "    └── E"])

    def test_leaf_repeat_without_mark(self):
        """Повтор листа не помечается — раскрывать нечего."""
        graph = graph_of({"A": "B C", "B": "C"})
        self.assertEqual(format_tree(graph)[-1], "└── C")

    def test_self_loop(self):
        """Зависимость от себя."""
        self.assertEqual(format_tree(graph_of({"A": "A"})),
                         ["A", "└── A (цикл)"])


class OptionalMarkTest(unittest.TestCase):
    """Пометки необязательных зависимостей во всех форматах."""

    @staticmethod
    def optional_graph():
        """Граф A -> B (optional), A -> C, B -> C (optional)."""
        graph = graph_of({"A": "B C", "B": "C"})
        graph.optional = {("A", "B"), ("B", "C")}
        return graph

    def test_edges(self):
        """Список смежности."""
        lines = format_edges(self.optional_graph())
        self.assertEqual(lines[1:3], ["  A -> B (optional), C",
                                      "  B -> C (optional)"])

    def test_tree(self):
        """ASCII-дерево."""
        self.assertEqual(format_tree(self.optional_graph()), [
            "A", "├── B (optional)", "│   └── C (optional)", "└── C"])

    def test_mermaid(self):
        """Пунктир с подписью optional."""
        text = to_mermaid(self.optional_graph())
        self.assertIn("    n0 -.->|optional| n1", text)
        self.assertIn("    n0 --> n2", text)


class MermaidTest(unittest.TestCase):
    """Проверки :func:`to_mermaid` и HTML-страницы."""

    def test_forward(self):
        """Узлы, рёбра, пунктир для цикла и выделение корня."""
        text = to_mermaid(graph_of({"A": "B", "B": "A"}))
        self.assertEqual(text.splitlines(), [
            "graph TD",
            '    n0["A"]',
            '    n1["B"]',
            "    n0 --> n1",
            "    n1 -.->|цикл| n0",
            f"    style n0 {mermaid.ROOT_STYLE}"])

    def test_reverse(self):
        """Для обратного графа стрелка ведёт к зависимости."""
        text = to_mermaid(graph_of({"D": "B"}, root="D"), reverse=True)
        self.assertIn("    n1 --> n0", text)

    def test_html(self):
        """HTML содержит экранированную диаграмму и mermaid.js."""
        page = to_html('graph TD\n  a["x<y"]', "T & U")
        self.assertIn("<title>T &amp; U</title>", page)
        self.assertIn("x&lt;y", page)
        self.assertIn(mermaid.MERMAID_JS, page)

    def test_save_image(self):
        """Файл сохраняется, браузер открывается по требованию."""
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(mermaid.webbrowser, "open") as browser:
            path = os.path.join(folder, "sub", "g.html")
            save_image("graph TD", "T", path, show=False)
            self.assertTrue(os.path.isfile(path))
            browser.assert_not_called()
            save_image("graph TD", "T", path)
            browser.assert_called_once()


if __name__ == "__main__":
    unittest.main()
