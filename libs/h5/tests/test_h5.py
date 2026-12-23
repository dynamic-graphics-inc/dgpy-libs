from __future__ import annotations

import os

from typing import TYPE_CHECKING

import h5py
import numpy as np
import pytest

import h5

from h5.testing import (
    EXPECTED_ATTRS,
    EXPECTED_DATASETS,
    EXPECTED_GROUPS_KEYS,
    h5py_test_files,
    make_test_hdf5_file,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_is_hdf5_file(tmp_path: Path) -> None:
    os.chdir(tmp_path)
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)

    with open("not-a-file.h5", "w", encoding="utf-8") as f:
        f.write("not a hdf5 file")
    assert not h5.is_hdf5("not-a-file.h5")


def test_type_guards(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)

    assert h5.is_hdf5(filepath)

    with h5py.File(filepath, mode="r") as f:
        assert h5.is_fspath(filepath)
        assert not h5.is_fspath(f)

        assert h5.is_file(f)

        # test that file is group
        assert h5.is_group(f)

        assert h5.is_group(f.get("a_subgroup"))
        assert h5.is_group(f.get("a_subgroup/aa_subsubgroup"))

        assert not h5.is_group(f.get("root_dataset"))
        assert h5.is_dataset(f.get("root_dataset"))
        assert not h5.is_dataset(f.get("a_subgroup"))
        assert not h5.is_dataset(f.get("a_subgroup/aa_subsubgroup"))


