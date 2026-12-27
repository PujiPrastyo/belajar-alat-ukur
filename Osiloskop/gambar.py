"""Gambar panel depan GDS-1022, probe, dan sumber sinyal di meja.

Susunan tombolnya mengikuti gambar panel di buku manual. Semua digambar pada
bidang LEBAR x TINGGI; pembesarannya diurus oleh alat.py.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
                         QRadialGradient, QTransform)

import gambar_papan
import layar
import satuan
import tema
from kuas import alfa, bayangan, bulat, gradasi, lingkaran, tekstur, teks, tulis

LEBAR, TINGGI = 930, 690
SKALA_FOTO = 0.865


def _fx(x):
    """Titik mendatar di foto depan GDS-1022 (1102 x 643 piksel) menjadi titik di meja."""
    return 18 + (x - 38) * SKALA_FOTO


def _fy(y):
    return 30 + (y - 138) * SKALA_FOTO


def _fr(x1, y1, x2, y2):
    return QRectF(_fx(x1), _fy(y1), (x2 - x1) * SKALA_FOTO, (y2 - y1) * SKALA_FOTO)


BODI = _fr(38, 138, 1072, 605)
# Layarnya sedikit lebih besar daripada di foto supaya angkanya terbaca.
LAYAR = QRectF(61, 53, 379, 379 * layar.TINGGI / layar.LEBAR)
SKALA_LAYAR = LAYAR.width() / layar.LEBAR
PELAT = _fr(648.5, 147.7, 1057, 484)
MASUKAN = _fr(633, 502.5, 1060.6, 596)

# Tombol: nama -> (x, y, tulisan di atasnya).
_ABU = {n: (_fx(x), _fy(y), n) for y, baris in (
    (185.4, ("Acquire", "Display", "Utility", "Help", "Autoset")),
    (229, ("Cursor", "Measure", "Save/Recall", "Hardcopy", "Run/Stop")))
    for x, n in zip((765.4, 822.7, 880.8, 938, 1005.4), baris)}
TOMBOL = {
    **_ABU,
    "CH1": (_fx(690.4), _fy(354.6), "CH 1"), "MATH": (_fx(750), _fy(354.6), "MATH"),
    "CH2": (_fx(809.2), _fy(354.6), "CH 2"), "H MENU": (_fx(911.2), _fy(354.6), "MENU"),
    "T MENU": (_fx(1005.4), _fy(354.6), "MENU"), "SINGLE": (_fx(1005.4), _fy(398.8), "SINGLE"),
    "FORCE": (_fx(1005.4), _fy(443), "FORCE"),
}
# Kenop: nama -> (x, y, jari-jari, tulisan).
KENOP = {
    "var": (_fx(690.4), _fy(202), 16, "VARIABLE"), "pos1": (_fx(690.4), _fy(290.4), 16, ""),
    "pos2": (_fx(809), _fy(290.4), 16, ""), "posh": (_fx(911.5), _fy(290.4), 16, ""),
    "level": (_fx(1007), _fy(290.4), 16, "LEVEL"),
    "volt1": (_fx(690.4), _fy(433), 26, "VOLTS/DIV"),
    "volt2": (_fx(809.2), _fy(433), 26, "VOLTS/DIV"),
    "waktu": (_fx(911.2), _fy(433), 26, "TIME/DIV"),
}
FUNGSI = [(_fx(608.5), _fy(y)) for y in (225.5, 274.5, 324.5, 373.5, 423)]
DAYA = (_fx(75.6), _fy(566))          # tombol POWER
BNC = {"masuk1": (_fx(688.8), _fy(547.5)), "masuk2": (_fx(806), _fy(547.5)),
       "ext": (_fx(1001), _fy(547.5))}
TANAH = (_fx(896), _fy(560))
UJI = (_fx(600), _fy(549))          # terminal sinyal uji

SUMBER = QRectF(30, 592, 536, 88)
GND = (90, 592)
KARTU = (QRectF(592, 470, 314, 98), QRectF(592, 582, 314, 98))
SIMPAN = ((392, 578, 0), (438, 578, 0))  # pose probe yang dilepas
SIMPAN_PAPAN = ((130, 451, 90), (280, 451, 90))  # di meja papan rakit: rebah di atas papannya
PANJANG_PROBE = 112
METER = QRectF(592, 466, 314, 216)       # multimeter kecil di meja gabungan
SYNC = (540, 640)                        # keluaran SYNC pembangkit, ke EXT TRIG


def keluar(s):
    """Letak titik ukur sebuah sumber di tepi atas kotaknya."""
    if hasattr(s, "papan"):
        return gambar_papan.titik_probe()
    if hasattr(s, "klip"):
        return ((130, 592), (300, 592), (470, 592))
    x = {2: (180, 320), 3: (180, 285, 390)}[len(s.titik)]
    return tuple((a, 592) for a in x)


KUNING, BIRU = QColor("#e3b912"), QColor("#2f7fd0")
WARNA_KANAL = (KUNING, BIRU)


def ikon(ukuran):
    """Gambar ikon aplikasi: layar kecil dengan gelombang sinus."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(bulat(QRectF(3, 3, 58, 58), 12), gradasi(3, 3, 61, 61, "#5d6b78", "#29323a"))
    p.fillPath(bulat(QRectF(9, 11, 46, 34), 5), QColor("#05080a"))
    gelombang = QPainterPath(QPointF(12, 28))
    for i in range(1, 41):
        gelombang.lineTo(12 + i, 28 - 11 * math.sin(i * 2 * math.pi / 20))
    p.strokePath(gelombang, QPen(QColor("#ffe14a"), 3.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for x, warna in ((20, KUNING), (32, QColor("white")), (44, BIRU)):
        p.fillPath(lingkaran(QPointF(x, 53), 4), warna)
    p.end()
    return peta


# --- Meja dan bodi -------------------------------------------------------

def meja(p, kotak):
    """Alas kerja antistatik di atas meja, digambar di seluruh kotak ini."""
    p.fillRect(kotak, gradasi(0, kotak.top(), 0, kotak.bottom(), tema.warna("#eef2f5"),
                              tema.warna("#c6d0d7")))
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    atas, bawah, tepi = tema.alas()
    jalur = bulat(kotak.adjusted(6, 6, -8, -6), 14)
    bayangan(p, jalur, 0, 2, 6, 70)
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), atas, bawah))
    tekstur(p, jalur, 0.8)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(tepi), 1.2))
    p.drawPath(bulat(kotak.adjusted(12, 12, -14, -12), 10))
    p.setPen(QPen(QColor(255, 255, 255, 26 if tema.aktif else 120), 1))
    p.drawPath(jalur)
    p.restore()


