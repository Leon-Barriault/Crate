"""Making a song ready for the player, on the disk of this computer."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from ...domain.errors import CrateError, Stopped
from ...domain.formats import Recipe
from ...domain.music import Song, Tags
from ...ports import Progress, Stop
from ..plex.server import PlexServer
from . import ffmpeg, flac, mp3

log = logging.getLogger(__name__)

NEARLY = 2.0  # seconds that a complete song may be shorter than Plex says


@dataclass(frozen=True)
class LocalPiece:
    path: Path
    size: int

    def discard(self) -> None:
        self.path.unlink(missing_ok=True)


class Workshop:
    def __init__(self, folder: Path, converter: str | None = None) -> None:
        self._folder, self._converter = folder, converter
        folder.mkdir(parents=True, exist_ok=True)
        for left_over in folder.glob("*.song"):
            left_over.unlink(missing_ok=True)

    def make(
        self,
        server: PlexServer,
        song: Song,
        recipe: Recipe,
        tags: Tags,
        cover: bytes | None,
        progress: Progress,
        stop: Stop,
    ) -> LocalPiece:
        """Fetch, convert when asked, and write names and cover."""
        name = uuid.uuid4().hex
        raw, ready = self._folder / f"{name}.raw.song", self._folder / f"{name}.song"
        try:
            if recipe.kbps is None:
                server.fetch(recipe.source, raw, progress, stop)
            else:
                self._convert(server, song, recipe, raw, progress, stop)
            self._finish(song, recipe, raw, ready, tags, cover)
            progress(1.0)
            return LocalPiece(ready, ready.stat().st_size)
        except OSError as error:
            log.warning("no room to prepare a song: %s", error)
            ready.unlink(missing_ok=True)
            raise CrateError("error_computer_disk") from None
        except (CrateError, Stopped):
            ready.unlink(missing_ok=True)
            raise
        finally:
            raw.unlink(missing_ok=True)

    def _convert(self, server, song: Song, recipe: Recipe, target: Path, progress, stop) -> None:
        if self._converter:
            original = target.with_suffix(".source.song")
            try:
                server.fetch(recipe.source, original, lambda part: progress(part * 0.6), stop)
                ffmpeg.convert(
                    self._converter, original, target, recipe.kbps, song.seconds,
                    lambda part: progress(0.6 + part * 0.4), stop,
                )  # fmt: skip
                return
            except CrateError as error:
                if error.key != "error_conversion":
                    raise
                log.info("asking the server to convert instead")
            finally:
                original.unlink(missing_ok=True)
        server.convert(song, recipe.source, recipe.kbps, target, progress, stop)

    def _finish(
        self, song: Song, recipe: Recipe, raw: Path, ready: Path, tags: Tags, cover: bytes | None
    ) -> None:
        if recipe.kbps is not None or recipe.extension == "mp3":
            seconds = mp3.write(raw, ready, tags, cover)
            # A conversion has no length to compare with, so count the seconds.
            short = song.seconds - seconds
            if recipe.kbps is not None and short > max(NEARLY, song.seconds * 0.01):
                log.warning("%s: only %.1f of %.1f seconds", song.title, seconds, song.seconds)
                raise CrateError("error_incomplete")
        elif recipe.extension == "flac":
            flac.write(raw, ready, tags, cover)
        else:
            mp3.copy_untouched(raw, ready)
