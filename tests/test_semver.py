"""Тесты разбора и сравнения версий."""

import unittest

from errors import ConfigError
from semver import is_prerelease, parse_version, version_key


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
