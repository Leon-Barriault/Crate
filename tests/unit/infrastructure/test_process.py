"""Knowing when another program has ended, and which one goes first."""

import os
import subprocess
import sys
import time
from pathlib import Path

from crate.infrastructure.process import Lock, is_running

ROOT = Path(__file__).parents[3]


def test_a_program_runs_until_it_ends():
    wait_for_a_line = [sys.executable, "-c", "input()"]
    with subprocess.Popen(wait_for_a_line, stdin=subprocess.PIPE) as other:  # noqa: S603
        assert is_running(other.pid)
        other.communicate(b"\n")
        assert not is_running(other.pid)
    assert is_running(os.getpid())


def test_one_at_a_time_has_the_lock(tmp_path):
    with Lock(tmp_path / "lock") as first, Lock(tmp_path / "lock") as second:
        assert first.take()
        assert first.take()  # it still is
        assert not second.take()
    with Lock(tmp_path / "lock") as third:
        assert third.take()


def test_a_program_that_is_killed_gives_the_lock_back(tmp_path):
    hold = (
        "import pathlib, sys; from crate.infrastructure.process import Lock;"
        "lock = Lock(pathlib.Path(sys.argv[1])); print(lock.take(), flush=True); input()"
    )
    path = tmp_path / "lock"
    with subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", hold, str(path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=ROOT,
    ) as other:  # fmt: skip
        assert other.stdout.readline().strip() == b"True"
        with Lock(path) as mine:
            assert not mine.take()
            other.kill()
            other.wait(10)
            until = time.monotonic() + 10  # Windows may need a moment
            while not mine.take():
                assert time.monotonic() < until
                time.sleep(0.02)
