# -*- coding: utf-8 -*-
from __future__ import annotations

import asyncio
import subprocess
import sys
import time

from os import path
from typing import TYPE_CHECKING

import pytest

from shellfish import fs, sh
from shellfish.done import DoneError

if TYPE_CHECKING:
    from pathlib import Path

PWD = path.split(path.realpath(__file__))[0]


@pytest.mark.asyncio
async def test_subproc_async() -> None:
    prun = await sh.do_async("ls")
    assert isinstance(prun, sh.Done)
    assert prun.async_proc


@pytest.mark.asyncio
async def test_subproc_asyncify() -> None:
    with pytest.deprecated_call():
        prun = await sh.do_asyncify("python", "--version", shell=True)
    assert isinstance(prun, sh.Done)
    assert prun.async_proc


@pytest.mark.asyncio
@pytest.mark.aio
async def test_run_async_shell_false() -> None:
    res = await sh.do_async(["ls"], shell=False)
    assert res.async_proc


@pytest.mark.asyncio
@pytest.mark.aio
async def test_run_async_shell_true() -> None:
    res = await sh.do_async(["ls"], shell=True)
    assert res.async_proc


@pytest.mark.asyncio
@pytest.mark.timeout
async def test_timeout_subprocess_aio(tmp_path: Path) -> None:
    sh.cd(str(tmp_path))
    script_1sec = (
        "from time import sleep\n"
        "print('About to sleep for 1 sec')\n"
        "sleep(1)\n"
        "print('slept for 1 sec')"
    )

    script_2sec = (
        "from time import sleep\n"
        "print('About to sleep for 3 sec')\n"
        "sleep(2)\n"
        "print('slept for 3 sec')"
    )
    script_1sec_filepath = "script_1sec.py"
    script_2sec_filepath = "script_2sec.py"
    fs.write_str(script_1sec_filepath, script_1sec)
    fs.write_str(script_2sec_filepath, script_2sec)
    proc = await sh.do_async(args=["python", script_1sec_filepath], timeout=2)
    assert proc.stdout == "About to sleep for 1 sec\nslept for 1 sec\n"
    with pytest.raises(sh.TimeoutExpired):
        proc = await sh.do_async(args=["python", script_2sec_filepath], timeout=0.2)


async def _test_timeout_subprocess_aio_inner(tmp_path: Path) -> None:
    sh.cd(str(tmp_path))
    script_1sec = (
        "from time import sleep\n"
        "print('About to sleep for 1 sec')\n"
        "sleep(1)\n"
        "print('slept for 1 sec')"
    )

    script_2sec = (
        "from time import sleep\n"
        "print('About to sleep for 3 sec')\n"
        "sleep(2)\n"
        "print('slept for 3 sec')"
    )
    script_1sec_filepath = "script_1sec.py"
    script_2sec_filepath = "script_2sec.py"
    fs.write_str(script_1sec_filepath, script_1sec)
    fs.write_str(script_2sec_filepath, script_2sec)
    proc = await sh.do_async(args=["python", script_1sec_filepath], timeout=2)
    assert proc.stdout == "About to sleep for 1 sec\nslept for 1 sec\n"

    with pytest.raises(sh.TimeoutExpired):
        proc = await sh.do_async(args=["python", script_2sec_filepath], timeout=0.2)


@pytest.mark.timeout
def test_timeout_subprocess_aio_sync(tmp_path: Path) -> None:
    asyncio.run(_test_timeout_subprocess_aio_inner(tmp_path))


async def _test_timeout_subprocess_aio_inner_shell_true(tmp_path: Path) -> None:
    sh.cd(str(tmp_path))
    script_1sec = (
        "from time import sleep\n"
        "print('About to sleep for 1 sec')\n"
        "sleep(1)\n"
        "print('slept for 1 sec')"
    )

    script_2sec = (
        "from time import sleep\n"
        "print('About to sleep for 3 sec')\n"
        "sleep(2)\n"
        "print('slept for 3 sec')"
    )
    script_1sec_filepath = "script_1sec.py"
    script_2sec_filepath = "script_2sec.py"
    fs.write_str(script_1sec_filepath, script_1sec)
    fs.write_str(script_2sec_filepath, script_2sec)
    proc = await sh.do_async(
        args=["python", script_1sec_filepath], timeout=2, shell=True
    )
    assert proc.stdout == "About to sleep for 1 sec\nslept for 1 sec\n"
    with pytest.raises(sh.TimeoutExpired):
        proc = await sh.do_async(
            args=["python", script_2sec_filepath], timeout=0.2, shell=True
        )


