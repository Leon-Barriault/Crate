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

- Tag:
- Ready for Léon:
- Decision:
- Decided at:
- Physical checklist: docs/release-readiness.md
- Notes:
