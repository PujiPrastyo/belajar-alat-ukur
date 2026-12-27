"""Grafik penguatan (dB) terhadap frekuensi, untuk layar dan laporan PDF."""

import math
from dataclasses import dataclass

from PyQt5.QtCore import QPointF, QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import QWidget

import satuan
import tema
from kurva import TURUN

# Biru dan jingga: pasangan yang tetap terbedakan oleh mata buta warna. Bentuknya juga berbeda:
# titik untuk hasil ukur, garis untuk hitungan.
@dataclass(frozen=True)
class Warna:
    ukur: str
    teori: str
    latar: str
    tinta: str
    redup: str
    garis: str
    bingkai: str


TERANG = Warna("#257de0", "#f47230", "#ffffff", "#191919", "#666666", "#e3e7ea", "#b9c4cc")
GELAP = Warna("#338ced", "#e76624", "#262e35", "#efefef", "#a5b1ba", "#3a454e", "#55626c")
_pakai = [TERANG]                  # yang sedang dipakai menggambar


def _db(x):
    return f"{x:.1f}".replace("-", "−").replace(".", ",")


class Bidang:
    """Letak sumbu di dalam sebuah kotak."""

    def __init__(self, kotak, kurva):
        self.k = QRectF(kotak.x() + 34, kotak.y() + 22, kotak.width() - 44, kotak.height() - 58)
        f = [t.f for t in kurva.titik] or [100.0, 10000.0]
        self.a = math.floor(math.log10(min(f)) + 1e-9)
        self.b = max(math.ceil(math.log10(max(f)) - 1e-9), self.a + 2)
        db = [t.db for t in kurva.titik] or [0.0]
        self.atas = 10 * math.ceil(max(db) / 10 - 0.02)
        self.bawah = min(10 * math.floor(max(min(db), -80) / 10), self.atas - 20)
        self.langkah = 10 if self.atas - self.bawah <= 50 else 20

    def x(self, f):
        return self.k.left() + (math.log10(f) - self.a) / (self.b - self.a) * self.k.width()

    def y(self, db):
        db = min(max(db, self.bawah), self.atas)
        return self.k.top() + (self.atas - db) / (self.atas - self.bawah) * self.k.height()

    def f(self, x):
        return 10 ** (self.a + (x - self.k.left()) / self.k.width() * (self.b - self.a))


def _huruf(p, ukuran, tebal=False):
    h = QFont("Segoe UI")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)


def _teks(p, x, y, isi, rata=Qt.AlignCenter, warna=None):
    p.setPen(QColor(warna or _pakai[0].redup))
    lebar = {Qt.AlignLeft: 0, Qt.AlignRight: 200}.get(rata, 100)
    p.drawText(QRectF(x - lebar, y - 9, 200, 18), int(rata | Qt.AlignVCenter), isi)


