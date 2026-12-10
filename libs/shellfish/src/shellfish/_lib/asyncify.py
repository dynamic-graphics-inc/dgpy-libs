# -*- coding: utf-8 -*-
"""Async helper (replaces `asyncify` and `aiopen`) ~ NOT PUBLIC API"""

from __future__ import annotations

import asyncio
import typing as t

from functools import wraps

if t.TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

__all__ = ("asyncify",)

_P = t.ParamSpec("_P")
_T = t.TypeVar("_T")


def asyncify(funk: t.Callable[_P, _T]) -> Callable[_P, Coroutine[t.Any, t.Any, _T]]:
    """Return an async version of `funk` that runs it in a worker thread"""

    @wraps(funk)
    async def _async_funk(*args: _P.args, **kwargs: _P.kwargs) -> _T:
        return await asyncio.to_thread(funk, *args, **kwargs)

    return _async_funk
