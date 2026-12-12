#!/usr/bin/env bash
# Kestrel MK1 — pemasang toolchain silang xtensa-esp32s3-elf (di luar repo).
#
# Arsip diambil dari rilis GitHub resmi crosstool-NG Espressif ke
# ~/esp/xtensa-esp-elf supaya repo hanya memuat kode, bukan perkakas 300 MB.
set -euo pipefail

versi=${KESTREL_XTENSA_VERSI:-esp-15.2.0_20251204} # rilis crosstool-NG Espressif
tujuan=${KESTREL_XTENSA_DIR:-$HOME/esp/xtensa-esp-elf} # direktori tujuan (di luar repo)
prefix="xtensa-esp32s3-elf-$versi" # nama arkih di rilis

# tentukan aset sesuai arsitektur mesin pengembang.
case "$(uname -m)" in
    aarch64) arsitek="aarch64-linux-gnu" ;;
    x86_64) arsitek="x86_64-linux-gnu" ;;
    *) echo "GAGAL: arsitektur $(uname -m) belum didukung" >&2; exit 1 ;;
esac

nama="$prefix-$arsitek.tar.xz"
url="https://github.com/espressif/crosstool-NG/releases/download/${versi}/${nama}" # rilis GitHub resmi

# sudah terpasang? jangan unduh ulang.
if [[ -x "$tujuan/bin/xtensa-esp32s3-elf-gcc" ]]; then
    echo "OK: toolchain ada di $tujuan/bin"
    exit 0
fi

echo "unduh: $url"
mkdir -p "$tujuan" # siapkan direktori tujuan
curl -fL --retry 3 --retry-delay 2 -o "$tujuan/$nama" "$url" # ambil arsip

echo "ekstrak: $tujuan/$nama"
tar -xJf "$tujuan/$nama" -C "$tujuan" --strip-components=1 # keluarkan isi arkih
rm -f "$tujuan/$nama" # buang arsip setelah terekstrak

echo "OK: toolchain siap di $tujuan/bin"
echo "    tambahkan ke PATH: export PATH=$tujuan/bin:\$PATH"
