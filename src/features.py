"""Вычисление включённых возможностей (features) пакета Cargo.

Возможности определяют, какие необязательные (optional) зависимости
пакета включены и какие возможности запрошены у зависимостей.
Поддерживаемый синтаксис элементов таблицы ``[features]``:

* ``name`` — включить другую возможность пакета;
* ``dep:x`` — включить необязательную зависимость ``x``;
* ``x/f`` — включить зависимость ``x`` и её возможность ``f``;
* ``x?/f`` — возможность ``f`` у ``x``, только если ``x`` включена.

Необязательная зависимость ``x`` без записи в таблице считается
неявной возможностью с тем же именем.
"""

from dataclasses import dataclass, field

DEFAULT_FEATURE = "default"
DEP_PREFIX = "dep:"
WEAK_MARK = "?"


@dataclass
class Activation:
    """Результат вычисления возможностей одной версии пакета.

    ``enabled`` — имена включённых необязательных зависимостей;
    ``dep_features`` — имя зависимости -> запрошенные возможности.
    """

    enabled: set = field(default_factory=set)
    dep_features: dict = field(default_factory=dict)
    weak: list = field(default_factory=list)

    def request(self, alias, feature):
        """Запросить возможность ``feature`` у зависимости ``alias``."""
        self.dep_features.setdefault(alias, set()).add(feature)


def activate(release, features, use_default):
    """Вычислить Activation для версии пакета ``release``.

    ``features`` — явно запрошенные возможности, ``use_default`` —
    включать ли возможность ``default``.
    """
    table = release.features
    optional = {dep.key for dep in release.deps if dep.optional}
    pending = list(features)
    if use_default and DEFAULT_FEATURE in table:
        pending.append(DEFAULT_FEATURE)
    state = Activation()
    _expand(pending, table, optional, state)
    for alias, feature in state.weak:
        if alias in state.enabled or alias not in optional:
            state.request(alias, feature)
    return state


def _expand(pending, table, optional, state):
    """Обработать возможности из ``pending`` и всё, что они включают."""
    seen = set()
    while pending:
        feature = pending.pop()
        if feature in seen:
            continue
        seen.add(feature)
        if feature in table:
            for item in table[feature]:
                pending.extend(_apply_item(item, state))
        elif feature in optional:
            state.enabled.add(feature)


def _apply_item(item, state):
    """Применить элемент таблицы, вернуть возможности для обработки."""
    if item.startswith(DEP_PREFIX):
        state.enabled.add(item[len(DEP_PREFIX):])
        return []
    alias, sep, feature = item.partition("/")
    if not sep:
        return [item]
    if alias.endswith(WEAK_MARK):
        state.weak.append((alias[:-1], feature))
        return []
    state.enabled.add(alias)
    state.request(alias, feature)
    return []
