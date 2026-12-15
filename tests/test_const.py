"""Тесты библиотеки Const: заморозка, неизменяемость и constproperty."""

import unittest
from types import MappingProxyType

from Const import Const, ConstMeta, constproperty


class TestFreeze(unittest.TestCase):
    def test_dict_becomes_mapping_proxy_recursively(self) -> None:
        class settings(Const):
            DATA = {"a": [1, 2], "b": {"c": {3}}, "d": (4, 5)}

        self.assertIsInstance(settings.DATA, MappingProxyType)
        self.assertEqual(settings.DATA["a"], (1, 2))
        self.assertIsInstance(settings.DATA["a"], tuple)
        self.assertIsInstance(settings.DATA["b"], MappingProxyType)
        self.assertEqual(settings.DATA["b"]["c"], frozenset({3}))
        self.assertIsInstance(settings.DATA["b"]["c"], frozenset)
        self.assertIsInstance(settings.DATA["d"], tuple)

        with self.assertRaises(TypeError):
            settings.DATA["x"] = 1  # type: ignore[index]

    def test_list_set_tuple_are_frozen(self) -> None:
        class data(Const):
            LIST = [1, [2, 3]]
            SET = {1, 2}
            TUPLE = ({"x": [1]},)

        self.assertEqual(data.LIST, (1, (2, 3)))
        self.assertIsInstance(data.LIST, tuple)
        self.assertIsInstance(data.SET, frozenset)
        self.assertIsInstance(data.TUPLE[0], MappingProxyType)
        self.assertEqual(data.TUPLE[0]["x"], (1,))

    def test_scalars_and_dunders_unchanged(self) -> None:
        class data(Const):
            """Docstring."""

            NUMBER = 42
            TEXT = "hello"
            FLAG = True

        self.assertEqual(data.NUMBER, 42)
        self.assertEqual(data.TEXT, "hello")
        self.assertIs(data.FLAG, True)
        self.assertEqual(data.__doc__, "Docstring.")


class TestImmutability(unittest.TestCase):
    def test_cannot_set_or_delete_class_attributes(self) -> None:
        class config(Const):
            PORT = 8080

        with self.assertRaisesRegex(AttributeError, "config immutable"):
            config.PORT = 9090  # type: ignore[misc]

        with self.assertRaisesRegex(AttributeError, "config immutable"):
            config.NEW = 1  # type: ignore[attr-defined]

        with self.assertRaisesRegex(AttributeError, "config immutable"):
            del config.PORT  # type: ignore[misc]

        self.assertEqual(config.PORT, 8080)

    def test_cannot_instantiate(self) -> None:
        class config(Const):
            PORT = 8080

        with self.assertRaisesRegex(TypeError, "config immutable"):
            config()

        with self.assertRaisesRegex(TypeError, "Const immutable"):
            Const()

    def test_subclass_is_also_immutable(self) -> None:
        class Base(Const):
            A = 1

        class Child(Base):
            B = 2

        self.assertEqual(Child.A, 1)
        self.assertEqual(Child.B, 2)
        with self.assertRaises(AttributeError):
            Child.A = 10  # type: ignore[misc]

    def test_custom_mutable_object_is_not_frozen(self) -> None:
        class Box:
            def __init__(self) -> None:
                self.items = []

        class holder(Const):
            BOX = Box()

        holder.BOX.items.append(1)
        self.assertEqual(holder.BOX.items, [1])


class TestConstProperty(unittest.TestCase):
    def test_computed_property_on_const_class(self) -> None:
        class config(Const):
            HOST = "localhost"
            PORT = 8080

            @constproperty
            def get_url(cls) -> str:
                return f"http://{cls.HOST}:{cls.PORT}"

        self.assertEqual(config.get_url, "http://localhost:8080")
        self.assertIsInstance(config.__dict__["get_url"], constproperty)

    def test_property_sees_subclass_override(self) -> None:
        class Base(Const):
            NAME = "base"

            @constproperty
            def upper_name(cls) -> str:
                return cls.NAME.upper()

        class Child(Base):
            NAME = "child"

        self.assertEqual(Base.upper_name, "BASE")
        self.assertEqual(Child.upper_name, "CHILD")

    def test_property_recomputed_on_each_access(self) -> None:
        calls = []

        class counter:
            @constproperty
            def value(cls) -> int:
                calls.append(1)
                return len(calls)

        self.assertEqual(counter.value, 1)
        self.assertEqual(counter.value, 2)
        self.assertEqual(len(calls), 2)

    def test_works_on_plain_class_with_instance(self) -> None:
        class Plain:
            @constproperty
            def kind(cls) -> str:
                return cls.__name__

        self.assertEqual(Plain.kind, "Plain")
        self.assertEqual(Plain().kind, "Plain")


class TestAsDict(unittest.TestCase):
    def test_as_dict_collects_inherited_constants_and_properties(self) -> None:
        class Base(Const):
            HOST = "localhost"

            def method(self) -> None:
                raise AssertionError("must not be called")

        class config(Base):
            PORT = 8080

            @constproperty
            def get_url(cls) -> str:
                return f"http://{cls.HOST}:{cls.PORT}"

        result = config.as_dict()
        self.assertEqual(
            result,
            {"HOST": "localhost", "PORT": 8080, "get_url": "http://localhost:8080"},
        )
        self.assertNotIn("__module__", result)
        self.assertNotIn("method", result)

    def test_as_dict_overrides_base_values_and_skips_callables(self) -> None:
        class Base(Const):
            X = 1
            Y = 2

        class Child(Base):
            X = 10

            def helper(cls) -> int:
                return cls.X

        result = Child.as_dict()
        self.assertEqual(result["X"], 10)
        self.assertEqual(result["Y"], 2)
        self.assertNotIn("helper", result)

    def test_as_dict_returns_new_dict_each_time(self) -> None:
        class config(Const):
            PORT = 8080

        first = config.as_dict()
        second = config.as_dict()
        self.assertIsNot(first, second)
        first["PORT"] = 1
        self.assertEqual(second["PORT"], 8080)


class TestPublicApi(unittest.TestCase):
    def test_exports(self) -> None:
        import Const

        self.assertTrue(issubclass(Const.ConstMeta, type))
        self.assertEqual(set(Const.__all__), {"Const", "ConstMeta", "constproperty"})
        self.assertIsInstance(Const.constproperty(lambda cls: 1), Const.constproperty)

    def test_docstrings_present(self) -> None:
        import Const as pkg
        from Const import Const, core, descriptors

        for obj in (
            pkg,
            Const,
            pkg.ConstMeta,
            pkg.constproperty,
            descriptors.constproperty.__init__,
            descriptors.constproperty.__get__,
            core.ConstMeta.__new__,
            core.ConstMeta.__setattr__,
            core.ConstMeta.__delattr__,
            core.ConstMeta.__call__,
            core.ConstMeta.as_dict,
            core._freeze,
        ):
            self.assertTrue(obj.__doc__, f"missing docstring for {obj!r}")


if __name__ == "__main__":
    unittest.main()
