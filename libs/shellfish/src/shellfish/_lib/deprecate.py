# -*- coding: utf-8 -*-
"""Deprecation helpers ~ NOT PUBLIC API"""

from __future__ import annotations

from functools import wraps
from inspect import signature
from typing import TYPE_CHECKING, ParamSpec, TypeVar
from warnings import warn

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ("deprecated_alias",)

_P = ParamSpec("_P")
_R = TypeVar("_R")


def deprecated_alias(
    target: Callable[_P, _R], *, msg: str | None = None
) -> Callable[_P, _R]:
    _warn_msg = f"use of deprecated alias which will be removed in a future release; use {target.__name__}() instead."  # ty: ignore[missing-attribute]

    @wraps(target)
    def _wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        warn(
            _warn_msg if msg is None else msg,
            DeprecationWarning,
            stacklevel=2,
        )
        return target(*args, **kwargs)

    # forward `help()` signature etc...
    try:
        _wrapper.__signature__ = signature(target)  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
    except (ValueError, TypeError):
        ...

    return _wrapper
