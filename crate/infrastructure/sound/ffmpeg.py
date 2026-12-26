"""Converting on this computer, when ffmpeg happens to be installed.

Plex can convert too, so ffmpeg is optional. When it is there, it is used first:
it knows the exact length, and the server has nothing to do.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import sys
from pathlib import Path

from ...domain.errors import CrateError, Stopped
from ...ports import Progress, Stop

log = logging.getLogger(__name__)

TOOLS = Path(__file__).resolve().parents[3] / "tools"


def find() -> str | None:
    beside = TOOLS / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    return str(beside) if beside.is_file() else shutil.which("ffmpeg")


def convert(
    ffmpeg: str,
    source: Path,
    target: Path,
    kbps: int,
    seconds: float,
    progress: Progress,
    stop: Stop,
) -> None:
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
        "-i", str(source), "-map", "0:a:0", "-map_metadata", "-1",
        "-c:a", "libmp3lame", "-b:a", f"{kbps}k", "-ac", "2",
        "-id3v2_version", "0", "-f", "mp3", "-progress", "pipe:1", str(target),
    ]  # fmt: skip
    hidden = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    with subprocess.Popen(  # noqa: S603 - a fixed command, and paths of our own
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=hidden, text=True
    ) as process:
        assert process.stdout is not None and process.stderr is not None  # noqa: S101
        for line in process.stdout:
            if stop():
                process.kill()
                raise Stopped
            name, _, value = line.strip().partition("=")
            if name == "out_time_us" and value.isdigit() and seconds:
                progress(min(int(value) / 1_000_000 / seconds, 1.0))
        problem = process.stderr.read().strip()
    if process.returncode:
        log.warning("ffmpeg: %s", problem.splitlines()[-1] if problem else process.returncode)
        raise CrateError("error_conversion")
