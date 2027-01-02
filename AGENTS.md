# AGENTS.md: current handoff

Read this file before changing the repository. It records current contracts,
owner decisions, validation gates, branch policy, and traps that were already
found.

---

## 1. What this project is

Crate runs on a Windows laptop. It signs in to Plex, shows the albums of the
user's own server, and copies the chosen ones to an MP3 player that is plugged
in as a drive.

`README.md` covers use, `ARCHITECTURE.md` the layers, `DEVELOPMENT.md` the local
workflow, `AI-DLC.md` the lifecycle, and `BRANCHING.md` the branch and release
model.

---

## 2. Settled owner decisions

Do not re-litigate these unless the owner explicitly asks to change them.

- The original files are the default on the player, FLAC included. MP3 is a
  setting. Owner decision, December 26, 2026.
- The licence is MIT. Owner decision, December 26, 2026.
- Crate may delete songs it did not copy, and asks each time. Owner decision,
  December 26, 2026. See
  [docs/decisions/0005-songs-that-crate-did-not-copy.md](docs/decisions/0005-songs-that-crate-did-not-copy.md).
- The repository follows AI-DLC, with Léon's gates. See
  [docs/decisions/0001-adopt-ai-dlc.md](docs/decisions/0001-adopt-ai-dlc.md).
- Crate stands on its own. Its documentation does not refer to other projects of
  the owner. Owner decision, December 26, 2026.
- There are two installers, for 64-bit and 32-bit Windows. The first version is not
  signed. Owner decision, December 26, 2026. See
  [docs/decisions/0006-windows-installers.md](docs/decisions/0006-windows-installers.md).
- Ask SignPath Foundation to sign the installers of a tag. Azure Artifact Signing
  is the fallback. Owner decision, January 2, 2027. See
  [docs/decisions/0007-signed-installers.md](docs/decisions/0007-signed-installers.md).
- The look is inspired by Plexamp. The name, the icon, and every drawing are
  Crate's own. Do not copy Plexamp's logo or icons.
- Timed lyrics are copied as a sidecar `.lrc` file, on by default. Plain
  unsynced lyrics are not written. Owner decision, January 2, 2027. See
  [docs/aidlc/intents/270102-lyrics/intent.md](docs/aidlc/intents/270102-lyrics/intent.md).

---

## 3. Security invariants

- The local server listens on `127.0.0.1`, needs the launcher's key, and checks
  the `Host` header.
- The Plex token is encrypted on disk. It travels in a header, never in an
  address, and is never logged.
- A token is sent only to a server that has identified itself as the expected
  one.
- Text from Plex is data. It is never inserted as page code.
- By itself, Crate deletes only files that are in its own record. Another song is
  deleted only when a person picked it and confirmed, and only when Crate found it
  as a song in the music folder. Crate never leaves the music folder.

---

## 4. Validation gates

Run these before considering a change complete:

```bash
make verify
make check-app     # when crate/static/, crate/api/ or crate/messages/ changed
```

A change to Plex or to the player also needs the matching lines of
[docs/release-readiness.md](docs/release-readiness.md), with the real ones.

---

## 5. What is known about the real Plex server

Learned from Plex's documentation and from other open-source clients. The
simulated server in the tests repeats this behavior.

- `/children` answers with 20 songs unless the request says how many it wants.
- A conversion is refused with 400 unless a decision was asked for first, and
  unless the request names an MP3 target in `X-Plex-Client-Profile-Extra`.
- An MP3 file arrives without its ID3 tag, so it is smaller than the size in the
  library, and it has no name and no cover.
- A conversion has no length. Count the seconds to know whether it is complete.
- Only a single song says its sample rate. The list of songs does not.
- The account lists addresses that do not answer from here, and an address can
  belong to another device today.

---

## 6. Traps already sprung

- An album on its way is in the record too. Show it once.
- `keyed()` keeps elements between two drawings. Give each row a `paint()` and
  change texts in place, or a button is replaced under the finger. An element that
  is moved loses the focus, so those that leave are removed first.
- Hiding the button that has the focus sends `focusout` at once. Move the focus
  first, then hide.
- The `shelf` topic is sent again for each song. Keep it small. The page of the
  player asks for the details at `/api/contents`.
- An invisible element still catches clicks. The size of an album lies on top of
  its remove button.
- A page that is served with `script-src 'self'` cannot run
  `page.wait_for_function` with a text. Ask with `evaluate` in a loop.
- `concurrent.futures.TimeoutError` and a socket timeout are the same class. Use
  `wait()` to ask whether a song is ready.
- The player can come back between two lines of code. `Player` says that a player
  is here only after its record was read.
- On Windows, opening a hidden file for writing fails. The record is written
  under another name and then moved.
- Two starts at the same moment are normal: someone clicks again when nothing seems
  to happen. The lock decides who goes first. The note says where the other one is,
  and can be read while it is only half written.
- A program stops answering before Windows lets go of its files. Whoever replaces
  them waits until the process has ended.
- To a 32-bit program on 64-bit Windows, `PROGRAMFILES` is the folder for 32-bit
  programs. `PROGRAMW6432` names the other one.
- The Python inside the installer looks only where its `._pth` file says. It ignores
  `PYTHONPATH` and the folder of the script.
- A test that waits for "two songs are done" can miss that moment on a slow computer.
  Wait for "at least two", and let the simulated server be slow meanwhile.
- GitHub runs a step with `bash -e` and without `pipefail`. In `script | tee file`, a
  script that fails goes unnoticed.
- Some libraries install a stray package called `tests`. Without
  `tests/__init__.py`, Python finds that one before ours.

---

## 7. Working method and branch policy

TDD and clean architecture are the default. Prefer small, conventional commits.
Do not start or leave unrelated work while CI is red.

Follow [AI-DLC.md](AI-DLC.md) and [BRANCHING.md](BRANCHING.md):

- AI proposes. Léon decides. Each activity follows plan, ask, approve, build.
- Do not write product code for a feature until Léon records Gate 1.
- Open the pull request into `main`. Keep CI green.
- Merge to `main` only after Gate 2: Léon's approval, or a written delegation
  of that approval.
- Tag releases on `main` as `vX.Y.Z` after Léon's release decision.
- Keep English and French user-facing text in the same pull request.
- Delete the short-lived branch after merge.