# Lebar tulisan di foto, dalam piksel meja.
_LEBAR = {"VARIABLE": 41, "Acquire": 27, "Display": 26, "Utility": 20, "Help": 16.5, "Autoset": 30,
          "Cursor": 24, "Measure": 31, "Save/Recall": 42.5, "Hardcopy": 34, "Run/Stop": 33,
          "VERTICAL": 45, "HORIZONTAL": 60, "TRIGGER": 41, "LEVEL": 18, "CH 1": 17.5, "MATH": 23,
          "CH 2": 18, "MENU": 23.5, "SINGLE": 28.5, "FORCE": 27.5, "VOLTS/DIV": 41,
          "TIME/DIV": 34}
HURUF, NILA = "#33363f", "#3a3e58"


def _gagang(p):
    """Lengan dan engsel gagang di belakang badan."""
    for x1, x2, dalam in ((14, 52, 1), (1060, 1098, -1)):
        lengan = _fr(x1, 90, x2, 420)
        p.fillRect(lengan, gradasi(lengan.left(), 0, lengan.right(), 0, "#aeb7c0", "#cfd8de",
                                   "#98a1ab"))
        engsel = _fr(x1 - 12 if dalam > 0 else x1 + 10, 330, x2 - 10 if dalam > 0 else x2 + 12, 466)
        p.fillPath(bulat(engsel, 14), gradasi(engsel.left(), 0, engsel.right(), 0, "#8b9199",
                                              "#c3cad1", "#8d949c"))


