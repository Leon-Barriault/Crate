# AI-DLC for Crate

This repository uses the same AI-Driven Development Life Cycle (AI-DLC) as
[Kids Galaxy Projector](https://github.com/Leon-Barriault/kids-galaxy-projector).
AI drafts plans, stories, code, and tests. Léon decides. Every change is written
down in the repository, reviewed, and merged to `main` only after the quality
gates pass.

Read this file with [BRANCHING.md](BRANCHING.md), [DEVELOPMENT.md](DEVELOPMENT.md),
and [AGENTS.md](AGENTS.md). The decision to adopt this lifecycle is recorded in
[docs/decisions/0001-adopt-ai-dlc.md](docs/decisions/0001-adopt-ai-dlc.md).

## Principles

1. AI proposes. Léon decides.
2. Questions come before code. Intent, stories, acceptance criteria, and
   security constraints are agreed before an agent writes product code.
3. Intent, stories, units, Bolt plans, decisions, and gate results live in
   the repository next to the code.
4. Quality gates stay as they are: lint, architecture boundaries, unit and
   integration tests, the pages in a real browser, English and French parity,
   and the dependency audit.
5. A Bolt lasts hours to a day.
6. Work uses a short branch from `main` and a pull request to `main`.
7. Ceremony matches the change. A feature runs every step. A small fix runs
   a short path.

## The loop

Every activity follows the same loop:

1. **Plan.** Write what will be done, who reviews it, and how it will be
   checked.
2. **Ask.** Put open questions to Léon before implementation.
3. **Approve.** Léon approves the plan, or asks for changes.
4. **Build.** Implement only the approved work, with tests and docs.

After build, CI and review check the result against the acceptance criteria.
A failed check is fixed at the cause. The check itself is not weakened.

## Bolts and Units of Work

A **Bolt** is one short work cycle, measured in hours to a day. It replaces a
multi-week sprint. Each Bolt ends with a demo to Léon and a proposal for the
next Bolts.

A **Unit of Work** is a coherent slice of product change that can be built,
tested, and reviewed on its own. A Bolt may deliver one unit, or a small set of
units whose dependencies are already done.

## Phases

### Inception

Inception turns Léon's intent into an approved plan.

| Step | Who | Output |
|---|---|---|
| Intent capture | Léon states the goal. Dev Team writes it down. | `docs/aidlc/intents/<YYMMDD>-<slug>/intent.md`, with drawings when a screen changes |
| Specialist review | Product and UX, Security, Architecture and code quality | Notes and questions in `intent.md` |
| Stories and units | Dev Team | `stories.md`, `units.md` |
| Bolt plan | Dev Team | `bolt-plan.md` |
| Human gate 1 | Léon | Approval recorded in `gates.md` |

Before Construction starts, every acceptance criterion maps to a story, every
story maps to a unit, and every unit maps to a Bolt.

Templates and folder layout are in [docs/aidlc/](docs/aidlc/README.md).

### Construction

Construction delivers one Bolt at a time.

| Step | Who | Output |
|---|---|---|
| Design for the Bolt | Dev Team | Short design notes. An ADR in `docs/decisions/` when the decision is lasting. |
| Implementation | Agent on a short branch from `main` | Code, tests, docs, English and French together |
| Automated verification | CI | Green checks on the pull request |
| Review | Security, Architecture and code quality | Comments, and fixes on the same branch |
| Human gate 2 | Léon approves the merge, or delegates that approval in writing | Merge to `main`. Branch deleted. |

Rules inside Construction:

- Name the tests and acceptance checks in the Bolt plan before coding.
- Report results against each acceptance criterion.
- Never block a Bolt on an unrelated dependency bump.
- A red pipeline blocks the merge.

### Operations

Operations puts a tagged `main` on the laptop, checks it with the real server and
the real player, and feeds the next Inception.

| Step | Who | Output |
|---|---|---|
| Release | Dev Team tags `vX.Y.Z` on `main` after Léon's release decision | Tag, and notes moved from `UNRELEASED.md` to `CHANGELOG.md` |
| Physical validation | Léon, using [docs/release-readiness.md](docs/release-readiness.md) | Checklist result |
| Maintenance | Grouped Dependabot pull requests, pip-audit | Reviewed and merged like any other pull request |
| Feedback | What Léon hears and sees | A new `intent.md` in Inception |

## Human gates

Léon is the Human-in-the-Loop owner.

| Gate | When | Léon decides |
|---|---|---|
| Gate 1 | End of Inception | Intent, stories, acceptance criteria, and Bolt plan |
| Gate 2 | End of a Construction Bolt | Merge to `main`, or a request for changes |
| Release | Before tagging `vX.Y.Z` | Whether the version is good enough for daily use |

Specialist reviews advise. They do not replace Léon's approval. Record each
decision in `gates.md` with the date and time in America/Toronto.

## Profiles

Ceremony scales with the change.

| Profile | Use when | Path |
|---|---|---|
| `feature` | New or changed product behavior | Full Inception, then Construction, then the release check |
| `bugfix` | A defect with a known expected result | Short problem statement, then Construction. Still needs green CI, review, and Gate 2. |
| `docs` | Documentation or process text only | Short intent, Construction, Gate 2 |
| `deps` | A grouped Dependabot update | Construction only, on its own schedule |

## Speed and quality rules

1. Every change is a short branch from `main` with a pull request to `main`.
2. Dependabot opens one grouped pull request per ecosystem on each weekly run.
3. No quality gate is removed to go faster.
4. Any user-facing string or user guide change updates English and French in the
   same pull request. `README.fr.md` follows `README.md`.
5. The security invariants below stay in force.
6. Each Bolt ends with a demo to Léon and the next proposed Bolts.

## Security invariants

- Crate answers only to the computer it runs on, and only to its own page.
- Crate never sees the Plex password. The token is encrypted on disk and appears
  in no log, no address, and no commit.
- The page loads nothing from the internet.
- Crate deletes only files that Crate wrote, and never leaves the music folder.

These rules are part of every Bolt that touches Plex, the local server, or the
player.

## Metrics

Measure these from GitHub. They are simple counts, not a dashboard.

- Lead time per Bolt: from Gate 1 approval to merge on `main`.
- Waiting time at human gates: from "ready for Léon" to his decision.
- CI cycles per merged pull request.
- Regressions found with the real player after merge.
