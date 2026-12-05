# -*- coding: utf-8 -*-
"""orjson implementation of shellfish.JSON ~ NOT PUBLIC API"""

from __future__ import annotations

from pathlib import PurePath
from typing import TYPE_CHECKING, Any

import orjson

from shellfish._pydantic import is_pydantic_model

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ("dumpb", "dumps", "loads")


def loads(string: bytes | str) -> Any:
    return orjson.loads(string)


def _orjson_default(obj: Any) -> Any:
    """Fallback encoder for what orjson does not serialize itself

    orjson handles dataclasses, datetime/date/time and uuid natively, and
    numpy with `numpy=True` (OPT_SERIALIZE_NUMPY).
    """
    if is_pydantic_model(obj):
        return obj.model_dump()
    if isinstance(obj, set | frozenset):
        return list(obj)
    if isinstance(obj, bytes):
        return obj.decode()
    if isinstance(obj, PurePath):
        return str(obj)
    _emsg = f"Cannot encode obj as JSON: {obj!r}"
    raise TypeError(_emsg)


def dumpb(
    data: Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[Any], Any] | None = None,
) -> bytes:
    """Return the json bytes for `data`

    Args:
        data: Data to serialize
        fmt: Indent with 2 spaces (same as `pretty`)
        pretty: Indent with 2 spaces (same as `fmt`)
        sort_keys: Sort dictionary keys
        append_newline: Append a newline
        numpy: Encode numpy arrays/scalars with orjson's OPT_SERIALIZE_NUMPY,
            which still raises TypeError on non-contiguous arrays and
            unsupported dtypes; without it all numpy values raise TypeError
        default: Fallback encoder for objects json cannot serialize; replaces
            the built-in one, which handles pydantic models, sets, bytes and
            paths

    Returns:
        The json bytes

    Raises:
        TypeError: If `data` holds an object that neither the json library
            nor `default` can serialize

    """
    opt = orjson.OPT_NON_STR_KEYS
    if fmt or pretty:
        opt |= orjson.OPT_INDENT_2
    if sort_keys:
        opt |= orjson.OPT_SORT_KEYS
    if append_newline:
        opt |= orjson.OPT_APPEND_NEWLINE
    if numpy:
        opt |= orjson.OPT_SERIALIZE_NUMPY
    return orjson.dumps(data, option=opt, default=default or _orjson_default)


def dumps(
    data: Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[Any], Any] | None = None,
) -> str:
    """Return the json string for `data`

    Args:
        data: Data to serialize
        fmt: Indent with 2 spaces (same as `pretty`)
        pretty: Indent with 2 spaces (same as `fmt`)
        sort_keys: Sort dictionary keys
        append_newline: Append a newline
        numpy: Encode numpy arrays/scalars with orjson's OPT_SERIALIZE_NUMPY,
            which still raises TypeError on non-contiguous arrays and
            unsupported dtypes; without it all numpy values raise TypeError
        default: Fallback encoder for objects json cannot serialize; replaces
            the built-in one, which handles pydantic models, sets, bytes and
            paths

    Returns:
        The json string

    Raises:
        TypeError: If `data` holds an object that neither the json library
            nor `default` can serialize

    """
    return dumpb(
        data,
        fmt=fmt,
        pretty=pretty,
        sort_keys=sort_keys,
        append_newline=append_newline,
        numpy=numpy,
        default=default,
    ).decode()
