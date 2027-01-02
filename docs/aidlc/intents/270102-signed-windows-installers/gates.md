# Gate log

Intent: 270102-signed-windows-installers
Times are America/Toronto.

## Gate 1: Inception

- Ready for Léon: 2027-01-02, 09:31
- Decision: approve
- Decided at: 2027-01-02, 09:44
- Notes: Try SignPath Foundation first. Azure Artifact Signing stays the
  fallback if SignPath refuses or takes too long. Do not create an account or
  submit the application in this work. README and guide, in English and
  Canadian French, may say that SmartScreen can still warn while the signature
  is new, and that the publisher shown will be SignPath Foundation. Sign only
  the installers of a tag. The certificate is SignPath Foundation's. Inno Setup
  keeps Léon as AppPublisher. Leave out the Microsoft Store.

Approved artifacts:

- intent.md
- stories.md
- units.md
- bolt-plan.md

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | | | | | |
| B2 | | | | | |

## Release

- Tag:
- Ready for Léon:
- Decision: approve | request changes
- Decided at:
- Physical checklist: docs/release-readiness.md
- Notes:
