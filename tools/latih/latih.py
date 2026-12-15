"""Kestrel — pelatih jaringan nilai int8 (dua kepala: cp + hasil).

Alur: baca rekam self-play → bangun indeks fitur → Adam minibatch pada bobot
float → kuantisasi + tulis `.knn` → bandingkan emulasi int (yang dibaca mesin)
terhadap float pelatihan. Pelatihan float lalu kuantisasi di akhir dipilih
daripada kuantisasi tiap langkah: lebih murah, dan selisihnya hanya terlihat
dari deviasi emulasi yang dilaporkan (`--verifikasi`).

Target dua kepala:
  kepala cp    : skor pencarian (pasi) / CP_UNIT — skala 400 cp per unit,
  kepala hasil : z ∈ {-1, 0, +1} dari sudut pandang pihak berjalan.
Kepala hasil dilatih dengan bobot lebih kecil karena skor pencarian jauh lebih
padat informasinya; keduanya dijumlahkan dengan pembobot `bobot` saat inferensi.

Setiap run dicatat oleh subfolder `pemantauan/`: `manifest.json` ditulis lebih
dulu (sidik jari shard, konfigurasi, commit repo) lalu dilengkapi metrik
holdout + sidik jari berkas `.knn` saat selesai, sementara `epoch.jsonl`
mencatat satu baris per epoch yang langsung di-flush+fsync — run yang mati di
tengah (sesi Kaggle diputus) tetap meninggalkan jejak lengkap.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
from pathlib import Path

import dataset
import fitur
import jaringan

_DI = Path(__file__).resolve().parent
_PEMANTAUAN = _DI / "pemantauan"
# Folder pemantauan wajib ada (batas repo: modul baru di subfolder); impor di
# bawah sengaja tanpa guard — folder hilang harus gagal keras, bukan diam.
if str(_PEMANTAUAN) not in sys.path:
    sys.path.insert(0, str(_PEMANTAUAN))

import catatan  # noqa: E402
import metrik  # noqa: E402

CP_MAKS = 3000         # klip target cp (satuan): skor mate tak dilatih mentah
BOBOT_Z = 0.25          # berat loss kepala hasil terhadap kepala cp
POTONG_FITUR = 4096     # jeduk posisi per blok saat membangun indeks


def siapkan(berkas: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Gabungkan berkas dataset → (idx (N,33) int16, cp (N,), z (N,) float).

    Rekam dengan papan tak mungkin (>32 bidak, pembukaan statis yang salah
    ketik) dilewati; jumlahnya dicetak supaya hilangnya terlihat.
    """
    idx_bagian, cp_bagian, z_bagian, buruk = [], [], [], 0
    for b in berkas:
        kumpulan = dataset.baca(b)
        mask = ~dataset.ilegal(kumpulan)
        buruk += int((~mask).sum())
        z = dataset.hasil_ke_z(kumpulan.hasil[mask], kumpulan.giliran[mask])
        idx_bagian.append(fitur.indeks_aktif([str(f) for f in kumpulan.fen[mask]]))
        cp_bagian.append(np.clip(kumpulan.skor[mask], -CP_MAKS, CP_MAKS).astype(np.float32) / jaringan.CP_UNIT)
        z_bagian.append(z.astype(np.float32))
    if buruk:
        print(f"peringatan: {buruk} rekam posisi ilegal dilewati")
    return np.concatenate(idx_bagian), np.concatenate(cp_bagian), np.concatenate(z_bagian)


def turunan(
    w: jaringan.Bobot, idx: np.ndarray, cp: np.ndarray, z: np.ndarray, wz: float,
    w_maju: jaringan.Bobot | None = None, decay: float = 0.0,
) -> tuple[dict[str, np.ndarray], float]:
    """Gradien loss MSE minibatch (rata-rata per bidang bobot)."""
    n = idx.shape[0]
    wf = w if w_maju is None else w_maju   # bobot untuk maju (boleh sudah di-snap)
    aktif = idx >= 0
    h = wf["b1"].shape[0]
    acc = np.broadcast_to(wf["b1"].astype(np.float32), (n, h)).copy()
    for slot in range(idx.shape[1]):
        kolom = idx[:, slot].copy()
        sah = aktif[:, slot]
        acc[sah] += wf["w1"][kolom[sah]]

    h_aktif = np.maximum(acc, 0.0)                   # ReLU
    v = h_aktif @ wf["w2"].T + wf["b2"]              # (n, 2)
    loss = float(
        np.mean((v[:, 0] - cp) ** 2) / 2
        + wz * np.mean((v[:, 1] - z) ** 2) / 2
    )

    g0 = (v[:, 0] - cp) / n                       # dL/dv0
    g1 = wz * (v[:, 1] - z) / n                   # dL/dv1
    dh = g0[:, None] * wf["w2"].T[:, 0][None, :] \
        + g1[:, None] * wf["w2"].T[:, 1][None, :]  # (n, h_aktif)
    gerbang = (acc > 0.0).astype(np.float32)
    dh_relu = dh * gerbang

    dw1 = np.zeros_like(w["w1"])
    for slot in range(idx.shape[1]):
        kolom = idx[:, slot].copy()
        sah = aktif[:, slot]
        np.add.at(dw1, kolom[sah], dh_relu[sah])

    grad = {
        "w1": dw1,
        "b1": dh_relu.sum(axis=0),
        "w2": np.stack((h_aktif.T @ g0, h_aktif.T @ g1), axis=0),
        "b2": np.array([g0.sum(), g1.sum()], dtype=np.float32),
        "bobot": float((g1 * v[:, 1]).sum()),
    }
    if decay:
        grad["w1"] = grad["w1"] + decay * w["w1"]
        grad["w2"] = grad["w2"] + decay * w["w2"]
    return grad, loss


def latih(
    idx: np.ndarray,
    cp: np.ndarray,
    z: np.ndarray,
    h: int,
    benih: int,
    epoch: int,
    lr: float,
    bentuk: int = 512,
    decay: float = 0.0,
    catatan_epoch=None,
) -> tuple[jaringan.Bobot, list[float]]:
    """Adam minibatch; kembalikan (bobot, loss pelatihan per epoch)."""
    n = idx.shape[0]
    # Split tunggal dari metrik.py: holdout yang sama dipakai callback,
    # STE di main(), dan metrik akhir — tak ada definisi kedua yang bergeser.
    indeks_latih, indeks_valid = metrik.bagi_berbenih(n, benih)
    potong = int(indeks_valid.size)  # sampel validasi yang dibuang dari latih
    latih_idx, latih_cp, latih_z = idx[indeks_latih], cp[indeks_latih], z[indeks_latih]
    valid = (idx[indeks_valid], cp[indeks_valid], z[indeks_valid])

    w = jaringan.bangun(h, benih)
    w["bobot"] = 0.0        # mulai netral: kepala hasil belum terlatih

    # Adam: m/v per bidang bobot, betas default 0.9/0.999.
    m = {k: np.zeros_like(v) for k, v in w.items() if isinstance(v, np.ndarray)}
    v_adam = {k: np.zeros_like(v) for k, v in w.items() if isinstance(v, np.ndarray)}
    riwayat: list[float] = []
    for e in range(epoch):
        acak = np.random.default_rng(benih + 1 + e)
        for awal in range(0, n - potong, bentuk):
            akhir = min(awal + bentuk, n - potong)
            grad, loss = turunan(
                w, latih_idx[awal:akhir], latih_cp[awal:akhir],
                latih_z[awal:akhir], BOBOT_Z, decay=decay,
            )
            riwayat.append(loss)
            # koreksi bias Adam per-langkah (t = len(riwayat)), bukan per-epok
            for k, g in grad.items():
                if k == "bobot":
                    w["bobot"] -= lr * g
                    continue
                m[k] = 0.9 * m[k] + 0.1 * g
                v_adam[k] = 0.999 * v_adam[k] + 0.001 * g * g
                mhat = m[k] / (1 - 0.9 ** len(riwayat))
                vhat = v_adam[k] / (1 - 0.999 ** len(riwayat))
                w[k] -= lr * mhat / (np.sqrt(vhat) + 1e-8)
        _, loss_v = turunan(w, valid[0], valid[1], valid[2], BOBOT_Z)
        print(f"  epoch {e + 1}/{epoch}: loss={riwayat[-1]:.5f} validasi={loss_v:.5f}")
        if catatan_epoch is not None:
            catatan_epoch(e + 1, riwayat[-1], loss_v, "latih")
    return w, riwayat


def ste(
    w: jaringan.Bobot, idx: np.ndarray, cp: np.ndarray, z: np.ndarray,
    epoch: int, lr: float, bentuk: int, benih: int,
    decay: float = 0.0,
    catatan_epoch=None,
) -> jaringan.Bobot:
    """Fine-tune sadar-kuantisata: maju lewat bobot yang sudah di-snap int8.

    Pelatihan float biasa mengoptimalkan fungsi yang TIDAK dijalankan mesin;
    setelah dibulatkan ke int8 hasilnya bisa bergeser ratusan cp. Di sini
    skala (s1, s2) dibekukan, bobot float master tetap dilanjutkan Adam, dan
    maju selalu memakai versi yang sudah bulat (straight-through estimator).
    """
    _, s1, s2 = jaringan.kuantisasi(w)
    m = {k: np.zeros_like(v) for k, v in w.items() if isinstance(v, np.ndarray)}
    v_adam = {k: np.zeros_like(v) for k, v in w.items() if isinstance(v, np.ndarray)}
    per_epok = -(-idx.shape[0] // bentuk)  # batch per epok (untuk nomor langkah t)
    for e in range(epoch):
        for i, awal in enumerate(range(0, idx.shape[0], bentuk)):
            akhir = min(awal + bentuk, idx.shape[0])
            w_snap = jaringan.snap(w, s1, s2)
            grad, loss_terakhir = turunan(
                w, idx[awal:akhir], cp[awal:akhir], z[awal:akhir],
                BOBOT_Z, w_maju=w_snap, decay=decay,
            )
            for k, g in grad.items():
                if k == "bobot":
                    w["bobot"] -= lr * g
                    continue
                m[k] = 0.9 * m[k] + 0.1 * g
                v_adam[k] = 0.999 * v_adam[k] + 0.001 * g * g
                # koreksi bias Adam per-langkah (t = e * per_epok + i + 1)
                mhat = m[k] / (1 - 0.9 ** (e * per_epok + i + 1))
                vhat = v_adam[k] / (1 - 0.999 ** (e * per_epok + i + 1))
                w[k] -= lr * mhat / (np.sqrt(vhat) + 1e-8)
        print(f"  ste {e + 1}/{epoch}: loss={loss_terakhir:.5f}")
        if catatan_epoch is not None:
            catatan_epoch(e + 1, loss_terakhir, None, "ste")
    return w


def verifikasi(
    w: jaringan.Bobot, idx_contoh: np.ndarray, keluaran: str
) -> tuple[float, float]:
    """Baca kembali `.knn`, bandingkan bobot yang sudah bulat terhadap float.

    Mengambil contoh sebagai sample: energi galat kuantisasi int8 bergantung
    pada besaran aktivasi, dan dua FEN awal belum mewakili rentang itu.
    """
    head = jaringan.baca_head(open(keluaran, "rb").read())
    s1, s2 = head["skala1"] / (1 << jaringan.Q), head["skala2"] / (1 << jaringan.Q)
    kuant_v = jaringan.depan_kuant(w, idx_contoh, s1, s2) * jaringan.CP_UNIT
    float_v = jaringan.depan(w, idx_contoh) * jaringan.CP_UNIT
    beda = np.abs(kuant_v - float_v)
    return float(beda.max()), float(beda.mean())


def main() -> int:
    p = argparse.ArgumentParser(description="Latih jaringan nilai Kestrel.")
    p.add_argument("berkas", nargs="+", help="berkas dataset KMRCDS01")
    p.add_argument("--hidden", type=int, default=64)
    p.add_argument("--epoch", type=int, default=3)
    p.add_argument("--lr", type=float, default=0.02)
    p.add_argument("--bentuk", type=int, default=512)
    p.add_argument("--benih", type=int, default=7)
    p.add_argument("--keluaran", default=None, help="berkas .knn; default: model.knn di folder run")
    p.add_argument("--cp-klip", type=int, default=int(jaringan.CP_UNIT))
    p.add_argument("--ste-epoch", type=int, default=2, help="epoch fine-tune sadar-kuantisasi int8")
    p.add_argument("--decay", type=float, default=1e-5, help="weight decay bobot (anti-overfit)")
    p.add_argument("--hasil", "--run-dir", dest="hasil", default=None, help="akar arsip run; default: $KESTREL_HASIL, /kaggle/working/hasil, atau hasil/")
    p.add_argument("--label", default="", help="catatan run (mis. @lili)")
    a = p.parse_args()

    konfigurasi = {
        "berkas": a.berkas, "hidden": a.hidden, "epoch": a.epoch, "lr": a.lr,
        "bentuk": a.bentuk, "benih": a.benih, "ste_epoch": a.ste_epoch,
        "decay": a.decay, "cp_klip": a.cp_klip, "label": a.label, "keluaran": a.keluaran, "split_validasi": "berbenih-10%",
    }
    # manifest ditulis lebih dulu: run yang mati di tengah tetap punya jejak
    run = catatan.Run(a.hasil or catatan.akar_default(), konfigurasi=konfigurasi, shard=a.berkas, label=a.label)
    # Keluaran default tinggal di folder run; manifest awal menyebutnya
    # sebelum satu epoch pun berjalan (sidik jarinya menyusul di selesai()).
    if a.keluaran is None:
        a.keluaran = str(run.dir / "model.knn")
        konfigurasi["keluaran"] = a.keluaran
        run.rencanakan_keluaran(a.keluaran)
    try:
        print(f"membaca {len(a.berkas)} berkas dataset ...")
        idx, cp, z = siapkan(a.berkas)
        run.data["posisi"] = int(idx.shape[0])
        print(f"posisi: {idx.shape[0]}, fitur aktif rata-rata {np.mean(np.count_nonzero(idx >= 0, axis=1)):.1f}/posisi, hidden={a.hidden}")

        w, _ = latih(idx, cp, z, a.hidden, a.benih, a.epoch, a.lr, a.bentuk, decay=a.decay, catatan_epoch=run.epoch)
        if a.ste_epoch:
            # STE hanya pada irisan latih split berbenih yang sama dengan
            # latih(): holdout tak boleh bocor ke fine-tune sadar-int8.
            indeks_latih, indeks_valid = metrik.bagi_berbenih(idx.shape[0], a.benih)
            w = ste(w, idx[indeks_latih], cp[indeks_latih], z[indeks_latih], a.ste_epoch,
                    a.lr * 0.3, a.bentuk, a.benih, decay=a.decay, catatan_epoch=run.epoch)
        Path(a.keluaran).parent.mkdir(parents=True, exist_ok=True)
        headh = jaringan.simpan(a.keluaran, w, cp_klip=a.cp_klip)
        dmax, dmean = verifikasi(w, idx[:256], a.keluaran)
        print(f"tersimpan: {a.keluaran} (h={headh['h']}, skala1={headh['skala1']}, skala2={headh['skala2']}, bobot={headh['bobot_hasil']})")
        print(f"emulasi vs float: Δ maks={dmax:.4f} Δ rerata={dmean:.4f} (unit cp/{int(jaringan.CP_UNIT)})")
        # Metrik akhir hanya pada holdout berbenih (10% awal permutasi benih),
        # dibatasi 4096 sampel demi biaya maju — bukan lagi atas semua data.
        _, indeks_valid = metrik.bagi_berbenih(idx.shape[0], a.benih)
        idx_v, cp_v = idx[indeks_valid], cp[indeks_valid]
        n = idx_v.shape[0]  # sampel metrik: batasi biaya maju pada 4096
        langkah = n // 4096 if n > 4096 else 1
        idx_m, cp_m = idx_v[::langkah], cp_v[::langkah]
        met = metrik.semua(w, idx_m, cp_m, a.keluaran)
        met["split"] = "validasi-berbenih-10%"
        run.selesai(keluaran=a.keluaran, metrik=met)
        print(f"metrik holdout: MAE={met['mae_cp']:.0f}cp RMS={met['rms_cp']:.0f}cp corr={met['korelasi']:.3f} "
              f"setuju={met['persetujuan']:.3f} bucket={met['akurasi_bucket']:.3f} galat_int8={met['galat_int8_rerata_cp']:.1f}cp (n={met['posisi']})")
        print(f"manifest: {run.dir / catatan.MANIFEST} | log: {run.dir / catatan.LOG}")
    except BaseException as e:  # noqa: BLE001
        run.gagal(f"{type(e).__name__}: {e}")
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())