# Kestrel MK1 — Makefile pembangunan mesin C freestanding (no_std).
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
src_uji := $(wildcard $(akar)/tests/*.c $(akar)/tests/*/*.c $(akar)/tests/*/*/*.c)
# daftar sumber: seluruh sumber core (inti + dukungan + modul domain, rekursif),
# channel, runner, dan tulisan-tulisan host

src_host_all := $(src_core) $(src_dev) $(src_host) $(src_uji)
# kombinasi sumber host

obj_host := $(patsubst %.c,$(dir_build)/host/%.o,$(src_host_all))
# objek host disimpan di build dengan struktur folder yang sama

.PHONY: all test check check-nostd check-pure check-structure clean help

all: test
# target bawaan: uji host

test: build/test-host
	./build/test-host
# susun + jalankan seluruh uji host

build/test-host: $(obj_host)
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_host) $(taut_host) -o $@ $^
# target build uji host

$(obj_host): $(dir_build)/host/%.o: %.c
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_host) $(flag_host) -I$(akar) -c $< -o $@
# pola kompilasi untuk semua sumber host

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
	@echo "target: all test check check-nostd check-pure check-structure clean help"
	@echo "  test             susun dan jalankan uji host"
	@echo "  check            semua gate + uji host"
	@echo "  clean            hapus direktori build/"
# daftar target untuk membantu pengembang baru