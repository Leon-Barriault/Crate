# Gate log

Intent: 261226-windows-installers
Times are America/Toronto.

## Gate 1: Inception

- Ready for Léon: 2026-12-26, 11:16
- Decision: approve
- Decided at: 2026-12-26, 11:17
- Notes: both kinds, and no signature in the first version.

Approved artifacts:

- intent.md
- stories.md
- units.md
- bolt-plan.md

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | [#3](https://github.com/Leon-Barriault/Crate/pull/3) | 2026-12-26, 12:14 | approve | 2026-12-26, 12:15 | Merge into `main` after #2, so that the installers include it. Both installer checks become required. |

## Release

- Tag: v0.1.0, together with
  [261226-albums-to-player](../261226-albums-to-player/gates.md)
- Ready for Léon: 2026-12-26, 13:45
- Decision: approve
- Decided at: 2026-12-26, 13:50
- Physical checklist: [docs/release-readiness.md](../../../release-readiness.md)
- Notes:

| # | Result |
|---|---|
| 10 | Done. 3.14.11 is the newest 3.14 on python.org, 2026-12-26 |
| 11 | Installed and opened on Léon's laptop, from the build of `main`. He did not say what Windows answered |
| 12 | Done on that same laptop. Not tried on a second computer |
| 13 | Not checked. There is no 32-bit computer here |
