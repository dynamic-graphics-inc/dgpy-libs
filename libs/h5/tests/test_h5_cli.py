from __future__ import annotations

import json

from typing import TYPE_CHECKING

import h5py
import numpy as np
import pytest

from click.testing import CliRunner

import h5

from h5 import testing as h5testing
from h5.cli import cli

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_help() -> None:
    """Test help"""
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert all(
        el in result.output
        for el in (
            "dump",
            "keys",
            "is",
            "tree",
        )
    )


def test_is(tmp_path: Path, runner: CliRunner) -> None:
    """Test keys"""
    filepath = str(tmp_path / "test.h5")
    h5testing.make_test_hdf5_file(filepath)

    result = runner.invoke(cli, ["is", filepath])
    assert result.exit_code == 0


def test_is_not(tmp_path: Path, runner: CliRunner) -> None:
    filepath = str(tmp_path / "test.h5")
    with open(str(filepath), "w", encoding="utf-8") as f:
        f.write("test")
    failing_result = runner.invoke(cli, ["is", filepath])
    assert failing_result.exit_code == 1


def test_keys(tmp_path: Path, runner: CliRunner) -> None:
    """Test keys"""
    filepath = str(tmp_path / "test.h5")

    h5testing.make_test_hdf5_file(filepath)
    result = runner.invoke(cli, ["keys", filepath])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert isinstance(data, list)
    expected_keys = sorted([
        "/",
        "/a_subgroup",
        "/b_subgroup",
        "/chunked",
        "/filter-gzip",
        "/filter-lzf",
        "/root_dataset",
        "/vanilla",
        "/a_subgroup/a_dataset",
        "/a_subgroup/aa_subsubgroup",
        "/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset",
        "/b_subgroup/b_dataset",
    ])
    assert sorted(data) == expected_keys

    ls_result = runner.invoke(cli, ["ls", filepath])
    assert ls_result.exit_code == 0
    list_of_keys = ls_result.output.splitlines()

    assert sorted(list_of_keys) == expected_keys

    ls_json_result = runner.invoke(cli, ["ls", "-j", filepath])
    assert ls_json_result.exit_code == 0
    list_of_keys_json_array = json.loads(ls_json_result.output)

    assert sorted(list_of_keys_json_array) == expected_keys


def test_tree_json_serializes_numpy_bool_attr(
    tmp_path: Path, runner: CliRunner
) -> None:
    filepath = tmp_path / "bool-attr.h5"

    with h5.File(filepath, mode="w") as f:
        f.attrs["flag"] = np.bool_(True)  # noqa: FBT003

    result = runner.invoke(cli, ["tree", str(filepath)])

    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["attrs"] == {"flag": True}


@pytest.mark.parametrize(
    ("flags", "has_attrs", "has_datasets"),
    [
        ((), True, True),  # no flags -> everything
        (("-a",), True, True),  # -a alone -> all kinds, w/ attrs
        (("-d",), False, True),
        (("-g",), False, False),
        (("-d", "-g"), False, True),
        (("-d", "-a"), True, True),
    ],
)
def test_tree_flags(
    tmp_path: Path,
    runner: CliRunner,
    flags: tuple[str, ...],
    *,
    has_attrs: bool,
    has_datasets: bool,
) -> None:
    filepath = h5testing.make_test_hdf5_file(tmp_path / "test.h5")
    result = runner.invoke(cli, ["tree", *flags, filepath])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    nested = data["groups"]["a_subgroup"]
    # groups are the tree's structure -> always present
    assert "aa_subsubgroup" in nested["groups"]
    assert bool(data["attrs"]) is has_attrs
    assert bool(data["datasets"]) is has_datasets
    # datasets inside subgroups too (not just the root's)
    assert bool(nested["datasets"]) is has_datasets


@pytest.mark.parametrize(
    ("flags", "h5types", "has_attrs"),
    [
        ((), {"file", "group", "dataset"}, True),
        (("-a",), {"file", "group", "dataset"}, True),
        (("-d",), {"dataset"}, False),
        (("-g",), {"file", "group"}, False),
        (("-d", "-a"), {"dataset"}, True),
    ],
)
def test_dump_flags(
    tmp_path: Path,
    runner: CliRunner,
    flags: tuple[str, ...],
    h5types: set[str],
    *,
    has_attrs: bool,
) -> None:
    filepath = h5testing.make_test_hdf5_file(tmp_path / "test.h5")
    result = runner.invoke(cli, ["dump", *flags, filepath])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert {d["h5type"] for d in data.values()} == h5types
    assert any(d["attrs"] for d in data.values()) is has_attrs


def test_dump_no_json(tmp_path: Path, runner: CliRunner) -> None:
    filepath = h5testing.make_test_hdf5_file(tmp_path / "test.h5")
    result = runner.invoke(cli, ["dump", "--no-json", filepath])
    assert result.exit_code == 0, result.output
    with pytest.raises(json.JSONDecodeError):
        json.loads(result.output)
    assert "/vanilla" in result.output


def test_debug_goes_to_stderr(tmp_path: Path, runner: CliRunner) -> None:
    filepath = h5testing.make_test_hdf5_file(tmp_path / "test.h5")
    result = runner.invoke(cli, ["--debug", "ls", "-j", filepath])
    assert result.exit_code == 0, result.output
    assert "h5-debug" in result.stderr
    assert "/vanilla" in json.loads(result.stdout)


def _file_w_dangling_link_and_named_type(filepath: Path) -> str:
    with h5.File(filepath, mode="w") as f:
        f.create_dataset("d", data=np.zeros(1))
        f["broken"] = h5py.SoftLink("/nope")
        f["named_type"] = np.dtype("f8")
    return str(filepath)


def test_dump_skips_dangling_links_and_named_types(
    tmp_path: Path, runner: CliRunner
) -> None:
    filepath = _file_w_dangling_link_and_named_type(tmp_path / "x.h5")
    result = runner.invoke(cli, ["dump", "-i", "/d", filepath])
    assert result.exit_code == 0, result.output
    assert list(json.loads(result.output)) == ["/d"]

    result = runner.invoke(cli, ["tree", filepath])
    assert result.exit_code == 0, result.output
    assert list(json.loads(result.output)["datasets"]) == ["d"]


def test_info_cli_hard_link_cycle(tmp_path: Path, runner: CliRunner) -> None:
    filepath = tmp_path / "cycle.h5"
    with h5.File(filepath, mode="w") as f:
        f.create_group("g").create_dataset("d", data=np.zeros(1))
        f["loop"] = f["/"]  # hard link back to the root -> cycle
        f["g"]["g_again"] = f["g"]  # hard link to itself
    file_info = h5.info(filepath)
    assert list(file_info.groups) == ["g"]
    assert not file_info.groups["g"].groups
    assert list(file_info.groups["g"].datasets) == ["d"]

    for cmd in ("tree", "dump"):
        result = runner.invoke(cli, [cmd, str(filepath)])
        assert result.exit_code == 0, (cmd, result.output)
    assert list(json.loads(result.output)) == ["/", "/g", "/g/d"]
