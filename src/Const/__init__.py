"""Const — immutable constant classes and computed const properties.

Public API of the package:

* :class:`Const` — base class for declaring immutable constants;
* :class:`ConstMeta` — metaclass that provides freezing and forbids
  modification and instantiation;
* :class:`constproperty` — read-only descriptor for computed properties.
"""

from .core import Const, ConstMeta
from .descriptors import constproperty

__all__ = [
    "Const",
    "ConstMeta",
    "constproperty",
]
