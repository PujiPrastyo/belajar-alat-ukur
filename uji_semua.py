"""Menjalankan semua tes proyek ini, beberapa sekaligus. Jalankan: python uji_semua.py

    python uji_semua.py logika        hanya tes tanpa jendela (sekitar 3 menit)
    python uji_semua.py tampilan      hanya tes yang mengoperasikan jendelanya
    python uji_semua.py kontras       hanya yang namanya mengandung kata ini

Tidak ada jendela yang muncul, dan kemajuan belajar Anda tidak disentuh.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AKAR = Path(__file__).resolve().parent
SEKALIGUS = min(4, os.cpu_count() or 1)
BATAS_WAKTU = 480                            # detik untuk satu tes
TAMPILAN = (
    *(f"ui_osiloskop.py {x}" for x in "FCGABDEH"), *(f"ui_pembangkit.py {x}" for x in "RPQ"),
    *(f"ui_catudaya.py {x} 5" for x in "UST"), *(f"ui_lab.py {x} 5" for x in "WVX"),
    *(f"ui_proyek_lanjut.py {x}" for x in ("opamp", "kedip", "pwm", "regulator")),
    "ui_kontras.py", "ui_acak_rakit.py 5", "ui_proyek.py", "ui_lembar.py", "ui_kasus.py",
    "ui_multimeter_lab.py", "ui_papan.py", "ui_letak_meter.py", "ui_geser_komponen.py",
    "ui_atur_ulang.py", "ui_gambar_readme.py", "ui_setelan_tunggal.py Osiloskop",
    "ui_setelan_tunggal.py Multimeter", *(f"ui_panduan.py {x}" for x in ("id", "en")),
    *(f"ui_inggris.py {x}" for x in ("multimeter digital lcr", "osiloskop logika",
                                     "pembangkit catudaya lab")),
    *(f"ui_potong.py {x}" for x in ("id", "en", "id terbesar", "en terbesar", "id kecil",
                                    "en kecil")))
# Hitungan gagal di baris terakhir uji tampilan, dalam beberapa bentuk.
_GAGAL = (r"gagal (\d+) error (\d+)", r"\[\d+, (\d+)\] (\d+)", r"kurang kontras (\d+)", r"galat (\d+)")


def daftar(pilihan):
    """[(nama, folder kerja, perintah)] yang akan dijalankan."""
    semua = [(f"{p.parent.name}/{p.name}", "logika", p.parent, [p.name])
             for p in sorted(AKAR.glob("*/uji*.py")) if p.name != "ujian.py"]
    semua += [(x, "tampilan", None, x.split()) for x in TAMPILAN]
    return [(n, folder, perintah) for n, jenis, folder, perintah in semua
            if not pilihan or any(k == jenis or k in n for k in pilihan)]


def jalankan(tugas):
    """(nama, lulus atau tidak, detik, keluaran)"""
    nama, folder, perintah = tugas
    mulai = time.time()
    lingkungan = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                  "BELAJAR": str(AKAR)}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as sementara:
        if folder is None:                   # gambar dan PDF hasil ujinya tidak mengotori proyek
            folder = Path(sementara) / "uji"
            shutil.copytree(AKAR / "UjiTampilan", folder)
        try:
            h = subprocess.run([sys.executable, *perintah], cwd=folder, env=lingkungan,
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=BATAS_WAKTU)
            isi, kode = h.stdout + h.stderr, h.returncode
        except subprocess.TimeoutExpired as e:
            isi, kode = f"{e.stdout or ''}\nMelewati {BATAS_WAKTU} detik.", 1
    lulus = kode == 0 and "Traceback" not in isi and not re.search(r"^GAGAL", isi, re.M)
    if perintah[0].startswith("ui_"):
        angka = [int(x) for pola in _GAGAL for cocok in re.findall(pola, isi)
                 for x in ((cocok,) if isinstance(cocok, str) else cocok)]
        lulus = lulus and bool(angka) and not any(angka)
    return nama, lulus, time.time() - mulai, isi


def _inti(isi):
    """Baris yang menjelaskan kegagalannya, atau baris terakhir jika tidak dikenali."""
    baris = isi.strip().split("\n")
    awal = next((i for i, x in enumerate(baris)
                 if x.startswith(("GAGAL", "FAIL:", "ERROR:", "Traceback"))), len(baris) - 15)
    return "\n".join("  " + x for x in baris[max(awal, 0):][:25])


def main():
    tugas, mulai, gagal = daftar(sys.argv[1:]), time.time(), []
    if not tugas:
        raise SystemExit("Tidak ada tes yang cocok.")
    print(f"{len(tugas)} tes, {SEKALIGUS} sekaligus.")
    with ThreadPoolExecutor(SEKALIGUS) as kolam:
        for t, (nama, lulus, detik, isi) in zip(tugas, kolam.map(jalankan, tugas)):
            print(f"{'lulus' if lulus else 'GAGAL':6}{detik:5.0f} s  {nama}", flush=True)
            if not lulus:
                gagal.append((t, isi))
    tetap = 0
    for t, pertama in gagal:                 # yang peka waktu bisa gagal saat komputer sibuk
        nama, lulus, detik, isi = jalankan(t)
        print(f"\nDiulang sendirian: {nama} {'lulus' if lulus else 'tetap GAGAL'}")
        print("Kegagalan pertamanya:\n" + _inti(pertama))
        if not lulus:
            tetap += 1
            print("Kegagalan keduanya:\n" + _inti(isi))
    print(f"\n{len(tugas) - tetap} dari {len(tugas)} lulus dalam {time.time() - mulai:.0f} detik.")
    raise SystemExit(bool(tetap))


if __name__ == "__main__":
    main()
