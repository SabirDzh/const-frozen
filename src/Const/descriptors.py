from collections.abc import Callable
from typing import Any


class constproperty[T]:
    def __init__(self, func: Callable[[Any], T]) -> None:
        self.func = func

    def __get__(self, instance: Any, owner: type) -> T:
        return self.func(owner)
