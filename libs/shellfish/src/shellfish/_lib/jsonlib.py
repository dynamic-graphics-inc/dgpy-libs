# -*- coding: utf-8 -*-
r"""Implementation of `shellfish.JSON` (import that, not this module)

`dumps`/`dumpb` come from `shellfish._lib.json_orjson` if orjson is installed
and from `shellfish._lib.json_stdlib` otherwise. Each has its own fallback
encoder (`_orjson_default`/`_json_default`) for what that library cannot
serialize itself (pydantic models, sets, bytes, paths, ...), so both give the
same output for the types dgpy and shellfish use, except:

- NaN/infinity: orjson writes `null` and cannot parse `NaN`; stdlib json
  reads and writes `NaN`/`Infinity`
- numpy (only with `numpy=True`): orjson raises on arrays it cannot serialize
  (non-contiguous, unsupported dtypes); stdlib converts them with `.tolist()`
- integers over 64 bits: orjson raises; stdlib json writes them

Examples:
    >>> from shellfish import JSON
    >>> JSON.dumps({"b": 1, "a": [1, 2]}, sort_keys=True)
    '{"a":[1,2],"b":1}'
    >>> JSON.loads(b'{"a": 1}\n{"a": 2}\n', jsonl=True)
    [{'a': 1}, {'a': 2}]

"""

from __future__ import annotations

from json import JSONDecodeError
from typing import Any

try:
    from shellfish._lib.json_orjson import dumpb, dumps, loads as _loads
except ImportError:  # pragma: no cover
    from shellfish._lib.json_stdlib import dumpb, dumps, loads as _loads

__all__ = ("JSONDecodeError", "dumpb", "dumps", "loads")


def loads(string: bytes | str, *, jsonl: bool = False, ndjson: bool = False) -> Any:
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
