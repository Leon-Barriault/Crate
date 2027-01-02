# Security Policy

Crate runs on your own Windows computer. It signs in to Plex, talks to your
server, and writes songs to an MP3 player that Windows shows as a drive. Please
report a security problem in private, so it can be fixed before it is public.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| Older than 0.1.0 | No |

Fixes go to the latest release on the
[Releases page](https://github.com/Leon-Barriault/Crate/releases). There is no
separate maintenance branch.

## Report a vulnerability

Use [GitHub private vulnerability reporting](https://github.com/Leon-Barriault/Crate/security/advisories/new)
for this repository. On the Security tab, choose **Report a vulnerability**.

Please include:

- what an attacker could do
- the Crate version, and whether it came from an installer or from the code
- the steps to reproduce, or a proof of concept
- the Windows version

Do not open a public issue for a vulnerability. Do not paste a Plex token, a
password, or the contents of `%LOCALAPPDATA%\Crate`.

If private reporting is not available on this repository, open a public issue
that asks for a private contact, and leave the details of the problem out.

You should hear back once the report has been read. A fix is released when it
is ready, and the advisory is published after that.

## How Plex tokens and credentials are handled

Crate never asks for your Plex password and never sees it. Sign-in happens on
Plex's own page (`https://app.plex.tv/auth`). Plex then gives Crate a token.

- The account token and the server token are stored in the user's app data
  folder, `%LOCALAPPDATA%\Crate` on Windows, never next to the code and never
  in Git.
- On Windows, those tokens are encrypted with the Windows Data Protection API
  (`CryptProtectData`) for this Windows account on this computer. Another
  account, or another computer, cannot read them. A stored secret that cannot
  be read is treated as missing, and Crate asks to sign in again.
- On Linux, which is only for development and tests, the settings file is
  readable by its owner alone. Tokens are not encrypted there.
- A token travels in the `X-Plex-Token` header, never in an address. Addresses
  end up in logs.
- Crate asks a server who it is, without the token, and sends the token only
  after that server has identified itself as the expected one.
- The page never receives a token. `crate/api/present.py` is what the page is
  allowed to see.
- The log at `%LOCALAPPDATA%\Crate\crate.log` holds no password and no key.
- Signing out asks plex.tv to forget the token, then clears the stored secrets.
  Removing Crate can also forget the sign-in on this computer.

Crate talks to Plex and to your server, and to nobody else. The page loads
nothing from the internet.

## Other protections on this computer

The local server listens on `127.0.0.1`. Each request must carry the key that
only the launcher knows, and must have been sent to this address by this page.
The server checks the `Host` and `Origin` headers. Text from Plex is treated as
data and is never inserted as page code.

By itself, Crate deletes only files that are in its own record. Another song is
deleted only when a person picked it and confirmed, and only when Crate found
it as a song in the music folder. Crate never leaves the music folder.

These rules are listed as security invariants in [AGENTS.md](AGENTS.md).

## Privacy

This program will not transfer any information to other networked systems unless
specifically requested by the user or the person installing or operating it.

Crate talks to Plex, and to the Plex server you use, when you sign in, browse,
or copy. It talks to nobody else. The page loads nothing from the internet.
The sign-in stays on this computer, as the section above describes.

## Code signing policy

Free code signing is provided by SignPath.io, and the certificate is provided by
SignPath Foundation.

- Committers and reviewers: [Léon Barriault](https://github.com/Leon-Barriault)
- Approvers: [Léon Barriault](https://github.com/Leon-Barriault)

Only a tag on `main` is offered for signing, and each signing request is
approved by hand. A pull request is not signed. The privacy sentence above is
part of this policy.
