"""Sel notebook Colab — pembangun sel-sel notebook fallback Colab.

Dipisah dari ``catatan_colab`` agar berkas konstanta/pembangun tetap
ringkas. Fungsi di sini murni: teks sel adalah parameter eksplisit
(``akar_drive``/``repo_url``), tanpa impor balik dari ``catatan_colab``.
"""
from __future__ import annotations
import json
import textwrap


def sel_kode(teks: str) -> dict:
    """Satu sel kode nbformat dari teks sumber (dedent, simpan newline)."""
    bersih = textwrap.dedent(teks).strip("\n") + "\n"
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": bersih.splitlines(True)}


def sel_markdown(baris: list[str]) -> dict:
    """Satu sel markdown nbformat dari daftar baris sumber."""
    return {"cell_type": "markdown", "metadata": {},
            "source": [b if b.endswith("\n") else b + "\n" for b in baris]}


def sel_konfigurasi(konfig: dict, akar_drive: str) -> dict:
    """Sel 1: konfigurasi tertanam, Drive opsional, probe GPU Colab."""
    teks = '''\
    import json, os, shutil, subprocess, sys
    from pathlib import Path
    KONFIG = __KONFIG__
    KOMIT = os.environ.get("KESTREL_COMMIT") or KONFIG.get("commit", "")
    AKAR_DRIVE = Path("__AKAR_DRIVE__")
    HASIL = Path("/content/hasil-colab")
    SHARD_DIR = HASIL / "shard"
    SHARD_DIR.mkdir(parents=True, exist_ok=True)
    print("komit diminta:", KOMIT or "(HEAD repo)")
    try:
        from google.colab import drive
        drive.mount("/content/drive", force=False)
    except Exception as galat:  # di luar Colab: artefak tetap lokal
        print("Drive tak tersedia, lanjut lokal:", galat)
    print("drive ter-mount:", AKAR_DRIVE.parent.is_dir())
    # GPU disiapkan/dicetak; trainer numpy tetap CPU, hiperparameter tetap.
    try:
        subprocess.run(["nvidia-smi"], check=False)
    except Exception as galat:
        print("nvidia-smi tak tersedia:", galat)
    try:
        import torch
        print("torch cuda:", torch.cuda.is_available())
    except Exception:
        print("torch tak ada (trainer numpy tetap berjalan)")
    '''
    teks = teks.replace("__KONFIG__", json.dumps(konfig, ensure_ascii=False))
    return sel_kode(teks.replace("__AKAR_DRIVE__", akar_drive))


def sel_clone(repo_url: str) -> dict:
    """Sel 2: clone repo publik lalu checkout commit dari env bila diisi."""
    teks = '''\
    REPO = Path("/content/kestrel")
    if REPO.exists():
        shutil.rmtree(REPO)
    subprocess.run(["git", "clone", "__REPO__", str(REPO)], check=True)
    if KOMIT:
        subprocess.run(["git", "checkout", KOMIT], cwd=REPO, check=True)
    kepala = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                            capture_output=True, text=True, check=True).stdout.strip()
    os.environ["KESTREL_COMMIT"] = kepala
    print("commit repo:", kepala)
    '''
    return sel_kode(teks.replace("__REPO__", repo_url))


def sel_mesin() -> dict:
    """Sel 3: `make mesin`, lalu pastikan binari build/mesin-host ada."""
    return sel_kode('''\
    subprocess.run(["make", "mesin"], cwd=REPO, check=True)
    BINARI = REPO / "build" / "mesin-host"
    assert BINARI.is_file(), f"binari mesin tak ditemukan: {BINARI}"
    print("binari:", BINARI)
    ''')


