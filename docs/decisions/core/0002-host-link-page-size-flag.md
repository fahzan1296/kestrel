# ADR 0002 — Host link requires `-Wl,-z,max-page-size=4096`

- Status: accepted (2026-12-12) — applies to the C-era host link; the Rust build does not use the flag
- Context: host tests (`make test`) pass at `-O0` but crash with **SIGBUS (exit 135) with no output** at `-O1/-O2`.

## Evidence

Ptrace tracing (tracer `PTRACE_TRACEME` + single-step) shows fault before any user instruction runs:

```
signal=7 (Bus error)  pc=0x540000021c  x0=0x41f000  x1=0x1000  sp=…7ff8997410
```

Ptrace trace: first event = SIGBUS, not exec-stop → process dies when kernel maps ELF, not when test code runs. Binary program headers fail:

```
LOAD 0x000000 0x400000 … R E 0x10000
LOAD 0x00ffe8 0x41ffe8 filesz=0 memsz=8 RW 0x10000   <-- align 64K, vaddr≠offset (mod page)
```

Default `ld` uses `max-page-size=65536`; RW segment gets `p_align=0x10000` with `p_vaddr (0x41ffe8)` and `p_offset (0xffe8)` not congruent mod page, so kernel mis-maps `.bss` page.

## Decision

Host link uses `-Wl,-z,max-page-size=4096` (`.bss`/`.data`/`.text` congruent mod Linux page size). Equivalent proven options: `-Wl,-N`, `--nmagic`, and `-z,max-page-size=4096`.

## Consequences

- The C-era `host_link` rule in the Makefile carried this flag; do not remove it without a replacement if the C toolchain returns.
- Verification: `make test` green on `-O0`, `-O1`, `-O2` (1 pass, 0 fail).
- This constraint is specific to the host ELF loader; repo now only builds host, so no cross-links need exception.

## Current state

The engine is now Rust (ADR 0001, ADR 0008). The Rust host is built by `rustc`
without this link flag, and the flag is no longer present in the Makefile. The
record stays because the page-size congruence issue is a property of the ELF
loader, not of the C toolchain: if the Rust build is ever linked with a
different page size, the same failure mode returns.