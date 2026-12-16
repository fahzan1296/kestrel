# Changelog

<p align="center">
  <img src="assets/header/rilis/header-changelog.jpg" alt="Kestrel changelog" width="100%" />
</p>

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Releases are named by generation, Stockfish-style — "Kestrel 1", "Kestrel 2" —
so the generation number alone is the version differentiator; no SemVer label
is attached. During the foundation phase
every change was collected under **Unreleased**. **“Kestrel 1” (tag `kestrel-1`) is
the first public release** and closes that ledger; work continues in a new
**Unreleased** section.

**Language rule (mandatory):** docs are English; code, comments, identifiers,
tests, and commit messages are Indonesian with standard technical terms in
English.

## Unreleased

Work on the Lichess host tool after the "Kestrel 1" release: the first ply of
a game answers sooner, and event-stream races that once could post a move
twice are closed by a per-game watermark, a claimed-send map, and a
game-thread guard. Host-tool architecture: [docs/lichess-bot.md](lichess-bot.md).

### Added

- **Stream event mapping** (`tools/lichess/aliran.py`): per-game watermark
  (`PenandaAir`) that drops duplicate/stale `GameFull`/`gameState` events, a
  send-claim map that records a move only after the Lichess post succeeds,
  and a last-board lock so empty/`None` moves never reset to the start
  position mid-game.
- **Host test fixtures and host test suite** (`tools/lichess/uji/`): shared
  fixtures in `sokongan.py` (fake engine session, status-controlled thread,
  log capture, `gameFull`/`gameState` builders); tests under
  `tools/lichess/uji/host/` (`uji_bot.py`, `uji_mesin_host.py`,
  `uji_watermark.py`, `uji_guard.py`, `uji_aliran.py`) — every file runs
  standalone with `python3 <file>.py`, no pytest and no network.

### Changed

- **Bot game threads** (`tools/lichess/bot.py`): every game thread is
  registered in a guard map (`thread_permainan`, `pending_cleanup`);
  `mulai_permainan()` check-and-adds atomically, so reconciliation with
  `GET /api/account/playing` can never spawn a second thread per game, and
  `_bersihkan_permainan()` only releases a guard its owner finished.
- **Search soft time limit** (`core/pencarian/`): node- and iteration-level
  checks (`k_pencarian_cek_henti`, `k_pencarian_soft_efektif` inline) stop a
  search that overruns its soft budget mid-iteration; the soft limit is
  ignored when it is zero or not smaller than the hard limit, so it can never
  truncate a search that still has time.

## Kestrel 1 — 2026-12-15

First public release of Kestrel, generation 1 ("Kestrel 1"): a freestanding C11
engine with a PSQT evaluator plus an optional int8 value network, a self-play
dataset generator, a training pipeline, and a selection/duel gate. Engine
architecture: [docs/architecture.md](architecture.md). Training:
[docs/training-architecture.md](training-architecture.md). Distribution
decision: [docs/decisions/distribusi/0007-rilise-kestrel-1.md](decisions/distribusi/0007-rilise-kestrel-1.md).

### Added

- **Trained model weights** `models/kestrel-1.knn` (int8, 97 KB): the KNN1
  value network, used by the engine through `--model`. Loading validates the
  file (magic, layout, strides, bounds) instead of trusting it
  (`devices/host/model/berkas.c`); provenance and measurements are documented
  in `models/README.md`.
- Weights also ship as GitHub release assets (with the Linux host binary) and
  are mirrored to a Hugging Face model repository; self-play datasets stay on
  the existing `Fahzan1096/kestrel-positions-selfplay` dataset repository.
  The weights are licensed under CC BY 4.0; the engine source stays Apache 2.0.

### Changed

- **Search hardening** over the foundation ledger, each step gated so that no
  root move changed at an identical node count: transposition table with
  depth-aware probes, internal iterative reduction, null-move pruning,
  depth-limited futility pruning, and quiescence capture filtering with SEE.
  Combined node count at identical root moves: 928541 → 871272 (-6.2%), wall
  time flat (A/B duel tooling with BENCH mode).
- `duel` command on the host CLI: PSQT-vs-model and model-vs-model pairings;
  PSQT-vs-PSQT duels are refused for regressions (that belongs to
  `tools/orkestrator/duel_ab/`). `cari` and `selfplay` accept a model file.

### Fixed

- En-passant captures now enter quiescence capture filtering, so the en-passant
  corner case is decided by SEE instead of dropped as an "equal" capture.
- SEE never prunes promotions, check evasions, checking captures, or king
  captures; only genuinely losing captures are skipped.
- The 17 silently dropped host tests were reopened; the 8 that were actually
  healthy now run and pass (the other 9 were fixed during the search work).

### Evidence (at tag time)

- `make check` green: no_std purity (`check-nostd`), pure-Python check
  (`check-pure`), structure gate (`check-structure`, 5 files/folder, 250
  SLOC/file), 9/9 host tests.
- Determinism: seed + shard SHA-256 produce a reproducible `.knn` fingerprint.
- Model quality: holdout MAE 373 cp vs 652.5 cp for the PSQT, Pearson
  correlation 0.851; fixed-opening duels vs PSQT in `models/README.md`
  (no regression; Elo claims need the randomized protocol).

