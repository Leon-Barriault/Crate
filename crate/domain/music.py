"""Albums and songs, as Crate needs them."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SoundFile:
    """One file behind a song. Plex can hold the same song as FLAC and as MP3."""

    part: str  # where the server keeps it
    codec: str  # "flac", "mp3", "aac"...
    container: str  # the file extension, without the dot
    kbps: int = 0
    size: int = 0
    position: int = 0  # its place in the server's list, needed to convert it


@dataclass(frozen=True)
class Song:
    key: str
    title: str
    artist: str
    number: int | None = None
    disc: int = 1
    seconds: float = 0.0
    files: tuple[SoundFile, ...] = ()


@dataclass(frozen=True)
class Album:
    key: str
    title: str
    artist: str
    artist_key: str = ""
    year: int | None = None
    cover: str = ""
    artist_cover: str = ""
    added: int = 0
    title_sort: str = ""
    colors: tuple[str, ...] = ()  # top left, top right, bottom left, bottom right


@dataclass(frozen=True)
class AlbumPage:
    """An album with everything its page shows."""

    album: Album
    songs: tuple[Song, ...] = ()
    label: str = ""
    genre: str = ""
    quality: str = ""  # "FLAC 44.1/16"

    @property
    def discs(self) -> int:
        return max((song.disc for song in self.songs), default=1)

    @property
    def is_compilation(self) -> bool:
        """Several artists on one album: the file name has to say who sings."""
        return any(song.artist != self.album.artist for song in self.songs)


@dataclass(frozen=True)
class Library:
    key: str
    title: str


@dataclass(frozen=True)
class Tags:
    """What is written into a song so that the player can sort it."""

    title: str
    artist: str
    album: str
    album_artist: str
    year: int | None = None
    genre: str = ""
    number: int | None = None
    numbers: int | None = None
    disc: int | None = None
    discs: int | None = None
    seconds: float = 0.0


def tags_for(page: AlbumPage, song: Song) -> Tags:
    same_disc = [s.number or 0 for s in page.songs if s.disc == song.disc]
    several = page.discs > 1
    return Tags(
        title=song.title,
        artist=song.artist,
        album=page.album.title,
        album_artist=page.album.artist,
        year=page.album.year,
        genre=page.genre,
        number=song.number,
        numbers=max(same_disc, default=0) or None,
        disc=song.disc if several else None,
        discs=page.discs if several else None,
        seconds=song.seconds,
    )


def in_album_order(songs: tuple[Song, ...] | list[Song]) -> list[Song]:
    """Disc by disc. Simple players keep the order in which songs are written."""
    return sorted(songs, key=lambda s: (s.disc, s.number if s.number is not None else 9999))


@dataclass
class Found:
    """What a search brought back."""

    songs: list[tuple[Song, Album]] = field(default_factory=list)


@dataclass(frozen=True)
class Playlist:
    key: str
    title: str
    cover: str = ""
    added: int = 0
    songs: int = 0
    smart: bool = False
    colors: tuple[str, ...] = ()


@dataclass(frozen=True)
class PlaylistSong:
    """One place in a playlist. The same song may appear twice."""

    item: str  # playlistItemID, or the place when Plex gives none
    song: Song
    album: Album
    library: str = ""


@dataclass(frozen=True)
class PlaylistPage:
    """A playlist with everything its page shows."""

    playlist: Playlist
    songs: tuple[PlaylistSong, ...] = ()

    @property
    def album(self) -> Album:
        """What the copy queue and the player already know how to show."""
        item = self.playlist
        return Album(
            key=item.key,
            title=item.title,
            artist="",
            cover=item.cover,
            added=item.added,
            colors=item.colors,
        )
