"""Copying a playlist: order, duplicates, other libraries, and removal."""

from crate.domain.music import Album, PlaylistSong, Song
from tests.fakes import make_page, make_playlist
from tests.unit.application.test_copying import World


def world_with_playlist(**extra):
    page = make_page()
    listing = make_playlist(
        items=[
            PlaylistSong("a", page.songs[1], page.album, "3"),
            PlaylistSong("b", page.songs[0], page.album, "3"),
            PlaylistSong("c", page.songs[1], page.album, "3"),
            PlaylistSong("d", Song("99", "Away", "Else"), Album("9", "Other", "Else"), "8"),
        ]
    )
    world = World(page)
    world.server.lists = [listing]
    world.session._playlists = [listing.playlist]
    return world


def test_a_playlist_lands_in_order_with_its_listing():
    world = world_with_playlist()
    job = world.queue.add_playlist("9")
    world.queue.work(world.queue._next())
    assert job.state == "failed"  # one song is not in this library
    files = [path for path in world.files.order if path.endswith(".flac")]
    assert files == [
        "Playlists/Road trip/01 Band - Song 2.flac",
        "Playlists/Road trip/02 Band - Song 1.flac",
        "Playlists/Road trip/03 Band - Song 2.flac",
    ]
    assert "Playlists/Road trip/Playlist.m3u8" not in world.disk  # not finished
    assert world.player.shelf.playlists["s/playlist/9"].songs.keys() == {"a", "b", "c"}


def test_songs_already_in_an_album_are_copied_again():
    world = world_with_playlist()
    world.copy()
    job = world.queue.add_playlist("9", ["a", "b"])
    world.queue.work(world.queue._next())
    assert job.state == "done"
    assert "Band/Album/01 Song 1.flac" in world.disk
    assert "Playlists/Road trip/01 Band - Song 2.flac" in world.disk
    listing = world.disk["Playlists/Road trip/Playlist.m3u8"]
    assert listing.startswith("#EXTM3U")
    assert "01 Band - Song 2.flac" in listing


def test_removing_a_playlist_leaves_the_album():
    world = world_with_playlist()
    world.copy()
    world.queue.add_playlist("9", ["a"])
    world.queue.work(world.queue._next())
    world.player.remove("s/playlist/9")
    assert "Playlists/Road trip/01 Band - Song 2.flac" not in world.disk
    assert "Band/Album/02 Song 2.flac" in world.disk
    assert world.player.shelf.playlists == {}


def test_copying_again_drops_a_song_that_left_the_list():
    world = world_with_playlist()
    world.queue.add_playlist("9", ["a", "b"])
    world.queue.work(world.queue._next())
    page = world.server.lists[0]
    world.server.lists[0] = type(page)(page.playlist, page.songs[:1])
    world.queue.add_playlist("9")
    world.queue.work(world.queue._next())
    assert list(world.player.shelf.playlists["s/playlist/9"].songs) == ["a"]
    assert "Playlists/Road trip/02 Band - Song 1.flac" not in world.disk
