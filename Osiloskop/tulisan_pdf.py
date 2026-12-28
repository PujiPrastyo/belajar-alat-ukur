"""Tulisan di lembar PDF, dipakai bersama ringkasan dan lembar kerja semua alat."""

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QFont

LEBAR, TINGGI = 794, 1123                        # A4 pada 96 titik per inci
TEPI = 44


def _tulis(p, x, y, lebar, isi, ukuran=11, tebal=False, warna="#1d2529"):
    h = QFont("Segoe UI")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)
    p.setPen(QColor(warna))
    kotak, cara = QRectF(x, y, lebar, 400), int(Qt.AlignLeft | Qt.TextWordWrap)
    p.drawText(kotak, cara, isi)
    return p.boundingRect(kotak, cara, isi).height()


def _butir(p, x, y, lebar, judul, daftar, bulat=True):
    awal = y
    _tulis(p, x, y, lebar, judul, 13, True, "#0b5cad")
    y += 21
    for isi in daftar:
        if bulat:
            _tulis(p, x, y, 10, "•", 12)
        geser = 11 * bulat
        y += _tulis(p, x + geser, y, lebar - geser, isi, 12) + 5
    return y - awal + 10
