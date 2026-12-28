"""Halaman-halaman DE-5000 di panel kanan."""

import lcr_kasus
import lcr_lembar
import lcr_pelajaran
import lcr_soal
import lcr_ujian
from halaman import Halaman, HalamanKemajuan, HalamanPelajaran, Kenali, Praktik
from halaman_kasus import HalamanKasusDasar
from halaman_lanjut import AlurHarian, HalamanMisi
from halaman_lembar import HalamanLembarAlat
from halaman_setel import HalamanSetelDasar
from halaman_ujian import HalamanUjian
from lcr_komponen import KELOMPOK, SEMUA, pilih
from widget import Daftar, Umpan, label, tombol


class PelajaranLcr(HalamanPelajaran):
    DAFTAR, JUDUL = lcr_pelajaran.DAFTAR, "Jalur belajar DE-5000"
    ISTILAH = lcr_pelajaran.ISTILAH


class KenaliLcr(Kenali):
    BAGIAN, PERINTAH = lcr_pelajaran.BAGIAN, "Klik bagian ini pada DE-5000:"

    def masuk(self):
        self.alat.awal()
        super().masuk()


class PraktikLcr(Praktik):
    MODUL = lcr_pelajaran.ModulTugas
    SALAH_BACA = "Belum tepat. Baca sekali lagi angkanya, dan perhatikan awalan satuannya."

    def saat_dioperasikan(self):
        super().saat_dioperasikan()
        if self.alat.pesan and not self.selesai:
            self.umpan.tampilkan("salah", self.alat.pesan)


class HalamanUkur(HalamanSetelDasar):
    """Komponen acak: setel alatnya, lalu tulis hasilnya."""
    MODUL = lcr_soal
    PETUNJUK = "Tahan mouse di layar alat untuk memperbesarnya."

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.insertLayout(self.isi.indexOf(self.pertanyaan) + 1,
                              self._kolom_angka(self._tombol_ditekan))

    def _mulai(self):
        self.alat.awal()

    def _bersih(self):
        self.alat.awal()

    def _tampilkan(self):
        s = self.soal
        self.alat.awal(komponen=s.buat_komponen())
        self.satuan.setText(s.satuan)
        super()._tampilkan()
        self.jawaban.setFocus()

    def soal_baru(self):
        self.jawaban.clear()
        super().soal_baru()

    def saat_dioperasikan(self):
        pass

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        x = self._baca_angka(self.soal.satuan)
        if x is None:
            return
        status, pesan, kesalahan = lcr_soal.periksa(self.soal, x)
        self.dijawab = True
        self.kemajuan.catat_baca(self.soal.jenis, status == "tepat", kesalahan)
        self.kemajuan.catat_ulang(lcr_soal.kunci(self.soal), status == "tepat")
        self.umpan.tampilkan(status, pesan)
        self.penjelasan.setText("" if status == "tepat" else
                                "Urutannya:\n" + lcr_soal.langkah(self.soal))
        self.tombol.setText("Soal berikutnya")
        self.hasil.emit(status == "tepat", self.soal.jenis)


class HarianLcr(AlurHarian, HalamanUkur):
    PEMBUKA = "Lima pengukuran setiap hari."
    MODUL_HARIAN = lcr_soal

    def masuk(self):
        self._mulai()
        super().masuk()


class KasusLcrMeter(HalamanKasusDasar):
    """Satu dari beberapa komponen yang dilepas rusak."""
    DAFTAR = lcr_kasus.DAFTAR
    PETUNJUK = ("Klik komponennya di kotak biru untuk menjepitnya. Bandingkan hasilnya dengan yang "
                "tertulis.")
    BERHASIL = "Berhasil. Setelah komponennya diganti, barangnya bekerja lagi."

    def _pasang(self, rusak):
        self.komponen, self.diukur = self.kasus.komponen(rusak), set()
        # Kabelnya belum dinolkan hanya di kasus yang memang memintanya.
        self.alat.awal(nol=self.kasus.nol, rak=self.komponen)

    def _keadaan(self):
        k = self.alat.terpasang
        if k and self.alat.lcr.nyala and not self.alat.lcr.cal:
            self.diukur.add(k.kunci)
        return "Sudah diukur: " + (", ".join(sorted(self.diukur)) or "belum ada") + "."

    def _kurang(self, pilihan):
        nama = pilihan.partition("|")[0]
        return "" if nama in self.diukur else f"Jepit dan ukur {nama} dulu, jangan menebak."

    def _bukti(self):
        return lcr_kasus.bukti(self.kasus, self.rusak, self.komponen)


