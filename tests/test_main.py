"""Тесты точки входа приложения."""

import contextlib
import io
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
}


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

    def test_direct_dependencies(self):
        """Выводятся все прямые зависимости, включая dev."""
        code, out, _ = run_main(["-p", "app", "-r", "https://index.test"])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(out, "app 1.0.0: прямые зависимости (2)\n"
                              "  lib ^1\n  test-kit ^2 [dev]\n")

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
