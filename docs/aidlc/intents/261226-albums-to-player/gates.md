# Gate log

Intent: 261226-albums-to-player
Times are America/Toronto.

## Gate 1: Inception

- Ready for Léon: 2026-12-26, 09:28
- Decision: approve
- Decided at: 2026-12-26, 09:38
- Notes: Léon chose the original files as the default, not MP3, and the MIT
  licence. Both are recorded in intent.md.

Approved artifacts:

- intent.md
- stories.md
- units.md
- bolt-plan.md

### Bolt B2

- Asked: 2026-12-26, 10:41. Should Crate also delete songs it did not copy, asking
  each time, although that is permanent?
- Decision: approve
- Decided at: 2026-12-26, 10:55
- Notes: changes the rule that Crate deletes only its own files. See
  [0005](../../../decisions/0005-songs-that-crate-did-not-copy.md).

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | [#1](https://github.com/Leon-Barriault/Crate/pull/1) | 2026-12-26, 10:19 | request changes | 2026-12-26, 10:22 | Léon signed in and copied songs with the real server and player. He asked to see everything on the player and to remove single songs too. Added to story 4. |
| B1, second round | [#1](https://github.com/Leon-Barriault/Crate/pull/1) | 2026-12-26, 10:40 | approve | 2026-12-26, 10:55 | Merge into `main`. Léon also decided that Crate may delete songs it did not copy, asking each time. That becomes Bolt B2, with its own pull request. |
| B2 | [#2](https://github.com/Leon-Barriault/Crate/pull/2) | 2026-12-26, 11:07 | approve | 2026-12-26, 12:15 | Merge into `main`. Deleting a song on the real player is still to be tried, with the installed version. |

## Release

- Tag: v0.1.0, together with
  [261226-windows-installers](../261226-windows-installers/gates.md)
- Ready for Léon: 2026-12-26, 13:45
- Decision:
- Decided at:
- Physical checklist: [docs/release-readiness.md](../../../release-readiness.md), on
  Léon's laptop, with his own server and player
- Notes: the installed version, 2026-12-26, 13:25

| # | Result |
|---|---|
| 1, 3, 4, 8 | Done. Léon signed in, copied an album, ejected the player and played the album: "it works" |
| 2 | Done in the morning, with Crate started from its code. GitHub checks it with the installed one |
| 7 | Done for one song that Crate did not copy. A whole album: only with the simulated player |
| 5, 6, 9 | Not reported. Checked only with the simulated player |
