"""Halaman proyek terpandu: daftar proyek, langkah demi langkah, lalu laporannya."""

from dataclasses import replace
from datetime import date
from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt, pyqtSignal
from PyQt5.QtWidgets import QFileDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

import gambar_papan
import laporan
import proyek
from halaman import Halaman
from lab_halaman import Meja, Pengeras, keadaan_meja, pasang_papan
from setelan import siapkan_psu, siapkan_sfg
from widget import Umpan, label, tombol


class HalamanProyek(Halaman):
    ke_kurva = pyqtSignal(str)               # pesan yang ditampilkan di tab Kurva
    selesai = pyqtSignal()
    butuh_meter = pyqtSignal()               # langkahnya berganti, periksa perlu_meter

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.proyek, self.nomor, self.nilai = None, 0, []
        self.meja, self._lulus = None, False
        self._buat_daftar()
        self._buat_langkah()
        self.isi.addStretch()
        alat.putar_papan.connect(self._roda)
        self._tulis_daftar()

    # --- Daftar proyek ---------------------------------------------------

    def _buat_daftar(self):
        self.daftar = QWidget()
        kolom = QVBoxLayout(self.daftar)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(8)
        kolom.addWidget(label("Proyek terpandu", "judul"))
        kolom.addWidget(label("Setiap proyek memakai beberapa alat pada satu rangkaian, dan berakhir "
                              "dengan laporan."))
        self.tombol_proyek = {}
        for p in proyek.DAFTAR:
            t = QPushButton(objectName="pelajaran")
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, p=p: self.mulai(p))
            self.tombol_proyek[p.kunci] = t
            kolom.addWidget(t)
        self.isi.addWidget(self.daftar)

    def _tulis_daftar(self):
        for i, p in enumerate(proyek.DAFTAR, 1):
            tanda = "✓" if p.kunci in self.kemajuan.data["proyek"] else f"{i}."
            self.tombol_proyek[p.kunci].setText(f"{tanda} {p.judul}")
            self.tombol_proyek[p.kunci].setToolTip(p.tujuan)

    # --- Langkah ---------------------------------------------------------

    def _buat_langkah(self):
        self.kerja = QWidget()
        kolom = QVBoxLayout(self.kerja)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(9)
        self.kepala, self.judul = label(nama="redup"), label(nama="judul")
        self.uraian = label()
        self.tombol_cara = tombol("Tampilkan caranya", self._buka_cara, "kecil")
        self.cara = label(nama="redup")
        self.tanya = label(nama="tebal")
        self.baris_jawab = QWidget()
        self.baris_jawab.setLayout(self._kolom_angka(self._periksa))
        self.tombol = tombol("Periksa", self._tekan_utama)
        self.umpan = Umpan()
        self.meter = self.alat.layar_meter
        self.pengeras = Pengeras(self.alat, self.umpan)
        for w in (self.kepala, self.judul, self.uraian, self.tombol_cara, self.cara, self.tanya,
                  self.baris_jawab, self.tombol, self.umpan):
            kolom.addWidget(w)
        kolom.addWidget(self.pengeras)
        self.keadaan = label(nama="redup")
        kolom.addWidget(self.keadaan)
        baris = QHBoxLayout()
        baris.setSpacing(6)
        self.tombol_pdf = tombol("Simpan laporan PDF", self._pilih_pdf, "kecil")
        baris.addWidget(self.tombol_pdf)
        baris.addWidget(tombol("Daftar proyek", self.tutup, "kecil"))
        kolom.addLayout(baris)
        self.kerja.hide()
        self.isi.addWidget(self.kerja)

    @property
    def perlu_meter(self):
        return self.proyek is not None and self.langkah.meter

    @property
    def langkah(self):
        return self.proyek.langkah[self.nomor]

    def mulai(self, p):
        m = self.alat
        self.proyek, self.nomor, self.nilai = p, 0, []
        siapkan_sfg(m.sfg, vpp=1.0)
        siapkan_psu(m.psu)
        m.kurva.titik = []
        m.didengar = set()
        m.meter_lab.mode = "DCV"
        pasang_papan(m, p.papan(), ("GEN", None), autoset=False)
        self.daftar.hide()
        self.kerja.show()
        self._buka_langkah()

    def tutup(self):
        """Kembali ke daftar. Langkah yang belum selesai tidak disimpan."""
        self.proyek = None
        self.butuh_meter.emit()
        self.kerja.hide()
        self.daftar.show()
        self._tulis_daftar()

    def _buka_langkah(self):
        x = self.langkah
        self._lulus = False
        self.kepala.setText(f"{self.proyek.judul}: langkah {self.nomor + 1} dari "
                            f"{len(self.proyek.langkah)}")
        self.judul.setText(x.judul)
        self.uraian.setText(x.uraian)
        self.cara.setText(x.cara)
        self.cara.hide()
        self.tombol_cara.show()
        self.tanya.setText(x.tanya)
        self.jawaban.clear()
        self.satuan.setText(x.satuan or "kali")
        for w in (self.tanya, self.baris_jawab):
            w.setVisible(bool(x.tanya))
        self.butuh_meter.emit()
        self.pengeras.setVisible(x.dengar)
        self._tulis_tombol()
        self.tombol.show()
        self.tombol_pdf.hide()
        self.umpan.tampilkan()
        self._tulis_keadaan()
        self.alat.lihat("papan" if x.lihat == "kurva" else x.lihat)

    def _tulis_tombol(self):
        perlu = self.langkah.lihat == "kurva" and self.langkah.cek(self.alat)
        self.tombol.setText("Lanjut" if self._lulus else "Buka tab Kurva" if perlu else "Periksa")

    def _buka_cara(self):
        self.cara.show()
        self.tombol_cara.hide()

    def _tekan_utama(self):
        if self.proyek is None:
            return
        if not self._lulus:
            self._periksa()
        elif self.nomor + 1 < len(self.proyek.langkah):
            self.nomor += 1
            self._buka_langkah()

    def _periksa(self):
        if self._lulus or self.proyek is None:
            return
        m, x, jawab = self.alat, self.langkah, None
        m.tuntaskan()
        m.didengar = m.didengar | ({self.pengeras.terakhir} - {None}) if x.dengar else m.didengar
        if x.tanya and not x.cek(m):
            jawab = self._baca_angka(x.satuan) if x.satuan else self._baca_kali()
            if jawab is None:
                return
        status, pesan, benar = proyek.periksa(x, m, jawab)
        if status != "tepat":
            self.umpan.tampilkan(status, pesan)
            if x.lihat == "kurva" and benar is None:
                self.ke_kurva.emit(pesan)
            return
        if x.catat:
            self.nilai.append({"nama": x.catat, "jawab": abs(jawab), "benar": abs(benar),
                               "satuan": x.satuan})
        self._lulus = True
        if x.ubah:
            x.ubah(m, jawab)
            m.r.segarkan()
            m.pakai(m.r)
            m.o._ubah()
            m.segarkan()
            m.meter_berubah.emit()
        self.hasil.emit(True, self.proyek.kunci)
        if self.nomor + 1 == len(self.proyek.langkah):
            self._selesaikan(pesan)
            return
        self.umpan.tampilkan("tepat", pesan)
        self._tulis_tombol()

    def _baca_kali(self):
        """Penguatan tidak punya satuan."""
        try:
            return float(self.jawaban.text().lower().replace("kali", "").strip().replace(",", "."))
        except ValueError:
            self.umpan.tampilkan("", "Tulis angka, misalnya 3,5.")
            return None

    def _selesaikan(self, pesan):
        p = self.proyek
        self.kemajuan.data["proyek"][p.kunci] = isi = {
            "tanggal": date.today().isoformat(), "nilai": self.nilai,
            "kurva": [[t.f, t.masuk, t.keluar] for t in self.alat.kurva.titik]
            if any(x.lihat == "kurva" for x in p.langkah) else []}
        self.kemajuan.hitung_hari()
        self.kemajuan._simpan()
        hasil = p.kesimpulan({n["nama"]: n["jawab"] for n in isi["nilai"]})
        self.umpan.tampilkan("tepat", " ".join(filter(None, (pesan, "Proyek selesai.", *hasil))))
        self.tombol.hide()
        self.tombol_pdf.show()
        self.selesai.emit()

    def _roda(self, x, y, arah):
        """Roda mouse di atas potensiometer memutar kenopnya."""
        if not self.isVisible() or self.proyek is None:
            return
        daftar = self.alat.r.papan.bagian
        i = gambar_papan.bagian_di(self.alat.r.papan, x, y)
        if i is not None and daftar[i].jenis == "V":
            daftar[i] = replace(daftar[i], posisi=min(max(daftar[i].posisi + 0.05 * arah, 0.0), 1.0))
            self.alat.segarkan()
            self.alat.papan_berubah()

    # --- Laporan ---------------------------------------------------------

    def _pilih_pdf(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        berkas, _ = QFileDialog.getSaveFileName(
            self, "Simpan laporan", str(Path(folder) / f"Laporan {self.proyek.judul}.pdf"),
            "PDF (*.pdf)")
        if berkas:
            self.simpan_pdf(berkas)

    def simpan_pdf(self, berkas):
        try:
            laporan.simpan(berkas, self.proyek, self.kemajuan.data["proyek"][self.proyek.kunci])
        except OSError:
            self.umpan.tampilkan("salah", "Laporannya tidak bisa ditulis. Tutup dulu PDF-nya jika "
                                          "sedang terbuka.")
            return
        self.umpan.tampilkan("tepat", f"Tersimpan: {berkas}")

    # --- Pindah halaman --------------------------------------------------

    def masuk(self):
        self._bebaskan()
        if self.proyek and self.meja:
            self.meja.kembalikan(self.alat)
            self._tulis_keadaan()
            self._tulis_tombol()

    def keluar(self):
        self.alat.tuntaskan()
        self.meja = Meja(self.alat) if self.proyek else None

    def saat_dioperasikan(self):
        if self.proyek:
            self._tulis_keadaan()

    def _tulis_keadaan(self):
        """Peringatan tentang rangkaiannya, tanpa menimpa hasil pemeriksaan."""
        _, pesan = keadaan_meja(self.alat)
        self.keadaan.setText(pesan)
        self.keadaan.setVisible(bool(pesan))
