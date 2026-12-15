from types import MappingProxyType
from typing import Any


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze(item) for item in value)
    if isinstance(value, tuple):
        return tuple(_freeze(item) for item in value)
    return value


class ConstMeta(type):
    def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]):
        frozen_namespace = {}
        for attr_name, attr_value in namespace.items():
            if attr_name.startswith("__") and attr_name.endswith("__"):
                frozen_namespace[attr_name] = attr_value
            else:
                frozen_namespace[attr_name] = _freeze(attr_value)

        return super().__new__(mcs, name, bases, frozen_namespace)

    def __setattr__(cls, name: str, value: Any, /) -> None:
        raise AttributeError(f"{cls.__name__} immutable")

    def __delattr__(cls, name: str, /) -> None:
        raise AttributeError(f"{cls.__name__} immutable")

    def __call__(cls, *args: Any, **kwds: Any) -> None:
        raise TypeError(f"{cls.__name__} immutable")

    def as_dict(cls) -> dict[str, Any]:
        result = {}

        for base in reversed(cls.__mro__):
            if base in (object, Const):
                continue
            for attr_name in base.__dict__:
                if attr_name.startswith("__") and attr_name.endswith("__"):
                    continue

                value = getattr(cls, attr_name)

                if not callable(value):
                    result[attr_name] = value

        return result


class Const(metaclass=ConstMeta):
    pass
