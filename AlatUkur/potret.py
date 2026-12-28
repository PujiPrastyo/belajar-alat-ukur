"""Gambar kecil alat aslinya untuk kartu di beranda, digambar oleh kode tiap alat sendiri."""

import sys
from pathlib import Path

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QImage, QPainter


LEBAR, TINGGI = 520, 560      # paling besar, cukup untuk layar berkerapatan ganda
KUNCI = ("multimeter", "digital", "lcr", "osiloskop", "logika", "pembangkit", "catudaya", "lab")
_INGAT = {}


def siap(kunci):
    """Gambar yang sudah ada, atau None. Di dalam .exe tersedia sebagai berkas (buat_exe.py)."""
    if kunci not in _INGAT and getattr(sys, "frozen", False):
        citra = QImage(str(Path(sys._MEIPASS) / "potret" / f"{kunci}.png"))
        if not citra.isNull():
            _INGAT[kunci] = citra
    return _INGAT.get(kunci)


def ambil(kunci, pemuat):
    """Gambar alat ini, digambar lebih dulu jika belum ada."""
    if siap(kunci) is None:
        _INGAT[kunci] = buat(kunci, pemuat)
    return _INGAT[kunci]


def simpan(folder, alat):
    """Menulis semua gambar sebagai PNG. alat: {kunci: pemuat modulnya}."""
    for kunci in KUNCI:
        if not ambil(kunci, alat[kunci]).save(str(Path(folder) / f"{kunci}.png")):
            raise OSError(f"Tidak bisa menulis gambar {kunci}")


def _multimeter(p, ambil):
    g = ambil("gambar")
    for bagian in (g.bodi, g.pelat, g.panel):
        bagian(p)
    p.save()
    p.setClipRect(g.JENDELA)
    g.jarum(p, 0.62)
    p.restore()
    g.kaca(p)
    g.kenop_adj(p, 0, False)
    g.kenop(p, 0)


def _osiloskop(p, ambil):
    g, o = ambil("gambar"), ambil("osilo").Osilo()
    sinyal = ambil("sinyal")
    g.bodi(p)
    g.daya(p, True)
    for nama in g.TOMBOL:
        g.tombol(p, nama, nama == "CH1", False)
    for i in range(5):
        g.tombol_fungsi(p, i, False)
    for nama in g.KENOP:
        g.kenop(p, nama, 0)
    k = o.kanal[0]
    k.sambung, k.probe, k.redam = (sinyal.Pembangkit(), 0), 10, 10
    o.autoset()
    o.maju(1.0)
    g.isi_layar(p, o)


def _papan(p, ambil):
    gp, contoh = ambil("gambar_papan"), ambil("rakitan").CONTOH
    r = ambil("rangkaian").Rakitan(next(c for c in contoh if c.kunci == "saklar").papan())
    gp.papan(p, r)
    gp.label(p, r)


def buat(kunci, ambil):
    """QImage tembus pandang berisi alatnya. ambil: pemuat modul alat itu."""
    ruang, gambar = {
        "multimeter": lambda: (ambil("gambar").BODI, lambda p: _multimeter(p, ambil)),
        "digital": lambda: (ambil("gambar_cd").BODI,
                            lambda p: ambil("cd_ringkasan").gambar_alat(p)),
        "lcr": lambda: (ambil("gambar_lcr").BODI,
                        lambda p: ambil("lcr_ringkasan").gambar_alat(p, kabel=False)),
        "osiloskop": lambda: (ambil("gambar").BODI, lambda p: _osiloskop(p, ambil)),
        "logika": lambda: (ambil("la_ringkasan").RUANG,
                           lambda p: ambil("la_ringkasan").gambar_alat(p)),
        "pembangkit": lambda: (ambil("gambar_sfg").RUANG,
                               lambda p: ambil("sfg_ringkasan").gambar_alat(p)),
        "catudaya": lambda: (ambil("gambar_psu").BODI,
                             lambda p: ambil("psu_ringkasan").gambar_alat(p)),
        "lab": lambda: (ambil("gambar_papan").PAPAN, lambda p: _papan(p, ambil)),
    }[kunci]()
    ruang = QRectF(ruang).adjusted(-14, -10, 22, 26)             # termasuk bayangannya
    lebar = LEBAR * (1.6 if kunci == "lab" else 1)               # papannya ditampilkan dari dekat
    skala = min(lebar / ruang.width(), TINGGI / ruang.height())
    citra = QImage(round(ruang.width() * skala), round(ruang.height() * skala),
                   QImage.Format_ARGB32_Premultiplied)
    citra.fill(Qt.transparent)
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                     | QPainter.SmoothPixmapTransform)
    p.scale(skala, skala)
    p.translate(-ruang.topLeft())
    gambar(p)
    p.end()
    return citra
