"""Potongan tampilan kecil yang dipakai di beberapa halaman."""

import re

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt5.QtWidgets import (QButtonGroup, QComboBox, QHBoxLayout, QLabel, QPushButton,
                             QRadioButton, QSizePolicy, QVBoxLayout, QWidget)

import tema

TANDA_STATUS = {"tepat": "✓ ", "hampir": "≈ ", "salah": "✗ ", "": ""}

GAYA = """
* { font-family: "Segoe UI"; font-size: 14px; color: #1d2529; }
#jendela { background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                       stop:0 #eef2f5, stop:1 #c6d0d7); }
#panel { background: #ffffff; border-radius: 16px; }
#judul { font-size: 18px; font-weight: 600; }
#redup { color: #5a666e; font-size: 13px; }
#tebal { font-weight: 600; }

#grup { background: transparent; border: none; border-bottom: 3px solid #dfe5ea;
        padding: 5px 0 7px 0; font-size: 14px; color: #46525a; }
#grup:hover { color: #0b5cad; border-bottom-color: #a9c6e3; }
#grup:checked { color: #0b5cad; border-bottom-color: #0b5cad; font-weight: 600; }
#grup:focus { background: #eef4fa; }

#tab { background: #e9eef2; border: 2px solid #e9eef2; border-radius: 8px;
       padding: 5px 0; color: #3f4a52; font-size: 12px; }
#tab:hover { background: #dce4ea; border-color: #dce4ea; }
#tab:checked { background: #0b5cad; border-color: #0b5cad; color: white; font-weight: 600; }
#tab:focus { border-color: #7fb2e5; }

#spanduk { background: #e6f0fa; border-radius: 10px; }
#spanduk[lulus="true"] { background: #e0f3e6; }
#pelajaran { background: white; border: 1px solid #d3dbe1; border-radius: 8px;
             padding: 6px 10px; text-align: left; }
#pelajaran:hover { border-color: #0b5cad; background: #eef4fa; }
#pelajaran:focus { border-color: #0b5cad; }
#pelajaran:disabled { color: #8a959d; background: #f4f6f8; border-color: #e6ebef; }

#utama { background: #0b5cad; color: white; border: 2px solid #0b5cad;
         border-radius: 9px; padding: 8px 18px; font-weight: 600; }
#utama:hover { background: #0d6dcc; }
#utama:pressed { background: #084684; }
#utama:focus { border-color: #7fb2e5; }

#kecil { background: white; border: 1px solid #b9c4cc; border-radius: 8px;
         padding: 6px 4px; font-size: 13px; }
#kecil:hover { background: #eef4fa; border-color: #0b5cad; }
#kecil:pressed { background: #dbe8f5; }
#kecil:focus { border-color: #0b5cad; }
#peringatan { background: #96201a; color: white; border: 2px solid #96201a;
              border-radius: 9px; padding: 7px; font-weight: 600; }
#peringatan:hover { background: #b3261e; }

QLineEdit, QComboBox { background: white; border: 2px solid #b9c4cc; border-radius: 9px;
                       padding: 6px 10px; font-size: 16px; }
QLineEdit:focus, QComboBox:focus { border-color: #0b5cad; }
QComboBox { font-size: 15px; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox QLineEdit { border: none; padding: 0; font-size: 15px; }

#umpan { border-radius: 10px; padding: 9px 12px; font-weight: 600; background: #eef2f5; }
#umpan[status="tepat"] { background: #e0f3e6; color: #14582a; }
#umpan[status="hampir"] { background: #fdf0d5; color: #6e4700; }
#umpan[status="salah"] { background: #fde4e2; color: #96201a; }

QScrollArea, #gulir { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: #b9c4cc; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QProgressBar { background: #e3e9ee; border: none; border-radius: 4px; max-height: 8px; }
QProgressBar::chunk { background: #0b5cad; border-radius: 4px; }
"""


class Teks(QLabel):
    """QLabel yang tidak memisahkan angka dari satuannya saat ganti baris."""

    def __init__(self, isi="", nama=""):
        super().__init__(objectName=nama, wordWrap=True)
        self.setTextFormat(Qt.PlainText)
        self.setText(isi)

    def setText(self, isi):
        super().setText(re.sub(r"(\d) (?=(?:[kM]?Ω|[mµ]?A|VAC|V)(?!\w))", "\\1\u00a0", isi))


class Umpan(Teks):
    """Kotak pesan yang warnanya mengikuti hasil. Tersembunyi jika kosong."""

    def __init__(self):
        super().__init__(nama="umpan")
        self.hide()

    def tampilkan(self, status="", pesan=""):
        self.setText(TANDA_STATUS[status] + pesan)
        self.setProperty("status", status)
        self.style().unpolish(self)
        self.style().polish(self)
        self.setVisible(bool(pesan))


