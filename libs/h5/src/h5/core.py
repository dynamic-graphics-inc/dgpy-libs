# -*- coding: utf-8 -*-
"""HDF5 functions, and utils, and generators, OH MY!"""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from os import PathLike
from typing import (
    TYPE_CHECKING,
    Any,
    TypeGuard,
    cast,
)

from h5py import (
    AttributeManager,
    Dataset,
    File,
    Group,
    __version__ as __h5py_version__,
    is_hdf5 as _is_hdf5,
)

from h5._deprecated import deprecated

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable, Iterator

    import numpy as np
    import numpy.typing as npt

    from h5._types import FsPath, H5pyAttributesDict


__all__ = (
    "AttributeManager",
    "File",
    "Group",
    "__h5py_version__",
    "as_h5py_obj",
    "attrs",
    "attrs_dict",
    "attrs_gen",
    "attrs_gen_from_fspath",
    "datasets",
    "datasets_dict",
    "datasets_gen",
    "datasets_gen_from_fspath",
    "datasets_keys_list",
    "fmt_h5_path",
    "groups",
    "groups_gen",
    "groups_gen_from_fspath",
    "groups_keys_list",
    "h5iter",
    "h5py_obj_attrs_gen",
    "h5py_obj_dataset_gen",
    "h5py_obj_gen",
    "h5py_obj_groups_gen",
    "h5py_obj_keys_gen",
    "is_dataset",
    "is_file",
    "is_fspath",
    "is_group",
    "is_group_like",
    "is_h5py_dataset",
    "is_h5py_file",
    "is_h5py_group",
    "is_hdf5",
    "items",
    "keys",
    "keys_list",
)


def is_fspath(path: Any) -> TypeGuard[FsPath]:
    return isinstance(path, str | PathLike)


def is_hdf5(path: FsPath) -> bool:
    """Check if a file is an HDF5 file"""
    return bool(_is_hdf5(str(path)))


def is_group(obj: Any) -> TypeGuard[Group]:
    """h5py.Group type guard (`h5py.File` is a `h5py.Group` too)"""
    return isinstance(obj, Group)


def is_file(obj: Any) -> TypeGuard[File]:
    """h5py.File type guard"""
    return isinstance(obj, File)


def is_dataset(obj: Any) -> TypeGuard[Dataset]:
    """h5py.Dataset type guard"""
    return isinstance(obj, Dataset)


@lru_cache(maxsize=128)
def _ensure_single_leading_slash(path: str) -> str:
    if path.startswith("/"):
        return _ensure_single_leading_slash(path.lstrip("/"))
    return f"/{path}"


@lru_cache(maxsize=128)
def fmt_h5_path(head: str, tail: str) -> str:
    """Format function for HDF5-path-strings

    Examples:
        >>> fmt_h5_path("foo", "bar")
        '/foo/bar'

    """
    return _ensure_single_leading_slash(f"{head}/{tail}")


def as_h5py_obj(obj: File | Group | FsPath) -> File | Group:
    """Convert a path or h5py object to an h5py object

    NOTE: a path is opened (read-only) and NOT closed; prefer `h5.File` as a
    context manager.
    """
    if is_group(obj):
        return obj
    return File(obj, "r")


@contextmanager
def _opened(h5_obj: FsPath | File | Group) -> Generator[File | Group]:
    """Yield the h5py object; a fspath is opened read-only (and closed after)"""
    if isinstance(h5_obj, str | PathLike):
        with File(h5_obj, "r") as f:
            yield f
    else:
        yield h5_obj


def _walk(
    obj: Group | Dataset, path: str, *, root: bool, ancestors: frozenset[Any]
) -> Iterator[tuple[str, Group | Dataset]]:
    """Pre-order walk; paths are the paths traversed (parent path + key)

    A group hard-linked at several paths is walked at each path (bdat files do
    this, e.g. `/attr/property/x` and `/spatial/x`); a link back to one of its
    own `ancestors` (a cycle, e.g. `f["loop"] = f`) is skipped
    """
    if isinstance(obj, Group):
        if obj.id in ancestors:
            return
        ancestors = ancestors | {obj.id}
    if root:
        yield path, obj
    if isinstance(obj, Group):
        for key, item in obj.items():
            yield from _walk(
                item, fmt_h5_path(path, key), root=True, ancestors=ancestors
            )


