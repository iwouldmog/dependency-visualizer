"""Тесты источников данных о зависимостях."""

import os
import unittest

from errors import RepositoryError
from helpers import fake_index, release_line
from sources import CargoSource, GraphFileSource, Package, parse_graph_file

REPOS = os.path.join(os.path.dirname(__file__), "..", "repos")


class GraphFileTest(unittest.TestCase):
    """Проверки тестового репозитория в виде файла."""

    def test_parse(self):
        """Комментарии и пустые строки пропускаются, листья добавляются."""
        graph = parse_graph_file("# c\nA: B C  # x\n\nB:\n")
        self.assertEqual(graph, {"A": ["B", "C"], "B": [], "C": []})

    def test_parse_errors(self):
        """Ошибки формата файла."""
        cases = ("A B", "a: B", "A: b", "A: B1", "A:\nA: B", "A: B B",
                 ": B", "Ä: B")
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(RepositoryError):
                    parse_graph_file(text)

    def test_load(self):
        """Загрузка файла из каталога repos и поиск корня."""
        source = GraphFileSource.load(os.path.join(REPOS, "basic.txt"))
        root = source.root("A", "latest")
        self.assertEqual(root, Package("A"))
        self.assertEqual(source.dependencies(root),
                         [Package("B"), Package("C")])
        with self.assertRaises(RepositoryError):
            source.root("X", "latest")

    def test_load_errors(self):
        """Повреждённый или нечитаемый файл."""
        for name in ("broken.txt", "missing.txt"):
            with self.subTest(name=name):
                with self.assertRaises(RepositoryError):
                    GraphFileSource.load(os.path.join(REPOS, name))


class CargoSourceTest(unittest.TestCase):
    """Проверки источника на основе индекса crates.io."""

    def setUp(self):
        """Поддельный индекс с зависимостями разных видов."""
        self.source = CargoSource(fake_index({
            "app": [release_line("app", "1.0.0", [
                ("lib", "^1.1"),
                {"name": "lib", "req": "^1.1", "target": "cfg(unix)"},
                {"name": "opt", "req": "*", "optional": True},
                {"name": "kit", "req": "*", "kind": "dev"},
                {"name": "gen", "req": "*", "kind": "build"}])],
            "lib": [release_line("lib", v) for v in
                    ("1.0.0", "1.1.0", "1.2.0", "2.0.0")],
        }))

    def test_required_only(self):
        """Берутся normal-зависимости без optional, без повторов."""
        root = self.source.root("app", "1.0.0")
        self.assertEqual(self.source.dependencies(root),
                         [Package("lib", "1.2.0")])
        self.assertEqual(str(root), "app 1.0.0")

    def test_unresolved(self):
        """Нет версии под требование — RepositoryError."""
        source = CargoSource(fake_index({
            "app": [release_line("app", "1.0.0", [("lib", "^3")])],
            "lib": [release_line("lib", "1.0.0")]}))
        with self.assertRaises(RepositoryError):
            source.dependencies(source.root("app", "latest"))


if __name__ == "__main__":
    unittest.main()
