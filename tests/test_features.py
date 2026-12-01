"""Тесты вычисления возможностей (features) пакета."""

import unittest

from crates_index import Dependency, Release
from features import activate


def release(features, *optional):
    """Версия пакета с таблицей возможностей и optional-зависимостями."""
    deps = [Dependency(name, "*", optional=True) for name in optional]
    deps.append(Dependency("core", "*"))
    return Release("x", "1.0.0", False, tuple(deps), features)


class ActivateTest(unittest.TestCase):
    """Проверки функции :func:`activate`."""

    def test_default(self):
        """default включает возможности и неявную возможность-зависимость."""
        rel = release({"default": ["std"], "std": ["log"]}, "log", "serde")
        self.assertEqual(activate(rel, set(), True).enabled, {"log"})
        self.assertEqual(activate(rel, set(), False).enabled, set())

    def test_requested(self):
        """Явно запрошенная возможность без default."""
        rel = release({"default": [], "json": ["dep:serde"]}, "serde")
        self.assertEqual(activate(rel, {"json"}, False).enabled, {"serde"})

    def test_dep_feature(self):
        """``x/f`` включает зависимость и её возможность."""
        rel = release({"default": ["serde/std", "core/alloc"]}, "serde")
        state = activate(rel, set(), True)
        self.assertIn("serde", state.enabled)
        self.assertEqual(state.dep_features,
                         {"serde": {"std"}, "core": {"alloc"}})

    def test_weak(self):
        """``x?/f`` не включает зависимость сама по себе."""
        rel = release({"default": ["serde?/std"], "s": ["dep:serde"]},
                      "serde")
        self.assertEqual(activate(rel, set(), True).dep_features, {})
        state = activate(rel, {"s"}, True)
        self.assertEqual(state.dep_features, {"serde": {"std"}})

    def test_recursive_features(self):
        """Взаимные ссылки возможностей не зацикливают вычисление."""
        rel = release({"a": ["b"], "b": ["a", "dep:log"]}, "log")
        self.assertEqual(activate(rel, {"a"}, False).enabled, {"log"})


if __name__ == "__main__":
    unittest.main()
