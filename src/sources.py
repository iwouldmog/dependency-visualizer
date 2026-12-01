"""Источники данных о зависимостях для построения графа.

Источник предоставляет два метода:

* ``root(name, version)`` — узел анализируемого пакета;
* ``dependencies(package)`` — прямые зависимости узла.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from errors import RepositoryError
from features import activate
from graph import build_graph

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

    В граф попадают зависимости времени выполнения (``kind = normal``):
    обязательные и необязательные, включённые возможностями (features)
    по умолчанию. Версия зависимости — старшая, подходящая под
    требование ``req``. Возможности объединяются по всему графу, как
    в cargo: если пакету после раскрытия запрошены новые возможности,
    обход DFS повторяется до стабилизации.

    При ``all_features`` у корневого пакета включаются все возможности,
    а значит, и все его необязательные зависимости (как
    ``cargo --all-features``). Рёбра к необязательным зависимостям
    сохраняются в ``graph.optional``.
    """

    def __init__(self, index, all_features=False):
        """Создать источник поверх клиента :class:`CratesIndex`."""
        self._index = index
        self._all_features = all_features
        self._features = {}
        self._expanded = set()
        self._optional = set()
        self._changed = False

    def root(self, name, version):
        """Узел заданной версии пакета с выбранными возможностями."""
        release = self._index.release(name, version)
        package = Package(release.name, release.version)
        features = frozenset()
        if self._all_features:
            features = all_features(release)
        self._features[package] = (features, True)
        return package

    def build(self, root, reverse=False):
        """Построить граф повторными обходами DFS до стабилизации."""
        if reverse:
            raise RepositoryError("обратные зависимости crates.io "
                                  "не поддерживаются")
        while True:
            self._expanded.clear()
            self._optional.clear()
            self._changed = False
            graph = build_graph(root, self.dependencies)
            if not self._changed:
                graph.optional = set(self._optional)
                return graph

    def dependencies(self, package):
        """Прямые зависимости версии пакета с учётом возможностей."""
        self._expanded.add(package)
        release = self._index.release(package.name, package.version)
        features, use_default = self._features.get(
            package, (frozenset(), True))
        state = activate(release, features, use_default)
        selected = [dep for dep in release.deps if dep.is_normal and (
            not dep.optional or dep.key in state.enabled)]
        self._prefetch({dep.name for dep in selected})
        result, required = [], set()
        for dep in selected:
            child = self._resolve(dep)
            wanted = set(dep.features) | state.dep_features.get(dep.key, set())
            self._request(child, wanted, dep.default_features)
            if not dep.optional:
                required.add(child)
            if child not in result:
                result.append(child)
        self._optional.update(
            (package, child) for child in result if child not in required)
        return result

    def _resolve(self, dep):
        """Узел версии пакета, подходящей под требование зависимости."""
        release = self._index.resolve(dep.name, dep.req)
        return Package(release.name, release.version)

    def _request(self, package, features, use_default):
        """Объединить запрошенные возможности пакета с прежними."""
        old = self._features.get(package)
        old_features, old_default = old or (frozenset(), False)
        new = (old_features | features, old_default or use_default)
        if new != old:
            self._features[package] = new
            if package in self._expanded:
                self._changed = True

    def _prefetch(self, names):
        """Параллельно загрузить файлы индекса для пакетов ``names``."""
        with ThreadPoolExecutor(PREFETCH_WORKERS) as pool:
            for future in [pool.submit(self._index.releases, name)
                           for name in names]:
                future.exception()


def all_features(release):
    """Все возможности версии пакета, включая неявные optional."""
    optional = {dep.key for dep in release.deps if dep.optional}
    return frozenset(release.features) | optional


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

    def build(self, root, reverse=False):
        """Построить граф прямых или обратных зависимостей DFS."""
        neighbors = self.dependents if reverse else self.dependencies
        return build_graph(root, neighbors)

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
