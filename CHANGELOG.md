# CHANGELOG

## 2026-12-23

- `h5`
    - v0.14.1
    - Fixed: a group hard-linked at several paths (bdat files link `/attr/property/x` at `/spatial/x`, ...) was only walked at the first path, so `datasets`, `datasets_dict`, `attrs_dict`, `info`, ... dropped the other paths (v0.14.0 regression); only links back to an ancestor group (cycles) are skipped
    - `keys_list`/`groups_keys_list`/`datasets_keys_list` list every path to a hard-linked group (before v0.14.0 they listed each object once, like `h5py.Group.visit`)

## 2026-12-23

- `h5`
    - v0.14.0
    - Requires `h5py>=3.11` (was `>=3.7`): older h5py has no Python 3.11 wheels and fails to import with numpy 2; needs `typing-extensions` on Python < 3.13
    - **BREAKING:** `h5_path` (`items`, `keys`, `datasets`, `groups`, `attrs`, `*_dict`, `h5py_obj_*`) is the path to start from (absolute, or relative to the object), as documented; it was only prefixed onto the keys
    - **BREAKING:** walks are pre-order (the same order as `h5py.Group.visit`); they were each group's children, then their descendants
    - **BREAKING:** `FileInfo.get`/`GroupInfo.get` return `None` for a missing key (like `Mapping.get`; was `KeyError`) and take any `default` (was `TypeError` unless a `GroupInfo`/`DatasetInfo`)
    - **BREAKING:** removed the `unnumpy` argument of `GroupInfo.dump_gen` (it did nothing) and the empty `h5.dev` module
    - Fixed: `attrs(file_or_group)` yielded nothing (only paths worked)
    - Fixed: walking from a subgroup gave keys without the subgroup's path (`/a_dataset` instead of `/a_subgroup/a_dataset`) in `items`, `groups` and `attrs`
    - Fixed: `info(h5py.File)` returned a `GroupInfo` (now a `FileInfo`); `info(path)` is typed as returning `FileInfo`
    - Fixed: `get(key, default)` ignored an empty `GroupInfo` default
    - Walks are ~2x faster (each child object is opened once); broken soft links are listed by `keys`/`items` and skipped by `attrs`
    - Walks and `info` skip a group they already reached, like `h5py.Group.visit` (hard links can make cycles, e.g. `f["loop"] = f`, which raised `RecursionError`)
    - `info`, `FileInfo` and `GroupInfo` skip dangling links and named datatypes (they raised `TypeError`); `FileInfo.fssize` comes from h5py, so in-memory/file-like files work
    - Deprecated (PEP 702 `@deprecated`, so type checkers and editors flag them): `h5iter` (use `items`), `datasets_gen`/`datasets_gen_from_fspath` (use `datasets`), `groups_gen`/`groups_gen_from_fspath` (use `groups`), `attrs_gen`/`attrs_gen_from_fspath` (use `attrs`), `is_h5py_group`/`is_group_like` (use `is_group`), `is_h5py_file` (use `is_file`), `is_h5py_dataset` (use `is_dataset`); the legacy `h5_*` warnings now name their replacement
    - cli
        - `dump` and `tree` honor `-d`/`-a`/`-g` (they were ignored): `-d`/`-g` pick the kinds (neither picks both); attributes are included with `-a` or when no flags are given
        - `tree` always shows groups (they are the tree), so `-d` includes datasets in subgroups
        - `dump --no-json` no longer prints JSON; `tree --no-json` prints the same (filtered) data instead of the `FileInfo` repr
        - `dump` reports the root `/` as a `file` (with `fspath`/`fssize`), reads the file once (it re-read each group's subtree) and lists entries in walk order; `-a` also has the `--attrs` alias (like `tree`)
        - `--debug` prints to stderr (it broke JSON output)
- `just mypy` works on Windows: the per-lib loop is `scripts/mypy-libs.py` (it was a bash shebang recipe)

## 2026-12-10

- `shellfish`
    - v0.9.1
    - No longer depends on `aiopen` or `asyncify`; the async file and `aios`/`aioshutil` functions run in threads with `asyncio.to_thread`
    - `sh.run_async` uses asyncio subprocesses (no worker thread), matches `subprocess.run` (`stdin`, popen kwargs, `None` when not captured, str only with `text`/`encoding`/`errors`), and kills the child on timeout or cancel
    - `do_async` uses `sh.run_async`; it no longer raises on a nonzero exit without `check` (same as `do`), and no longer gives the child `DEVNULL` as stdin (same as `do`)
    - `do_asyncify` is deprecated (use `do_async`)
    - Removed: `shellfish.aiorun` and `shellfish.dev.run_async`

## 2026-12-04

- `shellfish`
    - v0.9.0
    - No longer depends on `jsonbourne`: `fs.read_json*`/`write_json*` and `Done.json_parse*` use a private minimal json module (`shellfish._lib.jsonlib`; not exported) that takes the same arguments as `jsonbourne.JSON` (no extra `**kwargs`), plus `numpy=True` on `dumps`/`dumpb` to encode numpy arrays/scalars (opt-in on both implementations: without it numpy values raise `TypeError`)
    - Uses `orjson` when installed (new `shellfish[orjson]` extra), else stdlib `json`; each has its own fallback encoder (pydantic models via `model_dump()`, sets, bytes, paths; stdlib also dataclasses, dates/times, `UUID`) so both give the same output, except NaN/infinity (`null` with orjson); `__json_interface__` and `to_dict()` are no longer used; `python-rapidjson` is no longer used and `jsonc` (json with comments) parsing is gone, including from `Done.json_parse*`
    - `write_json`/`write_json_async` take `numpy` (same opt-in) and no longer take `**kwargs` (they were passed on to `jsonbourne`)
    - `shellfish.libhash` is deprecated (warns on import) and will be removed in the next minor release

## 2026-12-03

- `shellfish`
    - v0.8.1
    - No longer depends on `listless`: `flatten_strings` and `exhaust` are copied into the private `shellfish._lib.iterables`

## 2026-12-02

- `h5`
    - v0.13.0
    - `ry` is optional for the cli: `h5[cli]` is `click` and `rich`; `h5[ry]` adds `ry>=0.0.112`; `h5[all]` has every optional dependency
    - Without `ry`, `--include`/`--exclude` use `fnmatch` (with `/**/` also matching zero path parts), which gives the same keys as `ry.globster`

## 2026-11-23

- Config
    - centralizing top level configuration files to move ruff and typos config into pyproject.toml
- remove duplicate changelog (previously at `changelog\changelog.json`)
- remove duplicate example notebooks (previously at `notebooks` top level, the maintained versions are at `docs\notebooks`.)

## 2026-11-16

- Docs
    - Built with [Zensical](https://zensical.org) instead of MkDocs 1.x + Material (MkDocs 1.x is unmaintained; MkDocs 2.0 drops plugins/Material)
    - Lib README pages include `libs/<lib>/README.md` directly (snippets) instead of rendering a copied `README.ipynb` (mkdocs-jupyter is not supported); `fmts`, `listless` and `shellfish` README pages added
    - Removed the stale `libs/*/README.ipynb` files; `README.md` is the source of truth (it is also the PyPI description)
    - `docs/notebooks/*.ipynb` are served as committed `.md` conversions
    - Docs home page includes the root `README.md` instead of a hand-kept copy
    - Python 3.11+ stated in README/docs (was 3.9+)
    - Dropped dead `python_version<'3.10'` docs dependencies
    - nox sessions renamed: `mkdocs` -> `docs`, `mkdocs_serve` -> `docs_serve`
    - CI deploys to `gh-pages` via `peaceiris/actions-gh-pages`

## 2026-11-13

- `xtyping`
    - Retired: removed from the repo and no longer published (existing PyPI releases are left in place); source + history moved to [dgpy-libs-legacy](https://github.com/dynamic-graphics-inc/dgpy-libs-legacy)
    - Replace `from xtyping import X` with `from typing import X` (or `typing_extensions` for anything newer than your Python)
- `funkify`
    - Retired: removed from the repo and no longer published (existing PyPI releases are left in place)
- **BREAKING:** modules are no longer callable (no deprecation period)
    - `aiopen` (v0.9.0): use `from aiopen import aiopen` instead of `import aiopen; aiopen(...)`
    - `asyncify` (v0.13.0): use `from asyncify import asyncify` instead of `import asyncify; @asyncify`
    - `requires` (v0.13.0): use `from requires import requires` instead of `import requires; @requires(...)`
    - `shellfish` (v0.8.0): use `shellfish.do(...)` / `shellfish.sh.do(...)` instead of `shellfish(...)` / `shellfish.sh(...)`
- `aiopen`, `asyncify`, `requires`, `shellfish`
    - No longer depend on `funkify`
- `dgpylibs` (v0.2.0)
    - Dropped `funkify` and `xtyping` from dependencies and from the version/metadata registry (`__funkify_version__`, `__xtyping_version__` and their metadata fields are gone)
- `jsonbourne`
    - jsonbourne is unchanged: `JSON(...)` is still callable (this did not use funkify as a dependency)
- type-checking
    - Enable `ty` typechecking
    - Remove `pyright` typechecking
    - Replace `pre-commit` with [`prek`](https://prek.j178.dev) (`.pre-commit-config.yaml` -> `prek.toml`; uses prek builtin hooks)
- `jsonbourne`
    - **BREAKING:** iterating a `JsonBaseModel` yields keys, not `(key, value)` tuples (use `.items()`)
    - **BREAKING:** `JsonObj.get`/`pop` `default` is positional-only (like `dict`)
    - fixed `JsonObj.get`/`pop`/`setdefault` ignoring falsy or missing defaults
    - fixed `JsonArr.map`/`filter` arg counting for methods, callables, and builtins
    - fixed `JsonArr *=` being a no-op
- `aiopen`
    - fixed `AiopenContextManager.gi_*` raising `AttributeError`
- `shellfish`
    - `file_lines_gen` and `shebang` read files as UTF-8 (was locale default)

---

## 2026-11-05

- ALL
    - pytest warnings are errors everywhere
    - set `asyncio_default_fixture_loop_scope`
    - `license = "MIT"` instead of license classifiers
    - `inspect.iscoroutinefunction` instead of `asyncio.iscoroutinefunction` (deprecated in python3.14)
- `aiopen`
    - `detach()` returns the detached buffer (was returning `None`)
- `asyncify`
    - `aiorun*` closes the coroutine before raising on extra args
- `shellfish`
    - `run_async` terminates the process and closes its pipes on timeout

---

## 2026-06-12

- ruff `RET` rules turned on

---

## 2026-06-12

- updated `__about__.py` files to slice
- fixed codeql unclosed file warnings

---

## 2026-04-15

- `h5`
    - add support for bool-json-serialization in `h5 tree` command

---

## 2025-10-15

- ALL
    - python3.14 & patch version

---

## 2025-09-17

- ALL
    - Adopted ruffs `FBT` rules
    - Minor-version bump all packages
    - Bump min python version to 3.11
    - Ruff lints updated for python-v3.11
    - CICD updates for min python version 3.11
    - Remove `_meta.py` files
- `shellfish`
    - Remove old python blocks (pre python3.11)

---

## 2025-07-22

- h5
    - Migrate types (`Dict` -> `dict`, `List` -> `list`, `Tuple` -> `tuple`, `Set` -> `set`, etc...)
