# -*- coding: utf-8 -*-
"""Legacy (deprecated) aliases"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from h5._deprecated import deprecated
from h5.core import attrs, attrs_dict, datasets, datasets_dict

if TYPE_CHECKING:
    from collections.abc import Iterable

    import numpy as np
    import numpy.typing as npt

    from h5py import AttributeManager, Dataset, File, Group

    from h5._types import FsPath, H5pyAttributesDict

__all__ = (
    "h5_attrs_dict",
    "h5_attrs_gen",
    "h5_attrs_gen_from_fspath",
    "h5_datasets_dict",
    "h5_datasets_gen",
    "h5_datasets_gen_from_fspath",
)


@deprecated("h5.h5_attrs_dict is deprecated; use h5.attrs_dict")
def h5_attrs_dict(fspath: str, h5_path: str = "") -> dict[str, H5pyAttributesDict]:
    """Alias for h5.attrs_dict"""
    return attrs_dict(h5_obj=fspath, h5_path=h5_path)


@deprecated("h5.h5_datasets_dict is deprecated; use h5.datasets_dict")
def h5_datasets_dict(
    fspath: str, h5_path: str = ""
) -> dict[str, npt.NDArray[Any] | np.int8 | np.float64]:
    """Alias for h5.datasets_dict"""
    return datasets_dict(h5_obj=fspath, h5_path=h5_path)


@deprecated("h5.h5_attrs_gen is deprecated; use h5.attrs")
def h5_attrs_gen(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, AttributeManager]]:
    """Alias for h5.attrs"""
    return attrs(h5_obj, h5_path)


@deprecated("h5.h5_attrs_gen_from_fspath is deprecated; use h5.attrs")
def h5_attrs_gen_from_fspath(
    fspath: FsPath, h5_path: str = ""
) -> Iterable[tuple[str, AttributeManager]]:
    """Alias for h5.attrs"""
    return attrs(fspath, h5_path)


@deprecated("h5.h5_datasets_gen_from_fspath is deprecated; use h5.datasets")
def h5_datasets_gen_from_fspath(
    fspath: str, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Alias for h5.datasets"""
    return datasets(fspath, h5_path)


@deprecated("h5.h5_datasets_gen is deprecated; use h5.datasets")
def h5_datasets_gen(
    h5_obj: FsPath | File | Group, h5_path: str = ""
) -> Iterable[tuple[str, Dataset]]:
    """Alias for h5.datasets"""
    return datasets(h5_obj, h5_path)
