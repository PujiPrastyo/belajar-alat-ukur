"""Letak bagian-bagian CD800a, diukur dari foto alat aslinya yang selebar 424 piksel.

Yang digambar di badan_cd.py memakai satuan foto itu. titik() dan kotak() mengubahnya ke koordinat
meja, yang sama dengan gambar.py.
"""

from PyQt5.QtCore import QPointF, QRectF
from PyQt5.QtGui import QColor

SKALA, KIRI, ATAS = 640 / 608, 160.0, 14.0       # alatnya di foto: x 14 sampai 366, y 10 sampai 618


def titik(x, y):
    return QPointF(KIRI + (x - 14) * SKALA, ATAS + (y - 10) * SKALA)


def kotak(x0, y0, x1, y1):
    return QRectF(titik(x0, y0), titik(x1, y1))


def satuan_foto(p):
    """Mulai sekarang p menggambar dalam satuan foto."""
    p.translate(KIRI - 14 * SKALA, ATAS - 10 * SKALA)
    p.scale(SKALA, SKALA)


BODI = kotak(14, 10, 366, 618)
RUANG = kotak(12, 0, 420, 622)                   # termasuk talinya
LAYAR = kotak(60, 80, 229, 170)
LACI = kotak(254, 93, 342, 500)
KENOP, R_KENOP = titik(110, 366), 75 * SKALA
# Sudut tiap posisi sakelar, searah jarum jam dari atas.
SUDUT = {"OFF": -1.0, "V": 23.0, "OHM": 47.5, "HZ": 72.0, "MA": 97.0}
TOMBOL = {n: titik(66 + 36.8 * i, 214) for i, n in enumerate(("SELECT", "RANGE", "REL", "HOLD",
                                                             "HZ"))}
R_TOMBOL = 12.4 * SKALA
JINGGA, MERAH, PUTIH = QColor("#dba544"), QColor("#d8434a"), QColor("#e6e9ec")
WARNA_POSISI = {"OFF": PUTIH, "V": PUTIH, "OHM": JINGGA, "HZ": MERAH, "MA": PUTIH}
TINTA = QColor("#15181b")

# Ujung kedua probe saat tersimpan, dan besarnya. Yang hitam ada di belakang yang merah.
_MERAH, _HITAM = titik(278, 93), titik(311, 102)
SIMPAN = {"merah": (_MERAH.x(), _MERAH.y(), 0), "hitam": (_HITAM.x(), _HITAM.y(), 0)}
BESAR = {"merah": SKALA, "hitam": 0.98 * SKALA}
PANJANG = 403                                    # satuan foto, dari ujung sampai pangkal kabel


def besar_probe(warna, x):
    """Di tempatnya sebesar di foto. Di meja mengecil, supaya tidak menutupi yang diukur."""
    keluar = min(max((x - SIMPAN[warna][0]) / 150, 0.0), 1.0)
    return BESAR[warna] + (325 / PANJANG - BESAR[warna]) * keluar


def panjang_probe(warna, x):
    return PANJANG * besar_probe(warna, x)
