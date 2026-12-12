# ADR 0002 — Tautan host wajib `-z,max-page-size=4096`

- Status: diterima (2026-12-12)
- Konteks: uji host (`make test`) lulus di `-O0` tetapi mati dengan **SIGBUS
  (exit 135) tanpa keluaran apa pun** di `-O1/-O2`.

## Bukti

Pelacakan ptrace (tracer `PTRACE_TRACEME` + single-step) menunjukkan fault
sebelum satu pun instruksi user berjalan:

```
sinyal=7 (Bus error)  pc=0x540000021c  x0=0x41f000  x1=0x1000  sp=…7ff8997410
```

Jejak ptrace: event pertama = SIGBUS, bukan exec-stop → proses mati saat kernel
memetakan ELF, bukan saat kode uji berjalan. Header program biner gagal:

```
LOAD 0x000000 0x400000 … R E 0x10000
LOAD 0x00ffe8 0x41ffe8 filesz=0 memsz=8 RW 0x10000   <-- align 64K, vaddr≠offset (mod halaman)
```

Default `ld` memakai `max-page-size=65536`; segment RW mendapat `p_align=0x10000`
dengan `p_vaddr (0x41ffe8)` dan `p_offset (0xffe8)` tidak kongruen mod halaman,
sehingga kernel salah memetakan halaman `.bss`.

## Keputusan

Tautan host memakai `-Wl,-z,max-page-size=4096` (`.bss`/`.data`/`.text` kongruen
mod kandung halaman Linux). Opsi yang terbukti setara: `-Wl,-N`, `--nmagic`, dan
`-z,max-page-size=4096`.

## Konsekuensi

- `taut_host` di Makefile memuat flag ini; jangan dihapus tanpa ganti.
- Verifikasi: `make test` hijau pada `-O0`, `-O1`, `-O2` (1 lulus, 0 gagal).
- Batasan ini spesifik loader ELF host; tautan silang memakai linker script
  sendiri (`devices/esp32s3/linker.ld`) dan tidak terpengaruh.
