# Kestrel MK1 — Makefile pembangunan firmware C freestanding (no_std).
#
# Target utama:
# - test   : susun + jalankan uji host (aarch64/x86_64), tanpa libc.
# - cross  : susun ELF xtensa-esp32s3 (butuh toolchain, lihat tools/setup-toolchain.sh).
# - check  : semua gate (nostd, pure, struktur) + test.
# - clean  : bersihkan artefak build; help mencetak daftar target.
#
# Untuk memasang toolchain silang (di luar repo):
#   tools/setup-toolchain.sh && export PATH=$HOME/perkakas/xtensa/bin:$PATH
#
# CATATAN: pada baris assignment, komentar HARUS di baris terpisah; spasi sebelum
# '#' ikut menjadi bagian nilai make (mis. `x := . # n` bernilai ". ").

akar := .
dir_build := build
# direktori artefak (dikecualikan dari gate struktur)

cc_host ?= gcc
# compiler host
prefix_cross ?= xtensa-esp32s3-elf-
# awalan toolchain silang
cc_cross ?= $(prefix_cross)gcc
# compiler silang

flag_dasar := -std=c11 -ffreestanding -fno-builtin -fno-stack-protector \
              -Wall -Wextra -Werror -O2
# flag dasar: C11, freestanding, tanpa builtin/stack protector, warning fatal
flag_host := $(flag_dasar) -DKESTREL_HOST=1
# flag tambahan host
flag_cross := $(flag_dasar) -DKESTREL_CROSS=1 -mlongcalls
# flag tambahan silang (longcalls wajib untuk ESP32-S3)

taut_host := -nostdlib -nostartfiles -static -no-pie -Wl,--build-id=none -Wl,-z,max-page-size=4096
# tautan host: tanpa CRT sans newlib; entri = _start dari devices/host/start.c
# max-page-size=4096 wajib: default ld memakai halaman 64K sehingga p_vaddr LOAD RW
# tak kongruen p_offset (mod halaman) -> kernel memetakan halaman salah
# -> SIGBUS saat exec sebelum kode pertama.
taut_cross := -nostdlib -Wl,-e,k_start_esp32s3 \
              -Wl,-T,$(akar)/devices/esp32s3/linker.ld -Wl,--gc-sections
# tautan silang: tanpa startfile, entri + peta ruang dari devices/esp32s3

src_inti := $(wildcard $(akar)/core/*.c)
src_support := $(wildcard $(akar)/core/support/*.c)
src_dev := $(wildcard $(akar)/devices/*.c)
src_host := $(wildcard $(akar)/devices/host/*.c)
src_esp := $(wildcard $(akar)/devices/esp32s3/*.c)
src_uji := $(wildcard $(akar)/tests/*.c)
# daftar sumber: inti, channel, runner, dan tulisan-tulisan platform

src_host_all := $(src_inti) $(src_support) $(src_dev) $(src_host) $(src_uji)
src_esp_all := $(src_inti) $(src_support) $(src_dev) $(src_esp) $(src_uji)
# kombinasi sumber per platform

obj_host := $(patsubst %.c,$(dir_build)/host/%.o,$(src_host_all))
obj_cross := $(patsubst %.c,$(dir_build)/cross/%.o,$(src_esp_all))
# objek host/silang disimpan di build dengan struktur folder yang sama

.PHONY: all test cross check check-nostd check-pure check-structure clean help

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

cross: $(dir_build)/firmware.elf
	@echo "OK: firmware silang -> $(dir_build)/firmware.elf"
# susun ELF silang; gagal jelas bila toolchain belum terpasang

$(dir_build)/firmware.elf: $(obj_cross)
	@command -v $(cc_cross) >/dev/null 2>&1 || \
	  { echo "GAGAL: toolchain '$(cc_cross)' belum terpasang."; \
	    echo "  jalankan: tools/setup-toolchain.sh"; exit 1; }
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_cross) $(taut_cross) -o $@ $^ -Wl,-Map=$(dir $@)/firmware.map
# peta memori untuk inspeksi

$(obj_cross): $(dir_build)/cross/%.o: %.c
	@mkdir -p $(dir $@) # siapkan direktori output
	$(cc_cross) $(flag_cross) -I$(akar) -c $< -o $@
# pola kompilasi untuk semua sumber silang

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
	@echo "target: all test cross check check-nostd check-pure check-structure clean help"
	@echo "  test             susun dan jalankan uji host"
	@echo "  cross            susun ELF xtensa-esp32s3 (butuh tools/setup-toolchain.sh)"
	@echo "  check            semua gate + uji host"
	@echo "  clean            hapus direktori build/"
# daftar target untuk membantu pengembang baru
