"""Menggambar logic analyzer, kabel penjepitnya, papan uji, dan gambar tombol PulseView."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from kuas import bayangan, bulat, gradasi, lingkaran, tekstur, tulis

LEBAR, TINGGI = 930, 196                     # meja di bawah monitor
# Warna kanal di PulseView, sama dengan gelang resistor: hitam, cokelat, merah, ...
WARNA = ("#16191a", "#8f5202", "#cc0000", "#f57900", "#edd400", "#73d216", "#3465a4", "#75507b")
WARNA_GND = "#9aa3aa"
ALAT = QRectF(26, 34, 152, 132)
COLOK = {"GND": 52, **{i: 66 + i * 12 for i in range(8)}}   # tinggi tiap kabel di sisi kanan alat
KABEL = ("GND", *range(8))
PARKIR = {k: (232 + i * 25, 158) for i, k in enumerate(KABEL)}
PAPAN = QRectF(488, 12, 420, 140)
JARAK_TEMPEL = 24


def warna(k):
    return WARNA_GND if k == "GND" else WARNA[k]


def letak_pin(papan):
    """{nama pin: (x, y)} di tepi bawah papannya."""
    n = len(papan.pin)
    jarak = min(72, (PAPAN.width() - 60) / max(1, n - 1))
    kiri = PAPAN.center().x() - jarak * (n - 1) / 2
    return {nama: (kiri + i * jarak, PAPAN.bottom() - 20) for i, nama in enumerate(papan.pin)}


# --- Alat ----------------------------------------------------------------

def alat(p, nyala=True, merekam=False):
    kabel = QPainterPath(QPointF(ALAT.left() + 8, 100))      # kabel USB ke komputer
    kabel.cubicTo(QPointF(-18, 100), QPointF(6, 40), QPointF(8, -10))
    p.strokePath(kabel.translated(3, 4), _pena(QColor(0, 0, 0, 60), 9))
    p.strokePath(kabel, _pena(QColor("#23272b"), 9))
    p.strokePath(kabel.translated(-1.5, -1), _pena(QColor(255, 255, 255, 50), 2))
    p.fillPath(bulat(QRectF(ALAT.left() - 14, 88, 20, 24), 3), gradasi(0, 88, 0, 112, "#c9d0d5",
                                                                       "#8b949b"))
    badan = bulat(ALAT, 9)
    bayangan(p, badan, 4, 8, 11, 140)
    p.fillPath(badan, gradasi(0, ALAT.top(), 0, ALAT.bottom(), "#3b4046", "#24282c", "#1a1d20"))
    tekstur(p, badan, 0.5)
    p.setPen(QPen(QColor(255, 255, 255, 46), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(ALAT.adjusted(2, 2, -2, -2), 8))
    tulis(p, 92, 62, "USB Logic", 17, "#f2f5f6", True)
    tulis(p, 92, 82, "24MHz  8CH", 13, "#c9d2d8", True)
    tulis(p, 92, 143, "MAX 5.25V", 11, "#ffb74d", True)
    for x, isi, w in ((62, "PWR", "#ff5252" if nyala else "#4a2222"),
                      (118, "CH", "#69f0ae" if merekam else "#1f4031")):
        p.fillPath(lingkaran(QPointF(x, 108), 4.4), QColor(w))
        tulis(p, x, 123, isi, 9, "#aeb8be", True)
    kotak = QRectF(ALAT.right() - 7, 42, 13, 116)
    p.fillPath(bulat(kotak, 2), QColor("#0c0e10"))
    for k, y in COLOK.items():
        p.fillRect(QRectF(kotak.left() + 4, y - 2, 6, 4), QColor("#d6b24a"))


def _pena(warna, tebal):
    return QPen(warna, tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def kabel(p, k, pose):
    awal, akhir = QPointF(ALAT.right() + 4, COLOK[k]), QPointF(pose[0], pose[1] + 10)
    jauh = math.hypot(akhir.x() - awal.x(), akhir.y() - awal.y())
    jalur = QPainterPath(awal)
    jalur.cubicTo(awal + QPointF(0.35 * jauh, -4), akhir + QPointF(-0.22 * jauh, 0.18 * jauh + 10),
                  akhir)
    isi = QColor(warna(k))
    p.strokePath(jalur.translated(2, 4), _pena(QColor(0, 0, 0, 44), 3.6))
    p.strokePath(jalur, _pena(isi.darker(130), 3.8))
    p.strokePath(jalur.translated(-0.4, -0.5), _pena(isi.lighter(118), 2))


def penjepit(p, k, pose, dipilih=False):
    """Penjepit kecil dengan nomor kanalnya. Ujung kaitnya di atas."""
    x, y = pose
    p.setPen(_pena(QColor("#5e676e"), 2.4))
    p.drawLine(QPointF(x, y - 13), QPointF(x, y - 4))
    badan = bulat(QRectF(x - 10, y - 8, 20, 21), 7)
    bayangan(p, badan, 1, 3, 4, 110)
    isi = QColor(warna(k))
    p.fillPath(badan, gradasi(x - 10, 0, x + 10, 0, isi.lighter(140), isi, isi.darker(130)))
    if dipilih:
        p.setPen(QPen(QColor("#ff9800"), 2.4))
        p.setBrush(Qt.NoBrush)
        p.drawPath(badan)
    terang = k in (3, 4, 5, "GND")
    tulis(p, x, y + 2.5, "G" if k == "GND" else str(k), 12, "#14181a" if terang else "#ffffff", True)


# --- Papan uji -----------------------------------------------------------

def papan(p, isi):
    jalur = bulat(PAPAN, 9)
    bayangan(p, jalur, 4, 8, 11, 130)
    p.fillPath(jalur, gradasi(PAPAN.left(), PAPAN.top(), PAPAN.right(), PAPAN.bottom(), "#1c7a55",
                              "#0f5a3d"))
    tekstur(p, jalur, 0.4)
    for x in (PAPAN.left() + 13, PAPAN.right() - 13):
        for y in (PAPAN.top() + 13, PAPAN.bottom() - 13):
            p.fillPath(lingkaran(QPointF(x, y), 6), QColor("#d9c06a"))
            p.fillPath(lingkaran(QPointF(x, y), 3.4), QColor("#c4ced3"))
    letak = letak_pin(isi)
    ic = QRectF(PAPAN.center().x() - 76, PAPAN.top() + 27, 152, 36)
    p.setPen(_pena(QColor("#3fa67c"), 2.4))                  # jalur tembaga dari keping ke pinnya
    for i, (x, y) in enumerate(letak.values()):
        kaki = ic.left() + 14 + i * (ic.width() - 28) / max(1, len(letak) - 1)
        siku = ic.bottom() + 11
        p.drawPolyline(QPolygonF([QPointF(kaki, ic.bottom()), QPointF(kaki, siku - 5),
                                  QPointF(x, siku + 5), QPointF(x, y - 25)]))
    for i in range(10):
        x = ic.left() + 10 + i * (ic.width() - 26) / 9
        for y in (ic.top() - 6, ic.bottom()):
            p.fillRect(QRectF(x, y, 6, 6), QColor("#c9d0d5"))
    p.fillPath(bulat(ic, 3), gradasi(0, ic.top(), 0, ic.bottom(), "#33383d", "#17191c"))
    p.fillPath(lingkaran(QPointF(ic.left() + 9, ic.bottom() - 9), 3), QColor("#0c0e10"))
    tulis(p, ic.center().x(), ic.center().y(), isi.ic, 15, "#dfe5e8", True)
    tulis(p, PAPAN.center().x(), PAPAN.top() + 13, isi.nama, 14, "#eafff4", True)
    for nama, (x, y) in letak.items():
        p.fillPath(bulat(QRectF(x - 9, y - 9, 18, 18), 3), QColor("#0c0e10"))
        p.fillPath(lingkaran(QPointF(x, y), 5), gradasi(x - 5, y - 5, x + 5, y + 5, "#fff3b0",
                                                        "#c89b22"))
        tulis(p, x, y - 18, nama, 13, "#ffffff", True, 58 if len(nama) > 5 else None)


def titik_tempel(p, xy, pas):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#ffd54f" if pas else "#e3f2fd"), 3.4 if pas else 1.8))
    p.drawEllipse(QPointF(*xy), 13, 13)


# --- Gambar tombol PulseView ---------------------------------------------

def _t_tambah(p, isi="+"):
    p.setPen(_pena(QColor("#5b6166"), 1.6))
    p.setBrush(QColor("#fdfdfd"))
    p.drawRoundedRect(QRectF(4, 4, 16, 16), 3, 3)
    p.setPen(_pena(QColor("#2e3436"), 2))
    p.drawLine(8, 12, 16, 12)
    if isi == "+":
        p.drawLine(12, 8, 12, 16)


def _t_muat(p):
    p.setPen(_pena(QColor("#5b6166"), 1.6))
    p.setBrush(QColor("#fdfdfd"))
    p.drawRoundedRect(QRectF(4, 4, 16, 16), 3, 3)
    p.setPen(_pena(QColor("#2e3436"), 1.8))
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        p.drawLine(QPointF(12 + 1.6 * a, 12 + 1.6 * b), QPointF(12 + 5 * a, 12 + 5 * b))


def _t_kursor(p):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#204a87"))
    for s in (-1, 1):
        x = 12 + 5 * s
        p.drawPolygon(QPolygonF([QPointF(x - 5 * s + 1 * s, 3), QPointF(x + 5 * s, 3),
                                 QPointF(x + 5 * s, 9), QPointF(x, 14), QPointF(x - 1.4 * s, 14)]))
        p.drawRect(QRectF(x - 1, 3, 2, 19))


def _t_kunci(p):
    p.setPen(_pena(QColor("#3465a4"), 3.4))
    p.drawLine(6, 18, 17, 7)
    p.setPen(_pena(QColor("#888a85"), 3))
    p.drawLine(7, 6, 18, 18)


def _t_probe(p):
    p.setPen(_pena(QColor("#cc0000"), 5))
    p.drawLine(11, 13, 18, 6)
    p.setPen(_pena(QColor("#555753"), 2))
    p.drawLine(4, 20, 9, 15)


def _t_pembaca(p):
    for x, w in ((1, "#edd400"), (12, "#73d216")):
        p.setPen(_pena(QColor(w).darker(140), 1.2))
        p.setBrush(QColor(w))
        p.drawPolygon(QPolygonF([QPointF(x, 12), QPointF(x + 3, 7), QPointF(x + 8, 7),
                                 QPointF(x + 11, 12),
                                 QPointF(x + 8, 17), QPointF(x + 3, 17)]))


def _t_buka(p):
    p.setPen(_pena(QColor("#204a87"), 1.4))
    p.setBrush(QColor("#729fcf"))
    p.drawPolygon(QPolygonF([QPointF(3, 6), QPointF(9, 6), QPointF(11, 8), QPointF(20, 8),
                             QPointF(20, 19),
                             QPointF(3, 19)]))


def _t_simpan(p):
    p.setPen(_pena(QColor("#204a87"), 1.4))
    p.setBrush(QColor("#729fcf"))
    p.drawRoundedRect(QRectF(4, 5, 16, 14), 2, 2)
    p.setPen(_pena(QColor("#ffffff"), 2))
    p.drawLine(12, 7, 12, 14)
    p.drawPolyline(QPolygonF([QPointF(9, 11.5), QPointF(12, 14.5), QPointF(15, 11.5)]))


def _pemicu(jenis):
    garis = {"": ((12, 12), (12.2, 12)), "0": ((5, 17), (19, 17)), "1": ((5, 7), (19, 7)),
             "r": ((5, 18), (10, 18), (14, 6), (19, 6)), "f": ((5, 6), (10, 6), (14, 18), (19, 18))}

    def gambar(p):
        p.setPen(_pena(QColor("#1b1f22"), 4 if jenis == "" else 2))
        if jenis == "e":
            for a, b in ((6, 18), (18, 6)):
                p.drawPolyline(QPolygonF([QPointF(5, a), QPointF(9, a), QPointF(15, b),
                                          QPointF(19, b)]))
        else:
            p.drawPolyline(QPolygonF([QPointF(*t) for t in garis[jenis]]))
    return gambar


_GAMBAR = {"tambah": _t_tambah, "kurang": lambda p: _t_tambah(p, "-"), "muat": _t_muat,
           "kursor": _t_kursor, "kunci": _t_kunci, "probe": _t_probe, "pembaca": _t_pembaca,
           "buka": _t_buka, "simpan": _t_simpan, **{f"picu{j}": _pemicu(j) for j in ("", *"01rfe")}}


def ikon_tombol(nama):
    peta = QPixmap(48, 48)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2, 2)
    _GAMBAR[nama](p)
    p.end()
    return QIcon(peta)


def gambar_pemicu(p, jenis, x, y, warna):
    """Tanda pemicu kecil di ujung kanan jejaknya, berpusat di (x, y)."""
    p.save()
    p.translate(x - 9, y - 9)
    p.scale(0.75, 0.75)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 220))
    p.drawRoundedRect(QRectF(1, 1, 22, 22), 4, 4)
    _GAMBAR[f"picu{jenis}"](p)
    p.restore()


def ikon(ukuran):
    """Tiga jejak digital di layar gelap."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(bulat(QRectF(3, 3, 58, 58), 12), gradasi(3, 3, 61, 61, "#33434c", "#141b20"))
    for y, w, tepi in ((12, "#73d216", (8, 16, 24, 32, 40, 48, 56)),
                       (28, "#f5a623", (8, 20, 36, 44, 56)),
                       (44, "#4fa3ff", (8, 30, 50, 56))):
        titik, atas = [], True
        for a, b in zip(tepi, tepi[1:]):
            titik += [QPointF(a, y if atas else y + 9), QPointF(b, y if atas else y + 9)]
            atas = not atas
        p.setPen(_pena(QColor(w), 2.8))
        p.drawPolyline(QPolygonF(titik))
    p.end()
    return peta
