#!/usr/bin/env bash
# Kestrel MK1 — gate no_std: sumber inti dilarang memakai header pustaka
# standar C (#include <...>), alokasi dinamis, atau fungsi libc yang tersedia
# di <string.h> (strlen dsb. punya padanan k_* milik kita sendiri).
set -uo pipefail

gagal=0 # penanda keberhasilan gate
# ekspresi: include header pustaka standar <> (header proyek memakai "")
pola_header="^[[:space:]]*#[[:space:]]*include[[:space:]]*<"
# ekspresi: panggilan fungsi libc yang dilarang di jalur inti/firmware
pola_libc='[[:space:]](malloc|calloc|realloc|free|printf|fprintf|snprintf|strlen|strcpy|strncpy|strcat|memmove|atoi|atol|qsort|bsearch|exit|abort|rand|srand)[[:space:]]*\('

# daftar berkas dari find: pattern glob bisa gagal senyap
while IFS= read -r f; do
    if [[ ! -e $f ]]; then continue; fi # pola tanpa match: lewati

    # larang include header pustaka standar
    if grep -nE "$pola_header" "$f"; then
        echo "GAGAL: $f memakai header pustaka standar C"
        gagal=1
    fi

    # larang pemakaian fungsi libc yang sudah punya padanan internal
    if grep -nE "$pola_libc" "$f"; then
        echo "GAGAL: $f memakai fungsi libc (harus pakai padanan k_*)"
        gagal=1
    fi
done < <(find core devices tests -type f \( -name '*.c' -o -name '*.h' \) | sort)

if (( gagal == 0 )); then
    echo "OK: no_std (tanpa header pustaka standar, tanpa libc)"
fi

exit "$gagal"