def sel_selfplay() -> dict:
    """Sel 4: selfplay paralel per pekerja -> shard-*.dat + ringkasan.json."""
    teks = '''\
    import hashlib
    def _sha256(p):
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    pekerja = int(KONFIG["pekerja"]) or min(os.cpu_count() or 1, 4)
    dasar, sisa = divmod(int(KONFIG["permainan"]), pekerja)
    beban = [dasar + (1 if i < sisa else 0) for i in range(pekerja)]
    berjalan, ringkasan = [], []
    for i, banyak in enumerate(beban):
        if banyak <= 0:
            continue
        shard = SHARD_DIR / f"shard-{i}.dat"
        benih = int(KONFIG["benih_data"]) + i * 100000
        perintah = [str(BINARI), "selfplay", str(shard), str(banyak),
                    str(KONFIG["kedalaman"]), str(benih), str(KONFIG["ply_acak"])]
        print("$ " + " ".join(perintah), flush=True)
        berjalan.append((shard, subprocess.Popen(
            perintah, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
    for shard, proses in berjalan:
        for baris in proses.stdout or []:
            print(baris, end="", flush=True)
        rc = proses.wait()
        if rc != 0:
            raise SystemExit(f"selfplay gagal untuk {shard} (rc={rc})")
        ringkasan.append({"shard": shard.name, "byte": shard.stat().st_size,
                          "sha256": _sha256(shard), "rc": rc})
    (HASIL / "ringkasan.json").write_text(json.dumps(
        {"konfigurasi": KONFIG, "commit": kepala, "pekerja": ringkasan}, indent=2) + "\\n", encoding="utf-8")
    print("ringkasan shard:", ringkasan)
    '''
    return sel_kode(teks)


def sel_latih() -> dict:
    """Sel 5: jalankan tools/latih/latih.py pada shard, arsip via --hasil."""
    teks = '''\
    shard = sorted(str(p) for p in SHARD_DIR.glob("*.dat"))
    shard += sorted(str(p) for p in SHARD_DIR.glob("*.bin"))
    if not shard:
        raise SystemExit("tak ada shard dataset di " + str(SHARD_DIR))
    keluaran = HASIL / "gen-colab.knn"
    arsip = HASIL / "hasil"
    perintah = [sys.executable, str(REPO / "tools" / "latih" / "latih.py"), *shard,
                "--hidden", str(KONFIG["hidden"]), "--epoch", str(KONFIG["epoch"]),
                "--ste-epoch", str(KONFIG["ste_epoch"]), "--lr", str(KONFIG["lr"]),
                "--benih", str(KONFIG["benih"]), "--bentuk", str(KONFIG["bentuk"]),
                "--keluaran", str(keluaran), "--hasil", str(arsip),
                "--label", str(KONFIG["label"])]
    print("$ " + " ".join(perintah), flush=True)
    subprocess.run(perintah, cwd=REPO / "tools" / "latih", check=True)
    print("model:", keluaran, "| arsip run:", arsip)
    '''
    return sel_kode(teks)


def sel_artefak() -> dict:
    """Sel 6: salin artefak ke Drive bila ter-mount; selalu cetak ringkasan."""
    teks = '''\
    import datetime as _dt, hashlib
    artefak = sorted(SHARD_DIR.glob("*.dat")) + [HASIL / "gen-colab.knn"]
    artefak += sorted(arsip.glob("*/manifest.json")) + sorted(arsip.glob("*/epoch.jsonl"))
    ringkas = {"konfigurasi": KONFIG, "commit": kepala, "artefak": []}
    for berkas in artefak:
        if not berkas.is_file():
            continue
        sha = hashlib.sha256(berkas.read_bytes()).hexdigest()
        ringkas["artefak"].append({"nama": berkas.name, "byte": berkas.stat().st_size, "sha256": sha})
        print(f"{berkas}  {berkas.stat().st_size} byte  sha256={sha[:12]}")
    (HASIL / "ringkasan-colab.json").write_text(json.dumps(ringkas, indent=2) + "\\n", encoding="utf-8")
    print("manifest/epoch di:", sorted(str(p) for p in arsip.glob("*/manifest.json")))
    if AKAR_DRIVE.parent.is_dir():
        stempel = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        tujuan = AKAR_DRIVE / f"{KONFIG['label']}-{stempel}"
        shutil.copytree(HASIL, tujuan, dirs_exist_ok=True)
        print("artefak tersalin ke Drive:", tujuan)
    else:
        print("Drive tak ter-mount; unduh manual dari:", HASIL)
    '''
    return sel_kode(teks)