class Daftar(QComboBox):
    """QComboBox dengan panah yang digambar sendiri, karena gaya QSS menghapusnya."""
    PALING_SEMPIT = 120

    def minimumSizeHint(self):
        """Tidak ikut melebar mengikuti pilihan yang panjang, supaya halamannya tetap muat."""
        ukuran = super().minimumSizeHint()
        ukuran.setWidth(min(ukuran.width(), self.PALING_SEMPIT))
        return ukuran

    def paintEvent(self, kejadian):
        super().paintEvent(kejadian)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(tema.warna("#46525a")), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = self.width() - 18, self.height() / 2
        p.drawPolyline(QPolygonF([QPointF(x - 5, y - 2.5), QPointF(x, y + 2.5),
                                  QPointF(x + 5, y - 2.5)]))


def label(isi="", nama=""):
    hasil = Teks(isi, nama)
    hasil.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
    return hasil


def tombol(isi, saat_klik, nama="utama"):
    hasil = QPushButton(isi, objectName=nama)
    hasil.setCursor(Qt.PointingHandCursor)
    hasil.clicked.connect(lambda _: saat_klik())
    return hasil


class PilihanGanda(QWidget):
    """Tombol radio dengan teks yang bisa lebih dari satu baris."""

    def __init__(self):
        super().__init__()
        self._isi = QVBoxLayout(self)
        self._isi.setContentsMargins(0, 0, 0, 0)
        self._isi.setSpacing(8)
        self._grup = QButtonGroup(self)
        self._baris = []

    def isi(self, daftar):
        for radio, teks, wadah in self._baris:
            self._grup.removeButton(radio)
            self._isi.removeWidget(wadah)
            wadah.deleteLater()
        self._baris = []
        for i, isi in enumerate(daftar):
            wadah, radio, teks = QWidget(), QRadioButton(), label(isi)
            baris = QHBoxLayout(wadah)
            baris.setContentsMargins(0, 0, 0, 0)
            radio.setFixedHeight(teks.fontMetrics().height() + 4)
            baris.addWidget(radio, 0, Qt.AlignTop)
            baris.addWidget(teks, 1)
            teks.mousePressEvent = lambda _, r=radio: r.setChecked(True)
            radio.setAccessibleName(isi)
            self._grup.addButton(radio, i)
            self._isi.addWidget(wadah)
            self._baris.append((radio, teks, wadah))

    def nomor(self):
        """Nomor pilihan mulai dari 0, atau -1 jika belum memilih."""
        return self._grup.checkedId()

    def terpilih(self):
        """Teks pilihan, atau None jika belum memilih."""
        i = self._grup.checkedId()
        return None if i < 0 else self._baris[i][1].text()

    def pilih(self, i):
        self._baris[i][0].setChecked(True)


class TombolProbe(QWidget):
    """Tombol pembantu untuk menggerakkan probe tanpa menyeretnya."""

    def __init__(self, alat, tempel=True):
        super().__init__()
        baris = QHBoxLayout(self)
        baris.setContentsMargins(0, 0, 0, 0)
        baris.setSpacing(6)
        daftar = [("Tukar", alat.tukar, "Menukar tempat probe merah dan hitam"),
                  ("Satukan", alat.satukan, "Menyatukan kedua ujung probe untuk kalibrasi 0 Ω"),
                  ("Simpan", alat.simpan_probe, "Mengembalikan probe ke laci")]
        if tempel:
            daftar.insert(0, ("Tempel", alat.tempel, "Menempelkan probe ke benda"))
        for isi, fungsi, keterangan in daftar:
            t = tombol(isi, fungsi, "kecil")
            t.setToolTip(keterangan)
            baris.addWidget(t)


class DaftarLangkah(QWidget):
    """Langkah-langkah dengan tanda selesai, sedang, dan belum."""

    def __init__(self):
        super().__init__()
        self._isi = QVBoxLayout(self)
        self._isi.setContentsMargins(0, 0, 0, 0)
        self._isi.setSpacing(4)
        self._langkah = []

    def isi(self, langkah):
        for lama in self._langkah:
            self._isi.removeWidget(lama)
            lama.deleteLater()
        self._teks = list(langkah)
        self._langkah = [label() for _ in langkah]
        for baru in self._langkah:
            self._isi.addWidget(baru)
        self.ke(0)

    def ke(self, sekarang):
        for i, (lab, teks) in enumerate(zip(self._langkah, self._teks)):
            tanda, nama = (("✓", "redup") if i < sekarang else ("➤", "tebal")
                           if i == sekarang else ("○", "redup"))
            lab.setText(f"{tanda}  {teks}")
            lab.setObjectName(nama)
            lab.style().unpolish(lab)
            lab.style().polish(lab)
