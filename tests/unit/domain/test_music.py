"""Order, and the tags that a player sorts by."""

from crate.domain.music import Album, AlbumPage, Song, in_album_order, tags_for

BAND = Album("1", "Album", "Band", year=2003)


def test_songs_are_written_disc_by_disc():
    songs = [
        Song("c", "C", "Band", 1, 2),
        Song("b", "B", "Band", 2, 1),
        Song("a", "A", "Band", 1, 1),
    ]
    assert [s.key for s in in_album_order(songs)] == ["a", "b", "c"]


def test_songs_without_a_number_come_last_in_their_order():
    songs = [Song("x", "X", "Band"), Song("y", "Y", "Band"), Song("a", "A", "Band", 9)]
    assert [s.key for s in in_album_order(songs)] == ["a", "x", "y"]


def test_tags_of_a_single_disc_do_not_mention_discs():
    page = AlbumPage(BAND, (Song("a", "A", "Band", 1), Song("b", "B", "Band", 2)), genre="Rock")
    tags = tags_for(page, page.songs[0])
    assert (tags.number, tags.numbers, tags.disc, tags.discs) == (1, 2, None, None)
    assert (tags.album, tags.album_artist, tags.year, tags.genre) == ("Album", "Band", 2003, "Rock")


def test_tags_count_the_songs_of_their_own_disc():
    page = AlbumPage(BAND, (Song("a", "A", "Band", 7, 1), Song("b", "B", "Band", 3, 2)))
    tags = tags_for(page, page.songs[1])
    assert (tags.number, tags.numbers, tags.disc, tags.discs) == (3, 3, 2, 2)


def test_a_compilation_is_recognised_by_its_singers():
    assert AlbumPage(BAND, (Song("a", "A", "Guest", 1),)).is_compilation
    assert not AlbumPage(BAND, (Song("a", "A", "Band", 1),)).is_compilation
