"""The queue that puts albums on the player.

Songs are prepared a little ahead (fetched, converted, tagged) while the one
before them is written, because a cheap player writes slower than a network
reads. Writing itself is one song at a time, in album order: simple players
list songs in the order in which they were written.
"""

from __future__ import annotations

import itertools
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field

from ..domain.errors import CrateError, NoRoom, PlayerAway, ServerAway, Stopped
from ..domain.formats import Format, Recipe, recipe_for
from ..domain.lyrics import beside, timed
from ..domain.music import (
    Album,
    AlbumPage,
    PlaylistPage,
    PlaylistSong,
    Song,
    SoundFile,
    in_album_order,
    tags_for,
)
from ..domain.naming import (
    LISTING,
    album_folder,
    playlist_folder,
    playlist_listing,
    playlist_song_file,
    song_file,
    unique,
)
from ..domain.shelf import ShelfSong
from ..ports import News, Piece, PlayerFiles, Settings, SongMaker
from .player import Player
from .session import Session

log = logging.getLogger(__name__)

AHEAD = 2  # songs prepared while another one is written
COVER_SIZE = 500  # pixels; simple players cannot show more
SPARE_ROOM = 4_000_000  # for the record itself, and the player's own files
KEEP_FINISHED = 20.0  # seconds a finished album stays in the list
NOTICE_CANCEL = 0.2  # seconds between two looks at the Cancel button

NOTHING = Recipe(SoundFile("", "", ""), None, "", 0)


@dataclass
class Step:
    """One song on its way to the player."""

    song: Song
    recipe: Recipe
    item: str = ""  # the place in a playlist; empty for an album
    place: int = 0
    album: Album | None = None
    state: str = "waiting"  # waiting, fetching, writing, done, failed
    fetched: float = 0.0
    written: float = 0.0
    error: CrateError | None = None

    @property
    def progress(self) -> float:
        return 1.0 if self.state in {"done", "failed"} else (self.fetched + self.written) / 2


@dataclass
class Job:
    """One album, or some of its songs."""

    id: int
    page: AlbumPage | PlaylistPage
    album_id: str
    format: Format
    player_id: str
    songs: tuple[str, ...]  # the songs asked for
    kind: str = "album"  # album, or playlist
    state: str = "queued"  # queued, working, paused, done, failed
    steps: list[Step] = field(default_factory=list)
    error: CrateError | None = None
    started: float = 0.0
    behind: float = 0.0  # the progress already made when it (re)started
    finished: float = 0.0
    stop: threading.Event = field(default_factory=threading.Event)
    words: dict[str, str | None] = field(default_factory=dict)

    @property
    def progress(self) -> float:
        whole = sum(step.recipe.size for step in self.steps)
        if not whole:
            return 1.0 if self.state == "done" else 0.0
        return sum(step.recipe.size * step.progress for step in self.steps) / whole

    @property
    def failed(self) -> list[Step]:
        return [step for step in self.steps if step.state == "failed"]


