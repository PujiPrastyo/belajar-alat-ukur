"""Kotak pencarian materi di atas jendela, dibuka dengan Ctrl+K dari halaman mana pun."""

from PyQt5.QtCore import QEvent, QRect, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter
from PyQt5.QtWidgets import (QFrame, QLabel, QLineEdit, QListWidget, QListWidgetItem, QStyle,
                             QStyledItemDelegate, QVBoxLayout, QWidget)

import pencari

CONTOH = "Contoh: ESR, duty cycle, baud rate, riak, menolkan, probe x10."
_WARNA = {False: ("#ffffff", "#1d2529", "#5a666e", "#dbe8f5", "#b9c4cc"),
          True: ("#263038", "#e9eef1", "#a9b6be", "#34506b", "#4a5862")}


class _Baris(QStyledItemDelegate):
    """Ikon alat, judulnya, lalu alat dan potongan isinya."""

    def __init__(self, induk):
        super().__init__(induk)
        self.gelap = False

    def sizeHint(self, *_):
        return QSize(100, 54)

    def paint(self, p, pilihan, indeks):
        _, tulisan, redup, terpilih, _ = _WARNA[self.gelap]
        kotak = pilihan.rect
        p.save()
        if pilihan.state & QStyle.State_Selected:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(terpilih))
            p.drawRoundedRect(kotak.adjusted(2, 1, -2, -1), 8, 8)
        indeks.data(Qt.DecorationRole).paint(p, QRect(kotak.x() + 12, kotak.y() + 12, 30, 30))
        x, lebar = kotak.x() + 54, kotak.width() - 66
        for y, isi, ukuran, tebal, warna in (
                (7, indeks.data(Qt.DisplayRole), 15, True, tulisan),
                (28, indeks.data(Qt.UserRole + 1), 13, False, redup)):
            huruf = QFont("Segoe UI")
            huruf.setPixelSize(ukuran)
            huruf.setBold(tebal)
            p.setFont(huruf)
            p.setPen(QColor(warna))
            p.drawText(QRect(x, kotak.y() + y, lebar, 21), Qt.AlignVCenter,
                       QFontMetrics(huruf).elidedText(isi, Qt.ElideRight, lebar))
        p.restore()


class KotakCari(QWidget):
    dipilih = pyqtSignal(object)          # pencari.Temuan

    def __init__(self, induk, daftar, nama, ikon):
        """daftar: fungsi yang mengembalikan semua butir. nama, ikon: {alat: ...}"""
        super().__init__(induk)
        self.daftar, self.nama, self.ikon = daftar, nama, {k: QIcon(x) for k, x in ikon.items()}
        self.kartu = QFrame(self, objectName="kotakcari")
        isi = QVBoxLayout(self.kartu)
        isi.setContentsMargins(14, 14, 14, 12)
        isi.setSpacing(8)
        self.kolom = QLineEdit(placeholderText="Cari pelajaran, tugas, atau bagian alat")
        self.kolom.setClearButtonEnabled(True)
        self.kolom.textChanged.connect(self._cari)
        self.kolom.installEventFilter(self)
        self.hasil = QListWidget(verticalScrollMode=QListWidget.ScrollPerPixel)
        self.hasil.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.hasil.setMouseTracking(True)
        self.hasil.setFocusPolicy(Qt.NoFocus)
        self.hasil.itemEntered.connect(self.hasil.setCurrentItem)
        self.hasil.itemClicked.connect(self._ambil)
        self.baris = _Baris(self.hasil)
        self.hasil.setItemDelegate(self.baris)
        self.kabar = QLabel(objectName="kabarcari", wordWrap=True)
        self.kabar.linkActivated.connect(self.kolom.setText)
        for w in (self.kolom, self.kabar, self.hasil):
            isi.addWidget(w)
        induk.installEventFilter(self)
        self.atur_gaya(False)
        self.hide()

    def atur_gaya(self, gelap):
        latar, tulisan, redup, _, tepi = _WARNA[gelap]
        self.baris.gelap = gelap
        self.kartu.setStyleSheet(f"""
#kotakcari {{ background: {latar}; border: 1px solid {tepi}; border-radius: 16px; }}
QLineEdit {{ font-family: "Segoe UI"; font-size: 18px; color: {tulisan}; background: {latar};
  border: 1px solid {tepi}; border-radius: 10px; padding: 9px 12px; }}
QLineEdit:focus {{ border: 2px solid {'#4d9be6' if gelap else '#0b5cad'}; padding: 8px 11px; }}
#kabarcari {{ font-family: "Segoe UI"; font-size: 14px; color: {redup}; padding: 2px 6px; }}
QListWidget {{ background: {latar}; border: none; outline: none; }}""")

    # --- Membuka dan menutup ---------------------------------------------

    def buka(self):
        self._susun()
        self.show()
        self.raise_()
        self.kolom.selectAll()
        self.kolom.setFocus()
        self._cari(self.kolom.text())

    def _susun(self):
        self.setGeometry(self.parentWidget().rect())
        lebar = min(680, self.width() - 60)
        tinggi = min(506, self.height() - 100)
        self.kartu.setGeometry((self.width() - lebar) // 2, 60, lebar, tinggi)

    def eventFilter(self, siapa, kejadian):
        if siapa is self.parentWidget():
            if kejadian.type() == QEvent.Resize and self.isVisible():
                self._susun()
            return False
        if kejadian.type() == QEvent.KeyPress:
            tombol = kejadian.key()
            if tombol in (Qt.Key_Down, Qt.Key_Up, Qt.Key_PageDown, Qt.Key_PageUp):
                langkah = {Qt.Key_Down: 1, Qt.Key_Up: -1, Qt.Key_PageDown: 6, Qt.Key_PageUp: -6}
                n = self.hasil.count()
                if n:
                    self.hasil.setCurrentRow(
                        max(0, min(n - 1, self.hasil.currentRow() + langkah[tombol])))
                return True
            if tombol in (Qt.Key_Return, Qt.Key_Enter):
                if self.hasil.currentItem():
                    self._ambil(self.hasil.currentItem())
                return True
            if tombol == Qt.Key_Escape:
                self.hide()
                return True
        return False

    def mousePressEvent(self, kejadian):
        if not self.kartu.geometry().contains(kejadian.pos()):
            self.hide()

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(12, 18, 22, 130))

    # --- Mencari ---------------------------------------------------------

    def _cari(self, teks):
        semua = self.daftar()
        temuan = pencari.cari(teks, semua, self.nama)
        self.hasil.clear()
        for t in temuan:
            w = QListWidgetItem(self.ikon[t.alat], t.judul)
            jenis = pencari.JENIS[t.jenis] + (f" {t.nomor}" if t.nomor else "")
            w.setData(Qt.UserRole, t)
            w.setData(Qt.UserRole + 1, f"{self.nama[t.alat]} · {jenis} · {pencari.cuplikan(teks, t)}")
            self.hasil.addItem(w)
        self.hasil.setCurrentRow(0)
        self.hasil.setVisible(bool(temuan))
        if temuan:
            self.kabar.hide()
            return
        mirip = pencari.saran(teks, semua)
        warna = "#7db8f0" if self.baris.gelap else "#0b5cad"
        self.kabar.setText(
            CONTOH if not pencari.kata(teks) else
            f'Tidak ditemukan. Maksud Anda <a style="color: {warna}" href="{mirip}">{mirip}</a>?'
            if mirip else "Tidak ditemukan. Coba kata yang lebih umum, misalnya kapasitor.")
        self.kabar.show()

    def _ambil(self, w):
        self.hide()
        self.dipilih.emit(w.data(Qt.UserRole))
