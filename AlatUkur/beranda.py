"""Halaman depan: satu ajakan belajar, kegiatan pekan ini, dan kelima alatnya."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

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


class Beranda(QWidget):
    buka = pyqtSignal(str, str)      # alat, lalu "" atau "harian"

    def __init__(self, alat):
        """alat: daftar (kunci, judul, uraian, fungsi pembaca ringkasan)"""
        super().__init__(objectName="halaman")
        self.setAttribute(Qt.WA_StyledBackground)
        self.alat, self.kartu = alat, {}
        self.ajakan, self.harian = None, ""
        isi = QVBoxLayout(self)
        isi.setContentsMargins(28, 24, 28, 24)
        isi.setSpacing(16)
        self.sorotan = Sorotan(lambda: self.buka.emit(self.ajakan.alat, ""),
                               lambda: self.buka.emit(self.harian, "harian"))
        self.pekan = KartuPekan()
        atas = QHBoxLayout()
        atas.setSpacing(16)
        atas.addWidget(self.sorotan, 1)
        atas.addWidget(self.pekan)
        isi.addLayout(atas, 2)
        baris = QHBoxLayout()
        baris.setSpacing(16)
        for kunci, judul, uraian, _ in alat:
            self.kartu[kunci] = k = KartuAlat(kunci, judul, uraian)
            k.buka.connect(lambda kunci=kunci: self.buka.emit(kunci, ""))
            k.harian.connect(lambda kunci=kunci: self.buka.emit(kunci, "harian"))
            baris.addWidget(k, 1)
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
