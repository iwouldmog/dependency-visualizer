"""Разбор версий пакетов в формате SemVer 2.0."""

import re
from dataclasses import dataclass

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


FULL_PARTS = 3
WILDCARDS = ("*", "x", "X")
COMPARATOR_RE = re.compile(
    r"(\^|~|=|>=|<=|>|<)?\s*"
    r"(\d+|[*xX])(?:\.(\d+|[*xX]))?(?:\.(\d+|[*xX]))?"
    r"(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?")


@dataclass(frozen=True)
class Comparator:
    """Одно условие требования: интервал допустимых версий.

    Границы — ключи :func:`version_key` или None (без ограничения).
    ``base`` — версия X.Y.Z условия с предрелизом (иначе None).
    """

    low: tuple = None
    low_inclusive: bool = True
    high: tuple = None
    high_inclusive: bool = False
    base: tuple = None

    def contains(self, key):
        """Попадает ли ключ версии в интервал."""
        return (_above(key, self.low, self.low_inclusive)
                and _above(self.high, key, self.high_inclusive))


def _above(upper, lower, inclusive):
    """``upper`` > ``lower`` (или равно при ``inclusive``); None — ∞."""
    if upper is None or lower is None:
        return True
    return upper > lower or (inclusive and upper == lower)


def parse_requirement(text):
    """Разобрать требование Cargo (``^1.2``, ``>=1, <2``, ``*``...).

    Возвращает список Comparator; версия подходит, если удовлетворяет
    всем условиям. При ошибке возбуждается ValueError.
    """
    comparators = []
    for part in text.split(","):
        match = COMPARATOR_RE.fullmatch(part.strip())
        if match is None:
            raise ValueError(f"некорректное требование версии: {text!r}")
        comparators.append(_make_comparator(*match.groups()))
    return comparators


def _make_comparator(op, *groups):
    """Построить Comparator из оператора и частей версии."""
    *parts, pre = groups
    nums = _numbers(parts)
    if not nums:
        return Comparator()
    exact = _release_key(nums, pre or "")
    base = tuple(nums) if pre and len(nums) == FULL_PARTS else None
    has_wildcard = any(part in WILDCARDS for part in parts)
    if has_wildcard and op in (None, "^", "="):
        op = "="
    builder = _BUILDERS[op or "^"]
    return Comparator(**builder(nums, exact), base=base)


def _numbers(parts):
    """Числовые части версии до первой подстановки ``*`` или пропуска."""
    nums = []
    for item in parts:
        if item is None or item in WILDCARDS:
            break
        nums.append(int(item))
    return nums


def _release_key(nums, pre):
    """Ключ версии, дополненной нулями до X.Y.Z."""
    full = list(nums) + [0] * (FULL_PARTS - len(nums))
    text = ".".join(map(str, full)) + (f"-{pre}" if pre else "")
    return version_key(text)


def _bump(nums, index):
    """Ключ версии: часть ``index`` увеличена, младшие обнулены."""
    bumped = list(nums[:index]) + [nums[index] + 1]
    return _release_key(bumped, "")


def _caret(nums, exact):
    """``^X.Y.Z``: не меняется старшая ненулевая часть."""
    index = next((i for i, n in enumerate(nums) if n), len(nums) - 1)
    return {"low": exact, "high": _bump(nums, index)}


def _tilde(nums, exact):
    """``~X.Y.Z``: меняется только патч (``~X`` — минор)."""
    index = min(len(nums), FULL_PARTS - 1) - 1
    return {"low": exact, "high": _bump(nums, index)}


def _exact(nums, exact):
    """``=X.Y.Z`` — ровно версия, ``=X.Y`` — любой патч."""
    if len(nums) == FULL_PARTS:
        return {"low": exact, "high": exact, "high_inclusive": True}
    return {"low": exact, "high": _bump(nums, len(nums) - 1)}


def _greater(nums, exact):
    """``>X.Y.Z`` — строго больше; ``>X.Y`` — от X.(Y+1).0."""
    if len(nums) == FULL_PARTS:
        return {"low": exact, "low_inclusive": False}
    return {"low": _bump(nums, len(nums) - 1)}


def _less_equal(nums, exact):
    """``<=X.Y.Z`` — не больше; ``<=X.Y`` — меньше X.(Y+1).0."""
    if len(nums) == FULL_PARTS:
        return {"high": exact, "high_inclusive": True}
    return {"high": _bump(nums, len(nums) - 1)}


_BUILDERS = {
    "^": _caret,
    "~": _tilde,
    "=": _exact,
    ">": _greater,
    ">=": lambda nums, exact: {"low": exact},
    "<": lambda nums, exact: {"high": exact},
    "<=": _less_equal,
}


def matches(requirement, version):
    """Удовлетворяет ли версия требованию (списку Comparator).

    Предрелиз подходит, только если в требовании есть условие
    с предрелизом той же версии X.Y.Z (правило Cargo).
    """
    major, minor, patch, pre = parse_version(version)
    if pre and all(c.base != (major, minor, patch) for c in requirement):
        return False
    key = version_key(version)
    return all(c.contains(key) for c in requirement)
