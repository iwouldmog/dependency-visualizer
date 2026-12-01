"""Разбор версий пакетов в формате SemVer 2.0."""

import re

from errors import ConfigError

LATEST = "latest"

VERSION_RE = re.compile(
    r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?")


def is_valid_version(text):
    """Проверить, что ``text`` — корректная версия SemVer."""
    return VERSION_RE.fullmatch(text) is not None


def parse_version(text):
    """Разобрать версию в кортеж ``(major, minor, patch, pre)``.

    ``pre`` — строка предрелиза или пустая строка. Метаданные сборки
    (``+...``) отбрасываются. При ошибке возбуждается ConfigError.
    """
    match = VERSION_RE.fullmatch(text)
    if match is None:
        raise ConfigError(f"некорректная версия: {text!r}")
    major, minor, patch, pre = match.groups()
    return int(major), int(minor), int(patch), pre or ""


def version_key(text):
    """Ключ сортировки версий: релиз старше своих предрелизов."""
    major, minor, patch, pre = parse_version(text)
    return major, minor, patch, not pre, _pre_key(pre)


def _pre_key(pre):
    """Ключ сравнения строки предрелиза по правилам SemVer."""
    parts = []
    for item in pre.split(".") if pre else ():
        if item.isdigit():
            parts.append((0, int(item), ""))
        else:
            parts.append((1, 0, item))
    return tuple(parts)


def is_prerelease(text):
    """Проверить, является ли версия предрелизом."""
    return bool(parse_version(text)[3])
