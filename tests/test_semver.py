"""Тесты разбора и сравнения версий."""

import unittest

from errors import ConfigError
from semver import (is_prerelease, matches, parse_requirement,
                    parse_version, version_key)


class VersionTest(unittest.TestCase):
    """Проверки разбора и упорядочивания версий."""

    def test_parse(self):
        """Метаданные сборки отбрасываются, предрелиз сохраняется."""
        self.assertEqual(parse_version("1.2.3"), (1, 2, 3, ""))
        self.assertEqual(parse_version("1.0.0-rc.1+b5"), (1, 0, 0, "rc.1"))

    def test_invalid(self):
        """Некорректная версия вызывает ConfigError."""
        for text in ("1", "1.2", "1.2.x", "01.2.3", ""):
            with self.subTest(text=text), self.assertRaises(ConfigError):
                parse_version(text)

    def test_order(self):
        """Порядок версий соответствует SemVer."""
        ordered = ["0.9.9", "1.0.0-alpha", "1.0.0-alpha.1",
                   "1.0.0-alpha.beta", "1.0.0-beta.2", "1.0.0-beta.11",
                   "1.0.0", "1.0.10", "1.10.0"]
        self.assertEqual(sorted(reversed(ordered), key=version_key), ordered)

    def test_prerelease(self):
        """Определение предрелиза."""
        self.assertTrue(is_prerelease("1.0.0-rc.1"))
        self.assertFalse(is_prerelease("1.0.0+build"))


if __name__ == "__main__":
    unittest.main()


class RequirementTest(unittest.TestCase):
    """Проверки требований к версиям в синтаксисе Cargo."""

    CASES = (
        ("^1.2.3", "1.9.0", True), ("^1.2.3", "2.0.0", False),
        ("^1.2.3", "1.2.2", False), ("1.2", "1.5.0", True),
        ("^0.2.3", "0.2.9", True), ("^0.2.3", "0.3.0", False),
        ("^0.0.3", "0.0.4", False), ("^0", "0.9.0", True),
        ("^0.0", "0.1.0", False), ("~1.2.3", "1.2.9", True),
        ("~1.2.3", "1.3.0", False), ("~1", "1.9.0", True),
        ("=1.0.5", "1.0.5", True), ("=1.0.5", "1.0.6", False),
        ("=1.2", "1.2.7", True), ("1.*", "1.9.9", True),
        ("1.*", "2.0.0", False), ("1.2.x", "1.2.5", True),
        ("*", "5.0.0", True), (">=1.0, <1.5", "1.4.9", True),
        (">=1.0, <1.5", "1.5.0", False), (">1.2", "1.2.9", False),
        (">1.2", "1.3.0", True), (">1.2.3", "1.2.3", False),
        ("<=1.2", "1.2.9", True), ("<=1.2", "1.3.0", False),
        ("<=1.2.3", "1.2.3", True), ("^1", "2.0.0-rc.1", False),
        ("^1", "1.5.0-rc.1", False), ("=0.1.0-b.1", "0.1.0-b.1", True),
        ("^1.0.0-rc.2", "1.0.0-rc.3", True),
        ("^1.0.0-rc.2", "1.0.0-rc.1", False),
    )

    def test_matches(self):
        """Таблица соответствия требований и версий."""
        for req, version, expected in self.CASES:
            with self.subTest(req=req, version=version):
                result = matches(parse_requirement(req), version)
                self.assertEqual(result, expected)

    def test_invalid(self):
        """Некорректное требование — ValueError."""
        for req in ("", "^", "1.2.3.4", ">>1", "abc"):
            with self.subTest(req=req), self.assertRaises(ValueError):
                parse_requirement(req)
