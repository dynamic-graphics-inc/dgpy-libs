# -*- coding: utf-8 -*-
r"""Minimal json `dumps`/`dumpb`/`loads` ~ NOT PUBLIC API

This file is kept identical in shellfish (`shellfish/_lib/jsonlib.py`) and
dgpy (`dgpy/_lib/jsonlib.py`), except for dgpy's license header: change one,
copy it to the other. It imports only the stdlib, pydantic and (optional)
orjson.

`dumps`/`dumpb`/`loads` use orjson if it is installed and stdlib json
otherwise. Each has its own fallback encoder (`_orjson_default` /
`_stdlib_default`) for what that library cannot serialize itself (pydantic
models, sets, bytes, paths, ...), so both give the same output, except:

- NaN/infinity: orjson writes `null` and cannot parse `NaN`; stdlib json
  reads and writes `NaN`/`Infinity`
- numpy (only with `numpy=True`): orjson raises on arrays it cannot serialize
  (non-contiguous, unsupported dtypes); stdlib converts them with `.tolist()`
- integers over 64 bits: orjson raises; stdlib json writes them

"""

from __future__ import annotations

import dataclasses
import json
import typing as t

from datetime import date, time
from json import JSONDecodeError
from pathlib import PurePath
from uuid import UUID

from pydantic import BaseModel

try:
    import orjson

    _HAS_ORJSON = True
except ImportError:  # pragma: no cover
    _HAS_ORJSON = False

if t.TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ("JSONDecodeError", "dumpb", "dumps", "loads")


# =============================================================================
# orjson
# =============================================================================


def _orjson_loads(string: bytes | str) -> t.Any:
    return orjson.loads(string)


def _orjson_default(obj: t.Any) -> t.Any:
    """Fallback encoder for what orjson does not serialize itself

    orjson handles dataclasses, datetime/date/time and uuid natively, and
    numpy with `numpy=True` (OPT_SERIALIZE_NUMPY).
    """
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    if isinstance(obj, set | frozenset):
        return list(obj)
    if isinstance(obj, bytes):
        return obj.decode()
    if isinstance(obj, PurePath):
        return str(obj)
    _emsg = f"Cannot encode obj as JSON: {obj!r}"
    raise TypeError(_emsg)


def _orjson_dumpb(
    data: t.Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[t.Any], t.Any] | None = None,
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


def _orjson_dumps(
    data: t.Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[t.Any], t.Any] | None = None,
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
    return _orjson_dumpb(
        data,
        fmt=fmt,
        pretty=pretty,
        sort_keys=sort_keys,
        append_newline=append_newline,
        numpy=numpy,
        default=default,
    ).decode()


# =============================================================================
# stdlib json
# =============================================================================


def _stdlib_loads(string: bytes | str) -> t.Any:
    return json.loads(string)


def _stdlib_default(obj: t.Any) -> t.Any:
    """Fallback encoder: what `_orjson_default` handles + what orjson does natively

    numpy is handled only with `numpy=True` (see `_stdlib_default_numpy`).
    """
    if isinstance(obj, BaseModel):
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


def _stdlib_default_numpy(obj: t.Any) -> t.Any:
    """`_stdlib_default` + numpy arrays/scalars (via `.tolist()`)"""
    import numpy as np

    if isinstance(obj, np.ndarray | np.generic):
        return obj.tolist()
    return _stdlib_default(obj)


_SEPARATORS_COMPACT = (",", ":")
_SEPARATORS_FMT = (",", ": ")


def _stdlib_dumps(
    data: t.Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[t.Any], t.Any] | None = None,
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
        default=default or (_stdlib_default_numpy if numpy else _stdlib_default),
    )
    return s + "\n" if append_newline else s


def _stdlib_dumpb(
    data: t.Any,
    *,
    fmt: bool = False,
    pretty: bool = False,
    sort_keys: bool = False,
    append_newline: bool = False,
    numpy: bool = False,
    default: Callable[[t.Any], t.Any] | None = None,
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
    return _stdlib_dumps(
        data,
        fmt=fmt,
        pretty=pretty,
        sort_keys=sort_keys,
        append_newline=append_newline,
        numpy=numpy,
        default=default,
    ).encode()


# =============================================================================
# public
# =============================================================================

if _HAS_ORJSON:
    dumps = _orjson_dumps
    dumpb = _orjson_dumpb
    _loads = _orjson_loads
else:  # pragma: no cover
    dumps = _stdlib_dumps
    dumpb = _stdlib_dumpb
    _loads = _stdlib_loads


def loads(string: bytes | str, *, jsonl: bool = False, ndjson: bool = False) -> t.Any:
    """Parse a json string/bytes

    Args:
        string: json string or bytes
        jsonl: Parse as json-lines; returns a list with one item per non-blank
            line
        ndjson: Same as `jsonl` (newline delimited json)

    Returns:
        The parsed data

    Raises:
        JSONDecodeError: If the string is not valid json (orjson's error is a
            subclass of it)

    """
    if jsonl or ndjson:
        return [_loads(line) for line in string.splitlines() if line.strip()]
    return _loads(string)
