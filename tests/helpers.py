"""Вспомогательные функции тестов: поддельный индекс crates.io."""

import json

from crates_index import CratesIndex, index_path

BASE_URL = "https://index.test"


def release_line(name, version, deps=(), yanked=False):
    """JSON-строка индекса для версии пакета.

    ``deps`` — пары ``(name, req)`` или словари в формате индекса.
    """
    items = []
    for dep in deps:
        if isinstance(dep, tuple):
            dep = {"name": dep[0], "req": dep[1], "kind": "normal"}
        items.append(dep)
    return json.dumps({
        "name": name, "vers": version, "deps": items, "yanked": yanked})


def release_line_with_features(name, version, deps, features):
    """JSON-строка индекса с таблицей возможностей ``features``."""
    data = json.loads(release_line(name, version, deps))
    data["features"] = features
    return json.dumps(data)


class FakeFetch:
    """Поддельная загрузка: отдаёт файлы индекса из словаря."""

    def __init__(self, packages):
        """``packages`` — словарь имя пакета -> список строк индекса."""
        self.files = {
            f"{BASE_URL}/{index_path(name)}": "\n".join(lines)
            for name, lines in packages.items()}
        self.calls = []

    def __call__(self, url):
        """Вернуть содержимое файла или ошибку «не найдено»."""
        from errors import RepositoryError
        self.calls.append(url)
        if url not in self.files:
            raise RepositoryError(f"не найдено в репозитории: {url}")
        return self.files[url]


def fake_index(packages):
    """Клиент CratesIndex поверх поддельного набора пакетов."""
    return CratesIndex(BASE_URL, fetch=FakeFetch(packages))
