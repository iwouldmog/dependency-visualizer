"""Тесты точки входа приложения."""

import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

import crates_index
from errors import EXIT_CONFIG_ERROR, EXIT_OK, EXIT_REPOSITORY_ERROR
from helpers import FakeFetch, release_line
from main import main

PACKAGES = {
    "app": [release_line("app", "1.0.0", [
        ("lib", "^1"),
        {"name": "test-kit", "req": "^2", "kind": "dev"}])],
    "lib": [release_line("lib", "1.4.0", [("app", "^1")])],
}
REPOS = os.path.join(os.path.dirname(__file__), "..", "repos")


def run_main(argv):
    """Запустить main с поддельным индексом, вернуть (код, out, err)."""
    fetch = FakeFetch(PACKAGES)
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(crates_index, "http_get", fetch), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class MainTest(unittest.TestCase):
    """Проверки кодов завершения и вывода :func:`main`."""

    def test_cargo_graph(self):
        """Граф реестра Cargo с циклом через runtime-зависимости."""
        code, out, _ = run_main(["-p", "app", "-r", "https://index.test"])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(out.splitlines(), [
            "Граф зависимостей app 1.0.0: пакетов 2, связей 2",
            "  app 1.0.0 -> lib 1.4.0",
            "  lib 1.4.0 -> app 1.0.0",
            "Циклические зависимости: 1",
            "  lib 1.4.0 -> app 1.0.0"])

    def test_test_mode(self):
        """Граф из файла тестового репозитория."""
        path = os.path.join(REPOS, "basic.txt")
        code, out, _ = run_main(["-p", "C", "-t", "-r", path])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("  C -> D, E", out)

    def test_outputs(self):
        """ASCII-дерево, Mermaid и изображение в одном запуске."""
        path = os.path.join(REPOS, "basic.txt")
        with tempfile.TemporaryDirectory() as folder:
            image = os.path.join(folder, "g.html")
            code, out, _ = run_main(["-p", "B", "-t", "-r", path, "-a", "-m",
                                     "-i", image, "--no-open"])
            self.assertTrue(os.path.isfile(image))
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(out.splitlines()[:3], ["B", "└── D", "graph TD"])
        self.assertIn(f"Изображение графа: {image}", out)

    def test_config_error(self):
        """Ошибка параметров печатается в stderr, код 2."""
        code, _, err = run_main(["-p", "!"])
        self.assertEqual(code, EXIT_CONFIG_ERROR)
        self.assertIn("depviz: ошибка:", err)

    def test_repository_error(self):
        """Неизвестный пакет — код 3."""
        code, _, err = run_main(["-p", "nope", "-r", "https://index.test"])
        self.assertEqual(code, EXIT_REPOSITORY_ERROR)
        self.assertIn("не найдено", err)


if __name__ == "__main__":
    unittest.main()
