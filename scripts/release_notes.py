#!/usr/bin/env python3
"""The text for the page of a version on GitHub.

    python scripts/release_notes.py v0.1.0

It fails when the tag, the code and the changelog do not agree. Then nothing is
published.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from crate import __version__  # noqa: E402

GUIDES = "https://github.com/Leon-Barriault/Crate/blob/v{version}/docs/user"
PAGE = """\
**Which file?** `Crate-Setup-{version}-64-bit.exe` is for nearly every computer. The
other one is for an old computer with 32-bit Windows 10.

Windows may say that it protected your PC, because Crate is not signed yet. Choose
**More info**, then **Run anyway**. Where Smart App Control is turned on, Windows
offers no such choice, and Crate cannot be used there yet. The
[guide]({guides}/en/guide.md) explains the rest. See the
[code signing policy](https://github.com/Leon-Barriault/Crate#code-signing-policy).

**Quel fichier\u00a0?** `Crate-Setup-{version}-64-bit.exe` convient à presque tous les
ordinateurs. L’autre est pour un vieil ordinateur avec Windows 10 en 32 bits.

Windows peut dire qu’il a protégé votre ordinateur, parce que Crate n’est pas encore
signé. Choisissez **Informations complémentaires**, puis **Exécuter quand même**. Là où
le Contrôle intelligent des applications est activé, Windows n’offre pas ce choix, et
Crate ne peut pas encore y être utilisé. Le [guide]({guides}/fr/guide.md) explique le
reste. Voir la
[politique de signature du code](https://github.com/Leon-Barriault/Crate/blob/main/README.fr.md#politique-de-signature-du-code).

{notes}
"""


# A line break inside a paragraph, and not one before a heading, a list, a table, a
# quote, a block of code, or the address of a link.
WRAPPED = re.compile(r"(?<=[^\n])\n *(?![#|>\n]|[-*+] |\d+\. |```|\[[^\]]+\]: )(?=\S)")


def page(tag: str, version: str, changelog: str) -> str:
    if tag != f"v{version}":
        raise SystemExit(f"The tag is {tag}, but the code says {version}.")
    section = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)",
        changelog,
        re.MULTILINE | re.DOTALL,
    )
    notes = section[1].strip() if section else ""
    if not notes:
        raise SystemExit(f"CHANGELOG.md says nothing about {version}.")
    text = PAGE.format(version=version, notes=notes, guides=GUIDES.format(version=version))
    return WRAPPED.sub(" ", text)  # GitHub shows every line break here, unlike in a file


if __name__ == "__main__":
    changes = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(page(sys.argv[1], __version__, changes))
