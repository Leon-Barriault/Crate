"""What the page gets to see. Never a token, and never a path of the server."""

from __future__ import annotations

from ..application.copying import CopyQueue, Job
from ..application.player import Player
from ..application.session import Session
from ..domain.errors import CrateError
from ..domain.formats import Format, recipe_for
from ..domain.music import Album, AlbumPage, Found, Playlist, PlaylistPage, Song
from ..ports import Drive


def error(problem: CrateError | None) -> dict | None:
    return problem.as_dict() if problem else None


def status(session: Session, queue: CopyQueue, language: str | None, version: str) -> dict:
    return {
        "state": session.state,
        "person": session.person,
        "server": session.server_name,
        "library": session.library.title if session.library else "",
        "choices": [
            {
                "server": c.server,
                "serverName": c.server_name,
                "library": c.library,
                "title": c.title,
                "chosen": bool(session.library and c.library == session.library.key)
                and c.server_name == session.server_name,
            }
            for c in session.choices
        ],
        "error": error(session.error),
        "format": queue.format.value,
        "lyrics": queue.lyrics_on,
        "language": language,
        "version": version,
    }


def album(item: Album) -> dict:
    return {
        "key": item.key,
        "title": item.title,
        "sort": item.title_sort,
        "artist": item.artist,
        "artistKey": item.artist_key,
        "artistCover": item.artist_cover,
        "year": item.year,
        "cover": item.cover,
        "added": item.added,
        "colors": list(item.colors),
    }


def song(item: Song) -> dict:
    return {
        "key": item.key,
        "title": item.title,
        "artist": item.artist,
        "number": item.number,
        "disc": item.disc,
        "seconds": item.seconds,
    }


def album_page(page: AlbumPage) -> dict:
    sizes = {}
    for format_ in Format:
        recipes = [recipe_for(s, format_) for s in page.songs]
        sizes[format_.value] = {
            s.key: recipe.size for s, recipe in zip(page.songs, recipes, strict=True) if recipe
        }
    return album(page.album) | {
        "songs": [song(s) for s in page.songs],
        "label": page.label,
        "quality": page.quality,
        "compilation": page.is_compilation,
        "discs": page.discs,
        "sizes": sizes,
    }


def found(result: Found) -> dict:
    return {"songs": [song(s) | {"album": album(a)} for s, a in result.songs]}


def playlist(item: Playlist) -> dict:
    return {
        "key": item.key,
        "title": item.title,
        "cover": item.cover,
        "added": item.added,
        "songs": item.songs,
        "smart": item.smart,
        "colors": list(item.colors),
    }


def playlist_page(page: PlaylistPage) -> dict:
    sizes = {}
    for format_ in Format:
        recipes = [recipe_for(item.song, format_) for item in page.songs]
        sizes[format_.value] = {
            item.item: recipe.size
            for item, recipe in zip(page.songs, recipes, strict=True)
            if recipe
        }
    return playlist(page.playlist) | {
        "songs": [
            song(item.song)
            | {
                "item": item.item,
                "album": album(item.album),
                "library": item.library,
            }
            for item in page.songs
        ],
        "sizes": sizes,
    }


def drive(item: Drive) -> dict:
    return {
        "id": item.id,
        "name": item.name,
        "letter": item.letter,
        "total": item.total,
        "free": item.free,
    }


def player(watched: Player) -> dict:
    others = list(watched.others)
    return {
        "current": drive(watched.current) if watched.current else None,
        "all": [drive(d) for d in watched.plugged_in],
        "others": {"songs": len(others), "bytes": sum(song.size for song in others)},
    }


def contents(watched: Player) -> dict:
    """Every song on the player. The songs of others are grouped by folder."""
    folders: dict[str, list[dict]] = {}
    for other in list(watched.others):
        folder, _, name = other.path.rpartition("/")
        title = name.rpartition(".")[0]
        folders.setdefault(folder, []).append(
            {"key": other.path, "title": title, "size": other.size}
        )
    return {
        "albums": [
            {
                "id": album_id,
                "key": album_id.partition("/")[2],
                "kind": "album",
                "title": entry.title,
                "artist": entry.artist,
                "cover": entry.cover,
                "colors": entry.colors,
                "size": entry.size,
                "songs": [
                    {
                        "key": key,
                        "title": s.title or s.file.rpartition(".")[0],
                        "number": s.number,
                        "size": s.size,
                    }
                    for key, s in entry.in_order()
                ],
            }
            for album_id, entry in list(watched.shelf.albums.items())
        ],
        "playlists": [
            {
                "id": playlist_id,
                "key": playlist_id.partition("/playlist/")[2],
                "kind": "playlist",
                "title": entry.title,
                "cover": entry.cover,
                "colors": entry.colors,
                "size": entry.size,
                "smart": entry.smart,
                "songs": [
                    {
                        "key": key,
                        "title": s.title or s.file.rpartition(".")[0],
                        "number": s.number,
                        "size": s.size,
                    }
                    for key, s in entry.in_order()
                ],
            }
            for playlist_id, entry in list(watched.shelf.playlists.items())
        ],
        "others": [
            {"folder": folder, "size": sum(s["size"] for s in songs), "songs": songs}
            for folder, songs in folders.items()
        ],
    }


def shelf(watched: Player) -> dict:
    return {
        album_id: {
            "key": album_id.partition("/")[2],
            "kind": "album",
            "title": entry.title,
            "artist": entry.artist,
            "year": entry.year,
            "cover": entry.cover,
            "colors": entry.colors,
            "size": entry.size,
            "songs": {key: s.format for key, s in list(entry.songs.items())},
        }
        for album_id, entry in list(watched.shelf.albums.items())
    } | {
        playlist_id: {
            "key": playlist_id.partition("/playlist/")[2],
            "kind": "playlist",
            "title": entry.title,
            "artist": "",
            "year": None,
            "cover": entry.cover,
            "colors": entry.colors,
            "size": entry.size,
            "songs": {key: s.format for key, s in list(entry.songs.items())},
        }
        for playlist_id, entry in list(watched.shelf.playlists.items())
    }


def jobs(queue: CopyQueue) -> list[dict]:
    return [_job(queue, job) for job in queue.jobs()]


def _job(queue: CopyQueue, job: Job) -> dict:
    steps = list(job.steps)
    active = next((s for s in steps if s.state == "writing"), None) or next(
        (s for s in steps if s.state == "fetching"), None
    )
    return {
        "id": job.id,
        "album": album(job.page.album) | {"kind": job.kind},
        "state": job.state,
        "progress": round(job.progress, 4),
        "done": sum(s.state == "done" for s in steps),
        "total": len(steps) or len(job.songs),
        "song": active.song.title if active else "",
        "left": queue.seconds_left(job),
        "bytes": sum(s.recipe.size for s in steps if s.state != "done"),
        "error": error(job.error),
        "songs": {
            (s.item or s.song.key): {
                "state": s.state,
                "progress": round(s.progress, 3),
                "error": error(s.error),
            }
            for s in steps
        }
        or {key: {"state": "waiting", "progress": 0, "error": None} for key in job.songs},
    }