def h5py_obj_gen(
    h5py_obj: File | Group, h5_path: str = "", *, root: bool = True
) -> Iterable[tuple[str, Dataset | Group | File]]:
    """Recursive (h5-path, h5py-object) generator (pre-order)

    Args:
        h5py_obj: h5py file/group
        h5_path: path to start from (absolute, or relative to `h5py_obj`);
            defaults to `h5py_obj` itself
        root: if True, yield the starting object itself (Default value = True)

    Returns:
        Generator that yields tuples; (h5-path, h5py.Group | h5py.Dataset)

    """
    start = h5py_obj[h5_path] if h5_path else h5py_obj
    yield from _walk(start, str(start.name), root=root, ancestors=frozenset())


def h5py_obj_keys_gen(
    h5py_obj: File | Group, h5_path: str = "", *, root: bool = True
) -> Iterable[str]:
    """Recursive h5-path generator; see `h5py_obj_gen`"""
    for path, _obj in h5py_obj_gen(h5py_obj, h5_path, root=root):
        yield path


def h5py_obj_groups_gen(
    h5py_obj: File | Group, h5_path: str = "", *, root: bool = True
) -> Iterable[tuple[str, Group]]:
    """Recursive (h5-path, h5py.Group) generator; see `h5py_obj_gen`"""
    for path, obj in h5py_obj_gen(h5py_obj, h5_path, root=root):
        if isinstance(obj, Group):
            yield path, obj


def h5py_obj_attrs_gen(
    h5py_obj: File | Group, h5_path: str = "", *, root: bool = True
) -> Iterable[tuple[str, AttributeManager]]:
    """Recursive (h5-path, h5py.AttributeManager) generator; see `h5py_obj_gen`"""
    for path, obj in h5py_obj_gen(h5py_obj, h5_path, root=root):
        if obj is not None:  # h5py gives `None` for broken soft links
            yield path, obj.attrs


def h5py_obj_dataset_gen(
    h5py_obj: File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Recursive (h5-path, h5py.Dataset) generator; see `h5py_obj_gen`"""
    for path, obj in h5py_obj_gen(h5py_obj, h5_path):
        if isinstance(obj, Dataset):
            yield path, obj


def keys(h5_obj: FsPath | File | Group, h5_path: str = "") -> Iterable[str]:
    """Return a generator that yields all HDF5-paths"""
    with _opened(h5_obj) as h5py_obj:
        yield from h5py_obj_keys_gen(h5py_obj, h5_path=h5_path)


def items(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset | Group]]:
    """Return a generator that yields tuples with: (HDF5-path, Group | Dataset)"""
    with _opened(h5_obj) as h5py_obj:
        yield from h5py_obj_gen(h5py_obj, h5_path=h5_path)


def datasets(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Return a generator that yields tuples with: (HDF5-path, Dataset)"""
    with _opened(h5_obj) as h5py_obj:
        yield from h5py_obj_dataset_gen(h5py_obj, h5_path=h5_path)


def groups(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Group]]:
    """Return a generator that yields tuples with: (HDF5-path, h5py.Group)"""
    with _opened(h5_obj) as h5py_obj:
        yield from h5py_obj_groups_gen(h5py_obj, h5_path=h5_path)


def attrs(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, AttributeManager]]:
    """Return a generator that yields tuples with: (HDF5-path, HDF5-attr)"""
    with _opened(h5_obj) as h5py_obj:
        yield from h5py_obj_attrs_gen(h5py_obj, h5_path=h5_path)


def keys_list(h5py_obj: File | Group | FsPath) -> list[str]:
    """Return a list of all HDF5-paths"""
    return list(keys(h5py_obj))


def groups_keys_list(h5py_obj: File | Group | FsPath) -> list[str]:
    """Return a list of all group HDF5-paths"""
    return [path for path, _group in groups(h5py_obj)]


def datasets_keys_list(h5py_obj: File | Group | FsPath) -> list[str]:
    """Return a list of all dataset HDF5-paths"""
    return [path for path, _dataset in datasets(h5py_obj)]


