# Adopt the development guidelines of Kids Galaxy Projector

Status: accepted.
Date: 2026-12-26.
Owner approval: Léon.

## Context

Crate started as an empty repository. Léon asked for it to follow the same
development guidelines as
[Kids Galaxy Projector](https://github.com/Leon-Barriault/kids-galaxy-projector),
so that one way of working covers both projects.

## Decision

1. The project adopts AI-DLC as documented in [AI-DLC.md](../../AI-DLC.md).
   Léon holds Gate 1, Gate 2, and the release decision.
2. Delivery is trunk-based, as documented in [BRANCHING.md](../../BRANCHING.md).
3. Clean architecture, the lint rules, conventional commits, tests before merge,
   English and Canadian French parity, grouped dependency updates, and pinned
   GitHub Actions are the same as in Kids Galaxy.
4. What exists only for tablets, projectors, containers, and certificates is
   left out. Crate has its own checks for its own risks: the pages in a real
   browser, and a simulated Plex server.
5. The licence is MIT, by Léon's decision. Kids Galaxy keeps its own.

## Consequences

- The first commit goes straight to `main`, because an empty repository has
  nothing to branch from. Every later change uses a pull request.
- A change to the guidelines of one project does not change the other. Copy it
  on purpose, with a decision record.
