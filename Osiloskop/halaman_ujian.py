"""Halaman ujian berwaktu dan daftar materi yang perlu diulang."""

from PyQt5.QtCore import QTimer, pyqtSignal

import harian
import satuan
import ujian
from halaman import Halaman
from widget import PilihanGanda, Umpan, label, tombol


class HalamanUjian(Halaman):
    ulangi = pyqtSignal(str)      # kunci materi yang ingin dibuka lagi
    MODUL, JUDUL = ujian, "Ujian osiloskop"
    URAIAN = "membaca layar, teori, klip ground, dan kasus perbaikan"

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.berjalan, self.daftar, self.ke, self.sisa = False, [], 0, 0
        self.nomor = label(nama="redup")
        self.judul = label(self.JUDUL, "judul")
        self.uraian = label()
        self.tanya = label(nama="tebal")
        self.isi.addWidget(self.judul)
        self.isi.addWidget(self.nomor)
        self.isi.addWidget(self.uraian)
        self.isi.addWidget(self.tanya)
        self.isi.addLayout(self._kolom_angka(self._tombol_ditekan))
        self.pilihan = PilihanGanda()
        self.tombol = tombol("Mulai ujian", self._tombol_ditekan)
        self.umpan = Umpan()
        self.tombol_ulang = tombol("", lambda: self.ulangi.emit(self._lemah[0]), "kecil")
        self.pembahasan = label()
        for w in (self.pilihan, self.tombol, self.umpan, self.tombol_ulang, self.pembahasan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        self._lemah = []
        self.jam = QTimer(self, interval=1000)
        self.jam.timeout.connect(self._detik)

    def masuk(self):
        self._bebaskan()
        if self.berjalan:
            self._tampilkan()
        elif self.daftar:
            self.alat.segarkan()          # hasil ujian terakhir masih terlihat
        else:
            self._awal()

    def _awal(self):
        riwayat = self.kemajuan.data["ujian"]
        jumlah = sum(n for _, n in self.MODUL.SUSUNAN)
        self.uraian.setText(
            f"{jumlah} soal campuran dalam {self.MODUL.WAKTU // 60} menit: {self.URAIAN}. "
            f"Pembahasannya muncul di akhir. Nilai lulus {self.MODUL.NILAI_LULUS}.\n\nWaktu tetap berjalan walaupun Anda membuka halaman lain."
            + ("\n\nNilai sebelumnya: " + ", ".join(str(u["nilai"]) for u in riwayat[-5:]) + "."
               if riwayat else ""))
        for w in (self.nomor, self.tanya, self.jawaban, self.satuan, self.pilihan,
                  self.pembahasan):
            w.hide()
        self.umpan.tampilkan()
        self._tawarkan(self.MODUL.perlu_diulang(riwayat))
        self.tombol.setText("Mulai ujian")
        self.alat.segarkan()

    def _tawarkan(self, lemah):
        self._lemah = lemah
        self.tombol_ulang.setVisible(bool(lemah))
        if lemah:
            self.tombol_ulang.setText(f"Ulangi: {self.MODUL.nama_materi(lemah[0])}")

    # --- Selama ujian ----------------------------------------------------

    def _tombol_ditekan(self):
        if not self.berjalan:
            self.mulai(self.MODUL.buat())
            return
        if not self._jawab(self.daftar[self.ke]):
            return
        self.ke += 1
        if self.ke == len(self.daftar):
            self._selesai()
        else:
            self._tampilkan()

    def _jawab(self, b):
        """Mencatat jawaban soal b. False jika belum ada jawaban yang bisa dinilai."""
        if b.satuan:
            x = self._baca_angka(b.satuan)
            if x is None:
                return False
            b.jawab_angka(x)
            return True
        i = self.pilihan.nomor()
        if i < 0:
            self.umpan.tampilkan("", "Pilih dulu jawabannya.")
            return False
        b.jawab_pilihan(i)
        return True

    def mulai(self, daftar):
        self.daftar, self.ke, self.sisa, self.berjalan = daftar, 0, self.MODUL.WAKTU, True
        self.judul.setText(self.JUDUL)
        self.uraian.hide()
        self.pembahasan.hide()
        self.tombol_ulang.hide()
        self.nomor.show()
        self.tanya.show()
        self.jam.start()
        self._tampilkan()

    def _detik(self):
        self.sisa -= 1
        self._tulis_waktu()
        if self.sisa <= 0:
            self._selesai("Waktunya habis. ")

    def _tulis_waktu(self):
        sisa = max(self.sisa, 0)
        self.nomor.setText(f"Soal {self.ke + 1} dari {len(self.daftar)} · sisa waktu "
                           f"{sisa // 60}:{sisa % 60:02d}")

    def _tampilkan(self):
        b, a = self.daftar[self.ke], self.alat
        self._bebaskan()
        self._tulis_waktu()
        self.tanya.setText(b.tanya)
        self.umpan.tampilkan()
        self.jawaban.clear()
        self.jawaban.setVisible(bool(b.satuan))
        self.satuan.setVisible(bool(b.satuan))
        self.satuan.setText(b.satuan)
        self.pilihan.setVisible(not b.satuan)
        self.pilihan.isi([t for t, _ in b.pilihan])
        self.tombol.setText("Jawab" if self.ke + 1 < len(self.daftar) else "Jawab dan selesai")
        self._siapkan_alat(b)
        a.segarkan()

    def _siapkan_alat(self, b):
        a = self.alat
        for i in (0, 1):
            a.pasang(i, None, langsung=True)
        if b.satuan:
            a.ganti_sumber(b.isi.pasang(a.o))
            a.terkunci = a.o.sembunyi = True
            for i in (0, 1):
                a.pasang(i, i if a.o.kanal[i].nyala else None, langsung=True)
        elif b.jenis == "kasus":
            a.o.awal()
            for k in a.o.kanal:
                k.redam, k.probe, k.komp = 10, 10, 0.0
            a.ganti_sumber(b.isi[0].sumber(b.isi[1]))
        else:
            a.o.awal()                    # soal teori dan klip dijawab tanpa alat
            a.terkunci = True

    def _jadwalkan_ulang(self):
        """Soal yang salah masuk ke latihan harian."""
        for b in self.daftar:
            if b.jenis == "baca" and b.dijawab:
                self.kemajuan.catat_ulang(harian.kunci(b.isi), b.benar)

    # --- Hasil -----------------------------------------------------------

    def _selesai(self, awalan=""):
        self.jam.stop()
        self.berjalan = False
        nilai, salah = self.MODUL.nilai(self.daftar), [b for b in self.daftar if not b.benar]
        self.kemajuan.catat_ujian(nilai, self.MODUL.WAKTU - max(self.sisa, 0),
                                  sorted({b.materi for b in salah}))
        self._jadwalkan_ulang()
        self._bebaskan()
        self.judul.setText(f"Nilai Anda {nilai}")
        self.uraian.setText(f"{awalan}{len(self.daftar) - len(salah)} dari {len(self.daftar)} soal "
                            "benar.")
        self.uraian.show()
        for w in (self.nomor, self.tanya, self.jawaban, self.satuan, self.pilihan):
            w.hide()
        lulus = nilai >= self.MODUL.NILAI_LULUS
        self.umpan.tampilkan(*(("tepat", "Lulus!") if lulus else
                               ("hampir", f"Belum lulus. Nilai lulus {self.MODUL.NILAI_LULUS}.")))
        self._tawarkan(self.MODUL.perlu_diulang(self.kemajuan.data["ujian"][-1:]))
        self.pembahasan.setText("\n\n".join(
            f"✗ {b.tanya}\nJawaban Anda: {b.dijawab or 'kosong'}\nSeharusnya: {b.kunci_jawaban}\n"
            f"Materi: {self.MODUL.nama_materi(b.materi)}" for b in salah) or "Semua jawaban benar.")
        self.pembahasan.show()
        self.tombol.setText("Ujian lagi")
        self.alat.segarkan()
        self.hasil.emit(lulus, "ujian")
