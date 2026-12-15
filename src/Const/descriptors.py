"""Descriptors for computed constant properties.

This module provides :class:`constproperty`, a read-only descriptor that
allows computed, read-only attributes to be declared on ``Const`` classes.
The value is recomputed on every attribute access.
"""

from collections.abc import Callable
from typing import Any


class constproperty[T]:
    """Read-only descriptor for a computed class property.

    The descriptor wraps a function that receives the owning class and
    returns the value of the property. The value is not cached and is
    recomputed on every access, so it always reflects the current state
    of the class (for example, other constants or overrides in
    subclasses).

    The class is parameterized by the return type ``T``. Static type
    checkers infer ``T`` from the annotation of the decorated function,
    so accessing a property backed by a function annotated with ``-> str``
    has type ``str`` rather than ``Any``.

    Notes:
        * The descriptor does not implement ``__set__`` or ``__delete__``,
          so writes are blocked by :class:`~Const.core.ConstMeta`, which
          forbids changing class attributes.
        * When accessed through an instance of a regular (non-``Const``)
          class, the wrapped function still receives the owning class
          ``owner`` rather than the instance. This is intentional because
          ``Const`` classes cannot be instantiated.
        * Values are not cached. If computation is expensive, store the
          result in a regular class attribute at class definition time.
    """

    def __init__(self, func: Callable[[Any], T]) -> None:
        """Store the function that computes the property value.

        Args:
            func: A callable (usually a function defined inside a class
                body) that receives the owning class and returns the
                property value of type ``T``. It is normally used as a
                decorator::

                    @constproperty
                    def get_url(cls) -> str:
                        ...
        """
        self.func = func

    def __get__(self, instance: Any, owner: type) -> T:
        """Compute and return the property value.

        Python calls this method when the attribute is read either from
        the class or from an instance (if the descriptor is used on a
        regular class). In both cases ``owner`` — the owning class — is
        passed to ``func``.

        Args:
            instance: The instance through which the attribute was
                requested, or ``None`` when accessed through the class.
                It is unused because the value depends only on the class.
            owner: The class where the descriptor is defined (or a
                subclass through which the attribute was requested). It
                is passed to ``func``.

        Returns:
            The result of calling ``self.func(owner)``, of type ``T``.
        """
        return self.func(owner)
