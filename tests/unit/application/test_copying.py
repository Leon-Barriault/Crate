"""The queue: order, skipping, room, cancel, an unplugged player, failed songs."""

import threading

import pytest

from crate.application.copying import CopyQueue
from crate.application.player import Player
from crate.application.session import Session
from crate.domain.errors import CrateError, NoRoom, PlayerAway
from tests.fakes import (
    FakeAccount,
    FakeDrives,
    FakeFiles,
    FakeFinder,
    FakeMaker,
    FakeNews,
    FakeServer,
    FakeSettings,
    at_once,
    card,
    drive,
    make_page,
)


class World:
    """Everything wired together, with nothing real behind it."""

    def __init__(self, *pages, drives=None, **settings):
        self.server = FakeServer(pages=pages or [make_page()])
        self.settings = FakeSettings(**settings)
        self.settings.keep_secret("token", "t")
        self.news = FakeNews()
        account = FakeAccount([card(self.server)])
        self.session = Session(
            account, FakeFinder(self.server), self.settings, self.news, at_once, lambda s: None
        )
        self.session.start()
        self.session._run = lambda task: None  # a lost server stays lost
        self.drives = FakeDrives(*(drives if drives is not None else [drive()]))
        self.files = FakeFiles(self.drives)
        self.player = Player(self.drives, self.files, self.settings, self.news, at_once)
        self.player.look()
        self.maker = FakeMaker()
        self.now = 0.0
        self.queue = CopyQueue(
            self.session,
            self.player,
            self.files,
            self.maker,
            self.settings,
            self.news,
            clock=lambda: self.now,
            pause=0.01,
        )

    def copy(self, key="1", songs=None):
        job = self.queue.add(key, songs)
        self.queue.work(self.queue._next())
        return job

    @property
    def disk(self):
        return self.files.disks.get("p1", {})


def test_an_album_lands_in_its_folder_in_order():
    world = World()
    job = world.copy()
    assert (job.state, job.error, job.progress) == ("done", None, 1.0)
    assert world.files.order == [
        "Band/Album/01 Song 1.flac",
        "Band/Album/02 Song 2.flac",
        "Band/Album/03 Song 3.flac",
    ]
    assert world.disk["Band/Album/02 Song 2.flac"] == "Song 2|None|2"
    assert world.maker.kept == []  # nothing left behind on the laptop


def test_the_record_travels_with_the_player():
    world = World()
    world.copy()
    record = world.files.records["p1"]
    assert record["unfinished"] is None
    assert list(record["albums"]) == ["s/1"]
    assert record["albums"]["s/1"]["songs"]["12"]["file"] == "02 Song 2.flac"


def test_songs_already_there_are_not_copied_twice():
    world = World()
    world.copy(songs=["12"])
    world.copy()
    assert world.maker.made == ["12", "11", "13"]
    world.copy()
    assert len(world.maker.made) == 3


def test_another_format_replaces_the_song():
    world = World()
    world.copy(songs=["11"])
    world.settings.put(format="mp3-320")
    world.copy(songs=["11"])
    assert list(world.disk) == ["Band/Album/01 Song 1.mp3"]
    assert world.player.shelf.song("s/1", "11").format == "mp3-320"


def test_a_file_of_someone_else_is_never_overwritten():
    world = World()
    world.files.disks["p1"] = {"Band/Album/01 Song 1.flac": "mine"}
    world.copy(songs=["11"])
    assert world.disk["Band/Album/01 Song 1.flac"] == "mine"
    assert world.disk["Band/Album/01 Song 1 (2).flac"] == "Song 1|None|1"


def test_an_album_that_does_not_fit_is_not_started():
    world = World(drives=[drive(free=6_000_000)])
    job = world.copy()
    assert isinstance(job.error, NoRoom)
    assert job.error.missing > 0
    assert world.maker.made == []
    assert world.disk == {}


def test_a_failed_song_does_not_stop_the_others():
    world = World()
    world.maker.fail["12"] = CrateError("error_conversion")
    job = world.copy()
    assert job.state == "failed"
    assert job.error.as_dict() == {
        "key": "error_some_songs",
        "values": {"count": 1, "names": "Song 2"},
    }
    assert world.files.order == ["Band/Album/01 Song 1.flac", "Band/Album/03 Song 3.flac"]

    world.maker.fail.clear()
    world.queue.retry(job.id)
    world.queue.work(world.queue._next())
    assert job.state == "done"
    assert world.files.order[-1] == "Band/Album/02 Song 2.flac"


def test_a_lost_server_stops_the_album_and_keeps_what_is_there():
    world = World()
    world.files.on_put = lambda path: setattr(world.server, "away", True)
    world.maker.hold = threading.Event()
    threading.Timer(0.05, world.maker.hold.set).start()
    job = world.copy()
    assert job.error.key == "error_server_away"
    assert world.session.state == "connecting"
    assert world.maker.kept == []


def test_cancel_leaves_only_complete_songs():
    world = World()
    job = world.queue.add("1")

    def press_cancel(path):
        if path.endswith("02 Song 2.flac"):
            world.queue.cancel(job.id)

    world.files.on_put = press_cancel
    world.queue.work(world.queue._next())
    assert list(world.disk) == ["Band/Album/01 Song 1.flac"]
    assert world.files.records["p1"]["unfinished"] is None
    assert world.queue.jobs() == []
    assert world.maker.kept == []


