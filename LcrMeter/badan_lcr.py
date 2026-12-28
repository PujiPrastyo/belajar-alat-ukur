"""Badan DE-5000 dan letak bagian-bagiannya, diukur dari foto alat aslinya yang selebar 333 piksel.

bodi() menggambar dalam satuan foto itu. titik() dan kotak() mengubahnya ke satuan meja.
"""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QFontMetricsF, QPainterPath, QPen, QPolygonF

from kuas import bayangan, bulat, gradasi, lingkaran, tekstur

SKALA, KIRI, ATAS = 664 / 611, 33.0, 12.0            # alatnya di foto: x 6 sampai 315, y 6 sampai 617


def titik(x, y):
    return QPointF(KIRI + (x - 6) * SKALA, ATAS + (y - 6) * SKALA)


def kotak(x0, y0, x1, y1):
    return QRectF(titik(x0, y0), titik(x1, y1))


BODI, LAYAR = kotak(6, 6, 315, 617), kotak(63, 57, 262, 194)
SLOT = kotak(68.5, 482.5, 252.5, 493.5)
JACK = {n: (titik(x, 554.5).x(), titik(x, 554.5).y()) for n, x in (("GUARD", 97), ("-", 160),
                                                                 ("+", 223))}
# Tombol: nama -> (x, y) di foto, tulisannya, dan selebar apa tulisan itu di foto.
_TOMBOL = {"POWER": (91, 241, "POWER", 45)}
for _baris, _isi in ((288.7, (("LCR", "LCR AUTO", 59), ("FREQ", "FREQ", 33), ("LAMPU", "", 0))),
                     (335.8, (("SORTING", "SORTING", 55), ("PC", "PC ▲", 28.5), ("CAL", "CAL", 23))),
                     (383, (("DQ", "D/Q/ESR/θ", 66), ("SETUP", "SETUP", 40),
                            ("SERPAL", "SER/PAL", 52))),
                     (430, (("ENTER", "ENTER", 39.5), ("REL", "REL %", 34.5),
                            ("HOLD", "HOLD", 33)))):
    for _x, (_nama, _tulis, _lebar) in zip((91, 159, 226), _isi):
        _TOMBOL[_nama] = (_x, _baris, _tulis, _lebar)
TOMBOL = {n: (titik(x, y).x(), titik(x, y).y(), isi) for n, (x, y, isi, _) in _TOMBOL.items()}
UKURAN_TOMBOL = (46 * SKALA, 26 * SKALA)
HITAM = QColor("#1d1b16")                            # tinta di panel kuningnya


def _jalur(awal, *langkah):
    """Setiap langkah: (x, y) garis lurus, (cx, cy, x, y) lengkung, atau enam angka lengkung kubik."""
    j = QPainterPath(QPointF(*awal))
    for x in langkah:
        (j.lineTo if len(x) == 2 else j.quadTo if len(x) == 4 else j.cubicTo)(*x)
    j.closeSubpath()
    return j


# Pinggangnya ramping di dekat baris tombol paling bawah.
BADAN = _jalur(
    (56, 7), (60, 9.5), (120, 5, 200, 5, 261, 9.5), (265, 7), (302, 8, 308, 40),
    (319, 105, 315, 150), (310, 215, 303, 300), (298, 370, 297, 450), (298, 505, 296, 560),
    (294, 607, 262, 613), (236, 617.5), (231, 614.5), (200, 617.5, 121, 617.5, 90, 614.5),
    (85, 617.5), (59, 613), (27, 607, 25, 560), (23, 505, 24, 450), (23, 370, 18, 300),
    (11, 215, 6, 150), (2, 105, 13, 40), (19, 8, 56, 7))
MUKA = _jalur(
    (66, 27.5), (110, 24.5, 211, 24.5, 255, 27.5), (280, 30, 284.5, 50), (289, 120, 283, 205),
    (277, 290, 275.5, 340), (275.5, 390, 277.5, 455), (278, 510, 275, 560), (272, 588, 246, 593.5),
    (200, 598.5, 121, 598.5, 75, 593.5), (49, 588, 46, 560), (43, 510, 43.5, 455),
    (45.5, 390, 45.5, 340), (44, 290, 38, 205), (32, 120, 36.5, 50), (41, 30, 66, 27.5))


