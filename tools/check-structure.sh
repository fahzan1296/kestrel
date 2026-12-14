#!/usr/bin/env bash
# Kestrel MK1 — gate struktur: maksimal 5 file per folder dan maksimal 250
# SLOC per file kode. Baris kosong dan komentar tidak dihitung sebagai SLOC.
#
# BARIS KOMENTAR YANG DIANGGAP VALID (diawali setelah trim): "", "//", "/*",
# "*", "#". Sisanya bukan komentar dan ikut dihitung sebagai kode.
set -uo pipefail

akar=${1:-.} # direktori akar yang diperiksa (argumen opsional)
maks_file=5 # batas keras jumlah file per folder
maks_sloc=250 # batas keras SLOC per file kode
gagal=0 # penanda keberhasilan gate

# hitung SLOC sebuah file kode (blank + komentar dilewati).
sloc_file() {
    local f=$1
    awk '
        { baris = $0
          sub(/^[ \t\r]+/, "", baris)           # buang whitespace di depan
          sub(/[ \t\r]+$/, "", baris)           # buang whitespace di belakang
          if (baris == "") next                  # baris kosong
          if (baris ~ /^\/\//) next              # komentar satu baris
          if (baris ~ /^\/\*/) next              # awal komentar blok
          if (baris ~ /^\*/)  next               # isi/akhir komentar blok
          if (baris ~ /^#/)  next                 # preprocessor/makro
          n++                                      # baris kode aktif
        }
        END { print n + 0 }' "$f"
}

# telusuri setiap folder di bawah akar, kecuali folder kerja git/ikit/build
# dan cache __pycache__ (serta node_modules).
# File langsung di folder ini (metadata .git pointer worktree tak dihitung).
while IFS= read -r dir; do
    jumlah=$(find "$dir" -maxdepth 1 -type f ! -path '*/.git' | wc -l)
    if (( jumlah > maks_file )); then
        echo "GAGAL: $dir berisi $jumlah file (maks $maks_file)"
        gagal=1 # catat pelanggaran
    fi
done < <(find "$akar" -type d \( -name .git -o -name build -o -name node_modules -o -name __pycache__ \) -prune -o -type d -print)

# telusuri setiap berkas kode yang diperiksa (C, linker, shell, Makefile) dan pelatih *.py.
while IFS= read -r berkas; do
    n=$(sloc_file "$berkas") # hitung SLOC file ini
    if (( n > maks_sloc )); then
        echo "GAGAL: $berkas $n SLOC (maks $maks_sloc)"
        gagal=1 # catat pelanggaran
    fi
done < <(find "$akar" \( -path "$akar/.git" -o -path "$akar/build" -o -name __pycache__ \) -prune -o -type f \
    \( -name '*.c' -o -name '*.h' -o -name '*.ld' -o -name '*.sh' -o -name 'Makefile' -o -name '*.py' \) -print)

if (( gagal == 0 )); then
    echo "OK: struktur (maks $maks_file file/folder, maks $maks_sloc SLOC/file)"
fi

exit "$gagal"
