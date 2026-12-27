"""Menggambar SFG-2110, kabel BNC, kotak uji, sinyal luar, dan beban 50 ohm.

Letak dan warna panelnya diukur dari foto depan alatnya (731 x 348 piksel). Fungsi _x dan _y
mengubah titik di foto itu menjadi titik di meja.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap,
                         QPolygonF)

import gambar
import satuan
import tema
from kuas import bayangan, bulat, gradasi, lingkaran, teks, tekstur


def _x(x):
    return x - 34


def _y(y):
    return 462 + (y - 44) * 0.895


def _kotak(x1, y1, x2, y2):
    return QRectF(_x(x1), _y(y1), x2 - x1, _y(y2) - _y(y1))


PANEL = _kotak(64, 44, 658, 282)
JENDELA = _kotak(74, 54, 360, 174)       # jendela hitam
LAYAR = _kotak(96, 92, 350, 160)         # bagian yang berisi angka
RUANG = QRectF(0, 446, 654, 244)         # seluruh alat beserta gagangnya

# Tombol: nama -> (x, y, tulisan, tulisan biru di atasnya).
_KOLOM, _BARIS = (389, 424, 459.7, 494.7, 534), (80, 110, 140)
TOMBOL = {nama: (_x(_KOLOM[k]), _y(_BARIS[b]), isi, biru) for nama, k, b, isi, biru in (
    ("SHIFT", 0, 0, "SHIFT", ""), ("7", 1, 0, "7", "DUTY"), ("8", 2, 0, "8", "-20dB"),
    ("9", 3, 0, "9", "TTL"), ("MHz", 4, 0, "MHz", "panah"), (".", 0, 1, "•", "AM"),
    ("4", 1, 1, "4", "FM"), ("5", 2, 1, "5", "SWEEP"), ("6", 3, 1, "6", "STORE"),
    ("kHz", 4, 1, "kHz", ""), ("0", 0, 2, "0", "EXT MOD"), ("1", 1, 2, "1", "COUNTER"),
    ("2", 2, 2, "2", "DEFAULT"), ("3", 3, 2, "3", "RECALL"), ("Hz", 4, 2, "Hz/%", ""))}
TOMBOL["KIRI"] = (_x(580), _y(140), "", "")
TOMBOL["KANAN"] = (_x(617), _y(140), "", "")
WAVE = (_x(327), _y(73))
POWER = (_x(106.7), _y(243))
# Kenop: nama -> (x, y, jari-jari).
KENOP = {"edit": (_x(598.5), _y(92.5), 30), "cmos": (_x(276), _y(215), 15),
         "offset": (_x(333), _y(215), 15), "ampl": (_x(390), _y(215), 15),
         "span": (_x(162.7), _y(215), 15), "waktu": (_x(220), _y(215), 15)}
COUNTER = (_x(461), _y(225))
KELUAR = {0: (_x(597), _y(225)), 1: (_x(529), _y(225))}

KOTAK = QRectF(674, 462, 238, 106)
MASUK_KOTAK, KELUAR_KOTAK = (704, 532), (882, 532)
KELUAR_LUAR = (KOTAK.x() + 30, KOTAK.y() + 34)
BEBAN = QRectF(674, 582, 238, 58)
SIMPAN = ((720, 668), (780, 668))
WARNA_LED, REDUP_LED = "#72e508", "#43b01c"
NILA, BIRU, JINGGA = "#3b4a66", "#24409c", "#ff8f2b"


def _lampu(x):
    """Letak lampu keterangan: jaraknya dari gambar di manual, dicocokkan ke foto."""
    return _x(231 + (x - 401) * 0.747)


_LAMPU_ATAS = tuple((n, _lampu(x)) for n, x in (
    ("OVER", 236), ("GATE", 269), ("TTL", 302), ("DUTY", 335), ("-20dB", 370), ("sinus", 434),
    ("kotak", 467), ("segitiga", 500), ("SHIFT", 534)))
_LAMPU_BAWAH = tuple((n, _lampu(x)) for n, x in (
    ("EXT", 236), ("COUNT", 269), ("AM", 302), ("FM", 335), ("SWEEP", 368), ("M", 401), ("k", 434),
    ("m", 467), ("Hz", 500), ("%", 534)))
_SEGMEN = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
           "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g", " ": "",
           "S": "afgcd", "F": "aefg", "G": "acdef", "d": "bcdeg", "u": "cde", "t": "defg",
           "y": "bcdfg", "E": "adefg", "r": "eg", "q": "abcfg", "o": "cdeg", "n": "ceg",
           "c": "deg", "A": "abcefg", "L": "def"}


# Lebar tulisan di foto, dalam piksel. Hurufnya dirapatkan supaya selebar aslinya.
_LEBAR = {"DUTY": 18.5, "-20dB": 18, "TTL": 12, "AM": 10, "FM": 9.5, "SWEEP": 24.5, "STORE": 23,
          "EXT MOD": 26, "COUNTER": 26.5, "DEFAULT": 24.5, "RECALL": 25.5, "SHIFT": 17, "MHz": 16,
          "kHz": 14, "Hz/%": 19, "WAVE": 21, "GW INSTEK": 57, "SFG-2110": 46,
          "Synthesized Function Generator": 108, "SWEEP SPAN": 44.5, "SWEEP TIME": 42,
          "TTL/CMOS": 37, "OFFSET": 29, "AMPL": 20, "POWER": 39, "AM %": 20, "FM Dev": 23,
          "LOG": 16, "LIN": 11.5, "CMOS ADJ": 38, "ADJ": 14, "CAL": 14, "SLOW": 16, "FAST": 13.5,
          "MIN": 10, "MAX": 12.5, "5V": 7, "15V": 9.5, "OUTPUT": 30, "INPUT": 22, "50Ω": 15,
          "30 Vrms": 25}


def _tulis(p, x, y, isi, ukuran, warna, tebal=False, lebar=None):
    """Tulisan di tengah titik (x, y), selebar di foto."""
    huruf = QFont("Arial")
    huruf.setPixelSize(ukuran * 4)           # digambar besar lalu diperkecil supaya ukurannya pas
    huruf.setBold(tebal)
    jalur = QPainterPath()
    jalur.addText(0, 0, huruf, isi)
    kotak, tinggi = jalur.boundingRect(), QFontMetricsF(huruf).capHeight()
    sasaran = lebar or _LEBAR.get(isi)
    kali = sasaran / kotak.width() if sasaran else 0.25
    p.save()
    p.translate(x, y)
    p.scale(kali, 0.25)
    p.translate(-kotak.center().x(), tinggi / 2)
    if not tebal:                            # setebal tulisan di foto
        p.strokePath(jalur, QPen(QColor(warna), 1.5))
    p.fillPath(jalur, QColor(warna))
    p.restore()


def ikon(ukuran):
    """Ikon aplikasi: jendela hitam, angka hijau, dan gelombang."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(bulat(QRectF(3, 3, 58, 58), 12), gradasi(3, 3, 61, 61, "#fdfafb", "#d3d4d6"))
    p.fillPath(bulat(QRectF(9, 10, 46, 23), 4), QColor("#000000"))
    for i, huruf in enumerate("100"):
        _angka(p, 14 + 13 * i, 14, 8, 15, huruf, WARNA_LED, i == 1)
    p.setPen(QPen(QColor("#0b37ac"), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in ((10, 52), (18, 52), (18, 40), (28, 40),
                                                        (28, 52), (38, 52), (38, 40))]))
    p.fillPath(lingkaran(QPointF(50, 46), 7), gradasi(45, 41, 55, 51, "#eef1f6", "#8f9aac"))
    p.end()
    return peta