class BebasLcr(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Coba bebas", "judul"))
        self.isi.addWidget(label("Klik komponen di kotak biru untuk menjepitnya, atau seret "
                                 "jepitannya. Tahan mouse di layar untuk memperbesarnya."))
        self.pilih = Daftar()
        for nama in KELOMPOK:
            self.pilih.addItem(nama, nama)
        self.pilih.activated.connect(lambda _: self._ganti())
        self.nama = label(nama="tebal")
        self.uraian = label()
        self.umpan = Umpan()
        self.nol = tombol("", self._ganti_nol, "kecil")
        for w in (self.pilih, self.nama, self.uraian, self.umpan, self.nol):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        self.alat.awal()
        self._ganti()

    def _ganti(self):
        a = self.alat
        a.isi_rak(pilih(*KELOMPOK[self.pilih.currentData()]))
        a.ganti_komponen(a.rak[0], jepit=not a.rak[0].muatan)
        self.saat_dioperasikan()

    def _ganti_nol(self):
        a = self.alat.lcr
        a.nol_buka = a.nol_pendek = not (a.nol_buka and a.nol_pendek)
        self.alat.ubah()

    def saat_catatan(self, teks):
        if teks:
            self.umpan.tampilkan("", teks)

    def saat_dioperasikan(self):
        a, k = self.alat, self.alat.komponen
        self.nama.setText(k.nama if k else "")
        self.uraian.setText(k.uraian if k else "")
        nol = a.lcr.nol_buka and a.lcr.nol_pendek
        self.nol.setText("Kembalikan ke belum dinolkan" if nol else "Nolkan langsung tanpa CAL")
        b = a.bacaan
        if a.pesan:
            self.umpan.tampilkan("salah", a.pesan)
        elif a.terpasang and b.kode == "ol":
            self.umpan.tampilkan("hampir", "OL: di luar batas ukur pada frekuensi ini. Coba "
                                           "frekuensi lain.")
        elif a.terpasang and b.otomatis and b.jenis != a.komponen.dut.jenis:
            self.umpan.tampilkan("hampir", "Di frekuensi ini komponennya lebih mirip "
                                 f"{lcr_soal.NAMA[b.jenis]}. Coba tekan FREQ.")
        elif not nol:
            self.umpan.tampilkan("", "Kabel jepitnya belum dinolkan, jadi hasilnya sedikit meleset.")
        else:
            self.umpan.tampilkan()


class MisiLcr(HalamanMisi):
    MODUL, JUDUL = lcr_pelajaran.ModulMisi, "Misi dengan DE-5000 asli"
    COCOKKAN = False

    def masuk(self):
        self.alat.awal()
        super().masuk()

    def keluar(self):
        self.alat.awal()


class LembarLcr(HalamanLembarAlat):
    DAFTAR, ALAT = lcr_lembar.DAFTAR, "DE-5000"
    CONTOH = {"film": "c104", "elko": "elko", "induktor": "l1m"}

    def _pasang(self, lembar):
        kabel = lembar is not None and lembar.kunci == "kabel"
        self.alat.awal(nol=not kabel, komponen=SEMUA.get(self.CONTOH.get(lembar and lembar.kunci)))


class UjianLcr(HalamanUjian):
    MODUL, JUDUL = lcr_ujian, "Ujian DE-5000"
    URAIAN = "teori dan mengukur komponen"

    def _siapkan_alat(self, b):
        self.alat.awal(komponen=b.isi.buat_komponen() if b.jenis == "ukur" else None)
        self.alat.terkunci = b.jenis == "teori"

    def _jadwalkan_ulang(self):
        for b in self.daftar:
            if b.jenis == "ukur" and b.dijawab:
                self.kemajuan.catat_ulang(lcr_soal.kunci(b.isi), b.benar)


class KemajuanLcr(HalamanKemajuan):
    JENIS, KESALAHAN = lcr_soal.JENIS, lcr_soal.KESALAHAN

    def _ringkas(self, k):
        d = k.data
        pecah = [x for x in lcr_kasus.DAFTAR if k.jumlah_latihan(f"kasus_{x.kunci}")[0]]
        return (f"Pelajaran lulus: {len(d['pelajaran'])} dari {len(lcr_pelajaran.DAFTAR)}.\n"
                f"Tugas praktik selesai: {len(d['tugas'])} dari {len(lcr_pelajaran.TUGAS)}.\n"
                f"Kasus dipecahkan: {len(pecah)} dari {len(lcr_kasus.DAFTAR)}.\n"
                f"Misi alat asli: {len(d['misi'])} dari {len(lcr_pelajaran.MISI)}."
                + (f"\nNilai ujian terakhir: {d['ujian'][-1]['nilai']}." if d["ujian"] else ""))
