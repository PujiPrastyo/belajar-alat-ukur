"""Tulisan dan lambang di badan dan layar CD800a."""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPainterPath, QPen, QPolygonF


def teks(p, x, y, isi, ukuran, warna, rata="kiri", tebal=False, huruf="Arial"):
    """y: garis dasar tulisannya."""
    h = QFont(huruf)
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    h.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(h)
    p.setPen(QColor(warna))
    lebar = p.fontMetrics().horizontalAdvance(isi)
    p.drawText(QPointF(x - {"kiri": 0, "tengah": lebar / 2, "kanan": lebar}[rata], y), isi)


def cetak(p, x, y, isi, tinggi, warna, lebar=0.0, rata="kiri", tebal=False):
    """Tulisan setinggi huruf besarnya, dan jika perlu dilebarkan supaya selebar di fotonya."""
    h = QFont("Arial")
    h.setPixelSize(40)
    h.setBold(tebal)
    h.setHintingPreference(QFont.PreferNoHinting)
    p.save()
    p.setFont(h)
    asli = p.fontMetrics().horizontalAdvance(isi)
    tegak = tinggi / (40 * 0.716)            # tinggi huruf besar Arial
    datar = lebar / asli if lebar else tegak
    p.translate(x - {"kiri": 0, "tengah": 0.5, "kanan": 1}[rata] * asli * datar, y)
    p.scale(datar, tegak)
    p.setPen(QColor(warna))
    p.drawText(QPointF(0, 0), isi)
    p.restore()


def logo(p, x, y, tinggi, warna):
    """Tulisan sanwa dengan huruf persegi yang tebal. (x, y): sudut kiri bawahnya."""
    p.save()
    p.translate(x, y - tinggi)
    p.scale(tinggi / 18 * 0.93, tinggi / 18)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(warna), 4.6, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
    a = ((1.6, 2.3), (12.7, 2.3), (12.7, 15.7), (2.3, 15.7), (2.3, 9.2), (12.7, 9.2))
    geser = 0.0
    for lebar, *garis in (
            (15, ((13.4, 2.3), (2.3, 2.3), (2.3, 9), (12.7, 9), (12.7, 15.7), (1.4, 15.7))),
            (15, a, ((12.7, 9), (12.7, 18))), (15, ((2.3, 18), (2.3, 2.3), (12.7, 2.3), (12.7, 18))),
            (24, ((2.3, 0), (2.3, 15.7), (21.7, 15.7), (21.7, 0)), ((12, 0), (12, 15.7))),
            (15, a, ((12.7, 9), (12.7, 18)))):
        for titik in garis:
            p.drawPolyline(QPolygonF([QPointF(geser + i, j) for i, j in titik]))
        geser += lebar + 2.4
    p.restore()


# --- Lambang: titik kiri tengahnya di (x, y), selebar u ------------------

def dioda(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.09))
    p.setBrush(QColor(warna))
    p.drawLine(QPointF(x, y), QPointF(x + u, y))
    p.drawPolygon(QPolygonF([QPointF(x + u * 0.24, y - u * 0.3), QPointF(x + u * 0.24, y + u * 0.3),
                             QPointF(x + u * 0.68, y)]))
    p.drawLine(QPointF(x + u * 0.74, y - u * 0.32), QPointF(x + u * 0.74, y + u * 0.32))


def bunyi(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(QColor(warna))
    p.drawEllipse(QPointF(x + u * 0.1, y), u * 0.09, u * 0.09)
    p.setBrush(Qt.NoBrush)
    for i in (1, 2, 3):
        r = u * 0.24 * i
        p.drawArc(QRectF(x + u * 0.1 - r, y - r, 2 * r, 2 * r), -38 * 16, 76 * 16)


def kapasitor(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11))
    p.drawLine(QPointF(x, y), QPointF(x + u * 0.38, y))
    p.drawLine(QPointF(x + u * 0.62, y), QPointF(x + u, y))
    for k in (0.38, 0.62):
        p.drawLine(QPointF(x + u * k, y - u * 0.38), QPointF(x + u * k, y + u * 0.38))


def dc(p, x, y, u, warna):
    p.setPen(QPen(QColor(warna), u * 0.11))
    p.drawLine(QPointF(x, y - u * 0.14), QPointF(x + u, y - u * 0.14))
    for i in range(3):
        p.drawLine(QPointF(x + u * 0.37 * i, y + u * 0.16), QPointF(x + u * (0.37 * i + 0.24),
                                                                   y + u * 0.16))


def ac(p, x, y, u, warna):
    jalur = QPainterPath(QPointF(x, y))
    jalur.cubicTo(x + u * 0.25, y - u * 0.5, x + u * 0.25, y - u * 0.5, x + u * 0.5, y)
    jalur.cubicTo(x + u * 0.75, y + u * 0.5, x + u * 0.75, y + u * 0.5, x + u, y)
    p.setBrush(Qt.NoBrush)
    p.strokePath(jalur, QPen(QColor(warna), u * 0.12, Qt.SolidLine, Qt.RoundCap))


def bumi(p, x, y, u, warna):
    """Lambang ground. (x, y): ujung atas garis tegaknya."""
    p.setPen(QPen(QColor(warna), u * 0.12))
    p.drawLine(QPointF(x, y), QPointF(x, y + u * 0.45))
    for i, k in enumerate((0.5, 0.3, 0.12)):
        p.drawLine(QPointF(x - u * k, y + u * (0.45 + 0.22 * i)), QPointF(x + u * k,
                                                                        y + u * (0.45 + 0.22 * i)))


def awas(p, x, y, u, warna, dasar):
    """Segitiga bahaya. (x, y): sudut kiri bawahnya."""
    p.setPen(QPen(QColor(warna), u * 0.06, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor(warna))
    p.drawPolygon(QPolygonF([QPointF(x, y), QPointF(x + u, y), QPointF(x + u / 2, y - u * 0.9)]))
    p.setPen(QPen(QColor(dasar), u * 0.11, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x + u / 2, y - u * 0.6), QPointF(x + u / 2, y - u * 0.3))
    p.drawPoint(QPointF(x + u / 2, y - u * 0.13))


def dua_probe(p, x, y, warna):
    """Gambar probe kecil di badan: lubang mana untuk kabel mana. (x, y): ujung atasnya."""
    p.setPen(QPen(QColor(warna), 1.1, Qt.SolidLine, Qt.FlatCap))
    p.setBrush(QColor(warna))
    p.drawLine(QPointF(x, y), QPointF(x, y + 5))
    p.drawPolygon(QPolygonF([QPointF(x - 1.2, y + 5), QPointF(x + 1.2, y + 5), QPointF(x + 1.7, y + 13),
                             QPointF(x - 1.7, y + 13)]))
    p.drawLine(QPointF(x - 3.2, y + 13.5), QPointF(x + 3.2, y + 13.5))
    p.drawRect(QRectF(x - 1.3, y + 14, 2.6, 24))
    p.setBrush(Qt.NoBrush)
    jalur = QPainterPath(QPointF(x - 1.6, y + 35))
    jalur.lineTo(x - 1.6, y + 44)
    jalur.arcTo(QRectF(x - 1.6, y + 42.4, 3.2, 3.2), 180, 180)
    jalur.lineTo(x + 1.6, y + 35)
    p.strokePath(jalur, QPen(QColor(warna), 1))
