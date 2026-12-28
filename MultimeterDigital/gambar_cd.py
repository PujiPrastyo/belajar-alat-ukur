"""Gambar Sanwa CD800a: badan, layar, lima tombol kuning, dan sakelar putarnya.

Koordinatnya sama dengan gambar.py, supaya probe, meja, dan benda ukurnya bisa dipakai bersama.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QTransform

import gambar as g

BODI = QRectF(160, 14, 432, 640)
MUKA = QRectF(184, 40, 306, 560)             # pelat depan yang miring di bagian bawahnya
BINGKAI = QRectF(196, 54, 282, 152)          # bingkai kuning: tulisan tipe dan layarnya
LAYAR = QRectF(206, 98, 262, 98)
LACI = QRectF(507, 92, 72, 548)
SIMPAN = {"merah": (525, 122, 0), "hitam": (561, 122, 0)}
KENOP, R_KENOP = QPointF(296, 432), 82
# Sudut tiap posisi sakelar, searah jarum jam dari atas.
SUDUT = {"OFF": -6.0, "V": 24.0, "OHM": 50.0, "HZ": 75.0, "MA": 100.0}
TOMBOL = {"SELECT": QPointF(222, 246), "RANGE": QPointF(280, 246), "REL": QPointF(337, 246),
          "HOLD": QPointF(394, 246), "HZ": QPointF(451, 246)}
R_TOMBOL = 17
JINGGA, MERAH, PUTIH = QColor("#eaa52a"), QColor("#e5383f"), QColor("#eef0f1")
WARNA_POSISI = {"OFF": PUTIH, "V": PUTIH, "OHM": JINGGA, "HZ": MERAH, "MA": PUTIH}
TINTA = QColor("#14181a")

BAGIAN = {
    "layar": ("layar", LAYAR.adjusted(-4, -4, 4, 4)),
    "SELECT": ("tombol SELECT", QRectF(198, 210, 50, 62)),
    "RANGE": ("tombol RANGE", QRectF(255, 210, 50, 62)),
    "REL": ("tombol ΔREL", QRectF(312, 210, 50, 62)),
    "HOLD": ("tombol HOLD", QRectF(369, 210, 50, 62)),
    "HZ": ("tombol Hz / %", QRectF(426, 210, 50, 62)),
    "sakelar": ("sakelar pemilih", QRectF(210, 346, 172, 172)),
    "V": ("posisi V", QRectF(322, 312, 74, 40)),
    "OHM": ("posisi Ω, dioda, bunyi, dan kapasitor", QRectF(364, 352, 122, 40)),
    "MA": ("posisi mA", QRectF(384, 428, 96, 58)),
    "merah": ("probe merah", QRectF(508, 116, 35, 340)),
    "hitam": ("probe hitam", QRectF(544, 116, 35, 340)),
}


def _teks(p, x, y, isi, ukuran, warna, rata="kiri", tebal=False, huruf="Arial"):
    """y: garis dasar tulisannya."""
    h = QFont(huruf)
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    h.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(h)
    p.setPen(QColor(warna))
    lebar = p.fontMetrics().horizontalAdvance(isi)
    p.drawText(QPointF(x - {"kiri": 0, "tengah": lebar / 2, "kanan": lebar}[rata], y), isi)


# --- Lambang -------------------------------------------------------------

def _dioda(p, x, y, u, warna):
    """Lambang dioda selebar u, dengan titik kiri tengahnya di (x, y)."""
    p.setPen(QPen(QColor(warna), u * 0.09))
    p.setBrush(QColor(warna))
    p.drawLine(QPointF(x, y), QPointF(x + u, y))
    p.drawPolygon(QPolygonF([QPointF(x + u * 0.24, y - u * 0.3), QPointF(x + u * 0.24, y + u * 0.3),
                             QPointF(x + u * 0.68, y)]))
    p.drawLine(QPointF(x + u * 0.74, y - u * 0.32), QPointF(x + u * 0.74, y + u * 0.32))


def _bunyi(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(QColor(warna))
    p.drawEllipse(QPointF(x + u * 0.1, y), u * 0.09, u * 0.09)
    p.setBrush(Qt.NoBrush)
    for i in (1, 2, 3):
        r = u * 0.24 * i
        p.drawArc(QRectF(x + u * 0.1 - r, y - r, 2 * r, 2 * r), -38 * 16, 76 * 16)


def _kapasitor(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11))
    p.drawLine(QPointF(x, y), QPointF(x + u * 0.38, y))
    p.drawLine(QPointF(x + u * 0.62, y), QPointF(x + u, y))
    for k in (0.38, 0.62):
        p.drawLine(QPointF(x + u * k, y - u * 0.38), QPointF(x + u * k, y + u * 0.38))


def _dc(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11))
    p.drawLine(QPointF(x, y - u * 0.14), QPointF(x + u, y - u * 0.14))
    for i in range(3):
        p.drawLine(QPointF(x + u * 0.37 * i, y + u * 0.16), QPointF(x + u * (0.37 * i + 0.24),
                                                                   y + u * 0.16))


def _ac(p, x, y, u, warna):
    jalur = QPainterPath(QPointF(x, y))
    jalur.cubicTo(x + u * 0.25, y - u * 0.5, x + u * 0.25, y - u * 0.5, x + u * 0.5, y)
    jalur.cubicTo(x + u * 0.75, y + u * 0.5, x + u * 0.75, y + u * 0.5, x + u, y)
    p.setBrush(Qt.NoBrush)
    p.strokePath(jalur, QPen(QColor(warna), u * 0.12, Qt.SolidLine, Qt.RoundCap))


# --- Badan ---------------------------------------------------------------

def bodi(p):
    luar = g._bulat(BODI, 26)
    g._bayangan(p, luar, 10, 20, 30, 150)
    for i in range(12, 0, -1):
        p.fillPath(luar.translated(i * 0.35, i), QColor("#1b1d20" if i > 2 else "#2a2d31"))
    p.fillPath(luar, g._gradasi(BODI.left(), BODI.top(), BODI.right(), BODI.bottom(),
                                "#8d9298", "#5c6066", "#34373c"))
    dalam = g._bulat(BODI.adjusted(9, 7, -5, -7), 20)
    p.fillPath(dalam, g._gradasi(BODI.left(), BODI.top(), BODI.right(), BODI.bottom(),
                                 "#5d626a", "#484c54", "#3a3d44"))
    g._tekstur(p, dalam)
    for y in range(238, 420, 13):            # gerigi pegangan di kedua sisinya
        for x in (BODI.left() + 1, BODI.right() - 6):
            p.fillRect(QRectF(x, y, 5, 7), QColor(0, 0, 0, 90))
    muka = QPainterPath()                    # pelat depannya miring di bagian bawah
    muka.addPolygon(QPolygonF([QPointF(*t) for t in (
        (MUKA.left(), 60), (200, 44), (476, 44), (492, 58), (492, 566), (212, 604), (196, 590)
        )]))
    muka.closeSubpath()
    p.strokePath(muka, QPen(QColor(0, 0, 0, 120), 3))
    p.fillPath(muka, g._gradasi(190, 44, 480, 600, "#3f434b", "#363a41", "#2f3238"))
    g._tekstur(p, muka, 0.35)
    g._cekung(p, LACI, 12, g._gradasi(LACI.left(), 0, LACI.right(), 0, "#101214", "#24272b",
                                      "#16181b"))
    _cetakan(p)


def _cetakan(p):
    _teks(p, 207, 83, "CD800a", 19, PUTIH)
    _teks(p, 468, 82, "4000 Count", 12, PUTIH, "kanan")
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#b98a2e"), 3))
    p.drawRoundedRect(BINGKAI, 7, 7)
    g._cekung(p, LAYAR, 5, g._gradasi(LAYAR.left(), LAYAR.top(), LAYAR.right(), LAYAR.bottom(),
                                      "#b9bdae", "#a9ada0", "#9ea294"))
    for nama, warna in (("SELECT", JINGGA), ("RANGE", PUTIH), ("ΔREL", PUTIH), ("HOLD", PUTIH),
                        ("Hz  %", MERAH)):
        kunci = {"ΔREL": "REL", "Hz  %": "HZ"}.get(nama, nama)
        _teks(p, TOMBOL[kunci].x(), 224, nama, 13, warna, "tengah", True)
    _teks(p, 476, 284, "AUTO POWER OFF", 10, PUTIH, "kanan")
    for posisi, sudut in SUDUT.items():      # tanda di sekeliling sakelar
        a = math.radians(sudut)
        t = QPointF(KENOP.x() + (R_KENOP + 15) * math.sin(a), KENOP.y() - (R_KENOP + 15) * math.cos(a))
        p.save()
        p.translate(t)
        p.rotate(sudut)
        p.setPen(Qt.NoPen)
        p.setBrush(WARNA_POSISI[posisi])
        p.drawRoundedRect(QRectF(-13, -3.5, 26, 7), 3, 3)
        p.restore()
    _teks(p, 286, 324, "OFF", 18, PUTIH, "tengah")
    _teks(p, 334, 338, "V", 19, PUTIH)
    _dc(p, 351, 332, 14, PUTIH)
    _ac(p, 370, 332, 14, PUTIH)
    _teks(p, 384, 380, "Ω", 18, JINGGA)
    _dioda(p, 404, 374, 20, JINGGA)
    _bunyi(p, 430, 374, 19, JINGGA)
    _kapasitor(p, 456, 374, 18, JINGGA)
    _teks(p, 402, 418, "Hz   %", 18, MERAH)
    _teks(p, 402, 454, "mA", 18, PUTIH)
    _dc(p, 434, 448, 13, PUTIH)
    _ac(p, 452, 448, 13, PUTIH)
    _teks(p, 402, 468, "MAX 400mA", 10, PUTIH)
    _teks(p, 402, 480, "FUSED", 10, PUTIH)
    _teks(p, 208, 560, "sanwa", 31, PUTIH, tebal=True)
    _teks(p, 209, 575, "DIGITAL", 11, PUTIH)
    _teks(p, 209, 587, "MULTIMETER", 11, PUTIH)
    segitiga = QPolygonF([QPointF(424, 516), QPointF(437, 540), QPointF(411, 540)])
    p.setPen(QPen(JINGGA, 1.5))
    p.setBrush(JINGGA)
    p.drawPolygon(segitiga)
    _teks(p, 424, 538, "!", 17, "#22252a", "tengah", True)
    _dc(p, 392, 556, 13, PUTIH)
    _ac(p, 410, 556, 13, PUTIH)
    _teks(p, 428, 560, "600V MAX", 11, PUTIH)
    _teks(p, 292, 575, "SIMULATOR", 10, "#a9afb6")


# --- Tombol dan sakelar --------------------------------------------------

def tombol(p, nama, ditekan=False):
    t = TOMBOL[nama]
    if not ditekan:
        g._bayangan(p, g._lingkaran(t, R_TOMBOL), 2, 4, 6, 130)
    p.setPen(QPen(QColor("#1c1e21"), 2.5))
    p.setBrush(g._gradasi(t.x() - 12, t.y() - 16, t.x() + 12, t.y() + 16,
                          *(("#c99710", "#dba81a") if ditekan else ("#ffe06a", "#f2bd1d", "#c98f0b"))))
    p.drawEllipse(t, R_TOMBOL, R_TOMBOL)
    if not ditekan:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 90))
        p.drawEllipse(t + QPointF(-4, -6), 7, 4)


def kenop(p, sudut):
    """Piringan hitam dengan gagang yang menunjuk posisinya."""
    piring = g._lingkaran(KENOP, R_KENOP)
    g._bayangan(p, piring, 5, 9, 12, 170)
    p.fillPath(piring, g._gradasi(KENOP.x() - 60, KENOP.y() - 70, KENOP.x() + 60, KENOP.y() + 70,
                                  "#4d5157", "#2a2d31", "#17191b"))
    p.fillPath(g._lingkaran(KENOP, R_KENOP - 11), g._gradasi(
        KENOP.x() - 50, KENOP.y() - 60, KENOP.x() + 50, KENOP.y() + 60, "#26292c", "#33373b"))
    p.save()
    p.translate(KENOP)
    p.rotate(sudut)
    gagang = g._bulat(QRectF(-17, -R_KENOP + 1, 34, 2 * R_KENOP - 2), 11)
    a = math.radians(-sudut)                 # cahayanya selalu dari kiri atas
    p.fillPath(gagang, g._gradasi(-17 * math.cos(a), -17 * math.sin(a), 17 * math.cos(a),
                                  17 * math.sin(a), "#666b72", "#3b3f45", "#24272a"))
    p.strokePath(gagang, QPen(QColor(0, 0, 0, 150), 1.5))
    p.setPen(QPen(PUTIH, 4.5, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -R_KENOP + 9), QPointF(0, -R_KENOP + 30))
    p.restore()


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
LEBAR_ANGKA, TINGGI_ANGKA = 34, 66


def _bentuk_ruas(l, t, tebal):
    """{ruas: bentuknya} untuk satu angka dengan sudut kiri atas di (0, 0)."""
    k, s = tebal / 2, 1.6
    def datar(y):
        return QPolygonF([QPointF(k + s, y), QPointF(tebal + s, y - k), QPointF(l - tebal - s, y - k),
                          QPointF(l - k - s, y), QPointF(l - tebal - s, y + k), QPointF(tebal + s, y + k)])

    def tegak(x, a, b):
        return QPolygonF([QPointF(x, a + s), QPointF(x + k, a + k + s), QPointF(x + k, b - k - s),
                          QPointF(x, b - s), QPointF(x - k, b - k - s), QPointF(x - k, a + k + s)])

    m = t / 2
    return {"a": datar(k), "g": datar(m), "d": datar(t - k), "f": tegak(k, k, m), "e": tegak(k, m, t - k),
            "b": tegak(l - k, k, m), "c": tegak(l - k, m, t - k)}


_BENTUK = _bentuk_ruas(LEBAR_ANGKA, TINGGI_ANGKA, 8.5)


def layar(p, alat, bacaan, kedip=False):
    """Isi layarnya. kedip: tanda bunyinya sedang menyala."""
    if bacaan.kode == "off":
        return
    fungsi = bacaan.batas.fungsi if bacaan.batas else alat.fungsi
    p.save()
    p.setClipRect(LAYAR, Qt.IntersectClip)
    x0, y0 = LAYAR.left(), LAYAR.top()
    if alat.manual is None and fungsi not in ("DIODA", "BUNYI"):
        _teks(p, x0 + 6, y0 + 15, "AUTO", 12, TINTA, tebal=True)
    if fungsi.startswith("DC"):
        _dc(p, x0 + 8, y0 + 28, 18, TINTA)
    elif fungsi.startswith("AC"):
        _ac(p, x0 + 8, y0 + 28, 18, TINTA)
    if bacaan.relatif:
        _teks(p, x0 + 48, y0 + 15, "Δ", 14, TINTA, tebal=True)
    if alat.tahan:
        _teks(p, x0 + 68, y0 + 15, "DH", 12, TINTA, tebal=True)
    if fungsi == "DIODA":
        _dioda(p, x0 + 104, y0 + 11, 20, TINTA)
    if fungsi == "BUNYI":
        _bunyi(p, x0 + 106, y0 + 11, 16, TINTA)
    if alat.baterai_lemah:
        p.setPen(QPen(TINTA, 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(x0 + 140, y0 + 5, 20, 11))
        p.fillRect(QRectF(x0 + 160, y0 + 8, 3, 5), TINTA)
        _teks(p, x0 + 150, y0 + 14, "− +", 10, TINTA, "tengah", True)
    angka = bacaan.angka
    if angka.startswith("-"):
        p.fillRect(QRectF(x0 + 5, y0 + 56, 18, 7), TINTA)
        angka = angka[1:]
    x = x0 + 208                             # tepi kanan angka terakhir
    miring = QTransform().shear(-0.08, 0)
    p.setPen(Qt.NoPen)
    p.setBrush(TINTA)
    titik = False
    for huruf in reversed(angka):
        if huruf == ".":
            titik = True
            continue
        x -= LEBAR_ANGKA
        p.save()
        p.translate(x + 5, y0 + 26)
        p.setTransform(miring, True)
        if titik:                            # titiknya di kanan bawah angka ini
            p.drawEllipse(QPointF(LEBAR_ANGKA + 6, TINGGI_ANGKA - 4), 4.4, 4.4)
            titik = False
        for r in _RUAS.get(huruf, ""):
            p.drawPolygon(_BENTUK[r])
        p.restore()
        x -= 12
    _teks(p, x0 + 256, y0 + 88, bacaan.satuan, 20, TINTA, "kanan", True)
    if bacaan.bunyi:
        _bunyi(p, x0 + 232, y0 + 46, 20, TINTA if not kedip else "#5a6058")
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
