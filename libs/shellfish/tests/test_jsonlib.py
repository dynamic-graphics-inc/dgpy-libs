# -*- coding: utf-8 -*-
from __future__ import annotations

import dataclasses
import importlib.util
import json as pyjson
import math

from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple
from uuid import UUID

import pytest

from pydantic import BaseModel

from shellfish._lib import jsonlib

if TYPE_CHECKING:
    from collections.abc import Callable

_HAS_ORJSON = importlib.util.find_spec("orjson") is not None


class _Impl(NamedTuple):
    dumps: Callable[..., str]
    dumpb: Callable[..., bytes]
    loads: Callable[[bytes | str], Any]


@pytest.fixture(
    params=[
        pytest.param("json", id="json"),
        pytest.param(
            "orjson",
            id="orjson",
            marks=pytest.mark.skipif(not _HAS_ORJSON, reason="orjson not installed"),
        ),
    ]
)
def impl(request: pytest.FixtureRequest) -> _Impl:
    if request.param == "orjson":
        return _Impl(
            jsonlib._orjson_dumps, jsonlib._orjson_dumpb, jsonlib._orjson_loads
        )
    return _Impl(jsonlib._stdlib_dumps, jsonlib._stdlib_dumpb, jsonlib._stdlib_loads)


@dataclasses.dataclass
class _Point:
    x: int
    y: int


class _Model(BaseModel):
    path: Path
    tags: set[str]


class _Outer(BaseModel):
    inner: _Model
    n: int = 1


def test_public_api_uses_orjson_if_installed() -> None:
    if _HAS_ORJSON:
        assert jsonlib.dumps is jsonlib._orjson_dumps
        assert jsonlib.dumpb is jsonlib._orjson_dumpb
    else:
        assert jsonlib.dumps is jsonlib._stdlib_dumps
        assert jsonlib.dumpb is jsonlib._stdlib_dumpb


def test_dumps(impl: _Impl) -> None:
    data = {"b": 1, "a": [1, 2]}
    assert impl.dumps(data) == '{"b":1,"a":[1,2]}'
    assert impl.dumps(data, sort_keys=True) == '{"a":[1,2],"b":1}'
    assert impl.dumps(data, fmt=True) == pyjson.dumps(data, indent=2)
    assert impl.dumps(data, pretty=True) == pyjson.dumps(data, indent=2)
    assert impl.dumps(data, append_newline=True) == '{"b":1,"a":[1,2]}\n'
    assert impl.dumpb(data) == b'{"b":1,"a":[1,2]}'


def test_non_str_keys(impl: _Impl) -> None:
    assert impl.dumps({1: "a", 2.5: "b"}) == '{"1":"a","2.5":"b"}'


def test_default_encoder(impl: _Impl) -> None:
    uid = UUID(int=1)
    data = {
        "path": Path("a"),
        "uuid": uid,
        "date": date(2026, 12, 4),
        "datetime": datetime(2026, 12, 4, 1, 2, 3),  # ruff: ignore[call-datetime-without-tzinfo]
        "set": {1},
        "bytes": b"abc",
        "dataclass": _Point(1, 2),
        "model": _Outer(inner=_Model(path=Path("p"), tags={"t"})),
    }
    expected = {
        "path": "a",
        "uuid": str(uid),
        "date": "2026-12-04",
        "datetime": "2026-12-04T01:02:03",
        "set": [1],
        "bytes": "abc",
        "dataclass": {"x": 1, "y": 2},
        "model": {"inner": {"path": "p", "tags": ["t"]}, "n": 1},
    }
    assert impl.loads(impl.dumps(data)) == expected
    # dgpy's to_json methods forward `default=None`: must keep the fallback
    assert impl.loads(impl.dumps(data, default=None)) == expected
    assert impl.loads(impl.dumpb(data, default=None)) == expected


def test_custom_default(impl: _Impl) -> None:
    assert impl.dumps(object(), default=lambda _o: "custom") == '"custom"'
    with pytest.raises(TypeError):
        impl.dumps(object())


def test_numpy_needs_flag(impl: _Impl) -> None:
    np = pytest.importorskip("numpy")
    for value in (np.arange(3), np.float32(1.5), np.int64(2)):
        with pytest.raises(TypeError):
            impl.dumps(value)


def test_numpy(impl: _Impl) -> None:
    np = pytest.importorskip("numpy")
    data = {
        "arr": np.arange(3),
        "f": np.float32(1.5),
        "i": np.int64(2),
    }
    assert impl.loads(impl.dumps(data, numpy=True)) == {
        "arr": [0, 1, 2],
        "f": 1.5,
        "i": 2,
    }


def test_nan() -> None:
    """The one known difference between the implementations"""
    assert math.isnan(jsonlib._stdlib_loads(jsonlib._stdlib_dumps(float("nan"))))
    if _HAS_ORJSON:
        assert jsonlib._orjson_dumps(float("nan")) == "null"


def test_loads() -> None:
    assert jsonlib.loads('{"a": 1}') == {"a": 1}
    assert jsonlib.loads(b'{"a": 1}') == {"a": 1}
    assert jsonlib.loads('{"a": 1}\n\n{"a": 2}\n', jsonl=True) == [{"a": 1}, {"a": 2}]
    assert jsonlib.loads(b'{"a": 1}\n{"a": 2}', ndjson=True) == [{"a": 1}, {"a": 2}]
    with pytest.raises(jsonlib.JSONDecodeError):
        jsonlib.loads("{not json")


async def test_write_json_numpy(tmp_path: Path) -> None:
    np = pytest.importorskip("numpy")
    from shellfish import fs

    data = {"arr": np.arange(3), "i": np.int64(2)}
    expected = {"arr": [0, 1, 2], "i": 2}
    sync_fspath = tmp_path / "sync.json"
    async_fspath = tmp_path / "async.json"
    fs.write_json(sync_fspath, data, numpy=True)
    await fs.write_json_async(async_fspath, data, numpy=True)
    assert fs.read_json(sync_fspath) == expected
    assert await fs.read_json_async(async_fspath) == expected
    with pytest.raises(TypeError):
        fs.write_json(sync_fspath, data)
    with pytest.raises(TypeError):
        await fs.write_json_async(async_fspath, data)
