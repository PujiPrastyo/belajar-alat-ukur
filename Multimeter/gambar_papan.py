"""Gambar papan rakit dan multimeter digital."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainterPath, QPen, QPolygonF

import benda
from gambar import WARNA_GELANG, _bayangan, _bulat, _gradasi, _lingkaran, _tekstur, _teks
from gambar_rangkaian import _BULAT, _lampu
from meter import gelang_resistor

# --- Papan rakit ---------------------------------------------------------

_KOLOM = {"A": 642, "B": 728, "C": 814, "D": 900}
_BARIS = {"1": 72, "2": 158, "3": 244, "4": 330}
TITIK_PAPAN = {t: (_KOLOM[t[0]], _BARIS[t[1]]) for t in benda.Papan.titik}


def ruas_di(titik):
    """Ruas papan yang paling dekat dengan sebuah titik, atau None."""
    dekat, hasil = 24, None
    for a, b in benda.Papan.RUAS:
        (x1, y1), (x2, y2) = TITIK_PAPAN[a], TITIK_PAPAN[b]
        # Jarak ke garis tengah ruas, tanpa ujung-ujungnya supaya sudut tidak rancu.
        x = min(max(titik.x(), x1 + 16 * (x2 > x1)), x2 - 16 * (x2 > x1))
        y = min(max(titik.y(), y1 + 16 * (y2 > y1)), y2 - 16 * (y2 > y1))
        jarak = math.hypot(titik.x() - x, titik.y() - y)
        if jarak < dekat:
            dekat, hasil = jarak, (a, b)
    return hasil


def papan(p, b, nyala, sorot=None):
    """Papan beserta semua bagiannya. sorot: ruas yang sedang ditunjuk mouse."""
    alas = _bulat(QRectF(614, 44, 312, 314), 12)
    _bayangan(p, alas, 7, 11, 14, 90)
    p.fillPath(alas, _gradasi(614, 44, 926, 358, "#fbfcfc", "#eef1f2", "#d9dfe2"))
    _tekstur(p, alas, 0.6)
    p.setPen(QPen(QColor("#d3dade"), 1.4, Qt.DotLine))
    for a, c in b.RUAS:
        p.drawLine(QPointF(*TITIK_PAPAN[a]), QPointF(*TITIK_PAPAN[c]))
    if sorot:
        p.setPen(QPen(QColor(11, 92, 173, 90), 22, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(*TITIK_PAPAN[sorot[0]]), QPointF(*TITIK_PAPAN[sorot[1]]))
    # Lampu digambar terakhir supaya cahayanya tidak tertutup kabel.
    for ruas, bagian in sorted(b.isi.items(), key=lambda x: x[1][0] == "LAMPU"):
        _bagian(p, ruas, bagian, nyala.get(ruas, 0.0))
    for nama, (x, y) in TITIK_PAPAN.items():
        p.fillPath(_lingkaran(QPointF(x, y), 6), QColor("#8a6a24"))
        p.fillPath(_lingkaran(QPointF(x - 0.6, y - 0.8), 4.4), QColor("#efcf7c"))
    for huruf, x in _KOLOM.items():
        _teks(p, x, 55, huruf, 12, "#5a666e", tebal=True)
    for angka, y in _BARIS.items():
        _teks(p, 624, y, angka, 12, "#5a666e", tebal=True)


def _bagian(p, ruas, bagian, terang):
    """Satu bagian, digambar mendatar lalu diputar jika ruasnya tegak."""
    jenis, balik, menyala = bagian
    (x1, y1), (x2, y2) = TITIK_PAPAN[ruas[0]], TITIK_PAPAN[ruas[1]]
    x, y, tegak = (x1 + x2) / 2, (y1 + y2) / 2, x1 == x2
    p.save()
    p.translate(x, y)
    if tegak:
        p.rotate(90)
    for lebar, warna in ((6, "#7b3218"), (4, "#c4552d")):
        p.setPen(QPen(QColor(warna), lebar, *_BULAT))
        p.drawLine(QPointF(-43, 0), QPointF(43, 0))
    if jenis in benda.Papan.BATERAI:
        if balik:
            p.rotate(180)
        kuning = jenis == "B15"
        badan = _bulat(QRectF(-29, -13, 58, 26), 5)
        p.fillPath(_bulat(QRectF(28, -5, 6, 10), 2), QColor("#9aa1a6"))
        p.fillPath(badan, _gradasi(0, -13, 0, 13, *(("#4b5157", "#7d858c", "#1c1f22") if kuning
                                                   else ("#24527c", "#3f78ad", "#0e2136"))))
        kepala = QPainterPath()
        kepala.addRect(QRectF(11, -13, 13, 26))
        p.fillPath(kepala, _gradasi(0, -13, 0, 13, "#d68b3c", "#ffd08c", "#8a4710"))
    elif jenis in benda.Papan.RESISTOR:
        badan = _bulat(QRectF(-26, -9, 52, 18), 8)
        p.fillPath(badan, _gradasi(0, -9, 0, 9, "#f4e3bd", "#e3c891", "#9a7a42"))
        for i, nama in enumerate(gelang_resistor(benda.Papan.RESISTOR[jenis])):
            p.fillRect(QRectF(-17 + i * 9 + (4 if i == 3 else 0), -9, 5, 18),
                       QColor(WARNA_GELANG[nama]))
    elif jenis == "SAKLAR":
        p.fillPath(_bulat(QRectF(-27, -10, 54, 20), 5),
                   _gradasi(0, -10, 0, 10, "#ffffff", "#b4bcc2"))
        p.setPen(QPen(QColor("#1d5f38" if menyala else "#8c2019"), 6, *_BULAT))
        p.drawLine(QPointF(-17, 0), QPointF(17, 0) if menyala else QPointF(10, -20))
    p.restore()
    if jenis in benda.Papan.BATERAI:
        arah = -1 if balik else 1
        teks = "9 V" if jenis == "B9" else "1,5"
        dx, dy = (0, arah) if tegak else (arah, 0)
        _teks(p, x + 17 * dx, y + 17 * dy, "+", 15, "#2c1604", tebal=True)
        _teks(p, x - 8 * dx, y - 8 * dy, teks, 11, "white", tebal=True)
        _teks(p, x - 24 * dx, y - 24 * dy, "−", 14, "white", tebal=True)
    elif jenis == "LAMPU":
        p.save()
        p.translate(x, y)
        p.scale(0.72, 0.72)
        _lampu(p, 0, 8, terang)
        p.restore()


# --- Multimeter digital --------------------------------------------------

# Tujuh ruas angka digital: a atas, b kanan atas, c kanan bawah, d bawah,
# e kiri bawah, f kiri atas, g tengah.
_RUAS_ANGKA = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
               "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g", "O": "abcdef",
               "L": "def", " ": ""}


def _angka_lcd(p, x, y, teks):
    """Menulis angka tujuh ruas. (x, y) adalah pojok kanan bawah tulisan."""
    lebar, tinggi, tebal = 23, 46, 5
    garis = {"a": ((3, 0), (lebar - 3, 0)), "g": ((3, 23), (lebar - 3, 23)),
             "d": ((3, 46), (lebar - 3, 46)), "f": ((0, 3), (0, 20)), "b": ((23, 3), (23, 20)),
             "e": ((0, 26), (0, 43)), "c": ((23, 26), (23, 43))}
    p.setPen(QPen(QColor("#1b241c"), tebal, Qt.SolidLine, Qt.RoundCap))
    for huruf in reversed(teks):
        if huruf == ".":
            p.setPen(QPen(QColor("#1b241c"), 7, Qt.SolidLine, Qt.RoundCap))
            p.drawPoint(QPointF(x - 5, y))
            p.setPen(QPen(QColor("#1b241c"), tebal, Qt.SolidLine, Qt.RoundCap))
            x -= 6
            continue
        x -= lebar + 8
        for nama in _RUAS_ANGKA.get(huruf, ""):
            (x1, y1), (x2, y2) = garis[nama]
            p.drawLine(QPointF(x + x1, y - tinggi + y1), QPointF(x + x2, y - tinggi + y2))


_PUTARAN = ("OFF", "V⎓", "V~", "Ω", "mA")


def digital(p, b):
    """Multimeter digital umum, tanpa merek."""
    luar = _bulat(QRectF(652, 60, 226, 430), 26)
    _bayangan(p, luar, 10, 17, 22, 130)
    for i in range(9, 0, -1):
        p.fillPath(luar.translated(i * 0.4, i), QColor("#8a5f05"))
    p.fillPath(luar, _gradasi(652, 60, 878, 490, "#ffcf4d", "#f0ae17", "#bf8206"))
    dalam = _bulat(QRectF(668, 76, 194, 398), 16)
    p.fillPath(dalam, _gradasi(668, 76, 862, 474, "#4a5056", "#33383d", "#212529"))
    _tekstur(p, dalam)
    layar = QRectF(682, 92, 166, 92)
    p.fillPath(_bulat(layar.adjusted(-4, -4, 4, 4), 9), QColor("#15181a"))
    p.fillPath(_bulat(layar, 6), _gradasi(0, 92, 0, 184, "#b9c7b2", "#cdd9c5"))
    _angka_lcd(p, 838, 158, b.angka)
    _teks(p, 826, 173, b.satuan, 14, "#1b241c", tebal=True)
    _teks(p, 700, 104, "AUTO", 9, "#1b241c", tebal=True)
    pusat = QPointF(765, 296)
    for i, nama in enumerate(_PUTARAN):
        a = math.radians(-72 + i * 36)
        aktif = nama == b.fungsi_putar
        _teks(p, 765 + 80 * math.sin(a), 296 - 80 * math.cos(a), nama, 15 if aktif else 13,
              "#ffcf4d" if aktif else "#d7dbde", tebal=True)
    _bayangan(p, _lingkaran(pusat, 54), 4, 7, 9, 130)
    p.fillPath(_lingkaran(pusat, 54), _gradasi(727, 258, 803, 334, "#6d757c", "#3a4046",
                                               "#1c1f22"))
    a = math.radians(-72 + _PUTARAN.index(b.fungsi_putar) * 36)
    p.setPen(QPen(QColor("#ffcf4d"), 6, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(765 + 24 * math.sin(a), 296 - 24 * math.cos(a)),
               QPointF(765 + 46 * math.sin(a), 296 - 46 * math.cos(a)))
    for x, warna, nama in ((710, "#c9252b", "mA"), (765, "#1b1d1f", "COM"),
                           (820, "#c9252b", "VΩ")):
        p.fillPath(_lingkaran(QPointF(x, 420), 17), QColor(warna))
        p.fillPath(_lingkaran(QPointF(x, 420), 8), QColor("#08090a"))
        _teks(p, x, 451, nama, 12, "#d7dbde", tebal=True)
    _teks(p, 765, 388, "MULTIMETER DIGITAL", 10, "#aeb5ba", tebal=True)
    kilau = QPolygonF([QPointF(690, 92), QPointF(730, 92), QPointF(700, 184), QPointF(682, 184),
                       QPointF(682, 116)])
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 34))
    p.drawPolygon(kilau)
