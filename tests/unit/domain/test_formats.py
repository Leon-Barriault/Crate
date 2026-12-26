"""What is copied as it is, and what is converted."""

import pytest

from crate.domain.formats import TAG_ROOM, Format, recipe_for
from crate.domain.music import Song, SoundFile

FLAC = SoundFile("/f", "flac", "flac", 900, 25_000_000, 0)
MP3_320 = SoundFile("/m", "mp3", "mp3", 320, 8_000_000, 1)
MP3_128 = SoundFile("/s", "mp3", "mp3", 128, 3_000_000, 2)
ALAC = SoundFile("/a", "alac", "m4a", 850, 24_000_000, 0)


def song(*files):
    return Song("1", "Song", "Band", 1, 1, 200.0, files)


def test_the_original_file_is_the_default():
    assert Format.read(None) is Format.ORIGINAL
    assert Format.read("cassette") is Format.ORIGINAL
    assert Format.read("mp3-320") is Format.MP3_320


@pytest.mark.parametrize("source", [FLAC, MP3_320, ALAC])
def test_the_original_is_never_converted(source):
    recipe = recipe_for(song(source), Format.ORIGINAL)
    assert recipe.kbps is None
    assert recipe.extension == source.container
    assert recipe.size == source.size + TAG_ROOM


def test_flac_becomes_mp3_when_asked():
    recipe = recipe_for(song(FLAC), Format.MP3_320)
    assert (recipe.kbps, recipe.extension) == (320, "mp3")
    assert recipe.size == 200 * 320 * 125 + TAG_ROOM


def test_an_mp3_is_not_converted_again():
    assert recipe_for(song(MP3_320), Format.MP3_320).kbps is None
    assert recipe_for(song(MP3_128), Format.MP3_192).kbps is None


def test_a_large_mp3_is_converted_only_when_a_small_one_is_wanted():
    assert recipe_for(song(MP3_320), Format.MP3_192).kbps == 192


def test_an_mp3_next_to_a_flac_is_used_as_it_is():
    recipe = recipe_for(song(FLAC, MP3_320), Format.MP3_320)
    assert (recipe.source, recipe.kbps) == (MP3_320, None)
    assert recipe_for(song(FLAC, MP3_320), Format.ORIGINAL).source is FLAC


def test_a_song_without_a_file_has_no_recipe():
    assert recipe_for(song(), Format.ORIGINAL) is None


def test_an_unknown_size_is_estimated():
    unknown = SoundFile("/f", "flac", "flac", 800, 0)
    assert recipe_for(song(unknown), Format.ORIGINAL).size == 200 * 800 * 125 + TAG_ROOM
