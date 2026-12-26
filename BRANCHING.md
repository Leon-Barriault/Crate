# Branching and Release Workflow

This repository uses a trunk-based flow on `main`. Day-to-day work, review, and
release tags all meet there. The lifecycle around that flow is
[AI-DLC.md](AI-DLC.md).

## Branch roles

### `main`

`main` is the integration branch, and what runs on the laptop.

- Start every short-lived branch from the current `main`.
- Open every pull request into `main`.
- Merge to `main` only after green CI, review, and Léon's approval, or an
  explicit written delegation of that approval.
- Tag released versions on `main`, for example `v1.0.0`.
- Keep `main` protected. On GitHub, the ruleset "Protect main" lets changes in only
  through a pull request with green checks, and blocks force pushes and deletion.
  It names each check, so a job that gets another name has to be renamed there too.

The first commit is the one exception: an empty repository has no `main` to
branch from.

### Short-lived working branches

Use a short branch from `main` for a feature, fix, documentation change,
experiment, or Bolt.

```text
feat/albums-to-player
fix/long-file-names
docs/french-guide
experiment/playlists
```

Rules:

1. Branch from the current `main`.
2. Keep the change focused on one Bolt or one grouped dependency update.
3. Run `make verify`.
4. Open a pull request into `main`.
5. Require green CI before merge.
6. Delete the branch after merge.

Experiments do not become product work merely because they run. Abandoned
alternatives are deleted.

### Urgent fixes

An urgent fix uses the same path as any other fix. There is no separate hotfix
branch and no back-merge.

### Releases

When Léon decides a version is ready:

1. Confirm the checklist in [docs/release-readiness.md](docs/release-readiness.md).
2. In a pull request, set the version in `crate/__init__.py`, and move the notes from
   [UNRELEASED.md](UNRELEASED.md) into [CHANGELOG.md](CHANGELOG.md) under
   `## [X.Y.Z] - date`.
3. Tag the merged commit on `main` as `vX.Y.Z`. The workflow "Release" then builds
   both installers, tries them out, and publishes them with those notes. When the tag,
   the code and the changelog do not agree, it publishes nothing.

There is no `release/x.y.z` branch.

## Normal lifecycle

```text
short branch from main
        │
        ▼
pull request to main
        │
        ▼
      main
        │
        ▼
     vX.Y.Z
```

## Commits

Small [conventional commits](https://www.conventionalcommits.org/): `feat`,
`fix`, `docs`, `test`, `refactor`, `perf`, `chore`, with a scope when it helps,
for example `fix(player): keep the order of the songs`. The body says why.

## Quality gates

A branch name does not make code safe. At minimum:

- lint, format, and architecture checks pass;
- unit and integration tests pass, on Linux and on Windows;
- the pages pass in a real browser when they change;
- English and French stay in parity;
- a release still needs the check with the real server and the real player.

A red pipeline blocks the merge.
