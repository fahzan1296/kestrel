# Lichess Bot

The Kestrel Lichess bot plays rated and casual standard chess games on
[lichess.org](https://lichess.org) as the bot account **Kestrel-2**. It is a
host-side Python tool under `tools/lichess/`; the engine binary and weights stay
exactly as shipped in the Kestrel 1 release.

## Layout

| Module | Role |
|---|---|
| `tools/lichess/bot.py` | CLI entry point and the event loop: incoming challenges, game threads, and the auto-seek thread |
| `tools/lichess/klien.py` | Token loading and berserk client construction (token via `Authorization: Bearer` request-session header) |
| `tools/lichess/kebijakan.py` | Accept/decline policy for incoming challenges |
| `tools/lichess/mesin.py` | Bridge to `mesin-host cari`: FEN/board tracking with python-chess, UCI parsing, legal-move fallback |
| `tools/lichess/uji/sokongan.py` | Shared test fixtures: fake engine session, controlled-status thread, log capture, `gameFull`/`gameState` builders |
| `tools/lichess/uji/host/uji_bot.py` | Host CLI tests: token loading, accept/decline policy matrix, seek cooldown |
| `tools/lichess/uji/host/uji_mesin_host.py` | Engine-bridge tests: output parsing, board construction, time limits, session recovery, move retry |
| `tools/lichess/uji/host/uji_watermark.py` | Unit tests for the per-game watermark and claimed-send map |
| `tools/lichess/uji/host/uji_guard.py` | Game-thread guard lifecycle tests (alive thread, dead thread, reconcile) |
| `tools/lichess/uji/host/uji_aliran.py` | Full game-flow integration: duplicate/stale events, empty moves, failed sends |

Dependencies are limited to the official Lichess client `berserk` (0.14.x)
and `python-chess`. `tools/check-pure.sh` whitelists `tools/lichess/` because
the bot is a host tool, not part of the freestanding engine binary.

## Challenge policy

Incoming challenges are decided by `kebijakan.keputusan()` in this order:
busy → variant → speed → opponent type → rated → clock bounds.

| Situation | Decision |
|---|---|
| A game is already active | Decline, reason `later` |
| Variant is not `standard` | Decline, reason `variant` |
| Speed is `ultraBullet` | Decline, reason `tooFast` |
| Speed is `correspondence`, or no time control | Decline, reason `tooSlow` |
| Opponent is human (default `hanya_bot`) | Decline, reason `onlyBot` |
| Rated game while `--tak-berrating` is set | Decline, reason `rated` |
| Clock limit outside `--jam-min-dtk`/`--jam-maks-dtk` | Decline, reason `timeControl` |
| Otherwise | Accept |

Reasons are the official Lichess decline enum. `--semua-manusia` disables the
bot-only rule and accepts human challenges as well.

## Auto-seek (bots only)

Auto-seek never challenges humans. A dedicated thread streams the online-bot
list (`GET /api/bot/online` via berserk) and challenges one bot at a time with
the configured clock (`--jam`, `--increment`) and rating mode. Seek is
triggered at startup, after a decline, and after a game finishes; a per-opponent
cooldown of 300 s prevents repeat challenges, and `--jeda-seek` spaces attempts
(default 45 s). While a game is active the seek thread stays idle.

Each accepted game runs in its own thread: the board is rebuilt from the
initial FEN plus every UCI move, and on our turn the bot asks the engine for
the best move at a fixed search depth (`--kedalaman`, default 8), validates it
against python-chess legality, and posts it. If the engine call fails or times
out (`--batas-detik`, default 30 s), the first legal move is played instead, so
a game never stalls on an engine error.

The seek thread also reconciles state against `GET /api/account/playing` on
every iteration: any game reported there but missing locally (e.g. its
`gameStart` event was lost when the event stream reconnected) is adopted and
gets a game thread immediately. Without this pass a missed `gameStart` would
leave the bot silently idle while its clock runs — observed live on
2026-12-15 and fixed the same day.

## Running

```bash
make mesin
python3 tools/lichess/bot.py \
  --mesin build/mesin-host \
  --model /tmp/models/kestrel-1.knn \
  --kedalaman 8
```

The token is read from `LICHESS_TOKEN`, then `./.env`, then
`$HOME/secrets/.env`; it is never printed. Without `--model`, the bot looks for
`/tmp/models/kestrel-1.knn`, then `models/kestrel-1.knn`, and finally plays
with the built-in PSQT evaluator.

## Verification (2026-12-15)

- `python3 tools/lichess/uji/host/uji_bot.py` — 7/7 tests pass.
- `python3 tools/lichess/uji/host/uji_mesin_host.py` — 8/8 tests pass.
- `python3 tools/lichess/uji/host/uji_watermark.py` — 2/2 tests pass.
- `python3 tools/lichess/uji/host/uji_guard.py` — 4/4 tests pass.
- `python3 tools/lichess/uji/host/uji_aliran.py` — 3/3 tests pass.
- `python3 tools/lichess/uji/host/keandalan/uji_sambung_ulang.py` — 6/6 tests pass.
- `make check` — 9/9 green (including the structure and purity gates).
- Deployed on an x86_64 Instabox VM: engine rebuilt there, weights verified by
  SHA-256 against the release asset, smoke search answered `e2e4` from the
  start position at depth 4.
- Account status confirmed online through the public API
  (`GET /api/users/status?ids=kestrel-2` → `"online": true`, title `BOT`).
- Bot log showed auto-seek challenges issued to online bot accounts
  (e.g. `leelaqueenodds`, `alliethechessbot`, `worstfish`).

## Troubleshooting

### Bot completely dead (`pgrep bot.py` returns nothing)

Symptom: the account stays offline and the last lines of `bot.log` are a
`requests.exceptions.ChunkedEncodingError: Response ended prematurely`
traceback out of `stream_incoming_events`. Berserk propagates transport
errors to the caller, and Lichess closing the event stream is routine — so a
single dropped stream used to kill the whole process with no supervisor.

Cure (in `tools/lichess/klien.py`): `aliran_event` supervises the stream —
network errors and 5xx responses are retried with exponential backoff
(1 s → 60 s, reset by any healthy event), while fatal API errors
(400/401/403, e.g. an invalid token) and `KeyboardInterrupt`/`SystemExit`
still terminate the process immediately. Every request goes through
`SesiBerserk`, which imposes a (10 s connect, 120 s read) timeout, so a
half-dead socket raises `ReadTimeout` instead of hanging forever. Duplicate
events after a reconnect are harmless: the per-game watermark in
`aliran.py` drops stale ones. Regression tests:
`tools/lichess/uji/host/keandalan/uji_sambung_ulang.py` (standalone, no
pytest).

When redeploying by hand, sync **all** of `tools/lichess/*.py` (not just
`bot.py`/`mesin.py`), delete stale `__pycache__` directories, and restart —
a missing module (e.g. `aliran.py`) or stale bytecode also presents as a bot
that dies instantly at startup.

### Opening moves take ~30 s each

Symptom: from move 1 the log shows `soft=30000ms hard=60000ms
sisa=2147483647ms` — the soft budget saturated at its 30 s cap and the
model appears frozen at the start of every game.

Cause: in no-clock games Lichess reports the sentinel clock
`2147483647ms`; the base budget `sisa/25` is therefore unbounded and always
clamps to the cap. `batas_waktu` (`tools/lichess/mesin.py`) now tapers the
opening multiplicatively (x0.2 for fullmove ≤ 5, x0.4 for ≤ 10, untouched
afterwards): `sisa/25` assumes ~25 moves left, but the opening still has
dozens to go. Expected after the fix: `soft=6000ms` for opening moves of
no-clock games (30 s → 6 s), with midgame budgets unchanged.