@pytest.mark.timeout
def test_timeout_subprocess_aio_sync_shell_true(tmp_path: Path) -> None:
    asyncio.run(_test_timeout_subprocess_aio_inner_shell_true(tmp_path))


_PY = sys.executable


@pytest.mark.asyncio
async def test_run_async_text_capture() -> None:
    proc = await sh.run_async(
        [_PY, "-c", "print('hi')"], capture_output=True, text=True
    )
    assert proc.returncode == 0
    assert proc.stdout == "hi\n"
    assert proc.stderr == ""


@pytest.mark.asyncio
async def test_run_async_bytes_by_default() -> None:
    proc = await sh.run_async([_PY, "-c", "print('hi')"], capture_output=True)
    assert isinstance(proc.stdout, bytes)
    assert proc.stdout.strip() == b"hi"


@pytest.mark.asyncio
async def test_run_async_not_captured_is_none() -> None:
    proc = await sh.run_async([_PY, "-c", "pass"])
    assert proc.stdout is None
    assert proc.stderr is None


@pytest.mark.asyncio
async def test_run_async_input_str() -> None:
    script = "import sys; print(sys.stdin.read().upper())"
    proc = await sh.run_async(
        [_PY, "-c", script], input="abc", capture_output=True, text=True
    )
    assert proc.stdout == "ABC\n"


@pytest.mark.asyncio
async def test_run_async_stdin_file(tmp_path: Path) -> None:
    src = tmp_path / "in.txt"
    src.write_text("from a file")
    script = "import sys; print(sys.stdin.read())"
    with src.open("rb") as f:
        proc = await sh.run_async(
            [_PY, "-c", script], stdin=f, capture_output=True, text=True
        )
    assert proc.stdout == "from a file\n"


@pytest.mark.asyncio
async def test_run_async_check_text_error() -> None:
    script = "import sys; print('bad'); sys.exit(3)"
    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        await sh.run_async(
            [_PY, "-c", script], capture_output=True, text=True, check=True
        )
    assert exc_info.value.returncode == 3
    assert exc_info.value.output == "bad\n"


@pytest.mark.asyncio
async def test_run_async_timeout_kills_child(tmp_path: Path) -> None:
    marker = tmp_path / "marker"
    script = (
        f"import time, pathlib; time.sleep(2); pathlib.Path({str(marker)!r}).touch()"
    )
    t0 = time.perf_counter()
    with pytest.raises(subprocess.TimeoutExpired):
        await sh.run_async([_PY, "-c", script], timeout=0.5)
    assert time.perf_counter() - t0 < 2
    await asyncio.sleep(2.5)
    assert not marker.exists()


@pytest.mark.asyncio
async def test_run_async_cancel_kills_child(tmp_path: Path) -> None:
    marker = tmp_path / "marker"
    script = (
        f"import time, pathlib; time.sleep(2); pathlib.Path({str(marker)!r}).touch()"
    )
    task = asyncio.create_task(sh.run_async([_PY, "-c", script]))
    await asyncio.sleep(0.5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(2.5)
    assert not marker.exists()


@pytest.mark.asyncio
async def test_do_async_nonzero_exit_without_check_returns() -> None:
    done = await sh.do_async(_PY, "-c", "import sys; sys.exit(3)")
    assert done.returncode == 3
    assert done.async_proc


@pytest.mark.asyncio
async def test_do_async_check_raises() -> None:
    # same rule as sync `do`: an int ok_code fails only when stderr is not empty
    script = "import sys; sys.stderr.write('bad'); sys.exit(3)"
    with pytest.raises(DoneError):
        await sh.do_async(_PY, "-c", script, check=True)


@pytest.mark.asyncio
async def test_do_async_ok_code() -> None:
    done = await sh.do_async(_PY, "-c", "import sys; sys.exit(3)", ok_code=[0, 3])
    assert done.returncode == 3


@pytest.mark.asyncio
async def test_do_async_output_and_timing() -> None:
    done = await sh.do_async(_PY, "-c", "print('hi')")
    assert done.stdout.strip() == "hi"
    assert done.dt >= 0
    assert done.tf >= done.ti


@pytest.mark.asyncio
async def test_run_async_single_item_list_is_not_split() -> None:
    # sys.executable may contain spaces or backslashes (C:\Program Files\...)
    proc = await sh.run_async(
        [_PY], input="print('ok')", capture_output=True, text=True
    )
    assert proc.stdout == "ok\n"