def cetak(p, x, dasar, isi, tinggi, warna, lebar=0.0, rata="tengah", huruf="Arial", tebal=True):
    """Tulisan setinggi huruf besarnya, dan jika perlu dilebarkan supaya selebar di fotonya."""
    h = QFont(huruf)
    h.setPixelSize(60)
    h.setBold(tebal)
    jalur = QPainterPath()
    jalur.addText(0, 0, h, isi)
    tegak = tinggi / QFontMetricsF(h).capHeight()
    datar = lebar / jalur.boundingRect().width() if lebar else tegak
    p.save()
    p.translate(x, dasar)
    p.scale(datar, tegak)
    kiri, luas = jalur.boundingRect().left(), jalur.boundingRect().width()
    p.translate(-kiri - luas * {"kiri": 0, "tengah": 0.5, "kanan": 1}[rata], 0)
    p.fillPath(jalur, QColor(warna))
    p.restore()


def bodi(p):
    p.save()
    p.translate(KIRI - 6 * SKALA, ATAS - 6 * SKALA)
    p.scale(SKALA, SKALA)
    bayangan(p, BADAN, 5, 11, 19, 130)
    p.fillPath(BADAN, gradasi(6, 0, 315, 0, "#3c4c59", "#202d37", "#1b252e", "#19232b", "#283544",
                              "#394860", "#1f2934"))
    tekstur(p, BADAN, 0.35)
    p.save()
    p.setClipPath(BADAN, Qt.IntersectClip)
    for x, warna in ((3.2, "#aab5b5"), (-3, "#556885")):              # tepi yang terkena cahaya
        p.strokePath(BADAN.translated(x, 0), QPen(QColor(warna), 0.9))
    p.fillRect(QRectF(0, 0, 330, 24), gradasi(0, 5, 0, 24, QColor(150, 170, 190, 70),
                                              QColor(150, 170, 190, 0)))
    p.fillRect(QRectF(0, 596, 330, 24), gradasi(0, 596, 0, 618, QColor(0, 0, 0, 0),
                                                QColor(0, 0, 0, 120)))
    p.setPen(QPen(QColor(0, 0, 0, 120), 1.1))                         # lekuk di keempat sudutnya
    for x, y, k in ((58, 7, 1), (263, 7, 1), (87, 617, -1), (234, 617, -1)):
        p.drawLine(QPointF(x, y), QPointF(x + (2 if x < 160 else -2), y + 14 * k))
    p.restore()
    p.strokePath(MUKA, QPen(QColor("#07090b"), 4.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.strokePath(MUKA, QPen(QColor(120, 140, 160, 60), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.strokePath(MUKA, QPen(QColor("#07090b"), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.fillPath(MUKA, gradasi(44, 210, 277, 598, "#f0dd00", "#f9ea12", "#f3e200"))
    atas = QPainterPath()
    atas.addRect(QRectF(20, 10, 290, 199.5))
    p.fillPath(MUKA.intersected(atas), gradasi(0, 24, 0, 209, "#15171a", "#0b0c0e"))
    _panel_hitam(p)
    _panel_kuning(p)
    p.restore()


def _panel_hitam(p):
    putih = "#f3f5f6"
    cetak(p, 66, 50.2, "DER", 12, putih, 32.5, "kiri", "Arial Black", False)
    cetak(p, 106, 50.2, "EE", 12, putih, 17.5, "kiri", "Arial Black", False)
    p.setPen(QPen(QColor("#0f1113"), 1))                              # belahan khas huruf logonya
    for x0, x1 in ((65.5, 75), (78, 86), (105.5, 113), (114.5, 123.5)):
        p.drawLine(QPointF(x0, 42), QPointF(x1, 40.6))
    cetak(p, 147, 50.6, "LCR METER", 7.6, putih, 63, "kiri")
    cetak(p, 261, 50.8, "DE-5000", 7.6, putih, 43.5, "kanan")
    cetak(p, 262, 203.5, "SIMULATOR", 3.8, "#6d757c", 30, "kanan", tebal=False)
    p.fillPath(bulat(QRectF(61.6, 55.6, 201.8, 139.8), 3), QColor("#000000"))


def _panel_kuning(p):
    for x, y, isi, lebar in _TOMBOL.values():
        if isi:
            cetak(p, x + (3 if isi.startswith("D/") else 0), y - 15.5, isi, 8.2, HITAM, lebar)
    p.setPen(QPen(HITAM, 1.1, Qt.SolidLine, Qt.RoundCap))             # lambang lampu
    p.save()
    p.translate(226, 267)
    for _ in range(8):
        p.drawLine(QPointF(0, -4), QPointF(0, -6.2))
        p.rotate(45)
    p.restore()
    p.fillPath(lingkaran(QPointF(226, 267), 2.7), HITAM)
    p.setPen(Qt.NoPen)
    p.setBrush(HITAM)
    for a, b, c in (((58.6, 383), (65, 379.4), (65, 386.6)),
                    ((259.2, 383), (252.8, 379.4), (252.8, 386.6)),
                    ((159, 453.4), (155.2, 446.8), (162.8, 446.8))):
        p.drawPolygon(QPolygonF([QPointF(*a), QPointF(*b), QPointF(*c)]))
    p.fillPath(bulat(QRectF(68.5, 482.5, 184, 11), 4), QColor("#39414a"))
    for x, warna in ((71, "#16191d"), (134, "#6e5f4d"), (197, "#77674f")):
        p.fillPath(bulat(QRectF(x, 485.2, 53.5, 5.8), 1), QColor("#0c0d0f"))
        p.fillRect(QRectF(x + 1, 487.6, 47, 1), QColor(warna))
    for y in (473.5, 583.8):
        cetak(p, 96, y + 3.2, "GUARD", 8.4, HITAM, 43)
        p.fillRect(QRectF(154.2, y - 1, 10, 2.1), HITAM)
        p.fillRect(QRectF(218.2, y - 1, 10, 2.1), HITAM)
        p.fillRect(QRectF(222.15, y - 5, 2.1, 10.1), HITAM)
    p.setBrush(Qt.NoBrush)
    for u, tebal in ((1.0, 0.9), (0.68, 0.8)):                        # segitiga bergaris ganda
        p.setPen(QPen(HITAM, tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolygon(QPolygonF([QPointF(70 + i * u, 512.6 + j * u) for i, j in (
            (-10, 5), (10, 5), (0, -11.4))]))
    cetak(p, 70, 514.6, "!", 6.4, HITAM)
    cetak(p, 82, 515.6, "Discharge Capacitor Before Test", 7.4, HITAM, 169, "kiri")
    for x in (97, 160, 223):
        c = QPointF(x, 554.5)
        p.fillPath(lingkaran(c, 17.4), gradasi(x - 12, 540, x + 12, 569, "#5b6470", "#2b3138"))
        p.fillPath(lingkaran(c, 15.2), gradasi(x - 10, 541, x + 10, 568, "#050607", "#121518"))
        if x == 223:
            p.fillPath(lingkaran(c, 10.6), gradasi(x - 8, 545, x + 8, 563, "#e2393c", "#a81a20"))
            p.fillPath(lingkaran(c, 6), QColor("#120708"))
            continue
        p.fillPath(lingkaran(c, 9.6), QColor("#0b0d0f"))
        p.setPen(QPen(QColor(150, 165, 180, 150), 1.1, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(x - 9, 545.5, 18, 18), -20 * 16, 85 * 16)


def tombol(p, nama, ditekan=False):
    x, y, _, _ = _TOMBOL[nama]
    p.save()
    p.translate(titik(x, y))
    p.scale(SKALA, SKALA)
    p.fillPath(bulat(QRectF(-23, -13, 46, 26), 7), gradasi(0, -13, 0, 13, "#45413a", "#2f2c28"))
    muka = QRectF(-19.6, -10, 39.2, 20)
    if ditekan:
        muka = muka.adjusted(0.8, 0.8, -0.8, -0.4)
    warna = ("#e8541a", "#f0733a", "#f08a55") if nama == "POWER" else ("#a7a7a8", "#c6c6c7", "#dedede")
    p.fillPath(bulat(muka, 4), QColor(255, 255, 255, 90 if ditekan else 170))
    if ditekan:
        warna = [QColor(w).darker(118) for w in warna]
    p.fillPath(bulat(muka.adjusted(0.9, 0.9, -0.9, -0.9), 3.4),
               gradasi(muka.left(), 0, muka.right(), 0, *warna))
    p.restore()
