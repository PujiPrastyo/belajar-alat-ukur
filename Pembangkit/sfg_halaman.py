"""Halaman-halaman SFG-2110 di panel kanan."""

from PyQt5.QtWidgets import QCheckBox, QHBoxLayout

import satuan
import sfg_lembar
import sfg_pelajaran
import sfg_soal
import sfg_ujian
from halaman import Halaman, HalamanKemajuan, HalamanPelajaran, Kenali, Praktik
from halaman_lembar import HalamanLembarMisi
from halaman_lanjut import AlurHarian, HalamanMisi
from halaman_setel import HalamanSetelDasar
from halaman_ujian import HalamanUjian
from sfg import SinyalLuar, tulis_frekuensi
from widget import Daftar, Umpan, label, tombol


class PelajaranSfg(HalamanPelajaran):
    DAFTAR, JUDUL = sfg_pelajaran.DAFTAR, "Jalur belajar SFG-2110"
    ISTILAH = sfg_pelajaran.ISTILAH


class KenaliSfg(Kenali):
    BAGIAN, PERINTAH = sfg_pelajaran.BAGIAN, "Klik bagian ini pada SFG-2110:"


class PraktikSfg(Praktik):
    MODUL = sfg_pelajaran.ModulTugas

    def keluar(self):
        _bersihkan(self.alat)


def _bersihkan(alat):
    """Sweep, modulasi, counter, kotak uji, dan sinyal luar tidak terbawa ke halaman lain."""
    alat.ganti_kotak(None)
    alat.ganti_luar(None)
    alat.meja.beban = False
    g = alat.sfg
    g.modus, g.ext, g.hitung = "", False, False
    alat.o._ubah()


def _sambung(alat, dua=None):
    """CH1 di OUTPUT, dan CH2 di tempat lain atau dilepas."""
    for i, tempat in enumerate((0, dua)):
        if alat.tempat[i] != tempat:
            alat.pasang(i, tempat, langsung=True)
    alat.o.kanal[1].nyala = dua is not None
    alat.atur_kabel()


# --- Menyetel dari permintaan --------------------------------------------

class HalamanSetel(HalamanSetelDasar):
    MODUL = sfg_soal
    PETUNJUK = "Setel SFG-nya, lihat hasilnya di osiloskop, lalu tekan Periksa."

    def _mulai(self):
        self.alat.ganti_kotak(None)
        _sambung(self.alat)

    def _bersih(self):
        _bersihkan(self.alat)


class HarianSfg(AlurHarian, HalamanSetel):
    PEMBUKA = "Lima permintaan setiap hari."
    MODUL_HARIAN = sfg_soal
    KOLOM_JAWABAN = ()

    def masuk(self):
        self.alat.ganti_kotak(None)
        _sambung(self.alat)
        super().masuk()


# --- Kotak misteri -------------------------------------------------------

