"""Тесты точки входа приложения."""

import contextlib
import io
import unittest

from errors import EXIT_CONFIG_ERROR, EXIT_OK
from main import main


class MainTest(unittest.TestCase):
    """Проверки кодов завершения :func:`main`."""

    def test_ok(self):
        """Корректный запуск завершается с кодом 0."""
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["-p", "serde"]), EXIT_OK)
        self.assertIn("package: serde", out.getvalue())

    def test_config_error(self):
        """Ошибка параметров печатается в stderr, код 2."""
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["-p", "!"]), EXIT_CONFIG_ERROR)
        self.assertIn("depviz: ошибка:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
