"""Halaman Setelan: hasil belajar, atur ulang, tampilan, suara, dan cadangan."""

from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QAbstractItemView, QBoxLayout, QButtonGroup, QCheckBox, QFrame,
                             QGridLayout, QHBoxLayout, QHeaderView, QProgressBar, QPushButton,
                             QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import hasil
from gaya import GAYA, label, lembar
from terjemah import BAHASA
from versi import VERSI

KOLOM = ("Alat", "Pelajaran", "Tugas", "Soal benar", "Ujian", "Terakhir belajar")
TEMA = (("terang", "Terang"), ("gelap", "Gelap"), ("windows", "Ikuti Windows"))
UKURAN = (("biasa", "Biasa", 1.0), ("besar", "Besar", 1.15), ("terbesar", "Terbesar", 1.3))
SAKLAR = (("peralihan", "Peralihan halus", "Tampilan memudar sebentar saat berpindah halaman."),
          ("gelombang", "Jarum berayun di beranda",
           "Jarumnya naik ke pelajaran berikutnya setiap kali Beranda dibuka."),
          ("arus", "Gerak arus di papan rakit", "Titik kecil yang mengalir di sepanjang kabel."),
          ("suara", "Suara tombol dan kenop", "Berlaku untuk semua alat."),
          ("terbuka", "Buka semua pelajaran", "Pelajaran boleh dikerjakan tanpa berurutan."))
