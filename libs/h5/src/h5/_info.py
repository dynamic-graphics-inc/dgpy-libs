# -*- coding: utf-8 -*-
"""h5._info ~ Info objs!"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from itertools import chain
from os import path
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Literal,
    TypedDict,
    TypeVar,
    cast,
    overload,
)

import h5py
import numpy as np

if TYPE_CHECKING:
    import builtins

    from collections.abc import Iterable, Iterator

    from h5._types import H5pyCompression

__all__ = (
    "H5ABC",
    "DatasetInfo",
    "DatasetInfoDict",
    "FileInfo",
    "FileInfoDict",
    "FileInfoDumpDict",
    "GroupInfo",
    "GroupInfoDict",
    "GroupInfoDumpDict",
    "GroupLikeInfo",
    "H5Mixin",
    "h5py_obj_info",
    "info",
)

_T = TypeVar("_T")


class DatasetInfoDict(TypedDict):
    h5type: Literal["dataset"]
    attrs: dict[str, Any]
    key: str
    shape: tuple[int, ...]
    ndim: int
    dtype: str
    dtype_str: str
    size: int | None
    nbytes: int
    compression: H5pyCompression | None
    compression_opts: tuple[int, int] | int | None
    maxshape: tuple[int, ...] | None
    chunks: tuple[int, ...] | None


class GroupInfoDict(TypedDict):
    h5type: Literal["group"]
    key: str
    groups: dict[str, GroupInfoDict]
    attrs: dict[str, Any]
    datasets: dict[str, DatasetInfoDict]


class FileInfoDict(TypedDict):
    h5type: Literal["file"]
    fspath: str
    fssize: int
    key: str
    groups: dict[str, GroupInfoDict]
    attrs: dict[str, Any]
    datasets: dict[str, DatasetInfoDict]


class GroupInfoDumpDict(TypedDict):
    h5type: Literal["group"]
    key: str
    groups: list[str]
    attrs: dict[str, Any]
    datasets: list[str]


class FileInfoDumpDict(TypedDict):
    h5type: Literal["file"]
    fspath: str
    fssize: int
    key: str
    groups: list[str]
    attrs: dict[str, Any]
    datasets: list[str]


class H5ABC(ABC):
    key: str

    @abstractmethod
    def dict(self) -> Any: ...

    # abstyract prop
    @property
    @abstractmethod
    def name(self) -> str:
        return self.key


class H5Mixin(H5ABC):
    attrs: dict[str, Any]

    def attributes_unnumpy(self) -> dict[str, Any]:
        return {
            k: v.tolist() if isinstance(v, np.ndarray) else v
            for k, v in self.attrs.items()
        }

    def __init__(self, key: str) -> None:
        self.key = key

    @property
    def name(self) -> str:
        return self.key

    @name.setter
    def name(self, value: str) -> None:
        self.key = value

    @property
    def basename(self) -> str:
        return path.basename(self.key)

    @property
    def dirname(self) -> str:
        return path.dirname(self.key)


@dataclass
class DatasetInfo(H5Mixin):
    key: str
    attrs: builtins.dict[str, Any]
    shape: tuple[int, ...]
    ndim: int
    dtype: str
    dtype_str: str
    size: int | None
    nbytes: int
    h5type: Literal["dataset"] = "dataset"
    compression: H5pyCompression | None = None
    compression_opts: tuple[int, int] | int | None = None
    maxshape: tuple[int, ...] | None = None
    chunks: tuple[int, ...] | None = None

    def dict(self, *, attributes: bool = True) -> DatasetInfoDict:
        return {
            "h5type": self.h5type,
            "attrs": self.attrs if attributes else {},
            "key": self.key,
            "shape": self.shape,
            "ndim": self.ndim,
            "dtype": self.dtype,
            "dtype_str": self.dtype_str,
            "size": self.size,
            "nbytes": self.nbytes,
            "compression": self.compression,
            "compression_opts": self.compression_opts,
            "maxshape": self.maxshape,
            "chunks": self.chunks,
        }

    def dump(self, *, attributes: bool = True) -> DatasetInfoDict:
        return self.dict(attributes=attributes)

    @classmethod
    def from_h5py_dataset(cls, h5py_dataset: h5py.Dataset) -> DatasetInfo:
        return cls(
            h5type="dataset",
            attrs=dict(h5py_dataset.attrs),
            key=str(h5py_dataset.name),
            size=h5py_dataset.size,
            shape=h5py_dataset.shape,
            ndim=h5py_dataset.ndim,
            dtype=str(h5py_dataset.dtype),
            dtype_str=h5py_dataset.dtype.str,
            nbytes=h5py_dataset.nbytes,
            compression=h5py_dataset.compression,
            compression_opts=h5py_dataset.compression_opts,
            maxshape=cast("tuple[int, ...] | None", h5py_dataset.maxshape),
            chunks=h5py_dataset.chunks,
        )


@dataclass
class GroupLikeInfo(H5Mixin):
    groups: dict[str, GroupInfo]
    attrs: dict[str, Any]
    datasets: dict[str, DatasetInfo]

    def __contains__(self, item: str) -> bool:
        return item in self.groups or item in self.datasets

    def __len__(self) -> int:
        return len(self.groups) + len(self.datasets)

    def __getitem__(self, item: str) -> GroupInfo | DatasetInfo:
        if item in self.groups:
            return self.groups[item]
        if item in self.datasets:
            return self.datasets[item]
        _emsg = f"{item} not found in {self.key}"
        raise KeyError(_emsg)

    @overload
    def get(self, item: str) -> GroupInfo | DatasetInfo | None: ...
    @overload
    def get(self, item: str, default: _T) -> GroupInfo | DatasetInfo | _T: ...
    def get(self, item: str, default: object = None) -> object:
        """Return the group/dataset for `item`, or `default` (like `Mapping.get`)"""
        try:
            return self[item]
        except KeyError:
            return default

    def _set_dataset(self, key: str, value: DatasetInfo) -> None:
        if key in self.groups:
            _emsg = f"{key} already exists as a group"
            raise KeyError(_emsg)
        self.datasets[key] = value

    def _set_group(self, key: str, value: GroupInfo) -> None:
        if key in self.datasets:
            _emsg = f"{key} already exists as a dataset"
            raise KeyError(_emsg)
        self.groups[key] = value

    def __setitem__(self, key: str, value: GroupInfo | DatasetInfo) -> None:
        if isinstance(value, GroupInfo):
            return self._set_group(key, value)
        if isinstance(value, DatasetInfo):
            return self._set_dataset(key, value)
        valid_class_names = (GroupInfo.__name__, DatasetInfo.__name__)
        raise TypeError(
            " ".join((
                f"Can't set {key} to {value} of type {type(value)};",
                f"must be one of {valid_class_names}",
            ))
        )

    def iter(self, *, groups: bool = True, datasets: bool = True) -> Iterable[str]:
        if groups and datasets:
            return chain(self.groups.keys(), self.datasets.keys())
        if groups and not datasets:
            return self.groups.keys()
        if not groups and datasets:
            return self.datasets.keys()
        raise ValueError("Must set either groups or datasets to True")

    def __iter__(self) -> Iterator[str]:
        yield from self.iter()

    def keys(self, *, datasets: bool = True, groups: bool = True) -> Iterable[str]:
        if datasets:
            yield from self.datasets.keys()
        if groups:
            yield from self.groups.keys()


@dataclass
class GroupInfo(GroupLikeInfo):
    key: str
    h5type: Literal["group"]

    def dict(
        self, *, attributes: bool = True, datasets: bool = True, groups: bool = True
    ) -> GroupInfoDict:
        return {
            "h5type": self.h5type,
            "key": self.key,
            "groups": (
                {
                    k: v.dict(attributes=attributes, datasets=datasets, groups=groups)
                    for k, v in self.groups.items()
                }
                if groups
                else {}
            ),
            "attrs": self.attrs if attributes else {},
            "datasets": (
                {
                    k: v.dict(
                        attributes=attributes,
                    )
                    for k, v in self.datasets.items()
                }
                if datasets
                else {}
            ),
        }

    def dump(self, *, attributes: bool = True) -> GroupInfoDumpDict:
        return {
            "h5type": self.h5type,
            "key": self.key,
            "attrs": self.attrs if attributes else {},
            "groups": [k.key for k in self.groups.values()],
            "datasets": [k.name for k in self.datasets.values()],
        }

    def dump_gen(
        self, *, attributes: bool = True
    ) -> Iterable[GroupInfoDumpDict | DatasetInfoDict]:
        yield self.dump(attributes=attributes)
        for group in self.groups.values():
            yield from group.dump_gen(attributes=attributes)
        for dataset in self.datasets.values():
            yield dataset.dump(attributes=attributes)

    @classmethod
    def from_h5py_group(cls, h5py_group: h5py.Group) -> GroupInfo:
        groups, datasets = _children_info(h5py_group, frozenset({h5py_group.id}))
        attrs = dict(h5py_group.attrs)
        key = str(h5py_group.name)
        return cls(
            h5type="group", key=key, groups=groups, attrs=attrs, datasets=datasets
        )

    @classmethod
    def from_fspath(cls, fspath: str) -> GroupInfo:
        with h5py.File(fspath, "r") as f:
            return cls.from_h5py_group(f)

    def items(
        self, *, datasets: bool = True, groups: bool = True
    ) -> Iterable[tuple[str, DatasetInfo | GroupInfo]]:
        if datasets:
            yield from self.datasets.items()
        if groups:
            yield from self.groups.items()


@dataclass
class FileInfo(GroupLikeInfo):
    fspath: str
    fssize: int
    key: str
    groups: builtins.dict[str, GroupInfo]
    attrs: builtins.dict[str, Any]
    datasets: builtins.dict[str, DatasetInfo]
    h5type: Literal["file"]

    @property
    def basename(self) -> str:
        return path.basename(self.fspath)

    @property
    def dirname(self) -> str:
        return path.dirname(self.fspath)

    def dict(
        self, *, attributes: bool = True, datasets: bool = True, groups: bool = True
    ) -> FileInfoDict:
        return {
            "h5type": self.h5type,
            "fspath": self.fspath,
            "fssize": self.fssize,
            "key": self.key,
            "groups": (
                {
                    k: v.dict(attributes=attributes, datasets=datasets, groups=groups)
                    for k, v in self.groups.items()
                }
                if groups
                else {}
            ),
            "attrs": self.attrs if attributes else {},
            "datasets": (
                {k: v.dict(attributes=attributes) for k, v in self.datasets.items()}
                if datasets
                else {}
            ),
        }

    @classmethod
    def from_h5py_file(cls, h5py_group: h5py.File) -> FileInfo:
        """Return `FileInfo` from `h5py.File` object"""
        groups, datasets = _children_info(h5py_group, frozenset({h5py_group.id}))
        attrs = dict(h5py_group.attrs)
        key = str(h5py_group.name)
        # safe for in-mem file like
        fssize = h5py_group.file.id.get_filesize()
        return cls(
            h5type="file",
            key=key,
            groups=groups,
            attrs=attrs,
            datasets=datasets,
            fspath=h5py_group.file.filename,
            fssize=fssize,
        )

    @classmethod
    def from_fspath(cls, fspath: str) -> FileInfo:
        with h5py.File(fspath, "r") as f:
            return cls.from_h5py_file(f)

    def dump(self, *, attributes: bool = True) -> FileInfoDumpDict:
        return {
            "h5type": self.h5type,
            "fspath": self.fspath,
            "fssize": self.fssize,
            "key": self.key,
            "attrs": self.attrs if attributes else {},
            "groups": [k.key for k in self.groups.values()],
            "datasets": [k.name for k in self.datasets.values()],
        }

    def values(
        self, *, datasets: bool = True, groups: bool = True
    ) -> Iterable[DatasetInfo | GroupInfo | FileInfo]:
        yield self
        if datasets:
            yield from self.datasets.values()
        if groups:
            yield from self.groups.values()

    def items(
        self,
        *,
        datasets: bool = True,
        groups: bool = True,
    ) -> Iterable[tuple[str, FileInfo | DatasetInfo | GroupInfo]]:
        if datasets:
            yield from ((val.key, val) for val in self.datasets.values())
        if groups:
            yield from ((val.key, val) for val in self.groups.values())

    def dump_gen(
        self, *, attributes: bool = True
    ) -> Iterable[FileInfoDumpDict | GroupInfoDumpDict | DatasetInfoDict]:
        yield self.dump(attributes=attributes)
        for group in self.groups.values():
            yield from group.dump_gen(attributes=attributes)
        for dataset in self.datasets.values():
            yield dataset.dump(attributes=attributes)


def _children_info(
    h5py_group: h5py.Group, ancestors: frozenset[Any]
) -> tuple[dict[str, GroupInfo], dict[str, DatasetInfo]]:
    """Info for a group's child groups and datasets (recursively)

    Skipped: links back to one of the group's `ancestors` (cycles, e.g.
    `f["loop"] = f`), dangling/unresolvable links (`None`) and named datatypes;
    a group hard-linked at several paths is included at each path
    """
    groups: dict[str, GroupInfo] = {}
    datasets: dict[str, DatasetInfo] = {}
    for key, value in h5py_group.items():
        if isinstance(value, h5py.Group):
            if value.id in ancestors:
                continue
            sub_groups, sub_datasets = _children_info(value, ancestors | {value.id})
            groups[key] = GroupInfo(
                h5type="group",
                key=str(value.name),
                groups=sub_groups,
                attrs=dict(value.attrs),
                datasets=sub_datasets,
            )
        elif isinstance(value, h5py.Dataset):
            datasets[key] = DatasetInfo.from_h5py_dataset(value)
        elif value is not None and not isinstance(value, h5py.Datatype):
            # unreachable
            _emsg = f"Unknown type: {type(value)}"  # pragma: no cover
            raise TypeError(_emsg)  # pragma: no cover
    return groups, datasets


def h5py_obj_info(
    obj: h5py.Group | h5py.Dataset | h5py.File,
) -> GroupInfo | DatasetInfo | FileInfo:
    # `h5py.File` subclasses `h5py.Group`, so check it first
    if isinstance(obj, h5py.File):
        return FileInfo.from_h5py_file(obj)
    if isinstance(obj, h5py.Group):
        return GroupInfo.from_h5py_group(obj)
    if isinstance(obj, h5py.Dataset):
        return DatasetInfo.from_h5py_dataset(obj)
    _emsg = f"Unknown type: {type(obj)}"
    raise TypeError(_emsg)


# h5py ships no type info (mypy sees its classes as `Any`), so only the
# path case can be narrowed
@overload
def info(file: str | Path) -> FileInfo: ...
@overload
def info(
    file: h5py.File | h5py.Group | h5py.Dataset,
) -> GroupInfo | DatasetInfo | FileInfo: ...
def info(
    file: str | Path | h5py.File | h5py.Group | h5py.Dataset,
) -> GroupInfo | DatasetInfo | FileInfo:
    if isinstance(file, str | Path):
        return FileInfo.from_fspath(str(file))
    return h5py_obj_info(file)
