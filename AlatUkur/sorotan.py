"""Ajakan utama di beranda: layar osiloskop dengan gelombang yang bergerak pelan."""

import math

from PyQt5.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                         QRadialGradient)
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

GAYA = """
QLabel { background: transparent; color: white; font-family: "Segoe UI"; font-size: 14px; }
#salam { color: #a9d3da; }
#ajakan { font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; font-size: 34px; }
#rinci { color: #d5e9ec; font-size: 15px; }
QPushButton { font-family: "Segoe UI"; font-size: 15px; border-radius: 10px; padding: 10px 20px; }
#utama { background: white; color: #0c3540; font-weight: bold; border: 1px solid white; }
#utama:hover { background: #dff3f6; border-color: #dff3f6; }
#kedua { background: rgba(255, 255, 255, 26); color: white; border: 1px solid #5d8d97; }
#kedua:hover { background: rgba(255, 255, 255, 52); }
#cari { background: rgba(10, 34, 42, 150); color: #d5e9ec; border: 1px solid #5d8d97;
        font-size: 14px; padding: 6px 14px; }
#cari:hover { background: rgba(255, 255, 255, 40); }
QPushButton:focus { border: 2px solid #ffd45c; }
"""
SUDUT = 20


class Sorotan(QWidget):
    def __init__(self, saat_utama, saat_harian, saat_cari):
        super().__init__()
        self.setStyleSheet(GAYA)
        self.setMinimumHeight(204)
        self.setMaximumHeight(320)
        self.warna, self.bergerak, self._latar = QColor("#ffd45c"), True, None
        self._jam = QElapsedTimer()
        self._jam.start()
        self._detak = QTimer(self, interval=40)
        self._detak.timeout.connect(self._maju)
        self.salam, self.judul = QLabel(objectName="salam"), QLabel(objectName="ajakan")
        self.rinci = QLabel(objectName="rinci")
        self.judul.setWordWrap(True)
        self.rinci.setWordWrap(True)
        self.utama, self.kedua = QPushButton(objectName="utama"), QPushButton(objectName="kedua")
        self.cari = QPushButton("Cari materi   Ctrl+K", objectName="cari")
        for t, saat in ((self.utama, saat_utama), (self.kedua, saat_harian), (self.cari, saat_cari)):
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, saat=saat: saat())
        isi = QVBoxLayout(self)
        isi.setContentsMargins(30, 20, 30, 24)
        isi.setSpacing(4)
        atas = QHBoxLayout()
        atas.addWidget(self.salam, 1)
        atas.addWidget(self.cari)
        isi.addLayout(atas)
        isi.addStretch(2)
        isi.addWidget(self.judul)
        isi.addWidget(self.rinci)
        isi.addStretch(3)
        baris = QHBoxLayout()
        baris.setSpacing(10)
        baris.addWidget(self.utama)
        baris.addWidget(self.kedua)
        baris.addStretch()
        isi.addLayout(baris)

    def atur(self, salam, ajakan, harian, warna):
        """harian: tulisan tombol kedua, "" jika tidak perlu. warna: gelombangnya."""
        self.salam.setText(salam)
        self.judul.setText(ajakan.judul)
        self.rinci.setText(ajakan.uraian)
        self.utama.setText(ajakan.tombol)
        self.kedua.setText(harian)
        self.kedua.setVisible(bool(harian))
        self.warna = QColor(warna)
        self.update()

    def atur_gerak(self, nyala):
        self.bergerak = nyala
        self._atur_detak()

    def _atur_detak(self):
        if self.bergerak and self.isVisible():
            self._detak.start()
        else:
            self._detak.stop()

    def showEvent(self, kejadian):
        super().showEvent(kejadian)
        self._atur_detak()

    def hideEvent(self, kejadian):
        super().hideEvent(kejadian)
        self._atur_detak()

    def _maju(self):
        if self.window().isActiveWindow():           # diam saat jendelanya tidak dipakai
            self.update(self._layar().toAlignedRect())

    # --- Gambar ----------------------------------------------------------

    def _layar(self):
        """Bagian kanan yang ditempati gelombang."""
        return QRectF(self.width() * 0.34, 0, self.width() * 0.66, self.height())

    def resizeEvent(self, _):
        self._latar = None

    def _buat_latar(self):
        rasio = self.devicePixelRatioF()
        peta = QPixmap(self.size() * rasio)
        peta.setDevicePixelRatio(rasio)
        peta.fill(Qt.transparent)
        p = QPainter(peta)
        p.setRenderHint(QPainter.Antialiasing)
        kotak = QRectF(self.rect())
        bentuk = QPainterPath()
        bentuk.addRoundedRect(kotak, SUDUT, SUDUT)
        dasar = QLinearGradient(kotak.topLeft(), kotak.bottomRight())
        dasar.setColorAt(0, QColor("#0c2f3a"))
        dasar.setColorAt(0.55, QColor("#0f4552"))
        dasar.setColorAt(1, QColor("#0b2a35"))
        p.fillPath(bentuk, dasar)
        p.setClipPath(bentuk)
        cahaya = QRadialGradient(QPointF(kotak.width() * 0.78, kotak.height() * 0.45),
                                 kotak.width() * 0.42)
        cahaya.setColorAt(0, QColor(70, 190, 205, 66))
        cahaya.setColorAt(1, QColor(70, 190, 205, 0))
        p.fillRect(kotak, cahaya)
        layar, langkah = self._layar(), self.height() / 6     # kisi seperti layar osiloskop
        for i in range(int(layar.width() / langkah) + 2):
            x = kotak.right() - i * langkah
            p.setPen(QPen(QColor(190, 235, 240, self._pudar(x, 34)), 1))
            p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
        for i in range(1, 6):
            y, tepi = i * langkah, QLinearGradient(layar.topLeft(), layar.topRight())
            tepi.setColorAt(0, QColor(190, 235, 240, 0))
            tepi.setColorAt(0.5, QColor(190, 235, 240, 60 if i == 3 else 34))
            tepi.setColorAt(1, QColor(190, 235, 240, 60 if i == 3 else 34))
            p.setPen(QPen(tepi, 1))
            p.drawLine(QPointF(layar.left(), y), QPointF(layar.right(), y))
        p.end()
        return peta

    def _pudar(self, x, penuh):
        """Makin ke kiri makin tipis, supaya tulisannya tetap mudah dibaca."""
        layar = self._layar()
        return round(penuh * min(max((x - layar.left()) / (layar.width() * 0.45), 0.0), 1.0))

    def paintEvent(self, _):
        if self._latar is None:
            self._latar = self._buat_latar()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.drawPixmap(0, 0, self._latar)
        layar, t = self._layar(), self._jam.elapsed() / 1000 if self.bergerak else 0.0
        tengah, tinggi = self.height() / 2, min(self.height() * 0.27, 72)
        jalur = None
        for i in range(91):
            x = layar.left() + layar.width() * i / 90
            fase = x / 58 - 1.15 * t
            y = tengah - tinggi * (math.sin(fase) + 0.24 * math.sin(3 * fase + 0.5 * t)) * (
                0.82 + 0.18 * math.sin(x / 260 + 0.45 * t))
            if jalur is None:
                jalur = QPainterPath(QPointF(x, y))
            else:
                jalur.lineTo(x, y)
        for lebar, pekat in ((8, 44), (2.4, 255)):       # pendarnya, lalu garisnya
            warna = QLinearGradient(layar.topLeft(), layar.topRight())
            for letak, bagian in ((0, 0.0), (0.22, 0.10), (0.5, 1.0), (1, 1.0)):
                c = QColor(self.warna)
                c.setAlpha(round(pekat * bagian))
                warna.setColorAt(letak, c)
            p.strokePath(jalur, QPen(warna, lebar, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
