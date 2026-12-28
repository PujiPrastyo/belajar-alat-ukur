"""Merekam animasi di bagian atas README. Jalankan: python dokumen/ambil_animasi.py

Butuh Pillow (requirements-buat.txt), karena Qt tidak bisa menulis WebP bergerak. Seperti
ambil_gambar.py, tidak ada jendela yang muncul dan kemajuan belajar tidak disentuh.

Menggambar satu bingkai bisa lebih lama daripada jarak antarbingkainya. Karena itu jarum dan probenya
diperlambat selama direkam, lalu diputar lagi pada kecepatan aslinya.
"""

import argparse
import io
import sys
import tempfile
import time
from pathlib import Path

from ambil_gambar import FOLDER, UKURAN, Studio, meja_lab

import bahasa
import jendela
from PIL import Image, ImageChops, ImageDraw
from PyQt5.QtCore import QBuffer, QElapsedTimer, QVariantAnimation
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

JEDA = 66                    # milidetik antarbingkai saat diputar
LAMBAT = 6                   # hanya untuk gerak yang mengikuti jam: jarum, kenop, dan probe
LEBAR, SUDUT, MUTU = 800, 14, 70
PELEBURAN = 4                # bingkai antara dua adegan
TAHAN = 900                  # bingkai terakhir tiap adegan, supaya hasilnya sempat dibaca


class GerakLambat(QVariantAnimation):
    def __init__(self, induk=None, duration=250):
        super().__init__(induk, duration=duration * LAMBAT)


class JamLambat(QElapsedTimer):
    def restart(self):
        return super().restart() / LAMBAT


def _bingkai(s):
    """Alatnya saja, tanpa rel dan panel, dengan sudut membulat."""
    simpanan = QBuffer()
    simpanan.open(QBuffer.WriteOnly)
    s.w.grab().copy(jendela.LEBAR_REL, 0, 930, UKURAN[1]).save(simpanan, "BMP")
    g = Image.open(io.BytesIO(bytes(simpanan.data()))).convert("RGB")
    return g.resize((LEBAR, round(LEBAR * g.height / g.width)), Image.LANCZOS)


def rekam(s, detik, acara=(), lambat=1):
    """Daftar bingkai. acara: [(detik ke berapa, yang dilakukan)]."""
    hasil, sisa = [], sorted(acara, key=lambda a: a[0])
    for i in range(round(detik * 1000 / JEDA)):
        mulai = time.perf_counter()
        while sisa and sisa[0][0] * 1000 <= i * JEDA:
            sisa.pop(0)[1]()
        hasil.append(_bingkai(s))
        terpakai = (time.perf_counter() - mulai) * 1000
        QTest.qWait(max(1, round(JEDA * lambat - terpakai)))
    return hasil


# --- Adegan --------------------------------------------------------------

def multimeter(s):
    """Kenop diputar ke 10 V, probe ditempelkan, lalu jarumnya naik."""
    alat = s.modul("multimeter", "alat")
    alat.QVariantAnimation, alat.QElapsedTimer = GerakLambat, JamLambat
    _, h = s.buka("multimeter", "kasus")
    h.kasus = s.modul("multimeter", "kasus").DAFTAR[-1]
    h.benda = h.kasus.kelas("r1_naik")
    h._siapkan()
    batas = next(b for b in s.modul("multimeter", "meter").DCV if b.nilai == 10)
    QTest.qWait(1500)
    return rekam(s, 3.2, [(0.4, lambda: h.alat.putar_ke(batas)),
                          (1.0, lambda: h.alat.tempel("B", "C"))], LAMBAT)


def pembangkit(s):
    """Kenop besar menaikkan frekuensinya, lalu sinyalnya menjadi AM."""
    j, _ = s.buka("pembangkit", "bebas")
    a, atur = j.alat, s.modul("lab", "setelan").siapkan_sfg

    def am():
        atur(a.sfg, frek=2e4, vpp=8, modus="am", dalam=0.7)
        a.sfg_berubah()

    atur(a.sfg, frek=1000, vpp=8)
    a.sfg.kursor = 3                         # angka ratusan hertz
    a.sfg_berubah()
    a.tekan("Autoset")
    a.o.i_waktu = s.modul("pembangkit", "osilo").WAKTU_DIV.index(5e-4)
    a.o._ubah()
    QTest.qWait(900)
    putaran = [(0.5 + i * JEDA * 2 / 1000, lambda: a.putar_edit(1)) for i in range(14)]
    return rekam(s, 3.6, [*putaran, (2.9, am)], 2)


def lampu(s):
    """Lampu kedip IC 555: LED dan gelombangnya bergerak bersama."""
    foto, s.potret = s.potret, lambda *_, **__: None
    meja_lab(s)
    s.potret = foto
    return rekam(s, 4.0)


ADEGAN = (multimeter, pembangkit, lampu)


def gabung(adegan, tujuan):
    topeng = Image.new("L", (LEBAR * 3, adegan[0][0].height * 3), 0)
    ImageDraw.Draw(topeng).rounded_rectangle((0, 0, topeng.width - 1, topeng.height - 1),
                                             SUDUT * 3, fill=255)
    topeng = topeng.resize(adegan[0][0].size, Image.LANCZOS)
    bingkai, lama = [], []
    for i, isi in enumerate(adegan):
        for g in isi:
            if bingkai and ImageChops.difference(bingkai[-1], g).getbbox() is None:
                lama[-1] += JEDA             # tidak ada yang berubah
            else:
                bingkai.append(g)
                lama.append(JEDA)
        lama[-1] += TAHAN if isi is not adegan[-1] else 0
        lanjut = adegan[(i + 1) % len(adegan)][0]
        for k in range(1, PELEBURAN + 1):
            bingkai.append(Image.blend(isi[-1], lanjut, k / (PELEBURAN + 1)))
            lama.append(JEDA)
    for g in bingkai:
        g.putalpha(topeng)
    bingkai[0].save(tujuan, save_all=True, append_images=bingkai[1:], duration=lama, loop=0,
                    quality=MUTU, alpha_quality=80, method=4)
    return len(bingkai), sum(lama) / 1000


def main():
    p = argparse.ArgumentParser(description="Merekam animasi di bagian atas README.")
    p.add_argument("--ke", type=Path, default=FOLDER, help="folder tujuannya")
    pilihan = p.parse_args()
    pilihan.ke.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    bahasa.pasang(app)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        s = Studio(Path(data), pilihan.ke)
        s.gelap = True                       # mejanya gelap: cocok di tema GitHub mana pun
        tujuan = pilihan.ke / "gerak.webp"
        banyak, detik = gabung([a(s) for a in ADEGAN], tujuan)
    print(f"{tujuan.name}: {banyak} bingkai, {detik:.1f} detik, "
          f"{tujuan.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
