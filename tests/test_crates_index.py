"""Тесты клиента индекса crates.io (без доступа к сети)."""

import unittest

from crates_index import Dependency, index_path, parse_index_file
from errors import RepositoryError
from helpers import fake_index, release_line

SERDE = [
    release_line("serde", "1.0.0"),
    release_line("serde", "1.0.1", [("serde_core", "=1.0.1")]),
    release_line("serde", "1.0.2", yanked=True),
    release_line("serde", "2.0.0-rc.1"),
]


class IndexPathTest(unittest.TestCase):
    """Проверки путей к файлам пакетов в индексе."""

    def test_paths(self):
        """Длина имени определяет каталог, регистр не важен."""
        cases = {"a": "1/a", "ab": "2/ab", "abc": "3/a/abc",
                 "Serde": "se/rd/serde", "tokio": "to/ki/tokio"}
        for name, path in cases.items():
            with self.subTest(name=name):
                self.assertEqual(index_path(name), path)


class ParseTest(unittest.TestCase):
    """Проверки разбора файла индекса."""

    def test_dependency_fields(self):
        """Переименованная зависимость берёт имя из поля package."""
        line = release_line("x", "1.0.0", [
            {"name": "alias", "package": "real", "req": "^1",
             "kind": "dev", "optional": True, "target": "cfg(unix)"},
            {"name": "plain", "req": "*"}])
        deps = parse_index_file(line)[0].deps
        self.assertEqual(deps[0], Dependency(
            "real", "^1", "dev", True, "cfg(unix)", alias="alias"))
        self.assertEqual(deps[0].key, "alias")
        self.assertEqual(deps[0].describe(),
                         "real ^1 [dev, optional, cfg(unix)]")
        self.assertTrue(deps[1].is_required)
        self.assertEqual(deps[1].describe(), "plain *")

    def test_features(self):
        """Таблицы features и features2 объединяются."""
        line = ('{"name": "x", "vers": "1.0.0", "deps": [], '
                '"features": {"a": []}, "features2": {"b": ["dep:y"]}}')
        release = parse_index_file(line)[0]
        self.assertEqual(release.features, {"a": [], "b": ["dep:y"]})

    def test_invalid_version_skipped(self):
        """Версии, не соответствующие SemVer, пропускаются."""
        text = "\n".join([release_line("x", "0.1"),
                          release_line("x", "0.1.0")])
        self.assertEqual([r.version for r in parse_index_file(text)],
                         ["0.1.0"])

    def test_bad_format(self):
        """Повреждённая строка индекса вызывает RepositoryError."""
        for text in ("{", '{"name": "x"}', '{"name": "x", "vers": "1",'
                     ' "deps": [{"req": "1"}]}'):
            with self.subTest(text=text):
                with self.assertRaises(RepositoryError):
                    parse_index_file(text)


class ReleaseTest(unittest.TestCase):
    """Проверки выбора версии пакета."""

    def test_exact_version(self):
        """Заданная версия возвращается вместе с зависимостями."""
        release = fake_index({"serde": SERDE}).release("serde", "1.0.1")
        self.assertEqual(release.deps[0].name, "serde_core")

    def test_latest(self):
        """latest — старшая стабильная неотозванная версия."""
        release = fake_index({"serde": SERDE}).release("serde")
        self.assertEqual(release.version, "1.0.1")

    def test_latest_prerelease_only(self):
        """Если стабильных версий нет, берётся предрелиз."""
        index = fake_index({"x": [release_line("x", "0.1.0-a")]})
        self.assertEqual(index.release("x").version, "0.1.0-a")

    def test_errors(self):
        """Неизвестный пакет, версия или все версии отозваны."""
        index = fake_index({"serde": SERDE, "gone": [
            release_line("gone", "1.0.0", yanked=True)]})
        for name, version in (("nope", "latest"), ("serde", "9.9.9"),
                              ("gone", "latest")):
            with self.subTest(name=name, version=version):
                with self.assertRaises(RepositoryError):
                    index.release(name, version)

    def test_cache(self):
        """Файл пакета загружается один раз."""
        index = fake_index({"serde": SERDE})
        index.release("serde")
        index.release("serde", "1.0.0")
        self.assertEqual(len(index._fetch.calls), 1)


if __name__ == "__main__":
    unittest.main()


class ResolveTest(unittest.TestCase):
    """Проверки выбора версии по требованию."""

    def test_resolve(self):
        """Старшая подходящая неотозванная версия."""
        index = fake_index({"serde": SERDE})
        self.assertEqual(index.resolve("serde", "^1").version, "1.0.1")
        self.assertEqual(index.resolve("serde", "=1.0.0").version, "1.0.0")

    def test_resolve_errors(self):
        """Нет подходящей версии или требование некорректно."""
        index = fake_index({"serde": SERDE})
        for req in ("^3", "=1.0.2", "bad"):
            with self.subTest(req=req), self.assertRaises(RepositoryError):
                index.resolve("serde", req)
