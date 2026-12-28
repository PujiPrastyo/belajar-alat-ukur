"""Gambar Sanwa CD800a: lima tombol kuning, layar, dan sakelar putarnya.

Koordinatnya sama dengan gambar.py, supaya meja dan benda ukurnya bisa dipakai bersama. Badan dan
probenya ada di badan_cd.py, dan letak semua bagiannya di ukuran_cd.py.
"""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap, QPolygonF, QTransform

import gambar as g
import lambang_cd as lambang
from badan_cd import bodi, kabel, kenop, probe  # noqa: F401
from lambang_cd import teks as _teks
from ukuran_cd import (BODI, KENOP, LAYAR, PUTIH, R_KENOP, R_TOMBOL, RUANG, SIMPAN, SUDUT,  # noqa: F401
                       TINTA, TOMBOL, kotak, panjang_probe, satuan_foto)

BAGIAN = {
    "layar": ("layar", LAYAR.adjusted(-4, -4, 4, 4)),
    "SELECT": ("tombol SELECT", kotak(48, 186, 84, 232)),
    "RANGE": ("tombol RANGE", kotak(85, 186, 121, 232)),
    "REL": ("tombol ΔREL", kotak(122, 186, 158, 232)),
    "HOLD": ("tombol HOLD", kotak(159, 186, 195, 232)),
    "HZ": ("tombol Hz / %", kotak(196, 186, 232, 232)),
    "sakelar": ("sakelar pemilih", kotak(28, 284, 192, 448)),
    "V": ("posisi V", kotak(127, 264, 183, 293)),
    "OHM": ("posisi Ω, dioda, bunyi, dan kapasitor", kotak(158, 288, 237, 320)),
    "MA": ("posisi mA", kotak(186, 361, 241, 409)),
    "merah": ("probe merah", kotak(256, 90, 299, 497)),
    "hitam": ("probe hitam", kotak(292, 93, 331, 478)),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "sakelar putar": "sakelar", "SELECT": "SELECT", "layarnya": "layar", "di layar": "layar",
    "putar ke V": "V", "posisi V": "V", "putar ke Ω": "OHM", "posisi Ω": "OHM", "putar ke mA": "MA",
    "putar ke Hz %": "V", "ΔREL": "REL", "tombol Hz/%": "HZ", "RANGE": "RANGE", "HOLD": "HOLD",
    "probe merah": "merah", "probe hitam": "hitam",
}


# --- Tombol dan penunjuk -------------------------------------------------

def tombol(p, nama, ditekan=False):
    t, r = TOMBOL[nama], R_TOMBOL
    p.setPen(Qt.NoPen)                       # cincin hitam di sekeliling tombolnya
    p.setBrush(g._gradasi(t.x() - r, t.y() - r, t.x() + r, t.y() + r, "#050607", "#14171a", "#6d7682"))
    p.drawEllipse(t + QPointF(0.8, 1), r * 1.22, r * 1.22)
    p.setBrush(QColor("#08090b"))
    p.drawEllipse(t + QPointF(0.5, 0.6), r * 1.13, r * 1.13)
    p.setBrush(g._gradasi(t.x() - r * 0.7, t.y() - r, t.x() + r * 0.7, t.y() + r, *(
        ("#b98a10", "#d6a51c") if ditekan else ("#fff3a0", "#f5d433", "#e8bd12", "#a97c08"))))
    p.drawEllipse(t, r * 0.98, r * 0.98)
    if not ditekan:
        p.setBrush(QColor(255, 255, 255, 80))
        p.drawEllipse(t + QPointF(-r * 0.2, -r * 0.42), r * 0.5, r * 0.26)


def penunjuk(p, bagian):
    p.setBrush(Qt.NoBrush)
    for lebar, alfa in ((9, 70), (4, 255)):
        p.setPen(QPen(QColor(255, 190, 40, alfa), lebar))
        p.drawRoundedRect(BAGIAN[bagian][1], 12, 12)


# --- Layar ---------------------------------------------------------------

# Tujuh ruas: a atas, b kanan atas, c kanan bawah, d bawah, e kiri bawah, f kiri atas, g tengah.
_RUAS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
         "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd", "O": "abcdef", "L": "fed",
         "-": "g"}
LEBAR_ANGKA, TINGGI_ANGKA, JARAK_ANGKA = 24, 63, 31          # satuan foto, begitu juga di layar()


