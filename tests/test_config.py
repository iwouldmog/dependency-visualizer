"""Тесты разбора и проверки параметров командной строки."""

import os
import unittest

from config import DEFAULT_REPO_URL, LATEST, format_config, parse_args
from errors import ConfigError

REPO_FILE = os.path.join(
    os.path.dirname(__file__), "..", "repos", "basic.txt")


class ParseArgsTest(unittest.TestCase):
    """Проверки функции :func:`parse_args`."""

    def test_defaults(self):
        """Без необязательных параметров берутся значения по умолчанию."""
        config = parse_args(["-p", "serde"])
        self.assertEqual(config.repo, DEFAULT_REPO_URL)
        self.assertEqual(config.version, LATEST)
        self.assertFalse(config.test_mode)
        self.assertFalse(config.ascii_tree)

    def test_all_params(self):
        """Все параметры задаются длинными опциями."""
        config = parse_args([
            "--package", "serde_json", "--repo", "http://localhost:8000",
            "--version", "1.0.0-rc.1+meta", "--ascii-tree"])
        self.assertEqual(config.package, "serde_json")
        self.assertEqual(config.repo, "http://localhost:8000")
        self.assertEqual(config.version, "1.0.0-rc.1+meta")
        self.assertTrue(config.ascii_tree)

    def test_all_features(self):
        """Флаг --all-features и его короткая форма -A."""
        self.assertFalse(parse_args(["-p", "tokio"]).all_features)
        self.assertTrue(parse_args(["-p", "tokio", "-A"]).all_features)

    def test_test_mode(self):
        """В тестовом режиме репозиторий — путь к файлу."""
        config = parse_args(["-p", "A", "-t", "-r", REPO_FILE])
        self.assertTrue(config.test_mode)
        self.assertEqual(config.repo, REPO_FILE)

    def test_errors(self):
        """Ошибочные значения параметров вызывают ConfigError."""
        cases = (
            [], ["-p", ""], ["-p", "1abc"], ["-p", "a" * 65],
            ["-p", "abc", "-t", "-r", REPO_FILE], ["-p", "A", "-t"],
            ["-p", "A", "-t", "-r", "missing.txt"],
            ["-p", "A", "-t", "-r", os.path.dirname(REPO_FILE)],
            ["-p", "x", "-r", "ftp://host"], ["-p", "x", "-r", "https://"],
            ["-p", "x", "-V", "1.0"], ["-p", "x", "-V", "01.0.0"],
            ["-p", "x", "--ascii-tree=1"], ["-p", "x", "--unknown"],
            ["-p", "x", "-i", "graph.png"], ["-p", "x", "-i"],
            ["-p", "A", "-t", "-r", REPO_FILE, "--all-features"],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                with self.assertRaises(ConfigError):
                    parse_args(argv)


class FormatConfigTest(unittest.TestCase):
    """Проверки вывода параметров в формате ключ-значение."""

    def test_all_keys(self):
        """Выводятся все параметры, логические — как true/false."""
        lines = format_config(parse_args(["-p", "serde", "-a"]))
        self.assertEqual(lines, [
            "package: serde",
            f"repo: {DEFAULT_REPO_URL}",
            "test_mode: false",
            "version: latest",
            "ascii_tree: true",
            "reverse: false",
        ])


if __name__ == "__main__":
    unittest.main()
