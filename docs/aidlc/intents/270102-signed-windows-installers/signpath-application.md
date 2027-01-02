# SignPath Foundation application

Léon submits this himself, at [https://signpath.org/apply](https://signpath.org/apply).
Nobody else creates the account or sends the form.

The form fields below are the ones in SignPath's OSS request form, checked on
2027-01-02 ([form](https://signpath.org/assets/OSSRequestForm-v4.xlsx),
[terms](https://signpath.org/terms.html)). If the live form uses other labels,
paste the same answers into the matching fields.

SignPath may refuse. For a program that people download, the terms ask for a
reputation that can be checked. Crate has one release, from 2026-12-26. Say
only what is true on the day of the application. If the form asks for stars or
downloads, read those numbers that day. Do not invent them.

## Before sending

1. Turn on multi-factor authentication for the GitHub account, and later for
   the SignPath account.
2. Merge the change that adds the code signing policy to the README, the
   French README, `SECURITY.md`, and the release notes. SignPath asks for that
   policy on the home page and the download page.
3. Leave the application until those pages are on `main`.

## Answers

| Field | Answer |
|---|---|
| Name | Crate (Leon-Barriault) |
| Handle | crate-leon-barriault |
| Type | Program |
| License | MIT. https://opensource.org/license/mit |
| Repository URL | https://github.com/Leon-Barriault/Crate |
| Homepage URL | https://github.com/Leon-Barriault/Crate |
| Download URL | https://github.com/Leon-Barriault/Crate/releases |
| Privacy Policy URL | https://github.com/Leon-Barriault/Crate/blob/main/SECURITY.md |
| Wikipedia URL | Leave empty. |
| Tagline | Copy albums from your own Plex server to an MP3 player. |
| Description | Crate is a Windows program for people who keep music on their own Plex server and listen on an MP3 player that the computer shows as a drive. It signs in on Plex's page, shows the albums, and copies the ones a person chooses, with their names and covers. It speaks English and Canadian French. The source is public, and the licence is MIT. |
| Reputation | Fill in the numbers from that day. Suggested text: Crate was first released as v0.1.0 on 2026-12-26, from https://github.com/Leon-Barriault/Crate/releases/tag/v0.1.0. The repository is https://github.com/Leon-Barriault/Crate. On the day of this application it had [stars] stars, [forks] forks, and [downloads] downloads of the release files. There is no press article and no Wikipedia page. |
| User Full Name | Léon's own name, as he wants it on the SignPath account. |
| User Email | The address that should receive SignPath's mail. |
| Build System | GitHub Actions |
| Terms | I hereby accept the terms of use |

The name is qualified because "Crate" alone is a common word. The handle uses
letters, digits, and hyphens only.

## After SignPath answers

If they refuse, or do not answer, the fallback is Azure Artifact Signing, and
that waits for a new decision before anyone buys it.

If they accept:

1. Install the SignPath GitHub App on `Leon-Barriault/Crate`.
2. In SignPath, add the trusted build system GitHub.com and link it to the
   project. The repository URL must be `https://github.com/Leon-Barriault/Crate`.
3. Create two artifact configurations, `uninstaller` and `installer`, from
   `.signpath/artifact-configurations/uninstaller.xml` and
   `.signpath/artifact-configurations/installer.xml`.
4. Create a signing policy that requires approval, verifies origin, and allows
   tags. A tag is not the branch `main`. If SignPath can allow only branch
   names, ask them how a tag release is meant to be signed, and do not weaken
   the review of `main` to get around that.
5. Create an API token for a user who may submit signing requests.
6. On the GitHub repository, add the secret `SIGNPATH_API_TOKEN`, and the
   variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, and
   `SIGNPATH_SIGNING_POLICY_SLUG`.
7. The next tag then waits for approval in SignPath: the uninstaller and the
   installer, for 64-bit and for 32-bit. Approve each request after reading it.
8. Before telling people the warning is gone, run the installer checks in
   [docs/release-readiness.md](../../../release-readiness.md), including Smart
   App Control when there is such a computer.

The first signed version also needs its release notes to stop saying that
Crate is not signed yet.
