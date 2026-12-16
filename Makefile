# Kestrel — Makefile pembangunan mesin C freestanding (no_std).
#
# Target utama:
# - test   : susun + jalankan uji host (aarch64/x86_64), tanpa libc.
# - check  : semua gate (nostd, pure, struktur) + test.
# - clean  : bersihkan artefak build; help mencetak daftar target.
#
# CATATAN: pada baris assignment, komentar HARUS di baris terpisah; spasi sebelum
# '#' ikut menjadi bagian nilai make (mis. `x := . # n` bernilai ". ").

akar := .
dir_build := build
# direktori artefak (dikecualikan dari gate struktur)

cc_host ?= gcc
# compiler host

flag_dasar := -std=c11 -ffreestanding -fno-builtin -fno-stack-protector \
              -Wall -Wextra -Werror -O2
# flag dasar: C11, freestanding, tanpa builtin/stack protector, warning fatal
flag_host := $(flag_dasar) -DKESTREL_HOST=1
# flag tambahan host

taut_host := -nostdlib -nostartfiles -static -no-pie -Wl,--build-id=none -Wl,-z,max-page-size=4096
# tautan host: tanpa CRT sans newlib; entri = _start dari devices/host/start.c
# max-page-size=4096 wajib: default ld memakai halaman 64K sehingga p_vaddr LOAD RW
# tak kongruen p_offset (mod halaman) -> kernel memetakan halaman salah
# -> SIGBUS saat exec sebelum kode pertama.

src_core := $(shell find $(akar)/core -name '*.c' | sort)
src_dev := $(wildcard $(akar)/devices/*.c)
src_host := $(wildcard $(akar)/devices/host/*.c)
src_mesin := $(src_core) $(src_dev) $(wildcard $(akar)/devices/host/channel.c $(akar)/devices/host/system.c $(akar)/devices/host/model/berkas.c) $(wildcard $(akar)/devices/mesin/*.c $(akar)/devices/mesin/sesi/*.c)
# sumber mesin: core + devices/*.c + syscall berkas, TANPA devices/host/start.c
# dan TANPA tests agar binari mesin tak bentrok k_main/_start.
src_uji := $(wildcard $(akar)/tests/*.c $(akar)/tests/*/*.c $(akar)/tests/*/*/*.c $(akar)/devices/host/model/berkas.c)
# daftar sumber: seluruh sumber core (inti + dukungan + modul domain, rekursif),
# channel, runner, dan tulisan-tulisan host

src_host_all := $(src_core) $(src_dev) $(src_host) $(src_uji)
# kombinasi sumber host

obj_host := $(patsubst %.c,$(dir_build)/host/%.o,$(src_host_all))
# objek host disimpan di build dengan struktur folder yang sama

obj_mesin := $(patsubst %.c,$(dir_build)/host/%.o,$(src_mesin))
# objek mesin memakai ulang artefak build/host (core+channel+system),
# dihitung dari sumber mesin, jadi core dipakai ulang dari build/host.

obj_host_mesin := $(sort $(obj_host) $(obj_mesin))
# gabungan objek dua binari; sort menghilangkan duplikat (core dipakai ulang).

.PHONY: all test mesin tinyai check check-nostd check-pure check-structure clean help

all: test
# target bawaan: uji host

test: build/test-host
	./build/test-host
# susun + jalankan seluruh uji host

build/test-host: $(obj_host)
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_host) $(taut_host) -o $@ $^
# target build uji host

$(obj_host_mesin): $(dir_build)/host/%.o: %.c
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_host) $(flag_host) -MMD -MP -I$(akar) -c $< -o $@
# pola kompilasi untuk semua sumber host; -MMD -MP menulis .d sebelah objek
# supaya perubahan .h memicu recompile artefak terkait (tanpa itu, objek basi
# dipakai ulang setelah commit lintas branch dan build gagal link).

dep_host := $(obj_host_mesin:.o=.d)
# daftar file dependensi header (.d) hasil kompilasi di atas

-include $(dep_host)
# sertakan dependensi header; tanda '-' menoleransi .d yang belum ada (build bersih)

mesin: build/mesin-host
# susun binari mesin host (versi/eval/cari/selfplay)

build/mesin-host: $(obj_mesin)
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_host) $(taut_host) -o $@ $^
# tautkan mesin: core + channel + system + devices/mesin (tanpa tests/start.c)

# --- target tinyai.run (WASI preview1) ---
clang_wasi ?= $(shell command -v clang-23 || command -v clang)
# kompiler WASI: clang target wasm32-wasip1; sysroot wasi-sdk Void di /usr/share
wasi_sysroot ?= /usr/share/wasi-sysroot
# sysroot wasi-libc untuk target wasm32-wasip1
src_tinyai := $(filter-out $(akar)/core/selfplay/selfplay.c $(akar)/core/dataset/dataset.c,$(src_core)) $(akar)/devices/channel.c $(akar)/devices/host/channel.c $(akar)/devices/tinyai/sistem_wasi.c $(akar)/devices/tinyai/util_wasi.c $(akar)/devices/tinyai/uci_wasi.c $(akar)/devices/tinyai/main_wasi.c
# sumber WASI: core tanpa selfplay/dataset (tak dibutuhkan UCI) + channel + adaptor
flag_tinyai := -std=c11 -ffreestanding -fno-builtin -fno-stack-protector -O2 -Wall -Wextra -I$(akar) --target=wasm32-wasip1 --sysroot=$(wasi_sysroot) -mbulk-memory
# flag WASI: kompilasi satu tembakan seluruh sumber (tanpa objek terpisah)
taut_tinyai := -Wl,-z,stack-size=1048576 -Wl,--gc-sections -Wl,--strip-all -DK_TT_LOG2=13
# tautan WASI: tumpukan 1 MiB (pencarian 128 ply), TT 2^13 slot = 128 KiB .bss

tinyai: build/kestrel.wasm
# susun modul WASI arena tinyai.run menjadi build/kestrel.wasm

build/kestrel.wasm: $(src_tinyai) Makefile
	mkdir -p $(dir_build)
	$(clang_wasi) $(flag_tinyai) $(taut_tinyai) -o $@ $(src_tinyai)
# tautkan modul WASI: core (TT kecil) + shim sistem + loop UCI, satu memori
check-nostd:
	./tools/check-nostd.sh
check-pure:
	./tools/check-pure.sh
check-structure:
	./tools/check-structure.sh $(akar)
check: check-nostd check-pure check-structure test
# semua gate + uji

clean:
	rm -rf $(dir_build)
# bersihkan artefak build saja

help:
	@echo "target: all test mesin tinyai check check-nostd check-pure check-structure clean help"
	@echo "  test             susun dan jalankan uji host"
	@echo "  check            semua gate + uji host"
	@echo "  mesin            susun binari mesin host"
	@echo "  tinyai           susun modul WASM arena tinyai.run (build/kestrel.wasm)"
	@echo "  clean            hapus direktori build/"
# daftar target untuk membantu pengembang baru