class HalamanMisteri(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.dijawab = None, False
        self.judul, self.tanya = label(nama="judul"), label(nama="tebal")
        self.isi.addWidget(self.judul)
        self.isi.addWidget(label("CH1 di masukan kotak, CH2 di keluarannya. Ubah frekuensi dan "
                                 "tegangan SFG, lalu bandingkan keduanya."))
        self.isi.addWidget(self.tanya)
        self.isi.addLayout(self._kolom_angka(self._tombol_ditekan))
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan, self.penjelasan = Umpan(), label()
        for w in (self.tombol, self.umpan, self.penjelasan):
            self.isi.addWidget(w)
        self.isi.addWidget(label("Tekan Autoset setelah frekuensinya banyak berubah. Tombol Measure "
                                 "menampilkan Vpp kedua kanal.", "redup"))
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        if self.soal is None:
            self.soal_baru()
        else:
            self._pasang()

    def keluar(self):
        _bersihkan(self.alat)

    def soal_baru(self):
        lama = self.soal
        while self.soal == lama:
            self.soal = sfg_soal.misteri()
        self.dijawab = False
        self.jawaban.clear()
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Periksa")
        siapkan_misteri(self.alat, self.soal)
        self._pasang()

    def _pasang(self):
        s = self.soal
        self.judul.setText(s.judul)
        self.tanya.setText(s.tanya)
        self.satuan.setText(s.satuan)
        self.alat.ganti_kotak(s.kotak(), s.judul)
        _sambung(self.alat, 2)
        self.alat.segarkan()

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        try:
            x = satuan.baca(self.jawaban.text().lower().replace("kali", "").replace("×", ""),
                            self.soal.satuan)
            if x <= 0:
                raise ValueError
        except ValueError:
            self.umpan.tampilkan("", "Tulis angkanya, misalnya "
                                     f"{'3,4 kHz' if self.soal.satuan == 'Hz' else '0,25 atau 5'}.")
            return
        status, pesan = sfg_soal.periksa_misteri(self.soal, x)
        self.dijawab = True
        self.umpan.tampilkan(status, pesan)
        self.penjelasan.setText(self.soal.jelaskan())
        self.tombol.setText("Kotak berikutnya")
        self.kemajuan.catat_latihan("misteri", status == "tepat")
        self.hasil.emit(status == "tepat", self.soal.jenis)


def siapkan_misteri(alat, soal):
    """Titik awal yang wajar: sinus 1 kHz, 4 Vpp, kedua kanal terlihat."""
    sfg_pelajaran._siap(f=1000, vpp=4.0)(alat.o)
    alat.ganti_kotak(soal.kotak(), soal.judul)
    _sambung(alat, 2)
    alat.o.kanal[1].nyala = True
    alat.o.autoset()
    alat.o.pesan = ""


# --- Coba bebas ----------------------------------------------------------

class BebasSfg(Halaman):
    KOTAK = (("Tanpa kotak uji", None), ("Tapis lolos rendah 1,5 kHz", ("rendah", 1040.0, 1e-7)),
             ("Tapis lolos tinggi 1,5 kHz", ("tinggi", 1e-7, 1040.0)),
             ("Penguat 5 kali", ("penguat", 5.0, 12.0)),
             ("Sinyal luar 1 kHz", ("luar", 1000.0)))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Coba bebas", "judul"))
        self.isi.addWidget(label("Klik kenop kecil untuk menarik atau menekannya. Seret atau putar roda "
                                 "mouse untuk memutarnya. Kabel CH1 dan CH2 bisa diseret ke colokan "
                                 "lain. Sinyal luar bisa masuk ke COUNTER INPUT atau EXT MOD."))
        self.pilih = Daftar()
        for nama, isi in self.KOTAK:
            self.pilih.addItem(nama, isi)
        self.pilih.activated.connect(lambda _: self._ganti())
        self.isi.addWidget(self.pilih)
        baris = QHBoxLayout()
        baris.addWidget(tombol("CH2 ke TTL", lambda: self._ch2(1), "kecil"))
        baris.addWidget(tombol("Autoset", lambda: self.alat.tekan("Autoset"), "kecil"))
        self.isi.addLayout(baris)
        self.lihat = QCheckBox("Tampilkan nilai sebenarnya")
        self.lihat.clicked.connect(lambda _: self.saat_dioperasikan())
        self.isi.addWidget(self.lihat)
        self.nilai = label(nama="tebal")
        self.umpan = Umpan()
        self.isi.addWidget(self.nilai)
        self.isi.addWidget(self.umpan)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        _sambung(self.alat)
        self._ganti()

    def keluar(self):
        _bersihkan(self.alat)

    def _ganti(self):
        isi = self.pilih.currentData()
        a = self.alat
        a.ganti_luar(None)
        if isi is None:
            a.ganti_kotak(None)
        elif isi[0] == "luar":
            a.ganti_luar(SinyalLuar(isi[1]))
        else:
            m = sfg_soal.Misteri(isi[0], isi[1], isi[1:] if isi[0] != "penguat" else isi[2:])
            a.ganti_kotak(m.kotak(), m.judul)
            self._ch2(2)
        self.saat_dioperasikan()

    @staticmethod
    def _modus(g):
        """Keterangan sweep, AM, atau FM yang sedang menyala."""
        if g.modus == "sweep":
            return (f" Sweep {'LOG' if g.waktu_tarik else 'LIN'} sampai "
                    f"{satuan.tulis(g.f_akhir, 'Hz')} dalam {satuan.tulis(g.lama_sweep, 's', 2)}.")
        if g.modus == "am":
            return f" AM {100 * g.am_dalam:.0f}%."
        if g.modus == "fm":
            return f" FM ±{satuan.tulis(50e3 * g.fm_simpang, 'Hz')}."
        return ""

    def _ch2(self, tempat):
        self.alat.pasang(1, tempat)
        self.alat.o.kanal[1].nyala = True
        self.alat.o._ubah()
        self.alat.segarkan()

    def saat_dioperasikan(self):
        m, g = self.alat.meja, self.alat.sfg
        teks, satu = tulis_frekuensi(g.f)
        self.nilai.setVisible(self.lihat.isChecked())
        self.nilai.setText(
            f"OUTPUT: {teks.replace('.', ',')} {satu}, {satuan.tulis(g.vpp * m.bagian, 'V')}pp, "
            f"offset {satuan.tulis(g.offset_volt * m.bagian, 'V')}." + self._modus(g)
            if g.nyala else "SFG mati.")
        if g.terpotong:
            self.umpan.tampilkan("hampir", "Puncaknya terpotong: AMPL dan offset melewati batas "
                                           f"±{10 * m.bagian:g} V.")
        else:
            self.umpan.tampilkan()


# --- Misi, ujian, kemajuan -----------------------------------------------

class MisiSfg(HalamanMisi):
    MODUL, JUDUL = sfg_pelajaran.ModulMisi, "Misi dengan SFG-2110 asli"
    COCOKKAN = False

    def keluar(self):
        super().keluar()
        _bersihkan(self.alat)

    def buka(self, m):
        _bersihkan(self.alat)
        super().buka(m)

    def _periksa(self):
        pilihan = self.pilihan.nomor()
        super()._periksa()
        if self.misi.kunci == "redam_offset" and pilihan >= 0:
            # Jawaban dari alat asli menentukan perilaku simulator.
            self.kemajuan.ubah_setelan("redam_offset", pilihan == 1)
            self.alat.sfg.redam_offset = pilihan == 1
            self.alat.sfg_berubah()


class UjianSfg(HalamanUjian):
    MODUL, JUDUL = sfg_ujian, "Ujian SFG-2110"
    URAIAN = "teori, menyetel dari permintaan, dan satu kotak misteri"

    def _siapkan_alat(self, b):
        a = self.alat
        if b.jenis == "misteri":
            siapkan_misteri(a, b.isi)
            return
        a.ganti_kotak(None)
        sfg_pelajaran._siap()(a.o)
        _sambung(a)
        a.terkunci = b.jenis == "teori"

    def _jawab(self, b):
        if b.jenis != "setel":
            return super()._jawab(b)
        b.benar, pesan, _ = sfg_soal.periksa(b.isi, self.alat.meja)
        b.dijawab = "tepat" if b.benar else pesan
        return True

    def _jadwalkan_ulang(self):
        for b in self.daftar:
            if b.jenis == "setel" and b.dijawab:
                self.kemajuan.catat_ulang(sfg_soal.kunci(b.isi), b.benar)

    def keluar(self):
        _bersihkan(self.alat)


class KemajuanSfg(HalamanKemajuan):
    JENIS, KESALAHAN = sfg_soal.JENIS, sfg_soal.KESALAHAN

    def _ringkas(self, k):
        benar, jumlah = k.jumlah_latihan("misteri")
        d = k.data
        return (f"Pelajaran lulus: {len(d['pelajaran'])} dari {len(sfg_pelajaran.DAFTAR)}.\n"
                f"Tugas praktik selesai: {len(d['tugas'])} dari {len(sfg_pelajaran.TUGAS)}.\n"
                f"Misi alat asli: {len(d['misi'])} dari {len(sfg_pelajaran.MISI)}.\n"
                + (f"Kotak misteri: {benar} benar dari {jumlah}." if jumlah else
                   "Kotak misteri: belum dicoba.")
                + (f"\nNilai ujian terakhir: {d['ujian'][-1]['nilai']}." if d["ujian"] else ""))


class LembarSfg(HalamanLembarMisi):
    DAFTAR, ALAT, MISI = sfg_lembar.DAFTAR, "SFG-2110", sfg_pelajaran.MISI
    CONTOH = {"beban": "maks", "redam": "redam", "ttl": "ttl"}
