# -*- coding: utf-8 -*-
"""flatten, flatten_strings, and exhaust, copied from listless 0.4.x"""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING, Any, TypeVar, cast

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

_T = TypeVar("_T")


def flatten(*args: _T | Iterable[_T]) -> Iterator[_T]:
    """Flatten nested lists and tuples to one flat iterator

    Examples:
        >>> list(flatten("cmd", ["uno", "dos", "tres"]))
        ['cmd', 'uno', 'dos', 'tres']
        >>> list(flatten("cmd", ["uno", "dos", "tres", ["4444", "five", 123]]))
        ['cmd', 'uno', 'dos', 'tres', '4444', 'five', 123]
        >>> list(flatten("cmd", ("uno", ("dos",)), "tres"))
        ['cmd', 'uno', 'dos', 'tres']

    """
    for arg in args:
        if isinstance(arg, list | tuple):
            yield from flatten(*arg)
        else:
            yield cast("_T", arg)


def flatten_strings(*args: Any) -> Iterator[str]:
    """Flatten nested lists and tuples to one iterator of strings

    Examples:
        >>> list(flatten_strings("cmd", ["uno", "dos", "tres"]))
        ['cmd', 'uno', 'dos', 'tres']
        >>> list(flatten_strings("cmd", ["uno", "dos", "tres", ["4444", "five", 123]]))
        ['cmd', 'uno', 'dos', 'tres', '4444', 'five', '123']

    """
    return (str(arg) for arg in flatten(*args))


def exhaust(iterable: Iterable[Any]) -> None:
    """Consume an iterable and discard its values

    Examples:
        >>> seen = []
        >>> exhaust(seen.append(i) for i in range(3))
        >>> seen
        [0, 1, 2]

    """
    deque(iterable, maxlen=0)