def test_cancel_does_not_wait_for_a_slow_server():
    world = World()
    world.maker.hold = threading.Event()
    job = world.queue.add("1")
    worker = threading.Thread(target=lambda: world.queue.work(world.queue._next()))
    worker.start()
    world.maker.started.wait(1)
    world.queue.cancel(job.id)
    worker.join(2)
    assert not worker.is_alive()
    assert world.queue.jobs() == []


def test_an_unplugged_player_pauses_the_album():
    world = World()
    job = world.queue.add("1")
    seen = []

    def pull_out(path):
        if path.endswith("02 Song 2.flac") and not seen:
            seen.append(path)
            world.drives.drives = []
            world.player.look()

            def plug_in():
                assert job.state == "paused"
                world.drives.drives = [drive()]
                world.player.look()

            threading.Timer(0.08, plug_in).start()

    world.files.on_put = pull_out
    world.queue.work(world.queue._next())
    assert job.state == "done"
    assert sorted(world.disk) == [
        "Band/Album/01 Song 1.flac",
        "Band/Album/02 Song 2.flac",
        "Band/Album/03 Song 3.flac",
    ]
    assert "half" not in world.disk.values()
    assert len(world.player.shelf.albums["s/1"].songs) == 3


def test_another_player_does_not_get_the_rest_of_the_album():
    world = World()
    job = world.queue.add("1")

    def swap(path):
        if path.endswith("02 Song 2.flac"):
            world.drives.drives = [drive("p2")]
            world.player.look()
            threading.Timer(0.05, lambda: world.queue.cancel(job.id)).start()

    world.files.on_put = swap
    world.queue.work(world.queue._next())
    assert world.files.disks.get("p2", {}) == {}


def test_without_a_player_there_is_nothing_to_copy_to():
    world = World(drives=[])
    with pytest.raises(PlayerAway):
        world.queue.add("1")


def test_pressing_twice_is_one_copy():
    world = World()
    first = world.queue.add("1", ["11"])
    assert world.queue.add("1", ["12"]) is first
    assert first.songs == ("11", "12")
    assert len(world.queue.jobs()) == 1


def test_a_finished_album_leaves_the_list_by_itself():
    world = World()
    world.copy()
    assert [job.state for job in world.queue.jobs()] == ["done"]
    world.now = 60
    assert world.queue.jobs() == []


TIMED = "[00:01.00]Hello\n[00:02.00]world\n"


def test_timed_lyrics_land_next_to_the_song():
    world = World()
    world.server.words = {"11": TIMED, "12": "plain words", "13": None}
    world.copy()
    assert world.disk["Band/Album/01 Song 1.lrc"] == TIMED
    assert "Band/Album/02 Song 2.lrc" not in world.disk
    assert "Band/Album/03 Song 3.lrc" not in world.disk
    assert world.player.shelf.song("s/1", "11").lyrics == len(TIMED.encode())


def test_lyrics_can_be_turned_off():
    world = World(lyrics=False)
    world.server.words = {"11": TIMED}
    world.copy(songs=["11"])
    assert "Band/Album/01 Song 1.lrc" not in world.disk


def test_turning_lyrics_on_fills_songs_already_there():
    world = World(lyrics=False)
    world.server.words = {"11": TIMED, "12": TIMED, "13": TIMED}
    world.copy()
    assert world.maker.made == ["11", "12", "13"]
    world.settings.put(lyrics=True)
    world.queue.fill_lyrics()
    assert world.disk["Band/Album/02 Song 2.lrc"] == TIMED
    world.copy()
    assert world.maker.made == ["11", "12", "13"]


def test_a_lyrics_file_of_someone_else_is_not_overwritten():
    world = World()
    world.server.words = {"11": TIMED}
    world.files.disks["p1"] = {"Band/Album/01 Song 1.lrc": "mine"}
    world.copy(songs=["11"])
    assert world.disk["Band/Album/01 Song 1.lrc"] == "mine"
    assert world.player.shelf.song("s/1", "11").lyrics == 0


def test_missing_lyrics_do_not_fail_the_song():
    world = World()
    world.server.lyrics_fail.add("11")
    job = world.copy(songs=["11"])
    assert job.state == "done"
    assert "Band/Album/01 Song 1.flac" in world.disk
    assert "Band/Album/01 Song 1.lrc" not in world.disk


def test_removing_a_song_takes_the_lyrics_crate_wrote():
    world = World()
    world.server.words = {"11": TIMED, "12": TIMED}
    world.copy(songs=["11", "12"])
    world.player.remove("s/1", ["11"])
    assert "Band/Album/01 Song 1.flac" not in world.disk
    assert "Band/Album/01 Song 1.lrc" not in world.disk
    assert world.disk["Band/Album/02 Song 2.lrc"] == TIMED


def test_the_time_left_is_measured_from_the_last_start():
    world = World()
    job = world.queue.add("1")
    world.queue._next()
    job.steps = world.queue._missing(job)
    job.started, job.behind, world.now = 100.0, 0.5, 102.0
    job.steps[0].state = job.steps[1].state = "done"
    assert world.queue.seconds_left(job) is None  # too early to guess
    world.now = 110.0
    assert world.queue.seconds_left(job) == pytest.approx(10 * (1 / 3) / (2 / 3 - 0.5))
