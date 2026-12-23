"""Run mypy per-lib (each lib has its own `tests` package).

Cross-platform (no bash) so `just mypy` works on windows + unix.
"""

from __future__ import annotations

import subprocess as sp
import sys

_LIBS = (
    "aiopen",
    "asyncify",
    "dgpylibs",
    "dgpytest",
    "fmts",
    "h5",
    "jsonbourne",
    "lager",
    "listless",
    "requires",
    "shellfish",
)


def main() -> int:
    sp.run([sys.executable, "-m", "mypy", "--version"], check=True)
    srcs = [f"libs/{lib}/src/{lib}" for lib in _LIBS]
    for lib in _LIBS:
        print(f"--- mypy: {lib}", flush=True)  # ruff: ignore[print]
        done = sp.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--show-error-codes",
                "--config-file",
                "pyproject.toml",
                *srcs,
                f"libs/{lib}/tests",
            ],
            check=False,
        )
        if done.returncode != 0:
            return done.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
