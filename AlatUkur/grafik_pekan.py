"""Grafik batang tujuh hari terakhir di beranda."""

from PyQt5.QtCore import QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QSizePolicy, QToolTip, QWidget

from pekan import HARI, uraian

BATANG, ATAS, BAWAH = 22, 44, 20     # lebar batang, ruang judul dan angka, ruang nama hari
WARNA = {False: ("#0c7f94", "#12a3bd", "#d5dce1", "#1d2529", "#5a666e"),
         True: ("#3fb3c8", "#7fd3e2", "#434f59", "#e7ecef", "#a3afb7")}


class GrafikPekan(QWidget):
    def __init__(self):
        super().__init__(mouseTracking=True)
        self.daftar, self.gelap, self.sorot = [], False, None
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)

    def sizeHint(self):
        return QSize(336, 100)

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
        batang, terang, garis, tinta, redup = WARNA[self.gelap]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        jumlah = [sum(rinci.values()) for _, rinci in self.daftar]
        puncak = max(jumlah, default=0)
        dasar, langkah = self.height() - BAWAH, self.width() / 7
        self._tulis(p, QRectF(0, 0, self.width(), 16), "Kegiatan per hari", redup, False,
                    Qt.AlignLeft | Qt.AlignVCenter)
        if not puncak:
            self._tulis(p, QRectF(0, 16, self.width(), dasar - 16), "Belum ada latihan minggu ini.",
                        redup, False)
        for i, ((hari, _), n) in enumerate(zip(self.daftar, jumlah)):
            tengah, kini = (i + 0.5) * langkah, i == 6
            if n:
                tinggi = max((dasar - ATAS) * n / puncak, 4)
                kotak = QRectF(tengah - BATANG / 2, dasar - tinggi, BATANG, tinggi)
                p.fillPath(_batang(kotak), QColor(terang if i == self.sorot else batang))
            if n and (kini or i == self.sorot or n == puncak):
                self._tulis(p, QRectF(tengah - 24, dasar - tinggi - 18, 48, 16), str(n), tinta,
                            True)
            self._tulis(p, QRectF(tengah - langkah / 2, dasar + 4, langkah, 16),
                        "Hari ini" if kini else HARI[hari.weekday()][:3], tinta if kini else redup,
                        kini)
        p.setPen(QPen(QColor(garis), 1))
        p.drawLine(QPointF(0, dasar + 0.5), QPointF(self.width(), dasar + 0.5))

    @staticmethod
    def _tulis(p, kotak, teks, warna, tebal, letak=Qt.AlignCenter):
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(12)
        huruf.setBold(tebal)
        p.setFont(huruf)
        p.setPen(QColor(warna))
        p.drawText(kotak, int(letak), teks)


def _batang(kotak):
    """Batang dengan sudut atas membulat dan kaki yang rata."""
    r = min(4.0, kotak.height())
    j = QPainterPath(kotak.bottomLeft())
    j.lineTo(kotak.left(), kotak.top() + r)
    j.quadTo(kotak.topLeft(), QPointF(kotak.left() + r, kotak.top()))
    j.lineTo(kotak.right() - r, kotak.top())
    j.quadTo(kotak.topRight(), QPointF(kotak.right(), kotak.top() + r))
    j.lineTo(kotak.bottomRight())
    j.closeSubpath()
    return j
