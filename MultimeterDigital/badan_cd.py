"""Badan CD800a dalam satuan foto: pelindung, plastik bertekstur, panel, tempat probe, dan probenya."""

import math
import random

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QImage, QPainterPath, QPen, QPixmap, QPolygonF

import gambar as g
import lambang_cd as lambang
from ukuran_cd import (JINGGA, KENOP, LACI, LAYAR, MERAH, PANJANG, PUTIH, R_KENOP, SIMPAN, SUDUT,
                       WARNA_POSISI, besar_probe, panjang_probe, satuan_foto)

_BULAT = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
_kulit = None


def _jalur(awal, *langkah, tutup=True):
    """Setiap langkah: (x, y) garis lurus, (cx, cy, x, y) lengkung, atau enam angka lengkung kubik."""
    j = QPainterPath(QPointF(*awal))
    for x in langkah:
        (j.lineTo if len(x) == 2 else j.quadTo if len(x) == 4 else j.cubicTo)(*x)
    if tutup:
        j.closeSubpath()
    return j


# Garis luar pelindungnya, searah jarum jam dari kiri atas.
PELINDUNG = _jalur(
    (20, 44), (20, 22, 40, 19), (90, 11), (105, 19), (127, 20), (129, 16), (160, 14), (214, 14),
    (254, 15), (267, 20), (278, 20), (288, 9), (346, 15), (366, 18, 366, 42), (366, 166), (359, 174),
    (359, 330), (362, 334), (362, 478), (366, 487), (366, 594), (364, 611, 346, 613), (290, 619),
    (279, 606), (230, 606), (225, 611), (217, 615), (160, 612), (157, 601), (105, 601), (92, 612),
    (40, 605), (21, 601, 20, 584), (20, 458), (28, 450), (28, 328), (31, 200), (28, 172), (20, 162))
BADAN = _jalur((30, 60), (31, 37, 58, 32), (150, 19, 250, 19, 308, 28), (342, 33, 344, 66), (344, 564),
               (343, 592, 310, 597), (250, 601, 150, 601, 66, 590), (32, 585, 30, 560))
PANEL = _jalur((42, 68), (42, 53, 56, 51), (110, 45, 170, 43.5, 226, 43.5), (240, 44, 240, 59),
               (240, 464), (240, 492, 214, 498), (53, 531), (42, 533, 42, 523), (42, 441), (60, 433),
               (56, 302), (42, 292))
# Bagian bawah dan kanan yang menonjol di depan panelnya.
TONJOLAN = _jalur((30, 537), (214, 503), (242, 496, 242, 466), (242, 23), (280, 23, 308, 28),
                  (342, 33, 344, 66), (344, 564), (343, 592, 310, 597), (250, 601, 150, 601, 66, 590),
                  (32, 585, 30, 560))


def _tekstur_kulit(p, jalur, kuat=1.0):
    """Permukaan berbintil seperti kulit jeruk, dengan cahaya dari kiri atas."""
    global _kulit
    if _kulit is None:
        acak, n = random.Random(5), 96
        tinggi = [[acak.random() for _ in range(n)] for _ in range(n)]
        for _ in range(2):                   # dihaluskan, dan tepinya bersambung
            tinggi = [[(tinggi[y][x] * 2 + tinggi[y - 1][x] + tinggi[(y + 1) % n][x]
                        + tinggi[y][x - 1] + tinggi[y][(x + 1) % n]) / 6 for x in range(n)]
                      for y in range(n)]
        citra = QImage(n, n, QImage.Format_ARGB32)
        for y in range(n):
            for x in range(n):
                beda = tinggi[y][x] - tinggi[y - 1][x - 1]
                nada = 255 if beda > 0 else 0
                citra.setPixelColor(x, y, QColor(nada, nada, nada, min(int(abs(beda) * 210), 60)))
        _kulit = QPixmap.fromImage(citra)
    p.save()
    p.setClipPath(jalur, Qt.IntersectClip)
    p.setOpacity(p.opacity() * kuat)
    kuas = QBrush(_kulit)
    p.scale(0.5, 0.5)
    p.fillRect(QRectF(0, 0, 860, 1260), kuas)
    p.restore()


def _tali(p):
    """Tali gantungan yang dianyam, dari sudut kanan atas."""
    luar = _jalur((268, 22), (270, 6, 290, 3), (322, 1, 356, 8), (374, 12, 379, 44),
                  (386, 110, 389, 240, 399, 380), (409, 470, 415, 508), (418, 540, 401, 546),
                  (388, 545, 384, 505), (379, 440, 378, 330, 383, 140), (384, 100, 380, 50),
                  tutup=False)
    p.strokePath(luar.translated(4, 6), QPen(QColor(0, 0, 0, 40), 6, *_BULAT))
    p.strokePath(luar, QPen(QColor("#101214"), 5, *_BULAT))
    anyam = QPen(QColor("#4a4f55"), 1.7)
    anyam.setDashPattern((1.5, 1.7))
    p.strokePath(luar.translated(-0.8, -0.6), anyam)