def bodi(p):
    _gagang(p)
    for x in (133, 897):
        p.fillPath(bulat(_fr(x, 590, x + 75, 621), 12), gradasi(0, _fy(600), 0, _fy(621), "#e9ece5",
                                                                "#b9beb7"))
    jalur = bulat(BODI, 15)
    bayangan(p, jalur, 4, 12, 20, 120)
    p.fillPath(jalur, gradasi(0, BODI.top(), 0, BODI.bottom(), "#eef2ec", "#dbe1da", "#d0d6cf"))
    tekstur(p, jalur, 0.35)
    p.setPen(QPen(QColor("#b9c0b8"), 1.2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(jalur)
    _bingkai_layar(p)
    _pelat(p)
    _masukan(p)
    _bawah(p)


def _bingkai_layar(p):
    """Cekungan di sekeliling layar, bingkai hitamnya, dan garis ke tombol fungsi."""
    luar = QRectF(LAYAR.left() - 25, LAYAR.top() - 13, 0, 0)
    luar.setBottomRight(QPointF(LAYAR.right() + 4, LAYAR.bottom() + 26))
    p.fillPath(bulat(luar, 16), gradasi(luar.left(), 0, luar.right(), 0, "#e9ede7", "#dfe4dd",
                                        "#dbe1da"))
    p.setPen(QPen(QColor("#c3c9c1"), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(luar, 16))
    for x, y in FUNGSI:
        for geser, warna in ((1, "#f7faf5"), (0, "#a9b0a8")):
            jalur = QPainterPath(QPointF(LAYAR.right() + 4, y - 3 + geser))
            jalur.lineTo(x - 40, y - 3 + geser)
            jalur.cubicTo(QPointF(x - 26, y - 3 + geser), QPointF(x - 24, y - 15 + geser),
                          QPointF(x, y - 15 + geser))
            jalur.cubicTo(QPointF(x + 26, y - 15 + geser), QPointF(x + 26, y + 15 + geser),
                          QPointF(x, y + 15 + geser))
            jalur.cubicTo(QPointF(x - 24, y + 15 + geser), QPointF(x - 26, y + 3 + geser),
                          QPointF(x - 40, y + 3 + geser))
            jalur.lineTo(LAYAR.right() + 4, y + 3 + geser)
            p.strokePath(jalur, QPen(QColor(warna), 1))
    p.fillPath(bulat(LAYAR.adjusted(-5, -5, 5, 5), 4), QColor("#0a080c"))


def _pelat(p):
    jalur = bulat(PELAT, 12)
    p.fillPath(jalur, gradasi(0, PELAT.top(), 0, PELAT.bottom(), "#e4eae2", "#d3d9d2"))
    for geser, warna in ((1.4, "#f6f9f4"), (0, "#9ba29b")):
        p.setPen(QPen(QColor(warna), 1.3))
        p.setBrush(Qt.NoBrush)
        p.drawPath(jalur.translated(geser, geser))
    for x, y in ((644, 198), (644, 450), (1055, 198), (1055, 435)):
        c = QPointF(_fx(x), _fy(y))
        p.fillPath(lingkaran(c, 7), gradasi(c.x() - 5, c.y() - 5, c.x() + 5, c.y() + 5, "#f8faf6",
                                            "#aab0a9"))
        p.fillRect(QRectF(c.x() - 1.4, c.y() - 5.5, 2, 11), QColor("#5f645f"))
    for x1, x2, isi in ((668.8, 851.5, "VERTICAL"), (865, 956, "HORIZONTAL"),
                        (970, 1033, "TRIGGER")):
        kotak = _fr(x1, 249.6, x2, 260.6)
        p.fillPath(bulat(kotak, 4.7), QColor("#a7aebc"))
        tulis(p, kotak.center().x(), kotak.center().y(), isi, 8.5, NILA, True, _LEBAR[isi])
    p.setPen(QPen(QColor("#a7aebc"), 1.6))
    for x in (857.7, 962.3):
        p.drawLine(QPointF(_fx(x), _fy(262)), QPointF(_fx(x), _fy(457)))
    for nama, (x, y, isi) in TOMBOL.items():
        atas = y - (19.4 if nama in _ABU else 18.6)
        if nama == "Autoset":
            p.fillPath(bulat(QRectF(x - 20.5, atas - 4.8, 41, 9.6), 4.8), QColor(NILA))
        tulis(p, x, atas, isi, 8, "#f1f4ee" if nama == "Autoset" else HURUF, nama == "Autoset",
              _LEBAR[isi])
    for nama, (x, y, r, isi) in KENOP.items():
        if nama == "level":
            tulis(p, _fx(981.5), _fy(269.6), isi, 7, HURUF, False, _LEBAR[isi])
        elif isi:
            tulis(p, x, y - (30 if nama == "var" else 36.5), isi, 8, HURUF, nama == "var",
                  _LEBAR[isi])
    p.setPen(QPen(QColor("#9da4a6"), 1.2))
    p.setBrush(Qt.NoBrush)
    for x, y, arah in ((718.8, 280.4, 0), (718.8, 297.3, 180), (837.7, 280.4, 0),
                       (837.7, 297.3, 180), (881.5, 289, -90), (939.2, 289, 90)):
        putar = QTransform().translate(_fx(x), _fy(y)).rotate(arah)
        p.drawPolygon(putar.map(QPolygonF([QPointF(0, -4.8), QPointF(4.6, 4.4), QPointF(-4.6, 4.4)])))
    for x, warna in ((690.4, "#d3d62c"), (809.2, "#5c9fe0")):
        for dx, dy, r in ((34.2, -16.9, 3), (38.8, -4.2, 4.4), (37.7, 13.5, 6.4), (27.7, 33, 9)):
            p.fillPath(lingkaran(QPointF(_fx(x + dx), _fy(433 + dy)), r * SKALA_FOTO),
                       QColor(warna))


def _masukan(p):
    """Pelat colokan yang sisi kirinya miring."""
    k = MASUKAN
    jalur = QPainterPath(QPointF(k.left() + 26, k.top()))
    jalur.lineTo(k.right() - 10, k.top())
    jalur.quadTo(k.topRight(), QPointF(k.right(), k.top() + 10))
    jalur.lineTo(k.right(), k.bottom() - 10)
    jalur.quadTo(k.bottomRight(), QPointF(k.right() - 10, k.bottom()))
    jalur.lineTo(k.left() + 6, k.bottom())
    jalur.quadTo(QPointF(k.left() - 2, k.bottom()), QPointF(k.left() + 2, k.bottom() - 12))
    jalur.lineTo(k.left() + 14, k.top() + 9)
    jalur.quadTo(QPointF(k.left() + 17, k.top()), QPointF(k.left() + 26, k.top()))
    p.strokePath(jalur.translated(-3, -3), QPen(QColor("#aab1aa"), 1.6))
    p.fillPath(jalur, gradasi(0, k.top(), 0, k.bottom(), "#dfe9e6", "#e6efec", "#d2dbd8"))
    p.strokePath(jalur, QPen(QColor("#b5bdb8"), 1))
    for nama, isi, lebar in (("masuk1", "CH1", 18), ("masuk2", "CH2", 18.5),
                             ("ext", "EXT TRIG", 43)):
        x, y = BNC[nama]
        tulis(p, x, _fy(515.6), isi, 9, HURUF, True, lebar)
        _tanah_rangka(p, x, y + 17)
        _bnc(p, x, y, {"masuk1": KUNING, "masuk2": BIRU}.get(nama, QColor("#6d777e")))
    tulis(p, _fx(716.5), _fy(535.5), "X", 8, "#8b9392")
    tulis(p, _fx(833.8), _fy(535.5), "Y", 8, "#8b9392")
    for x in (747.5, 949.5):
        x = _fx(x)
        p.setPen(QPen(QColor(HURUF), 1.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        y = _fy(543)
        p.drawPolygon(QPolygonF([QPointF(x, y - 8), QPointF(x + 8, y + 6), QPointF(x - 8, y + 6)]))
        tulis(p, x, y + 1.5, "!", 9, HURUF, True)
        for i, (isi, lebar) in enumerate((("1MΩ//22pF", 38), ("300V CAT II", 39),
                                          ("MAX. 300Vpk", 40.5))):
            tulis(p, x, _fy(560.5 + 10.2 * i), isi, 7, HURUF, False, lebar)
    x, y = TANAH
    _tanah_rangka(p, x, y + 11)
    p.fillPath(lingkaran(QPointF(x, y), 11), gradasi(x - 8, y - 8, x + 8, y + 8, "#fbfcfa",
                                                     "#a9afaa"))
    p.fillPath(lingkaran(QPointF(x, y), 5.6), QColor("#17151a"))


def _tanah_rangka(p, x, y):
    """Lambang sambungan ke rangka alat."""
    p.setPen(QPen(QColor(HURUF), 1.2))
    p.drawLine(QPointF(x, y - 4), QPointF(x, y + 7))
    p.drawLine(QPointF(x - 6, y + 7), QPointF(x + 7, y + 7))
    for dx in (-5, 0.5, 6):
        p.drawLine(QPointF(x + dx, y + 7), QPointF(x + dx - 3.5, y + 13))


def _bnc(p, x, y, warna):
    pusat = QPointF(x, y)
    bayangan(p, lingkaran(pusat, 17), 2, 4, 7, 110)
    p.fillPath(lingkaran(pusat, 17.4), gradasi(x - 12, y - 12, x + 12, y + 12, "#d8d3cd", "#6b625c",
                                               "#c3bdb6"))
    p.fillPath(lingkaran(pusat, 14), gradasi(x - 10, y - 10, x + 10, y + 10, "#3b3531", "#8d857d"))
    p.fillPath(lingkaran(pusat, 9.5), gradasi(x - 6, y - 6, x + 6, y + 6, "#a8a199", "#6c645d"))
    p.fillPath(lingkaran(pusat, 5), QColor("#cfc9bf"))
    p.fillPath(lingkaran(pusat, 2.2), QColor("#3a2c17"))


def daya(p, hidup):
    """Tombol POWER: masuk saat menyala, menonjol saat mati."""
    x, y = DAYA
    pusat = QPointF(x, y)
    p.fillPath(lingkaran(pusat, 15), QColor("#8f958e"))
    if hidup:
        p.fillPath(lingkaran(pusat, 14.2), QColor("#6d736c"))
        p.fillPath(lingkaran(QPointF(x + 0.6, y + 1), 12.6), gradasi(
            x - 9, y - 9, x + 9, y + 9, "#c6cdc5", "#e6ebe4"))
    else:
        bayangan(p, lingkaran(pusat, 13.6), 2, 4, 6, 120)
        p.fillPath(lingkaran(pusat, 13.8), gradasi(x - 10, y - 10, x + 10, y + 10, "#ffffff",
                                                   "#aab1a9"))
        p.fillPath(lingkaran(pusat, 11), gradasi(x - 8, y - 8, x + 8, y + 8, "#f4f7f2", "#ccd3cb"))


def _bawah(p):
    ceruk = _fr(50, 520.6, 100.6, 592.5)
    p.fillPath(bulat(ceruk, 12), gradasi(0, ceruk.top(), 0, ceruk.bottom(), "#c4cbc3", "#d9dfd8"))
    p.setPen(QPen(QColor("#a7aea6"), 1))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(ceruk, 12))
    x, y = DAYA
    tulis(p, x, _fy(530), "POWER", 7.5, "#8d938c", False, 31)
    tulis(p, x, _fy(541), "▂ I   ▟ O", 6.5, "#8d938c", False, 28)
    pelat = _fr(120.6, 540.6, 458.8, 569)
    p.fillPath(bulat(pelat, 4), gradasi(0, pelat.top(), 0, pelat.bottom(), "#cfd8dc", "#e9efef"))
    tengah = _fy(555)
    tulis(p, _fx(174.4), tengah, "GW INSTEK", 13, "#24242c", True, 84)
    tulis(p, _fx(275), tengah, "GDS-1022", 10.5, "#474b63", True, 73)
    tulis(p, _fx(402), _fy(549.6), "Digital Storage Oscilloscope", 7.5, "#4a4e58", False, 88)
    tulis(p, _fx(402), _fy(560.6), "25MHz   250M Sa/s   SIMULATOR", 7, "#4a4e58", False, 88)
    kartu = _fr(477, 520.6, 624, 594)
    for geser, warna in ((1.2, "#f3f6f1"), (0, "#a7aea6")):
        p.setPen(QPen(QColor(warna), 1.1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(bulat(kartu.translated(geser, geser), 6))
    p.fillPath(bulat(_fr(507, 553, 551, 587), 7), QColor("#c9cfc8"))
    p.fillPath(bulat(_fr(486, 562, 574, 573.5), 2), QColor("#0d0b10"))
    tulis(p, _fx(530), _fy(540), "SD", 12, "#a3aaa2", True, 24)
    tulis(p, _fx(600), _fy(533.5), "≈2V ⊓", 9, "#8d938c", False, 32)
    x, y = UJI
    p.fillPath(bulat(QRectF(x - 13, y - 6, 26, 12), 3), QColor("#8d8a80"))
    for dx in (-6, 6):
        p.fillPath(lingkaran(QPointF(x + dx, y), 4), gradasi(x + dx - 3, y - 3, x + dx + 3, y + 3,
                                                             "#fff6dc", "#a08a55"))


# --- Bagian yang bergerak ------------------------------------------------

def tombol(p, nama, ditekan, menyala):
    x, y, _ = TOMBOL[nama]
    lebar, tinggi = (33, 21) if nama in _ABU else (29, 19)
    kotak = QRectF(x - lebar / 2, y - tinggi / 2 + (1.2 if ditekan else 0), lebar, tinggi)
    jalur = bulat(kotak, 5.5)
    p.fillPath(bulat(QRectF(x - lebar / 2 - 1.6, y - tinggi / 2 - 1.6, lebar + 3.2, tinggi + 3.2), 7),
               QColor("#4c5050"))
    if not ditekan:
        bayangan(p, jalur, 0.8, 2, 3, 70)
    if nama in _ABU:                         # tombol abu-abu tidak punya lampu
        warna = ("#8d929d", "#a4a9b4") if ditekan else ("#b3b8c2", "#8f949f")
    elif menyala:
        warna = {"CH1": ("#f0ef6a", "#d3d32e"), "CH2": ("#86bbf2", "#5a97db"),
                 "MATH": ("#f0877f", "#d9534a")}.get(nama, ("#f4f8f1", "#d5dcd3"))
    else:
        warna = ("#d9dfd7", "#e6ebe3") if ditekan else ("#f4f8f1", "#d5dcd3")
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), *warna))


def tombol_fungsi(p, i, ditekan):
    x, y = FUNGSI[i]
    jalur = QPainterPath()
    jalur.addEllipse(QPointF(x, y + (1 if ditekan else 0)), 18, 11.5)
    luar = QPainterPath()
    luar.addEllipse(QPointF(x, y), 19.4, 12.9)
    p.fillPath(luar, QColor("#3f4048"))
    p.fillPath(jalur, gradasi(0, y - 11, 0, y + 11, *(("#3e4056", "#55576f") if ditekan else
                                                     ("#6d6f88", "#45475d"))))


def kenop(p, nama, sudut):
    x, y, r, _ = KENOP[nama]
    pusat = QPointF(x, y)
    besar = r > 20
    bayangan(p, lingkaran(pusat, r), 1, 7 if besar else 5, 10 if besar else 7, 120)
    p.fillPath(lingkaran(pusat, r), gradasi(x - r, y - r, x + r, y + r, "#f1f4f3", "#c3c9cd",
                                            "#8f959b"))
    d = r * 0.86
    p.fillPath(lingkaran(pusat, d), gradasi(x - d, y - d, x + d, y + d, "#b4bac0", "#a9afb5",
                                            "#bcc1c6"))
    a = math.radians(sudut)
    c = QPointF(x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86)
    s = 4 if besar else 3
    p.fillPath(lingkaran(c, s), QColor("#8a9096"))                 # lekuk jari ikut berputar
    p.fillPath(lingkaran(c + QPointF(0.8, 0.8), s - 0.8), QColor("#d9dedf"))


def isi_layar(p, o):
    p.save()
    p.translate(LAYAR.topLeft())
    p.scale(SKALA_LAYAR, SKALA_LAYAR)
    p.setClipRect(QRectF(0, 0, layar.LEBAR, layar.TINGGI), Qt.IntersectClip)
    layar.gambar(p, o)
    p.restore()


# --- Meja: sumber sinyal, probe, dan kartu probe -------------------------

def sumber(p, s, ditekan=False, tutup=False):
    """tutup: angka di layar kecilnya disembunyikan karena itu jawaban soalnya."""
    jalur = bulat(SUMBER, 10)
    bayangan(p, jalur, 5, 10, 14, 110)
    p.fillPath(jalur, gradasi(0, 592, 0, 680, "#2f5d50", "#234a3f", "#183229"))
    tekstur(p, jalur, 0.7)
    if hasattr(s, "klip"):
        _papan_klip(p, s)
        return
    teks(p, 180 if len(s.titik) == 2 else 285, 654, s.nama, 16, "white", tebal=True)
    for (x, y), nama in ((GND, "GND"), *zip(keluar(s), s.titik)):
        p.fillPath(lingkaran(QPointF(x, y + 8), 9), gradasi(x - 6, y + 2, x + 6, y + 14, "#fff1c4",
                                                           "#a87a22"))
        p.fillPath(lingkaran(QPointF(x, y + 8), 3.5), QColor("#2b2310"))
        teks(p, x, y + 28, nama, 12, "#dff1ea", tebal=True)
    if len(s.titik) > 2 or getattr(s, "tanpa_layar", False):
        return
    layar_kecil = QRectF(400, 606, 152, 60)
    p.fillPath(bulat(layar_kecil, 5), QColor("#0c1613"))
    if hasattr(s, "tekan"):
        kotak = bulat(TOMBOL_PULSA, 8)
        p.fillPath(kotak, gradasi(0, 612, 0, 660, *(("#a3231d", "#c9372f") if ditekan else
                                                    ("#ff6a5c", "#b3261e"))))
        teks(p, TOMBOL_PULSA.center().x(), TOMBOL_PULSA.center().y(), "KIRIM PULSA", 13, "white",
             tebal=True)
        return
    if tutup:
        teks(p, 476, 636, "? Hz   ? Vpp", 14, "#7ff0b8")
        return
    f = s.frekuensi(0)
    if hasattr(s, "g") and isinstance(s.g, list):
        for i, g in enumerate(s.g):
            teks(p, 476, 624 + 24 * i, f"{i + 1}: {satuan.tulis(g.frek, 'Hz')}, "
                                       f"{satuan.tulis(g.vpp, 'V')}pp", 12, "#7ff0b8")
    else:
        teks(p, 476, 636, satuan.tulis(f, "Hz") if f else "tidak berulang", 14, "#7ff0b8")


TOMBOL_PULSA = QRectF(414, 614, 124, 44)


def _papan_klip(p, s):
    """Papan R1-R2 untuk latihan klip ground."""
    titik = keluar(s)
    p.setPen(QPen(QColor("#e0a35c"), 4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(titik[0][0], 600), QPointF(titik[2][0], 600))
    p.setPen(QPen(QColor("#e0a35c"), 3))
    for x in (titik[0][0], titik[2][0]):
        p.drawLine(QPointF(x, 600), QPointF(x, 652))
    p.drawLine(QPointF(titik[0][0], 652), QPointF(titik[2][0], 652))
    for i, nama in ((0, "R1"), (1, "R2")):
        x = (titik[i][0] + titik[i + 1][0]) / 2
        p.fillPath(bulat(QRectF(x - 34, 590, 68, 20), 9), gradasi(0, 590, 0, 610, "#f4e3bd",
                                                                  "#e3c891", "#9a7a42"))
        teks(p, x, 600, nama, 13, "#3d2c06", tebal=True)
    for (x, y), nama in zip(titik, s.titik):
        p.fillPath(lingkaran(QPointF(x, y + 8), 10), gradasi(x - 6, y + 2, x + 6, y + 14,
                                                            "#fff1c4", "#a87a22"))
        p.fillPath(lingkaran(QPointF(x, y + 8), 3.5), QColor("#2b2310"))
        teks(p, x + (-22 if nama == "A" else 22), y + 26, nama, 16, "white", tebal=True)
    teks(p, 300, 636, s.nama, 14, "white", tebal=True)
    kotak = QRectF(220, 652 - 11, 160, 22)
    p.fillPath(bulat(kotak.translated(0, 12), 6), QColor("#0c1613"))
    teks(p, 300, 664, {"pln": "220 V~ · 50 Hz"}.get(s.jenis, "⊓⊔ 10 Vpp · 1 kHz"), 12, "#7ff0b8")
    if s.jenis != "baterai":
        x = titik[2][0] + 46
        p.setPen(QPen(QColor("#7ff08a"), 3))
        p.drawLine(QPointF(titik[2][0], 652), QPointF(x, 652))
        for i, lebar in enumerate((13, 9, 4)):
            p.drawLine(QPointF(x - lebar, 654 + 5 * i), QPointF(x + lebar, 654 + 5 * i))
        teks(p, x, 675, "tanah", 11, "#7ff08a")


def kabel_sync(p):
    """Kabel dari keluaran SYNC pembangkit ke EXT TRIG."""
    awal, akhir = QPointF(*BNC["ext"]), QPointF(566, 636)
    jalur = QPainterPath(awal)
    jalur.cubicTo(QPointF(awal.x() + 60, 462), QPointF(640, 430), QPointF(582, 520))
    jalur.cubicTo(QPointF(570, 560), QPointF(600, 630), akhir)
    garis = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.strokePath(jalur, QPen(QColor("#4a545c"), 6, *garis))
    p.strokePath(jalur.translated(-0.8, -0.8), QPen(QColor(255, 255, 255, 90), 1.4, *garis))
    p.fillPath(lingkaran(awal, 15), gradasi(awal.x() - 10, awal.y() - 10, awal.x() + 10,
                                            awal.y() + 10, "#6a7075", "#1b1e20"))
    p.fillPath(bulat(QRectF(552, 626, 18, 20), 4), QColor("#9aa3aa"))
    teks(p, 532, 672, "SYNC", 10, "#dff1ea", tebal=True)


# --- Multimeter kecil untuk meja gabungan --------------------------------

def tombol_meter():
    """Letak sakelar DCV dan ACV pada multimeter kecil."""
    return (QRectF(METER.x() + 178, METER.bottom() - 48, 58, 32),
            QRectF(METER.x() + 236, METER.bottom() - 48, 58, 32))


_SKALA_METER = (0.1, 0.25, 2.5, 10, 50, 250, 1000)


def batas_meter(volt):
    return next((b for b in _SKALA_METER if abs(volt) <= b), 1000)


def multimeter(p, mode, volt, sudut, judul="Multimeter di titik CH1", sakelar=True):
    """sudut: letak jarum 0 sampai 1. volt None berarti hasilnya belum dibuka."""
    jalur = bulat(METER, 14)
    bayangan(p, jalur, 5, 9, 14, 110)
    p.fillPath(jalur, gradasi(592, 466, 906, 682, "#66716f", "#434c4b", "#2d3433"))
    tekstur(p, jalur, 0.6)
    kaca = METER.adjusted(12, 12, -12, -60)
    p.fillPath(bulat(kaca, 7), gradasi(0, kaca.top(), 0, kaca.bottom(), "#fbfaf5", "#ebe8de"))
    batas = batas_meter(volt or 0)
    pusat, r = QPointF(kaca.center().x(), kaca.bottom() + 46), 150

    def titik(x, jari):
        a = math.radians(-46 + 92 * x)
        return QPointF(pusat.x() + jari * math.sin(a), pusat.y() - jari * math.cos(a))

    p.save()
    p.setClipPath(bulat(kaca, 7))
    p.setPen(QPen(QColor("#1d2124"), 1.3))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(pusat.x() - r, pusat.y() - r, 2 * r, 2 * r), 44 * 16, 92 * 16)
    for i in range(51):
        besar = i % 10 == 0
        p.setPen(QPen(QColor("#1d2124"), 1.7 if besar else 0.8))
        p.drawLine(titik(i / 50, r), titik(i / 50, r - (11 if besar else 6)))
        if besar:
            t = titik(i / 50, r - 22)
            isi = "?" if volt is None else f"{batas * i / 50:g}".replace(".", ",")
            teks(p, t.x(), t.y(), isi, 11, "#1d2124", -46 + 92 * i / 50)
    teks(p, pusat.x(), kaca.bottom() - 44, mode, 15, "#0b5cad", tebal=True)
    ujung = titik(sudut, r + 4)
    p.setPen(QPen(QColor(0, 0, 0, 40), 3))
    p.drawLine(pusat + QPointF(3, 3), ujung + QPointF(3, 3))
    p.setPen(QPen(QColor("#c0201a"), 1.8))
    p.drawLine(pusat, ujung)
    p.restore()
    teks(p, METER.x() + 92, METER.bottom() - 32, judul, 12, "#f2f4f3")
    for kotak, nama in zip(tombol_meter(), ("DCV", "ACV")) if sakelar else ():
        aktif = nama == mode
        p.fillPath(bulat(kotak.adjusted(2, 0, -2, 0), 8), QColor("#f2f4f3" if aktif else "#59636a"))
        teks(p, kotak.center().x(), kotak.center().y(), nama, 14,
             "#1d2321" if aktif else "#dbe3e9", tebal=True)

_KULIT = ("#0d0f10", "#6a7075", "#2c3033", "#0a0b0c")


def _badan_probe():
    """Probe osiloskop, ujung di (0, 0) dan badannya memanjang ke atas."""
    jalur = QPainterPath(QPointF(-3, -14))
    for x, y in ((-7, -26), (-12, -27), (-12, -33), (-8, -34), (-8.5, -74), (-6, -96), (-3.5, -100),
                 (-3, -112), (3, -112), (3.5, -100), (6, -96), (8.5, -74), (8, -34), (12, -33),
                 (12, -27), (7, -26), (3, -14)):
        jalur.lineTo(x, y)
    jalur.closeSubpath()
    return jalur


BADAN = _badan_probe()


def ekor(pose):
    x, y, sudut = pose
    a = math.radians(sudut)
    return QPointF(x + PANJANG_PROBE * math.sin(a), y - PANJANG_PROBE * math.cos(a))


def kabel(p, i, pose):
    awal, akhir = QPointF(*BNC[f"masuk{i + 1}"]), ekor(pose)
    a = math.radians(pose[2])
    jalur = QPainterPath(awal)
    jalur.cubicTo(QPointF(awal.x(), awal.y() + 90),
                  QPointF(akhir.x() + 70 * math.sin(a), akhir.y() - 70 * math.cos(a)), akhir)
    garis = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.strokePath(jalur.translated(3, 6), QPen(QColor(0, 0, 0, 45), 6, *garis))
    p.strokePath(jalur, QPen(QColor("#15181a"), 6, *garis))
    p.strokePath(jalur.translated(-0.8, -0.8), QPen(QColor(255, 255, 255, 60), 1.4, *garis))
    p.fillPath(lingkaran(awal, 15), gradasi(awal.x() - 10, awal.y() - 10, awal.x() + 10,
                                            awal.y() + 10, "#6a7075", "#1b1e20"))
    p.fillPath(lingkaran(awal, 6), WARNA_KANAL[i])


def letak_klip(pose):
    """Tempat klip hitam yang tidak menjepit apa pun: tergantung di samping probe."""
    x, y, sudut = pose
    return QTransform().translate(x, y).rotate(sudut).map(QPointF(-34, -6))


def probe(p, i, pose, tanah):
    """tanah: titik yang dijepit klip hitam, atau None."""
    x, y, sudut = pose
    putar = QTransform().translate(x, y).rotate(sudut)
    if tanah:
        a, b = putar.map(QPointF(-9, -30)), QPointF(*tanah)
        jalur = QPainterPath(a)
        jalur.quadTo(QPointF((a.x() + b.x()) / 2, max(a.y(), b.y()) - 46), b)
        p.strokePath(jalur, QPen(QColor("#15181a"), 2.4, Qt.SolidLine, Qt.RoundCap))
        p.fillPath(bulat(QRectF(b.x() - 5, b.y() - 14, 10, 16), 2.5), QColor("#23272a"))
        p.fillPath(bulat(QRectF(b.x() - 5, b.y() - 14, 10, 4), 2), WARNA_KANAL[i])
    p.save()
    p.setTransform(putar, True)
    bayangan(p, BADAN, 0, 0, 8, 90)
    p.setPen(Qt.NoPen)
    p.setBrush(gradasi(-2, 0, 2, 0, "#83898d", "#ffffff", "#6d7377"))
    p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(2, -5), QPointF(2, -15), QPointF(-2, -15),
                             QPointF(-2, -5)]))
    p.setBrush(gradasi(-10, 0, 10, 0, *_KULIT))
    p.drawPath(BADAN)
    p.fillPath(bulat(QRectF(-8.5, -92, 17, 8), 2), WARNA_KANAL[i])
    for k in range(6):
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawLine(QPointF(-7, -42 - 5 * k), QPointF(6, -42 - 5 * k))
    p.restore()


