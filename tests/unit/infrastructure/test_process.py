"""Knowing when another program has ended."""

import os
import subprocess
import sys

from crate.infrastructure.process import is_running


def test_a_program_runs_until_it_ends():
    wait_for_a_line = [sys.executable, "-c", "input()"]
    with subprocess.Popen(wait_for_a_line, stdin=subprocess.PIPE) as other:  # noqa: S603
        assert is_running(other.pid)
        other.communicate(b"\n")
        assert not is_running(other.pid)
    assert is_running(os.getpid())
