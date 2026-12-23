from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pytest

import h5

from h5._info import (
    DatasetInfo,
    DatasetInfoDict,
    FileInfo,
    FileInfoDumpDict,
    GroupInfo,
    GroupInfoDumpDict,
)
from h5.testing import make_test_hdf5_file

if TYPE_CHECKING:
    from pathlib import Path
    from typing import TypeAlias

    _H5DumpDict: TypeAlias = FileInfoDumpDict | GroupInfoDumpDict | DatasetInfoDict

array = np.array

h5_test_file_info = FileInfo(
    groups={
        "a_subgroup": GroupInfo(
            groups={
                "aa_subsubgroup": GroupInfo(
                    groups={},
                    attrs={"aa_subsubgroup_attr": "aa_subsubgroup_attr_value"},
                    datasets={
                        "aa_subsubgroup_dataset": DatasetInfo(
                            key="/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset",
                            attrs={
                                "aa_subsubgroup_dataset_attr": "aa_subsubgroup_dataset_attr_value"
                            },
                            shape=(2, 5),
                            ndim=2,
                            dtype="int64",
                            dtype_str="<i8",
                            size=10,
                            nbytes=80,
                            h5type="dataset",
                            compression=None,
                            compression_opts=None,
                            maxshape=(2, 5),
                            chunks=None,
                        )
                    },
                    key="/a_subgroup/aa_subsubgroup",
                    h5type="group",
                )
            },
            attrs={"a_attr": "a_attr_value"},
            datasets={
                "a_dataset": DatasetInfo(
                    key="/a_subgroup/a_dataset",
                    attrs={"a_dataset_attr": "a_dataset_attr_value"},
                    shape=(2, 5),
                    ndim=2,
                    dtype="int64",
                    dtype_str="<i8",
                    size=10,
                    nbytes=80,
                    h5type="dataset",
                    compression=None,
                    compression_opts=None,
                    maxshape=(2, 5),
                    chunks=None,
                )
            },
            key="/a_subgroup",
            h5type="group",
        ),
        "b_subgroup": GroupInfo(
            groups={},
            attrs={"b_attr": "b_attr_value"},
            datasets={
                "b_dataset": DatasetInfo(
                    key="/b_subgroup/b_dataset",
                    attrs={"b_dataset_attr": "b_dataset_attr_value"},
                    shape=(2, 5),
                    ndim=2,
                    dtype="int64",
                    dtype_str="<i8",
                    size=10,
                    nbytes=80,
                    h5type="dataset",
                    compression=None,
                    compression_opts=None,
                    maxshape=(2, 5),
                    chunks=None,
                )
            },
            key="/b_subgroup",
            h5type="group",
        ),
    },
    attrs={"root_attr_str": "root_attr_value"},
    datasets={
        "chunked": DatasetInfo(
            key="/chunked",
            attrs={"desc": "chunked-dataset"},
            shape=(100,),
            ndim=1,
            dtype="int64",
            dtype_str="<i8",
            size=100,
            nbytes=800,
            h5type="dataset",
            compression=None,
            compression_opts=None,
            maxshape=(100,),
            chunks=(10,),
        ),
        "filter-gzip": DatasetInfo(
            key="/filter-gzip",
            attrs={"desc": "filter-gzip-dataset"},
            shape=(100,),
            ndim=1,
            dtype="int64",
            dtype_str="<i8",
            size=100,
            nbytes=800,
            h5type="dataset",
            compression="gzip",
            compression_opts=5,
            maxshape=(100,),
            chunks=(10,),
        ),
        "filter-lzf": DatasetInfo(
            key="/filter-lzf",
            attrs={"desc": "filter-lzf-dataset"},
            shape=(100,),
            ndim=1,
            dtype="int64",
            dtype_str="<i8",
            size=100,
            nbytes=800,
            h5type="dataset",
            compression="lzf",
            compression_opts=None,
            maxshape=(100,),
            chunks=(10,),
        ),
        "root_dataset": DatasetInfo(
            key="/root_dataset",
            attrs={
                "root_attr_float": 123.456,
                "root_attr_int": 123,
                "root_attr_list": array([1, 2, 3]),
                "root_attr_np_array": array([[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]),
                "root_attr_str": "root_attr_value",
            },
            shape=(2, 5),
            ndim=2,
            dtype="int64",
            dtype_str="<i8",
            size=10,
            nbytes=80,
            h5type="dataset",
            compression=None,
            compression_opts=None,
            maxshape=(2, 5),
            chunks=None,
        ),
        "vanilla": DatasetInfo(
            key="/vanilla",
            attrs={"desc": "vanilla-dataset"},
            shape=(100,),
            ndim=1,
            dtype="int64",
            dtype_str="<i8",
            size=100,
            nbytes=800,
            h5type="dataset",
            compression=None,
            compression_opts=None,
            maxshape=(100,),
            chunks=None,
        ),
    },
    fspath="test.h5",
    fssize=20526,
    key="/",
    h5type="file",
)


def test_h5_info_h5py_file_is_file_info(tmp_path: Path) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with h5.File(filepath, "r") as f:
        assert isinstance(h5.info(f), FileInfo)
        assert isinstance(h5.info(f["a_subgroup"]), GroupInfo)
        assert isinstance(h5.info(f["vanilla"]), DatasetInfo)


def test_h5_info_objects(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)

    file_info = h5.info(filepath)

    assert isinstance(file_info, FileInfo)
    file_info.fspath = "test.h5"
    assert file_info.dict(attributes=False) == h5_test_file_info.dict(attributes=False)

    assert "vanilla" in file_info.datasets
    assert "vanilla" in file_info


class TestH5FileInfoObj:
    def test_contains(self) -> None:
        assert "vanilla" in h5_test_file_info.datasets
        assert "vanilla" in h5_test_file_info

        assert "root_dataset" in h5_test_file_info.datasets
        assert "root_dataset" in h5_test_file_info

    def test_len(self) -> None:
        assert len(h5_test_file_info) == len(h5_test_file_info.datasets) + len(
            h5_test_file_info.groups
        )

    def test_getitem(self) -> None:
        assert h5_test_file_info["vanilla"] == h5_test_file_info.datasets["vanilla"]
        assert (
            h5_test_file_info["root_dataset"]
            == h5_test_file_info.datasets["root_dataset"]
        )

    def test_getitem_raises(self) -> None:
        with pytest.raises(KeyError):
            h5_test_file_info["nonexistent"]

    def test_get(self) -> None:
        vanilla_dataset = h5_test_file_info.datasets["vanilla"]
        assert h5_test_file_info.get("vanilla") == vanilla_dataset
        assert h5_test_file_info.get("nonexistent") is None
        assert h5_test_file_info.get("nonexistent", vanilla_dataset) is vanilla_dataset
        assert h5_test_file_info.get("nonexistent", 123) == 123

    def test_get_empty_group_default(self) -> None:
        # empty groups are falsy (`__len__` == 0); must still be returned
        empty = GroupInfo(groups={}, attrs={}, datasets={}, key="/e", h5type="group")
        assert h5_test_file_info.get("nonexistent", empty) is empty

    def test_dump_gen(self) -> None:
        dump_gen_expected: list[_H5DumpDict] = [
            {
                "h5type": "file",
                "fspath": "test.h5",
                "fssize": 20526,
                "key": "/",
                "attrs": {"root_attr_str": "root_attr_value"},
                "groups": ["/a_subgroup", "/b_subgroup"],
                "datasets": [
                    "/chunked",
                    "/filter-gzip",
                    "/filter-lzf",
                    "/root_dataset",
                    "/vanilla",
                ],
            },
            {
                "h5type": "group",
                "key": "/a_subgroup",
                "attrs": {"a_attr": "a_attr_value"},
                "groups": ["/a_subgroup/aa_subsubgroup"],
                "datasets": ["/a_subgroup/a_dataset"],
            },
            {
                "h5type": "group",
                "key": "/a_subgroup/aa_subsubgroup",
                "attrs": {"aa_subsubgroup_attr": "aa_subsubgroup_attr_value"},
                "groups": [],
                "datasets": ["/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset"],
            },
            {
                "h5type": "dataset",
                "attrs": {
                    "aa_subsubgroup_dataset_attr": "aa_subsubgroup_dataset_attr_value"
                },
                "key": "/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset",
                "shape": (2, 5),
                "ndim": 2,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 10,
                "nbytes": 80,
                "compression": None,
                "compression_opts": None,
                "maxshape": (2, 5),
                "chunks": None,
            },
            {
                "h5type": "dataset",
                "attrs": {"a_dataset_attr": "a_dataset_attr_value"},
                "key": "/a_subgroup/a_dataset",
                "shape": (2, 5),
                "ndim": 2,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 10,
                "nbytes": 80,
                "compression": None,
                "compression_opts": None,
                "maxshape": (2, 5),
                "chunks": None,
            },
            {
                "h5type": "group",
                "key": "/b_subgroup",
                "attrs": {"b_attr": "b_attr_value"},
                "groups": [],
                "datasets": ["/b_subgroup/b_dataset"],
            },
            {
                "h5type": "dataset",
                "attrs": {"b_dataset_attr": "b_dataset_attr_value"},
                "key": "/b_subgroup/b_dataset",
                "shape": (2, 5),
                "ndim": 2,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 10,
                "nbytes": 80,
                "compression": None,
                "compression_opts": None,
                "maxshape": (2, 5),
                "chunks": None,
            },
            {
                "h5type": "dataset",
                "attrs": {"desc": "chunked-dataset"},
                "key": "/chunked",
                "shape": (100,),
                "ndim": 1,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 100,
                "nbytes": 800,
                "compression": None,
                "compression_opts": None,
                "maxshape": (100,),
                "chunks": (10,),
            },
            {
                "h5type": "dataset",
                "attrs": {"desc": "filter-gzip-dataset"},
                "key": "/filter-gzip",
                "shape": (100,),
                "ndim": 1,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 100,
                "nbytes": 800,
                "compression": "gzip",
                "compression_opts": 5,
                "maxshape": (100,),
                "chunks": (10,),
            },
            {
                "h5type": "dataset",
                "attrs": {"desc": "filter-lzf-dataset"},
                "key": "/filter-lzf",
                "shape": (100,),
                "ndim": 1,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 100,
                "nbytes": 800,
                "compression": "lzf",
                "compression_opts": None,
                "maxshape": (100,),
                "chunks": (10,),
            },
            {
                "h5type": "dataset",
                "attrs": {
                    "root_attr_float": 123.456,
                    "root_attr_int": 123,
                    "root_attr_list": np.array([1, 2, 3]),
                    "root_attr_np_array": np.array([[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]),
                    "root_attr_str": "root_attr_value",
                },
                "key": "/root_dataset",
                "shape": (2, 5),
                "ndim": 2,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 10,
                "nbytes": 80,
                "compression": None,
                "compression_opts": None,
                "maxshape": (2, 5),
                "chunks": None,
            },
            {
                "h5type": "dataset",
                "attrs": {"desc": "vanilla-dataset"},
                "key": "/vanilla",
                "shape": (100,),
                "ndim": 1,
                "dtype": "int64",
                "dtype_str": "<i8",
                "size": 100,
                "nbytes": 800,
                "compression": None,
                "compression_opts": None,
                "maxshape": (100,),
                "chunks": None,
            },
        ]
        # use np.testing.assert_equal for comparing structures w/ numpy arrays
        np.testing.assert_equal(list(h5_test_file_info.dump_gen()), dump_gen_expected)
        assert list(h5_test_file_info.dump_gen(attributes=False)) == [
            d | {"attrs": {}} for d in dump_gen_expected
        ]

    def test_setitem_type_error(self) -> None:
        with pytest.raises(
            TypeError, match=r"must be one of \('GroupInfo', 'DatasetInfo'\)"
        ):
            h5_test_file_info["vanilla"] = 123  # type: ignore[assignment]


def test_h5_info_in_memory_file() -> None:
    import io

    with h5.File(io.BytesIO(), "w") as f:
        f.create_dataset("d", data=np.zeros(3))
        file_info = h5.info(f)
        assert isinstance(file_info, FileInfo)
        assert file_info.fssize == f.id.get_filesize()
        assert "d" in file_info.datasets


def test_group_info_from_fspath(tmp_path: Path) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    group_info = GroupInfo.from_fspath(filepath)
    assert isinstance(group_info, GroupInfo)
    assert group_info.key == "/"
    assert "a_subgroup" in group_info.groups
    assert group_info["a_subgroup"] is group_info.groups["a_subgroup"]


def test_info_unknown_type(tmp_path: Path) -> None:
    filepath = tmp_path / "named-type.h5"
    with h5.File(filepath, "w") as f:
        f["named_type"] = np.dtype("f8")
        with pytest.raises(TypeError, match="Unknown type"):
            h5.info(f["named_type"])


def test_info_paths_and_unnumpy() -> None:
    root_dataset = h5_test_file_info.datasets["root_dataset"]
    assert root_dataset.name == "/root_dataset"
    assert root_dataset.basename == "root_dataset"
    assert root_dataset.dirname == "/"

    subgroup = h5_test_file_info.groups["a_subgroup"]
    assert subgroup.basename == "a_subgroup"
    assert subgroup.dirname == "/"

    file_info = FileInfo(
        fspath="some/dir/test.h5",
        fssize=0,
        key="/",
        groups={},
        attrs={"arr": np.array([1, 2]), "s": "v"},
        datasets={},
        h5type="file",
    )
    assert file_info.basename == "test.h5"
    assert file_info.dirname == "some/dir"
    assert file_info.attributes_unnumpy() == {"arr": [1, 2], "s": "v"}

    file_info.name = "/renamed"
    assert file_info.key == "/renamed"