def gambar(p, kotak, kurva, respon=None, sorot=None, gelap=False):
    """respon: fungsi penguatan hitungan, atau None. sorot: titik di bawah mouse."""
    _pakai[0] = GELAP if gelap else TERANG
    b = Bidang(kotak, kurva)
    k = b.k
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.fillRect(kotak, QColor(_pakai[0].latar))
    _huruf(p, 11)
    _teks(p, kotak.x() + 2, kotak.y() + 8, "Penguatan CH2 ÷ CH1 (dB)", Qt.AlignLeft)
    for i in range(round((b.atas - b.bawah) / b.langkah) + 1):
        db = b.atas - i * b.langkah
        p.setPen(QPen(QColor(_pakai[0].garis), 1))
        p.drawLine(QPointF(k.left(), b.y(db)), QPointF(k.right(), b.y(db)))
        _teks(p, k.left() - 6, b.y(db), f"{db:g}".replace("-", "−"), Qt.AlignRight)
    for n in range(b.a, b.b + 1):
        x = b.x(10 ** n)
        p.setPen(QPen(QColor(_pakai[0].garis), 1))
        p.drawLine(QPointF(x, k.top()), QPointF(x, k.bottom()))
        isi = f"{10 ** n:g}" if n < 3 else f"{10 ** (n - 3):g}k" if n < 6 else f"{10 ** (n - 6):g}M"
        _teks(p, min(x, k.right() - 8), k.bottom() + 11, isi)
    if respon:
        p.setPen(QPen(QColor(_pakai[0].teori), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.save()
        p.setClipRect(k.adjusted(-1, -1, 1, 1))
        p.drawPolyline(QPolygonF([QPointF(k.left() + i * k.width() / 120, b.y(
            20 * math.log10(max(respon(b.f(k.left() + i * k.width() / 120)), 1e-6))))
            for i in range(121)]))
        p.restore()
    if kurva.titik:
        _batas(p, b, kurva)
        if not respon:
            p.setPen(QPen(QColor(_pakai[0].ukur), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline(QPolygonF([QPointF(b.x(t.f), b.y(t.db)) for t in kurva.titik]))
        for t in kurva.titik:
            p.setPen(QPen(QColor(_pakai[0].latar), 2))
            p.setBrush(QColor(_pakai[0].ukur))
            jari = 6.5 if t == sorot else 5
            p.drawEllipse(QPointF(b.x(t.f), b.y(t.db)), jari, jari)
        p.setBrush(Qt.NoBrush)
    _keterangan(p, kotak, bool(respon))
    if sorot:
        _kotak_sorot(p, b, sorot)


def _batas(p, b, kurva):
    """Garis -3 dB dari puncaknya, dengan tanda di setiap frekuensi batas."""
    k, y = b.k, b.y(kurva.puncak + TURUN)
    batas = kurva.batas()
    if not batas:
        return
    p.setPen(QPen(QColor(_pakai[0].redup), 1.5, Qt.CustomDashLine))
    pena = p.pen()
    pena.setDashPattern([4, 2.7])
    p.setPen(pena)
    p.drawLine(QPointF(k.left(), y), QPointF(k.right(), y))
    # Tulisannya di sisi yang tidak dilewati kurva.
    kiri = batas[0][1] == "bawah"
    x = k.left() + 4 if not kiri else k.right() - 4
    _teks(p, x, y + (10 if not kiri or len(batas) > 1 else -9), "−3 dB dari puncak",
          Qt.AlignLeft if not kiri else Qt.AlignRight)
    for f, _ in batas:
        p.setPen(QPen(QColor(_pakai[0].redup), 1))
        p.drawLine(QPointF(b.x(f), y), QPointF(b.x(f), k.bottom()))


def _keterangan(p, kotak, ada_teori):
    y = kotak.bottom() - 9
    _teks(p, kotak.right() - 4, y, "Hz", Qt.AlignRight)
    if not ada_teori:
        return
    x = kotak.x() + 36
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(_pakai[0].ukur))
    p.drawEllipse(QPointF(x, y), 4, 4)
    p.setBrush(Qt.NoBrush)
    _teks(p, x + 10, y, "Hasil ukur", Qt.AlignLeft)
    p.setPen(QPen(QColor(_pakai[0].teori), 2, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x + 84, y), QPointF(x + 100, y))
    _teks(p, x + 106, y, "Hitungan", Qt.AlignLeft)


def _kotak_sorot(p, b, t):
    baris = (satuan.tulis(t.f, "Hz"), f"{_db(t.db)} dB")
    x, y = b.x(t.f), b.y(t.db)
    p.setPen(QPen(QColor(_pakai[0].bingkai), 1))
    p.drawLine(QPointF(x, b.k.top()), QPointF(x, b.k.bottom()))
    lebar, tinggi = 82, 38
    kiri = x + 10 if x + 10 + lebar < b.k.right() else x - 10 - lebar
    atas = min(max(y - tinggi / 2, b.k.top()), b.k.bottom() - tinggi)
    p.setBrush(QColor(_pakai[0].latar))
    p.setPen(QPen(QColor(_pakai[0].bingkai), 1))
    p.drawRoundedRect(QRectF(kiri, atas, lebar, tinggi), 6, 6)
    p.setBrush(Qt.NoBrush)
    for i, isi in enumerate(baris):
        _huruf(p, 12, i == 1)
        _teks(p, kiri + 9, atas + 11 + 16 * i, isi, Qt.AlignLeft, _pakai[0].tinta)


class Grafik(QWidget):
    """Grafik di panel. Arahkan mouse ke sebuah titik untuk melihat angkanya."""

    def __init__(self, kurva):
        super().__init__()
        self.kurva, self.respon, self._sorot = kurva, None, None
        self.setFixedHeight(228)
        self.setMouseTracking(True)

    def sizeHint(self):
        return QSize(260, 228)

    minimumSizeHint = sizeHint

    def _kotak(self):
        return QRectF(self.rect())

    def paintEvent(self, _):
        p = QPainter(self)
        gambar(p, self._kotak(), self.kurva, self.respon, self._sorot, tema.aktif)
        if not self.kurva.titik:
            _huruf(p, 13)
            _teks(p, self.width() / 2 + 12, self.height() / 2 - 8, "Belum ada titik")

    def mouseMoveEvent(self, kejadian):
        b = Bidang(self._kotak(), self.kurva)
        dekat = min(self.kurva.titik, key=lambda t: abs(b.x(t.f) - kejadian.x()), default=None)
        baru = dekat if dekat and abs(b.x(dekat.f) - kejadian.x()) < 14 else None
        if baru != self._sorot:
            self._sorot = baru
            self.update()

    def leaveEvent(self, _):
        self._sorot = None
        self.update()
