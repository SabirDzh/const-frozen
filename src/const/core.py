"""Core of the ``Const`` library: immutable constant classes.

This module implements the :class:`ConstMeta` metaclass and the base
:class:`Const` class. Classes using ``ConstMeta``:

* freeze nested standard mutable containers (``dict``, ``list``, ``set``,
  ``tuple``) at class creation time;
* forbid modifying or deleting attributes after class creation;
* forbid creating instances;
* expose :meth:`ConstMeta.as_dict` to retrieve all class constants as a
  dictionary.
"""

from types import MappingProxyType
from typing import Any


def _freeze(value: Any) -> Any:
    """Recursively freeze nested built-in collections.

    The function converts mutable built-in collections to immutable
    equivalents so that constants cannot be changed through nested
    structures. Conversions are applied recursively to all elements:

    * ``dict`` -> :class:`types.MappingProxyType` (read-only mapping;
      its values are frozen recursively);
    * ``list`` -> ``tuple`` (items are frozen recursively);
    * ``set`` -> ``frozenset`` (items are frozen recursively);
    * ``tuple`` -> ``tuple`` (items are frozen recursively);
    * all other values are returned unchanged.

    Args:
        value: Any value to freeze.

    Returns:
        The frozen value. ``dict`` becomes ``MappingProxyType``,
        ``list`` and ``tuple`` become ``tuple``, ``set`` becomes
        ``frozenset``, and values of other types are returned as-is.

    Notes:
        * The function does not copy or freeze instances of user-defined
          classes, ``bytearray``, ``array.array``, or other mutable
          types not listed above. Such objects remain mutable.
        * Cyclic references are not supported and cause a
          :class:`RecursionError`.
        * Dictionary keys are not frozen because they must already be
          hashable; only values are frozen.
    """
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
    """Metaclass for immutable constant classes.

    When a class is created, ``ConstMeta`` freezes all non-dunder
    attributes in the class namespace with :func:`_freeze` and then
    forbids:

    * changing class attributes (``config.PORT = 9090``);
    * deleting class attributes (``del config.PORT``);
    * creating instances of the class (``config()``).

    Dunder attributes (names like ``__name__``, ``__doc__``,
    ``__module__``) are not frozen and are passed to ``type.__new__``
    unchanged; otherwise Python could not construct the class.

    Notes:
        * These restrictions protect against accidental modification;
          they are not a cryptographic or process-level security
          boundary. In Python the protection can be bypassed via
          ``type.__setattr__(config, "PORT", 9090)`` or by mutating an
          object that :func:`_freeze` did not freeze.
        * The metaclass is inherited by all subclasses of ``Const``, so
          all of them are immutable as well.
    """

    def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]):
        """Create a class with a frozen namespace.

        Args:
            mcs: The metaclass itself (``ConstMeta`` or a subclass).
            name: Name of the class being created.
            bases: Tuple of base classes.
            namespace: Class namespace prepared by Python.

        Returns:
            A new class created via ``type.__new__`` in which every
            non-dunder attribute is replaced with the result of
            :func:`_freeze`.

        Notes:
            Dunder attributes (``__module__``, ``__qualname__``,
            ``__doc__``, ``__classcell__``, ``__annotations__``, etc.)
            are copied without freezing so that class creation, closures,
            and annotations keep working.
        """
        frozen_namespace = {}
        for attr_name, attr_value in namespace.items():
            if attr_name.startswith("__") and attr_name.endswith("__"):
                frozen_namespace[attr_name] = attr_value
            else:
                frozen_namespace[attr_name] = _freeze(attr_value)

        return super().__new__(mcs, name, bases, frozen_namespace)

    def __setattr__(cls, name: str, value: Any, /) -> None:
        """Forbid modifying or adding class attributes.

        Args:
            cls: The class whose attribute is being changed.
            name: Attribute name.
            value: New attribute value.

        Raises:
            AttributeError: Always, with the message ``"<Name> immutable"``.
        """
        raise AttributeError(f"{cls.__name__} immutable")

    def __delattr__(cls, name: str, /) -> None:
        """Forbid deleting class attributes.

        Args:
            cls: The class whose attribute is being deleted.
            name: Name of the attribute being deleted.

        Raises:
            AttributeError: Always, with the message ``"<Name> immutable"``.
        """
        raise AttributeError(f"{cls.__name__} immutable")

    def __call__(cls, *args: Any, **kwds: Any) -> None:
        """Forbid creating instances of a constant class.

        Args:
            cls: The class being called.
            *args: Positional call arguments (ignored).
            **kwds: Keyword call arguments (ignored).

        Raises:
            TypeError: Always, with the message ``"<Name> immutable"``.

        Notes:
            The return type is declared as ``None`` because the method
            never returns. ``*args`` and ``**kwds`` are accepted only to
            intercept any form of ``config(...)`` call.
        """
        raise TypeError(f"{cls.__name__} immutable")

    def as_dict(cls) -> dict[str, Any]:
        """Collect all constants of the class and its ancestors into a dict.

        The method walks the class MRO in reverse order (from the most
        basic classes to the class itself), skipping ``object`` and
        ``Const``. For every non-dunder attribute the value is read via
        ``getattr(cls, ...)``, so computed
        :class:`~const.descriptors.constproperty` properties are included
        already evaluated. Callable values (methods, including inherited
        ones) are skipped.

        Returns:
            A new dictionary ``{attribute_name: value}``. Later classes
            in the MRO overwrite values of same-named attributes from base
            classes. Nested values remain frozen objects
            (``MappingProxyType``, ``tuple``, ``frozenset``) and are not
            copied into mutable types.

        Notes:
            * The method is available on the class itself
              (``config.as_dict()``) and on subclasses.
            * If a class declares a ``constproperty`` whose computation
              has side effects, those side effects occur on every call to
              ``as_dict()``.
            * Callable objects stored as constant values (for example, a
              function saved as an attribute) are not included in the
              result.
        """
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
    """Base class for declaring immutable constants.

    Subclasses of ``Const`` automatically receive the :class:`ConstMeta`
    metaclass, so their attributes are frozen at class creation time and
    attempts to modify the class or instantiate it raise errors.

    Notes:
        * ``Const`` itself is not meant to be instantiated: calling
          ``Const()`` also raises :class:`TypeError`.
        * Inheritance is allowed: a subclass may add new constants or
          override a ``constproperty``. Modifying already-created classes
          is still forbidden.
    """
    pass