def datasets_dict(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> dict[str, npt.NDArray[Any] | np.int8 | np.float64]:
    """Load all datasets into a dictionary: HDF5-path => dataset value

    Args:
        h5_obj: fspath to an HDF5 file, or an h5py file/group
        h5_path: path to start from; see `h5py_obj_gen`

    Returns:
        Dictionary with key => value pairs of HDF5-path => HDF5-dataset

    """
    with _opened(h5_obj) as h5py_obj:
        return {
            path: dataset[()]
            for path, dataset in h5py_obj_dataset_gen(h5py_obj, h5_path)
        }


def attrs_dict(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> dict[str, dict[str, str | npt.NDArray[Any] | int | float]]:
    """Load all attributes into a dictionary: HDF5-path => attrs-dict

    Args:
        h5_obj: fspath to an HDF5 file, or an h5py file/group
        h5_path: path to start from; see `h5py_obj_gen`

    Returns:
        Dictionary with key => value pairs of HDF5-path => attributes

    """
    with _opened(h5_obj) as h5py_obj:
        return {
            k: cast("H5pyAttributesDict", {**v})
            for k, v in h5py_obj_attrs_gen(h5py_obj, h5_path=h5_path)
        }


# -----------------------------------------------------------------------------
# DEPRECATED
# -----------------------------------------------------------------------------


@deprecated("h5.is_h5py_group is deprecated; use h5.is_group")
def is_h5py_group(obj: Any) -> TypeGuard[Group]:
    """h5py.Group type guard (deprecated; use `h5.is_group`)"""
    return is_group(obj)


@deprecated("h5.is_h5py_file is deprecated; use h5.is_file")
def is_h5py_file(obj: Any) -> TypeGuard[File]:
    """h5py.File type guard (deprecated; use `h5.is_file`)"""
    return is_file(obj)


@deprecated("h5.is_h5py_dataset is deprecated; use h5.is_dataset")
def is_h5py_dataset(obj: Any) -> TypeGuard[Dataset]:
    """h5py.Dataset type guard (deprecated; use `h5.is_dataset`)"""
    return is_dataset(obj)


@deprecated("h5.is_group_like is deprecated; use h5.is_group")
def is_group_like(obj: Any) -> TypeGuard[Group]:
    """Same as `h5.is_group` (deprecated); `h5py.File` subclasses `h5py.Group`"""
    return is_group(obj)


@deprecated("h5.h5iter is deprecated; use h5.items")
def h5iter(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset | Group]]:
    """Alias for `h5.items` (deprecated)"""
    return items(h5_obj, h5_path)


@deprecated("h5.datasets_gen is deprecated; use h5.datasets")
def datasets_gen(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Alias for `h5.datasets` (deprecated)"""
    return datasets(h5_obj, h5_path)


@deprecated("h5.groups_gen is deprecated; use h5.groups")
def groups_gen(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Group]]:
    """Alias for `h5.groups` (deprecated)"""
    return groups(h5_obj, h5_path)


@deprecated("h5.attrs_gen is deprecated; use h5.attrs")
def attrs_gen(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, AttributeManager]]:
    """Alias for `h5.attrs` (deprecated)"""
    return attrs(h5_obj, h5_path)


@deprecated("h5.datasets_gen_from_fspath is deprecated; use h5.datasets")
def datasets_gen_from_fspath(
    fspath: FsPath, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Alias for `h5.datasets` (deprecated)"""
    return datasets(fspath, h5_path)


@deprecated("h5.groups_gen_from_fspath is deprecated; use h5.groups")
def groups_gen_from_fspath(
    fspath: FsPath, h5_path: str = ""
) -> Iterable[tuple[str, Group]]:
    """Alias for `h5.groups` (deprecated)"""
    return groups(fspath, h5_path)


@deprecated("h5.attrs_gen_from_fspath is deprecated; use h5.attrs")
def attrs_gen_from_fspath(
    fspath: FsPath, h5_path: str = ""
) -> Iterable[tuple[str, AttributeManager]]:
    """Alias for `h5.attrs` (deprecated)"""
    return attrs(fspath, h5_path)