# --- Badan ---------------------------------------------------------------

def _bidang(p, titik, warna, cermin):
    """Bidang bersudut dari titik di foto. cermin: digambar di sisi kanan."""
    # Garis tepi yang tebal membuat sudutnya membulat.
    p.setPen(QPen(warna if isinstance(warna, QColor) else QColor("#a9b6c5"), 5, Qt.SolidLine,
                  Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(warna)
    p.drawPolygon(QPolygonF([QPointF(_x(722 - x if cermin else x), _y(y)) for x, y in titik]))


def _gagang(p):
    """Pelindung sudut dan gagang di kedua sisi."""
    p.save()
    p.setClipRect(RUANG)
    for cermin in (False, True):
        for titik in (((42, 34), (54, 24), (128, 24), (142, 46), (60, 46), (60, 112), (42, 96)),
                      ((42, 256), (52, 246), (130, 270), (126, 303), (60, 303), (42, 288))):
            _bidang(p, titik, QColor("#27364c"), cermin)
        _bidang(p, ((40, 200), (64, 200), (64, 236), (50, 262), (38, 262)), QColor("#3c4a58"),
                cermin)
        for titik in (((51, 38), (62, 28.5), (136, 28.5), (152, 46), (66, 46), (66, 104), (51, 92)),
                      ((51, 250), (64, 232), (64, 276), (128, 276), (127, 294), (66, 294),
                       (51, 284))):
            _bidang(p, titik, gradasi(0, _y(28), 0, _y(294), "#c3cddb", "#8c9ba8"), cermin)
        a, b = (_x(722 - 34), _x(658)) if cermin else (_x(34), _x(64))
        p.fillRect(QRectF(min(a, b), _y(118), abs(b - a), _y(203) - _y(118)),
                   gradasi(0, _y(118), 0, _y(203), "#c9d4e0", "#a3b1be", "#5c6b78"))
    for x in (128, 566):
        kaki = _kotak(x, 278, x + 28, 302)
        p.fillPath(bulat(kaki, 5), gradasi(kaki.left(), 0, kaki.right(), 0, "#d8d6dc", "#f7f4f8",
                                           "#aeadb6"))
    p.restore()


def bodi(p):
    _gagang(p)
    jalur = bulat(PANEL, 7)
    bayangan(p, jalur, 3, 5, 9, 90)
    p.fillPath(jalur, gradasi(0, PANEL.top(), 0, PANEL.bottom(), "#fffafc", "#f3ebee", "#d9d3d9"))
    p.setPen(QPen(QColor("#b9b6c2"), 1.2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(jalur)
    bawah = _kotak(73, 176, 649, 271)
    p.fillPath(bulat(bawah, 3), gradasi(0, bawah.top(), 0, bawah.bottom(), "#fbfaf4", "#fdfdf7"))
    tekstur(p, bulat(bawah, 3), 0.25)
    p.setPen(QPen(QColor("#bdbbb8"), 1))
    p.drawPath(bulat(bawah, 3))
    kanan = _kotak(365, 53, 649, 168)
    p.fillPath(bulat(kanan, 4), gradasi(0, kanan.top(), 0, kanan.bottom(), "#fdf6f8", "#f4ecf0"))
    p.setPen(QPen(QColor("#dcd3da"), 1.4))
    p.drawPath(bulat(kanan, 4))
    p.fillPath(bulat(JENDELA, 2), QColor("#000000"))
    p.setPen(QPen(QColor("#2f3648"), 1.6))
    p.drawPath(bulat(JENDELA, 2))
    _tulis(p, _x(110), _y(67.5), "GW INSTEK", 10, "white", tebal=True)
    _tulis(p, _x(168.5), _y(67.5), "SFG-2110", 8, "white", tebal=True)
    _tulis(p, _x(248), _y(67.5), "Synthesized Function Generator", 9, "white")
    _tulis(p, _x(100), _y(168), "SIMULATOR", 7, "#565e68", lebar=36)
    _tulisan_bawah(p)
    for x, y in (COUNTER, *KELUAR.values()):
        _bnc(p, x, y)


def _tulisan_bawah(p):
    for x, judul, kiri, kanan, tarik, tekan, warna in (
            (162.7, "SWEEP SPAN", "0", "MAX", "AM %", "FM Dev", NILA),
            (220, "SWEEP TIME", "SLOW", "FAST", "LOG", "LIN", NILA),
            (276, "TTL/CMOS", "5V", "15V", "CMOS ADJ", "TTL", JINGGA),
            (333, "OFFSET", "−", "+", "ADJ", "CAL", JINGGA),
            (390, "AMPL", "MIN", "MAX", "-20dB", "ADJ", NILA)):
        _tulis(p, _x(x), _y(190), judul, 9, NILA)
        for a, isi in ((-1, kiri), (1, kanan)):
            p.fillPath(lingkaran(QPointF(_x(x) + 10 * a, _y(232.5)), 1.4), QColor(warna))
            _tulis(p, _x(x) + (15 if isi in "0−+" else 17.5) * a, _y(237.5), isi,
                   12 if isi in "−+" else 7, warna, tebal=isi in "−+")
        _tulis(p, _x(x) + (4 if tarik == "AM %" else 0), _y(248), tarik, 9, JINGGA)
        _tulis(p, _x(x) + (4 if tekan == "FM Dev" else 0), _y(259), tekan, 9, NILA)
    _lambang_kenop(p, _x(143), _y(248), JINGGA, 3)
    _lambang_kenop(p, _x(143), _y(259), NILA, 0)
    _tulis(p, POWER[0], _y(200.7), "POWER", 11, NILA, tebal=True)
    p.setPen(QPen(QColor(NILA), 1.3))
    p.setBrush(Qt.NoBrush)
    y = _y(214.5)
    p.drawLine(QPointF(_x(90), y + 3), QPointF(_x(97.5), y + 3))
    p.drawLine(QPointF(_x(101), y - 3), QPointF(_x(101), y + 3))
    p.drawLine(QPointF(_x(110), y + 3), QPointF(_x(116.5), y + 3))
    p.fillRect(QRectF(_x(92), y + 1, 4, 2), QColor(NILA))
    p.fillRect(QRectF(_x(111.5), y - 3, 4, 6), QColor(NILA))
    p.drawEllipse(QPointF(_x(123), y), 3, 3)
    for x, atas, bawah in ((461, "COUNTER", "INPUT"), (529, "TTL/CMOS", "OUTPUT"),
                           (597, "OUTPUT", "50Ω")):
        _tulis(p, _x(x), _y(187.5), atas, 9, NILA,
               lebar=37 if atas == "COUNTER" else None)
        _tulis(p, _x(x), _y(197.5), bawah, 9, NILA)
    x, y = _x(488), _y(224)
    p.setPen(QPen(QColor(NILA), 1.3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolygon(QPolygonF([QPointF(x, y - 7), QPointF(x + 7.5, y + 5.5), QPointF(x - 7.5, y + 5.5)]))
    _tulis(p, x, y + 1.5, "!", 9, NILA, tebal=True)
    for i, isi in enumerate(("AC", "30 Vrms", "MAX")):
        _tulis(p, x, _y(236 + 7.3 * i), isi, 7, NILA)


def _lambang_kenop(p, x, y, warna, jarak):
    """Lambang kenop dari samping: menjauh dari panel berarti ditarik."""
    p.setPen(QPen(QColor(warna), 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawLine(QPointF(x - 6, y - 3), QPointF(x - 6, y + 3))
    x += jarak - 3
    if jarak:
        p.drawLine(QPointF(x - 5, y), QPointF(x - 1, y))
    jalur = QPainterPath(QPointF(x, y - 3))
    jalur.lineTo(x + 5, y - 3)
    jalur.cubicTo(QPointF(x + 9, y - 3), QPointF(x + 9, y + 3), QPointF(x + 5, y + 3))
    jalur.lineTo(x, y + 3)
    jalur.closeSubpath()
    p.drawPath(jalur)


def _bnc(p, x, y):
    """Colokan BNC dengan lambang ground di bawahnya."""
    p.setPen(QPen(QColor(NILA), 1.4))
    p.drawLine(QPointF(x, y + 12), QPointF(x, y + 27))
    for i, lebar in enumerate((6, 4, 2)):
        p.drawLine(QPointF(x - lebar, y + 27 + 3 * i), QPointF(x + lebar, y + 27 + 3 * i))
    jalur = lingkaran(QPointF(x, y), 13.5)
    bayangan(p, jalur, 2, 4, 6, 90)
    p.fillPath(jalur, gradasi(x - 10, y - 10, x + 10, y + 10, "#f4f3f4", "#8b8a92", "#d5d3d6"))
    p.fillPath(lingkaran(QPointF(x, y), 10.8), gradasi(x - 8, y - 8, x + 8, y + 8, "#26252b",
                                                       "#5d5b63"))
    p.fillPath(lingkaran(QPointF(x, y), 6), gradasi(x - 4, y - 4, x + 4, y + 4, "#a5a3aa",
                                                    "#6d6b73"))
    p.fillPath(lingkaran(QPointF(x, y), 2.6), QColor("#2a1d0c"))
    p.fillPath(lingkaran(QPointF(x, y), 1.4), QColor("#d79a3c"))


def _colokan(p, x, y):
    """Colokan di kotak uji."""
    for r, warna in ((17, ("#dfe3e5", "#8b9398")), (12, ("#aab1b5", "#5d666c")),
                     (8, ("#f0ead8", "#c9c0a4"))):
        p.fillPath(lingkaran(QPointF(x, y), r), gradasi(x - r, y - r, x + r, y + r, *warna))
    p.fillPath(lingkaran(QPointF(x, y), 2.6), QColor("#8a6a1e"))


# --- Tombol dan kenop ----------------------------------------------------

def _jalur_kursor(kotak, kiri):
    """Tombol kursor: satu sisi datar, sisi luarnya meruncing."""
    a, b = (kotak.right(), kotak.left()) if kiri else (kotak.left(), kotak.right())
    atas, bawah, t = kotak.top(), kotak.bottom(), kotak.center().y()
    d = (b - a) * 0.6
    jalur = QPainterPath(QPointF(a, atas))
    jalur.cubicTo(QPointF(a + d, atas), QPointF(b, t - 5), QPointF(b, t))
    jalur.cubicTo(QPointF(b, t + 5), QPointF(a + d, bawah), QPointF(a, bawah))
    jalur.closeSubpath()
    return jalur


def tombol(p, nama, ditekan, menyala=False):
    x, y, isi, biru = TOMBOL[nama]
    abu, kursor = nama in ("MHz", "kHz", "Hz"), nama in ("KIRI", "KANAN")
    lebar, tinggi = (29, 16) if abu else (26, 15) if kursor else (24, 16)
    kotak = QRectF(x - lebar / 2, y - tinggi / 2 + (1.2 if ditekan else 0), lebar, tinggi)
    jalur = _jalur_kursor(kotak, nama == "KIRI") if kursor else bulat(kotak, 4.5)
    if not ditekan:
        bayangan(p, jalur, 0.8, 1.8, 3, 70)
    warna = (("#3d6be0", "#0b37ac") if nama == "SHIFT" else ("#a3aebc", "#7d8a9b") if abu
             else ("#ffffff", "#f4f3f6"))
    if menyala:
        warna = ("#7fb0ff", "#3f74d8")
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), *warna))
    p.setPen(QPen(QColor("#1d3f9e" if nama == "SHIFT" else "#4a5468"), 1.3))
    p.setBrush(Qt.NoBrush)
    p.drawPath(jalur)
    tengah = kotak.center().y()
    if nama == ".":
        p.fillPath(lingkaran(QPointF(x, tengah), 1.8), QColor("#222b3c"))
    elif isi:
        _tulis(p, x, tengah, isi, 9 if len(isi) > 1 else 11,
               "white" if nama == "SHIFT" else "#222b3c", tebal=nama != "SHIFT")
    if biru == "panah":
        p.setPen(QPen(QColor(BIRU), 1.5))
        p.drawLine(QPointF(x - 5, y - 13.5), QPointF(x + 6, y - 13.5))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(BIRU))
        p.drawPolygon(QPolygonF([QPointF(x - 7, y - 13.5), QPointF(x - 1.5, y - 16),
                                 QPointF(x - 1.5, y - 11)]))
    elif biru:
        _tulis(p, x, y - 13.8, biru, 8, BIRU)


def wave(p, ditekan):
    x, y = WAVE
    luar, jalur = QPainterPath(), QPainterPath()
    luar.addEllipse(QPointF(x, y + 0.8), 17.5, 10.8)
    p.fillPath(luar, gradasi(0, y - 11, 0, y + 12, "#12161e", "#1d232d", "#8b95a5"))
    jalur.addEllipse(QPointF(x, y + (1 if ditekan else 0)), 15.5, 9)
    p.fillPath(jalur, gradasi(0, y - 9, 0, y + 9, "#8a95a6", "#a3adbb", "#76818f"))
    _tulis(p, x, y + (1 if ditekan else 0), "WAVE", 9, "#39424f", tebal=True)


def power(p, nyala):
    x, y = POWER
    p.fillPath(lingkaran(QPointF(x, y), 18), gradasi(x - 12, y - 12, x + 12, y + 12, "#c9c5cf",
                                                     "#f7f4f8"))
    p.fillPath(lingkaran(QPointF(x, y + 0.8), 14), gradasi(0, y - 14, 0, y + 15, "#c9bfc6",
                                                           "#7a625f", "#4a2f2c"))
    r = 13.2 if nyala else 14.2                     # menonjol saat mati
    p.fillPath(lingkaran(QPointF(x, y), r), gradasi(x - r, y - r, x + r, y + r, "#ffffff",
                                                    "#e4dee8" if nyala else "#cfc9d4"))


def kenop(p, nama, sudut, ditarik=False):
    x, y, r = KENOP[nama]
    if nama == "edit":
        _kenop_besar(p, x, y, r, sudut)
        return
    if ditarik:                              # keluar dari panel: lebih besar, bayangannya jauh
        r *= 1.16
    pinggir = QPainterPath()
    for i in range(73):
        a = math.radians(5 * i)
        jari = r * (1.0 if i % 2 else 0.955)
        titik = QPointF(x + jari * math.cos(a), y + jari * math.sin(a))
        pinggir.lineTo(titik) if i else pinggir.moveTo(titik)
    pinggir.closeSubpath()
    jauh = 8 if ditarik else 3
    bayangan(p, pinggir, jauh * 0.6, jauh, 7 if ditarik else 5, 110)
    p.fillPath(pinggir, gradasi(x - r, y - r, x + r, y + r, "#e9edf4", "#a9b2c0", "#737e8e"))
    d = r * 0.84
    p.fillPath(lingkaran(QPointF(x, y), d), gradasi(x - d, y - d, x + d, y + d, "#d3d9e4",
                                                    "#b3bbc9", "#a2abba"))
    a = math.radians(sudut)
    dx, dy = math.sin(a), -math.cos(a)
    awal, akhir = QPointF(x + dx * r * 0.3, y + dy * r * 0.3), QPointF(x + dx * r * 0.9,
                                                                      y + dy * r * 0.9)
    p.setPen(QPen(QColor(70, 80, 98, 150), 4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(awal, akhir)
    p.setPen(QPen(QColor(JINGGA if ditarik else "#ffffff"), 2.4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(awal, akhir)


def _kenop_besar(p, x, y, r, sudut):
    luar = lingkaran(QPointF(x, y), r)
    bayangan(p, luar, 1.5, 4, 8, 110)
    p.fillPath(luar, gradasi(x - r, y - r, x + r, y + r, "#f6f7fb", "#c4cad6", "#7e899a"))
    d = r * 0.86
    p.fillPath(lingkaran(QPointF(x, y), d), gradasi(x - d, y - d, x + d, y + d, "#cdd3df",
                                                    "#b9c0ce", "#c9ced9"))
    for i in range(6):                       # lekukan di tepinya ikut berputar
        a = math.radians(sudut + 60 * i)
        c = QPointF(x + math.sin(a) * r * 0.93, y - math.cos(a) * r * 0.93)
        p.fillPath(lingkaran(c, 3), QColor(255, 255, 255, 120))
        p.fillPath(lingkaran(c + QPointF(0.7, 0.7), 2.2), QColor(120, 130, 148, 70))


# --- Layar ---------------------------------------------------------------

def _angka(p, x, y, lebar, tinggi, huruf, warna, titik=False):
    """Satu angka tujuh segmen yang miring. x, y: sudut kiri atas sebelum dimiringkan."""
    tebal = tinggi * 0.105

    def di(a, b):
        return QPointF(x + a * lebar + (1 - b) * tinggi * 0.215, y + b * tinggi)

    ujung = {"a": ((0, 0), (1, 0)), "b": ((1, 0), (1, 0.5)), "c": ((1, 0.5), (1, 1)),
             "d": ((0, 1), (1, 1)), "e": ((0, 0.5), (0, 1)), "f": ((0, 0), (0, 0.5)),
             "g": ((0, 0.5), (1, 0.5))}
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(warna))
    for s in _SEGMEN.get(huruf, ""):
        a, b = (di(*u) for u in ujung[s])
        d = b - a
        panjang = math.hypot(d.x(), d.y())
        u, n = d / panjang, QPointF(-d.y(), d.x()) / panjang * tebal / 2
        a, b = a + u * tebal * 0.12, b - u * tebal * 0.12
        # Ujung segmen meruncing, seperti pada lampu aslinya.
        p.drawPolygon(QPolygonF([a, a + u * tebal * 0.5 + n, b - u * tebal * 0.5 + n, b,
                                 b - u * tebal * 0.5 - n, a + u * tebal * 0.5 - n]))
    if titik:
        p.drawEllipse(di(1.27, 0.98), tebal * 0.62, tebal * 0.62)


def pisah(isi):
    """'10.05' -> [('1', False), ('0', True), ('0', False), ('5', False)]"""
    hasil = []
    for c in isi:
        if c == ".":
            if not hasil:
                hasil.append(("0", False))
            hasil[-1] = (hasil[-1][0], True)
        else:
            hasil.append((c, False))
    return hasil


def isi_layar(p, sfg):
    isi, kedip, lampu = sfg.layar()
    huruf = pisah(isi)
    if isi[:1].isalpha():                                  # pesan ditulis dari kiri
        huruf = huruf + [(" ", False)] * (9 - len(huruf))
    else:
        huruf = [(" ", False)] * (9 - len(huruf)) + huruf
    atas, tinggi = _y(110.5), _y(139.5) - _y(110.5)
    for i, (c, titik) in enumerate(huruf[:9]):
        if kedip is None or 8 - i != kedip:
            _angka(p, _x(98.3 + 27.7 * i), atas, 14.6, tinggi, c, WARNA_LED, titik)
    for daftar, y in ((_LAMPU_ATAS, _y(100)), (_LAMPU_BAWAH, _y(151))):
        for nama, x in daftar:
            if nama not in lampu:
                continue
            if nama in ("sinus", "kotak", "segitiga"):
                _bentuk(p, nama, x, y, REDUP_LED)
            else:
                _tulis(p, x, y, nama, 8, REDUP_LED, tebal=True)


def _bentuk(p, nama, x, y, warna):
    p.setPen(QPen(QColor(warna), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if nama == "sinus":
        jalur = QPainterPath(QPointF(x - 5, y + 1))
        jalur.cubicTo(QPointF(x - 3, y - 5), QPointF(x - 1, y - 3), QPointF(x, y))
        jalur.cubicTo(QPointF(x + 1, y + 3), QPointF(x + 3, y + 5), QPointF(x + 5, y - 1))
        p.drawPath(jalur)
        return
    titik = {"kotak": ((-6, 3), (-6, -3), (0, -3), (0, 3), (6, 3)),
             "segitiga": ((-6, 0), (-3, -4), (3, 4), (6, 0))}[nama]
    p.drawPolyline(QPolygonF([QPointF(x + a, y + b) for a, b in titik]))


# --- Kotak uji dan beban -------------------------------------------------

def kotak_uji(p, judul, tengah="?"):
    jalur = bulat(KOTAK, 10)
    bayangan(p, jalur, 4, 7, 12, 100)
    p.fillPath(jalur, gradasi(0, KOTAK.top(), 0, KOTAK.bottom(), "#4b5f86", "#2c3a58"))
    tekstur(p, jalur, 0.6)
    teks(p, KOTAK.center().x(), KOTAK.y() + 20, judul, 14, "white", tebal=True)
    teks(p, KOTAK.center().x(), MASUK_KOTAK[1], tengah, 34, "#ffd45c", tebal=True)
    for (x, y), nama in ((MASUK_KOTAK, "MASUK"), (KELUAR_KOTAK, "KELUAR")):
        _colokan(p, x, y)
        teks(p, x, y - 27, nama, 10, "#d9e2f2", tebal=True)


def tombol_luar():
    """Tujuan kabel sinyal luar: (kotak, tujuan, tulisan)."""
    x, y = KOTAK.x() + 12, KOTAK.y() + 66
    return ((QRectF(x, y, 54, 28), None, "Lepas"), (QRectF(x + 58, y, 78, 28), "counter", "COUNTER"),
            (QRectF(x + 140, y, 74, 28), "mod", "EXT MOD"))


def sinyal_luar(p, luar):
    """Kotak sinyal dari alat lain, di tempat kotak uji."""
    jalur = bulat(KOTAK, 10)
    bayangan(p, jalur, 4, 7, 12, 100)
    p.fillPath(jalur, gradasi(0, KOTAK.top(), 0, KOTAK.bottom(), "#2f7a72", "#1c4d49"))
    tekstur(p, jalur, 0.6)
    _colokan(p, *KELUAR_LUAR)
    x = KOTAK.center().x() + 18
    teks(p, x, KOTAK.y() + 20, "Sinyal luar", 14, "white", tebal=True)
    isi = "? Hz" if luar.rahasia else satuan.tulis(luar.frek, "Hz")
    teks(p, x, KOTAK.y() + 42, f"{isi}, 10 Vpp", 13, "#ffd45c", tebal=True)
    for kotak, tujuan, isi in tombol_luar():
        aktif = tujuan == luar.tujuan
        p.fillPath(bulat(kotak, 7), QColor("#ffffff" if aktif else "#3f8f86"))
        teks(p, kotak.center().x(), kotak.center().y(), isi, 11, "#17403c" if aktif else "white",
             tebal=True)


def kabel_luar(p, tujuan):
    """Kabel sinyal luar. Ke EXT MOD digambar sebelum badan alat, jadi masuk ke belakangnya."""
    x, y = KELUAR_LUAR
    jalur = QPainterPath(QPointF(x, y))
    if tujuan == "mod":
        jalur.cubicTo(QPointF(x - 20, y + 30), QPointF(670, 560), QPointF(610, 540))
    else:
        jalur.cubicTo(QPointF(x - 30, y + 40), QPointF(644, 540), QPointF(644, 610))
        jalur.cubicTo(QPointF(644, 690), QPointF(COUNTER[0] + 90, 684), QPointF(COUNTER[0] + 40, 684))
        jalur.cubicTo(QPointF(COUNTER[0], 684), QPointF(COUNTER[0], 660),
                      QPointF(COUNTER[0], COUNTER[1] + 8))
    _goreskan(p, jalur, "#2b8a80")
    for a, b in ((x, y), COUNTER) if tujuan == "counter" else ((x, y),):
        p.fillPath(lingkaran(QPointF(a, b), 13), gradasi(a - 9, b - 9, a + 9, b + 9, "#c9e6e2",
                                                         "#2b8a80"))
        p.fillPath(lingkaran(QPointF(a, b), 5), QColor("#17403c"))


def beban(p, terpasang):
    jalur = bulat(BEBAN, 10)
    atas, bawah, tulisan, kelabu, _ = tema.kartu()
    bayangan(p, jalur, 4, 7, 12, 90)
    p.fillPath(jalur, gradasi(0, BEBAN.top(), 0, BEBAN.bottom(), atas, bawah))
    teks(p, BEBAN.x() + 60, BEBAN.y() + 20, "Beban 50 Ω", 14, tulisan, tebal=True)
    teks(p, BEBAN.x() + 60, BEBAN.y() + 39, "di ujung OUTPUT", 11, kelabu)
    for kotak, isi, aktif in zip(tombol_beban(), ("Lepas", "Pasang"), (not terpasang, terpasang)):
        lepas = "#232b32" if tema.aktif else "#d5dadd"
        p.fillPath(bulat(kotak, 8), QColor("#1b6cc2" if aktif else lepas))
        teks(p, kotak.center().x(), kotak.center().y(), isi, 13, "white" if aktif else tulisan,
             tebal=True)


def tombol_beban():
    return (QRectF(BEBAN.x() + 122, BEBAN.y() + 14, 50, 30),
            QRectF(BEBAN.x() + 174, BEBAN.y() + 14, 56, 30))


# --- Kabel BNC -----------------------------------------------------------

_GARIS = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _goreskan(p, jalur, warna):
    p.strokePath(jalur.translated(3, 5), QPen(QColor(0, 0, 0, 45), 6, *_GARIS))
    p.strokePath(jalur, QPen(QColor(warna), 5.5, *_GARIS))
    p.strokePath(jalur.translated(-0.8, -0.8), QPen(QColor(255, 255, 255, 70), 1.3, *_GARIS))


def kabel(p, i, pose):
    """Dari masukan osiloskop turun di celah sebelah kanan SFG, lalu naik ke colokannya."""
    awal, (x, y) = QPointF(*gambar.BNC[f"masuk{i + 1}"]), pose[:2]
    celah = 653 + 9 * i
    jalur = QPainterPath(awal)
    if x > celah + 30 and y < 600:           # ke kotak uji: lewat atasnya
        jalur.cubicTo(QPointF(awal.x(), awal.y() + 95), QPointF(x, 415), QPointF(x, y - 8))
        _goreskan(p, jalur, "#15181a")
        _pangkal(p, i, awal)
        return
    jalur.cubicTo(QPointF(awal.x(), awal.y() + 60), QPointF(celah, 430), QPointF(celah, 520))
    if x > celah + 30:
        jalur.cubicTo(QPointF(celah, 700), QPointF(x, 720), QPointF(x, y + 8))
    else:
        jalur.cubicTo(QPointF(celah, 640), QPointF(celah, 690), QPointF((celah + x) / 2, 682))
        jalur.cubicTo(QPointF(x + 10, 682), QPointF(x, 690), QPointF(x, y + 8))
    _goreskan(p, jalur, "#15181a")
    _pangkal(p, i, awal)


def _pangkal(p, i, awal):
    p.fillPath(lingkaran(awal, 15), gradasi(awal.x() - 10, awal.y() - 10, awal.x() + 10,
                                            awal.y() + 10, "#6a7075", "#1b1e20"))
    p.fillPath(lingkaran(awal, 6), gambar.WARNA_KANAL[i])


def colok(p, i, pose):
    """Ujung kabel BNC."""
    x, y = pose[:2]
    jalur = lingkaran(QPointF(x, y), 15)
    bayangan(p, jalur, 2, 4, 6, 110)
    p.fillPath(jalur, gradasi(x - 12, y - 12, x + 12, y + 12, "#e6eaec", "#79838a"))
    p.fillPath(lingkaran(QPointF(x, y), 11), gambar.WARNA_KANAL[i])
    p.fillPath(lingkaran(QPointF(x, y), 7), QColor("#23282c"))
    teks(p, x, y, str(i + 1), 10, "white", tebal=True)


def kabel_kotak(p):
    """Kabel tetap dari OUTPUT ke masukan kotak uji."""
    (x1, y1), (x2, y2) = KELUAR[0], MASUK_KOTAK
    jalur = QPainterPath(QPointF(x1 + 12, y1))
    jalur.cubicTo(QPointF(x1 + 60, y1), QPointF(x2 - 60, y2 + 10), QPointF(x2, y2))
    _goreskan(p, jalur, "#59646c")
    for x, y in ((x1, y1), (x2, y2)):
        p.fillPath(lingkaran(QPointF(x, y), 14), gradasi(x - 10, y - 10, x + 10, y + 10, "#c9d0d4",
                                                         "#59646c"))


def letak_bagian(nama):
    """Kotak yang mengelilingi sebuah bagian, untuk penunjuk."""
    if nama == "layar":
        return JENDELA
    if nama in ("keluar", "keluar_ttl"):
        x, y = KELUAR[nama == "keluar_ttl"]
        return QRectF(x - 18, y - 18, 36, 36)
    if nama == "counter":
        return QRectF(COUNTER[0] - 18, COUNTER[1] - 18, 36, 36)
    if nama in KENOP:
        x, y, r = KENOP[nama]
        return QRectF(x - r - 4, y - r - 4, 2 * r + 8, 2 * r + 8)
    if nama == "kursor":
        x1, x2, y = TOMBOL["KIRI"][0], TOMBOL["KANAN"][0], TOMBOL["KIRI"][1]
        return QRectF(x1 - 16, y - 11, x2 - x1 + 32, 22)
    x, y = WAVE if nama == "WAVE" else POWER if nama == "POWER" else TOMBOL[nama][:2]
    lebar, tinggi = {"WAVE": (20, 13), "POWER": (20, 20)}.get(nama, (16, 11))
    return QRectF(x - lebar, y - tinggi, 2 * lebar, 2 * tinggi)


def penunjuk(p, nama):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#ffb300"), 4))
    p.drawPath(bulat(letak_bagian(nama).adjusted(-3, -3, 3, 3), 9))
