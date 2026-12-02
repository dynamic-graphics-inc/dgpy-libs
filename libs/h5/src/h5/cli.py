# -*- coding: utf-8 -*-
"""h5.cli"""

from __future__ import annotations

import re
import sys

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, TypeAlias, TypeGuard

import numpy as np

import h5

from h5.__about__ import __version__

try:
    import click

    from rich.console import Console
except ImportError as ie:  # pragma: no cover
    raise ImportError(
        "h5 cli requires click and rich; install with:\n"
        " - pip:    `pip install h5[cli]`\n"
        " - uv-pip: `uv pip install h5[cli]`\n"
        " - uv:     `uv add h5[cli]`"
    ) from ie

try:
    import ry
except ImportError:  # pragma: no cover
    ry = None  # type: ignore[assignment]

console = Console()

__all__ = (
    "H5CliConfig",
    "cli",
)

Matcher: TypeAlias = Callable[[str], bool]


def is_np_integer(obj: Any) -> TypeGuard[np.integer]:
    return isinstance(obj, np.integer)


def is_np_floating(obj: Any) -> TypeGuard[np.floating]:
    return isinstance(obj, np.floating)


def _json_scalar(value: Any) -> Any:
    if isinstance(value, np.bytes_ | bytes):
        try:
            return value.decode("utf-8")
        except UnicodeDecodeError:
            return str(value)
    return value


def _json_default(obj: Any) -> Any:
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):
        return _json_scalar(obj.item())
    if is_np_floating(obj):
        return float(obj)
    if is_np_integer(obj):
        return int(obj)
    if isinstance(obj, bytes):
        return _json_scalar(obj)
    _emsg = f"Object of type {type(obj)} is not JSON serializable"
    raise TypeError(_emsg)


def _print_json(data: Any) -> None:
    console.print_json(data=data, default=_json_default)


def true(string: str) -> bool:
    return True


def _glob_regex(pattern: str) -> str:
    """Translate a glob to a regex with the `ry.globster` rules

    `*` and `?` also match `/`; `**/` (start), `/**/` (middle), and
    `/**` (end) match zero or more path parts; `[...]` is a character class.
    """
    parts: list[str] = []
    i, n = 0, len(pattern)
    while i < n:
        if pattern.startswith("**/", i) and (i == 0 or pattern[i - 1] == "/"):
            parts.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("/**", i) and i + 3 == n:
            parts.append("/.*")
            i += 3
        elif pattern[i] == "*":
            parts.append(".*")
            i += 1
        elif pattern[i] == "?":
            parts.append(".")
            i += 1
        elif pattern[i] == "[" and (j := pattern.find("]", i + 2)) != -1:
            body = pattern[i + 1 : j].replace("\\", "\\\\")
            if body[0] == "!":
                body = "^" + body[1:]
            parts.append(f"[{body}]")
            i = j + 1
        else:
            parts.append(re.escape(pattern[i]))
            i += 1
    return "".join(parts)


def _py_globster(include: tuple[str, ...], exclude: tuple[str, ...]) -> Matcher:
    """Pure-python stand-in for `ry.globster` (used when ry is not installed)"""
    inc = re.compile("|".join(f"(?:{_glob_regex(p)})" for p in include), re.DOTALL)
    exc = (
        re.compile("|".join(f"(?:{_glob_regex(p)})" for p in exclude), re.DOTALL)
        if exclude
        else None
    )

    def _match(string: str) -> bool:
        return inc.fullmatch(string) is not None and (
            exc is None or exc.fullmatch(string) is None
        )

    return _match


@lru_cache(maxsize=16)
def make_globster(
    include: tuple[str, ...] | None = ("**/*",),
    exclude: tuple[str, ...] | None = None,
) -> Matcher:
    """Return a matcher; uses `ry.globster` if ry is installed"""
    if ry is None:
        return _py_globster(include or (), exclude or ())
    patterns: list[str] = []
    if include:
        patterns.extend(include)
    if exclude:
        patterns.extend(f"!{el}" for el in exclude)
    return ry.globster(patterns)


@dataclass
class H5CliConfig:
    datasets: bool
    attributes: bool
    groups: bool
    include: tuple[str, ...] | None = None
    exclude: tuple[str, ...] | None = None

    def filter_is_none(self) -> bool:
        """Check if filter is None"""
        return (self.include is None or self.include == ("**/*",)) and (
            self.exclude is None
        )

    def globster(self) -> Matcher:
        if self.include is None and self.exclude is None:
            return true
        return make_globster(self.include or ("**/*",), self.exclude)

    def matcher(self) -> Matcher | None:
        if self.filter_is_none():
            return None
        return self.globster()

    @classmethod
    def from_cli(
        cls,
        *,
        datasets: bool,
        attributes: bool,
        groups: bool,
        include: tuple[str, ...] | None = ("**/*",),
        exclude: tuple[str, ...] | None = None,
    ) -> H5CliConfig:
        return (
            cls(
                datasets=True,
                attributes=True,
                groups=True,
                include=include,
                exclude=exclude,
            )
            if not any((datasets, attributes, groups))
            else cls(datasets, attributes, groups, include=include, exclude=exclude)
        )


