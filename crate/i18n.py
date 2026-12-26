"""The words of Crate, in English and in Canadian French.

The page uses the same catalogues. Here they are only for the few moments when
there is no page.
"""

from __future__ import annotations

import json
from pathlib import Path

FOLDER = Path(__file__).parent / "messages"
LANGUAGES = ("en", "fr")


def catalogue(language: str) -> dict[str, str]:
    name = language if language in LANGUAGES else LANGUAGES[0]
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


def preferred(accepted: str | None) -> str:
    """The first language of an Accept-Language header that Crate speaks."""
    for part in (accepted or "").split(","):
        name = part.split(";")[0].strip().lower()[:2]
        if name in LANGUAGES:
            return name
    return LANGUAGES[0]


def text(language: str, key: str, **values: object) -> str:
    words = catalogue(language).get(key, key)
    for name, value in values.items():
        words = words.replace(f"{{{name}}}", str(value))
    return words
