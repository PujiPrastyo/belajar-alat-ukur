"""Alat bantu menggambar: gradasi, bayangan lembut, tekstur, dan teks."""

import math
import random

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter,
                         QPainterPath, QPen, QPixmap)


def gradasi(x1, y1, x2, y2, *warna):
    g = QLinearGradient(x1, y1, x2, y2)
    for i, w in enumerate(warna):
        g.setColorAt(i / (len(warna) - 1), QColor(w))
    return g


def bulat(kotak, r):
    jalur = QPainterPath()
    jalur.addRoundedRect(kotak, r, r)
    return jalur


def lingkaran(pusat, r):
    jalur = QPainterPath()
    jalur.addEllipse(pusat, r, r)
    return jalur


def alfa(warna, alfa):
    w = QColor(warna)
    w.setAlpha(alfa)
    return w


def teks(p, x, y, isi, ukuran, warna, sudut=0, tebal=False):
    p.save()
    p.translate(x, y)
    p.rotate(sudut)
    huruf = QFont("Segoe UI")
    huruf.setPixelSize(ukuran)
    huruf.setBold(tebal)
    huruf.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(huruf)
    p.setPen(QColor(warna))
    p.drawText(QRectF(-150, -30, 300, 60), Qt.AlignCenter, isi)
    p.restore()


_simpanan_bayangan = {}


def bayangan(p, jalur, dx, dy, sebar, gelap):
    """Bayangan lembut. Hasilnya disimpan karena bentuk yang sama sering dipakai."""
    kotak = jalur.boundingRect().adjusted(-sebar - 2, -sebar - 2, sebar + 2, sebar + 2)
    kunci = (kotak.x(), kotak.y(), kotak.width(), kotak.height(),
             jalur.elementCount(), sebar, gelap)
    peta = _simpanan_bayangan.get(kunci)
    if peta is None:
        peta = QPixmap(math.ceil(kotak.width()), math.ceil(kotak.height()))
        peta.fill(Qt.transparent)
        q = QPainter(peta)
        q.setRenderHint(QPainter.Antialiasing)
        q.translate(-kotak.topLeft())
        # Mode Source: tiap lapisan mengganti yang di bawahnya, bukan menumpuk,
        # sehingga gelapnya naik mulus dari tepi luar ke dalam.
        q.setCompositionMode(QPainter.CompositionMode_Source)
        lapis = max(8, round(sebar * 1.5))
        for i in range(lapis, -1, -1):
            jauh = i / lapis
            warna = QColor(0, 0, 0, round(gelap * (1 - jauh) ** 2))
            q.setPen(QPen(warna, max(0.1, 2 * sebar * jauh), Qt.SolidLine,
                          Qt.RoundCap, Qt.RoundJoin))
            q.setBrush(warna)
            q.drawPath(jalur)
        q.end()
        _simpanan_bayangan[kunci] = peta
    p.drawPixmap(kotak.topLeft() + QPointF(dx, dy), peta)


_bintik = None


def tekstur(p, jalur, kuat=0.5):
    """Bintik halus supaya plastik tidak terlihat rata."""
    global _bintik
    if _bintik is None:
        acak = random.Random(7)
        citra = QImage(160, 160, QImage.Format_ARGB32)
        for y in range(160):
            for x in range(160):
                nada = 255 if acak.random() < 0.5 else 0
                citra.setPixelColor(x, y, QColor(nada, nada, nada, acak.randint(0, 20)))
        _bintik = QPixmap.fromImage(citra)
    p.save()
    p.setClipPath(jalur)
    p.setOpacity(p.opacity() * kuat)
    p.drawTiledPixmap(jalur.boundingRect(), _bintik)
    p.restore()


def tulis(p, x, y, isi, ukuran, warna, tebal=False, lebar=None):
    """Tulisan Arial di tengah titik (x, y). lebar: dirapatkan sampai selebar itu, seperti di foto."""
    huruf = QFont("Arial")
    huruf.setPixelSize(round(ukuran * 4))    # digambar besar lalu diperkecil supaya ukurannya pas
    huruf.setBold(tebal)
    jalur = QPainterPath()
    jalur.addText(0, 0, huruf, isi)
    kotak, tinggi = jalur.boundingRect(), QFontMetricsF(huruf).capHeight()
    p.save()
    p.translate(x, y)
    p.scale(lebar / kotak.width() if lebar else 0.25, 0.25)
    p.translate(-kotak.center().x(), tinggi / 2)
    if not tebal:
        p.strokePath(jalur, QPen(QColor(warna), 1.3))
    p.fillPath(jalur, QColor(warna))
    p.restore()