class CopyQueue:
    def __init__(
        self,
        session: Session,
        player: Player,
        files: PlayerFiles,
        maker: SongMaker,
        settings: Settings,
        news: News,
        clock: Callable[[], float] = time.monotonic,
        pause: float = 1.0,
    ) -> None:
        self._session, self._player, self._files = session, player, files
        self._maker, self._settings, self._news = maker, settings, news
        self._clock, self._pause = clock, pause
        self._ids = itertools.count(1)
        self._jobs: list[Job] = []
        self._change = threading.Condition()
        self._closing = False
        self._filling = False
        player.busy = self.is_busy
        player.busy_with = self.is_copying

    # ---- what the person asks for

    def add(self, album_key: str, song_keys: list[str] | None = None) -> Job:
        """Put an album, or some of its songs, in the queue."""
        drive = self._player.current
        if drive is None:
            raise PlayerAway
        page = self._session.album(album_key)
        songs = tuple(s.key for s in page.songs if song_keys is None or s.key in song_keys)
        if not songs:
            raise CrateError("error_not_found")
        album_id = f"{self._session.server.id}/{album_key}"
        return self._enqueue(page, album_id, drive.id, songs, "album")

    def add_playlist(self, playlist_key: str, song_keys: list[str] | None = None) -> Job:
        """Put a playlist, or some of its songs, in the queue."""
        drive = self._player.current
        if drive is None:
            raise PlayerAway
        page = self._session.playlist(playlist_key)
        songs = tuple(s.item for s in page.songs if song_keys is None or s.item in song_keys)
        if not songs:
            raise CrateError("error_not_found")
        playlist_id = f"{self._session.server.id}/playlist/{playlist_key}"
        return self._enqueue(page, playlist_id, drive.id, songs, "playlist")

    def _enqueue(
        self,
        page: AlbumPage | PlaylistPage,
        album_id: str,
        player_id: str,
        songs: tuple[str, ...],
        kind: str,
    ) -> Job:
        with self._change:
            for job in self._jobs:
                # Pressing twice is not asking for two copies.
                if job.album_id == album_id and job.state == "queued":
                    job.songs = tuple(dict.fromkeys(job.songs + songs))
                    return job
            job = Job(next(self._ids), page, album_id, self.format, player_id, songs, kind=kind)
            self._jobs = [j for j in self._jobs if not (j.album_id == album_id and j.error)]
            self._jobs.append(job)
            self._change.notify_all()
        self._news.tell("jobs")
        return job

    def cancel(self, job_id: int) -> None:
        """Stop an album. Songs that are complete stay on the player."""
        with self._change:
            job = self._find(job_id)
            job.stop.set()
            if job.state in {"queued", "failed", "done"}:
                self._jobs.remove(job)
            self._change.notify_all()
        self._news.tell("jobs")

    def retry(self, job_id: int) -> None:
        with self._change:
            job = self._find(job_id)
            if job.state != "failed":
                return
            job.state, job.error, job.steps = "queued", None, []
            job.stop = threading.Event()
            self._change.notify_all()
        self._news.tell("jobs")

    def jobs(self) -> list[Job]:
        """What is in the queue. A finished album leaves by itself."""
        now = self._clock()
        with self._change:
            self._jobs = [
                j for j in self._jobs if j.state != "done" or now - j.finished < KEEP_FINISHED
            ]
            return list(self._jobs)

    def is_busy(self) -> bool:
        return any(job.state in {"queued", "working", "paused"} for job in self._jobs)

    def is_copying(self, album_id: str) -> bool:
        return any(
            job.album_id == album_id and job.state in {"queued", "working", "paused"}
            for job in self._jobs
        )

    @property
    def format(self) -> Format:
        return Format.read(self._settings.get("format"))

    @property
    def lyrics_on(self) -> bool:
        value = self._settings.get("lyrics", True)
        return value is not False

    def seconds_left(self, job: Job) -> float | None:
        """A guess, once there is enough to guess from."""
        elapsed, progress = self._clock() - job.started, job.progress
        made = progress - job.behind
        if job.state != "working" or elapsed < 3 or made < 0.02:
            return None
        return elapsed * (1 - progress) / made

    def _find(self, job_id: int) -> Job:
        for job in self._jobs:
            if job.id == job_id:
                return job
        raise CrateError("error_not_found")

    # ---- the work

    def run(self) -> None:
        """Work through the queue until close()."""
        while (job := self._next()) is not None:
            self.work(job)

    def close(self) -> None:
        with self._change:
            self._closing = True
            for job in self._jobs:
                job.stop.set()
            self._change.notify_all()

    def _next(self) -> Job | None:
        with self._change:
            while not self._closing:
                for job in self._jobs:
                    if job.state == "queued":
                        job.state = "working"
                        return job
                self._change.wait()
        return None

    def work(self, job: Job) -> None:
        job.state, job.started, job.behind = "working", self._clock(), 0.0
        self._news.tell("jobs")
        try:
            self._copy(job)
        except Stopped:
            with self._change:
                if job in self._jobs:
                    self._jobs.remove(job)
        except ServerAway as error:
            # What is copied stays. "Try again" goes on from there.
            self._end(job, "failed", error)
            self._session.lost()
        except CrateError as error:
            self._end(job, "failed", error)
        except Exception:
            log.exception("copying %s failed", job.page.album.title)
            self._end(job, "failed", CrateError("error_unexpected"))
        else:
            failed = job.failed
            if failed:
                names = ", ".join(step.song.title for step in failed[:3])
                error = CrateError("error_some_songs", count=len(failed), names=names)
                self._end(job, "failed", error)
            else:
                self._end(job, "done", None)
        self._news.tell("jobs")
        if self.lyrics_on:
            self.fill_lyrics()

    def _end(self, job: Job, state: str, error: CrateError | None) -> None:
        with self._change:
            job.state, job.error, job.finished = state, error, self._clock()

    def _copy(self, job: Job) -> None:
        self._wait_for_player(job)
        if job.kind == "playlist":
            self._align_playlist(job)
        job.steps = self._missing(job)
        waiting = self._lyrics_waiting(job)
        if not job.steps and not waiting:
            if job.kind == "playlist":
                self._write_listing(job)
            return
        self._check_room(job, waiting)
        if not job.steps:
            self._write_waiting_lyrics(job, waiting)
            if job.kind == "playlist":
                self._write_listing(job)
            return
        server = self._session.server
        covers = [self._cover(job, step) for step in job.steps]
        tags = [self._tags(job, step) for step in job.steps]

        def prepare(index: int) -> Piece:
            step = job.steps[index]
            if job.stop.is_set():
                raise Stopped
            step.state = "fetching"

            def progress(part: float) -> None:
                step.fetched = part
                self._news.tell("jobs")

            return self._maker.make(
                server,
                step.song,
                step.recipe,
                tags[index],
                covers[index],
                progress,
                job.stop.is_set,
            )

        pieces: dict[int, Future[Piece]] = {}
        pool = ThreadPoolExecutor(AHEAD, thread_name_prefix="prepare")
        try:
            for index, step in enumerate(job.steps):
                for near in range(index, min(index + AHEAD, len(job.steps))):
                    if near not in pieces and job.steps[near].state == "waiting":
                        pieces[near] = pool.submit(prepare, near)
                if index in pieces:
                    self._finish(job, step, pieces.pop(index))
            self._write_waiting_lyrics(job, waiting)
            if job.kind == "playlist" and not job.failed:
                self._write_listing(job)
        finally:
            # Songs prepared ahead of a stop are never written.
            for piece in pieces.values():
                job.stop.set()
                piece.add_done_callback(_throw_away)
            pool.shutdown(wait=False, cancel_futures=True)

    def _finish(self, job: Job, step: Step, prepared: Future[Piece]) -> None:
        """Write one song. When it cannot be made, the others still can."""
        try:
            piece = self._wait_for_piece(job, prepared)
        except ServerAway:
            raise
        except CrateError as error:
            log.warning("%s cannot be prepared: %s", step.song.title, error.key)
            step.state, step.error = "failed", error
            self._news.tell("jobs")
            return
        try:
            while True:
                try:
                    self._write(job, step, piece)
                    break
                except PlayerAway:
                    step.written = 0.0
                    self._wait_for_player(job)
            while True:
                try:
                    key = step.item or step.song.key
                    path = self._player.shelf.path(job.album_id, key)
                    if path:
                        self._place_lyrics(job, step.song, path, key)
                    return
                except PlayerAway:
                    self._wait_for_player(job)
        finally:
            piece.discard()

    def _wait_for_piece(self, job: Job, prepared: Future[Piece]) -> Piece:
        """A slow server must not delay Cancel."""
        while not wait([prepared], NOTICE_CANCEL).done:
            if job.stop.is_set():
                prepared.add_done_callback(_throw_away)
                raise Stopped
        return prepared.result()

    def _write(self, job: Job, step: Step, piece: Piece) -> None:
        drive = self._player.current
        if drive is None or drive.id != job.player_id:
            raise PlayerAway
        shelf, song = self._player.shelf, step.song
        key = step.item or song.key
        if job.kind == "playlist":
            entry = shelf.playlists.get(job.album_id)
            folder = (
                entry.folder
                if entry
                else playlist_folder(job.page.playlist, shelf.folders_of_others(job.album_id))
            )
            item = PlaylistSong(key, song, step.album or job.page.album)
            name = playlist_song_file(step.place, item, step.recipe.extension)
        else:
            entry = shelf.albums.get(job.album_id)
            folder = (
                entry.folder
                if entry
                else album_folder(job.page.album, shelf.folders_of_others(job.album_id))
            )
            name = song_file(job.page, song, step.recipe.extension)
        old = shelf.path(job.album_id, key)
        previous = shelf.song(job.album_id, key)
        # What is already there belongs to someone else, unless it is this song.
        taken = self._files.names(drive, folder) - {old.rpartition("/")[2] if old else ""}
        path = f"{folder}/{unique(name, taken)}"

        step.state = "writing"

        def progress(part: float) -> None:
            step.written = part
            self._news.tell("jobs")

        self._player.begin(path)
        try:
            size = self._files.put(drive, piece, path, progress, job.stop.is_set)
        except PlayerAway:
            raise  # it is removed when the player is back
        except (Stopped, CrateError):
            self._player.give_up()
            raise
        written = ShelfSong(path.rpartition("/")[2], size, job.format.value, song.title)
        if job.kind == "playlist":
            self._player.record_playlist(job.album_id, job.page.playlist, folder, key, written)
        else:
            self._player.record(job.album_id, job.page.album, folder, song.key, written)
        if old and old != path:
            gone = [old]
            old_words = beside(old)
            if previous and previous.lyrics and old_words.casefold() != beside(path).casefold():
                gone.append(old_words)
            self._files.remove(drive, gone)
        step.state = "done"
        self._news.tell("jobs")

    # ---- before copying

    def _missing(self, job: Job) -> list[Step]:
        """The songs asked for that are not on the player yet."""
        steps = []
        if job.kind == "playlist":
            library = self._session.library.key if self._session.library else ""
            for place, item in enumerate(job.page.songs, 1):
                if item.item not in job.songs:
                    continue
                if item.library and library and item.library != library:
                    error = CrateError("error_other_library")
                    failed = Step(item.song, NOTHING, item.item, place, item.album)
                    failed.state, failed.error = "failed", error
                    steps.append(failed)
                    continue
                if self._player.shelf.has(job.album_id, item.item, job.format.value):
                    continue
                recipe = recipe_for(item.song, job.format)
                if recipe:
                    steps.append(Step(item.song, recipe, item.item, place, item.album))
                else:
                    error = CrateError("error_no_file")
                    failed = Step(item.song, NOTHING, item.item, place, item.album)
                    failed.state, failed.error = "failed", error
                    steps.append(failed)
            return steps
        for song in in_album_order(job.page.songs):
            if song.key not in job.songs:
                continue
            if self._player.shelf.has(job.album_id, song.key, job.format.value):
                continue
            recipe = recipe_for(song, job.format)
            if recipe:
                steps.append(Step(song, recipe))
            else:
                error = CrateError("error_no_file")
                steps.append(Step(song, NOTHING, state="failed", error=error))
        return steps

    def _check_room(self, job: Job, waiting: list[tuple[Song, str]] | None = None) -> None:
        """All or nothing: half an album is worse than a clear answer."""
        self._player.look()
        drive = self._player.current
        if drive is None:
            raise PlayerAway
        needed = SPARE_ROOM
        for step in job.steps:
            clusters = -(-step.recipe.size // drive.cluster)
            needed += clusters * drive.cluster
            replaced = self._player.shelf.song(job.album_id, step.item or step.song.key)
            needed -= replaced.size if replaced else 0
            needed -= replaced.lyrics if replaced else 0
            words = self._words(job, step.song)
            if words:
                size = len(words.encode("utf-8"))
                needed += -(-size // drive.cluster) * drive.cluster
        for song, _ in waiting or []:
            words = self._words(job, song)
            if words:
                size = len(words.encode("utf-8"))
                needed += -(-size // drive.cluster) * drive.cluster
        if needed > drive.free:
            raise NoRoom(needed - drive.free)

    def _lyrics_waiting(self, job: Job) -> list[tuple[Song, str]]:
        """Songs already on the player that still need a lyrics file."""
        if not self.lyrics_on:
            return []
        waiting = []
        if job.kind == "playlist":
            for item in job.page.songs:
                if item.item not in job.songs:
                    continue
                entry = self._player.shelf.song(job.album_id, item.item)
                if entry and entry.format == job.format.value and not entry.lyrics:
                    waiting.append((item.song, item.item))
            return waiting
        for song in in_album_order(job.page.songs):
            if song.key not in job.songs:
                continue
            entry = self._player.shelf.song(job.album_id, song.key)
            if entry and entry.format == job.format.value and not entry.lyrics:
                waiting.append((song, song.key))
        return waiting

    def _write_waiting_lyrics(self, job: Job, waiting: list[tuple[Song, str]]) -> None:
        for song, key in waiting:
            path = self._player.shelf.path(job.album_id, key)
            if path:
                self._place_lyrics(job, song, path, key)

    def _words(self, job: Job, song: Song) -> str | None:
        if not self.lyrics_on:
            return None
        if song.key not in job.words:
            try:
                found = self._session.server.lyrics(song)
                job.words[song.key] = timed(found) if found else None
            except CrateError as error:
                log.info("no lyrics for %s: %s", song.title, error.key)
                job.words[song.key] = None
        return job.words[song.key]

    def _place_lyrics(self, job: Job, song: Song, path: str, key: str | None = None) -> None:
        """Write the lyrics file after the song is complete. Never fail the song."""
        words = self._words(job, song)
        if not words:
            return
        drive = self._player.current
        if drive is None or drive.id != job.player_id:
            raise PlayerAway
        target = beside(path)
        folder, name = target.rpartition("/")[0], target.rpartition("/")[2]
        key = key or song.key
        entry = self._player.shelf.song(job.album_id, key)
        taken = {n.casefold() for n in self._files.names(drive, folder)}
        if name.casefold() in taken and not (entry and entry.lyrics):
            return
        self._player.begin(target)
        try:
            size = self._files.put_text(drive, target, words)
        except PlayerAway:
            raise
        except (Stopped, CrateError) as error:
            log.info("lyrics for %s were not written: %s", song.title, error.key)
            self._player.give_up()
            return
        if entry:
            written = ShelfSong(entry.file, entry.size, entry.format, entry.title, size)
            if job.kind == "playlist":
                self._player.record_playlist(job.album_id, job.page.playlist, folder, key, written)
            else:
                self._player.record(job.album_id, job.page.album, folder, key, written)

    def fill_lyrics(self) -> None:
        """Add missing lyrics files for songs Crate already copied."""
        if not self.lyrics_on or self.is_busy() or self._filling:
            return
        drive = self._player.current
        if drive is None:
            return
        self._filling = True
        try:
            for album_id, album in list(self._player.shelf.albums.items()):
                album_key = album_id.split("/", 1)[-1]
                try:
                    page = self._session.album(album_key)
                except CrateError:
                    continue
                job = Job(0, page, album_id, self.format, drive.id, tuple(album.songs))
                for song in page.songs:
                    entry = album.songs.get(song.key)
                    if entry and not entry.lyrics:
                        path = f"{album.folder}/{entry.file}"
                        try:
                            self._place_lyrics(job, song, path)
                        except PlayerAway:
                            return
                        except CrateError as error:
                            log.info("no lyrics for %s: %s", song.title, error.key)
            for playlist_id, playlist in list(self._player.shelf.playlists.items()):
                playlist_key = playlist_id.partition("/playlist/")[2]
                try:
                    page = self._session.playlist(playlist_key)
                except CrateError:
                    continue
                job = Job(
                    0,
                    page,
                    playlist_id,
                    self.format,
                    drive.id,
                    tuple(playlist.songs),
                    kind="playlist",
                )
                for item in page.songs:
                    entry = playlist.songs.get(item.item)
                    if entry and not entry.lyrics:
                        path = f"{playlist.folder}/{entry.file}"
                        try:
                            self._place_lyrics(job, item.song, path, item.item)
                        except PlayerAway:
                            return
                        except CrateError as error:
                            log.info("no lyrics for %s: %s", item.song.title, error.key)
        except CrateError as error:
            log.info("lyrics were not filled: %s", error.key)
        finally:
            self._filling = False

    def fill_lyrics_later(self) -> None:
        threading.Thread(target=self.fill_lyrics, daemon=True).start()

    def _cover(self, job: Job, step: Step | None = None) -> bytes | None:
        """Music without a cover is better than no music."""
        path = (step.album.cover if step and step.album else "") or job.page.album.cover
        title = (step.album.title if step and step.album else "") or job.page.album.title
        if not path:
            return None
        try:
            return self._session.picture(path, COVER_SIZE)
        except CrateError as error:
            log.info("no cover for %s: %s", title, error.key)
            return None

    def _tags(self, job: Job, step: Step):
        if job.kind == "playlist" and step.album:
            return tags_for(AlbumPage(step.album, (step.song,)), step.song)
        return tags_for(job.page, step.song)

    def _align_playlist(self, job: Job) -> None:
        """Bring a playlist already on the player in line with Plex."""
        entry = self._player.shelf.playlists.get(job.album_id)
        if entry is None:
            return
        wanted = [item.item for item in job.page.songs]
        have = [key for key, _ in entry.in_order()]
        gone = [key for key in have if key not in wanted]
        self._player._aligning = True
        try:
            if gone:
                self._player.remove(job.album_id, gone)
                entry = self._player.shelf.playlists.get(job.album_id)
                have = [key for key, _ in entry.in_order()] if entry else []
            kept = [key for key in wanted if key in have]
            if have != kept and self._player.shelf.playlists.get(job.album_id):
                self._player.remove(job.album_id)
        finally:
            self._player._aligning = False

    def _write_listing(self, job: Job) -> None:
        """The listing goes last, so a half playlist never looks finished."""
        entry = self._player.shelf.playlists.get(job.album_id)
        drive = self._player.current
        if entry is None or drive is None or drive.id != job.player_id:
            return
        if any(item.item not in entry.songs for item in job.page.songs if item.item in job.songs):
            return
        songs = []
        by_file = {song.file: song for song in entry.songs.values()}
        for item in job.page.songs:
            held = entry.songs.get(item.item)
            if held:
                songs.append((item.song.seconds, item.song.artist, item.song.title, held.file))
        if not songs:
            songs = [
                (0, "", song.title, name) for name, song in ((s.file, s) for s in by_file.values())
            ]
        path = f"{entry.folder}/{LISTING}"
        while True:
            if job.stop.is_set():
                raise Stopped
            drive = self._player.current
            if drive is None or drive.id != job.player_id:
                self._wait_for_player(job)
                continue
            try:
                self._player.begin(path)
                self._files.put_text(drive, path, playlist_listing(songs))
                self._player.record_listing(job.album_id)
                return
            except PlayerAway:
                self._wait_for_player(job)

    def _wait_for_player(self, job: Job) -> None:
        """Hold the album until its player is back."""
        while True:
            if job.stop.is_set():
                raise Stopped
            drive = self._player.current
            if drive is not None and drive.id == job.player_id:
                break
            if job.state != "paused":
                job.state = "paused"
                self._news.tell("jobs")
            job.stop.wait(self._pause)
        if job.state == "paused":
            job.state, job.started, job.behind = "working", self._clock(), job.progress
            self._news.tell("jobs")


def _throw_away(prepared: Future[Piece]) -> None:
    if not prepared.cancelled() and prepared.exception() is None:
        prepared.result().discard()
