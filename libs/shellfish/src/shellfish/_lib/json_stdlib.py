# -*- coding: utf-8 -*-
"""stdlib json implementation of shellfish.JSON ~ NOT PUBLIC API"""

from __future__ import annotations

import dataclasses
import json

from datetime import date, time
from pathlib import PurePath
from typing import TYPE_CHECKING, Any
from uuid import UUID

from shellfish._pydantic import is_pydantic_model

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ("dumpb", "dumps", "loads")


def loads(string: bytes | str) -> Any:
    return json.loads(string)


def _json_default(obj: Any) -> Any:
    """Fallback encoder: what orjson's encoder handles + what orjson does natively

    numpy is handled only with `numpy=True` (see `_json_default_numpy`).
    """
    if is_pydantic_model(obj):
        return obj.model_dump()
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.asdict(obj)
    if isinstance(obj, date | time):
        return obj.isoformat()
    if isinstance(obj, set | frozenset):
        return list(obj)
    if isinstance(obj, bytes):
        return obj.decode()
    if isinstance(obj, PurePath | UUID):
        return str(obj)
    _emsg = f"Cannot encode obj as JSON: {obj!r}"
    raise TypeError(_emsg)


def _json_default_numpy(obj: Any) -> Any:
    """`_json_default` + numpy arrays/scalars (via `.tolist()`)"""
    import numpy as np

    if isinstance(obj, np.ndarray | np.generic):
        return obj.tolist()
    return _json_default(obj)


_SEPARATORS_COMPACT = (",", ":")
_SEPARATORS_FMT = (",", ": ")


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
        numpy: Encode numpy arrays/scalars (via `.tolist()`); without it numpy
            values raise TypeError
        default: Fallback encoder for objects json cannot serialize; replaces
            the built-in one, which handles pydantic models, sets, bytes, paths,
            dataclasses, dates/times and uuids

    Returns:
        The json string

    Raises:
        TypeError: If `data` holds an object that neither the json library
            nor `default` can serialize

    """
    indent = 2 if fmt or pretty else None
    s = json.dumps(
        data,
        indent=indent,
        separators=_SEPARATORS_FMT if indent else _SEPARATORS_COMPACT,
        sort_keys=sort_keys,
        default=default or (_json_default_numpy if numpy else _json_default),
    )
    return s + "\n" if append_newline else s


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
        numpy: Encode numpy arrays/scalars (via `.tolist()`); without it numpy
            values raise TypeError
        default: Fallback encoder for objects json cannot serialize; replaces
            the built-in one, which handles pydantic models, sets, bytes, paths,
            dataclasses, dates/times and uuids

    Returns:
        The json bytes

    Raises:
        TypeError: If `data` holds an object that neither the json library
            nor `default` can serialize

    """
    return dumps(
        data,
        fmt=fmt,
        pretty=pretty,
        sort_keys=sort_keys,
        append_newline=append_newline,
        numpy=numpy,
        default=default,
    ).encode()