@click.group(
    context_settings={"help_option_names": ("-h", "--help")},
    invoke_without_command=True,
)
@click.option(
    "--debug", envvar="DGPYDEBUG", is_flag=True, default=False, help="Enable debug mode"
)
@click.option("-V", "--version", is_flag=True, default=False, help="Print version")
@click.pass_context
def cli(ctx: click.Context, *, debug: bool = False, version: bool = False) -> None:
    """h5 command line interface"""
    if debug:
        click.echo("h5-debug: on")
    if version:
        click.echo(__version__)
        sys.exit(0)

    # if no args are passed, show help
    if not ctx.invoked_subcommand:
        click.echo(cli.get_help(click.get_current_context()))
        ctx.exit()


@cli.command(
    help="Print version",
    name="version",
)
def version_cmd() -> None:
    click.echo(__version__)


@cli.command(
    help="Check if path is an HDF5 file",
    name="is",
)
@click.argument(
    "fspaths",
    nargs=-1,
    type=click.Path(exists=True),
)
@click.option(
    "--exit/--no-exit",
    "exit_",
    is_flag=True,
    default=True,
    help="Exit with non-zero exit code if any of the paths are not HDF5 files",
)
def is_hdf5(
    fspaths: tuple[str, ...],
    *,
    exit_: bool = False,
) -> None:
    data = {filepath: h5.is_hdf5(filepath) for filepath in fspaths}
    _print_json(data)

    # if any of the paths are not HDF5 files, exit with a non-zero exit code
    if exit_:
        not_hdf5 = [filepath for filepath, is_hdf5 in data.items() if not is_hdf5]
        if not_hdf5:
            click.secho(
                f"Not HDF5: {', '.join(not_hdf5)}", fg="red", err=True, bold=True
            )
            click.get_current_context().exit(1)


@cli.command(
    help="Dump HDF5 file",
    name="dump",
)
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "--json/--no-json", "json_", is_flag=True, default=True, help="Output JSON"
)
@click.option(
    "-d",
    "--datasets",
    "datasets",
    is_flag=True,
    default=False,
    help="dump datasets",
)
@click.option(
    "-a",
    "--attributes",
    "attributes",
    is_flag=True,
    default=False,
    help="dump attributes",
)
@click.option(
    "-g",
    "--groups",
    "groups",
    is_flag=True,
    default=False,
    help="dump groups",
)
@click.option(
    "-i",
    "--include",
    "include",
    default=("**/*",),
    help="include pattern(s)",
    multiple=True,
)
@click.option(
    "-e",
    "--exclude",
    "exclude",
    default=(),
    help="exclude pattern(s)",
    multiple=True,
)
def dump(
    fspath: str,
    *,
    json_: bool = False,
    datasets: bool = False,
    attributes: bool = False,
    groups: bool = False,
    include: tuple[str, ...] = ("**/*",),
    exclude: tuple[str, ...] | None = None,
) -> None:
    config = H5CliConfig.from_cli(
        datasets=datasets,
        attributes=attributes,
        groups=groups,
        include=include,
        exclude=exclude,
    )
    matcher = config.globster()
    with h5.File(fspath, "r") as f:
        data = {key: h5.info(value) for key, value in h5.h5iter(f) if matcher(key)}
        data_dump = {key: value.dump() for key, value in data.items()}
    _print_json(data_dump)


@cli.command(
    help="HDF5 file as tree",
    name="tree",
)
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "--json/--no-json", "json_", is_flag=True, default=True, help="Output JSON"
)
@click.option(
    "-d",
    "--datasets",
    "datasets",
    is_flag=True,
    default=False,
    help="dump datasets",
)
@click.option(
    "-a",
    "--attrs",
    "--attributes",
    "attributes",
    is_flag=True,
    default=False,
    help="dump attributes",
)
@click.option(
    "-g",
    "--groups",
    "groups",
    is_flag=True,
    default=False,
    help="dump groups",
)
def tree(
    fspath: str,
    *,
    json_: bool = False,
    datasets: bool = False,
    attributes: bool = False,
    groups: bool = False,
) -> None:
    H5CliConfig.from_cli(datasets=datasets, attributes=attributes, groups=groups)
    file_info = h5.FileInfo.from_fspath(fspath)
    if json_:
        _print_json(file_info.dict())
    else:
        console.print(file_info)


def _keys(fspath: str, clicfg: H5CliConfig) -> list[str]:
    file_keys: list[str] = []
    matcher = clicfg.matcher()
    with h5.File(fspath) as f:
        if clicfg.datasets and clicfg.groups:
            file_keys.extend(h5.h5py_obj_keys_gen(f))
        elif clicfg.datasets and not clicfg.groups:
            file_keys.extend((k for k, v in h5.datasets(f)))
        elif not clicfg.datasets and clicfg.groups:
            file_keys.extend((k for k, v in h5.groups(f)))
    if matcher is None:
        return file_keys
    return list(filter(matcher, file_keys))


