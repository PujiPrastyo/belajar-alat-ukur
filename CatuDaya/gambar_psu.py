"""Menggambar GPP-4323, benda yang diberi daya, dan kabelnya.

Letak dan warnanya diukur dari foto depan GPP-4323 (811 x 530 piksel), satu piksel foto = satu
piksel meja.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
                         QRadialGradient)

import gambar_psu_lanjut as gl
from kuas import bayangan, bulat, gradasi, lingkaran, teks, tekstur, tulis
import psu
from psu import MEDAN, OPP

LEBAR, TINGGI = 930, 690


def _x(x):
    return x - 8


def _y(y):
    return y - 4


def _kotak(x1, y1, x2, y2):
    return QRectF(_x(x1), _y(y1), x2 - x1, y2 - y1)


BODI = _kotak(22, 42, 790, 486)
LAYAR = _kotak(90, 100, 430, 294)
_KANAL_X = {4: 524.4, 1: 574.7, 2: 625.0, 3: 675.3}
LCD = (480, 274)                             # ukuran gambar layarnya
_KOLOM, _BARIS = (522.2, 576.6, 630.6), (80, 112.5, 145, 176.9)
# Tombol: nama -> (x, y, lebar, tinggi, tulisan).
TOMBOL = {
    **{n: (_x(_KOLOM[i % 3]), _y(_BARIS[i // 3]), 42, 20.5, "•" if n == "." else n)
       for i, n in enumerate(("7", "8", "9", "4", "5", "6", "1", "2", "3", "0", ".", "Enter"))},
    **{f"F{i + 1}": (_x(117.3 + 57.4 * i), _y(332.3), 41, 17, f"F {i + 1}") for i in range(6)},
    **{n: (_x(x), _y(218), 51.5, 23, n) for n, x in (("System", 525.6), ("Advance", 593.8),
                                                     ("Memory", 662.5), ("Lock", 731.3))},
    "KIRI": (_x(695.3), _y(177.2), 37, 22, ""), "KANAN": (_x(746), _y(177.2), 37, 22, ""),
    **{f"CH{n}": (_x(x), _y(274), 34, 42, f"CH{n}") for n, x in _KANAL_X.items()},
    **{f"OUT{n}": (_x(x), _y(324.4), 34, 36, "On/Off") for n, x in _KANAL_X.items()},
    "ALL": (_x(732.5), _y(270.6), 53, 34, "All"),
    "POWER": (_x(73), _y(423), 41, 52, ""),
}
KENOP = (_x(721.3), _y(114.4), 33)
TITIK = {n: (_x(x), _y(413.5)) for n, x in (
    ("4+", 155.9), ("4-", 223), ("1+", 291.8), ("1-", 360.6), ("GND", 428.8), ("2+", 495.9),
    ("2-", 564), ("3+", 631.8), ("3-", 700.6))}
WARNA = {1: "#f4f06a", 2: "#a9e4fb", 3: "#e3b6f3", 4: "#7be36a"}
NILA = "#26344f"
BENDA = QRectF(250, 548, 250, 128)
KAKI = {"merah": (300, 560), "hitam": (450, 560)}       # kutub pada kotak benda


def ikon(ukuran):
    """Ikon aplikasi: layar empat kanal dan dua terminal."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(bulat(QRectF(3, 3, 58, 58), 12), gradasi(3, 3, 61, 61, "#33404f", "#161d27"))
    p.fillPath(bulat(QRectF(9, 9, 46, 30), 3), QColor("#05070b"))
    for i, n in enumerate((1, 2, 4, 3)):
        p.fillPath(bulat(QRectF(12 + 22 * (i % 2), 13 + 13 * (i // 2), 18, 9), 2), QColor(WARNA[n]))
    p.fillRect(QRectF(3, 42, 58, 2.5), QColor("#d9731c"))
    for x, warna in ((22, "#d12b2b"), (42, "#11151b")):
        p.fillPath(lingkaran(QPointF(x, 52), 6.5), QColor("#8e979f"))
        p.fillPath(lingkaran(QPointF(x, 52), 5), QColor(warna))
    p.end()
    return peta


# --- Badan ---------------------------------------------------------------

def bodi(p):
    p.fillPath(bulat(_kotak(364, 10, 452, 60), 12), gradasi(0, _y(10), 0, _y(50), "#dfe9ea",
                                                            "#a9b8ba"))
    for x in (99, 653):
        p.fillPath(bulat(_kotak(x, 470, x + 66, 516), 4), gradasi(0, _y(480), 0, _y(516), "#0c0e12",
                                                                  "#2a2e35"))
    jalur = bulat(BODI, 9)
    bayangan(p, jalur, 4, 10, 18, 120)
    p.fillPath(jalur, gradasi(0, BODI.top(), 0, BODI.bottom(), "#eff5f4", "#d6e0e0", "#c9d4d5"))
    tekstur(p, jalur, 0.3)
    muka = _kotak(40, 56, 478, 354)
    p.fillPath(bulat(muka, 9), QColor("#c26318"))
    p.fillPath(bulat(_kotak(40, 56, 478, 347), 8), gradasi(0, muka.top(), 0, muka.bottom(),
                                                          "#1b222b", "#0e131a"))
    tulis(p, _x(127.3), _y(72.5), "GW INSTEK", 12, "white", True, 81)
    tulis(p, _x(215.4), _y(73), "GPP-4323", 10, "#9fb6c6", True, 73)
    tulis(p, _x(366), _y(69), "Programmable DC Power Supply", 8.5, "#9aa7b0", False, 124)
    tulis(p, _x(399), _y(79.5), "32 V 3 A · SIMULATOR", 7.5, "#9aa7b0", False, 86)
    bingkai = _kotak(76, 86.5, 445.4, 315.4)
    p.fillPath(bulat(bingkai, 5), gradasi(0, bingkai.top(), 0, bingkai.bottom(), "#8fa3a8",
                                          "#dbe7e9", "#f3f8f8"))
    p.fillPath(bulat(_kotak(85, 95.4, 435, 297), 2), QColor("#04060a"))
    for i in range(6):
        p.fillRect(QRectF(_x(117.3 + 57.4 * i) - 1.6, _y(300), 3.2, 11), QColor("#c6d1d3"))
    _kanan(p)
    _bawah(p)


def _kanan(p):
    p.setBrush(Qt.NoBrush)
    for kotak, r in ((_kotak(491, 62, 662, 194), 12), (_kotak(675, 164, 767, 191), 12)):
        p.setPen(QPen(QColor("#b7c4c6"), 1.3))
        p.drawPath(bulat(kotak, r))
    luar = _kotak(490, 238, 775, 354)
    p.setPen(QPen(QColor("#9fadb0"), 1.5))
    p.drawPath(bulat(luar, 13))
    kiri = _kotak(495, 242, 702, 350)
    p.fillPath(bulat(kiri, 11), gradasi(0, kiri.top(), 0, kiri.bottom(), "#9caab0", "#a9b6bb"))
    p.fillPath(bulat(_kotak(700, 242, 771, 350), 9), QColor("#e9efe9"))
    for x in _KANAL_X.values():
        p.fillRect(QRectF(_x(x) - 1.6, _y(294), 3.2, 16), QColor("#26313d"))
    x, y = _x(732.5), _y(325)
    p.fillPath(bulat(QRectF(x - 25, y - 11, 50, 22), 2), gradasi(0, y - 11, 0, y + 11, "#565c60",
                                                                 "#b9bfc1"))
    p.fillRect(QRectF(x - 21, y - 7, 42, 13), QColor("#14181c"))
    p.fillRect(QRectF(x - 17, y - 1, 34, 5), QColor("#cfd4d5"))
    p.setPen(QPen(QColor("#3c4750"), 1.3))
    p.drawLine(QPointF(x - 9, _y(303)), QPointF(x + 9, _y(303)))
    p.fillPath(lingkaran(QPointF(x - 9, _y(303)), 2.2), QColor("#3c4750"))
    kx, ky, r = KENOP
    p.fillPath(lingkaran(QPointF(kx, ky), 43), gradasi(kx - 30, ky - 30, kx + 30, ky + 30,
                                                       "#c6d3d5", "#f1f6f6"))


def _bawah(p):
    pita = _kotak(37, 370, 772, 479)
    p.fillPath(bulat(pita, 4), QColor(NILA))
    p.fillPath(bulat(_kotak(113, 385, 771, 478), 7), gradasi(0, _y(385), 0, _y(478), "#f7faf9",
                                                            "#e6edec"))
    ceruk = _kotak(45, 378, 101, 454)
    pelat = _lidah(ceruk, 6, 27)
    p.fillPath(pelat, gradasi(0, ceruk.top(), 0, ceruk.bottom(), "#c9d2d2", "#dfe6e5"))
    p.setPen(QPen(QColor(255, 255, 255, 110), 1))
    p.setBrush(Qt.NoBrush)
    p.drawPath(pelat)
    for geser, warna in ((0.9, "#f2f6f6"), (0, "#8e9c9f")):      # timbul, seperti di fotonya
        tulis(p, _x(73) + geser, _y(388.4) + geser, "POWER", 9.5, warna, True, 48)
    tulis(p, _x(73), _y(466), "▂ I   ▟ O", 7.5, "#d9e2e6", False, 48)
    for y1, y2, x2 in ((447.6, 459, 582), (461.8, 471.5, 489)):
        p.fillRect(_kotak(275, y1, x2, y2), QColor("#c4def0"))
    for x1, x2, tengah, nama in ((155.9, 223, 190.6, "CH4"), (291.8, 360.6, 326.5, "CH1"),
                                 (495.9, 564, 530, "CH2"), (631.8, 700.6, 666, "CH3")):
        for x, isi in ((x1, "+"), (x2, "−"), (tengah, nama)):
            tulis(p, _x(x), _y(377.6), isi, 12 if isi in "+−" else 10, "#e9f0f4", True)
        y = _y(424)
        p.setPen(QPen(QColor(NILA), 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        x = _x(tengah)
        p.drawPolygon(QPolygonF([QPointF(x, y - 8), QPointF(x + 9, y + 7), QPointF(x - 9, y + 7)]))
        tulis(p, x, y + 2, "!", 9, NILA, True)
    tulis(p, _x(428.8), _y(377.6), "GND", 10, "#e9f0f4", True)
    tulis(p, _x(326.5), _y(390.6), "MASTER", 8.5, NILA, True, 38)
    tulis(p, _x(530), _y(390.6), "SLAVE", 8.5, NILA, True, 30)
    for x, y, isi in ((190.6, 448, "0 - 15V , 1A"), (326.5, 440.6, "0 - 32V , 3A"),
                      (530, 440.6, "0 - 32V , 3A"), (666, 448.6, "0 - 5V , 1A")):
        tulis(p, _x(x), _y(y), isi, 9, "#2b3442")
    for y, isi, lebar, tanda in ((453.5, "SERIES OUTPUT", 82, ((292, "+"), (360.6, "COM"),
                                                             (564, "−"))),
                                 (467, "PARALLEL OUTPUT", 99, ((292, "+"), (360.6, "−")))):
        tulis(p, _x(440), _y(y), isi, 9, NILA, True, lebar)
        for x, t in tanda:
            tulis(p, _x(x), _y(y), t, 11 if len(t) == 1 else 9, NILA, True)
    p.setPen(QPen(QColor("#2b3442"), 1.3))
    x, y = _x(460), _y(413)
    p.drawPolyline(QPolygonF([QPointF(x - 12, y), QPointF(x, y), QPointF(x, y + 24)]))
    for i, a in enumerate((7, 4.5, 2)):
        p.drawLine(QPointF(x - a, y + 24 + 3.5 * i), QPointF(x + a, y + 24 + 3.5 * i))
    for nama, (x, y) in TITIK.items():
        _terminal(p, x, y, "#c8232b" if nama[1:] == "+" else "#157a63" if nama == "GND"
                  else "#1b1f27")


def _terminal(p, x, y, warna):
    c = QPointF(x, y)
    bayangan(p, lingkaran(c, 17), 1.5, 3, 5, 110)
    p.fillPath(lingkaran(c, 17.4), QColor("#0b0d11"))
    p.fillPath(lingkaran(c, 13), gradasi(x - 9, y - 9, x + 9, y + 9, QColor(warna).lighter(125).name(),
                                         warna))
    p.fillPath(lingkaran(c, 8), QColor("#0b0d11"))
    p.fillPath(lingkaran(c, 3), QColor("#3a4048"))


# --- Tombol --------------------------------------------------------------

def _bulat_satu_sisi(kotak, r, atas):
    """Sudut bulat hanya di atas atau di bawah."""
    jalur = bulat(kotak, r)
    lurus = QPainterPath()
    lurus.addRect(QRectF(kotak.x(), kotak.center().y() if atas else kotak.y(), kotak.width(),
                         kotak.height() / 2))
    return jalur.united(lurus)


def tombol(p, nama, ditekan, menyala=False):
    x, y, lebar, tinggi, isi = TOMBOL[nama]
    if nama == "POWER":
        _power(p, x, y, menyala)
        return
    kotak = QRectF(x - lebar / 2, y - tinggi / 2 + (1.3 if ditekan else 0), lebar, tinggi)
    if nama[:2] == "CH":
        jalur = _bulat_satu_sisi(kotak, 16, True)
    elif nama[:3] == "OUT":
        jalur = _bulat_satu_sisi(kotak, 15, False)
    else:
        jalur = bulat(kotak, 5 if nama[0] == "F" else 7 if nama in ("KIRI", "KANAN")
                      else tinggi / 2)
    if not ditekan:
        bayangan(p, jalur, 0.8, 2.2, 4, 110)
    gelap = nama in ("System", "Advance", "Memory", "Lock")
    if gelap:
        warna = ("#5b6d77", "#36444d")
    elif nama[:3] == "OUT" or nama == "ALL":
        warna = ("#c6ff7a", "#79d32f") if menyala else ("#f2f5f0", "#cdd5cd")
    elif nama in ("KIRI", "KANAN"):
        warna = ("#b9c8d3", "#8fa2b0")
    elif nama[0] == "F":
        warna = ("#d6dee2", "#9fabb1")
    else:
        warna = ("#ffffff", "#e6e9e4")
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), *warna))
    pinggir = "#7fae3e" if menyala and nama[:3] in ("OUT", "ALL") else "#2a3138"
    p.setPen(QPen(QColor(pinggir), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawPath(jalur)
    y = kotak.center().y()
    if nama in ("KIRI", "KANAN"):
        a = -1 if nama == "KIRI" else 1
        p.setPen(QPen(QColor("#eef4f7"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(QPolygonF([QPointF(x - 3 * a, y - 6), QPointF(x + 3 * a, y),
                                  QPointF(x - 3 * a, y + 6)]))
    elif nama == ".":
        p.fillPath(lingkaran(QPointF(x, y), 2.4), QColor("#1f262d"))
    elif nama == "ALL":
        tulis(p, x, y - 6, "All", 10, "#1f262d", True)
        tulis(p, x, y + 5.5, "On / Off", 10, "#1f262d", True, 37)
    elif nama[:3] == "OUT":
        tulis(p, x, y, isi, 8.5, "#1f262d", False, 24)
    else:
        tulis(p, x, y, isi, 10 if gelap or nama[0] == "F" or nama[:2] == "CH" else
              9 if nama == "Enter" else 11.5, "#eef4f7" if gelap else "#1f262d",
              not gelap and nama != "Enter")


def _lidah(kotak, atas, bawah):
    """Kotak yang sudut bawahnya jauh lebih membulat, seperti tombol POWER."""
    jalur = QPainterPath(QPointF(kotak.left() + atas, kotak.top()))
    jalur.lineTo(kotak.right() - atas, kotak.top())
    jalur.quadTo(kotak.topRight(), QPointF(kotak.right(), kotak.top() + atas))
    b = min(bawah, kotak.width() / 2)
    jalur.lineTo(kotak.right(), kotak.bottom() - b)
    jalur.arcTo(QRectF(kotak.right() - 2 * b, kotak.bottom() - 2 * b, 2 * b, 2 * b), 0, -90)
    jalur.lineTo(kotak.left() + b, kotak.bottom())
    jalur.arcTo(QRectF(kotak.left(), kotak.bottom() - 2 * b, 2 * b, 2 * b), -90, -90)
    jalur.lineTo(kotak.left(), kotak.top() + atas)
    jalur.quadTo(kotak.topLeft(), QPointF(kotak.left() + atas, kotak.top()))
    return jalur


def _power(p, x, y, menyala):
    kotak = QRectF(x - 20, y - 25, 40, 50)
    p.fillPath(_lidah(kotak.adjusted(-1.8, -1.8, 1.8, 1.8), 3, 21), QColor("#2f383b"))
    muka = _lidah(kotak.adjusted(0.6, 2.5 if menyala else 0, -0.6, -0.4), 2, 19.5)
    p.fillPath(muka, gradasi(0, kotak.top(), 0, kotak.bottom(), *(
        ("#b9c3c4", "#d3dbdb", "#dfe6e6") if menyala else ("#ffffff", "#dde4e4", "#b9c3c4"))))
    p.setPen(QPen(QColor(255, 255, 255, 150), 1))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(kotak.left() + 4, kotak.top() + (3.6 if menyala else 1.2)),
               QPointF(kotak.right() - 4, kotak.top() + (3.6 if menyala else 1.2)))


def kenop(p, sudut):
    x, y, r = KENOP
    c = QPointF(x, y)
    bayangan(p, lingkaran(c, r), 2, 5, 8, 130)
    p.fillPath(lingkaran(c, r), gradasi(x - r, y - r, x + r, y + r, "#e9f0f3", "#8ba0ab"))
    d = r * 0.84
    p.fillPath(lingkaran(c, d), gradasi(x - d, y - d, x + d, y + d, "#a6b9c4", "#b9cad3"))
    a = math.radians(sudut)
    p.fillPath(lingkaran(QPointF(x + math.sin(a) * d * 0.72, y - math.cos(a) * d * 0.72), 5),
               QColor(80, 100, 112, 110))


# --- Layar ---------------------------------------------------------------

_KIRI, _KANAN, _TENGAH = Qt.AlignLeft, Qt.AlignRight, Qt.AlignCenter


def _isi(p, x, y, lebar, tinggi, isi, ukuran, warna, rata=_KIRI, tebal=False, huruf="Arial"):
    h = QFont(huruf)
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)
    p.setPen(QColor(warna))
    p.drawText(QRectF(x, y, lebar, tinggi), int(rata | Qt.AlignVCenter), isi)


def isi_layar(p, psu):
    p.save()
    p.translate(LAYAR.topLeft())
    p.scale(LAYAR.width() / LCD[0], LAYAR.height() / LCD[1])
    p.setClipRect(QRectF(0, 0, *LCD), Qt.IntersectClip)
    p.fillRect(QRectF(0, 0, *LCD), QColor("#020306"))
    if psu.nyala:
        _atas_lcd(p, psu)
        if psu.menu == "lanjut":
            gl.halaman(p, psu)
        elif psu.lanjut.tampil > 1:
            gl.tampilan(p, psu, _setelan)
        else:
            for n, x, y in ((1, 0, 20), (2, 241, 20), (4, 0, 134), (3, 241, 134)):
                _kuadran(p, psu, n, x, y)
        _fungsi_lcd(p, psu)
        if psu.menu == "memori":
            _memori_lcd(p, psu)
        if psu.pesan:
            kotak = QRectF(110, 118, 260, 32)
            p.fillRect(kotak, QColor("#14306e"))
            p.setPen(QPen(QColor("#8fb6ff"), 1))
            p.drawRect(kotak)
            _isi(p, 110, 118, 260, 32, psu.pesan, 14, "white", _TENGAH)
        gelap = {"High": 0, "Middle": 70, "Low": 130}[psu.lanjut.terang]
        if gelap:
            p.fillRect(QRectF(0, 0, *LCD), QColor(0, 0, 0, gelap))
    p.restore()


def _atas_lcd(p, psu):
    p.fillRect(QRectF(0, 0, 480, 18), gradasi(0, 0, 0, 18, "#2f62ee", "#1238c4"))
    _isi(p, 4, 0, 110, 18, "GW INSTEK", 15, "white", _KIRI, True)
    _isi(p, 180, 0, 60, 18, f"CH{psu.aktif}", 13, WARNA[psu.aktif], _TENGAH, True)
    status = [(psu.rangkai, "#ffe44a"), ("LOCK" if psu.kunci else "", "#ffb347")]
    _isi(p, 250, 0, 90, 18, "  ".join(s for s, _ in status if s), 13,
         next((w for s, w in status if s), "white"), _KANAN, True)
    _isi(p, 352, 0, 40, 18, "OTP", 13, "white", _KIRI, True)
    _isi(p, 402, 0, 40, 18, "USB", 12, "#7f9ae6")
    for i, (nama, kanal) in enumerate(psu.lanjut.berjalan()[:3]):
        _isi(p, 112 + 34 * i, 0, 34, 18, nama, 12, WARNA[kanal[0]] if len(kanal) == 1 else "white",
             _KIRI, True)


def _kuadran(p, psu, n, x, y):
    k = psu.kanal[n]
    warna = "#ff9a2e" if k.load else WARNA[1 if n == 2 and psu.rangkai else n]
    p.setPen(QPen(QColor("#8fa9d8"), 1))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(x + 0.5, y + 0.5, 238, 112))
    jalur = QPainterPath(QPointF(x, y + 36))
    jalur.cubicTo(QPointF(x + 4, y + 30), QPointF(x + 8, y + 32), QPointF(x + 62, y + 32))
    jalur.cubicTo(QPointF(x + 76, y + 30), QPointF(x + 70, y + 8), QPointF(x + 82, y))
    p.drawPath(jalur)
    p.setPen(QPen(QColor(warna), 1.6))
    p.drawEllipse(QPointF(x + 17, y + 16), 10, 10)
    _isi(p, x + 7, y + 6, 20, 20, str(n), 15, warna, _TENGAH)
    if k.trip:
        keadaan, w = k.trip, "#ff4438"
    elif k.load:
        keadaan, w = k.jenis, "#ff9a2e"
    elif k.keluar:
        keadaan, w = ("CC", "#ff4438") if k.cc else ("CV", "#52e052")
    else:
        keadaan, w = "OFF", "#7c8794"
    _isi(p, x + 30, y + 5, 42, 24, keadaan, 18 if len(keadaan) < 3 else 15, w, _TENGAH, False,
         "Consolas")
    redup = warna if k.keluar else QColor(warna).darker(210).name()
    ada = not k.load or k.volt >= 1.0
    volt = f"{k.volt:07.4f}" if ada else "--.----"
    _isi(p, x + 74, y + 2, 142, 38, volt, 33, redup, _KANAN)
    _isi(p, x + 217, y + 16, 18, 20, "V", 13, redup)
    _isi(p, x + 6, y + 38, 92, 28, f"{k.volt * k.arus:06.2f}", 25, redup, _KANAN)
    _isi(p, x + 99, y + 46, 18, 18, "W", 12, redup)
    _isi(p, x + 120, y + 38, 96, 28, f"{k.arus:.4f}", 25, redup, _KANAN)
    _isi(p, x + 217, y + 46, 18, 18, "A", 12, redup)
    p.setPen(QPen(QColor("#8fa0ae"), 1))
    p.drawLine(QPointF(x + 16, y + 70), QPointF(x + 222, y + 70))
    aktif = psu.medan if n == psu.aktif else ""
    if k.load:
        medan = {"CC": ("li", "Iset"), "CV": ("lv", "Vset"), "CR": ("lr", "Rset")}[k.jenis]
        _baris(p, psu, k, *medan, x + 16, y + 74, 100, aktif)
        _isi(p, x + 16, y + 92, 100, 18, f"OPP  {OPP:05.2f}", 14, "#e8edf2", huruf="Consolas")
        kotak = QRectF(x + 104, y + 84, 42, 17)
        p.setPen(QPen(QColor("#ffb347"), 1.4))
        p.drawRoundedRect(kotak, 3, 3)
        _isi(p, kotak.x(), kotak.y(), 42, 17, "LOAD", 12, "#8dff5a", _TENGAH, True)
    else:
        _baris(p, psu, k, "v", "Vset", x + 16, y + 74, 100, aktif)
        _baris(p, psu, k, "i", "Iset", x + 16, y + 92, 100, aktif)
    _baris(p, psu, k, "ovp", "OVP", x + 154, y + 74, 76, aktif)
    _baris(p, psu, k, "ocp", "OCP", x + 154, y + 92, 76, aktif)


def _setelan(p, psu, k, x, y, jarak):
    """Vset, Iset, OVP, dan OCP untuk tampilan satu kanal."""
    aktif = psu.medan
    pasangan = (("v", "Vset"), ("i", "Iset")) if not k.load else ((
        {"CC": "li", "CV": "lv", "CR": "lr"}[k.jenis],
        {"CC": "Iset", "CV": "Vset", "CR": "Rset"}[k.jenis]),)
    for i, (medan, nama) in enumerate(pasangan):
        _baris(p, psu, k, medan, nama, x, y + 20 * i, 100, aktif)
    for i, (medan, nama) in enumerate((("ovp", "OVP"), ("ocp", "OCP"))):
        _baris(p, psu, k, medan, nama, x + jarak + 6, y + 20 * i, 76, aktif)


def _tulis_nilai(k, medan):
    desimal = MEDAN[medan][0]
    depan = {"v": 2, "lv": 2, "ovp": 2, "lr": 4}.get(medan, 1)
    lebar = depan + (desimal + 1 if desimal else 0)
    return f"{getattr(k, medan):0{lebar}.{desimal}f}"


def _baris(p, psu, k, medan, nama, x, y, lebar, aktif):
    """Satu setelan. Yang sedang diubah berwarna merah, angkanya bergaris bawah."""
    diubah = aktif == medan
    warna = "#e8edf2"
    if medan in ("ovp", "ocp"):
        nyala = k.ovp_nyala if medan == "ovp" else k.ocp_nyala
        warna = "#ff4438" if k.trip == medan.upper() else "#f4f7fa" if nyala else "#2f416e"
    if diubah:
        warna = "#ff4438"
    nilai = psu.ketik + "_" if diubah and psu.ketik else _tulis_nilai(k, medan)
    isi = f"{nama} {nilai}"
    _isi(p, x, y, lebar, 18, isi, 14, warna, huruf="Consolas")
    if diubah and not psu.ketik:
        # Garis bawah di angka yang ditunjuk kursor.
        desimal, kursor = MEDAN[medan][0], psu.kursor
        letak = len(isi) - 1 - kursor - (1 if desimal and kursor >= desimal else 0)
        h = QFont("Consolas")
        h.setPixelSize(14)
        p.setFont(h)
        satu = p.fontMetrics().horizontalAdvance("0")
        p.fillRect(QRectF(x + letak * satu, y + 15.5, satu, 1.8), QColor("#ff4438"))


def _fungsi_lcd(p, psu):
    for i, isi in enumerate(psu.label_fungsi()):
        kotak = QRectF(1 + 80 * i, 249, 78, 24)
        p.fillPath(bulat(kotak, 5), gradasi(0, 249, 0, 273, "#3c63d8", "#1f3a9e") if isi
                   else QColor("#0c1530"))
        p.setPen(QPen(QColor("#c9d6ff" if isi else "#26325c"), 1.1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(bulat(kotak, 5))
        warna = "#8dff5a" if isi in ("Load Mode", "PWR Mode") else "white"
        _isi(p, kotak.x(), kotak.y(), 78, 24, isi, 13, warna, _TENGAH, True)


def _memori_lcd(p, psu):
    kotak = QRectF(90, 40, 300, 190)
    p.fillRect(kotak, QColor("#0a1430"))
    p.setPen(QPen(QColor("#8fb6ff"), 1.2))
    p.drawRect(kotak)
    _isi(p, 100, 44, 280, 20, "Memory *.set", 14, "#9fc0ff", _KIRI, True)
    for n in range(10):
        x, y = 104 + 142 * (n // 5), 70 + 30 * (n % 5)
        pilih = n == psu.nomor_memori
        if pilih:
            p.fillRect(QRectF(x - 4, y, 138, 26), QColor("#2f62ee"))
        isi = psu.memori.get(str(n))
        ada = f"{isi[1][0]:.2f} V {isi[1][1]:.2f} A" if isi else "kosong"
        _isi(p, x, y, 130, 26, f"{n}  {ada}", 13, "white" if isi or pilih else "#6d7da6")


# --- Benda dan kabel -----------------------------------------------------

def benda(p, b, sinar=0.0):
    """Kotak berisi benda yang diberi daya. sinar: kedip saat rusak, 0 sampai 1."""
    jalur = bulat(BENDA, 12)
    bayangan(p, jalur, 4, 8, 13, 110)
    p.fillPath(jalur, gradasi(0, BENDA.top(), 0, BENDA.bottom(), "#4c6b78", "#2c434e"))
    tekstur(p, jalur, 0.5)
    for warna, (x, y) in KAKI.items():
        _terminal(p, x, y, "#c8232b" if warna == "merah" else "#1b1f27")
    asli = getattr(b, "asli", b)             # benda di dalam psu_kasus.Rusak
    c = QPointF(BENDA.center().x(), BENDA.y() + 62)
    # Dicari dari kelasnya, bukan dari namanya, karena teks di dalam kode bisa diterjemahkan.
    {psu.Resistor: _g_resistor, psu.Led: _g_led, psu.Lampu: _g_lampu, psu.Papan5V: _g_papan,
     psu.Korslet: _g_korslet, psu.Aki: _g_aki, psu.AkiLemah: _g_aki}.get(type(asli), _g_rakit)(
         p, c, asli)
    teks(p, c.x(), BENDA.bottom() - 15, b.nama + (" (rusak)" if b.rusak else ""), 13,
         "#ffb3a8" if b.rusak else "white", tebal=True)
    if sinar:
        cahaya = QRadialGradient(c, 110)
        cahaya.setColorAt(0, QColor(255, 220, 120, round(230 * sinar)))
        cahaya.setColorAt(1, QColor(255, 120, 40, 0))
        p.fillRect(QRectF(c.x() - 110, c.y() - 110, 220, 220), cahaya)


def _kawat(p, c, a):
    p.setPen(QPen(QColor("#cfd6da"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for tanda, (x, y) in ((-1, KAKI["merah"]), (1, KAKI["hitam"])):
        p.drawPolyline(QPolygonF([QPointF(x, y + 16), QPointF(x, c.y()), QPointF(c.x() + tanda * a,
                                                                               c.y())]))


def _g_rakit(p, c, b):
    """Papan rakit di meja lab."""
    _kawat(p, c, 52)
    papan = QRectF(c.x() - 56, c.y() - 26, 112, 52)
    p.fillPath(bulat(papan, 6), gradasi(0, papan.top(), 0, papan.bottom(), "#fbfaf6", "#d6d2c5"))
    for y, warna in ((papan.top() + 8, "#c8281e"), (papan.bottom() - 8, "#2458b0")):
        p.setPen(QPen(QColor(warna), 1.6))
        p.drawLine(QPointF(papan.left() + 8, y), QPointF(papan.right() - 8, y))
    for baris in range(3):
        for k in range(9):
            p.fillPath(lingkaran(QPointF(papan.left() + 12 + 11 * k, c.y() - 9 + 9 * baris), 1.9),
                       QColor("#2c2a25"))


def _g_resistor(p, c, b):
    _kawat(p, c, 34)
    kotak = QRectF(c.x() - 36, c.y() - 13, 72, 26)
    panas = min(abs(b.volt * b.arus) / b.watt, 1.0)
    p.fillPath(bulat(kotak, 4), gradasi(0, kotak.top(), 0, kotak.bottom(), "#f3efe2", "#c9c2ac"))
    p.fillPath(bulat(kotak, 4), QColor(255, 80, 20, round(150 * panas)))
    teks(p, c.x(), c.y(), f"{b.ohm:g} Ω  {b.watt:g} W", 12, "#1f262d", tebal=True)


def _bola(p, c, r, warna, terang):
    if terang > 0.02:
        cahaya = QRadialGradient(c, r * 4)
        w = QColor(warna)
        w.setAlpha(round(210 * min(terang, 1.0)))
        cahaya.setColorAt(0, w)
        w.setAlpha(0)
        cahaya.setColorAt(1, w)
        p.fillRect(QRectF(c.x() - 4 * r, c.y() - 4 * r, 8 * r, 8 * r), cahaya)


def _g_led(p, c, b):
    _kawat(p, c, 14)
    if b.ohm:
        kotak = QRectF(KAKI["merah"][0] + 12, c.y() - 7, 38, 14)
        p.fillPath(bulat(kotak, 5), gradasi(0, kotak.top(), 0, kotak.bottom(), "#f2dfb6", "#a98a4e"))
        teks(p, kotak.center().x(), c.y() + 16, f"{b.ohm:g} Ω", 11, "#dfe8ec")
    _bola(p, c, 15, "#ff4a30", b.terang)
    p.fillPath(lingkaran(c, 14), gradasi(c.x() - 9, c.y() - 9, c.x() + 9, c.y() + 9,
                                         "#3a3a3a" if b.rusak else "#ff9a85",
                                         "#161616" if b.rusak else
                                         QColor("#7a1712").lighter(100 + round(130 * b.terang)).name()))


def _g_lampu(p, c, b):
    _kawat(p, c, 20)
    _bola(p, c, 24, "#ffdf7a", b.terang)
    p.fillPath(lingkaran(c, 23), QColor(255, 246, 214, 90 + round(150 * min(b.terang, 1.0))))
    p.setPen(QPen(QColor("#5b5f63" if b.rusak else "#ffb52e"), 2.2))
    p.drawPolyline(QPolygonF([QPointF(c.x() + x, c.y() + y) for x, y in (
        (-20, 0), (-9, 0), (-6, -8), (0, 8), (6, -8), (9, 0), (20, 0))][: 4 if b.rusak else 7]))
    p.setPen(QPen(QColor("#dfe8ec"), 1.6))
    p.drawEllipse(c, 23, 23)


def _g_papan(p, c, b):
    _kawat(p, c, 50)
    kotak = QRectF(c.x() - 52, c.y() - 24, 104, 48)
    p.fillPath(bulat(kotak, 5), gradasi(0, kotak.top(), 0, kotak.bottom(), "#1d7a8c", "#0f4f5d"))
    p.fillPath(bulat(QRectF(c.x() - 22, c.y() - 14, 44, 28), 3), QColor("#15181c"))
    teks(p, c.x(), c.y(), "MCU", 11, "#cfd6da", tebal=True)
    _bola(p, QPointF(c.x() + 38, c.y() - 12), 4, "#6bff5a", b.terang)
    p.fillPath(lingkaran(QPointF(c.x() + 38, c.y() - 12), 4), QColor("#7dff6a" if b.terang
                                                                    else "#1f3d22"))


def _g_korslet(p, c, b):
    p.setPen(QPen(QColor("#d98a1c"), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    (x1, y1), (x2, y2) = KAKI["merah"], KAKI["hitam"]
    jalur = QPainterPath(QPointF(x1, y1 + 16))
    jalur.cubicTo(QPointF(x1, c.y() + 14), QPointF(x2, c.y() + 14), QPointF(x2, y2 + 16))
    p.drawPath(jalur)


def _g_aki(p, c, b):
    _kawat(p, c, 46)
    kotak = QRectF(c.x() - 48, c.y() - 22, 96, 46)
    p.fillPath(bulat(kotak, 5), gradasi(0, kotak.top(), 0, kotak.bottom(), "#4a5159", "#20252b"))
    p.fillRect(QRectF(kotak.x(), c.y() - 8, 96, 18), QColor("#d9731c" if b.dalam > 1 else "#2f9e55"))
    teks(p, c.x(), c.y() + 1, f"+  {b.emf:g} V  −".replace(".", ","), 13, "white", tebal=True)


def kabel(p, warna, pose):
    """Dari terminal catu daya turun ke kaki benda. pose: ujung yang bisa diseret."""
    (x1, y1), (x2, y2) = pose, KAKI[warna]
    jalur = QPainterPath(QPointF(x1, y1))
    jalur.cubicTo(QPointF(x1, y1 + 80), QPointF(x2, y2 - 90), QPointF(x2, y2))
    isi = "#d3262e" if warna == "merah" else "#1b1f27"
    garis = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.strokePath(jalur.translated(3, 6), QPen(QColor(0, 0, 0, 50), 7, *garis))
    p.strokePath(jalur, QPen(QColor(isi), 7, *garis))
    p.strokePath(jalur.translated(-1.2, -1), QPen(QColor(255, 255, 255, 80), 1.6, *garis))
    for x, y in ((x1, y1), (x2, y2)):
        c = QPointF(x, y)
        bayangan(p, lingkaran(c, 12), 1.5, 3, 5, 120)
        p.fillPath(lingkaran(c, 12), gradasi(x - 9, y - 9, x + 9, y + 9, "#ff7a72" if
                                             warna == "merah" else "#59616b", isi))
        p.fillPath(lingkaran(c, 4), QColor("#cfd6da"))


def letak_bagian(nama):
    """Kotak yang mengelilingi sebuah bagian, untuk penunjuk."""
    if nama == "layar":
        return LAYAR
    if nama == "kenop":
        x, y, r = KENOP
        return QRectF(x - r - 6, y - r - 6, 2 * r + 12, 2 * r + 12)
    if nama in TITIK:
        x, y = TITIK[nama]
        return QRectF(x - 20, y - 20, 40, 40)
    if nama == "panah":
        a, b = letak_bagian("KIRI"), letak_bagian("KANAN")
        return a.united(b)
    if nama == "angka":
        return letak_bagian("7").united(letak_bagian("Enter"))
    if nama == "fungsi":
        return letak_bagian("F1").united(letak_bagian("F6"))
    x, y, lebar, tinggi, _ = TOMBOL[nama]
    return QRectF(x - lebar / 2 - 3, y - tinggi / 2 - 3, lebar + 6, tinggi + 6)


def penunjuk(p, nama):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#ffb300"), 4))
    p.drawPath(bulat(letak_bagian(nama).adjusted(-3, -3, 3, 3), 9))
