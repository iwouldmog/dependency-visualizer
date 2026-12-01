"""Получение данных о пакетах Cargo из sparse-индекса crates.io.

Формат индекса: для каждого пакета по адресу ``<URL>/<путь>`` лежит
текстовый файл, в котором каждая строка — JSON-описание одной версии
пакета со списком зависимостей ``deps``.
"""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from errors import RepositoryError
from semver import (LATEST, is_prerelease, is_valid_version, matches,
                    parse_requirement, version_key)

USER_AGENT = "depviz/1.0 (educational dependency visualizer)"
TIMEOUT_SECONDS = 30
HTTP_NOT_FOUND = 404
SHORT_NAME_DIRS = {1: "1", 2: "2"}
THREE_LETTER_NAME = 3
NORMAL_KIND = "normal"


@dataclass(frozen=True)
class Dependency:
    """Зависимость одной версии пакета."""

    name: str
    req: str
    kind: str = NORMAL_KIND
    optional: bool = False
    target: str = ""
    alias: str = ""
    features: tuple = ()
    default_features: bool = True

    @property
    def key(self):
        """Имя зависимости в Cargo.toml (псевдоним или имя пакета)."""
        return self.alias or self.name

    @property
    def is_normal(self):
        """Зависимость времени выполнения (не dev и не build)."""
        return self.kind == NORMAL_KIND

    @property
    def is_required(self):
        """Обязательная зависимость времени выполнения."""
        return self.is_normal and not self.optional

    def describe(self):
        """Строка вида ``name req [kind, optional]``."""
        marks = [self.kind] if self.kind != NORMAL_KIND else []
        if self.optional:
            marks.append("optional")
        if self.target:
            marks.append(self.target)
        suffix = f" [{', '.join(marks)}]" if marks else ""
        return f"{self.name} {self.req}{suffix}"


@dataclass(frozen=True)
class Release:
    """Опубликованная версия пакета."""

    name: str
    version: str
    yanked: bool
    deps: tuple
    features: dict = field(default_factory=dict, hash=False)


def index_path(name):
    """Путь к файлу пакета в индексе по правилам crates.io."""
    name = name.lower()
    size = len(name)
    if size in SHORT_NAME_DIRS:
        return f"{SHORT_NAME_DIRS[size]}/{name}"
    if size == THREE_LETTER_NAME:
        return f"3/{name[0]}/{name}"
    return f"{name[:2]}/{name[2:4]}/{name}"


def http_get(url):
    """Загрузить текст по URL, ошибки превратить в RepositoryError."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == HTTP_NOT_FOUND:
            raise RepositoryError(f"не найдено в репозитории: {url}") from None
        raise RepositoryError(f"HTTP {error.code}: {url}") from None
    except (urllib.error.URLError, OSError) as error:
        reason = getattr(error, "reason", error)
        raise RepositoryError(f"нет доступа к {url}: {reason}") from None


def parse_dependency(data):
    """Создать Dependency из JSON-описания зависимости в индексе."""
    return Dependency(
        name=data.get("package") or data["name"],
        req=data["req"],
        kind=data.get("kind") or NORMAL_KIND,
        optional=bool(data.get("optional")),
        target=data.get("target") or "",
        alias=data["name"] if data.get("package") else "",
        features=tuple(data.get("features") or ()),
        default_features=data.get("default_features", True))


def parse_release(data):
    """Создать Release из JSON-описания версии пакета в индексе."""
    deps = tuple(parse_dependency(d) for d in data.get("deps", ()))
    features = dict(data.get("features") or {})
    features.update(data.get("features2") or {})
    return Release(data["name"], data["vers"], bool(data.get("yanked")),
                   deps, features)


def parse_index_file(text):
    """Разобрать файл индекса в список Release."""
    releases = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
            release = parse_release(data)
            if is_valid_version(release.version):
                releases.append(release)
        except (ValueError, KeyError, TypeError) as error:
            raise RepositoryError(
                f"ошибка формата индекса в строке {number}: {error}") from None
    return releases


class CratesIndex:
    """Клиент sparse-индекса пакетов Cargo с кэшированием в памяти."""

    def __init__(self, base_url, fetch=None):
        """Создать клиент для индекса по адресу ``base_url``.

        ``fetch(url) -> str`` — функция загрузки (по умолчанию HTTP).
        """
        self._base_url = base_url.rstrip("/")
        self._fetch = fetch or http_get
        self._cache = {}

    def releases(self, name):
        """Все версии пакета ``name`` из индекса."""
        key = name.lower()
        if key not in self._cache:
            text = self._fetch(f"{self._base_url}/{index_path(name)}")
            self._cache[key] = parse_index_file(text)
        return self._cache[key]

    def release(self, name, version=LATEST):
        """Версия ``version`` пакета (``latest`` — последняя)."""
        releases = self.releases(name)
        if version == LATEST:
            return latest_release(name, releases)
        for release in releases:
            if release.version == version:
                return release
        raise RepositoryError(f"у пакета {name} нет версии {version}")

    def resolve(self, name, req):
        """Старшая неотозванная версия пакета, подходящая под ``req``."""
        try:
            requirement = parse_requirement(req)
        except ValueError as error:
            raise RepositoryError(f"{name}: {error}") from None
        suitable = [r for r in self.releases(name)
                    if not r.yanked and matches(requirement, r.version)]
        if not suitable:
            raise RepositoryError(f"нет версии {name}, подходящей под {req}")
        return max(suitable, key=lambda r: version_key(r.version))


def latest_release(name, releases):
    """Последняя не отозванная стабильная версия (иначе — любая)."""
    alive = [r for r in releases if not r.yanked]
    stable = [r for r in alive if not is_prerelease(r.version)]
    candidates = stable or alive
    if not candidates:
        raise RepositoryError(f"у пакета {name} нет доступных версий")
    return max(candidates, key=lambda r: version_key(r.version))