GULIR = """
QScrollArea, #dalam { background: transparent; }
QScrollBar:vertical { background: transparent; width: 9px; }
QScrollBar::handle:vertical { background: rgba(128, 145, 156, 150); border-radius: 4px;
                              min-height: 40px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""
TINGGI_TABEL = 200                        # semua baris alat, supaya halamannya tetap muat


def _kartu(judul):
    kartu = QFrame(objectName="kartu")
    isi = QVBoxLayout(kartu)
    isi.setContentsMargins(20, 14, 20, 16)
    isi.setSpacing(8)
    isi.addWidget(label(judul, "nama"))
    return kartu, isi


def _tombol(teks, saat, nama="kecil"):
    t = QPushButton(teks, objectName=nama)
    t.setCursor(Qt.PointingHandCursor)
    t.clicked.connect(lambda _: saat())
    return t


class KartuHasil(QFrame):
    """Tabel semua alat, lalu rincian alat yang dipilih."""
    ulang = pyqtSignal(str)              # kunci alat, atau "" untuk semuanya

    def __init__(self, alat):
        super().__init__(objectName="kartu")
        self.alat, self.semua = alat, {}
        isi = QVBoxLayout(self)
        isi.setContentsMargins(20, 14, 20, 16)
        isi.setSpacing(8)
        isi.addWidget(label("Hasil belajar", "nama"))
        self.total = label(nama="redup")
        isi.addWidget(self.total)
        self.tabel = t = QTableWidget(len(alat), len(KOLOM), objectName="tabel")
        t.setHorizontalHeaderLabels(KOLOM)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.setShowGrid(False)
        t.setFocusPolicy(Qt.StrongFocus)
        t.setIconSize(QSize(24, 24))
        t.verticalHeader().hide()
        tinggi = min(38, TINGGI_TABEL // len(alat))
        t.verticalHeader().setMinimumSectionSize(20)
        t.verticalHeader().setDefaultSectionSize(tinggi)
        t.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        t.horizontalHeader().setHighlightSections(False)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        t.horizontalHeader().setStretchLastSection(True)
        t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        t.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        t.setFixedHeight(tinggi * len(alat) + 34)
        for i, (_, nama, gambar) in enumerate(alat):
            ikon = QIcon(gambar)
            ikon.addPixmap(gambar, QIcon.Selected)      # tanpa warna biru saat barisnya dipilih
            t.setItem(i, 0, QTableWidgetItem(ikon, nama))
            for k in range(1, len(KOLOM)):
                t.setItem(i, k, QTableWidgetItem())
        t.itemSelectionChanged.connect(self._rinci)
        isi.addWidget(t)
        self.judul = label(nama="tebal")
        isi.addWidget(self.judul)
        self.kisi = QGridLayout()
        self.kisi.setHorizontalSpacing(14)
        self.kisi.setVerticalSpacing(5)
        self.jenis = []
        isi.addLayout(self.kisi)
        self.catatan = label(nama="redup")
        isi.addWidget(self.catatan)
        isi.addStretch()
        bawah = QHBoxLayout()
        bawah.setSpacing(8)
        bawah.addWidget(label("Atur ulang selalu menyimpan cadangan lebih dulu.", "redup"), 1)
        self.tombol_ulang = _tombol("", lambda: self.ulang.emit(self.terpilih))
        self.tombol_semua = _tombol("Atur ulang semua…", lambda: self.ulang.emit(""))
        for w in (self.tombol_ulang, self.tombol_semua):
            bawah.addWidget(w)
        isi.addLayout(bawah)

    @property
    def terpilih(self):
        return self.alat[max(self.tabel.currentRow(), 0)][0]

    def isi(self, semua):
        """semua: {kunci alat: ringkasannya}. Lihat Alat.hasil."""
        self.semua = semua
        self.total.setText(hasil.total(semua.values()))
        for i, (kunci, _, _) in enumerate(self.alat):
            for k, teks in enumerate(hasil.baris(semua[kunci]), 1):
                self.tabel.item(i, k).setText(teks)
        self.tombol_semua.setEnabled(any(h["ada"] for h in semua.values()))
        if self.tabel.currentRow() < 0:
            baru = max(range(len(self.alat)), key=lambda i: semua[self.alat[i][0]]["terakhir"])
            self.tabel.selectRow(baru)       # alat yang terakhir dipelajari
        self._rinci()

    def _rinci(self):
        if not self.semua:
            return
        nama = next(n for k, n, _ in self.alat if k == self.terpilih).lower()
        h = self.semua[self.terpilih]
        self.judul.setText(f"Rincian {nama}")
        self.tombol_ulang.setText(f"Atur ulang {nama}…")
        self.tombol_ulang.setEnabled(h["ada"])
        for w in self.jenis:
            self.kisi.removeWidget(w)
            w.hide()
            w.deleteLater()
        self.jenis = []
        if all(isinstance(nilai, bool) for _, nilai, _ in h["jenis"]):
            self._centang(h["jenis"])
        else:
            self._batang(h["jenis"])
        self.catatan.setText(hasil.catatan(h))
        self.catatan.setVisible(bool(self.catatan.text()))

    def _centang(self, daftar):
        """Proyek dan lembar kerja hanya selesai atau belum: tiga kolom tanpa batang."""
        tinggi = -(-len(daftar) // 3)
        for i, (judul, selesai, teks) in enumerate(daftar):
            w = label(f"{'✓' if selesai else '○'}  {judul}", "" if selesai else "redup")
            w.setAccessibleName(f"{judul}: {teks}")
            self.kisi.addWidget(w, i % tinggi, i // tinggi * 2, 1, 2)
            self.jenis.append(w)
        for k in range(6):
            self.kisi.setColumnStretch(k, 1)

    def _batang(self, daftar):
        separuh = -(-len(daftar) // 2)
        for i, (judul, nilai, teks) in enumerate(daftar):
            batang = QProgressBar(textVisible=False, maximum=100, value=round(100 * nilai))
            batang.setAccessibleName(f"{judul}: {teks}")
            batang.setFixedHeight(8)
            for k, w in enumerate((label(judul), batang, label(teks, "redup"))):
                w.setMinimumWidth((176, 60, 82)[k])
                self.kisi.addWidget(w, i % separuh, i // separuh * 3 + k)
                self.jenis.append(w)
        for k in range(6):
            self.kisi.setColumnStretch(k, 1 if k % 3 == 1 else 0)


class Setelan(QWidget):
    tema = pyqtSignal(str)               # "terang", "gelap", atau "windows"
    saklar = pyqtSignal(str, bool)       # kunci di SAKLAR, lalu nyala atau tidak
    bahasa = pyqtSignal(str)             # kunci di terjemah.BAHASA
    ukuran = pyqtSignal(str)             # kunci di UKURAN
    simpan_cadangan, pulihkan_cadangan = pyqtSignal(), pyqtSignal()
    buka_folder, simpan_catatan = pyqtSignal(), pyqtSignal()

    def __init__(self, alat):
        """alat: daftar (kunci, nama, QPixmap)"""
        super().__init__(objectName="halaman")
        self.setAttribute(Qt.WA_StyledBackground)
        self._gaya = GAYA
        # Di jendela yang pendek isinya digulir. Selain itu tepat memenuhi halamannya.
        semua = QVBoxLayout(self)
        semua.setContentsMargins(0, 0, 0, 0)
        gulir = QScrollArea(widgetResizable=True, frameShape=QFrame.NoFrame)
        gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        gulir.setStyleSheet(GULIR)
        dalam = QWidget(objectName="dalam")
        gulir.setWidget(dalam)
        gulir.setMinimumWidth(760)
        semua.addWidget(gulir)
        luar = QVBoxLayout(dalam)
        luar.setContentsMargins(36, 20, 36, 24)
        luar.setSpacing(12)
        kepala = QHBoxLayout()
        kepala.addWidget(label("Setelan", "judul"), 1)
        nomor = label(f"Versi {VERSI}", "redup")
        nomor.setWordWrap(False)
        kepala.addWidget(nomor, 0, Qt.AlignBottom)
        luar.addLayout(kepala)
        self._baris = baris = QHBoxLayout()
        baris.setSpacing(18)
        self.hasil = KartuHasil(alat)
        baris.addWidget(self.hasil, 1)
        self._kanan = kanan = QVBoxLayout()
        kanan.setSpacing(18)
        for w in (self._buat_tampilan(), self._buat_data()):
            w.setFixedWidth(372)
            kanan.addWidget(w)
        kanan.addStretch()
        baris.addLayout(kanan)
        luar.addLayout(baris, 1)

    def resizeEvent(self, kejadian):
        """Di jendela yang sempit, kedua kartu kanan pindah ke atas hasil belajarnya."""
        super().resizeEvent(kejadian)
        sempit = self.width() < 1200
        self._baris.setDirection(QBoxLayout.BottomToTop if sempit else QBoxLayout.LeftToRight)
        self._kanan.setDirection(QBoxLayout.LeftToRight if sempit else QBoxLayout.TopToBottom)

    def _buat_tampilan(self):
        kartu, isi = _kartu("Tampilan dan suara")
        # Judul bahasanya selalu dalam dua bahasa, supaya bisa ditemukan dari bahasa mana pun.
        self.tombol_bahasa = self._pilihan(isi, "Bahasa / Language", BAHASA, self.bahasa)
        self.tombol_tema = self._pilihan(isi, "Tema", TEMA, self.tema)
        self.tombol_ukuran = self._pilihan(isi, "Ukuran tulisan panel",
                                           [x[:2] for x in UKURAN], self.ukuran)
        isi.addSpacing(4)
        self.kotak = {}
        for kunci, nama, arti in SAKLAR:
            k = QCheckBox(nama)
            k.setToolTip(arti)
            k.clicked.connect(lambda nyala, kunci=kunci: self.saklar.emit(kunci, nyala))
            self.kotak[kunci] = k
            isi.addWidget(k)
        return kartu

    def _pilihan(self, isi, judul, daftar, sinyal):
        """Judul dan deret tombol yang hanya satu bisa dipilih: {kunci: tombol}."""
        isi.addWidget(label(judul, "redup"))
        baris, grup, hasil = QHBoxLayout(), QButtonGroup(self), {}
        baris.setSpacing(6)
        isi.addLayout(baris)
        for kunci, nama in daftar:
            t = _tombol(nama, lambda kunci=kunci: sinyal.emit(kunci), "pilihan")
            t.setCheckable(True)
            grup.addButton(t)
            hasil[kunci] = t
            baris.addWidget(t, 1)
        return hasil

    def atur_pilihan(self, bahasa, ukuran):
        self.tombol_bahasa[bahasa].setChecked(True)
        self.tombol_ukuran[ukuran].setChecked(True)

    def _buat_data(self):
        kartu, isi = _kartu("Cadangan dan data")
        isi.addWidget(label("Kemajuan semua alat, dalam satu berkas.", "redup"))
        self.tombol = {}
        for daftar in ((("Simpan", self.simpan_cadangan), ("Pulihkan", self.pulihkan_cadangan)),
                       (("Buka folder data", self.buka_folder),
                        ("Catatan masalah", self.simpan_catatan))):
            baris = QHBoxLayout()
            baris.setSpacing(8)
            for nama, sinyal in daftar:
                self.tombol[nama] = t = _tombol(nama, sinyal.emit)
                baris.addWidget(t, 1)
            isi.addLayout(baris)
        isi.addStretch()                     # jika kartunya setinggi kartu di sebelahnya
        return kartu

    def atur_gaya(self, ubah, gelap):
        """Baru dipasang saat halamannya tampil.

        Qt keliru mewarnai tabel yang gayanya diganti sebelum pernah tampil.
        """
        self._gaya = lembar(ubah, gelap)
        if self.isVisible():
            self.setStyleSheet(self._gaya)

    def showEvent(self, kejadian):
        if self.styleSheet() != self._gaya:
            self.setStyleSheet(self._gaya)
        super().showEvent(kejadian)

    def isi(self, semua, masalah):
        """masalah: (jumlah galat tercatat, waktu yang terakhir)"""
        self.hasil.isi(semua)
        jumlah, terakhir = masalah
        t = self.tombol["Catatan masalah"]
        t.setText(f"Catatan masalah ({jumlah})" if jumlah else "Catatan masalah")
        t.setToolTip(f"{jumlah} masalah tercatat, terakhir {terakhir}." if jumlah else
                     "Tidak ada masalah yang tercatat.")

    def isi_tampilan(self, tema, saklar):
        """tema: kunci di TEMA. saklar: {kunci: nyala}"""
        self.tombol_tema[tema].setChecked(True)
        for kunci, nyala in saklar.items():
            self.kotak[kunci].setChecked(nyala)