def _bentuk_ruas(l, t, tebal, celah):
    """{ruas: bentuknya} untuk satu angka dengan sudut kiri atas di (0, 0)."""
    k = tebal / 2

    def datar(y):
        a, b = k + celah, l - k - celah
        return QPolygonF([QPointF(a, y), QPointF(a + k, y - k), QPointF(b - k, y - k), QPointF(b, y),
                          QPointF(b - k, y + k), QPointF(a + k, y + k)])

    def tegak(x, a, b):
        a, b = a + celah, b - celah
        return QPolygonF([QPointF(x, a), QPointF(x + k, a + k), QPointF(x + k, b - k), QPointF(x, b),
                          QPointF(x - k, b - k), QPointF(x - k, a + k)])

    m = t / 2
    return {"a": datar(k), "g": datar(m), "d": datar(t - k), "f": tegak(k, k, m),
            "e": tegak(k, m, t - k), "b": tegak(l - k, k, m), "c": tegak(l - k, m, t - k)}


_BENTUK = _bentuk_ruas(LEBAR_ANGKA, TINGGI_ANGKA, 6.6, 0.5)


def layar(p, alat, bacaan, kedip=False):
    """Isi layarnya. kedip: tanda bunyinya sedang menyala."""
    if bacaan.kode == "off":
        return
    fungsi = bacaan.batas.fungsi if bacaan.batas else alat.fungsi
    p.save()
    p.setClipRect(LAYAR, Qt.IntersectClip)
    satuan_foto(p)
    if alat.manual is None and fungsi not in ("DIODA", "BUNYI"):
        lambang.cetak(p, 63, 93, "AUTO", 7, TINTA, 20, tebal=True)
    if fungsi.startswith("DC"):
        lambang.dc(p, 63, 102.5, 16, TINTA)
    elif fungsi.startswith("AC"):
        lambang.ac(p, 63, 102.5, 16, TINTA)
    if bacaan.relatif:
        lambang.cetak(p, 90, 93, "Δ", 7, TINTA, tebal=True)
    if alat.tahan:
        lambang.cetak(p, 104, 93, "DH", 7, TINTA, tebal=True)
    if fungsi == "DIODA":
        lambang.dioda(p, 130, 90, 14, TINTA)
    if fungsi == "BUNYI":
        lambang.bunyi(p, 131, 90, 11, TINTA)
    if alat.baterai_lemah:
        p.setPen(QPen(TINTA, 1.2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(204, 86, 16, 8))
        p.fillRect(QRectF(220, 88, 2, 4), TINTA)
        lambang.cetak(p, 212, 92, "− +", 4.4, TINTA, rata="tengah", tebal=True)
    angka = bacaan.angka
    if angka.startswith("-"):
        p.fillRect(QRectF(64, 128.6, 14.5, 4.6), TINTA)
        angka = angka[1:]
    x, miring, titik = 201 - LEBAR_ANGKA, QTransform().shear(-0.07, 0), False
    p.setPen(Qt.NoPen)
    p.setBrush(TINTA)
    for huruf in reversed(angka):
        if huruf == ".":
            titik = True
            continue
        p.save()
        p.translate(x + 3, 99)
        p.setTransform(miring, True)
        if titik:                            # titiknya di kanan bawah angka ini
            p.drawEllipse(QPointF(LEBAR_ANGKA + 3.5, TINGGI_ANGKA - 2.6), 2.7, 2.7)
            titik = False
        for r in _RUAS.get(huruf, ""):
            p.drawPolygon(_BENTUK[r])
        p.restore()
        x -= JARAK_ANGKA
    lambang.cetak(p, 226, 163, bacaan.satuan, 9, TINTA, rata="kanan", tebal=True)
    if bacaan.bunyi:
        lambang.bunyi(p, 210, 122, 13, TINTA if not kedip else "#5a6058")
    p.restore()


def ikon(ukuran):
    """Badan abu-abu dengan layar dan tombol kuningnya."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(g._bulat(QRectF(3, 3, 58, 58), 12), g._gradasi(3, 3, 61, 61, "#6a6f77", "#33363c"))
    p.fillPath(g._bulat(QRectF(9, 9, 46, 22), 4), QColor("#c3c7b8"))
    _teks(p, 51, 27, "1.56", 18, TINTA, "kanan", True)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#f5c426"))
    for i in range(4):
        p.drawEllipse(QPointF(15 + i * 11.3, 38), 3.6, 3.6)
    p.setBrush(QColor("#17191b"))
    p.drawEllipse(QPointF(32, 51), 7, 7)
    p.setPen(QPen(PUTIH, 2.4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(32, 51), QPointF(35.5, 46))
    p.end()
    return peta
