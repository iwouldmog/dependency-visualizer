"""Тесты режима обратных зависимостей."""

import os
import unittest

from config import parse_args
from errors import ConfigError
from graph import build_graph
from render import format_edges
from sources import GraphFileSource, Package, invert_graph

REPOS = os.path.join(os.path.dirname(__file__), "..", "repos")


def reverse_graph(repo, name):
    """Граф обратных зависимостей пакета из файла repos/<repo>."""
    source = GraphFileSource.load(os.path.join(REPOS, repo))
    return build_graph(source.root(name, "latest"), source.dependents)


def names(graph):
    """Имена узлов графа без корня."""
    return {node.name for node in graph.nodes if node != graph.root}


class ReverseTest(unittest.TestCase):
    """Проверки обхода обратных зависимостей."""

    def test_invert(self):
        """Обращение рёбер графа."""
        graph = {"A": ["B", "C"], "B": ["C"], "C": []}
        self.assertEqual(invert_graph(graph),
                         {"A": [], "B": ["A"], "C": ["A", "B"]})

    def test_transitive(self):
        """Учитываются и прямые, и транзитивные зависящие пакеты."""
        graph = reverse_graph("basic.txt", "D")
        self.assertEqual(names(graph), {"A", "B", "C"})
        self.assertEqual(graph.edges[Package("D")],
                         [Package("B"), Package("C")])

    def test_root_package(self):
        """От корневого пакета никто не зависит."""
        self.assertEqual(names(reverse_graph("basic.txt", "A")), set())

    def test_cycle(self):
        """Цикл в обратном графе обнаруживается."""
        graph = reverse_graph("cycle.txt", "B")
        self.assertEqual(names(graph), {"A", "C", "D", "F"})
        self.assertEqual(graph.cycles, [(Package("D"), Package("B"))])

    def test_components(self):
        """Пакеты другой компоненты не попадают в результат."""
        graph = reverse_graph("complex.txt", "LOG")
        self.assertEqual(names(graph), {"CORE", "TOOL", "APP", "NET", "UI"})

    def test_format(self):
        """Вывод со стрелками «<-» и итоговым списком."""
        lines = format_edges(reverse_graph("basic.txt", "C"), reverse=True)
        self.assertEqual(lines, [
            "Обратные зависимости C: пакетов 2, связей 1",
            "  C <- A", "  A <- (нет)", "Зависят от C (1): A"])

    def test_only_test_mode(self):
        """Вне тестового режима режим недоступен."""
        with self.assertRaises(ConfigError):
            parse_args(["-p", "serde", "--reverse"])


if __name__ == "__main__":
    unittest.main()
