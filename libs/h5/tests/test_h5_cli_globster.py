"""h5.cli matchers with and without ry"""

from __future__ import annotations

import pytest

from h5 import cli

_PATH_KEYS = (
    "/",
    "/a_subgroup",
    "/a_subgroup/a_dataset",
    "/a_subgroup/aa_subsubgroup",
    "/a_subgroup/aa_subsubgroup/aa_subsubgroup_dataset",
    "/b_subgroup/b_dataset",
    "/filter-gzip",
    "/vanilla",
    "/x.y",
    "/grp/x.y",
)

_GLOB_PATTERN_CASES = (
    (("**/*",), None),
    (("**",), None),
    (("*",), None),
    (("/a_subgroup/**",), None),
    (("a_subgroup/**",), None),
    (("**/a_*",), None),
    (("*dataset",), None),
    (("/filter-*",), None),
    (("filter-*",), None),
    (("**/*",), ("/a_subgroup/**",)),
    (("**/*",), ("**/aa_*", "*.y")),
    (("/a_subgroup/**/a_dataset",), None),
    (("/a_subgroup/**/aa_subsubgroup_dataset",), None),
    (("/a?subgroup",), None),
    (("[ag]*",), None),
    (("[!ag]*",), None),
    (("*.y",), None),
    (("/vanilla", "/b_subgroup/*"), None),
)


@pytest.mark.parametrize(("include", "exclude"), _GLOB_PATTERN_CASES)
def test_py_globster_matches_ry(
    include: tuple[str, ...], exclude: tuple[str, ...] | None
) -> None:
    ry = pytest.importorskip("ry")
    patterns = [*include, *(f"!{p}" for p in exclude or ())]
    expected = [k for k in _PATH_KEYS if ry.globster(patterns)(k)]
    matcher = cli._py_globster(include, exclude or ())
    assert [k for k in _PATH_KEYS if matcher(k)] == expected


def test_make_globster_without_ry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "ry", None)
    cli.make_globster.cache_clear()
    try:
        matcher = cli.make_globster(("**/*",), ("/a_subgroup/**",))
        assert [k for k in _PATH_KEYS[:6] if matcher(k)] == [
            "/",
            "/a_subgroup",
            "/b_subgroup/b_dataset",
        ]
    finally:
        cli.make_globster.cache_clear()
