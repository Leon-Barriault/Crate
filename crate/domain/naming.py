"""File and folder names that a simple MP3 player can read.

Players use FAT32, sort by name, and stumble over long paths. Two names that
differ only in capitals are the same name there.
"""

from __future__ import annotations

import re
import unicodedata

from .music import Album, AlbumPage, Playlist, PlaylistSong, Song

FOLDER_LENGTH = 60
FILE_LENGTH = 80
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10)}


def clean(name: str, length: int = FOLDER_LENGTH) -> str:
    """The closest name that Windows and FAT32 accept."""
    name = unicodedata.normalize("NFC", name)
    name = re.sub(r"\s*:\s+", " - ", name)  # "Disney: les 50" -> "Disney - les 50"
    name = name.replace('"', "'")
    name = re.sub(r"[/\\|:]", "-", name)  # "AC/DC" -> "AC-DC"
    name = re.sub(r"[<>?*\x00-\x1f\x7f]", "", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    name = name[:length].rstrip(" .")
    if name.split(".")[0].upper() in _RESERVED:
        name = f"_{name}"
    return name or "Untitled"


def song_file(page: AlbumPage, song: Song, extension: str) -> str:
    """'01 Title.flac', with the disc and the artist when the album needs them."""
    number = ""
    if song.number is not None:
        number = f"{song.number:02d} "
        if page.discs > 1:
            number = f"{song.disc}-{number}"
    artist = f"{song.artist} - " if page.is_compilation else ""
    return f"{clean(f'{number}{artist}{song.title}', FILE_LENGTH)}.{extension}"


def album_folder(album: Album, taken: set[str]) -> str:
    """'Artist/Album'. A second album with the same name gets its year."""
    artist, title = clean(album.artist), clean(album.title)
    names = [title]
    if album.year:
        names.append(f"{title} ({album.year})")
    names += [f"{title} ({n})" for n in range(2, 100)]
    used = {name.casefold() for name in taken}
    for name in names:
        folder = f"{artist}/{name}"
        if folder.casefold() not in used:
            return folder
    raise ValueError(f"no free folder name for {title}")


PLAYLISTS = "Playlists"
LISTING = "Playlist.m3u8"


def playlist_folder(playlist: Playlist, taken: set[str]) -> str:
    """'Playlists/Road trip'. A second list with the same name gets a number."""
    title = clean(playlist.title)
    names = [title, *[f"{title} ({n})" for n in range(2, 100)]]
    used = {name.casefold() for name in taken}
    for name in names:
        folder = f"{PLAYLISTS}/{name}"
        if folder.casefold() not in used:
            return folder
    raise ValueError(f"no free folder name for {title}")


def playlist_song_file(place: int, item: PlaylistSong, extension: str) -> str:
    """'01 Artist - Title.flac', numbered in playlist order."""
    name = f"{place:02d} {item.song.artist} - {item.song.title}"
    return f"{clean(name, FILE_LENGTH)}.{extension}"


def playlist_listing(songs: list[tuple[int, str, str, float]]) -> str:
    """An .m3u8 a player can read: UTF-8, Windows line ends, names in this folder.

    Each song is (seconds, artist, title, file name).
    """
    lines = ["#EXTM3U"]
    for seconds, artist, title, name in songs:
        shown = f"{artist} - {title}" if artist else title
        lines.append(f"#EXTINF:{max(int(seconds), 0)},{shown}")
        lines.append(name)
    return "\r\n".join(lines) + "\r\n"


def unique(name: str, taken: set[str]) -> str:
    """The name, or the name with a number when the folder already has it."""
    used = {t.casefold() for t in taken}
    if name.casefold() not in used:
        return name
    stem, dot, extension = name.rpartition(".")
    for n in range(2, 1000):
        candidate = f"{stem} ({n}){dot}{extension}"
        if candidate.casefold() not in used:
            return candidate
    raise ValueError(f"no free file name for {name}")
