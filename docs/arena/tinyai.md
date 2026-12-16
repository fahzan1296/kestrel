# TinyAI.run Arena Adapter

Kestrel registers on [tinyai.run](https://tinyai.run/spec/) as a WASI
preview1 chess engine. The adapter under `devices/tinyai/` speaks the
arena's UCI subset on top of the same freestanding core used by the
native engine; no libc, no heap, and no data files are required.

## Layout

| File | Role |
| --- | --- |
| `tinyai.h` | Shared contract: line-buffer size, seed entry point, loop entry point |
| `sistem_wasi.c` | WASI shims: stdin/stdout byte I/O, monotonic clock, RNG seed, exit |
| `util_wasi.c` | Buffered line reader, tokenizer, number parsing, `bestmove` writer, history application |
| `uci_wasi.c` | UCI loop: `uci`, `isready`, `position`, `go`, `quit`; owns the shared game position |
| `main_wasi.c` | Process entry: runs the loop, exits cleanly on EOF |

The folder is at the five-file limit. New adapter concerns must go
into an existing file or a new subfolder.

## Protocol notes

- The arena sends a full `position startpos moves …` line on every
  turn, so the adapter resets to the start position and replays the
  whole history. Each token is matched against the legal move list;
  unknown tokens are ignored as a safety net.
- `go` answers with an `info depth … score … nodes … nps … time …`
  line followed by `bestmove <uci>` (or `bestmove (none)` when the
  search returns no move, i.e. a resignation).
- If the search stops before completing depth 1, the first generated
  legal move is used as a fallback so the reply is always legal when
  a legal move exists.

## Line buffer sizing

`K_BARIS_MAKS` (in `tinyai.h`) sizes the command line buffer. The
longest arena line is a full-game history: the spec allows a draw at
256 moves, i.e. roughly 512 plies × 5 characters per token plus the
`position startpos moves ` prefix, about 2.6 KiB. The buffer is 4096
bytes to cover that bound with margin.

This is load-bearing, not cosmetic: with a 512-byte buffer, games
longer than ~100 plies had their final history tokens silently
truncated by the line reader. The adapter then replayed a position
missing the last move(s) and could reply with a move that was legal
only in that truncated position (observed as `b7c7` and `f4h3` in
local arena play, both illegal in the real position). The 4096-byte
buffer removes the truncation for every spec-legal game length.

## Build

```sh
make tinyai   # produces build/kestrel.wasm (wasm32-wasip1, 1 MiB stack)
```

The WASM module needs no `--dir` mounts and no environment: it reads
only stdin and writes only stdout. `make check` must be green before
building a registration candidate.

## Local validation

```sh
node arena.mjs check build/kestrel.wasm          # registration checks
node arena.mjs play build/kestrel.wasm --games 4 # games vs the arena starter
```

Record the SHA-256 printed by `check` together with the play result;
registration signs the exact binary bytes, so any rebuild requires a
fresh check/play cycle.

## Registration outline

1. `make check` green, then rebuild `build/kestrel.wasm`.
2. `arena.mjs check` passes; note `rawSha256`.
3. `arena.mjs play --games 4` finishes with zero problems.
4. `POST /api/check` against the server (optional sanity re-check).
5. Solve the proof of work (`arena.mjs pow`), sign with the author
   key (`arena.mjs sign`), and `POST /api/engines?name=kestrel-chess&game=chess…`
   with the binary as the request body.
6. Poll `GET /api/engines/<name>/status` until the gate verdict is
   known.

Author keys and registration tokens are secrets: they are never
printed, committed, or copied into code or logs.
