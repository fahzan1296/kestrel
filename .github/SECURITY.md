# Security Policy

## Supported Versions

Security fixes are issued only for the **`main`** branch at the current
revision. Older generations (frozen tags) receive no backports.

| Version | Supported |
| --- | --- |
| `main` (mainline) | yes |
| frozen older generations/tags | no |

## Reporting a Vulnerability

**Do not open a public issue for a security vulnerability.**

Report privately, either channel:

- **GitHub Private vulnerability reporting** (Security tab → "Report a
  vulnerability") — preferred, it notifies maintainers directly.
- Email the maintainer: `fahzandewantara323@gmail.com`

Include: description, impact, reproduction steps (PoC), affected version or
commit, and a suggested fix if you have one.

## Our Commitment

- Acknowledgement of the report within **48 hours**
- Initial impact assessment and plan within **7 days**
- Credit to the reporter in the public advisory, unless anonymity is requested

## In Scope

- Buffer overflow/underrun, out-of-bounds reads or writes in bitboard
  arithmetic, hashing, table indexing, int8 evaluation, or search
- Memory-safety violations on the freestanding path (`src/core/`)
- Credential leaks, especially the Lichess token (read only from
  `LICHESS_TOKEN`, `./.env`, or `$HOME/secrets/.env`, and never printed)
- Builds that violate the `no_std` or purity gate invariants
- Unsafe parsing of untrusted inputs, including `.knn` model files

## Out of Scope

- Model strength or accuracy (measured by duel/SPRT, not security)
- Local denial of service requiring local code execution already
- Reports with no demonstrable security impact