def daerah_kartu(i):
    """(kotak x1, kotak x10, pusat sekrup) pada kartu probe kanal i."""
    k = KARTU[i]
    return (QRectF(k.x() + 16, k.y() + 42, 62, 34), QRectF(k.x() + 78, k.y() + 42, 62, 34),
            QPointF(k.x() + 230, k.y() + 56))


def kartu(p, i, kanal):
    kotak = KARTU[i]
    jalur = bulat(kotak, 12)
    atas, bawah, tulisan, kelabu, alur = tema.kartu()
    bayangan(p, jalur, 3, 6, 10, 70)
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), atas, bawah))
    p.fillPath(bulat(QRectF(kotak.x(), kotak.y() + 12, 5, kotak.height() - 24), 2), WARNA_KANAL[i])
    teks(p, kotak.x() + 78, kotak.y() + 20, f"Probe CH{i + 1}", 14, tulisan, tebal=True)
    satu, sepuluh, sekrup = daerah_kartu(i)
    p.fillPath(bulat(satu.united(sepuluh), 9), QColor(alur))
    for bagian, nilai in ((satu, 1), (sepuluh, 10)):
        aktif = kanal.redam == nilai
        if aktif:
            p.fillPath(bulat(bagian.adjusted(2, 2, -2, -2), 8),
                       QColor("#1b6cc2" if tema.aktif else "#23292e"))
        teks(p, bagian.center().x(), bagian.center().y(), f"×{nilai}", 15,
             "white" if aktif else kelabu, tebal=True)
    teks(p, sekrup.x(), kotak.y() + 20, "Kompensasi", 13, tulisan)
    redup = kanal.redam == 1
    p.setOpacity(0.35 if redup else 1)
    p.fillPath(lingkaran(sekrup, 21), gradasi(sekrup.x() - 14, sekrup.y() - 14, sekrup.x() + 14,
                                              sekrup.y() + 14, "#ffffff", "#8f999f"))
    p.fillPath(lingkaran(sekrup, 16), gradasi(sekrup.x() - 12, sekrup.y() - 12, sekrup.x() + 12,
                                              sekrup.y() + 12, "#b98a2b", "#f3d98c"))
    a = math.radians(kanal.komp * 120)
    d = QPointF(12 * math.sin(a), -12 * math.cos(a))
    p.setPen(QPen(QColor("#3d2c06"), 3.4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(sekrup - d, sekrup + d)
    p.setOpacity(1)
    teks(p, sekrup.x(), kotak.bottom() - 12, "hanya di ×10" if redup else "seret atau roda mouse",
         10, kelabu)


# --- Penunjuk bagian -----------------------------------------------------

def daerah(nama):
    """Kotak di sekeliling sebuah bagian (kunci di bantuan.BAGIAN)."""
    if nama == "layar":
        return LAYAR
    if nama == "F":
        return QRectF(478, FUNGSI[0][1] - 18, 50, FUNGSI[4][1] - FUNGSI[0][1] + 36)
    if nama in TOMBOL:
        x, y, _ = TOMBOL[nama]
        return QRectF(x - 24, y - 15, 48, 30)
    if nama in KENOP:
        x, y, r, _ = KENOP[nama]
        return QRectF(x - r - 5, y - r - 5, 2 * r + 10, 2 * r + 10)
    x, y = {**BNC, "tanah": TANAH, "uji": UJI, "POWER": DAYA}[nama]
    r = 25 if nama in BNC else 19 if nama == "POWER" else 17
    return QRectF(x - r, y - r, 2 * r, 2 * r)


def penunjuk(p, nama):
    p.setBrush(Qt.NoBrush)
    for lebar, a in ((9, 80), (4, 255)):
        p.setPen(QPen(alfa(QColor("#ffb81f"), a), lebar))
        p.drawRoundedRect(daerah(nama), 10, 10)
