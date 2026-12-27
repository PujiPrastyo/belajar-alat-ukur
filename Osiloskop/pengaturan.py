"""Setelan aplikasi yang dijalankan sendiri. Aplikasi gabungan punya halaman Setelan."""

import shutil
from datetime import datetime

from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import QCheckBox, QDialog, QMessageBox, QVBoxLayout

import peralihan
import tema
from widget import label, tombol


def atur_ulang(kemajuan):
    """Belajar dari awal. Mengembalikan Path salinan kemajuan lama.

    OSError jika salinannya tidak bisa ditulis; tidak ada yang dihapus sebelum itu.
    """
    asal = kemajuan.berkas
    salinan = asal.with_name(
        f"{asal.stem} sebelum diatur ulang {datetime.now():%Y-%m-%d %H.%M.%S}.json")
    shutil.copyfile(asal, salinan)
    kemajuan.atur_ulang()
    return salinan


class Pengaturan(QDialog):
    def __init__(self, aplikasi):
        super().__init__(aplikasi)
        self.aplikasi = aplikasi
        self.setWindowTitle("Setelan")
        self.setMinimumWidth(360)
        isi = QVBoxLayout(self)
        isi.setContentsMargins(22, 18, 22, 18)
        isi.setSpacing(10)
        isi.addWidget(label("Setelan", "judul"))
        self.kotak = {}
        for kunci, nama, nyala, ubah in self._saklar():
            k = QCheckBox(nama)
            k.setChecked(nyala)
            k.clicked.connect(ubah)
            self.kotak[kunci] = k
            isi.addWidget(k)
        isi.addSpacing(6)
        self.pesan = label("Atur ulang mengembalikan pelajaran, latihan, ujian, dan nilai ke awal. "
                           "Rakitan dan catatan Anda tetap ada.", "redup")
        isi.addWidget(self.pesan)
        self.tombol_ulang = tombol("Atur ulang pembelajaran…", self._tanya, "kecil")
        self.tombol_ulang.setEnabled(aplikasi.kemajuan.ada_hasil())
        isi.addWidget(self.tombol_ulang)
        isi.addWidget(tombol("Lihat hasil belajar", self._hasil, "kecil"))
        isi.addWidget(tombol("Buka folder data", self._folder, "kecil"))
        isi.addSpacing(4)
        isi.addWidget(tombol("Tutup", self.accept))

    def _saklar(self):
        a = self.aplikasi
        hasil = [("gelap", "Tema gelap", tema.aktif, lambda _: a.ganti_tema()),
                 ("peralihan", "Peralihan halus saat berpindah halaman", peralihan.aktif,
                  self._atur_peralihan)]
        if hasattr(a.alat, "arus_terlihat"):
            hasil.append(("arus", "Gerak arus di papan rakit", a.alat.arus_terlihat,
                          self._atur_arus))
        return hasil + [("suara", "Suara tombol dan kenop", a.suara.aktif, a.atur_suara)]

    def _atur_peralihan(self, nyala):
        peralihan.aktif = nyala
        self.aplikasi.kemajuan.ubah_setelan("peralihan", nyala)

    def _atur_arus(self, nyala):
        self.aplikasi.alat.arus_terlihat = nyala
        self.aplikasi.kemajuan.ubah_setelan("arus", nyala)
        self.aplikasi.alat.segarkan()

    def _hasil(self):
        self.accept()
        self.aplikasi.pilih("kemajuan")

    def _folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.aplikasi.kemajuan.berkas.parent)))

    def _tanya(self):
        jawab = QMessageBox.question(
            self, "Atur ulang pembelajaran", "Kemajuan yang sekarang disalin dulu ke berkas "
            "terpisah, lalu belajar dimulai dari awal. Lanjutkan?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if jawab == QMessageBox.Yes:
            self.atur_ulang()

    def atur_ulang(self):
        try:
            salinan = atur_ulang(self.aplikasi.kemajuan)
        except OSError:
            self.pesan.setText("Salinannya tidak bisa ditulis, jadi tidak ada yang diatur ulang.")
            return
        self.aplikasi.pilih("kemajuan")
        self.tombol_ulang.setEnabled(False)
        self.pesan.setText(f"Belajar dimulai dari awal. Yang lama ada di {salinan.name}.")
