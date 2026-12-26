# AI-DLC records

This folder holds the written record of each intent: the problem, the stories,
the units of work, the Bolt plan, and Léon's gate decisions.

The lifecycle itself is described in [AI-DLC.md](../../AI-DLC.md).

## Layout

```text
docs/aidlc/
├── README.md
├── templates/
│   ├── intent.md
│   ├── stories.md
│   ├── units.md
│   ├── bolt-plan.md
│   └── gates.md
└── intents/
    └── <YYMMDD>-<slug>/
        ├── intent.md
        ├── stories.md
        ├── units.md
        ├── bolt-plan.md
        └── gates.md
```

Create one folder per intent. Use the date the intent was captured and a short
slug, for example `docs/aidlc/intents/261226-albums-to-player/`.

Copy the files from `templates/` and fill them in. Keep the same headings so a
later reader can find the problem, the acceptance criteria, and the approval.

A `bugfix` or `docs` profile may keep `intent.md` and `gates.md` only, plus a
short Bolt plan when more than one change is involved.

## Templates

| File | Purpose |
|---|---|
| [templates/intent.md](templates/intent.md) | Problem, users, outcome, scope, constraints, open questions |
| [templates/stories.md](templates/stories.md) | User stories with testable acceptance criteria |
| [templates/units.md](templates/units.md) | Units of work and their dependencies |
| [templates/bolt-plan.md](templates/bolt-plan.md) | Ordered Bolts, size in hours, verification commands |
| [templates/gates.md](templates/gates.md) | Gate 1, Gate 2, and release decisions |

## Rules

- Do not start Construction for a `feature` until Gate 1 is recorded.
- Map every acceptance criterion to a story, every story to a unit, and every
  unit to a Bolt before coding.
- Record Léon's decision, the date, and the time in America/Toronto.
- Keep English and French copy needs visible in the stories when the change
  touches user-facing text.
