#!/usr/bin/env python3
"""Hasilkan tabel gabungan evaluasi dari tabel literal PeSTO d53eefe.

Skrip alat host (bukan bagian binari mesin): migrasi sekali jalan saat bentuk
tabel evaluasi digabung. Sumbernya hanya ada di riwayat; ambil dari situ.

Pakai:
    git show d53eefe:core/evaluasi/tabel.c > /tmp/tabel_lama.c
    python3 tools/gabung-tabel/gabungkan_tabel.py /tmp/tabel_lama.c core/evaluasi/tabel.c

Sumber: /tmp/tabel_lama.c (tabel.c versi d53eefe: psqt_mg/psqt_eg/materi/fase).
Hasil : core/evaluasi/tabel.c baru dengan SATU tabel gabungan 8 byte/entri
        k_eval_gabung[kode_bidak][kotak] -> {mg, eg, fase, sisip, cadangan1, cadangan2}
        kode = (warna<<3)|jenis; putih: +(materi+psqt[kotak]),
        hitam: -(materi+psqt[kotak^56]). Nilai identik rumus lama.
Juga verifikasi: parse ulang file hasil, bandingkan semua 1024 entri.
"""
import re, sys

SRC = sys.argv[1]  # tabel.c lama (d53eefe)
DST = sys.argv[2]  # tabel.c baru tujuan

text = open(SRC).read()

def ambil_array(nama):
    m = re.search(nama + r"[^=]*=\s*\{(.*?)\};", text, re.S)
    assert m, nama
    body = re.sub(r"/\*.*?\*/", " ", m.group(1), flags=re.S)
    return [int(x) for x in re.findall(r"-?\d+", body)]

mg_psqt_flat = ambil_array("k_eval_psqt_mg")
eg_psqt_flat = ambil_array("k_eval_psqt_eg")
mg_materi = ambil_array("k_eval_mg_materi")
eg_materi = ambil_array("k_eval_eg_materi")
fase_naik = ambil_array("k_eval_fase_naik")
assert len(mg_psqt_flat) == 1 + 6 * 64, len(mg_psqt_flat)
assert len(eg_psqt_flat) == 1 + 6 * 64

# slot 0 = {0}; jenis j (1..6) mulai flat[1 + (j-1)*64]
def psqt(flat, j, sq):
    return flat[1 + (j - 1) * 64 + sq]

NAMA = {0: "kosong", 7: "tak sah putih", 8: "tak sah hitam", 15: "tak sah hitam jenis 7"}
JENIS = {1: "pion", 2: "kuda", 3: "gajah", 4: "benteng", 5: "ratu", 6: "raja"}
for kode in range(16):
    if kode in NAMA:
        continue
    warna = "hitam" if kode >= 8 else "putih"
    NAMA[kode] = f"{JENIS[kode & 7]} {warna}"

entri = {}  # (kode, kotak) -> (mg, eg, fase)
for kode in range(16):
    jenis = kode & 7
    hitam = kode >= 8
    for sq in range(64):
        if jenis == 0 or jenis == 7:
            entri[(kode, sq)] = (0, 0, 0)
            continue
        src = sq ^ 56 if hitam else sq
        mg = mg_materi[jenis] + psqt(mg_psqt_flat, jenis, src)
        eg = eg_materi[jenis] + psqt(eg_psqt_flat, jenis, src)
        if hitam:
            mg, eg = -mg, -eg
        entri[(kode, sq)] = (mg, eg, fase_naik[jenis])

lines = []
lines.append("/* Kestrel MK1 \u2014 tabel gabungan evaluasi PSQT PeSTO per kode bidak.")
lines.append(" *")
lines.append(" * Sumber nilai: tabel literal PeSTO (Ronald Friederih) lewat")
lines.append(" * https://www.chessprogramming.org/PeSTO%27s_Evaluation_Function")
lines.append(" * orientasi rank-1-first (a1 = 0) seperti transkripsi awal d53eefe.")
lines.append(" * Setiap entri di sini adalah hasil prahitung sekali dari rumus lama:")
lines.append(" *   putih: +(material[jenis] + PSQT[jenis][kotak])")
lines.append(" *   hitam: -(material[jenis] + PSQT[jenis][kotak ^ 56])")
lines.append(" * dengan medan fase = sumbangan fase jenis bidak (kuda/gajah 1,")
lines.append(" * benteng 2, ratu 4, pion/raja 0) dan medan sisip/cadangan selalu 0.")
lines.append(" * Kode golongan = (warna << 3) | jenis (putih 1..6, hitam 9..14);")
lines.append(" * slot 0/7/8/15 tak terpakai dan bernilai nol. Menggabung material+")
lines.append(" * PSQT dan tanda warna ke dalam tabel mengubah bentuk penyimpanan,")
lines.append(" * bukan nilai: jumlah setiap entri sama persis dengan lookup lama")
lines.append(" * di k_kontribusi (material + PSQT, hitam dibalik baris dan dinegasi).")
lines.append(" * Jangan sunting satu entri tanpa menurunkan ulang seluruh tabel")
lines.append(" * dari rumus di atas agar entri tetap konsisten dua fase.")
lines.append(" */")
lines.append('#include "core/evaluasi/tabel.h"')
lines.append("")
lines.append("const k_eval_entri k_eval_gabung[K_EVAL_KODE_SLOT][K_KOTAK_JUMLAH] = {")
for kode in range(16):
    lines.append(f"    /* {NAMA[kode]} (kode {kode}) */")
    lines.append("    {")
    for baris in range(8):
        parts = []
        for sq in range(baris * 8, baris * 8 + 8):
            mg, eg, fa = entri[(kode, sq)]
            parts.append("{%d, %d, %d, 0, 0, 0}" % (mg, eg, fa))
        akhir = "," if baris < 7 else ""
        lines.append("        " + ", ".join(parts) + akhir)
    akhir = "," if kode < 15 else ""
    lines.append(f"    }}{akhir}")
lines.append("};")
lines.append("")

content = "\n".join(lines)
open(DST, "w").write(content)

# --- verifikasi parse ulang file hasil ---
baru = open(DST).read()
m = re.search(r"k_eval_gabung[^=]*=\s*\{(.*)\};\s*$", baru, re.S)
body = re.sub(r"/\*.*?\*/", " ", m.group(1), flags=re.S)
nums = [int(x) for x in re.findall(r"-?\d+", body)]
assert len(nums) == 16 * 64 * 6, len(nums)
for kode in range(16):
    for sq in range(64):
        i = (kode * 64 + sq) * 6
        got = (nums[i], nums[i + 1], nums[i + 2])
        assert nums[i + 3] == 0 and nums[i + 4] == 0 and nums[i + 5] == 0
        assert got == entri[(kode, sq)], (kode, sq, got, entri[(kode, sq)])
print(f"VERIFIKASI OK: {16*64} entri gabungan == rumus lama (material+PSQT, hitam ^56 dinegasi, fase per jenis)")
