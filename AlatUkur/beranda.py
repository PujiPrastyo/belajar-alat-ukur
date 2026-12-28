"""Halaman depan: satu ajakan belajar, kegiatan pekan ini, dan semua alatnya."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout,
                             QWidget)

import ajakan
from gaya import label, lembar
from grafik_pekan import GrafikPekan
from kartu_alat import JEJAK, KartuAlat
from pekan import berturut, pekan
from sorotan import Sorotan


class KartuPekan(QFrame):
    """Hari berturut-turut dan grafik kegiatan tujuh hari terakhir."""

    def __init__(self):
        super().__init__(objectName="kartu")
        self.setFixedWidth(356)
        self.setMaximumHeight(320)           # sama dengan ajakan di sebelahnya
        isi = QVBoxLayout(self)
        isi.setContentsMargins(20, 14, 20, 12)
        isi.setSpacing(6)
        self.lama, self.arti = label(nama="besar"), label("belajar berturut-turut", "redup")
        atas = QHBoxLayout()
        atas.setSpacing(10)
        for w in (self.lama, self.arti):
            w.setWordWrap(False)
            atas.addWidget(w, 0, Qt.AlignBottom)
        atas.addStretch()
        isi.addLayout(atas)
        self.grafik = GrafikPekan()
        isi.addWidget(self.grafik, 1)

    def isi(self, semua):
        """semua: {alat: {tanggal: jumlah kegiatan}}"""
        self.lama.setText(f"{berturut(semua)} hari")
        self.grafik.isi(pekan(semua))


class TawaranLama(QFrame):
    """Menawarkan kemajuan dari pemasangan sebelumnya. Menempati kartu pekan yang masih kosong."""
    folder, cadangan, baru = pyqtSignal(), pyqtSignal(), pyqtSignal()

    def __init__(self):
        super().__init__(objectName="kartu")
        self.setFixedWidth(356)
        self.setMaximumHeight(320)
        isi = QVBoxLayout(self)
        isi.setContentsMargins(20, 16, 20, 16)
        isi.setSpacing(8)
        isi.addWidget(label("Punya kemajuan dari sebelumnya?", "tebal"))
        isi.addWidget(label("Salin dari folder BelajarAlatUkur.exe yang lama, atau dari berkas "
                            "cadangannya.", "redup"))
        isi.addStretch()
        self.tombol, atas = {}, QHBoxLayout()
        atas.setSpacing(8)
        for nama, sinyal in (("Pilih folder lama", self.folder), ("Pilih cadangan", self.cadangan),
                             ("Mulai baru", self.baru)):
            self.tombol[nama] = t = QPushButton(nama, objectName="kecil")
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, sinyal=sinyal: sinyal.emit())
            if nama != "Mulai baru":         # yang ini sebaris sendiri
                atas.addWidget(t, 1)
        isi.addLayout(atas)
        isi.addWidget(self.tombol["Mulai baru"])
        self.hide()


class Beranda(QWidget):
    buka = pyqtSignal(str, str)      # alat, lalu halamannya atau "" untuk melanjutkan
    cari = pyqtSignal()

    def __init__(self, alat):
        """alat: daftar (kunci, judul, uraian, fungsi pembaca ringkasan)"""
        super().__init__(objectName="halaman")
        self.setAttribute(Qt.WA_StyledBackground)
        self.alat, self.kartu = alat, {}
        self.ajakan, self.harian = None, ""
        isi = QVBoxLayout(self)
        isi.setContentsMargins(28, 24, 28, 24)
        isi.setSpacing(16)
        self.sorotan = Sorotan(lambda: self.buka.emit(self.ajakan.alat, self.ajakan.halaman),
                               lambda: self.buka.emit(self.harian, "harian"), self.cari.emit)
        self.pekan = KartuPekan()
        self.tawaran = TawaranLama()
        atas = QHBoxLayout()
        atas.setSpacing(16)
        atas.addWidget(self.sorotan, 1)
        atas.addWidget(self.pekan)
        atas.addWidget(self.tawaran)
        isi.addLayout(atas, 2)
        baris, kolom = QGridLayout(), 3 if len(alat) <= 6 else 4
        baris.setSpacing(16)
        for i, (kunci, judul, uraian, _) in enumerate(alat):
            self.kartu[kunci] = k = KartuAlat(kunci, judul, uraian, kolom == 4)
            k.buka.connect(lambda kunci=kunci: self.buka.emit(kunci, ""))
            kedua = "kasus" if kunci == "lab" else "harian"
            k.harian.connect(lambda kunci=kunci, kedua=kedua: self.buka.emit(kunci, kedua))
            baris.addWidget(k, i // kolom, i % kolom)
            baris.setColumnStretch(i % kolom, 1)
        isi.addLayout(baris, 5)
        isi.addStretch()                     # jendela yang sangat tinggi: sisanya di bawah

    def atur_gaya(self, ubah, gelap):
        """ubah: fungsi yang menyesuaikan warna lembar gayanya dengan tema."""
        self.setStyleSheet(lembar(ubah, gelap))
        for k in self.kartu.values():
            k.atur_gaya(gelap)
        self.pekan.grafik.gelap = gelap
        self.pekan.grafik.update()

    def atur_gerak(self, gelombang, halus):
        """gelombang: ajakannya bergerak. halus: gambar kartu terangkat perlahan."""
        self.sorotan.atur_gerak(gelombang)
        for k in self.kartu.values():
            k.halus = halus

    def tawarkan(self, ya):
        """Tawaran menyalin kemajuan lama, atau kegiatan pekan ini."""
        self.tawaran.setVisible(ya)
        self.pekan.setVisible(not ya)

    def segarkan(self):
        semua, nama = {}, {}
        for kunci, judul, _, baca in self.alat:
            semua[kunci], nama[kunci] = {**baca(), "nama": judul}, judul
            self.kartu[kunci].isi(semua[kunci])
        self.ajakan = ajakan.utama(semua)
        self.harian = ajakan.harian(semua, self.ajakan.alat)
        self.sorotan.atur(ajakan.salam(), self.ajakan, self.harian and
                          f"Latihan harian {nama[self.harian].lower()}", JEJAK[self.ajakan.alat])
        self.pekan.isi({nama[k]: r["per_hari"] for k, r in semua.items()})
