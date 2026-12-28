"""Teka-teki, tombol unduh, dan ubin alat untuk README. Dipanggil oleh ambil_gambar.py.

Ukurannya dua kali ukuran tampilnya, supaya tajam di layar berkerapatan ganda. Latarnya gelap dan
sudutnya tembus pandang, jadi cocok di tema terang maupun gelap GitHub.
"""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter,
                         QPainterPath, QPen, QRadialGradient)
from PyQt5.QtTest import QTest

import potret
import terjemah

TEBAK = {"id": ("“Suaranya hilang.”", "Semua komponennya tampak utuh, tetapi satu di antaranya rusak. "
                "Yang mana?"),
         "en": ("“The sound is gone.”", "Every component looks fine, but one of them is broken. "
                "Which one?")}
UNDUH = {"id": "Unduh untuk Windows", "en": "Download for Windows"}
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


def _label(p, titik, geser, tulisan, warna):
    """Hasil ukur di dekat titiknya, dihubungkan dengan garis."""
    huruf = _huruf(30, True)
    lebar = QFontMetricsF(huruf).horizontalAdvance(tulisan) + 26
    k = QRectF(0, 0, lebar, 51)
    k.moveCenter(titik + QPointF(*geser))
    p.setPen(QPen(QColor(warna), 4))
    p.drawLine(k.center(), titik)
    p.setBrush(QColor("white"))
    p.drawEllipse(titik, 8, 8)
    p.setPen(QPen(QColor("white"), 3))
    p.setBrush(QColor(warna))
    p.drawRoundedRect(k, 11, 11)
    p.setFont(huruf)
    p.drawText(k, Qt.AlignCenter, tulisan)


def tebak(s):
    """Papan rakit penguat yang kapasitor masukannya putus, dengan empat hasil ukurnya."""
    j, h = s.buka("lab", "kasus")
    h.mulai(s.modul("lab", "kasus_lab").PENGUAT, (0, "putus"))
    QTest.qWait(1100)
    meja, letak = j.alat.scope, s.modul("lab", "tata_papan").letak
    foto = QImage(meja.width() * 2, meja.height() * 2, QImage.Format_ARGB32_Premultiplied)
    foto.setDevicePixelRatio(2)
    meja.render(foto)
    foto.setDevicePixelRatio(1)
    kepala, batas = 250, 880                 # tinggi judulnya, dan tepi atas papan rakit
    g, p = _kanvas(foto.width(), kepala + foto.height() - batas, 32)
    p.fillRect(g.rect(), QColor("#14232b"))
    p.drawImage(0, kepala, foto.copy(0, batas, foto.width(), foto.height() - batas))
    for tulisan, huruf, warna, y in zip(TEBAK[terjemah.aktif], (_huruf(84, True), _huruf(38)),
                                        ("white", "#bcd3da"), (118, 190)):
        p.setFont(huruf)
        p.setPen(QColor(warna))
        p.drawText(QPointF(66, y), tulisan)
    for nama, volt, geser in (("B2", "1,5 V", (150, 84)), ("A4", "4,8 V", (0, -108)),
                              ("C4", "0,89 V", (190, 20)), ("A6", "0 V", (150, -70))):
        x, y = letak(nama)
        titik = QPointF(x * meja._skala + meja._geser.x(), y * meja._skala + meja._geser.y()) * 2
        volt = volt if terjemah.aktif == "id" else volt.replace(",", ".")
        _label(p, titik + QPointF(0, kepala - batas), geser, f"{nama}  {volt}",
               "#c4422b" if nama == "A6" else "#0b5cad")
    p.end()
    s.simpan("tebak", g)


def unduh(s):
    w, h = 600, 116
    g, p = _kanvas(w, h, 24)
    p.fillRect(g.rect(), _gradasi(QPointF(0, 0), QPointF(0, h), "#1473d0", "#0b5cad"))
    tulisan, huruf = UNDUH[terjemah.aktif], _huruf(42, True)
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
