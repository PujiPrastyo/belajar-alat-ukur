"""Grafik batang tujuh hari terakhir di beranda. Batang hari ini memakai warna alatnya."""

from PyQt5.QtCore import QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QPainter
from PyQt5.QtWidgets import QSizePolicy, QToolTip, QWidget

from pekan import HARI, uraian

BATANG, BAWAH = 14, 20                   # lebar batang, dan ruang nama hari
TEMA = {False: (QColor(19, 35, 42, 66), "#13232a", "#51656f"),
        True: (QColor(255, 255, 255, 66), "#f3f6f8", "#a9b6be")}


class GrafikPekan(QWidget):
    def __init__(self):
        super().__init__(mouseTracking=True)
        self.daftar, self.gelap, self.sorot, self.warna = [], False, None, "#d8453b"
        self.ringkas = False                 # jendela sempit: hanya hari ini yang bernama
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(140 if self.ringkas else 196, 82)

    def atur_ringkas(self, ringkas):
        if ringkas != self.ringkas:
            self.ringkas = ringkas
            self.updateGeometry()

    def isi(self, daftar):
        self.daftar, self.sorot = daftar, None
        self.setAccessibleDescription(". ".join(uraian(*x) for x in daftar))
        self.update()

    def di(self, x):
        """Nomor hari pada letak x."""
        i = int(x // (self.width() / 7))
        return i if self.daftar and 0 <= i < 7 else None

    def mouseMoveEvent(self, kejadian):
        i = self.di(kejadian.x())
        if i != self.sorot:
            self.sorot = i
            self.update()
        if i is not None:
            QToolTip.showText(kejadian.globalPos(), uraian(*self.daftar[i]), self)

    def leaveEvent(self, _):
        self.sorot = None
        self.update()

    def paintEvent(self, _):
        batang, tinta, redup = TEMA[self.gelap]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        jumlah = [sum(rinci.values()) for _, rinci in self.daftar]
        puncak, dasar, langkah = max(jumlah, default=0), self.height() - BAWAH, self.width() / 7
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(12)
        for i, ((hari, _), n) in enumerate(zip(self.daftar, jumlah)):
            tengah, kini = (i + 0.5) * langkah, i == 6
            tinggi = max(dasar * n / puncak, 4) if n else 2      # hari kosong tetap terlihat
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.warna if n and (kini or i == self.sorot) else batang))
            p.drawRoundedRect(QRectF(tengah - BATANG / 2, dasar - tinggi, BATANG, tinggi),
                              min(3, tinggi / 2), min(3, tinggi / 2))
            if self.ringkas and not kini:
                continue
            huruf.setBold(kini)
            p.setFont(huruf)
            p.setPen(QColor(tinta if kini else redup))
            p.drawText(QRectF(tengah - 16, dasar + 4, 32, 16), Qt.AlignCenter,
                       HARI[hari.weekday()][:3])