def _pelindung(p):
    p.fillPath(PELINDUNG, g._gradasi(20, 10, 366, 618, "#b3b6b7", "#83878a", "#6b6f72", "#7f8386",
                                     "#5b5f62"))
    p.strokePath(PELINDUNG, QPen(QColor("#2a2d30"), 1.4, *_BULAT))
    dalam = g._bulat(QRectF(27, 19.5, 327, 586), 24).intersected(PELINDUNG)
    p.strokePath(dalam, QPen(QColor(255, 255, 255, 70), 2.4))
    p.fillPath(dalam, QColor("#0b0d10"))
    p.save()                                 # karet bergerigi di keempat sudutnya
    p.setClipPath(dalam, Qt.IntersectClip)
    for x, y, dx, dy in ((28, 21, 1, 1), (353, 21, -1, 1), (28, 604, 1, -1), (353, 604, -1, -1)):
        karet = _jalur(*((x + i * dx, y + j * dy) for i, j in (
            (2, 74), (3, 14), (13, 4), (58, 1), (72, 14), (14, 40))))
        p.fillPath(karet, g._gradasi(x, y, x + 40 * dx, y + 40 * dy, "#434b56", "#262b32"))
        gerigi = QPen(QColor("#0b0d10"), 5)
        gerigi.setDashPattern((0.7, 1.0))
        p.strokePath(_jalur(*((x + i * dx, y + j * dy) for i, j in (
            (1, 74), (1, 14), (12, 1), (58, -1))), tutup=False), gerigi)
        p.setPen(QPen(QColor("#59626d"), 0.8))
        p.setBrush(QColor("#040506"))
        p.drawEllipse(QPointF(x + 9 * dx, y + 15 * dy), 5, 5)
    p.restore()
    for y in range(203, 324, 9):             # gerigi pegangan di sisi kanan
        p.fillPath(g._bulat(QRectF(341, y, 12, 5.4), 2), g._gradasi(341, y, 356, y + 5, "#4c5560",
                                                                    "#1d2126"))
    for x, y, l, t in ((14, 108, 15, 42), (344, 106, 18, 44)):       # penjepit di kedua sisinya
        jepit = g._bulat(QRectF(x, y, l, t), 3)
        p.fillPath(jepit.translated(1, 2), QColor(0, 0, 0, 90))
        p.fillPath(jepit, g._gradasi(x, y, x + l, y + t, "#b2b5b6", "#85888a", "#66696b"))
        p.strokePath(jepit, QPen(QColor("#3c3f42"), 0.8))
    p.strokePath(_jalur((361, 46), (361, 160), tutup=False), QPen(QColor(255, 255, 255, 60), 1.6))
    p.strokePath(_jalur((362, 492), (362, 592), tutup=False), QPen(QColor(255, 255, 255, 40), 1.6))


def _plastik(p):
    p.fillPath(BADAN.translated(0, 2), QColor("#07080a"))
    p.fillPath(BADAN, g._gradasi(30, 20, 344, 600, "#59616c", "#454c56", "#3a4049", "#30353d"))
    _tekstur_kulit(p, BADAN)
    # Panel yang halus, sedikit lebih rendah dari badannya.
    p.strokePath(PANEL, QPen(QColor(8, 10, 12, 220), 3.2, *_BULAT))
    p.fillPath(PANEL, g._gradasi(42, 44, 240, 530, "#4d545f", "#434a54", "#3a4049"))
    g._tekstur(p, PANEL, 0.25)
    p.strokePath(_jalur((43.5, 290), (43.5, 68), (43.5, 54.5, 57, 52.5), (110, 46.5, 170, 45, 226, 45),
                        tutup=False), QPen(QColor(210, 220, 235, 90), 1.2, *_BULAT))
    # Bagian depan yang menonjol: cahayanya jatuh di tepi miringnya.
    p.fillPath(TONJOLAN.translated(-1.5, -2.5), QColor(5, 6, 8, 170))
    p.fillPath(TONJOLAN, g._gradasi(200, 20, 240, 600, "#4b525d", "#3d434c", "#3a4049", "#262a31"))
    _tekstur_kulit(p, TONJOLAN)
    tepi = _jalur((31, 539), (215, 505), (244, 498, 244, 466), (244, 26), tutup=False)
    p.strokePath(tepi, QPen(QColor(150, 162, 180, 150), 4.4, Qt.SolidLine, Qt.FlatCap,
                            Qt.RoundJoin))
    p.strokePath(tepi.translated(2.6, 2.2), QPen(QColor(150, 162, 180, 55), 3, *_BULAT))
    p.save()
    p.setClipPath(BADAN, Qt.IntersectClip)
    for x0, y0, x1, y1 in ((318, 34, 342, 96), (318, 502, 342, 588)):        # kilap di sisi kanan
        kilap = [QColor(190, 202, 220, x) for x in (0, 95, 0)]
        p.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), g._gradasi(x0, 0, x1, 0, *kilap))
    p.fillRect(QRectF(30, 560, 314, 44), g._gradasi(0, 560, 0, 600, QColor(0, 0, 0, 0),
                                                    QColor(0, 0, 0, 130)))
    p.fillRect(QRectF(30, 18, 314, 16), g._gradasi(0, 18, 0, 34, QColor(220, 230, 245, 70),
                                                   QColor(220, 230, 245, 0)))
    p.restore()