@cli.command(help="Dump keys as JSON array", name="keys")
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "-d",
    "--datasets",
    "datasets",
    is_flag=True,
    default=False,
    help="dump datasets",
)
@click.option(
    "-g",
    "--groups",
    "groups",
    is_flag=True,
    default=False,
    help="dump groups",
)
def keys(
    fspath: str,
    *,
    datasets: bool = False,
    groups: bool = False,
) -> None:
    cfg = H5CliConfig.from_cli(datasets=datasets, attributes=False, groups=groups)
    file_keys = _keys(fspath, cfg)
    _print_json(file_keys)


@cli.command(help="List keys", name="ls")
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "-d",
    "--datasets",
    "datasets",
    is_flag=True,
    default=False,
    help="dump datasets",
)
@click.option(
    "-g",
    "--groups",
    "groups",
    is_flag=True,
    default=False,
    help="dump groups",
)
@click.option(
    "-j",
    "--json",
    "json_",
    is_flag=True,
    default=False,
    help="Output JSON",
)
@click.option(
    "-i",
    "--include",
    "include",
    default=("**/*",),
    help="include pattern(s)",
    multiple=True,
)
@click.option(
    "-e",
    "--exclude",
    "exclude",
    default=(),
    help="exclude pattern(s)",
    multiple=True,
)
def ls(
    fspath: str,
    *,
    datasets: bool = False,
    groups: bool = False,
    json_: bool = False,
    include: tuple[str, ...] = ("**/*",),
    exclude: tuple[str, ...] | None = None,
) -> None:
    cfg = H5CliConfig.from_cli(
        datasets=datasets,
        attributes=False,
        groups=groups,
        include=include,
        exclude=exclude,
    )
    file_keys = _keys(fspath, cfg)
    if json_:
        _print_json(file_keys)
    else:
        console.print("\n".join(file_keys))


@cli.command(help="List datasets", name="lsd")
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "-j",
    "--json",
    "json_",
    is_flag=True,
    default=False,
    help="Output JSON",
)
@click.option(
    "-i",
    "--include",
    "include",
    default=("**/*",),
    help="include pattern(s)",
    multiple=True,
)
@click.option(
    "-e",
    "--exclude",
    "exclude",
    default=(),
    help="exclude pattern(s)",
    multiple=True,
)
def lsd(
    fspath: str,
    *,
    json_: bool = False,
    include: tuple[str, ...] = ("**/*",),
    exclude: tuple[str, ...] | None = None,
) -> None:
    """List datasets"""
    cfg = H5CliConfig.from_cli(
        datasets=True, attributes=False, groups=False, include=include, exclude=exclude
    )
    file_keys = _keys(fspath, cfg)
    if json_:
        _print_json(file_keys)
    else:
        console.print("\n".join(file_keys))


@cli.command(help="List groups", name="lsg")
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "-j",
    "--json",
    "json_",
    is_flag=True,
    default=False,
    help="Output JSON",
)
@click.option(
    "-i",
    "--include",
    "include",
    default=("**/*",),
    help="include pattern(s)",
    multiple=True,
)
@click.option(
    "-e",
    "--exclude",
    "exclude",
    default=(),
    help="exclude pattern(s)",
    multiple=True,
)
def lsg(
    fspath: str,
    *,
    json_: bool = False,
    include: tuple[str, ...] = ("**/*",),
    exclude: tuple[str, ...] | None = None,
) -> None:
    """List groups"""
    cfg = H5CliConfig.from_cli(
        datasets=False, attributes=False, groups=True, include=include, exclude=exclude
    )
    file_keys = _keys(fspath, cfg)
    if json_:
        _print_json(file_keys)
    else:
        console.print("\n".join(file_keys))


@cli.command(help="Dump attrs")
@click.argument(
    "fspath",
    type=click.Path(exists=True),
)
@click.option(
    "-d",
    "--datasets",
    "datasets",
    is_flag=True,
    default=False,
    help="dump datasets",
)
@click.option(
    "-g",
    "--groups",
    "groups",
    is_flag=True,
    default=False,
    help="dump groups",
)
def attrs(
    fspath: str,
    *,
    datasets: bool = False,
    groups: bool = False,
) -> None:
    cfg = H5CliConfig.from_cli(datasets=datasets, attributes=False, groups=groups)
    attrs = {}
    with h5.File(fspath) as f:
        for _h5path, h5obj in h5.h5py_obj_gen(f):
            if (cfg.groups and isinstance(h5obj, h5.Group)) or (
                cfg.datasets and isinstance(h5obj, h5.Dataset)
            ):
                attrs[h5obj.name] = {**h5obj.attrs}
    _print_json(attrs)


def _command_not_implemented(cmd: str) -> None:
    console.print(f"Command not implemented: {cmd}")
    click.get_current_context().exit(1)


@cli.command(help="copy datasets/groups", name="cp", hidden=True)
def cp() -> None:
    _command_not_implemented("cp")


@cli.command(help="move datasets/groups", name="mv", hidden=True)
def mv() -> None:
    _command_not_implemented("mv")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
