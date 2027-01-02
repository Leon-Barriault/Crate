# Intent: signed Windows installers

- Date: 2027-01-02
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

The installers of Crate 0.1.0 are not signed. Windows then says that it
protected the PC, because it does not know who made the file. A person can
still choose **More info**, then **Run anyway**. Where Smart App Control is
turned on, Windows offers no such choice, and Crate cannot be used there.

[Decision 0006](../../../decisions/0006-windows-installers.md) left the first
version unsigned, and named a signature as the next step once there was a
version to show. That version is 0.1.0.

## Users

Anyone who downloads Crate, including people whose Windows 11 has Smart App
Control turned on. Léon, who wants to send a link that opens without that
warning, or at least with his name on it.

## Outcome

The two installers that a tag publishes are signed. Windows can see who made
them. A computer with Smart App Control can install Crate and open it. The
README and the guide say what Windows still shows while the signature is new.

## In scope

- Sign the 64-bit installer and the 32-bit installer that a tag on `main`
  publishes.
- Sign what Inno Setup runs while it installs and while it removes Crate: the
  installer, its temporary copies, and the uninstaller.
- Keep the signatures of the Python files that python.org already signed.
- Timestamp every signature, and refuse to publish a file whose signature does
  not verify.
- Sign only on the workflow for a tag. Pull requests keep building unsigned
  installers, so a fork cannot reach the signing identity.
- English and Canadian French in the README, the guide, and the release notes.
- A lasting decision that replaces "the first version is not signed".

## Out of scope

- Buying a certificate, creating an Azure account, or changing GitHub secrets
  in this Inception. Those wait for Gate 1, and Léon does the purchases and
  the identity checks himself.
- The Microsoft Store, and an MSIX package.
- Signing the builds of a pull request.
- An edition for ARM, and an installation for all users.
- Playlists and lyrics. Those are separate intents.

## Constraints

- The constraints of the first version stay in force.
- Python comes from python.org, with a fixed checksum, and its files are not
  changed. Their own signatures stay valid.
- The installers are built on GitHub from the code in `main`. The private
  signing key never enters the repository, a log, or a pull request.
- A secret that can sign is available only to the workflow that publishes a
  tag.
- English and French change together.
- Nothing is bought, and no account is created, until Léon approves Gate 1.

## What was checked before writing this plan

Checked on 2027-01-02. Prices are the ones the seller's own page showed that
day, in the currency of that page. Tax and the Canadian dollar amount can
differ.

### What signing does, and what it does not do

- **Smart App Control** lets a file run when Microsoft's cloud says it is
  safe, or when the file has a valid signature. An unsigned file with no
  reputation is blocked, and there is no exception for one program.
  ([how it works](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions),
  [what to sign](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/smart-app-control)).
  Microsoft names Artifact Signing, formerly Trusted Signing, as a way to
  sign for Smart App Control
  ([sign for Smart App Control](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control)).
- **SmartScreen** still looks at reputation after a file is signed. A newly
  signed file can still show a warning, with the publisher's name, until the
  file or the publisher has been seen enough. Microsoft says this can take
  several weeks and hundreds of clean installs. An EV certificate no longer
  skips that wait: since 2024, EV and OV behave the same for SmartScreen
  ([SmartScreen reputation](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation),
  [signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)).
- So a signature is what Smart App Control needs. It is not a promise that
  "Windows protected your PC" disappears on the first download.

### What Crate itself must sign

