"""Jendela PulseView: tombol, jejak kanal, kursor, pemicu, dan pembaca protokol.

Tulisannya sengaja berbahasa Inggris, sama seperti program aslinya.
"""

import math
from bisect import bisect_left, bisect_right

from PyQt5.QtCore import QPoint, QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QPainter, QPen, QPixmap,
                         QPolygonF)
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMenu,
                             QPushButton, QScrollBar, QSpinBox, QToolButton, QVBoxLayout, QWidget)

import gambar_la as gla
import pembaca
from logika import BANYAK, LAJU, PEMICU

KOLOM, PENGGARIS = 62, 28                    # lebar kolom nama, tinggi skala waktu
TINGGI_JEJAK, TINGGI_BACAAN = 31, 21
JARAK_KUNCI = 9                              # kursor menempel ke tepi sinyal sedekat ini (piksel)
WARNA_TANDA = {"bit": "#e9b96e", "start": "#8ae2a0", "stop": "#8ae2a0", "alamat": "#7fe0cf",
               "data": "#b98cf0", "ack": "#e58be0", "nack": "#ff7a6b", "paritas": "#9ec8f5",
               "salah": "#ff5c4d"}
_GAYA = """
#pv { background: #f0efee; border: 1px solid #10151a; }
#pv QWidget { font-family: "Segoe UI"; font-size: 12px; color: #1b1f22; }
#pv #judul_pv { background: #dfe3ee; border-bottom: 1px solid #b9bfcc; padding-left: 9px; }
#pv #tab_pv { background: #ffffff; border: 1px solid #c3c6c9; border-bottom: none;
  border-top-left-radius: 4px; border-top-right-radius: 4px; padding: 3px 14px; }
#pv QToolButton { background: transparent; border: 1px solid transparent; border-radius: 4px;
  padding: 2px; }
#pv QToolButton:hover { background: #dfe6ee; border-color: #b3bfcc; }
#pv QToolButton:checked { background: #cfdcea; border-color: #8aa3bd; }
#pv QToolButton::menu-indicator { image: none; }
#pv QPushButton { background: #fbfbfb; border: 1px solid #b4b8bb; border-radius: 4px;
  padding: 3px 10px; font-weight: normal; min-height: 16px; }
#pv QPushButton:hover { background: #e9f0f7; }
#pv QComboBox, #pv QSpinBox, #pv QLineEdit { background: #ffffff; border: 1px solid #b4b8bb;
  border-radius: 3px; padding: 2px 16px 2px 6px; min-height: 18px; font-weight: normal; }
#pv QComboBox::drop-down { width: 16px; border: none; }
#pv QComboBox QAbstractItemView { background: #ffffff; color: #1b1f22; font-size: 12px;
  selection-background-color: #cfdcea; selection-color: #1b1f22; outline: none; }
#pv #muncul { background: #ececeb; border: 1px solid #8d9296; border-radius: 6px; }
#pv QMenu { background: #ffffff; border: 1px solid #b4b8bb; }
#pv QMenu::item { padding: 5px 22px; } #pv QMenu::item:selected { background: #cfdcea; }
"""


def _teks_waktu(t, langkah=None):
    """0.0015 -> '+1500 µs', mengikuti skala waktunya."""
    acuan = langkah or abs(t) or 1.0
    for kali, satuan in ((1.0, "s"), (1e-3, "ms"), (1e-6, "µs"), (1e-9, "ns")):
        if acuan >= kali * 0.9999:
            break
    x = t / kali
    desimal = 0 if langkah and abs(langkah / kali - round(langkah / kali)) < 1e-6 else 3 if (
        not langkah) else 1
    return f"{x:+.{desimal}f} {satuan}"


def teks_beda(t):
    """Jarak kursor dan kebalikannya: '250.0 µs / 4.000 kHz'"""
    for kali, satuan in ((1.0, "s"), (1e-3, "ms"), (1e-6, "µs"), (1e-9, "ns")):
        if t >= kali * 0.9999:
            break
    if t <= 0:
        return "0 s"
    f = 1 / t
    for k2, s2 in ((1e6, "MHz"), (1e3, "kHz"), (1.0, "Hz")):
        if f >= k2 * 0.9999:
            break
    return f"{t / kali:.4g} {satuan} / {f / k2:.4g} {s2}"


