#!/usr/bin/env bash
# Kestrel — gate kemurnian: implementasi tetap C + bash/awk murni, tanpa
# bahasa/pustaka lain di jalur build. (Kata larangan sengaja ditulis lengkap
# di sini supaya reviewer tahu; skrip ini sendiri dikecualikan dari pindaian.)
set -uo pipefail

gagal=0 # penanda keberhasilan gate

# tidak boleh ada berkas Python di area mesin (jalur build engine tetap C +
# bash/awk murni). Pengecualian: `tools/latih/` dan `tools/kaggle/` adalah
# pipeline latih sisi host (numpy) untuk dataset KMRCDS01, bukan bagian binari
# mesin; pola alat latih mengikuti alasan yang sama seperti dataset ekspor C (`core/dataset/`).
# `tools/orkestrator/` adalah orkestrator seleksi sisi host (memanggil mesin + pipeline latih), bukan bagian binari mesin.
# `tools/gabung-tabel/` adalah alat migrasi evaluasi sisi host: skrip sekali
# jalan yang menurunkan core/evaluasi/tabel.c dari tabel lama d53eefe dan
# memverifikasi 1024 entri; tidak dipanggil build maupun binari mesin.
if find . \( -name .git -o -name build -o -path ./tools/latih -o -path ./tools/kaggle -o -path ./tools/orkestrator -o -path ./tools/gabung-tabel -o -path ./tools/lichess \) -prune -o -type f -name '*.py' -print | grep -q .; then
    echo "GAGAL: ada berkas Python di repo"
    gagal=1
fi

# daftar berkas build/skrip/sumber yang diperiksa (tanpa metadata git).
daftar() {
    find . \( -name .git -o -name build \) -prune -o -type f \
        \( -name 'Makefile' -o -name '*.sh' -o -name '*.c' -o -name '*.h' \
           -o -name '*.ld' \) -print
}

# pola: jejak bahasa atau tool lain (python, pip, cargo, rustc, rustup).
pola_lain='(^|[^a-z0-9-])(python|pip|cargo|rustc|rustup)([^a-z0-9-]|$)'

# kumpulkan nama berkas pengecualian: skrip ini sendiri (memuat kata larangan
# sebagai dokumentasi aturan, bukan pemakaian nyata).
[[ -f ./tools/check-pure.sh ]] && sendiri=./tools/check-pure.sh

if daftar | grep -vxF "${sendiri:-__tidak_ada__}" | xargs grep -niE "$pola_lain" ; then
    echo "GAGAL: build/sumber memakai bahasa atau tool lain (harus C + bash/awk)"
    gagal=1
fi

if (( gagal == 0 )); then
    echo "OK: murni (C + bash/awk saja)"
fi

exit "$gagal"
