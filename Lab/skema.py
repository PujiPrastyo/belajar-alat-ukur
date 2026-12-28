"""Menggambar skema rangkaian lembar kerja: garis, lambang komponen, dan nama titiknya.

Satu gambar menempati 300 x 190 satuan. Isinya daftar tuple:
    ("kawat", x1, y1, x2, y2, ...)          garis lurus melalui semua titik itu
    ("R" | "C" | "D" | "LED" | "Z", x1, y1, x2, y2, tulisan)   dioda: anoda dulu
    ("NPN", x, y)                           tengah lambangnya; basis di kiri
    ("sumber" | "gen", x, y atas, y bawah)  catu DC atau pembangkit
    ("gnd", x, y), ("tulis", x, y, isi)
    ("titik", x, y, nama)                   titik ukur; nama berawalan "<" ditulis di kirinya
"""

import math

from PyQt5.QtCore import QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QSizePolicy, QWidget

import tema
from lembar import BENTUK

LEBAR, TINGGI = 300, 190
_BULAT = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _teks(p, x, y, isi, warna, ukuran=12, tebal=False):
    """Beberapa baris, rata kiri, tengahnya di y."""
    h = QFont("Segoe UI")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)
    p.setPen(QColor(warna))
    p.drawText(QRectF(x, y - 40, 200, 80), int(Qt.AlignLeft | Qt.AlignVCenter), isi)


def _dua_kaki(p, jenis, x1, y1, x2, y2, tinta):
    """Lambang komponen berkaki dua di tengah garis dari (x1, y1) ke (x2, y2)."""
    panjang = math.hypot(x2 - x1, y2 - y1)
    p.save()
    p.translate((x1 + x2) / 2, (y1 + y2) / 2)
    p.rotate(math.degrees(math.atan2(y2 - y1, x2 - x1)))
    badan = {"R": 17, "C": 3.5}.get(jenis, 8)
    p.setPen(QPen(tinta, 1.6, *_BULAT))
    p.drawLine(QPointF(-panjang / 2, 0), QPointF(-badan, 0))
    p.drawLine(QPointF(badan, 0), QPointF(panjang / 2, 0))
    if jenis == "R":
        j = QPainterPath(QPointF(-17, 0))
        for i in range(6):
            j.lineTo(-17 + 34 * (i + 0.5) / 6, -6.5 if i % 2 == 0 else 6.5)
        j.lineTo(17, 0)
        p.drawPath(j)
    elif jenis == "C":
        p.setPen(QPen(tinta, 2.4, *_BULAT))
        for x in (-3.5, 3.5):
            p.drawLine(QPointF(x, -10), QPointF(x, 10))
    else:
        j = QPainterPath(QPointF(-8, -8))
        j.lineTo(8, 0)
        j.lineTo(-8, 8)
        j.closeSubpath()
        p.fillPath(j, tinta)
        p.setPen(QPen(tinta, 2.2, *_BULAT))
        p.drawLine(QPointF(8, -8), QPointF(8, 8))
        if jenis == "Z":
            p.drawLine(QPointF(8, -8), QPointF(12, -10))
            p.drawLine(QPointF(8, 8), QPointF(4, 10))
        if jenis == "LED":
            p.setPen(QPen(tinta, 1.2, *_BULAT))
            for x in (-2, 5):                # dua panah cahaya
                a, b = QPointF(x, -10), QPointF(x + 7, -18)
                p.drawLine(a, b)
                p.drawLine(b, b + QPointF(-4.5, 0.8))
                p.drawLine(b, b + QPointF(-0.8, 4.5))
    p.restore()


def _npn(p, x, y, tinta):
    p.setPen(QPen(tinta, 1.6, *_BULAT))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(x + 4, y), 20, 20)
    p.drawLine(QPointF(x - 18, y), QPointF(x - 4, y))
    p.drawLine(QPointF(x - 4, y - 5), QPointF(x + 14, y - 16))
    p.drawLine(QPointF(x + 14, y - 16), QPointF(x + 14, y - 26))
    p.drawLine(QPointF(x - 4, y + 5), QPointF(x + 14, y + 16))
    p.drawLine(QPointF(x + 14, y + 16), QPointF(x + 14, y + 26))
    j = QPainterPath(QPointF(x + 14, y + 16))            # panah emitor menunjuk keluar
    j.lineTo(x + 5.5, y + 14.6)
    j.lineTo(x + 9.6, y + 8.2)
    j.closeSubpath()
    p.fillPath(j, tinta)
    p.setPen(QPen(tinta, 3, *_BULAT))
    p.drawLine(QPointF(x - 4, y - 11), QPointF(x - 4, y + 11))


