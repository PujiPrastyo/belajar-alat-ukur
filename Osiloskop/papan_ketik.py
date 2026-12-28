"""Memakai alat dengan papan ketik. Dipasang di semua alat, dan dipinjam juga oleh multimeter.

Tab memilih alatnya. Panah berpindah ke bagian terdekat, Enter atau Spasi menekannya selama
tombolnya ditahan, + dan − memutarnya, dan Page Up atau Page Down memutarnya sepuluh langkah.

Tekanan dan putarannya diteruskan sebagai kejadian mouse, jadi alatnya tidak perlu tahu bedanya.
Alatnya hanya menyediakan bagian_ketik() yang berisi daftar Bagian.
"""

from dataclasses import dataclass
from typing import Callable, Optional

from PyQt5.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QFontMetricsF, QMouseEvent, QPainter, QPen, QWheelEvent
from PyQt5.QtWidgets import QApplication, QWidget

PANAH = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}
PUTAR = {Qt.Key_Plus: 1, Qt.Key_Equal: 1, Qt.Key_Minus: -1, Qt.Key_Underscore: -1,
         Qt.Key_PageUp: 10, Qt.Key_PageDown: -10}
TEKAN = (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space)


@dataclass(frozen=True)
class Bagian:
    nama: str
    kotak: QRectF                            # dalam satuan gambar alatnya
    kenop: bool = False                      # bisa diputar
    titik: Optional[QPointF] = None          # letak kejadiannya jika bukan di tengah kotak
    putar: Optional[Callable] = None         # pengganti roda mouse, misalnya untuk memindah probe


class PapanKetik(QObject):
    def __init__(self, alat):
        super().__init__(alat)
        self.alat, self.nama, self.ditekan = alat, None, None
        self.bingkai = _Bingkai(self)
        alat.setFocusPolicy(Qt.TabFocus)
        alat.installEventFilter(self)

    @property
    def terpilih(self):
        """Bagian yang sedang dipilih. Letaknya dibaca lagi, karena probe bisa berpindah."""
        semua = self.alat.bagian_ketik()
        return next((b for b in semua if b.nama == self.nama), semua[0])

    def pilih(self, nama):
        self.nama = nama
        self.alat.setAccessibleDescription(self.terpilih.nama)
        self.bingkai.tampilkan()

    # --- Kejadian --------------------------------------------------------

    def eventFilter(self, _, kejadian):
        jenis = kejadian.type()
        if jenis == QEvent.KeyPress:
            return self._ditekan(kejadian)
        if jenis == QEvent.KeyRelease and self.ditekan is not None and not kejadian.isAutoRepeat():
            self._mouse(QEvent.MouseButtonRelease, self.ditekan, Qt.NoButton)
            self.ditekan = None
            self.bingkai.tampilkan()
            return True
        if jenis == QEvent.FocusIn:
            self.pilih(self.terpilih.nama)
        elif jenis in (QEvent.FocusOut, QEvent.MouseButtonPress) and self.ditekan is None:
            self.bingkai.hide()
        elif jenis == QEvent.Resize and self.bingkai.isVisible():
            self.bingkai.tampilkan()
        return False

    def _ditekan(self, kejadian):
        tombol = kejadian.key()
        if kejadian.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            return False
        if tombol in PANAH:
            self.pindah(*PANAH[tombol])
        elif tombol in PUTAR:
            for _ in range(abs(PUTAR[tombol])):
                self.putar(1 if PUTAR[tombol] > 0 else -1)
        elif tombol in TEKAN:
            if self.ditekan is None:         # bukan pengulangan karena tombolnya ditahan
                self.ditekan = self._letak(self.terpilih)
                self._mouse(QEvent.MouseButtonPress, self.ditekan, Qt.LeftButton)
        else:
            return False
        if self.alat.hasFocus():
            self.bingkai.tampilkan()
        return True

    def pindah(self, dx, dy):
        """Ke bagian terdekat di arah itu. Yang menyamping dianggap lebih jauh."""
        kini = self.terpilih
        awal, calon = kini.kotak.center(), []
        for b in self.alat.bagian_ketik():
            d = b.kotak.center() - awal
            maju, samping = d.x() * dx + d.y() * dy, abs(d.x() * dy + d.y() * dx)
            if b.nama != kini.nama and maju > 3 and samping <= 2.5 * maju:
                calon.append((maju + 2.2 * samping, b.nama))
        if calon:
            self.pilih(min(calon)[1])

    def putar(self, arah):
        b = self.terpilih
        if not b.kenop:
            return
        if b.putar:
            if not (self.alat.terkunci or self.alat.mode_kenali):
                b.putar(arah)
            return
        letak = self._letak(b)
        QApplication.sendEvent(self.alat, QWheelEvent(
            letak, QPointF(self.alat.mapToGlobal(letak.toPoint())), QPoint(), QPoint(0, 120 * arah),
            Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))

    def _letak(self, b):
        return (b.titik or b.kotak.center()) * self.alat._skala + self.alat._geser

    def _mouse(self, jenis, letak, ditahan):
        QApplication.sendEvent(self.alat, QMouseEvent(jenis, letak, Qt.LeftButton, ditahan,
                                                      Qt.NoModifier))


class _Bingkai(QWidget):
    """Bingkai di sekeliling bagian yang dipilih, dengan nama dan petunjuk tombolnya."""

    def __init__(self, papan):
        super().__init__(papan.alat)
        self.papan = papan
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def tampilkan(self):
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.update()

    def paintEvent(self, _):
        a, b = self.papan.alat, self.papan.terpilih
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        kotak = QRectF(b.kotak.topLeft() * a._skala + a._geser,
                       b.kotak.size() * a._skala).adjusted(-3, -3, 3, 3)
        p.setBrush(Qt.NoBrush)
        for tebal, warna in ((7, QColor(255, 255, 255, 210)), (3, QColor("#0b5cad"))):
            p.setPen(QPen(warna, tebal))
            p.drawRoundedRect(kotak, 8, 8)
        # Saat latihan mengenal panel, namanya justru yang ditanyakan.
        isi = "" if a.mode_kenali else b.nama
        self._tulis(p, isi, kotak.center().x(), kotak.bottom() + 17 if kotak.bottom() < (
            self.height() - 60) else kotak.top() - 17)
        self._tulis(p, "Panah: pindah    Enter: tekan" + ("    + −: putar" if b.kenop else ""),
                    self.width() / 2, self.height() - 16)

    def _tulis(self, p, isi, x, y):
        if not isi:
            return
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(13)
        huruf.setBold(True)
        lebar = QFontMetricsF(huruf).horizontalAdvance(isi) + 20
        kiri = min(max(x - lebar / 2, 6), self.width() - lebar - 6)
        kotak = QRectF(kiri, y - 12, lebar, 24)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0b5cad"))
        p.drawRoundedRect(kotak, 8, 8)
        p.setFont(huruf)
        p.setPen(QColor("white"))
        p.drawText(kotak, Qt.AlignCenter, isi)