## [Unreleased]

### Added
- Lichess bot `tools/lichess/` (PR #20): plays standard games as the
  **Kestrel-2** bot account via berserk + python-chess. Challenge policy
  (`kebijakan.py`) declines non-standard variants (`variant`), ultraBullet
  (`tooFast`), correspondence (`tooSlow`), and — by default — all human
  opponents (`onlyBot`); auto-seek only ever challenges online bot accounts.
  Moves come from `mesin-host cari` at a fixed depth with the release
  `.knn`; the first legal move is the fallback on any engine failure.
  A reconciliation pass (`GET /api/account/playing`) adopts any game whose
  `gameStart` event was missed, so a dropped event can no longer stall a game.
  Documented in [docs/lichess-bot.md](lichess-bot.md); deployed and verified
  online (`"online": true`) on 2026-12-15.

- Training-run monitoring package `tools/latih/pemantauan/`:
  `catatan.py` writes an atomic `manifest.json` (input shard SHA-256,
  configuration, repository commit, output `.knn` fingerprint, status) and
  appends one fsynced JSON line per epoch to `epoch.jsonl`, so a run killed
  mid-training still leaves evidence; `metrik.py` measures holdout quality of
  the exported int8 model (MAE/RMS cp, agreement, bucket accuracy, Pearson
  correlation, int8 error); `ringkas.py` prints an index of every run in a
  results root plus a diff of the latest two. Wired into `tools/latih/latih.py`
  (`--hasil`, `--label`) with `KESTREL_HASIL` → `/kaggle/working/hasil` →
  `hasil/` as the default root.
- Selection/regression gate `tools/orkestrator/` (5 modules): `gate` (holdout
  metrics, reject on any core regression), `duel` (exact two-sided sign test
  on per-game results), `bukti` (provenance manifest: commit + seed + shard
  SHA-256 → `.knn` SHA-256), `pemilih` (CLI that writes `pemimpin.json`/
  `pemimpin.knn`/`putusan.jsonl`), and `uji_pemilih` (11 standalone tests,
  no pytest).
- Binary A/B regression duel `tools/orkestrator/duel_ab/` (3 modules):
  `duel_ab.py` (plays N games between two engine binaries via
  `cari ... --benih`, mirror-symmetric games, exact sign test), `fen_ab.py`
  (reproducible per-game positions), and `uji_duel_ab.py` (11 standalone
  tests, no pytest). Engine side only gained `langkah-terbaik:` +
  `fen-hasil:` output in `cari` (`devices/mesin/hasil_cari.c`).
- `hasil/pemimpin.json` + `hasil/pemimpin.knn` as a stable incumbent that
  survives run-folder deletion, plus per-decision provenance `bukti.json`
  inside the promoted run folder.
- Repository standards: `.github/CONTRIBUTING.md` (rules, workflow, evidence
  requirements), `.github/CODE_OF_CONDUCT.md`, `.github/SECURITY.md`
  (GitHub private vulnerability reporting preferred), a PR template, and issue
  templates (`bug_report.yml`, `feature_request.yml`, `config.yml`).
- `docs/training-architecture.md`: the self-play → dataset → numpy trainer →
  `KNN1` export → duel pipeline, including the `KMRCDS01` record layout, the
  feature contract (770 one-hots, mover-relative normalization), and the
  `.knn` binary layout.
- `make mesin` documented with sub-commands `versi`, `eval`, `cari`,
  `selfplay`, `duel` and the `--model` option.
- Closed-loop orchestrator `tools/orkestrator/siklus/`: `loop.py` (CLI) now
  dispatches to `loop_tahap.py` (the five stages `kode`, `data`, `dataset`,
  `latih`, `gate`), `loop_kernel.py` (Kaggle kernel push/poll/download and
  dataset upload), and `loop_config.py` (generation-2 slugs and the depth guardrail).
  The `gate` stage delegates to the existing selector CLI
  (`python3 -m tools.orkestrator.pemilih <manifest> --hasil <root>` with
  optional `--duel`, `--kedalaman`, `--mesin`, `--margin`, `--toleransi`,
  `--alfa`, and `--kering`), run with the repository root as working
  directory (`AKAR_REPO = parents[2]`).
- Kaggle self-play data kernel `tools/kaggle/buat_data_kernel.py`: builds
  `mesin-host` from the engine-source snapshot and runs parallel workers
  writing `KMRCDS01` shards plus `ringkasan.json` to `/kaggle/working`.
  Configuration precedence is built-in defaults, then `config.json`, then
  `KESTREL_*` environment variables (`kedalaman`, `total_permainan`,
  `benih_awal`, `ply_acak`, `pekerja`); depth above 6 is rejected by the
  measured NPS guardrail.
- Kaggle training configuration and provenance: `latih_kernel.py` merges
  built-in defaults (`hidden=128`, `epoch=10`, `ste_epoch=1`, `lr=0.02`,
  `benih=7`, `bentuk=512`, `label=final-h128-lr02-ste1`), then
  `config.json`, then `KESTREL_*` environment variables, and forwards
  `--benih`/`--bentuk` to the trainer; `siapkan_dataset.py` writes a
  `.commit` file (repository `HEAD`) into the trainer snapshot.
- Colab fallback **prepared, not wired**: `tools/orkestrator/siklus/colab/`
  (`backend.py`, `catatan_colab.py`, `sel_notebook.py`, `cli.py`) writes a
  `kestrel-colab.ipynb` notebook plus `config.json` on the host and
  validates them offline; the notebook itself is run manually in Colab, no
  host-side execution or Colab credentials are used, non-dry runs require
  `COLAB_ENABLED=1`, `--kering` validates an existing staging folder
  without overwriting it, and `unduh()` reads manually downloaded local
  artifacts. Standalone tests: `uji/uji_colab.py` (11 checks, no pytest).
  The closed loop still runs on Kaggle only.

### Changed

- `tools/check-structure.sh` now also counts SLOC in `*.py`, so the 250-line
  rule covers the Python trainer, not only C/headers/scripts.
- `LICENSE` and `NOTICE` moved from `legal/` to the repository root — GitHub
  community standard, and the license is now detected automatically.
- `README.md` rewritten: English, accurate for the current state (search +
  self-play + duel + training pipeline) with badges and canonical links.
- `docs/architecture.md` rewritten in English with a status table for every
  subsystem and the current pipeline (no stale roadmap items).
- `docs/CHANGELOG.md` moved to `docs/` and rewritten in English.
- `tools/check-pure.sh` exempts `tools/orkestrator/` from the Python scan,
  same rationale as `tools/latih/` and `tools/kaggle/`: host-side pipeline
  tooling, not part of the engine binary.
- `tools/kaggle/siapkan_dataset.py` gains `--perbarui`: with the flag, an
  existing slug is uploaded as a new dataset version
  (`kaggle datasets version`) with fallback to `datasets create`; without
  it, behaviour is unchanged (`create` only, non-zero exit when the slug
  already exists).
- `tools/kaggle/latih_kernel.py` copies the staged `.commit` file into the
  trainer snapshot so Kaggle-side manifests record the original commit.
- `docs/training-architecture.md` documents Kaggle as the primary training
  backend with the Colab fallback prepared but not yet wired into `loop.py`;
  hyperparameters are not adjusted for the training location.
- Search stop checking (`core/pencarian/pencarian.c`) now samples the clock
  only every 2048 nodes and only when a time limit is set, instead of on
  every check.
- `core/evaluasi/gabungkan_tabel.py` moved to `tools/gabung-tabel/` and
  `tools/check-pure.sh` exempts that path: one-shot host migration tool that
  regenerates the combined table from the pre-merge `tabel.c` (d53eefe) and
  verifies all 1024 entries; not part of the engine binary. Re-run with
  `git show d53eefe:core/evaluasi/tabel.c > /tmp/tabel_lama.c` followed by
  `python3 tools/gabung-tabel/gabungkan_tabel.py /tmp/tabel_lama.c core/evaluasi/tabel.c`
  (verified byte-identical to the shipped table).
- Negamax node production (`core/pencarian/inti/negamax.c`):
  - Internal iterative reduction (IIR): when no hash move is available,
    depth 5+, not in check, search depth is reduced by one ply (children,
    null-move, futility, history, and TT store use the reduced depth
    consistently). Nodes in check are never reduced.
  - Futility pruning extended to depths 3-4 with margin
    `150*depth*depth/2` (675 cp at depth 3, 1200 cp at depth 4); at these
    depths pruning only applies when no hash move is available, and the
    existing per-move exceptions (capture, promotion, en passant, killer,
    TT move) are kept at all depths. At depths 1-2 the margin is unchanged
    (`100*depth`).
  - Bench (12 positions, depths 5-6): nodes 928541 → 889241 (-4.23%),
    root moves identical 12/12, wall time flat. Depth 7 (6 positions):
    nodes -37.13% with one differing root move. Duel at depths 3-6
    (self-play mirrored games) shows no loss vs the incumbent.

### Fixed

- Closed-loop Kaggle stages (`tools/orkestrator/siklus/`): the `kode` stage
  pushed the engine/trainer snapshot as a *kernel* whose `code_file`
  (`snapshot.py`/`trainer.py`) was never staged, so `kaggle kernels push`
  failed; snapshots are now published as Kaggle *datasets*
  (`kestrel-engine-src`, `kestrel-trainer`, via `datasets create`/`version`
  with `dataset-metadata.json` as in `siapkan_dataset.py`). The data kernel
  now declares the engine-source dataset and the training kernel the
  data+trainer datasets as `dataset_sources` (previously local filenames,
  which Kaggle rejects). In the Kaggle kernel environment the loop config
  is carried inside the pushed `code_file` as an embedded `_DARI_STAGING`
  literal, which takes precedence over any `config.json` on disk; the
  staged `config.json` remains only for transparency/debugging. Downloaded
  self-play shards are globbed as `*.dat` (what the data kernel writes),
  not `*.bin`. Not yet verified against a real Kaggle run.
- Kernel slug determinism (`tools/orkestrator/siklus/loop_kernel.py`): the
  slug returned by `_push_kernel` is now revalidated against the on-disk
  `kernel-metadata.json` title at push time, so a stale or hand-edited
  metadata file cannot make the loop poll a ghost kernel. Snapshot
  downloads now glob the exact files published by `siapkan_dataset.py`
  instead of assuming fixed filenames. Not yet verified against a real
  Kaggle run.
- Kernel config embedding (`tools/orkestrator/siklus/loop_tahap.py`): stage
  config is embedded into the pushed kernel script at the last
  `__main__` guard and only `int`/`float`/`str` values are accepted
  (JSON `true`/`null` are not valid Python literals and are rejected
  loudly). In both kernels the embedded staging layer now wins over any
  `config.json` on disk, consistently. Not yet verified against a real
  Kaggle run.
- `jaringan.depan_kuant` snapped weights inside the forward loop, double-scaling
  `s1` and collapsing the output to ~0; it now snaps first and then forwards
  (`depan(snap(w, s1, s2))`), the float twin of `k_model_nilai` (max deviation
  ~1 cp, mean ~0.5 cp on a smoke model).
- Per-epoch logging in `tools/latih/latih.py` fired once per minibatch instead
  of once per epoch, so one epoch wrote six JSON lines and printed the epoch
  banner four times.
- `duel` kept `--model-putih` on white for every game, so the measured score
  was systematically biased toward the first-named model; colors are now
  swapped per game (even games: `--model-putih` plays white; odd games:
  black).
- `tools/latih/pemantauan/catatan.commit_repo` could report `tak-diketahui`
  inside Kaggle kernels; it now resolves the commit in order from
  `KESTREL_COMMIT`, the snapshot `.commit` file next to the trainer, then
  the repository `HEAD`.
- `k_pencarian_cek_henti` returned true on node/time limits without
  latching `dihentikan`, so the abort did not reliably propagate through
  all search frames; exceeded limits are now latched into the flag.
- Kaggle data kernel (`tools/kaggle/buat_data_kernel.py`): the engine link
  failed on Kaggle's toolchain with `undefined reference to '__popcountdi2'`
  because `k_popcount`'s `__builtin_popcountll` lowers to that libgcc symbol
  on x86_64 while the link used `-nostdlib` without `-lgcc` (the aarch64 host
  build inlines the builtin, so it never failed there); the kernel link now
  adds `-lgcc` after the sources. Regression test `uji_link_kernel_libgcc`
  runs the exact kernel link flags and asserts `nm -u` is empty; `make check`
  passes. Not yet verified against a real Kaggle run — final verification
  waits for the self-play rerun.
- Closed-loop wait (`tools/orkestrator/siklus/loop_kernel.py`): a kernel
  cancelled externally reports `CANCEL_ACKNOWLEDGED`, which the status parser
  recognised but `STATUS_GAGAL` did not contain, so `_tunggu_kernel` kept
  polling uselessly until the 7200 s timeout (~110 wasted minutes). The loop
  now exits on the first cancelled poll with an explicit cancellation
  message (no engine error log), distinct from `ERROR`; regression test
  `uji_status_cancel_acknowledged` asserts the parser mapping and the
  single-poll exit with stubbed subprocess/sleep. The first real Kaggle run
  also proved the `-lgcc` link fix above: the x86_64 engine linked and
  self-play ran 610 s with 4 workers before the external cancellation; the
  resulting dataset is incomplete.
- Closed-loop Kaggle naming (`tools/orkestrator/siklus/loop_config.py`): the
  kernel/dataset slugs were misnumbered generation-three — no generation-two
  kernel ever existed (naming jumped from generation one to three) — so the
  running generation is now `gen2` (`kestrel-buat-data-gen2`,
  `kestrel-latih-gen2`, `kestrel-data-gen2`, titles `... Gen2`) from the next
  rerun. The already-pushed misnumbered data kernel (v2, cancelled) is left
  untouched as account archive; no Kaggle kernel or dataset was deleted.
- Lichess bot stream resilience (`tools/lichess/klien.py`, `tools/lichess/bot.py`):
  `stream_incoming_events` propagates any transport error to its caller, so a
  single routine `ChunkedEncodingError` ("Response ended prematurely" — the
  normal way Lichess closes a bot stream) terminated the whole bot process
  with no supervisor, leaving the account dead until a manual restart. This
  is what actually happened on the deployed VM: `pgrep bot.py` empty, last
  log line the ChunkedEncodingError traceback. The event stream is now
  supervised by `klien.aliran_event`, which swallows network/5xx errors and
  re-opens the stream with exponential backoff (1 s → 60 s, reset by any
  healthy event), while fatal API errors (400/401/403 — e.g. an invalid
  token) and `KeyboardInterrupt`/`SystemExit` are re-raised so the process
  still dies fast when waiting cannot help. A half-dead socket now raises
  `ReadTimeout` instead of hanging forever: every request made through the
  new `SesiBerserk` session carries a (10 s connect, 120 s read) timeout.
  Retried duplicate events are harmless because the per-game watermark in
  `aliran.py` drops stale ones. Regression tests
  `tools/lichess/uji/host/keandalan/uji_sambung_ulang.py` (6 checks: retry
  after transport error, backoff 1 s → 2 s, fatal-code passthrough, 503
  retry, session timeout, `bot.jalankan` survival) run standalone;
  verified live on the VM: bot back online after redeploy.
- Lichess bot opening taper (`tools/lichess/mesin.py` `batas_waktu`): the base
  budget `sisa/25` assumes ~25 moves left, so in no-clock games (API sentinel
  `sisa=2147483647ms`) every opening move saturated the 30 s soft cap — first
  moves took ~30-60 s each (VM log 2026-12-16: `e7e5 soft=30000ms` 36 s after
  game start, the next move 62 s later). The soft budget is now scaled
  multiplicatively in the opening (x0.2 for fullmove <= 5, x0.4 for <= 10,
  untouched afterwards), preserving the relative position multipliers pinned
  by the existing tests; no-clock opening moves drop 30 s -> 6 s. Regression
  test `uji_batas_waktu_taper_pembuka` in `uji_mesin_host.py`.

### Performance

- Quiescence capture filter (`core/pencarian/urut.c`): en-passant captures are
  no longer dropped from the capture/promotion filter in `k_pencarian_gen_urut`
  (`hanya_tangkap_promo == K_TRUE`). The target square of an en-passant move is
  empty, so `korban != K_BIDAK_TAK_ADA` never matched and the move was
  silently discarded — a legal capture that changes the material balance was
  missing from the quiescence search. The filter now also accepts
  `k_langkah_jenis(mv) == K_LANGKAH_EP`, matching how negamax classifies
  captures. Measured against the previous build: root move identical 12/12,
  total nodes +0.01% (endgame position with en-passant motifs +0.89%),
  duels 10 games × depth 3 and 10 games × depth 4 both 5-5.

- Incremental PSQT evaluation: `k_posisi` carries `eval_mg`/`eval_eg`/
  `eval_fase`, recomputed by `k_posisi_segarkan` and adjusted per square by
  `k_set_kotak` (`k_evaluasi_hitung_akumulasi`/`k_evaluasi_sesuaikan`), so
  `k_evaluasi_putih` is an O(1) interpolation with integer-identical results
  to a full-board rescan.
- Fast pin legality in `core/posisi/movegen/legal.c`: in non-check
  positions, non-king moves are decided by absolute-pin masks computed
  once, while king moves, en passant, and castling still use full
  make/unmake; the resulting legal move list (and its order) is unchanged.
- Negamax now reuses the legal move list generated for the terminal check
  for ordering (`k_pencarian_urutkan`) instead of generating moves twice.
- Measured search speed improved by 3.7–4.6x NPS; determinism fingerprint
  `9d819962e30ac56134e2ef4f82c039aa15f4780a562fd14d45789c95c9d8bca2`.
- Futility pruning at depth 1-2 (`core/pencarian/inti/negamax.c`): nodes on
  the measured position dropped 8,887,628 → 3,334,162 (0.375x) and wall time
  7,813 → 3,034 ms, with the root move unchanged 6/6 against the previous
  build. PVS and LMR were measured in the same campaign and rejected (PVS
  raised nodes under fail-hard; LMR changed the root move).
- Single combined evaluation table `k_eval_gabung` (8 bytes per entry, hidden
  visibility) plus inlined `k_kontribusi`, `k_evaluasi_sesuaikan` and
  `k_evaluasi_putih` (`core/evaluasi/nilai.h`): static evaluation
  bit-identical on 20/20 FEN (including a 63-queen board), search nodes
  identical 6/6, wall time 0.905–0.930x previous build.
- Quiescence hardening (`core/pencarian/qsearch/`): TT probe at qsearch node
  start (exact scores and depth>0 bounds taken directly; depth-0 lower bounds
  only at ply >= 6, returned fail-hard; depth-0 stores never overwrite a
  deeper entry and pruned nodes are not stored), plus static-exchange
  evaluation (`see.c`, swap-list on a stack bitboard copy) which prunes
  non-promotion captures with SEE < -900 while never pruning promotions,
  check evasions, checking captures, or king captures. `kuiesens.c` moved
  from `core/pencarian/inti/` into the new `qsearch/` folder.
  Bench (12 positions, depths 5-6): nodes 928541 → 908901 (-2.12%) for E1
  alone and → 871272 (-6.17%) combined with the E2 search reductions, root
  moves identical 12/12, wall time flat. Duel at depth 5, 10 games: 5-5.

### Removed

- `docs/bahasa/` translated READMEs (id, zh, ja, hi): the project ships a
  single English README, and the links to them are gone from `README.md`.

## [Unreleased] before 2026-12-13 (recorded in Indonesian for history)

### Ditambah

- Transposition table (`core/pencarian/inti/tabel.c`): tabel hash 16 MiB
  (2^20 slot × 16 byte, statis di `.bss`) dengan kunci Zobrist penuh, flag
  EXAK/LOWER/ATAS, penyimpanan skor mate relatif-ply, dan kebijakan
  penggantian depth-preferred. Integrasi: probe di negamax (langkah masuk
  hash move untuk ordering; pengembalian langsung hanya pada kedalaman > 0
  agar skor mate qsearch tak terpulihkan dengan ply yang salah) dan simpan
  di akhir node; `pc->info.tbhits` menghitung hit; tabel dibersihkan tiap
  `k_pencarian_mulai`.
- Fondasi inti C freestanding `no_std` untuk host: `core/inti/`
  (tipe dasar + primitif memori/bit/teks, termasuk `memcpy`/`memset`/`memcmp`
  ABI C karena GCC memanggilnya saat kompilasi freestanding) dan
  `core/dukungan/` (pemformat angka `k_fmt_*`, pembangkit acak determinis
  splitmix64).
- Abstraksi keluaran `devices/channel` dengan implementasi host (syscall
  `write`/`exit` langsung) plus startup `_start` custom.
- Runner uji `tests/` dengan registry kasus statis: `./build/test-host
  [penyaring]`.
- Gate arsitektur: `make check` menjalankan `tools/check-nostd.sh`,
  `tools/check-pure.sh` (tanpa Python di jalur build), dan
  `tools/check-structure.sh` (maks 5 file/folder, maks 250 SLOC/file).
- `core/posisi/eksekusi/` (make/unmake) + Zobrist: `eksekusi.c` melakukan
  korban en-passant, promosi, geser benteng castling, hitungan
  separuh/penuh, dan kunci inkremental XOR; `zobrist.c` membangkitkan tabel
  determinis (splitmix64) dan `k_zobrist_kunci()` menghitung kunci penuh dari
  papan/giliran/castling/ep.
- `k_zobrist_siapkan()` + pemanggilannya dari `k_posisi_kosong`,
  `k_posisi_awal`, dan `k_fen_baca` agar tabel siap tanpa urutan init manual.
- Fondasi bitboard + koordinat kotak: `core/koordinat/kotak.{h,c}` (a1=0 .. h8=63; baris 0 = rank 1, lajur 0 = 'a') dan `core/posisi/bitboard.{h,c}` (tabel serangan dibangun runtime oleh `k_bb_init()`; metode 'ray + nearest blocker' agar bisa ditukar ke magic bitboard tanpa mengubah pemakainya).
- `core/evaluasi/` (nilai + tabel PeSTO, dua fase bergabung): material +
  PSQT pipa fase dengan fasa 0..24; `k_evaluasi_putih` (cp, sudut pandang
  putih) dan `k_evaluasi_giliran` (relatif pihak berjalan); tanpa tempo
  giliran sehingga posisi identik selalu bernilai sama. Lihat
  `docs/decisions/0004-eval-psqt-pesto.md`.
- Dokumentasi: `docs/architecture.md`, ADR 0001 (bahasa C freestanding
  `no_std`), ADR 0002 (flag tautan host), dan CHANGELOG ini.
- Uji kasus deteksi cek di `tests/kasus/movegen/case_movegen.c`: skenario
  aman (tidak dalam cek), diskak (posisi dalam cek, dilawan langkah yang
  memvalidasi perangkap), dan tidak-dicek; melacak `k_posisi_dicek()` dari
  helper baru `core/posisi/movegen/legal.c`.
- Null-move pruning di `core/pencarian/inti/negamax.c`: bila tidak dalam
  cek, pihak berjalan punya material non-pion, dan evaluasi statis >= beta
  (kedalaman >= 3), posisi diperiksa setelah "pass" lawan dengan reduksi
  `2 + depth/6`; fail-high -> node dipotong. API baru `k_eksekusi_null`
  (`core/posisi/eksekusi/pemulih.c`; dibatalkan dengan
  `k_eksekusi_unmake(pos, K_LANGKAH_TAK_ADA, undo)`) + uji roundtrip di
  `tests/kasus/eksekusi/case_eksekusi.c`.
- `core/posisi/zobrist/` dipisahkan dari `core/posisi/eksekusi/` (modul
  sendiri) agar batas 250 SLOC `eksekusi.c` aman; unit baru
  `core/posisi/eksekusi/pemulih.c` memuat `k_eksekusi_unmake` +
  `k_eksekusi_null`, dan `k_set_kotak`/`k_geser_benteng_rok` menjadi
  bertanda internal di `eksekusi.h` agar dipakai bersama.
- Dataset latih (`core/dataset/`): format biner `KMRCDS01` — header 32 byte
  (magic, versi, jumlah, ukuran rekam, crc32) + rekam 112 byte (kunci Zobrist
  `u64`, FEN 96 byte, skor i32, giliran/hasil/ply u8). Tulis langsung lewat
  syscall host (tanpa `<stdio.h>`).
- Self-play determinis (`core/selfplay/`): satu permainan oleh mesin sendiri,
  batas ply konfigurabel, posisi+skor ditahan lalu ditulis sekali setelah
  hasil permainan diketahui (hasil adalah label tiap rekam).
- Self-play pembukaan acak bercasek (`core/selfplay/selfplay.c`): field konfig
  `benih` (benih RNG splitmix64) dan `ply_acak` (jumlah ply awal dimainkan acak
  tanpa pencarian, batas 60 ply). Benih berbeda menghasilkan permainan berbeda,
  benih sama tetap identik — variasi dataset tanpa mengorbankan determinisme.
- Argumen opsional CLI self-play (`devices/mesin/mesin.c`):
  `selfplay <berkas> <n> <kedalaman> [benih] [ply_acak]`; helper parse u64
  `k_num_u64_dari_teks`, benih per permainan = benih dasar + indeks permainan.
- Subperintah CLI `devices/mesin`: `versi`, `eval <fen>`, `cari <fen>
  <kedalaman>`, `selfplay <berkas> <n> <kedalaman> [benih] [ply_acak]`; pembukaan
  bervariasi determinis per indeks permainan, ditambah ply acak.
- ADR 0005 (pencarian alpha-beta + transposition table) di
  `docs/decisions/0005-pencarian-alpha-beta-tabel-transposisi.md`.

### Diubah

- Seluruh loop langkah root dipindahkan dari `negamax.c` ke driver
  `core/pencarian/pencarian.c` (`k_pencarian_lintasan_akar`): langkah root legal
  dibangkitkan sekali per iterasi (`k_moves_sah`), lalu per langkah `make` →
  `k_pencarian_negamax(-beta, -alpha, kedalaman-1, ply 1)` → `unmake`; skor dan
  indeks terbaik dilacak di driver, dan window aspiration melakukan re-search
  penuh bila gagal low/high. Langkah terbaik kini dikembalikan sebagai INDEKS ke
  daftar root (legal by construction), sehingga kanal mutable lintas frame
  `k_u16 langkah_root` dihapus dari `k_pencarian`. Node root terminal memakai
  `k_pencarian_skor_terminal` (stalemate 0, mate −MATE). Ditambah batas ply keras
  `K_PLY_MAKS` (128) dengan guard di `negamax.c` dan `kuiesens.c`.
- `tests/` dipecah: kasus dasar (posisi awal, mate 1, mate 2, stalemate) pindah
  ke `tests/kasus/model/case_search_dasar.c`, dan suite "pencarian-dasar"
  diregistrasi di `tests/main.c` agar file kasus tetap di bawah 250 SLOC.
- `core/` dipecah menjadi subfolder `inti/` dan `dukungan/` agar akar `core/`
  tidak memenuhi batas 5 file/folder; Makefile kini mengumpulkan sumber core
  secara rekursif (`find`), sehingga modul domain baru tidak perlu diubah lagi.
- `tests/` mendapat subfolder `tests/acuan/bitboard.h`: implementasi acuan independen (jalan per kotak, bukan tabel garis) untuk memvalidasi modul secara eksponensial (64 kotak × 8 pola occupancy).
- `core/pencarian/inti/` (inti.h + terminal.c + kuiesens.c + negamax.c): negamax
  alpha-beta, quiescence capture/promo dengan delta pruning, dan penilaian
  terminal (mate/stalemate/draw 50 langkah) dipisah dari driver
  `pencarian.c` agar tiap file di bawah 250 SLOC. Status: transposition table aktif sejak revisi ini; check evasion di quiescence belum.
- Benchmark host pada kedalaman tetap (bench-null vs bench-evasion):
  `midgame d7` 3 595 183 → 961 716 nodes (−73%), `kiwipete d7`
  2 455 122 → 1 505 950 (−39%), `endgame d7` 128 243 → 58 685 (−54%),
  `startpos d7` 617 399 → 311 193 (−50%); skor & langkah terbaik identik.
- `core/pencarian/inti/negamax.c`: probe + simpan transposition table;
  `k_pencarian_gen_urut` menerima parameter `hash_move` (urutan langkah:
  hash → korban MVV-LVA → killer → history); pemanggil root dan quiescence
  menyesuaikan argumen.
- `devices/host/system.c`: perbaikan nomor syscall `clock_gettime` AArch64
  (232 → 113); sebelumnya jam selalu mengembalikan 0 (EINVAL) sehingga
  `waktu_ms`/`nps` bernilai 0 dan batas waktu keras tidak pernah aktif.
- `core/pencarian/inti/kuiesens.c` + `core/posisi/movegen/legal.c` (helper baru
  `k_posisi_dicek`): quiescence kini tidak melakukan stand-pat saat posisi
  dalam cek — semua langkah legal diperiksa (evasi penuh), delta pruning
  dilewati. Sebelumnya qsearch mengembalikan evaluasi statis saat raja
  sedang diserang, sehingga nilai horizon bisa salah. Benchmark host:
  nodes tetap sebanding (Kiwipete d7 −9,5%, endgame d7 +64% karena evasi
  eksplisit; NPS 89k–225k) dan skor Kiwipete d7 naik dari −114 ke −65 cp
  (horizon lebih benar); langkah terbaik tidak berubah.
- Bidang target ESP32-S3 dihapus total (proyek dibatalkan: modal besar,
  margin tak sebesar perkiraan). Repo kini host-only; lintasan firmware,
  tautan silang, dan instalator tidak ada. Fokus pindah ke model
  (PSQT/NNUE) dan self-play.

### Diperbaiki

- Uji `nodes > qnodes` gagal dengan `qnodes` berkode 64-bit korup (contoh
  terukur `0x0000000c00000007`, dword atas 12 padahal hitungan seharusnya satu
  digit). Korelasi deterministik: korupsi hanya muncul sementara instrumentasi
  debug (`K_WRITE`/`k_write_*` di negamax, quiescence, dan loop root) tertanam
  di jalur panas; setelah seluruh instrumentasi debug dibersihkan,
  `nodes > qnodes` lulus pada 4+ run berturut dan `make check` (nostd, pure,
  struktur, 8 suite uji) hijau penuh. Sebab akar: instrumentasi debug di hot
  path — bukan logika pencarian. Mekanisme persisnya (efek inlining/stack frame
  pada blok I/O per simpul) tidak diverifikasi lebih lanjut.
- SIGBUS saat menjalankan binari host `-O2`: halaman tautan ELF bawaan `ld`
  (64 KiB) membuat segmen LOAD RW tak sejajar mod halaman sehingga `.bss`
  dipetakan keliru. Tautan host sekarang memakai
  `-Wl,-z,max-page-size=4096` (diagnosis lengkap di ADR 0002).
- `tools/check-pure.sh` kini membangun daftar berkas dari `find` plus
  `grep -vxF`; versi glob sebelumnya bisa melewatkan berkas secara senyap.
- `tools/check-nostd.sh` memakai daftar dari `find` untuk alasan yang sama.
- `k_eksekusi_disorang()` salah menandai kotak diserang: ujung jalur slider
  yang hanya memblok ikut terhitung sebagai penyerang (kiwipete f3
  dilaporkan diserang oleh kuda hitam f6). Helper `k_ada_penyerang()` kini
  menyaring jenis penyerang pada benteng/ratu dan gajah/ratu; serangan pion
  memakai arah pion sisi yang diserang secara eksplisit.
- Target en-passant hanya ditulis bila ada pion lawan yang benar-benar bisa
  menangkap (`k_ep_bisa_ditangkap()`); dorongan tanpa korban tidak lagi
  membuka berkas ep sehingga kunci Zobrist tidak bercabang (repitisi dan
  transposition table tetap akurat).
- Kunci inkremental `k_eksekusi_make()` tidak membalik kontribusi giliran
  ketika hitam yang jalan (XOR hanya masuk, tak pernah keluar). Kini XOR
  tepat sekali per make karena giliran selalu berganti.
- Uji `case_eksekusi.c`: `K_WRITE(s->nama)` memakai `sizeof` pointer sehingga
  mencetak byte sampah; nama variabel kini ditulis `k_write_str()`. Skenario
  lama juga punya harap FEN keliru (en-passant, castling hak benteng,
  nomor langkah penuh) dan perbandingan kunci memakai kunci pra-make;
  sekarang diuji terhadap hitungan penuh sesudah make.
- `K_WRITE(variabel)` memakai `sizeof(literal)-1` sehingga hanya benar untuk
  string literal; pada variabel ia menulis byte sampah + NUL dari stack
  (keluaran uji bocor: "Legal moves = 2F4F", angka rusak). Ditambahkan makro
  `K_WRITE_STR(teks)` → `k_write_str(teks)` di `devices/channel.h` dan semua
  pemanggil variabel diganti.
- Kuiesens uji `case_search.c` gagal (qnodes=0) bukan karena mesin: FEN fixture
  `8/8/8/3Q4/4p3/3p4/8/4K3` tidak memiliki raja hitam, sehingga hitam tak punya
  langkah legal dan node kedalaman 0 tak pernah dicapai. Fixture diperbaiki
  menjadi `7k/...`, dan `k_baca_fen()` kini menolak fixture tanpa tepat satu
  raja per warna (regression guard).
- `core/pencarian/pencarian.c` tidak lagi memakai `#ifdef K_DEBUG_ENABLE` dengan
  fallback `<stdio.h>`/`fprintf` (melanggar gate `check-nostd`); debug print
  memakai `devices/channel` seperti modul lain.
- Self-play menggantung saat batas ply tercapai: fungsi satu-langkah tidak
  menghentikan permainan karena sentinel `K_HASIL_TAK_SELESAI` (nilai 0)
  identik dengan "belum ada keputusan akhir". Sekarang fungsi satu-langkah
  mengembalikan status balik `kbool` (permainan masih berjalan atau sudah
  berakhir), sehingga batas ply, mate, stalemate, dan aturan 50 langkah
  semuanya keluar dari loop permainan.

### Status

Bitboard, posisi/FEN, make/unmake + Zobrist, movegen legal, evaluator PSQT
PeSTO, pencarian alpha-beta + quiescence + transposition table, self-play
determinis, dan format dataset `KMRCDS01` sudah jalan (`make check` hijau,
8/8 suite; determinisme dataset dibuktikan dua run identik dengan `cmp`).
Yang belum: check-evasion di quiescence, LMR/pareto pruning serius, dan
pipeline NNUE/trainer — NNUE/policy-head masih blueprint, tidak boleh diklaim
selesai sebelum implementasi terukur; trainer berada di repo terpisah
`kestrel-mk1-data`.

**Correction (2026-12-14):** the trainer is no longer a separate repository —
it lives in this repository as `tools/latih/` (numpy, CPU) and is documented in
`docs/training-architecture.md`. The `duel` command is the accepted strength
evidence; nothing here is claimed "done" without a command run in-session.