class Jejak(QWidget):
    """Bidang jejaknya: skala waktu di atas, nama kanal di kiri, bacaan protokol di bawah."""

    def __init__(self, pv):
        super().__init__(pv)
        self.pv = pv
        self.kiri, self.per_piksel = 0.0, 1e-3       # detik di tepi kiri, detik per piksel
        self.gulung = 0
        self._pegang = None
        self.setMouseTracking(True)
        self.setMinimumHeight(110)
        self.batang = QScrollBar(Qt.Vertical, self)
        self.batang.valueChanged.connect(self._digulung)

    sesi = property(lambda self: self.pv.sesi)

    # --- Letak -----------------------------------------------------------

    @property
    def lebar(self):
        return max(50, self.width() - KOLOM - 13)

    def x(self, t):
        return KOLOM + (t - self.kiri) / self.per_piksel

    def t(self, x):
        return self.kiri + (x - KOLOM) * self.per_piksel

    def baris(self):
        """[(jenis, isi, y, tinggi)] dari atas ke bawah, sebelum digulung."""
        hasil, y = [], 2
        for i in range(8):
            if i in self.sesi.tampil:
                hasil.append(("kanal", i, y, TINGGI_JEJAK))
                y += TINGGI_JEJAK
        for p in self.sesi.pembaca:
            tinggi = TINGGI_BACAAN * max(1, len(p.baris)) + 4
            hasil.append(("pembaca", p, y, tinggi))
            y += tinggi
        self._tinggi_isi = y + 4
        return hasil

    def resizeEvent(self, _):
        self._atur_batang()

    def _atur_batang(self):
        self.baris()
        ruang = self.height() - PENGGARIS
        self.batang.setGeometry(self.width() - 13, PENGGARIS, 13, ruang)
        self.batang.setRange(0, max(0, self._tinggi_isi - ruang))
        self.batang.setPageStep(max(1, ruang))
        self.batang.setVisible(self._tinggi_isi > ruang)

    def _digulung(self, nilai):
        self.gulung = nilai
        self.pv.tutup()
        self.update()

    def ke_bawah(self):
        """Menampilkan baris terakhir, setelah pembaca ditambahkan."""
        self._atur_batang()
        self.batang.setValue(self.batang.maximum())

    def muat(self):
        """Seluruh rekaman terlihat."""
        r = self.sesi.rekaman
        if r is None:
            self.kiri, self.per_piksel = 0.0, 1e-3
        else:
            self.kiri, self.per_piksel = r.waktu(0), r.lama / self.lebar
        self.update()

    def ke(self, dari, sampai):
        """Menampilkan rentang waktu ini."""
        self.kiri, self.per_piksel = dari, max(1e-10, (sampai - dari) / self.lebar)
        self.update()

    def perbesar(self, kali, x=None):
        x = KOLOM + self.lebar / 2 if x is None else x
        t = self.t(x)
        self.per_piksel = min(100.0, max(2e-10, self.per_piksel / kali))
        self.kiri = t - (x - KOLOM) * self.per_piksel
        self.update()

    # --- Menggambar ------------------------------------------------------

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.fillRect(self.rect(), QColor("#ffffff"))
        baris = self.baris()
        isi = QRectF(KOLOM, PENGGARIS, self.lebar, self.height() - PENGGARIS)
        p.save()
        p.setClipRect(QRectF(0, PENGGARIS, self.width(), self.height() - PENGGARIS))
        for jenis, x, y, tinggi in baris:
            y += PENGGARIS - self.gulung
            if y + tinggi < PENGGARIS or y > self.height():
                continue
            if jenis == "kanal":
                w = QColor(gla.WARNA[x])
                w.setAlpha(20)
                p.fillRect(QRectF(KOLOM, y, self.lebar, tinggi), w)
                p.save()
                p.setClipRect(isi, Qt.IntersectClip)
                self._kanal(p, x, y)
                p.restore()
                self._label(p, y + tinggi / 2, self.sesi.nama[x], gla.WARNA[x])
            else:
                p.fillRect(QRectF(KOLOM, y, self.lebar, tinggi), QColor(76, 175, 80, 22))
                p.save()
                p.setClipRect(isi, Qt.IntersectClip)
                self._pembaca(p, x, y)
                p.restore()
                self._label(p, y + tinggi / 2, x.nama, "#3a9d3f")
        p.setClipRect(isi, Qt.IntersectClip)
        self._garis_waktu(p, isi)
        p.restore()
        self._penggaris(p)
        if self.sesi.rekaman is None:
            p.setPen(QColor("#8a9095"))
            p.drawText(isi, Qt.AlignCenter, "Waiting for trigger…" if self.sesi.menunggu else "No data")

    def _label(self, p, y, isi, warna):
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(12)
        p.setFont(huruf)
        lebar = max(24, QFontMetricsF(huruf).horizontalAdvance(isi) + 10)
        x = KOLOM - 5
        bentuk = QPolygonF([QPointF(x - lebar - 6, y - 9), QPointF(x - 7, y - 9), QPointF(x, y),
                            QPointF(x - 7, y + 9), QPointF(x - lebar - 6, y + 9)])
        p.setPen(QPen(QColor(warna).darker(150), 1.2))
        p.setBrush(QColor(warna))
        p.drawPolygon(bentuk)
        terang = QColor(warna).lightness() > 118 and warna != "#cc0000"
        p.setPen(QColor("#14181a" if terang else "#ffffff"))
        p.drawText(QRectF(x - lebar - 6, y - 9, lebar, 18), Qt.AlignCenter, isi)

    def _kanal(self, p, i, y):
        r = self.sesi.rekaman
        atas, bawah = y + 6.5, y + TINGGI_JEJAK - 5.5
        if r is not None:
            self._gelombang(p, r, r.kanal[i], atas, bawah)
        jenis = self.sesi.pemicu.get(i)
        if jenis:
            gla.gambar_pemicu(p, jenis, KOLOM + self.lebar - 12, y + TINGGI_JEJAK / 2, gla.WARNA[i])

    def _gelombang(self, p, r, k, atas, bawah):
        i0 = max(0, math.floor(self.t(KOLOM) * r.laju + r.picu) - 1)
        i1 = min(r.banyak - 1, math.ceil(self.t(KOLOM + self.lebar) * r.laju + r.picu) + 1)
        if i1 <= i0:
            return
        a, b = bisect_right(k.tepi, i0), bisect_right(k.tepi, i1)
        hijau, merah = QPen(QColor("#1da01d"), 1.4), QPen(QColor("#c01c1c"), 1.4)
        abu = QPen(QColor("#6b7175"), 1.1)
        if b - a > 2.2 * self.lebar:                 # terlalu rapat: digambar sebagai pita penuh
            self._rapat(p, r, k, a, b, atas, bawah)
            return
        x, tingkat = self.x(r.waktu(i0)), k.nilai(i0)
        p.setRenderHint(QPainter.Antialiasing, b - a < 400)
        for e in (*k.tepi[a:b], None):
            x2 = self.x(r.waktu(i1 if e is None else e))
            p.setPen(hijau if tingkat else merah)
            yy = atas if tingkat else bawah
            p.drawLine(QPointF(x, yy), QPointF(x2, yy))
            if e is not None:
                p.setPen(abu)
                p.drawLine(QPointF(x2, atas), QPointF(x2, bawah))
            x, tingkat = x2, 1 - tingkat
        p.setRenderHint(QPainter.Antialiasing)
        piksel = 1 / (r.laju * self.per_piksel)
        if piksel > 6:                               # cuplikannya sendiri terlihat sebagai titik
            p.setPen(Qt.NoPen)
            for i in range(i0, i1 + 1):
                v = k.nilai(i)
                p.setBrush(QColor("#1da01d" if v else "#c01c1c"))
                p.drawRect(QRectF(self.x(r.waktu(i)) - 1.6, (atas if v else bawah) - 1.6, 3.2, 3.2))

    def _rapat(self, p, r, k, a, b, atas, bawah):
        p.setRenderHint(QPainter.Antialiasing, False)
        mulai = None
        for x in range(KOLOM, KOLOM + int(self.lebar) + 1):
            i = self.t(x) * r.laju + r.picu
            n = bisect_left(k.tepi, i + r.laju * self.per_piksel, a, b) - bisect_left(k.tepi, i, a, b)
            if n and mulai is None:
                mulai = x
            if (not n or x == KOLOM + int(self.lebar)) and mulai is not None:
                p.fillRect(QRectF(mulai, atas, x - mulai, bawah - atas), QColor("#8d9498"))
                mulai = None
            if not n:
                v = k.nilai(int(max(0, min(r.banyak - 1, i))))
                p.fillRect(QRectF(x, atas if v else bawah, 1, 1.4),
                           QColor("#1da01d" if v else "#c01c1c"))
        p.setRenderHint(QPainter.Antialiasing)

    def _pembaca(self, p, b, y):
        if not b.lengkap:
            p.setPen(QColor("#a40000"))
            p.drawText(QRectF(KOLOM + 8, y, self.lebar, TINGGI_BACAAN), Qt.AlignVCenter,
                       "Channels not assigned. Click the label to choose them.")
            return
        r = self.sesi.rekaman
        if r is None:
            return
        i0, i1 = (self.t(x) * r.laju + r.picu for x in (KOLOM, KOLOM + self.lebar))
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(12)
        p.setFont(huruf)
        ukur = QFontMetricsF(huruf)
        for n, (_, isi) in enumerate(b.baris):
            yy = y + 2 + n * TINGGI_BACAAN
            a = max(0, bisect_left(isi, i0, key=lambda t: t.sampai))
            z = bisect_right(isi, i1, key=lambda t: t.dari)
            if z - a > self.lebar / 2:               # terlalu rapat untuk satu per satu
                x1, x2 = self.x(r.waktu(isi[a].dari)), self.x(r.waktu(isi[z - 1].sampai))
                p.fillRect(QRectF(x1, yy + 3, x2 - x1, TINGGI_BACAAN - 7), QColor(185, 140, 240, 110))
                continue
            for t in isi[a:z]:
                self._kotak(p, ukur, self.x(r.waktu(t.dari)), self.x(r.waktu(t.sampai)), yy, t)
        if len(b.baris) > 2 or b.jenis == "uart":        # nama barisnya, di atas kotak-kotaknya
            for n, (nama, _) in enumerate(b.baris):
                kotak = QRectF(KOLOM, y + 2 + n * TINGGI_BACAAN, ukur.horizontalAdvance(nama) + 10,
                               TINGGI_BACAAN - 4)
                p.fillRect(kotak, QColor(235, 245, 235, 225))
                p.setPen(QColor("#3b5c3d"))
                p.drawText(kotak, Qt.AlignCenter, nama)

    def _kotak(self, p, ukur, x1, x2, y, t):
        """Segi enam pipih, atau lingkaran kecil untuk kejadian sesaat seperti Start."""
        tinggi, w = TINGGI_BACAAN - 4, QColor(WARNA_TANDA[t.jenis])
        p.setPen(QPen(w.darker(150), 1))
        p.setBrush(w)
        if x2 - x1 < 2:
            if t.dari != t.sampai:
                p.drawLine(QPointF(x1, y + 2), QPointF(x1, y + tinggi - 2))
                return
            lebar = 14
            p.drawRoundedRect(QRectF(x1 - lebar / 2, y + 1, lebar, tinggi - 2), 7, 7)
            p.setPen(QColor("#14181a"))
            p.drawText(QRectF(x1 - 14, y, 28, tinggi), Qt.AlignCenter, t.teks[-1])
            return
        miring = min(5.0, (x2 - x1) / 3)
        tengah = y + tinggi / 2
        p.drawPolygon(QPolygonF([QPointF(x1, tengah), QPointF(x1 + miring, y), QPointF(x2 - miring, y),
                                 QPointF(x2, tengah), QPointF(x2 - miring, y + tinggi),
                                 QPointF(x1 + miring, y + tinggi)]))
        x1, x2 = max(x1, KOLOM), min(x2, KOLOM + self.lebar)
        for isi in t.teks:
            if ukur.horizontalAdvance(isi) + 5 <= x2 - x1:
                p.setPen(QColor("#14181a"))
                p.drawText(QRectF(x1, y, x2 - x1, tinggi), Qt.AlignCenter, isi)
                break

    def _garis_waktu(self, p, isi):
        s = self.sesi
        if s.rekaman is not None and s.rekaman.dipicu:
            p.setPen(QPen(QColor("#2f6fd6"), 1.4, Qt.DashLine))
            p.drawLine(QPointF(self.x(0), isi.top()), QPointF(self.x(0), isi.bottom()))
        if s.kursor:
            a, b = (self.x(t) for t in s.kursor)
            p.fillRect(QRectF(min(a, b), isi.top(), abs(b - a), isi.height()), QColor(52, 101, 164, 36))
            p.setPen(QPen(QColor("#204a87"), 1.3))
            for x in (a, b):
                p.drawLine(QPointF(x, isi.top()), QPointF(x, isi.bottom()))

    def _penggaris(self, p):
        p.fillRect(QRectF(0, 0, self.width(), PENGGARIS), QColor("#f6f6f5"))
        p.save()
        p.setClipRect(QRectF(KOLOM, 0, self.lebar, PENGGARIS))
        kasar = 96 * self.per_piksel
        pangkat = 10 ** math.floor(math.log10(kasar))
        langkah = next(k * pangkat for k in (1, 2, 5, 10) if k * pangkat >= kasar * 0.999)
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(11)
        p.setFont(huruf)
        k = math.floor(self.t(KOLOM) / langkah)
        while k * langkah <= self.t(KOLOM + self.lebar):
            x = self.x(k * langkah)
            p.setPen(QPen(QColor("#4b5358"), 1))
            p.drawLine(QPointF(x, 18), QPointF(x, PENGGARIS))
            for n in range(1, 5):
                xx = x + n * langkah / self.per_piksel / 5
                p.drawLine(QPointF(xx, 23), QPointF(xx, PENGGARIS))
            p.setPen(QColor("#1b1f22"))
            p.drawText(QRectF(x - 60, 1, 120, 16), Qt.AlignCenter, _teks_waktu(k * langkah, langkah))
            k += 1
        if self.sesi.kursor:
            self._bendera(p, huruf)
        p.restore()
        p.setPen(QPen(QColor("#c3c6c9"), 1))
        p.drawLine(0, PENGGARIS, self.width(), PENGGARIS)
        p.drawLine(KOLOM, 0, KOLOM, self.height())

    def _bendera(self, p, huruf):
        ukur = QFontMetricsF(huruf)
        a, b = sorted(self.sesi.kursor)
        xa, xb = self.x(a), self.x(b)
        p.setPen(QPen(QColor("#1a3c6e"), 1))
        p.setBrush(QColor("#3465a4"))
        for x, t, s in ((xa, a, -1), (xb, b, 1)):
            isi = _teks_waktu(t)
            lebar = ukur.horizontalAdvance(isi) + 10
            kotak = QRectF(x - lebar if s < 0 else x, 3, lebar, 17)
            p.drawRect(kotak)
            p.save()
            p.setPen(QColor("#ffffff"))
            p.drawText(kotak, Qt.AlignCenter, isi)
            p.restore()
        isi = teks_beda(b - a)
        lebar = ukur.horizontalAdvance(isi) + 14
        if xb - xa > lebar:
            kotak = QRectF(xa + 3, 3, xb - xa - 6, 17)
        else:                                        # terlalu sempit: ditulis di sebelah kanannya
            kotak = QRectF(xb + ukur.horizontalAdvance(_teks_waktu(b)) + 14, 3, lebar, 17)
        p.drawRoundedRect(kotak, 8, 8)
        p.setPen(QColor("#ffffff"))
        p.drawText(kotak, Qt.AlignCenter, isi)

    # --- Mouse -----------------------------------------------------------

    def label_di(self, y):
        """("kanal", nomor) atau ("pembaca", Pembaca) pada ketinggian ini."""
        y += self.gulung - PENGGARIS
        return next(((j, x) for j, x, a, t in self.baris() if a <= y < a + t), None)

    def _kursor_di(self, x):
        if not self.sesi.kursor:
            return None
        jarak, i = min((abs(self.x(t) - x), i) for i, t in enumerate(self.sesi.kursor))
        return i if jarak < 7 else None

    def _tempelkan(self, x):
        """Waktu di x, atau tepi sinyal yang paling dekat dengannya."""
        r, t = self.sesi.rekaman, self.t(x)
        if r is None:
            return t
        dekat, jarak = t, JARAK_KUNCI * self.per_piksel
        for i in self.sesi.tampil:
            tepi = r.kanal[i].tepi
            k = bisect_left(tepi, t * r.laju + r.picu)
            for e in tepi[max(0, k - 1):k + 1]:
                if abs(r.waktu(e) - t) < jarak:
                    dekat, jarak = r.waktu(e), abs(r.waktu(e) - t)
        return dekat

    def mousePressEvent(self, kejadian):
        x, y = kejadian.x(), kejadian.y()
        ada = self.pv.muncul is not None
        self.pv.tutup()
        if kejadian.button() != Qt.LeftButton:
            return
        if x < KOLOM and y > PENGGARIS:
            apa = self.label_di(y)
            if apa and not ada:
                self.pv.buka_label(*apa, QPoint(KOLOM, y))
            return
        k = self._kursor_di(x)
        self._pegang = ("kursor", k) if k is not None else ("geser", x, self.kiri)
        self.setCursor(Qt.SizeHorCursor if k is not None else Qt.ClosedHandCursor)

    def mouseMoveEvent(self, kejadian):
        x = kejadian.x()
        if self._pegang is None:
            self.setCursor(Qt.PointingHandCursor if x < KOLOM and kejadian.y() > PENGGARIS else
                           Qt.SizeHorCursor if self._kursor_di(x) is not None else Qt.ArrowCursor)
            return
        if self._pegang[0] == "kursor":
            k = list(self.sesi.kursor)
            k[self._pegang[1]] = self._tempelkan(x)
            self.sesi.kursor = tuple(k)
            self.pv.berubah.emit()
        else:
            self.kiri = self._pegang[2] - (x - self._pegang[1]) * self.per_piksel
        self.update()

    def mouseReleaseEvent(self, _):
        self._pegang = None
        self.unsetCursor()

    def wheelEvent(self, kejadian):
        naik = kejadian.angleDelta().y()
        if kejadian.modifiers() & Qt.ShiftModifier or kejadian.x() < KOLOM:
            self.batang.setValue(self.batang.value() - naik // 4)
        elif naik:
            self.pv.tutup()
            self.perbesar(1.4 if naik > 0 else 1 / 1.4, kejadian.x())
        kejadian.accept()


class Pilihan(QComboBox):
    """QComboBox dengan panah yang digambar sendiri, karena gaya QSS menghapusnya."""

    def paintEvent(self, kejadian):
        super().paintEvent(kejadian)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#4b5358" if self.isEnabled() else "#b4b8bb"))
        x, y = self.width() - 11, self.height() / 2
        p.drawPolygon(QPolygonF([QPointF(x - 4, y - 2), QPointF(x + 4, y - 2), QPointF(x, y + 3)]))


class PulseView(QFrame):
    berubah = pyqtSignal()
    minta_rekam = pyqtSignal()
    minta_berkas = pyqtSignal(str)               # "buka" atau "simpan"

    def __init__(self, sesi, induk=None):
        super().__init__(induk, objectName="pv")
        self.sesi, self.muncul = sesi, None
        self.boleh_berkas = False                    # Open dan Save dipakai di halaman tertentu saja
        self.setStyleSheet(_GAYA)
        isi = QVBoxLayout(self)
        isi.setContentsMargins(1, 1, 1, 1)
        isi.setSpacing(0)
        self.judul = QLabel("Session 1 - PulseView", objectName="judul_pv")
        self.judul.setFixedHeight(20)
        isi.addWidget(self.judul)
        atas = QHBoxLayout()
        atas.setContentsMargins(6, 3, 6, 0)
        atas.setSpacing(6)
        self.tombol_rekam = QToolButton(text="Run", toolButtonStyle=Qt.ToolButtonTextBesideIcon)
        self.tombol_rekam.setFixedSize(66, 25)
        self.tombol_rekam.clicked.connect(self._rekam)
        atas.addWidget(self.tombol_rekam)
        self.tab = QLabel("Session 1", objectName="tab_pv")
        atas.addWidget(self.tab, 0, Qt.AlignBottom)
        atas.addStretch()
        isi.addLayout(atas)
        self.batang = QFrame()
        baris = QHBoxLayout(self.batang)
        baris.setContentsMargins(5, 2, 5, 2)
        baris.setSpacing(3)
        self.tombol = {}
        for nama, petunjuk, saat in (
                ("buka", "Open", lambda: self.minta_berkas.emit("buka")),
                ("simpan", "Save", lambda: self.minta_berkas.emit("simpan")),
                ("tambah", "Zoom In", lambda: self.jejak.perbesar(1.7)),
                ("kurang", "Zoom Out", lambda: self.jejak.perbesar(1 / 1.7)),
                ("muat", "Zoom to Fit", lambda: self.jejak.muat()),
                ("kursor", "Show Cursors", self._ganti_kursor)):
            baris.addWidget(self._tombol(nama, petunjuk, saat))
        self.tombol["kursor"].setCheckable(True)
        baris.addSpacing(6)
        self.alat = QPushButton()
        self.alat.clicked.connect(lambda _: self._buka_alat())
        baris.addWidget(self.alat)
        baris.addWidget(self._tombol("kunci", "Configure Device", self._buka_setelan))
        baris.addWidget(self._tombol("probe", "Configure Channels", self._buka_kanal))
        self.banyak, self.laju = Pilihan(), Pilihan()
        for n in BANYAK:
            self.banyak.addItem(f"{n // 1_000_000} M samples" if n >= 1_000_000 else
                                f"{n // 1000} k samples", n)
        for f in LAJU:
            self.laju.addItem(f"{f / 1e6:g} MHz" if f >= 1e6 else f"{f / 1e3:g} kHz", f)
        self.banyak.activated.connect(lambda _: self._setel(banyak=self.banyak.currentData()))
        self.laju.activated.connect(lambda _: self._setel(laju=self.laju.currentData()))
        baris.addWidget(self.banyak)
        baris.addWidget(self.laju)
        self.menu = QMenu(self)
        for jenis, nama in pembaca.NAMA.items():
            self.menu.addAction(nama, lambda j=jenis: self.tambah_pembaca(j))
        t = self._tombol("pembaca", "Add Protocol Decoder", None)
        t.setEnabled(True)
        t.setMenu(self.menu)
        t.setPopupMode(QToolButton.InstantPopup)
        baris.addWidget(t)
        baris.addStretch()
        isi.addWidget(self.batang)
        self.jejak = Jejak(self)
        isi.addWidget(self.jejak, 1)
        self.segarkan()

    def _tombol(self, nama, petunjuk, saat):
        t = QToolButton(toolTip=petunjuk)
        t.setIcon(gla.ikon_tombol(nama))
        t.setIconSize(QSize(21, 21))
        if saat:
            t.clicked.connect(lambda _=False: saat())
        else:
            t.setEnabled(False)
        self.tombol[nama] = t
        return t

    # --- Keadaan ---------------------------------------------------------

    def segarkan(self):
        """Menyamakan tombolnya dengan isi sesi."""
        s = self.sesi
        self.alat.setText(s.berkas or ("Saleae Logic ▾" if s.tersambung else "<No Device> ▾"))
        self.judul.setText(f"{s.berkas or 'Session 1'} - PulseView")
        self.tab.setText(s.berkas or "Session 1")
        self.tombol["buka"].setEnabled(self.boleh_berkas)
        self.tombol["simpan"].setEnabled(self.boleh_berkas and s.rekaman is not None)
        for w in (self.laju, self.banyak, self.tombol["kunci"]):     # tidak ada artinya untuk berkas
            w.setVisible(not s.berkas)
        self.laju.setCurrentIndex(self.laju.findData(s.laju))
        self.banyak.setCurrentIndex(self.banyak.findData(s.banyak))
        for w in (self.laju, self.banyak, self.tombol["kunci"], self.tombol["probe"],
                  self.tombol_rekam):
            w.setEnabled(s.tersambung)
        self.tombol_rekam.setEnabled(s.tersambung and not s.berkas)
        self.tombol["kursor"].setChecked(s.kursor is not None)
        self.tombol_rekam.setText("Stop" if s.menunggu else "Run")
        self.tombol_rekam.setIcon(self._lampu("#73d216" if s.menunggu else "#888a85"))
        self.jejak._atur_batang()
        self.jejak.update()

    @staticmethod
    def _lampu(warna):
        peta = QPixmap(32, 32)
        peta.fill(Qt.transparent)
        p = QPainter(peta)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(warna).darker(150), 2))
        p.setBrush(QColor(warna))
        p.drawEllipse(5, 5, 22, 22)
        p.end()
        return QIcon(peta)

    def _setel(self, **nilai):
        for nama, x in nilai.items():
            setattr(self.sesi, nama, x)
        self.tutup()
        self.berubah.emit()

    def _rekam(self):
        self.tutup()
        if self.sesi.menunggu:
            self.sesi.menunggu = False
            self.segarkan()
            self.berubah.emit()
        else:
            self.minta_rekam.emit()

    def _ganti_kursor(self):
        j = self.jejak
        if self.sesi.kursor is None:
            self.sesi.kursor = tuple(j.t(KOLOM + j.lebar * x) for x in (0.35, 0.65))
        else:
            self.sesi.kursor = None
        self.segarkan()
        self.berubah.emit()

    def tambah_pembaca(self, jenis):
        p = self.sesi.tambah_pembaca(jenis)
        self.segarkan()
        self.jejak.ke_bawah()
        baris = next(b for b in self.jejak.baris() if b[1] is p)
        self.buka_label("pembaca", p, QPoint(KOLOM, PENGGARIS + baris[2] - self.jejak.gulung + 10))
        self.berubah.emit()
        return p

    # --- Kotak setelan ---------------------------------------------------

    def tutup(self):
        if self.muncul is not None:
            self.muncul.hide()
            self.muncul.deleteLater()
            self.muncul = None

    def _kotak(self):
        self.tutup()
        self.muncul = QFrame(self, objectName="muncul")
        isi = QGridLayout(self.muncul)
        isi.setContentsMargins(12, 10, 12, 10)
        isi.setHorizontalSpacing(10)
        isi.setVerticalSpacing(6)
        return isi

    def _tampilkan(self, titik):
        """Di dekat titik ini, tetapi selalu utuh di dalam jendelanya."""
        k = self.muncul
        k.adjustSize()
        k.move(max(4, min(titik.x(), self.width() - k.width() - 4)),
               max(4, min(titik.y(), self.height() - k.height() - 4)))
        k.show()
        k.raise_()

    def buka_label(self, jenis, isi, titik):
        titik = self.jejak.mapTo(self, titik) + QPoint(6, -12)
        if jenis == "kanal":
            self._isi_kanal(isi)
        else:
            self._isi_pembaca(isi)
        self._tampilkan(titik)

    def _isi_kanal(self, i):
        kotak = self._kotak()
        kotak.addWidget(QLabel("Name"), 0, 0)
        nama = Pilihan(editable=True)
        nama.addItems([self.sesi.nama[i], "TX", "RX", "SCL", "SDA", "CLK", "MOSI", "MISO", "CS"])
        nama.setCurrentIndex(0)
        nama.editTextChanged.connect(lambda t: self._namai(i, t))
        kotak.addWidget(nama, 0, 1)
        kotak.addWidget(QLabel("Trigger"), 1, 0)
        baris = QHBoxLayout()
        baris.setSpacing(2)
        self.tombol_picu = {}
        for j, petunjuk in zip(PEMICU, ("No trigger", "Trigger on low level", "Trigger on high level",
                                        "Trigger on rising edge", "Trigger on falling edge",
                                        "Trigger on rising or falling edge")):
            t = QToolButton(checkable=True, autoExclusive=True, toolTip=petunjuk)
            t.setIcon(gla.ikon_tombol(f"picu{j}"))
            t.setIconSize(QSize(22, 22))
            t.setChecked(self.sesi.pemicu.get(i, "") == j)
            t.clicked.connect(lambda _, j=j: self._picu(i, j))
            self.tombol_picu[j] = t
            baris.addWidget(t)
        kotak.addLayout(baris, 1, 1)

    def _namai(self, i, teks):
        self.sesi.nama[i] = teks.strip()[:6] or f"D{i}"
        self.jejak.update()

    def _picu(self, i, jenis):
        if jenis:
            self.sesi.pemicu[i] = jenis
        else:
            self.sesi.pemicu.pop(i, None)
        self.jejak.update()
        self.berubah.emit()

    def _isi_pembaca(self, b):
        kotak = self._kotak()
        judul = QLabel(f"<b>{b.nama}</b>")
        kotak.addWidget(judul, 0, 0)
        self.pilih_pembaca = {}
        n = 1
        for kunci, tulisan, _ in pembaca.KANAL[b.jenis]:
            w = Pilihan()
            w.addItem("-", None)
            for i in range(8):
                w.addItem(self.sesi.nama[i], i)
            w.setCurrentIndex(0 if b.kanal[kunci] is None else b.kanal[kunci] + 1)
            w.activated.connect(lambda _, w=w, k=kunci: self._ubah_pembaca(b,
                                                                           kanal={k: w.currentData()}))
            kotak.addWidget(QLabel(tulisan), n, 0)
            kotak.addWidget(w, n, 1)
            self.pilih_pembaca[kunci] = w
            n += 1
        for kunci, tulisan, _, ada in pembaca.PILIHAN[b.jenis]:
            w = Pilihan()
            for x in ada:
                w.addItem(str(x), x)
            w.setCurrentIndex(w.findData(b.pilihan[kunci]))
            w.activated.connect(
                lambda _, w=w, k=kunci: self._ubah_pembaca(b, pilihan={k: w.currentData()}))
            kotak.addWidget(QLabel(tulisan), n, 0)
            kotak.addWidget(w, n, 1)
            self.pilih_pembaca[kunci] = w
            n += 1
        hapus = QPushButton("Delete")
        hapus.clicked.connect(lambda _: self._hapus_pembaca(b))
        kotak.addWidget(hapus, n, 0, Qt.AlignLeft)
        tutup = QPushButton("Close")
        tutup.clicked.connect(lambda _: self.tutup())
        kotak.addWidget(tutup, n, 1, Qt.AlignRight)

    def _ubah_pembaca(self, b, kanal=None, pilihan=None):
        b.kanal.update(kanal or {})
        b.pilihan.update(pilihan or {})
        b.baca(self.sesi.rekaman)
        self.segarkan()
        self.jejak.ke_bawah()
        self.berubah.emit()

    def _hapus_pembaca(self, b):
        self.sesi.pembaca.remove(b)
        self.tutup()
        self.segarkan()
        self.berubah.emit()

    def _buka_kanal(self):
        kotak = self._kotak()
        for i in range(8):
            c = QCheckBox(self.sesi.nama[i])
            c.setChecked(i in self.sesi.tampil)
            c.toggled.connect(lambda nyala, i=i: self._tampil(i, nyala))
            kotak.addWidget(c, i // 4, i % 4)
        for n, (isi, pilih) in enumerate((("Enable All", lambda i: True), ("Disable All",
                                                                           lambda i: False),
                                          ("Enable Changing", self._berganti))):
            t = QPushButton(isi)
            t.clicked.connect(lambda _, pilih=pilih: self._tampilkan_kanal(pilih))
            kotak.addWidget(t, 2 + n // 2, 2 * (n % 2), 1, 2)
        self._tampilkan(self._bawah("probe"))

    def _berganti(self, i):
        r = self.sesi.rekaman
        return r is not None and bool(r.kanal[i].tepi)

    def _tampilkan_kanal(self, pilih):
        self.sesi.tampil = {i for i in range(8) if pilih(i)}
        self._buka_kanal()
        self.segarkan()

    def _tampil(self, i, nyala):
        (self.sesi.tampil.add if nyala else self.sesi.tampil.discard)(i)
        self.segarkan()

    def _bawah(self, nama):
        t = self.tombol[nama]
        return t.mapTo(self, QPoint(0, t.height() + 2))

    def _buka_setelan(self):
        kotak = self._kotak()
        kotak.addWidget(QLabel("Pre-trigger capture ratio"), 0, 0)
        n = QSpinBox(minimum=0, maximum=95, singleStep=5, suffix="%")
        n.setValue(self.sesi.pra)
        n.valueChanged.connect(lambda x: setattr(self.sesi, "pra", x))
        kotak.addWidget(n, 0, 1)
        self._tampilkan(self._bawah("kunci"))

    def _buka_alat(self):
        """Langkah "Connect to Device" pada program aslinya."""
        kotak = self._kotak()
        self.driver, self.antarmuka, self.temuan = Pilihan(), Pilihan(), Pilihan()
        self.driver.addItems(["demo (Demo driver)", "fx2lafw (generic driver for FX2 based LAs)",
                              "saleae-logic16 (Saleae Logic16)"])
        self.antarmuka.addItems(["USB", "Serial Port"])
        self.temuan.setMinimumWidth(250)
        self.pindai = QPushButton("Scan for devices using driver above")
        self.pindai.clicked.connect(lambda _: self._pindai())
        self.setuju = QPushButton("OK")
        self.setuju.setEnabled(False)
        self.setuju.clicked.connect(lambda _: self._sambungkan())
        kotak.addWidget(QLabel("<b>Connect to Device</b>"), 0, 0, 1, 2)
        for n, (isi, w) in enumerate((("Step 1: Choose the driver", self.driver),
                                      ("Step 2: Choose the interface", self.antarmuka),
                                      ("Step 3: Scan for devices", self.pindai),
                                      ("Step 4: Select the device", self.temuan)), 1):
            kotak.addWidget(QLabel(isi), n, 0)
            kotak.addWidget(w, n, 1)
        kotak.addWidget(self.setuju, 5, 1, Qt.AlignRight)
        self._tampilkan(self.alat.mapTo(self, QPoint(0, self.alat.height() + 2)))

    def _pindai(self):
        self.temuan.clear()
        ketemu = self.driver.currentIndex() == 1 and self.antarmuka.currentIndex() == 0
        self.temuan.addItem("Saleae Logic with 8 channels" if ketemu else "(no matching device found)")
        self.setuju.setEnabled(ketemu)

    def _sambungkan(self):
        self.sesi.tersambung = True
        self.tutup()
        self.segarkan()
        self.berubah.emit()
