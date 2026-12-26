# Windows installers

Status: accepted.
Date: 2026-12-26.
Owner decision: Léon (both kinds, and no signature at first).

## Context

Running Crate from its code needs Python and a command line. That is fine for one
laptop, and too much for everyone else.

## Decision

1. An installer puts two folders next to each other: `crate/` as it is in the
   repository, and the embeddable package of Python from python.org. The entry in the
   Start menu starts that Python with `Crate.pyw`.
2. There is one installer for 64-bit Windows and one for 32-bit Windows 10. They come
   from the same script, with the same tests.
3. It installs for one user, in that user's folder. It needs no administrator.
4. Before files are replaced or removed, Crate is asked to end, with `--quit`. It
   refuses while it is copying, and then the installer waits or gives up.
5. Removing Crate asks whether to forget the sign-in. Without an answer it stays.
6. Inno Setup builds the installers, on GitHub only. Everything that is downloaded for
   that has a fixed checksum.
7. A tag on `main` publishes both. Nothing else does.

## Why not something else

- **PyInstaller or Nuitka** make an .exe that nobody signed and nobody has seen
  before. That is what virus protection stops. The programs in our installer are
  signed by the Python Software Foundation.
- **MSIX or the Microsoft Store** need a signature first.
- **WiX (MSI)** is made for administrators who manage many computers.

## Consequences

- The installer itself is not signed, so Windows shows a warning. The README and the
  guide say what to do. A signature is the next step once there is a version to show.
- Where Smart App Control is turned on, Windows blocks what is not signed, and
  [has no exception for a single program](https://support.microsoft.com/windows/smart-app-control-faq-285ea03d-fa88-4d56-882e-6698afdb7003).
  Those people cannot use Crate before it is signed.
- Crate is responsible for the Python it brings. A security fix in Python means a new
  version of Crate.
- Running Crate from its code keeps working. Both share the same settings, and each
  can replace the other one while it is open.
