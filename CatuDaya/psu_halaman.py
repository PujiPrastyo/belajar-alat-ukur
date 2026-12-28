"""Halaman-halaman GPP-4323 di panel kanan."""

import psu_kasus
import psu_lembar
import psu_pelajaran
import psu_soal
import psu_ujian
import satuan
from halaman import Halaman, HalamanKemajuan, HalamanPelajaran, Kenali, Praktik
from halaman_kasus import HalamanKasusDasar
from halaman_lembar import HalamanLembarMisi
from halaman_lanjut import AlurHarian, HalamanMisi
from halaman_setel import HalamanSetelDasar
from halaman_ujian import HalamanUjian
from psu import BENDA
from psu_pelajaran import kosongkan
from widget import Daftar, Umpan, label, tombol


class PelajaranPsu(HalamanPelajaran):
    DAFTAR, JUDUL = psu_pelajaran.DAFTAR, "Jalur belajar GPP-4323"
    ISTILAH = psu_pelajaran.ISTILAH


class KenaliPsu(Kenali):
    BAGIAN, PERINTAH = psu_pelajaran.BAGIAN, "Klik bagian ini pada GPP-4323:"

    def _diklik(self, bagian):
        # Tombol dan terminal kanal lain yang tidak punya penjelasan sendiri.
        if bagian not in self.BAGIAN and not self.dijawab:
            nama = bagian.replace("OUT", "On/Off CH").replace("+", " +").replace("-", " −")
            self.umpan.tampilkan("salah", f"Itu {nama}. Coba lagi.")
            return
        super()._diklik(bagian)


class PraktikPsu(Praktik):
    MODUL = psu_pelajaran.ModulTugas
    SALAH_BACA = "Belum tepat. Baca sekali lagi angkanya, dan perhatikan satuannya."

    def saat_dioperasikan(self):
        super().saat_dioperasikan()
        b = self.alat.benda
        if b.rusak and not self.selesai:
            self.umpan.tampilkan("salah", f"{b.pesan_rusak} Tekan “Ulangi dari awal”.")


class HalamanSetel(HalamanSetelDasar):
    MODUL = psu_soal
    PETUNJUK = "Setel catu dayanya, lalu tekan Periksa."

    def _mulai(self):
        self.alat.benda = BENDA["r100"]()
        self.alat.pasang_kabel(None, None)

    def _bersih(self):
        psu_pelajaran.kosongkan(self.alat.psu)
        self.alat.sambung()

    def soal_baru(self):
        psu_pelajaran.kosongkan(self.alat.psu)
        self.alat.sambung()
        super().soal_baru()


class HarianPsu(AlurHarian, HalamanSetel):
    PEMBUKA = "Lima permintaan setiap hari."
    MODUL_HARIAN = psu_soal
    KOLOM_JAWABAN = ()

    def masuk(self):
        self._mulai()
        super().masuk()


class KasusCatuDaya(HalamanKasusDasar):
    """Alat yang tidak bekerja: nyalakan, baca layarnya, lalu pilih perbaikannya."""
    DAFTAR = psu_kasus.DAFTAR
    PETUNJUK = ("Nyalakan keluarannya, lalu lihat tegangan, arus, dan tulisan CV, CC, OVP, atau OCP. "
                "Letak kabelnya juga boleh dicurigai.")
    BERHASIL = "Berhasil. Catu dayanya sudah disetel seperti seharusnya."

    def _pasang(self, rusak):
        m, x = self.alat, self.kasus.siapkan(rusak)
        kosongkan(m.psu)
        m.psu.rangkai = x["rangkai"]
        for n, (volt, arus) in x["setelan"].items():
            m.psu.setel(n, "v", volt)
            m.psu.setel(n, "i", arus)
        for n in x["setelan"]:
            for medan in ("ovp", "ocp"):
                if x[medan]:
                    m.psu.setel(n, medan, x[medan])
                    setattr(m.psu.kanal[n], f"{medan}_nyala", True)
        m.benda = x["benda"]
        m.pasang_kabel(*x["kabel"])
        self.dinyalakan = rusak is None
        if rusak is None:
            for n in x["setelan"]:
                m.psu.kanal[n].keluar = True
        m.sambung()
        m.ubah()

    def saat_dioperasikan(self):
        if self.kasus is not None and any(
                self.alat.psu.kanal[n].keluar or self.alat.psu.kanal[n].trip
                for n in self.kasus.setelan):
            self.dinyalakan = True
        super().saat_dioperasikan()

    def _keadaan(self):
        b = self.alat.benda
        return (f"Di bendanya sekarang: {satuan.tulis(b.volt, 'V')}, {satuan.tulis(b.arus, 'A')}."
                if self.dinyalakan else "Keluarannya belum dinyalakan.")

    def _bahaya(self):
        b = self.alat.benda
        return f"{b.pesan_rusak} Pilih lagi kasusnya untuk mencoba dari awal." if b.rusak else ""

    def _kurang(self, _):
        return "" if self.dinyalakan else "Nyalakan keluarannya dulu, jangan menebak."

    def _tombol_ditekan(self):
        belum = not self.selesai
        super()._tombol_ditekan()
        if belum and self.selesai and self.umpan.property("status") == "tepat":
            self._pasang(None)               # terlihat bekerja lagi


