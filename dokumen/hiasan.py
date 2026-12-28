"""Banner, tombol unduh, dan ubin alat untuk README. Dipanggil oleh ambil_gambar.py.

Ukurannya dua kali ukuran tampilnya, supaya tajam di layar berkerapatan ganda. Latarnya gelap dan
sudutnya tembus pandang, jadi cocok di tema terang maupun gelap GitHub.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter,
                         QPainterPath, QPen, QRadialGradient)

import potret

NAMA = "Belajar Alat Ukur"
AJAKAN = ("Berlatih memakai alat ukur elektronik", "sebelum memegang yang asli.")
UBIN = {"multimeter": "Multimeter analog", "digital": "Multimeter digital", "lcr": "LCR meter",
        "osiloskop": "Osiloskop", "logika": "Logic analyzer", "pembangkit": "Pembangkit fungsi",
        "catudaya": "Catu daya", "lab": "Meja lab"}
# Ubin di README: (cahaya, latar atas, latar bawah).
WARNA_UBIN = {"multimeter": ("#ff9d94", "#4a2b2c", "#33201f"),
              "digital": ("#ffb67a", "#4b3220", "#332216"), "lcr": ("#ff9dc8", "#4a2438", "#331b28"),
              "osiloskop": ("#f5c95f", "#463a1c", "#302813"),
              "logika": ("#9cc3ff", "#22375a", "#1a2940"),
              "pembangkit": ("#7edca5", "#21422f", "#182e21"),
              "catudaya": ("#c3aef7", "#382f55", "#27213a"), "lab": ("#7fd3e8", "#1d424e", "#152e37")}


def _kanvas(lebar, tinggi, sudut):
    g = QImage(lebar, tinggi, QImage.Format_ARGB32_Premultiplied)
    g.fill(Qt.transparent)
    p = QPainter(g)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                     | QPainter.SmoothPixmapTransform)
    bentuk = QPainterPath()
    bentuk.addRoundedRect(QRectF(g.rect()), sudut, sudut)
    p.setClipPath(bentuk)
    return g, p


def _gradasi(awal, akhir, *warna):
    g = QLinearGradient(awal, akhir)
    for i, w in enumerate(warna):
        g.setColorAt(i / (len(warna) - 1), QColor(w))
    return g


def _huruf(ukuran, tebal=False):
    h = QFont("Bahnschrift" if tebal else "Segoe UI")
    h.setPixelSize(ukuran)
    h.setWeight(QFont.DemiBold if tebal else QFont.Normal)
    return h


def _alat(s, p, kunci, tengah, tinggi=None, lebar=None):
    """Gambar alatnya seperti di kartu Beranda, dipusatkan di satu titik."""
    citra = potret.ambil(kunci, s.w.alat[kunci].pemuat.ambil)
    skala = tinggi / citra.height() if tinggi else lebar / citra.width()
    w, h = citra.width() * skala, citra.height() * skala
    halus = citra.scaled(round(w), round(h), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    p.drawImage(QPointF(tengah[0] - w / 2, tengah[1] - h / 2), halus)


def spanduk(s):
    """Layar osiloskop seperti di Beranda, dengan nama aplikasinya dan empat alat."""
    w, h = 1646, 460
    g, p = _kanvas(w, h, 32)
    p.fillRect(g.rect(), _gradasi(QPointF(0, 0), QPointF(w, h), "#0c2f3a", "#0f4552", "#0b2a35"))
    cahaya = QRadialGradient(QPointF(w * 0.74, h * 0.45), w * 0.4)
    cahaya.setColorAt(0, QColor(70, 190, 205, 80))
    cahaya.setColorAt(1, QColor(70, 190, 205, 0))
    p.fillRect(g.rect(), cahaya)
    langkah = h / 6
    for i in range(int(w / langkah) + 1):
        x = w - i * langkah
        p.setPen(QPen(QColor(190, 235, 240, round(40 * max(0, x / w - 0.35) / 0.65)), 2))
        p.drawLine(QPointF(x, 0), QPointF(x, h))
        for k in range(1, 6):
            p.drawLine(QPointF(x, k * langkah), QPointF(x + langkah, k * langkah))
    jalur = QPainterPath()
    for i in range(400):
        x = w * (0.36 + 0.64 * i / 399)
        y = h * 0.5 - 118 * math.sin(x / 92)
        jalur.moveTo(x, y) if not i else jalur.lineTo(x, y)
    for tebal, pekat in ((16, 46), (5, 255)):
        warna = _gradasi(QPointF(w * 0.36, 0), QPointF(w, 0), "#ff8d82", "#ff8d82")
        for letak, bagian in ((0, 0), (0.25, 1), (1, 1)):
            warna.setColorAt(letak, QColor(255, 141, 130, round(pekat * bagian)))
        p.strokePath(jalur, QPen(warna, tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for kunci, tengah, ukuran in (("osiloskop", (1330, 158), {"lebar": 430}),
                                  ("multimeter", (1040, 236), {"tinggi": 396}),
                                  ("logika", (1500, 338), {"lebar": 230}),
                                  ("lcr", (1290, 288), {"tinggi": 330})):
        _alat(s, p, kunci, tengah, **ukuran)
    p.setPen(QColor("white"))
    p.setFont(_huruf(88, True))
    p.drawText(QPointF(72, 212), NAMA)
    p.setPen(QColor("#d5e9ec"))
    p.setFont(_huruf(37))
    for i, baris in enumerate(AJAKAN):
        p.drawText(QPointF(76, 284 + i * 52), baris)
    p.end()
    s.simpan("spanduk", g)


def unduh(s):
    w, h = 600, 116
    g, p = _kanvas(w, h, 24)
    p.fillRect(g.rect(), _gradasi(QPointF(0, 0), QPointF(0, h), "#1473d0", "#0b5cad"))
    tulisan, huruf = "Unduh untuk Windows", _huruf(42, True)
    lebar = QFontMetricsF(huruf).horizontalAdvance(tulisan)
    x, y = (w - lebar - 68) / 2, h / 2
    p.setPen(QPen(QColor("white"), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for garis in (((22, -24), (22, 10)), ((8, -3), (22, 11)), ((36, -3), (22, 11)),
                  ((3, 25), (41, 25))):
        p.drawLine(*(QPointF(x + a, y + b) for a, b in garis))
    p.setFont(huruf)
    p.drawText(QRectF(x + 68, 0, lebar + 4, h), Qt.AlignVCenter | Qt.AlignLeft, tulisan)
    p.end()
    s.simpan("unduh", g)


def ubin(s):
    """Satu ubin untuk setiap alat, dengan warnanya di Beranda."""
    for kunci in UBIN:
        w, h = 400, 340
        g, p = _kanvas(w, h, 28)
        terang, atas, bawah = WARNA_UBIN[kunci]
        p.fillRect(g.rect(), _gradasi(QPointF(0, 0), QPointF(0, h), atas, bawah))
        cahaya, warna = QRadialGradient(QPointF(w / 2, h * 0.46), w * 0.5), QColor(terang)
        for letak, pekat in ((0, 70), (1, 0)):
            warna.setAlpha(pekat)
            cahaya.setColorAt(letak, warna)
        p.fillRect(g.rect(), cahaya)
        citra = potret.ambil(kunci, s.w.alat[kunci].pemuat.ambil)
        if kunci == "lab":                   # papannya dari dekat, dipotong oleh tepi ubin
            _alat(s, p, kunci, (430, h / 2 + 4), lebar=780)
        else:
            muat = min(296 / citra.height(), 348 / citra.width())
            _alat(s, p, kunci, (w / 2 + 4, h / 2 + 4), tinggi=citra.height() * muat)
        p.end()
        s.simpan(f"ubin-{kunci}", g)
