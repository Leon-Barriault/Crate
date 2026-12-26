# Adopt AI-DLC and the development guidelines

Status: accepted.
Date: 2026-12-26.
Owner approval: Léon.

## Context

Crate started as an empty repository. Léon wants clear guidelines from the first
commit: what is agreed before code is written, what has to pass before a change
is merged, and who decides.

## Decision

1. The project adopts AI-DLC as documented in [AI-DLC.md](../../AI-DLC.md).
   Léon holds Gate 1, Gate 2, and the release decision.
2. Delivery is trunk-based, as documented in [BRANCHING.md](../../BRANCHING.md).
3. Clean architecture, one set of lint rules, conventional commits, tests before
   merge, English and Canadian French parity, grouped dependency updates, and
   pinned GitHub Actions are part of the guidelines. CI enforces what a machine
   can check.
4. Crate has its own checks for its own risks: the pages in a real browser, and a
   simulated Plex server.
5. The licence is MIT, by Léon's decision.

## Consequences

- The first commit goes straight to `main`, because an empty repository has
  nothing to branch from. Every later change uses a pull request.
- A change to the guidelines needs a decision record.