def _sumber(p, jenis, x, atas, bawah, tinta, tulisan, kotak):
    tengah = (atas + bawah) / 2
    p.setPen(QPen(tinta, 1.6, *_BULAT))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(x, atas), QPointF(x, tengah - 16))
    p.drawLine(QPointF(x, tengah + 16), QPointF(x, bawah))
    p.drawEllipse(QPointF(x, tengah), 16, 16)
    if jenis == "gen":
        j = QPainterPath(QPointF(x - 9, tengah))
        if kotak:
            for dx, dy in ((-9, -6), (0, -6), (0, 6), (9, 6), (9, 0)):
                j.lineTo(x + dx, tengah + dy)
        else:
            j.cubicTo(x - 5, tengah - 13, x - 3, tengah - 9, x, tengah)
            j.cubicTo(x + 3, tengah + 9, x + 5, tengah + 13, x + 9, tengah)
        p.drawPath(j)
    else:
        p.drawLine(QPointF(x - 4, tengah - 7), QPointF(x + 4, tengah - 7))
        p.drawLine(QPointF(x, tengah - 11), QPointF(x, tengah - 3))
        p.drawLine(QPointF(x - 4, tengah + 8), QPointF(x + 4, tengah + 8))
    _teks(p, x + 22, tengah, tulisan, tinta)


def _gnd(p, x, y, tinta):
    p.setPen(QPen(tinta, 1.6, *_BULAT))
    p.drawLine(QPointF(x, y), QPointF(x, y + 9))
    for i, lebar in enumerate((11, 7, 3)):
        p.drawLine(QPointF(x - lebar, y + 9 + 4 * i), QPointF(x + lebar, y + 9 + 4 * i))


def gambar(p, isi, tulisan, tinta="#1d2529", tanda="#0b5cad"):
    """tulisan: keterangan sumbernya, misalnya "9 V" atau "kotak 5 Vpp"."""
    tinta = QColor(tinta)
    for jenis, *a in isi:
        if jenis == "kawat":
            j = QPainterPath(QPointF(*a[:2]))
            for i in range(2, len(a), 2):
                j.lineTo(*a[i:i + 2])
            p.strokePath(j, QPen(tinta, 1.6, *_BULAT))
        elif jenis in ("R", "C", "D", "LED", "Z"):
            x1, y1, x2, y2, nama = a
            _dua_kaki(p, jenis, x1, y1, x2, y2, tinta)
            if x1 == x2:
                # Panah cahaya LED yang tegak ada di kanannya, jadi tulisannya digeser.
                _teks(p, x1 + (28 if jenis == "LED" else 16), (y1 + y2) / 2, nama, tinta)
            else:
                _teks(p, (x1 + x2) / 2 - 3.2 * len(nama), y1 - 19, nama, tinta)
        elif jenis == "NPN":
            _npn(p, *a, tinta)
        elif jenis in ("sumber", "gen"):
            _sumber(p, jenis, *a, tinta, tulisan, BENTUK["kotak"] in tulisan)
        elif jenis == "gnd":
            _gnd(p, *a, tinta)
        elif jenis == "tulis":
            _teks(p, a[0], a[1], a[2], tinta)
    for jenis, *a in isi:                    # titik ukur digambar terakhir supaya selalu terlihat
        if jenis == "titik":
            x, y, nama = a
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(tanda))
            p.drawEllipse(QPointF(x, y), 3.6, 3.6)
            if nama[0] == "<":
                _teks(p, x - 24, y, nama[1:], tanda, 12, True)
            else:
                _teks(p, x + 7, y - 11, nama, tanda, 12, True)


class GambarSkema(QWidget):
    """Skema satu lembar kerja di panel kanan."""

    def __init__(self):
        super().__init__()
        self.isi, self.tulisan = (), ""
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def tampilkan(self, isi, tulisan):
        self.isi, self.tulisan = isi, tulisan
        self.update()

    def sizeHint(self):
        return QSize(280, 178)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(tema.warna("#b9c4cc")), 1))
        p.setBrush(QColor(tema.warna("white")))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)
        skala = min(self.width() / LEBAR, self.height() / TINGGI)
        p.translate((self.width() - LEBAR * skala) / 2, (self.height() - TINGGI * skala) / 2)
        p.scale(skala, skala)
        gambar(p, self.isi, self.tulisan, tema.warna("#1d2529"),
               "#6db4f7" if tema.aktif else "#0b5cad")