def test_as_h5_obj(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    assert h5.is_file(h5.as_h5py_obj(filepath))
    with h5.File(filepath, mode="r") as f:
        assert h5.is_file(h5.as_h5py_obj(f))
        assert h5.is_group(h5.as_h5py_obj(f))


def test_h5_iter(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    with h5py.File(filepath, mode="r") as f:
        iter_result = list(h5.items(f))
        iter_result_keys = [k for k, v in iter_result]
        assert sorted(iter_result_keys) == sorted([
            *EXPECTED_DATASETS.keys(),
            *EXPECTED_GROUPS_KEYS,
        ])

        list_o_keys = h5.keys_list(f)
        assert sorted(list_o_keys) == sorted([
            *EXPECTED_DATASETS.keys(),
            *EXPECTED_GROUPS_KEYS,
        ])

        list_o_group_keys = h5.groups_keys_list(f)
        assert sorted(list_o_group_keys) == sorted(EXPECTED_GROUPS_KEYS)

        list_o_dataset_keys = h5.datasets_keys_list(f)
        assert sorted(list_o_dataset_keys) == sorted(EXPECTED_DATASETS.keys())

        assert sorted(h5.h5py_obj_keys_gen(f)) == sorted(list_o_keys)


def test_h5_iter_filepath(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    iter_result = list(h5.items(filepath))
    iter_result_keys = [k for k, v in iter_result]
    assert sorted(iter_result_keys) == sorted([
        *EXPECTED_DATASETS.keys(),
        *EXPECTED_GROUPS_KEYS,
    ])

    list_o_keys = h5.keys_list(filepath)
    assert sorted(list_o_keys) == sorted([
        *EXPECTED_DATASETS.keys(),
        *EXPECTED_GROUPS_KEYS,
    ])

    list_o_group_keys = h5.groups_keys_list(filepath)
    assert sorted(list_o_group_keys) == sorted(EXPECTED_GROUPS_KEYS)

    list_o_dataset_keys = h5.datasets_keys_list(filepath)
    assert sorted(list_o_dataset_keys) == sorted(EXPECTED_DATASETS.keys())


def test_main() -> None:
    from h5.__main__ import main

    main(h5cli=False)


def test_main_runs_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from h5.__main__ import _h5_cli

    monkeypatch.setattr("sys.argv", ["h5", "--version"])
    with pytest.raises(SystemExit) as exc:
        _h5_cli()
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == h5.__version__


def test_h5_attrs_gen(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    expected = {**EXPECTED_ATTRS}

    attrs_gen_dictionary = dict(h5.attrs(filepath))
    assert attrs_gen_dictionary.keys() == EXPECTED_ATTRS.keys()
    attrs_dictionary = h5.attrs_dict(filepath)
    attrs_dictionary_dictionary = {k: {**v} for k, v in attrs_dictionary.items()}

    root_dataset_attrs = attrs_dictionary_dictionary.pop("/root_dataset")
    expected_root_dataset_attrs = expected.pop("/root_dataset")

    for k, v in root_dataset_attrs.items():
        if isinstance(v, np.ndarray):
            assert np.array_equal(v, expected_root_dataset_attrs[k])
        else:
            assert v == expected_root_dataset_attrs[k]

    assert attrs_dictionary_dictionary == expected


def test_h5_attrs_gen_from_file_obj(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    expected = {**EXPECTED_ATTRS}

    with h5py.File(filepath, mode="r") as f:
        attrs_gen_dictionary = dict(h5.attrs(f))
        assert attrs_gen_dictionary.keys() == EXPECTED_ATTRS.keys()
        attrs_dictionary = h5.attrs_dict(f)
        attrs_dictionary_dictionary = {k: {**v} for k, v in attrs_dictionary.items()}

        root_dataset_attrs = attrs_dictionary_dictionary.pop("/root_dataset")
        expected_root_dataset_attrs = expected.pop("/root_dataset")

        for k, v in root_dataset_attrs.items():
            if isinstance(v, np.ndarray):
                assert np.array_equal(v, expected_root_dataset_attrs[k])
            else:
                assert v == expected_root_dataset_attrs[k]

        assert attrs_dictionary_dictionary == expected


def test_h5_dataset_gen(tmp_path: Path) -> None:
    _filepath = tmp_path / "test.h5"
    filepath = make_test_hdf5_file(_filepath)
    with h5py.File(filepath, mode="r") as f:
        dict(h5.datasets(f))

    datasets_dict_from_filepath = {k: v[()] for k, v in h5.datasets(filepath)}
    assert datasets_dict_from_filepath is not None
    assert sorted(EXPECTED_DATASETS.keys()) == sorted(
        datasets_dict_from_filepath.keys()
    )
    for k, v in datasets_dict_from_filepath.items():
        assert np.array_equal(v, EXPECTED_DATASETS[k])

    with h5py.File(filepath, mode="r") as f:
        datasets_dict_from_file_obj = h5.datasets_dict(f)
        assert datasets_dict_from_file_obj is not None
        for k, v in datasets_dict_from_file_obj.items():
            assert np.array_equal(v, EXPECTED_DATASETS[k])

    datasets_dict_from_filepath = h5.datasets_dict(filepath)
    for k, v in datasets_dict_from_filepath.items():
        assert np.array_equal(v, EXPECTED_DATASETS[k])

    for h5path, ds in h5.datasets(filepath):
        arr = np.array(ds)
        assert np.array_equal(arr, EXPECTED_DATASETS[h5path])


def test_h5_groups_gen(tmp_path: Path) -> None:
    _filepath = tmp_path / "test.h5"
    filepath = make_test_hdf5_file(_filepath)
    with h5py.File(filepath, mode="r") as f:
        groups_dict_from_file = dict(h5.groups(f))

        groups_dict_from_filepath = dict(h5.groups(filepath))
        assert groups_dict_from_filepath is not None
        assert sorted(groups_dict_from_filepath.keys()) == EXPECTED_GROUPS_KEYS
        assert sorted(groups_dict_from_filepath.keys()) == sorted(
            groups_dict_from_file.keys()
        )


def test_no_repeated_keys(tmp_path: Path) -> None:
    filepath = tmp_path / "test.h5"
    make_test_hdf5_file(filepath)
    with h5py.File(filepath, mode="r") as f:
        keys = set()
        for k in h5.h5py_obj_keys_gen(f):
            if k in keys:
                _emsg = f"Repeated key {k}"
                raise ValueError(_emsg)
            keys.add(k)


def test_h5_test_files() -> None:
    r = h5py_test_files()
    assert len(r) > 0
    h5py_test_files.cache_clear()


class TestH5pyData:
    def test_attrs(self, h5py_test_file: Path) -> None:
        attrs_dict = h5.attrs_dict(h5py_test_file)
        assert attrs_dict is not None

    def test_info(self, h5py_test_file: Path) -> None:
        h5info = h5.info(h5py_test_file)
        assert h5info is not None


def test_walk_from_subgroup_uses_full_paths(tmp_path: Path) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    expected_groups = ["/a_subgroup", "/a_subgroup/aa_subsubgroup"]
    expected_datasets = [
        "/a_subgroup/a_dataset",
        "/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset",
    ]
    with h5py.File(filepath, mode="r") as f:
        sub = f["a_subgroup"]
        assert sorted(k for k, _ in h5.items(sub)) == sorted([
            *expected_groups,
            *expected_datasets,
        ])
        assert [k for k, _ in h5.groups(sub)] == expected_groups
        assert [k for k, _ in h5.datasets(sub)] == expected_datasets
        assert sorted(k for k, _ in h5.attrs(sub)) == sorted([
            *expected_groups,
            *expected_datasets,
        ])


@pytest.mark.parametrize("h5_path", ["a_subgroup", "/a_subgroup"])
def test_h5_path_is_start(tmp_path: Path, h5_path: str) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with h5py.File(filepath, mode="r") as f:
        from_path = [k for k, _ in h5.items(f, h5_path=h5_path)]
        assert from_path == [k for k, _ in h5.items(f["a_subgroup"])]
    assert list(h5.keys(filepath, h5_path=h5_path)) == from_path


def test_attrs_from_file_obj(tmp_path: Path) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with h5py.File(filepath, mode="r") as f:
        assert dict(h5.attrs(f)).keys() == EXPECTED_ATTRS.keys()


def test_walk_order_is_preorder(tmp_path: Path) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with h5py.File(filepath, mode="r") as f:
        visited = ["/"]
        f.visit(lambda key: visited.append(f"/{key}"))
        assert h5.keys_list(f) == visited


@pytest.mark.parametrize(
    "name",
    [
        "h5iter",
        "datasets_gen",
        "groups_gen",
        "attrs_gen",
        "datasets_gen_from_fspath",
        "groups_gen_from_fspath",
        "attrs_gen_from_fspath",
        "h5_attrs_gen",
        "h5_attrs_gen_from_fspath",
        "h5_datasets_gen",
        "h5_datasets_gen_from_fspath",
        "h5_attrs_dict",
        "h5_datasets_dict",
    ],
)
def test_deprecated_functions(tmp_path: Path, name: str) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with pytest.deprecated_call(match=f"h5.{name} is deprecated"):
        result = getattr(h5, name)(filepath)
    assert len(list(result)) > 0


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("is_h5py_group", "/"),
        ("is_h5py_file", "/"),
        ("is_h5py_dataset", "/vanilla"),
        ("is_group_like", "/"),
    ],
)
def test_deprecated_type_guards(tmp_path: Path, name: str, key: str) -> None:
    filepath = make_test_hdf5_file(tmp_path / "test.h5")
    with h5py.File(filepath, mode="r") as f:
        obj = f if key == "/" else f[key]
        with pytest.deprecated_call(match=f"h5.{name} is deprecated"):
            assert getattr(h5, name)(obj)


def test_broken_soft_link(tmp_path: Path) -> None:
    filepath = tmp_path / "broken.h5"
    with h5py.File(filepath, mode="w") as f:
        f.create_dataset("d", data=np.zeros(1))
        f["broken"] = h5py.SoftLink("/nope")
    assert h5.keys_list(filepath) == ["/", "/broken", "/d"]
    assert list(h5.attrs_dict(filepath)) == ["/", "/d"]


def test_hard_link_cycle(tmp_path: Path) -> None:
    filepath = tmp_path / "cycle.h5"
    with h5py.File(filepath, mode="w") as f:
        f.create_group("g").create_dataset("d", data=np.zeros(1))
        f["loop"] = f["/"]  # hard link back to the root -> cycle
        f["g"]["g_again"] = f["g"]  # hard link to itself -> cycle
    assert h5.keys_list(filepath) == ["/", "/g", "/g/d"]
    assert h5.groups_keys_list(filepath) == ["/", "/g"]
    assert h5.datasets_keys_list(filepath) == ["/g/d"]


def test_hard_linked_group_at_two_paths(tmp_path: Path) -> None:
    # bdat files link the same group at two paths (not a cycle): both are walked
    filepath = tmp_path / "alias.h5"
    with h5py.File(filepath, mode="w") as f:
        f.create_group("attr/property/x").create_dataset("values", data=np.arange(3))
        f["spatial/x"] = f["attr/property/x"]
    expected = ["/attr/property/x/values", "/spatial/x/values"]
    assert h5.datasets_keys_list(filepath) == expected
    assert list(h5.datasets_dict(filepath)) == expected
    assert "/spatial/x" in h5.attrs_dict(filepath)
    file_info = h5.info(filepath)
    assert "values" in file_info.groups["spatial"].groups["x"].datasets