def _laci(p):
    k = QRectF(254, 93, 88, 407)
    p.fillPath(g._bulat(k.adjusted(-1.5, -1.5, 1.5, 2), 6), g._gradasi(
        0, 92, 0, 502, "#0a0b0d", "#1b1e22", "#8b95a4"))
    p.fillPath(g._bulat(k, 5), g._gradasi(254, 0, 330, 0, "#020303", "#0b0d0f", "#050607"))
    dinding = QRectF(329, 93, 12, 407)       # dinding kanannya terlihat dari depan
    p.fillRect(dinding, g._gradasi(329, 0, 341, 0, "#20242a", "#464d57"))
    j = QPainterPath()
    j.addRect(dinding)
    _tekstur_kulit(p, j, 0.8)
    p.fillRect(QRectF(254, 93, 88, 14), g._gradasi(0, 93, 0, 107, QColor(0, 0, 0, 230),
                                                   QColor(0, 0, 0, 0)))


def bodi(p):
    """Semua yang tidak bergerak, dalam koordinat meja."""
    p.save()
    satuan_foto(p)
    g._bayangan(p, g._bulat(QRectF(20, 16, 346, 594), 22), 9, 14, 24, 150)
    _tali(p)
    _pelindung(p)
    _plastik(p)
    _laci(p)
    _cetakan(p)
    p.restore()