class BebasPsu(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Coba bebas", "judul"))
        self.isi.addWidget(label("Pilih benda, seret ujung kabelnya ke terminal, setel kanalnya, "
                                 "lalu nyalakan. Tahan mouse di layar untuk memperbesarnya."))
        self.pilih = Daftar()
        for kunci, buat in BENDA.items():
            self.pilih.addItem(buat().nama, kunci)
        self.pilih.activated.connect(lambda _: self._ganti())
        self.uraian = label(nama="redup")
        self.keadaan = label(nama="tebal")
        self.umpan = Umpan()
        for w in (self.pilih, self.uraian, tombol("Pasang benda baru", self._ganti, "kecil"),
                  self.keadaan, self.umpan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        self._ganti()
        self.alat.pasang_kabel("1+", "1-")

    def _ganti(self):
        self.alat.ganti_benda(self.pilih.currentData())
        self.uraian.setText(self.alat.benda.uraian)
        self.saat_dioperasikan()

    def saat_dioperasikan(self):
        b, p = self.alat.benda, self.alat.psu
        self.keadaan.setText(f"Pada benda: {satuan.tulis(b.volt, 'V')}, "
                             f"{satuan.tulis(abs(b.arus), 'A')}, "
                             f"{satuan.tulis(abs(b.volt * b.arus), 'W')}.")
        putus = [f"CH{n} diputus {k.trip}." for n, k in p.kanal.items() if k.trip]
        if b.rusak:
            self.umpan.tampilkan("salah", b.pesan_rusak)
        elif putus:
            self.umpan.tampilkan("hampir", " ".join(putus))
        elif any(k.cc for k in p.kanal.values()):
            self.umpan.tampilkan("hampir", "CC: arusnya ditahan di batasnya, jadi tegangannya turun.")
        else:
            self.umpan.tampilkan()


class MisiPsu(HalamanMisi):
    MODUL, JUDUL = psu_pelajaran.ModulMisi, "Misi dengan GPP-4323 asli"
    COCOKKAN = False

    def keluar(self):
        psu_pelajaran.kosongkan(self.alat.psu)
        self.alat.sambung()


class UjianPsu(HalamanUjian):
    MODUL, JUDUL = psu_ujian, "Ujian GPP-4323"
    URAIAN = "teori dan menyetel dari permintaan"

    def _siapkan_alat(self, b):
        psu_pelajaran.kosongkan(self.alat.psu)
        self.alat.pasang_kabel(None, None)
        self.alat.terkunci = b.jenis == "teori"

    def _jawab(self, b):
        if b.jenis != "setel":
            return super()._jawab(b)
        b.benar, pesan, _ = psu_soal.periksa(b.isi, self.alat)
        b.dijawab = "tepat" if b.benar else pesan
        return True

    def _jadwalkan_ulang(self):
        for b in self.daftar:
            if b.jenis == "setel" and b.dijawab:
                self.kemajuan.catat_ulang(psu_soal.kunci(b.isi), b.benar)


class KemajuanPsu(HalamanKemajuan):
    JENIS, KESALAHAN = psu_soal.JENIS, psu_soal.KESALAHAN

    def _ringkas(self, k):
        d = k.data
        pecah = [x for x in psu_kasus.DAFTAR if k.jumlah_latihan(f"kasus_{x.kunci}")[0]]
        return (f"Pelajaran lulus: {len(d['pelajaran'])} dari {len(psu_pelajaran.DAFTAR)}.\n"
                f"Tugas praktik selesai: {len(d['tugas'])} dari {len(psu_pelajaran.TUGAS)}.\n"
                f"Kasus dipecahkan: {len(pecah)} dari {len(psu_kasus.DAFTAR)}.\n"
                f"Misi alat asli: {len(d['misi'])} dari {len(psu_pelajaran.MISI)}."
                + (f"\nNilai ujian terakhir: {d['ujian'][-1]['nilai']}." if d["ujian"] else ""))


class LembarPsu(HalamanLembarMisi):
    DAFTAR, ALAT, MISI = psu_lembar.DAFTAR, "GPP-4323", psu_pelajaran.MISI
    CONTOH = {"batas": "korslet", "teliti": "volt", "dalam": "nyala"}
