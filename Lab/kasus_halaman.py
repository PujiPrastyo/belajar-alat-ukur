"""Halaman kasus di meja lab: satu komponen rusak tanpa terlihat, dan pengguna mencarinya."""

import random

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

import gambar_papan
import kasus_lab
from halaman import Halaman
from halaman_lanjut import atur_layar
from kasus_lab import KERUSAKAN
from lab_halaman import Meja, pasang_papan
from setelan import potret, pulihkan
from widget import Daftar, Umpan, label, tombol


class HalamanKasusLab(Halaman):
    butuh_meter = pyqtSignal()               # kasusnya dibuka atau ditutup, periksa perlu_meter

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.kasus, self.rusak = None, None
        self.dijawab = self.selesai = False      # sudah pernah menjawab, dan sudah ketahuan
        self.diukur, self.meja, self.alat_lain = set(), None, None
        self._buat_daftar()
        self._buat_kerja()
        self.isi.addStretch()
        alat.papan.connect(self._diklik)
        alat.meter_berubah.connect(self._catat_ukuran)
        self._tulis_daftar()

    # --- Daftar kasus ----------------------------------------------------

    def _buat_daftar(self):
        self.daftar = QWidget()
        kolom = QVBoxLayout(self.daftar)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(8)
        kolom.addWidget(label("Mencari kerusakan", "judul"))
        kolom.addWidget(label("Satu komponennya rusak, tetapi terlihat biasa. Temukan dengan "
                              "osiloskop dan multimeter. DE-5000 mengukur komponen yang dilepas, "
                              "setelah catunya mati. Kerusakannya berganti setiap kali."))
        self.tombol_kasus = {}
        for k in kasus_lab.DAFTAR:
            t = QPushButton(objectName="pelajaran")
            t.setCursor(Qt.PointingHandCursor)
            t.setToolTip(k.uraian)
            t.clicked.connect(lambda _, k=k: self.mulai(k))
            self.tombol_kasus[k.kunci] = t
            kolom.addWidget(t)
        self.isi.addWidget(self.daftar)

    def _tulis_daftar(self):
        for k in kasus_lab.DAFTAR:
            benar, jumlah = self.kemajuan.jumlah_latihan(k.kunci)
            hasil = f"  ({benar} dari {jumlah})" if jumlah else ""
            self.tombol_kasus[k.kunci].setText(f"{'✓' if benar else '○'}  {k.judul}{hasil}")

    # --- Satu kasus ------------------------------------------------------

    def _buat_kerja(self):
        self.kerja = QWidget()
        kolom = QVBoxLayout(self.kerja)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(8)
        self.judul, self.keluhan = label(nama="judul"), label(nama="tebal")
        self.uraian, self.sehat = label(nama="redup"), QWidget()
        kiri_kanan = QHBoxLayout(self.sehat)
        kiri_kanan.setContentsMargins(0, 0, 0, 0)
        self.nilai = label(), label()
        for w in self.nilai:
            kiri_kanan.addWidget(w, 1, Qt.AlignTop)
        self.komponen, self.jenis = Daftar(), Daftar()
        self.komponen.currentIndexChanged.connect(self._ganti_komponen)
        bantu = QHBoxLayout()
        bantu.setSpacing(6)
        self.tombol_sehat = tombol("Nilai sehat", self._ganti_sehat, "kecil")
        self.tombol_petunjuk = tombol("Petunjuk", self._beri_petunjuk, "kecil")
        self.tombol_setel = tombol("Setel ulang", self._setel_alat, "kecil")
        self.tombol_setel.setToolTip("Pembangkit dan catu daya kembali seperti di awal kasus.")
        for t in (self.tombol_sehat, self.tombol_petunjuk, self.tombol_setel):
            bantu.addWidget(t)
        self.petunjuk, self.sisa = label(), None         # sisa: petunjuk yang belum dibuka
        self.mencari = (self.uraian, self.tombol_sehat, self.tombol_petunjuk, self.tombol_setel,
                        self.sehat, self.petunjuk, self.komponen, self.jenis)
        self.tombol = tombol("Periksa", self._tekan_utama)
        self.umpan = Umpan()
        self.bukti = label()
        for w in (self.judul, self.keluhan, self.uraian):
            kolom.addWidget(w)
        kolom.addLayout(bantu)
        for w in (self.sehat, self.petunjuk, self.komponen, self.jenis, self.tombol, self.umpan,
                  self.bukti):
            kolom.addWidget(w)
        baris = QHBoxLayout()
        baris.setSpacing(6)
        self.tombol_jawaban = tombol("Lihat jawabannya", self._buka_jawaban, "kecil")
        baris.addWidget(self.tombol_jawaban)
        baris.addWidget(tombol("Daftar kasus", self.tutup, "kecil"))
        kolom.addLayout(baris)
        self.kerja.hide()
        self.isi.addWidget(self.kerja)

    @property
    def perlu_meter(self):
        """Setelah selesai, tempatnya di panel dipakai untuk penjelasannya."""
        return self.kasus is not None and not self.selesai

    def mulai(self, k, rusak=None):
        """rusak: kunci kerusakannya, atau None untuk diacak. Yang barusan tidak diulang."""
        lama = self.rusak if k is self.kasus else None
        self.kasus = k
        self.rusak = rusak or random.choice([x for x in k.rusak if x != lama])
        self.dijawab = self.selesai = False
        m = self.alat
        k.siapkan(m.sfg, m.psu)
        m.meter_lab.mode = "DCV"
        r = pasang_papan(m, k.papan(), k.probe)
        if not any(m.o.kanal[i].nyala and r.frekuensi(t) for i, t in enumerate(m.tempat)
                   if isinstance(t, int)):
            atur_layar(m.o)                  # Autoset tidak menangkap tegangan yang rata
        r.rusak = k.pengganti(self.rusak)    # layarnya disetel untuk rangkaian yang sehat
        self._hitung()
        self.diukur = set()
        self._tulis_kasus()
        self.daftar.hide()
        self.kerja.show()
        self.butuh_meter.emit()
        m.lihat("papan")

    def tutup(self):
        self.kasus = None
        self._tandai(None)
        self.butuh_meter.emit()
        self.kerja.hide()
        self.daftar.show()
        self._tulis_daftar()

    def _hitung(self):
        """Menghitung ulang setelah komponennya dirusak atau diperbaiki."""
        m = self.alat
        m.r.segarkan()
        m.pakai(m.r)
        m.o._ubah()
        m.segarkan()
        m.meter_berubah.emit()

    def _tulis_kasus(self):
        k = self.kasus
        self.judul.setText(k.judul)
        self.keluhan.setText(k.keluhan[k.rusak[self.rusak].keluhan])
        self.uraian.setText(k.uraian)
        for w in self.mencari:               # disembunyikan setelah selesai
            w.show()
        self.petunjuk.hide()
        self.sisa = None
        self.tombol_petunjuk.setEnabled(True)
        sehat = [f"{t}: {isi}" for t, isi in k.sehat()]
        separuh = -(-len(sehat) // 2)
        for w, isi in zip(self.nilai, (sehat[:separuh], sehat[separuh:])):
            w.setText("\n".join(isi))
        self.sehat.hide()
        self.tombol_sehat.setText("Nilai sehat")
        self.komponen.clear()
        self.komponen.addItem("Komponen yang rusak…", None)
        for i, nama in k.komponen():
            self.komponen.addItem(nama, i)
        self.umpan.tampilkan()
        self.bukti.clear()
        self.bukti.hide()
        self.tombol_jawaban.hide()
        self.tombol.setText("Periksa")

    # --- Bantuan ---------------------------------------------------------

    def _ganti_sehat(self):
        """Tegangan setiap titik saat rangkaiannya sehat, seperti di buku servis."""
        self.sehat.setVisible(self.sehat.isHidden())
        self.tombol_sehat.setText("Nilai sehat" if self.sehat.isHidden() else "Tutup nilai")

    def _beri_petunjuk(self):
        """Satu petunjuk setiap kali ditekan, makin lama makin jelas."""
        if self.sisa is None:
            self.sisa = self.kasus.petunjuk(self.rusak)
        self.petunjuk.setText(self.sisa.pop(0))
        self.petunjuk.show()
        self.tombol_petunjuk.setEnabled(bool(self.sisa))

    def _setel_alat(self):
        """Pembangkit dan catu daya kembali seperti di awal, misalnya setelah mengukur hambatan."""
        self.kasus.siapkan(self.alat.sfg, self.alat.psu)
        self.alat.hitung()

    # --- Memilih komponen ------------------------------------------------

    def _tandai(self, nomor):
        if self.alat.terpilih != nomor:
            self.alat.terpilih = nomor
            self.alat.segarkan()

    def _diklik(self, x, y):
        """Komponen yang diklik di papan ikut terpilih di daftar."""
        if self.kasus is None or self.selesai or not self.isVisible():
            return
        i = self.komponen.findData(gambar_papan.bagian_di(self.alat.r.papan, x, y))
        if i > 0:
            self.komponen.setCurrentIndex(i)

    def _ganti_komponen(self):
        nomor = self.komponen.currentData()
        self.jenis.clear()
        self.jenis.setVisible(nomor is not None)
        self._tandai(nomor)
        if nomor is None:
            return
        pilihan = KERUSAKAN[self.kasus.papan().bagian[nomor].jenis]
        if len(pilihan) > 1:
            self.jenis.addItem("Kerusakannya…", None)
        for kunci, nama in pilihan.items():
            self.jenis.addItem(nama[0].upper() + nama[1:], kunci)

    # --- Memeriksa jawaban -----------------------------------------------

    def _catat_ukuran(self):
        """Titik yang sudah disentuh, selain letak probe di awal."""
        if self.kasus is None or not self.isVisible():
            return
        m = self.alat
        for i, t in enumerate(m.tempat):
            if isinstance(t, int) and m.r.titik[t] != self.kasus.probe[i]:
                self.diukur.add(m.r.titik[t])
        if all(m.meter_lab.titik.values()):
            self.diukur.update(m.meter_lab.titik.values())
        lcr = m.tampilan.get("lcr")
        if lcr is not None and lcr.terpasang:
            self.diukur.add("DE-5000")

    def saat_dioperasikan(self):
        self._catat_ukuran()

    def _tekan_utama(self):
        if self.selesai:
            self.mulai(self.kasus)
            return
        self._catat_ukuran()
        nomor, jenis = self.komponen.currentData(), self.jenis.currentData()
        if not self.diukur:
            self.umpan.tampilkan("", "Ukur dulu, jangan menebak. Pindahkan probe, tempelkan kedua "
                                     "kabel multimeter, atau pakai DE-5000.")
        elif nomor is None or jenis is None:
            self.umpan.tampilkan("", "Pilih komponennya di papan atau di daftar, lalu "
                                     "kerusakannya.")
        else:
            self._jawab((nomor, jenis))

    def _jawab(self, jawaban):
        benar = jawaban == self.rusak
        if not self.dijawab:                 # hanya jawaban pertama yang dinilai
            self.kemajuan.catat_latihan(self.kasus.kunci, benar)
            self.hasil.emit(benar, self.kasus.kunci)
        self.dijawab = True
        if benar:
            self._selesaikan("tepat")
            return
        self.tombol_jawaban.show()
        if jawaban[0] == self.rusak[0]:
            self.umpan.tampilkan("hampir", "Komponennya benar, tetapi kerusakannya lain.")
        else:
            self.umpan.tampilkan("salah", "Bukan itu. Bandingkan lagi hasil ukurnya dengan nilai "
                                          "sehatnya.")

    def _buka_jawaban(self):
        self._selesaikan("salah")

    def _selesaikan(self, status):
        """Buktinya ditampilkan, dan komponen yang rusak diganti."""
        self.selesai = True
        for w in self.mencari:
            w.hide()
        self.umpan.tampilkan(status, f"{self.kasus.sebut(self.rusak)}. Sekarang sudah diganti, dan "
                                     "rangkaiannya sehat lagi.")
        x = self.kasus.rusak[self.rusak]
        self.bukti.setText(" ".join(filter(None, (self.kasus.bukti(self.rusak), x.sebab, x.ohm))))
        self.bukti.show()
        self.tombol_jawaban.hide()
        self._tandai(self.rusak[0])
        self.tombol.setText("Kerusakan berikutnya")
        self.alat.r.rusak = {}
        self._hitung()
        self.butuh_meter.emit()

    # --- Pindah halaman --------------------------------------------------

    def masuk(self):
        self._bebaskan()
        self._tulis_daftar()
        if self.kasus and self.meja:
            pulihkan(self.alat_lain, self.alat.sfg, self.alat.psu)
            self.meja.kembalikan(self.alat)
            self._tandai(self.rusak[0] if self.selesai else self.komponen.currentData())
            self._catat_ukuran()

    def keluar(self):
        self.alat.tuntaskan()
        self.meja = None
        if self.kasus:
            self.meja = Meja(self.alat)
            self.alat_lain = potret(self.alat.sfg, self.alat.psu)
        self._tandai(None)