def _cetakan(p):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#c8953c"), 2.7))
    p.drawRoundedRect(QRectF(49.3, 55.3, 186, 128), 9, 9)
    bingkai = g._bulat(QRectF(57.5, 77, 174, 103), 5)        # tepi kacanya miring, terang di bawah
    p.fillPath(bingkai, g._gradasi(0, 77, 0, 180, "#2f353d", "#4b525d", "#969fae"))
    p.fillPath(g._bulat(QRectF(59, 79, 171, 92), 4), QColor("#23272b"))
    kaca = g._bulat(QRectF(60, 80, 169, 90), 3)
    p.fillPath(kaca, g._gradasi(60, 80, 229, 170, "#8f9786", "#9aa291", "#8b9382"))
    p.save()
    p.setClipPath(kaca, Qt.IntersectClip)
    p.fillRect(QRectF(60, 80, 169, 8), g._gradasi(0, 80, 0, 88, QColor(0, 0, 0, 90),
                                                 QColor(0, 0, 0, 0)))
    p.restore()
    c = lambang.cetak
    c(p, 52.5, 73, "CD800a", 9.6, PUTIH, 51)
    c(p, 230.5, 72.4, "4000  Count", 7, PUTIH, 53, "kanan")
    for x, nama, lebar, warna in ((68.4, "SELECT", 35, JINGGA), (104.8, "RANGE", 31.5, PUTIH),
                                  (141.4, "ΔREL", 24, PUTIH), (178.3, "HOLD", 26, PUTIH),
                                  (215, "Hz  %", 25, MERAH)):
        c(p, x, 195.6, nama, 6.8, warna, lebar, "tengah", nama != "Hz  %")
    c(p, 235, 248, "AUTO  POWER  OFF", 5, PUTIH, 67, "kanan")
    for posisi, sudut in SUDUT.items():      # tanda di sekeliling sakelar, melengkung bersamanya
        p.setPen(QPen(WARNA_POSISI[posisi], 5.6, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(110 - 86, 366 - 86, 172, 172), round((90 - sudut - 7) * 16), 14 * 16)
    c(p, 108, 270, "OFF", 9.8, PUTIH, 26, "tengah")
    c(p, 143.5, 279, "V", 9.8, PUTIH)
    lambang.dc(p, 154.5, 275, 10.5, JINGGA)
    lambang.ac(p, 168, 275, 10.5, JINGGA)
    c(p, 178, 304, "Ω", 10, JINGGA)
    lambang.dioda(p, 191.5, 299, 13, JINGGA)
    lambang.bunyi(p, 207.5, 299, 12, JINGGA)
    lambang.kapasitor(p, 221.5, 299, 11, JINGGA)
    c(p, 197.5, 342.5, "Hz", 10, MERAH, 17)
    c(p, 223, 342.5, "%", 10, MERAH, 12.5)
    c(p, 201, 378, "mA", 10, PUTIH, 21)
    lambang.dc(p, 203, 384.5, 10, JINGGA)
    lambang.ac(p, 215, 384.5, 10, JINGGA)
    c(p, 201, 395.4, "MAX  400mA", 5, PUTIH, 38)
    c(p, 201, 404, "FUSED", 5, PUTIH, 23)
    for x, tanda, warna in ((221.5, "−", PUTIH), (230.3, "+", MERAH)):
        c(p, x, 412.5, tanda, 6, warna, rata="tengah", tebal=True)
        lambang.dua_probe(p, x, 415, warna)
    lambang.awas(p, 201, 461.5, 14, JINGGA, "#2b3037")
    lambang.logo(p, 50.5, 486, 18.5, PUTIH)
    c(p, 50.5, 498, "DIGITAL", 7, PUTIH, 35)
    c(p, 50.5, 508.6, "MULTIMETER", 7, PUTIH, 60)
    c(p, 117, 508.6, "SIMULATOR", 4.6, "#9aa3ae", 36)
    lambang.dc(p, 162.5, 473, 7, PUTIH)
    lambang.ac(p, 171, 473, 7, PUTIH)
    c(p, 180, 475.4, "600V  MAX", 5, PUTIH, 35)
    lambang.bumi(p, 188, 477.5, 10, PUTIH)


# --- Probe ---------------------------------------------------------------

_EMAS = ("#6e4d17", "#ffe7a3", "#d9ab4e", "#7a5519")
_WARNA = {"merah": ("#6d090e", "#cf1f27", "#e5383b", "#ffb0a6", "#930d14"),
          "hitam": ("#050607", "#1a1d20", "#24272b", "#7c838b", "#090a0b")}
_KERUCUT = _jalur((-9.5, 35), (-11, 72), (-12, 84), (12, 84), (11, 72), (9.5, 35))
_PINGGIR = g._bulat(QRectF(-20.5, 83, 41, 12), 4)
_GAGANG = _jalur((-13, 94), (-13.4, 156), (-14, 200), (-13, PANJANG - 5), (-11, PANJANG, -4, PANJANG),
                 (4, PANJANG), (11, PANJANG, 13, PANJANG - 5), (14, 200), (13.4, 156), (13, 94))
_SEMUA = _KERUCUT.united(_PINGGIR).united(_GAGANG)


def probe(p, warna, x, y, sudut):
    """(x, y): ujungnya, dalam koordinat meja."""
    besar, (tepi, isi, terang, kilap, gelap) = besar_probe(warna, x), _WARNA[warna]

    def kulit(l):
        return g._gradasi(-l, 0, l, 0, tepi, isi, terang, isi, kilap, isi, gelap)

    for bayangan in (True, False):
        p.save()
        p.translate(x + (7 if bayangan else 0), y + (10 if bayangan else 0))
        p.rotate(sudut)
        p.scale(besar, besar)
        if bayangan:
            g._bayangan(p, _SEMUA, 0, 0, 9, 95)
            p.restore()
            continue
        p.setPen(Qt.NoPen)
        p.setBrush(g._gradasi(-2.8, 0, 2.8, 0, *_EMAS))
        p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(2.7, 5), QPointF(2.7, 23), QPointF(-2.7, 23),
                                 QPointF(-2.7, 5)]))
        p.setBrush(g._gradasi(-5.4, 0, 5.4, 0, *_EMAS))
        p.drawRoundedRect(QRectF(-5.4, 22, 10.8, 14), 1.5, 1.5)
        p.fillPath(_GAGANG, kulit(14))
        p.fillPath(_KERUCUT, kulit(11.5))
        p.setPen(QPen(QColor(0, 0, 0, 110), 1.2))
        p.drawLine(QPointF(-11, 72), QPointF(11, 72))
        for i in range(8):                   # cincin pegangannya
            yy = 100 + i * 7.6
            p.setPen(QPen(QColor(0, 0, 0, 105), 2.2))
            p.drawLine(QPointF(-13, yy), QPointF(13, yy))
            p.setPen(QPen(QColor(255, 255, 255, 45), 1))
            p.drawLine(QPointF(-12, yy + 2.2), QPointF(12, yy + 2.2))
        p.fillPath(_PINGGIR, kulit(20.5))
        p.strokePath(_PINGGIR, QPen(QColor(0, 0, 0, 110), 1))
        p.rotate(90)                         # tulisan timbul di gagangnya
        for geser, kuas in ((0.9, QColor(0, 0, 0, 90)), (0, QColor(kilap))):
            p.setOpacity(1.0 if geser else 0.4 if warna == "merah" else 0.22)
            lambang.logo(p, 238 + geser, 7.5 + geser, 12.5, kuas)
        p.restore()


