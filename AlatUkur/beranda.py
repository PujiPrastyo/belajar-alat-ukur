"""Halaman depan: satu alat besar di panggung, dan semua alat berjajar di bawahnya."""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

import ajakan
from gaya import label, lembar
from grafik_pekan import GrafikPekan
from panggung import WARNA, Panggung
from pekan import berturut, pekan
from pita import Pita


class KegiatanPekan(QWidget):
    """Hari berturut-turut dan grafik kegiatan tujuh hari terakhir."""

    def __init__(self):
        super().__init__()
        isi = QVBoxLayout(self)
        isi.setContentsMargins(0, 0, 0, 0)
        isi.setSpacing(6)
        self.lama, self.grafik = label(nama="runtun"), GrafikPekan()
        self.lama.setWordWrap(False)
        isi.addWidget(self.lama, 0, Qt.AlignRight)
        isi.addWidget(self.grafik, 0, Qt.AlignRight)

    def isi(self, semua):
        """semua: {alat: {tanggal: jumlah kegiatan}}"""
        lama, tujuh = berturut(semua), pekan(semua)
        self.lama.setText(f"{lama} hari berturut-turut" if lama else "Kegiatan pekan ini" if any(
            x for _, x in tujuh) else "Belum ada latihan pekan ini")
        self.grafik.isi(tujuh)


class TawaranLama(QWidget):
    """Menawarkan kemajuan dari pemasangan sebelumnya. Menggantikan kegiatan pekan yang kosong."""
    folder, cadangan, baru = pyqtSignal(), pyqtSignal(), pyqtSignal()

    def __init__(self):
        super().__init__()
        isi = QHBoxLayout(self)
        isi.setContentsMargins(0, 0, 0, 0)
        isi.setSpacing(8)
        tanya = label("Punya kemajuan dari sebelumnya?", "redup")
        tanya.setWordWrap(False)
        isi.addWidget(tanya)
        isi.addSpacing(6)
        self.tombol = {}
        for nama, sinyal, arti in (
                ("Pilih folder lama", self.folder,
                 "Salin dari folder BelajarAlatUkur.exe yang lama."),
                ("Pilih cadangan", self.cadangan, "Salin dari berkas cadangannya."),
                ("Mulai baru", self.baru, "Tutup tawaran ini.")):
            self.tombol[nama] = t = QPushButton(nama, objectName="kecil")
            t.setCursor(Qt.PointingHandCursor)
            t.setToolTip(arti)
            t.clicked.connect(lambda _, sinyal=sinyal: sinyal.emit())
            isi.addWidget(t)
        self.hide()


class Beranda(QWidget):
    buka = pyqtSignal(str, str)          # alat, lalu halamannya atau "" untuk melanjutkan
    pelajaran = pyqtSignal(str, int)     # alat, lalu nomor pelajaran atau proyeknya

    def __init__(self, alat):
        """alat: daftar (kunci, judul, uraian, fungsi pembaca ringkasan)"""
        super().__init__(objectName="halaman")
        self.setAttribute(Qt.WA_StyledBackground)
        self.alat, self.semua, self.terpilih = alat, {}, alat[0][0]
        self.pekan, self.tawaran = KegiatanPekan(), TawaranLama()
        self.panggung = Panggung((self.pekan, self.tawaran))
        self.panggung.buka.connect(lambda halaman: self.buka.emit(self.terpilih, halaman))
        self.panggung.pelajaran.connect(lambda i: self.pelajaran.emit(self.terpilih, i))
        self.pita = Pita([x[:2] for x in alat])
        self.pita.dipilih.connect(self._tampilkan)
        self.pita.buka.connect(lambda kunci: self.buka.emit(kunci, ""))
        self.ubin = self.pita.ubin
        isi = QVBoxLayout(self)
        isi.setContentsMargins(0, 0, 0, 0)
        isi.setSpacing(0)
        isi.addWidget(self.panggung, 1)
        isi.addWidget(self.pita)

    def resizeEvent(self, kejadian):
        super().resizeEvent(kejadian)
        self.pekan.grafik.atur_ringkas(self.width() < 1150)
        self.pita.setFixedHeight(min(max(round(self.height() * 0.265), 150), 260))

    def atur_gaya(self, ubah, gelap):
        """ubah: fungsi yang menyesuaikan warna lembar gayanya dengan tema."""
        self.setStyleSheet(lembar(ubah, gelap))
        self.panggung.atur_gaya(gelap)
        self.pita.atur_gaya(gelap)
        self.pekan.grafik.gelap = gelap
        self._warnai_pekan()

    def _warnai_pekan(self):
        grafik = self.pekan.grafik
        grafik.warna = WARNA[grafik.gelap][self.terpilih][1]
        grafik.update()

    def atur_gerak(self, berayun, halus):
        """berayun: jarumnya naik perlahan. halus: gambar alat bergeser saat diganti."""
        self.panggung.atur_gerak(berayun, halus)
        for u in self.ubin.values():
            u.halus = halus

    def atur_gambar(self, kunci, citra):
        self.ubin[kunci].atur_gambar(citra)
        self.panggung.atur_gambar(kunci, citra)

    def tawarkan(self, ya):
        """Tawaran menyalin kemajuan lama, atau kegiatan pekan ini."""
        self.tawaran.setVisible(ya)
        self.pekan.setVisible(not ya)

    def segarkan(self):
        """Membaca lagi kemajuan semua alat, lalu menampilkan yang sebaiknya dilanjutkan."""
        nama = {}
        for kunci, judul, _, baca in self.alat:
            self.semua[kunci], nama[kunci] = {**baca(), "nama": judul}, judul
            self.ubin[kunci].isi(self.semua[kunci])
        self.pekan.isi({nama[k]: r["per_hari"] for k, r in self.semua.items()})
        self.panggung.salam.setText(ajakan.salam())
        self.pilih(ajakan.utama(self.semua).alat)

    def pilih(self, kunci):
        """Menampilkan alat ini di panggung."""
        if self.ubin[kunci].isChecked():
            self._tampilkan(kunci)           # isinya bisa sudah berubah
        else:
            self.ubin[kunci].setChecked(True)

    def _tampilkan(self, kunci):
        self.terpilih = kunci
        nama, tipe = next(x[1:3] for x in self.alat if x[0] == kunci)
        self.panggung.atur(kunci, nama, tipe, ajakan.untuk(kunci, self.semua[kunci]),
                           self.semua[kunci])
        self._warnai_pekan()
