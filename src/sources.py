"""Источники данных о зависимостях для построения графа.

Источник предоставляет два метода:

* ``root(name, version)`` — узел анализируемого пакета;
* ``dependencies(package)`` — прямые зависимости узла.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from errors import RepositoryError

PREFETCH_WORKERS = 8


@dataclass(frozen=True)
class Package:
    """Узел графа: пакет и его версия (в тестовом режиме — без версии)."""

    name: str
    version: str = ""

    def __str__(self):
        """Имя и версия через пробел."""
        return f"{self.name} {self.version}" if self.version else self.name


class CargoSource:
    """Зависимости пакетов Cargo из индекса crates.io.

    В граф попадают только обязательные зависимости времени
    выполнения (``kind = normal``, не ``optional``). Версия
    зависимости — старшая, подходящая под требование ``req``.
    """

    def __init__(self, index):
        """Создать источник поверх клиента :class:`CratesIndex`."""
        self._index = index

    def root(self, name, version):
        """Узел заданной версии пакета."""
        release = self._index.release(name, version)
        return Package(release.name, release.version)

    def dependencies(self, package):
        """Прямые обязательные зависимости версии пакета."""
        release = self._index.release(package.name, package.version)
        required = {}
        for dep in release.deps:
            if dep.is_required:
                required.setdefault(dep.name, dep.req)
        self._prefetch(required)
        result = []
        for name, req in required.items():
            resolved = self._index.resolve(name, req)
            result.append(Package(resolved.name, resolved.version))
        return result

    def _prefetch(self, names):
        """Параллельно загрузить файлы индекса для пакетов ``names``."""
        with ThreadPoolExecutor(PREFETCH_WORKERS) as pool:
            for future in [pool.submit(self._index.releases, name)
                           for name in names]:
                future.exception()


class GraphFileSource:
    """Тестовый репозиторий: граф пакетов, описанный в текстовом файле.

    Формат строки: ``A: B C`` — пакет A зависит от B и C. Имена —
    большие латинские буквы, ``#`` начинает комментарий. Пакет,
    который упоминается только как зависимость, не имеет зависимостей.
    """

    def __init__(self, graph):
        """Создать источник из словаря имя -> список зависимостей."""
        self.graph = graph
        self.reverse_graph = invert_graph(graph)

    @classmethod
    def load(cls, path):
        """Прочитать тестовый репозиторий из файла."""
        try:
            with open(path, encoding="utf-8") as file:
                return cls(parse_graph_file(file.read()))
        except (OSError, UnicodeDecodeError) as error:
            raise RepositoryError(f"не удалось прочитать {path}: {error}")

    def root(self, name, version):
        """Узел пакета; версия в тестовом режиме не используется."""
        if name not in self.graph:
            raise RepositoryError(f"пакет {name} не найден в репозитории")
        return Package(name)

    def dependencies(self, package):
        """Прямые зависимости пакета из файла."""
        return [Package(name) for name in self.graph.get(package.name, ())]

    def dependents(self, package):
        """Пакеты, напрямую зависящие от ``package``."""
        names = self.reverse_graph.get(package.name, ())
        return [Package(name) for name in names]


def invert_graph(graph):
    """Обратить рёбра: имя -> список пакетов, зависящих от него."""
    reverse = {name: [] for name in graph}
    for name, deps in graph.items():
        for dep in deps:
            reverse[dep].append(name)
    return reverse


def parse_graph_file(text):
    """Разобрать описание графа в словарь имя -> список зависимостей."""
    graph = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        name, deps = _parse_graph_line(line, number)
        if name in graph:
            raise RepositoryError(
                f"строка {number}: пакет {name} описан повторно")
        graph[name] = deps
    for deps in list(graph.values()):
        for dep in deps:
            graph.setdefault(dep, [])
    return graph


def _parse_graph_line(line, number):
    """Разобрать строку ``A: B C`` в пару (имя, зависимости)."""
    name, sep, rest = line.partition(":")
    name, deps = name.strip(), rest.split()
    if not sep:
        raise RepositoryError(f"строка {number}: нет двоеточия: {line!r}")
    for item in [name, *deps]:
        if not (item.isascii() and item.isalpha() and item.isupper()):
            raise RepositoryError(
                f"строка {number}: имя пакета — большие латинские "
                f"буквы: {item!r}")
    if len(set(deps)) != len(deps):
        raise RepositoryError(f"строка {number}: повтор зависимости")
    return name, deps