def kabel(p, warna, pose):
    """Kabelnya keluar dari dasar tempat probe. Selama probenya tersimpan, kabelnya di dalam."""
    if abs(pose[0] - SIMPAN[warna][0]) < 1:
        return
    g.kabel(p, warna, pose, SIMPAN[warna], LACI.bottom() - 6, panjang_probe(warna, pose[0]))


# --- Sakelar putar -------------------------------------------------------

def kenop(p, sudut):
    """Piringan bergerigi dengan gagang melintang yang menunjuk posisinya."""
    p.save()
    p.translate(KENOP)
    p.scale(R_KENOP / 78, R_KENOP / 78)
    nol = QPointF(0, 0)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0a0c0e"))            # celah di sekelilingnya
    p.drawEllipse(nol, 82, 82)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(170, 182, 200, 130), 1.2))
    p.drawArc(QRectF(-83, -83, 166, 166), -75 * 16, 100 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(g._gradasi(-55, -60, 55, 60, "#59616c", "#3a4049", "#1c2025"))
    p.drawEllipse(nol, 78, 78)
    p.save()
    p.rotate(sudut)
    p.setPen(QPen(QColor("#0a0c0e"), 2.6, Qt.SolidLine, Qt.FlatCap))
    for i in range(44):
        a = math.radians(i * 360 / 44)
        s, c = math.sin(a), math.cos(a)
        p.drawLine(QPointF(72 * s, 72 * c), QPointF(78.5 * s, 78.5 * c))
    p.restore()
    p.setPen(QPen(QColor(200, 212, 230, 60), 1))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-71, -71, 142, 142), 80 * 16, 130 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(g._gradasi(-45, -50, 45, 50, "#050607", "#0f1215", "#2b3037"))        # alur melingkar
    p.drawEllipse(nol, 67, 67)
    p.setBrush(g._gradasi(-40, -45, 40, 45, "#262b31", "#333941", "#454c56"))        # cekungannya
    p.drawEllipse(nol, 55, 55)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(200, 212, 230, 80), 1.1))
    p.drawArc(QRectF(-55, -55, 110, 110), -80 * 16, 100 * 16)
    p.rotate(sudut)
    p.setPen(Qt.NoPen)
    sisi = _jalur((10, -78), (19, -70), (24, 74), (12, 83))                          # sisi yang gelap
    p.fillPath(sisi, g._gradasi(8, 0, 25, 0, "#0b0d10", "#16191d"))
    p.fillPath(sisi.translated(5, 2), QColor(0, 0, 0, 90))
    p.fillPath(sisi, g._gradasi(8, 0, 25, 0, "#0b0d10", "#1b1f24"))
    atas = _jalur((-9, -80), (-9, -83, -5, -83), (9, -83), (12, -83, 12, -79), (14, 78),
                  (13, 86, 0, 86), (-13, 86, -14, 78))
    p.fillPath(atas, g._gradasi(-14, 0, 14, 0, "#59616c", "#454c56", "#383e47"))
    p.strokePath(atas, QPen(QColor(8, 10, 12, 200), 1))
    p.setPen(QPen(QColor("#dfe5ec"), 1.3, Qt.SolidLine, Qt.RoundCap))                # tepi yang terang
    p.drawLine(QPointF(-8.6, -78), QPointF(-13.2, 77))
    for x in (-3.4, 3.4):                                                            # takik penunjuknya
        p.setPen(QPen(QColor("#0b0d10"), 3.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x, -78), QPointF(x, -65))
        p.setPen(QPen(QColor("#c9d1da"), 1, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x + 1.6, -78), QPointF(x + 1.6, -65))
    p.restore()


__all__ = ("LAYAR", "bodi", "kabel", "kenop", "probe")