Crate does not ship a `Crate.exe`. The Start menu starts `pythonw.exe`, which
python.org already signs, and that program runs `Crate.pyw`. The files Windows
meets first are the installer, the temporary copies Inno Setup makes of it,
and the uninstaller. Inno Setup's `SignTool` signs those when the compiler is
told to
([SignTool](https://jrsoftware.org/inno-setup/documentation/topic_setup_signtool.htm),
[SignedUninstaller](https://jrsoftware.org/inno-setup/documentation/topic_setup_signeduninstaller.htm)).
Signing the finished `.exe` afterwards leaves the temporary copies unsigned,
and security software can then stop the installer.

The Python files stay as python.org signed them. Signing them again would
replace a signature Windows already trusts.

### Options

| Option | Cost | Can Léon, in Québec, get it? | Smart App Control | SmartScreen |
|---|---|---|---|---|
| Azure Artifact Signing, Basic, Public Trust | USD 9.99 a month, 5,000 signatures. Not pro-rated. Billing starts when the account is created. ([pricing](https://azure.microsoft.com/en-us/pricing/details/artifact-signing/)) | Yes. Individual developers must be in the United States or Canada. The Azure billing account must be of type Individual, and the legal name and address must match the government ID. A paid subscription is required: free, trial and sponsored subscriptions are refused. ([quickstart](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart), [FAQ](https://learn.microsoft.com/en-us/azure/artifact-signing/faq)) | Designed for it. Public Trust is the model Microsoft names for Smart App Control. ([trust models](https://learn.microsoft.com/en-us/azure/artifact-signing/concept-trust-models)) | Reputation builds over time. A warning can still appear at first. |
| SignPath Foundation | Free, if the project is accepted. ([terms](https://signpath.org/terms.html)) | The project applies. Acceptance is SignPath's decision. For a program that people download, they ask for a reputation that can be checked. Crate 0.1.0 is a week old. | A certificate from a CA that Windows trusts can satisfy the signature check. The publisher shown is SignPath Foundation, not Léon. | Same reputation wait as any trusted certificate. |
| Certum Open Source, cloud | EUR 49 a year, from Certum's shop. 5,000 signatures a month. ([shop](https://shop.certum.eu/open-source-code-signing-on-simplysign.html)) | Individuals only. Certum asks for identity, a utility bill, and a public project that shows Léon's link to it. The certificate says "Open Source Developer" and is revoked if Certum finds commercial use. ([documents](https://support.certum.eu/en/code-signing-required-documents/)) | A trusted signature can satisfy the signature check. | Reputation builds over time. |
| A certificate from a CA, individual or OV, with a cloud key or a token | SSL.com individual: USD 129 a year, plus eSigner from USD 15 a month or a YubiKey at USD 379 ([IV](https://www.ssl.com/products/software-integrity/code-signing/iv/), [eSigner](https://www.ssl.com/products/software-integrity/signing-service/)). Certum Standard cloud: EUR 209 a year ([shop](https://shop.certum.eu/standard-code-signing-in-the-cloud.html)). DigiCert: from USD 696 a year; a DigiCert token is USD 120 more ([DigiCert](https://www.digicert.com/signing/code-signing-certificates), [token](https://knowledge.digicert.com/alerts/code-signings-new-private-key-storage-requirement)). Sectigo: from USD 536.25 a year on the five-year option, token included ([Sectigo](https://www.sectigo.com/ssl-certificates-tls/code-signing)). | Yes, in general. The CA checks identity. Since June 2023 the private key must live on certified hardware or a signing service, not in a downloadable file ([CA/Browser Forum](https://cabforum.org/working-groups/code-signing/requirements/)). A certificate lasts at most 459 or 460 days. | Yes, when the CA is trusted by Windows. | Same as Artifact Signing: reputation builds over time. EV costs more and no longer skips SmartScreen. |
| Microsoft Store | Free for an MSIX package, which the Store re-signs. | A developer account. | Store apps are signed by Microsoft. | No SmartScreen warning for a Store install. |
| Self-signed, or no signature | Free | Already the case. | Blocks, unless the file already has a reputation. | "Windows protected your PC", or a block. |

Microsoft's own comparison, updated 2026-11-10, recommends Artifact Signing
for an app that is not in the Store, when the developer is in the United
States or Canada
([signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)).

### Why Artifact Signing is the recommendation

- Léon is an individual in Québec, which is one of the two places Microsoft
  accepts for an individual Public Trust certificate.
- The key stays in Microsoft's hardware. GitHub can sign without a USB token
  and without a client secret, by OpenID Connect
  ([OIDC](https://github.com/Azure/artifact-signing-action/blob/main/docs/OIDC.md)).
- The certificate lasts 72 hours and is renewed every day. A timestamp made
  while it was valid keeps the signature valid afterwards. Microsoft's
  timestamp address is `http://timestamp.acs.microsoft.com`
  ([certificates](https://learn.microsoft.com/en-us/azure/artifact-signing/concept-certificate-management)).
- Basic covers 5,000 signatures a month. One release of Crate signs a handful
  of files, twice. Pull-request builds stay unsigned, so they spend none of
  that quota.
- The yearly cost is about USD 120, close to a cheap individual certificate,
  and the signing service is included. Certum's open-source certificate is
  cheaper, and it ties the name on the file to "Open Source Developer" and
  forbids commercial use. SignPath is free, and it may say no.

Artifact Signing does not issue EV certificates. That does not matter here:
EV no longer changes SmartScreen.

One Microsoft page says Artifact Signing's CAs are leaving the public CCADB
list and remain on the Windows Platform Trust List, and that Windows continues
to trust them
([certificate management](https://learn.microsoft.com/en-us/azure/artifact-signing/concept-certificate-management)).
The trust-model page still says the Public Trust root is in the Microsoft
Root Certificate Program, and names Smart App Control as a supported use.
The first signed release has to be tried on a real Windows, including one
with Smart App Control, before anyone treats the warning as gone.

### What a release would sign

On the workflow for a tag, after the unsigned installers have already been
installed, opened, updated and removed:

1. Sign with Inno Setup's `SignTool`, so the installer, its temporary copies
   and the uninstaller are signed together.
2. Timestamp with `http://timestamp.acs.microsoft.com`, SHA-256.
3. Verify with `signtool verify /pa`, and verify the uninstaller after a
   silent install.
4. Install, open, update and remove the signed installers, as today.
5. Write the checksums of the signed files. The release publishes those
   files, not the unsigned ones.

GitHub Actions would use OpenID Connect. The repository would hold
`AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`, plus the
account name, the certificate profile and the regional endpoint. Those
values identify the signing account. They are not the private key. The
federated credential is limited to the release workflow. A pull request
never receives permission to sign.

The GitHub Action and `azure/login` are pinned to a commit, like the other
actions. The signing step runs only on `windows-latest`, which the Artifact
Signing action requires.

## What it costs

- About USD 9.99 a month, from the day the Artifact Signing account exists,
  including months with no release. Identity validation can take 1 to 30
  business days, and billing does not wait for it.
- A paid Azure subscription, separate from that monthly price. Microsoft
  does not publish a minimum for pay-as-you-go beyond the signing charge
  itself.
- Léon's legal name, and his city, province and country, appear on the
  certificate. The street address and the email do not
  ([quickstart](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart)).
- Identity validation has to be renewed. Microsoft sends reminders from 60
  days before it expires. If it expires, signing stops.
- The README can no longer promise that **Run anyway** is the whole story.
  A new signature can still meet SmartScreen until reputation builds.

## Questions, for Gate 1

1. **Which signing service.** Proposed: Azure Artifact Signing, Basic,
   Public Trust, as an individual in Canada. SignPath Foundation stays a
   later try if Léon wants a free signature and is willing to wait for a
   reputation. A CA certificate is the fallback if Microsoft refuses the
   identity check.
2. **What Windows may still say.** Proposed: sign, and tell people in both
   languages that a new signature can still meet a SmartScreen warning, with
   the publisher's name, until reputation builds. Smart App Control is the
   block that a signature is meant to lift.
3. **When to sign.** Proposed: only the installers of a tag. Pull-request
   builds stay unsigned.
4. **The name on the certificate.** Proposed: Léon's legal name, as
   Microsoft takes it from the Azure billing account. The installer already
   names him as publisher.
5. **The Microsoft Store.** Proposed: leave it out. The Store was already
   out of scope for the installers.

## Specialist notes

### Product and UX

- The installer stays one page and one button.
- The README says which file to take, and what Windows may say the first
  time. It does not tell people to turn Smart App Control off.
- Until a signed version is released, the current sentences stay true.

### Security

- The private key never leaves Microsoft's hardware, and never enters GitHub.
- Only the tag workflow can sign. A pull request, including one from a fork,
  builds and tests an unsigned installer.
- Checksums are written after signing, so they match the files people
  download.
- Python's own signatures are left alone.
- A failed signature, a missing timestamp, or a publisher that is not the
  expected one stops the release.

### Architecture and code quality

- The app stays the same. Signing is a step of the installer build and of
  the release workflow.
- `check_installer.py` keeps the check that `pythonw.exe` is signed by the
  Python Software Foundation, and gains a check that the installer and the
  uninstaller are signed when the build was asked to sign.
- Pull-request CI stays green without any Azure account.
