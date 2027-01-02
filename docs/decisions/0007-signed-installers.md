# Signed installers

Status: accepted.
Date: 2027-01-02.
Owner decision: Léon. Try SignPath Foundation first. Azure Artifact Signing is
the fallback if SignPath refuses, or takes too long.

## Context

The installers of 0.1.0 are not signed. Windows can say that it protected the
PC. Where Smart App Control is on, Windows blocks the file and offers no way
through. [Decision 0006](0006-windows-installers.md) left that first version
unsigned.

A signature lets Smart App Control see a publisher. It does not promise that
SmartScreen stays quiet while the signature is new. The publisher on a
SignPath Foundation certificate is SignPath Foundation, not Léon. The
installer still names Léon as `AppPublisher`.

## Decision

1. Ask SignPath Foundation for free signing of this MIT project. Do not buy a
   certificate, and do not open an Azure account, unless that request is
   refused or takes too long.
2. Sign only the installers of a tag. A pull request stays unsigned, and needs
   no SignPath secret.
3. Until the repository has the SignPath token and the SignPath names, a tag
   still publishes unsigned installers, and the checks stay green.
4. Once those values are there, a tag signs the uninstaller first, builds the
   installer around that signature, then signs the installer. A signature that
   does not verify stops the release.
5. Python's own files keep the signature of the Python Software Foundation.
6. The README and the guide, in English and Canadian French, say that
   SmartScreen may still warn while a signature is new, and that the publisher
   shown will be SignPath Foundation.
7. The Microsoft Store stays out of scope.

## Why SignPath cannot sign the finished installer alone

Inno Setup starts by copying itself to a temporary folder, and the uninstaller
is that same program. Signing `Crate-Setup-….exe` afterwards does not sign
those copies. Inno Setup's `SignedUninstaller` embeds a signature in the
uninstaller. With no SignPath key on the runner, the first compile writes the
unsigned uninstaller and stops. SignPath signs that file. The second compile
puts the signature into the installer. Then SignPath signs the installer.

Each of those two requests, for each of the two installers, waits for a person
to approve it in SignPath.

## Consequences

- SignPath Foundation may refuse. For a program that people download, it asks
  for a reputation that can be checked. Crate is new. The application text is
  in the intent folder. Léon submits it himself.
- The README of 0.1.0 still tells people how to get past the warning for that
  unsigned version.
- The first signed tag needs the release notes to say what Windows then shows.
