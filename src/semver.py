"""Разбор версий пакетов в формате SemVer 2.0."""

import re

from errors import ConfigError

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
