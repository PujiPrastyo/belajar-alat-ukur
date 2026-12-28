"""Latihan harian, misi alat asli, klip ground, kasus perbaikan, dan meja gabungan."""

import random

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QLineEdit, QVBoxLayout, QWidget

import gabungan
import harian
import kasus
import klip
import misi
import satuan
from halaman import BacaLayar, Halaman
from osilo import VOLT_DIV, WAKTU_DIV
from widget import Daftar, PilihanGanda, Umpan, label, tombol


# --- Latihan harian ------------------------------------------------------

class AlurHarian:
    """Lima soal sehari untuk halaman kuis mana pun. Dipakai bersama kelas kuisnya."""
    PEMBUKA = "Lima soal membaca layar setiap hari."
    MODUL_HARIAN = harian
    KOLOM_JAWABAN = ("jawaban", "satuan")

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.jenis.hide()
        self.mudah.hide()
        self.berjalan, self.daftar, self.ke, self.benar = False, [], 0, 0
        self.nomor = label(nama="redup")
        self.pembuka = label()
        self.isi.insertWidget(0, self.nomor)
        self.isi.insertWidget(self.isi.indexOf(self.pertanyaan) + 1, self.pembuka)

    def masuk(self):
        self._bebaskan()
        if self.berjalan:
            self._tampilkan()
        else:
            self._awal("Latihan harian")

    def _awal(self, judul):
        self.alat.segarkan()
        self.pertanyaan.setText(judul)
        ulangan, runtun = len(self.kemajuan.jatuh_tempo()), self.kemajuan.runtun()
        baris = [f"{self.PEMBUKA} Soal yang pernah salah muncul lagi setelah 1, 3, 7, dan 14 "
                 "hari."]
        if ulangan:
            baris.append(f"Soal ulangan hari ini: {ulangan}.")
        if runtun:
            baris.append(f"Berturut-turut: {runtun} hari.")
        if self.kemajuan.harian_sudah():
            baris.append("Hari ini sudah selesai. Anda tetap boleh berlatih lagi.")
        self.pembuka.setText("\n\n".join(baris))
        self.pembuka.show()
        self.nomor.hide()
        for nama in self.KOLOM_JAWABAN:
            getattr(self, nama).hide()
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Mulai")

    def _ambil(self):
        return self.daftar[self.ke]

    def soal_baru(self):
        """Soal berikutnya dalam daftar, atau selesai."""
        if self.dijawab:
            self.ke += 1
        if self.ke >= len(self.daftar):
            self.berjalan = self.dijawab = False
            self.kemajuan.catat_harian()
            self._bebaskan()
            self._awal(f"Selesai: {self.benar} dari {len(self.daftar)} benar")
            return
        self.soal = None
        self.nomor.setText(f"Soal {self.ke + 1} dari {len(self.daftar)}")
        super().soal_baru()

    def _tombol_ditekan(self):
        if not self.berjalan:
            self.daftar, self.ke, self.benar = self.MODUL_HARIAN.susun(self.kemajuan), 0, 0
            self.berjalan, self.dijawab = True, False
            self.pembuka.hide()
            self.nomor.show()
            for nama in self.KOLOM_JAWABAN:
                getattr(self, nama).show()
            self.soal_baru()
            return
        belum = not self.dijawab
        super()._tombol_ditekan()
        if belum and self.dijawab:
            self.benar += self.umpan.property("status") == "tepat"
            if self.ke + 1 == len(self.daftar):
                self.tombol.setText("Selesai")


class Harian(AlurHarian, BacaLayar):
    pass


# --- Misi alat asli ------------------------------------------------------

class HalamanMisi(Halaman):
    cocokkan = pyqtSignal()
    MODUL, JUDUL, COCOKKAN = misi, "Misi dengan GDS-1022 asli", True

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.misi = None
        self.judul = label(nama="judul")
        self.isi.addWidget(self.judul)
        self.daftar = QWidget()
        kotak = QVBoxLayout(self.daftar)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(6)
        self.status = label()
        kotak.addWidget(self.status)
        self.tombol_misi = []
        for m in self.MODUL.DAFTAR:
            t = tombol("", lambda m=m: self.buka(m), "pelajaran")
            self.tombol_misi.append(t)
            kotak.addWidget(t)
        if self.COCOKKAN:
            kotak.addWidget(tombol("Cocokkan simulator dengan alat Anda", self.cocokkan.emit,
                                   "kecil"))
        self.isi.addWidget(self.daftar)
        self.rinci = QWidget()
        kotak = QVBoxLayout(self.rinci)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(9)
        self.siapkan, self.langkah, self.tanya = label(), label(), label(nama="tebal")
        self.jawaban = QLineEdit()
        self.jawaban.returnPressed.connect(self._periksa)
        self.pilihan = PilihanGanda()
        self.umpan = Umpan()
        self.tombol_lanjut = tombol("Misi berikutnya", self._lanjut)
        self.tombol = tombol("Periksa hasil", self._periksa)
        for w in (self.siapkan, self.langkah, self.tanya, self.jawaban, self.pilihan, self.tombol,
                  self.umpan, self.tombol_lanjut,
                  tombol("Kembali ke daftar", self.masuk, "kecil")):
            kotak.addWidget(w)
        self.isi.addWidget(self.rinci)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        self.alat.segarkan()
        selesai = sum(self.kemajuan.data["misi"].count(m.kunci) for m in self.MODUL.DAFTAR)
        self.judul.setText(self.JUDUL)
        self.status.setText(f"{selesai} dari {len(self.MODUL.DAFTAR)} misi selesai. Kerjakan di alat "
                            "Anda; simulator menunjukkan contohnya.")
        for i, (m, t) in enumerate(zip(self.MODUL.DAFTAR, self.tombol_misi), 1):
            tanda = "✓" if m.kunci in self.kemajuan.data["misi"] else "○"
            t.setText(f"{tanda}  {i}. {m.judul}")
        self.rinci.hide()
        self.daftar.show()

    def keluar(self):
        self.alat.uji.atur(1000.0, 0.5)

    def buka(self, m):
        self.misi = m
        self.judul.setText(f"{self.MODUL.DAFTAR.index(m) + 1}. {m.judul}")
        self.siapkan.setText(f"Siapkan: {m.siapkan}")
        self.langkah.setText(m.langkah)
        self.tanya.setText(f"{m.tanya} ({m.satuan})" if m.tanya else "Yang Anda lihat:")
        self.jawaban.setVisible(bool(m.rentang))
        self.jawaban.clear()
        self.pilihan.setVisible(bool(m.pilihan))
        self.pilihan.isi([p[0] for p in m.pilihan])
        self.umpan.tampilkan()
        self.tombol_lanjut.hide()
        self.daftar.hide()
        self.rinci.show()
        a = self.alat
        sumber, tempat = m.contoh(a.o)
        a.ganti_sumber(sumber)
        a.pasang(0, tempat)
        a.pasang(1, None)
        a.segarkan()

    def _periksa(self):
        m = self.misi
        if m.pilihan:
            i = self.pilihan.nomor()
            if i < 0:
                self.umpan.tampilkan("", "Pilih dulu yang Anda lihat di alat asli.")
                return
            status, pesan = m.pilihan[i][1:]
        else:
            try:
                status, pesan = self.MODUL.periksa_angka(m, satuan.baca(self.jawaban.text(), m.satuan))
            except ValueError:
                contoh = satuan.CONTOH.get(m.satuan, "45")
                self.umpan.tampilkan("", f"Tulis angkanya, misalnya {contoh}.")
                return
        self.umpan.tampilkan(status, pesan)
        if status == "tepat":
            self.kemajuan.catat("misi", m.kunci)
            self.tombol_lanjut.setVisible(m is not self.MODUL.DAFTAR[-1])
        self.hasil.emit(status == "tepat", m.kunci)

    def _lanjut(self):
        self.buka(self.MODUL.DAFTAR[self.MODUL.DAFTAR.index(self.misi) + 1])


# --- Klip ground ---------------------------------------------------------

class HalamanKlip(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Klip ground", "judul"))
        self.isi.addWidget(label("Seret klip hitam ke titik A, B, atau C, lalu lihat akibatnya. Di "
                                 "simulator ini semuanya aman dicoba."))
        self.jenis = Daftar()
        for kunci, (nama, _) in klip.RangkaianKlip.JENIS.items():
            self.jenis.addItem(nama, kunci)
        self.jenis.setCurrentIndex(1)
        self.jenis.activated.connect(lambda _: self._ganti())
        self.keterangan = label(nama="redup")
        self.keadaan = Umpan()
        self.lepas = tombol("Lepas kedua klip", self._ganti, "kecil")
        self.tanya = label(nama="tebal")
        self.pilihan = PilihanGanda()
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan = Umpan()
        for w in (self.jenis, self.keterangan, self.lepas, self.keadaan):
            self.isi.addWidget(w)
        self.isi.addSpacing(8)
        for w in (self.tanya, self.pilihan, self.tombol, self.umpan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        self.tebakan = None
        self._tebakan_baru()

    def masuk(self):
        self._bebaskan()
        o = self.alat.o
        o.awal()
        for k in o.kanal:
            k.redam, k.probe, k.komp, k.nyala = 10, 10, 0.0, True
            k.i_volt = VOLT_DIV.index(0.5)
        o.kanal[0].posisi, o.kanal[1].posisi = 0.0, -3.0
        o.level, o.i_waktu = 2.0, WAKTU_DIV.index(2.5e-4)
        self._ganti()
        for i in (0, 1):
            self.alat.pasang(i, i)

    def _ganti(self):
        s = klip.RangkaianKlip(self.jenis.currentData())
        self.keterangan.setText(s.keterangan)
        o = self.alat.o
        pln = s.jenis == "pln"
        for k in o.kanal:
            k.i_volt = VOLT_DIV.index(5.0 if pln else 0.5)
            k.probe = k.redam = 10
        o.i_waktu, o.level = WAKTU_DIV.index(5e-3 if pln else 2.5e-4), 50.0 if pln else 2.0
        self.alat.ganti_sumber(s)
        self.saat_dioperasikan()

    def saat_dioperasikan(self):
        s = self.alat.sumber
        if hasattr(s, "klip"):
            self.keadaan.tampilkan(*s.penjelasan())

    def _tebakan_baru(self):
        self.tebakan = random.choice([t for t in klip.TEBAKAN if t != self.tebakan])
        jenis, satu, dua, _ = self.tebakan
        letak = [f"klip CH{i + 1} di {'ABC'[k]}" for i, k in enumerate((satu, dua))
                 if k is not None]
        nama = {"baterai": "Rangkaian baterai", "bumi": "Catu daya dengan C di ground"}[jenis]
        self.tanya.setText(f"{nama}, {' dan '.join(letak)}. Apa akibatnya?")
        self.pilihan.isi((klip.AMAN, klip.BERUBAH, klip.RUSAK))
        self.umpan.tampilkan()
        self.tombol.setText("Periksa")
        self.dijawab = False

    def _tombol_ditekan(self):
        if self.dijawab:
            self._tebakan_baru()
            return
        i = self.pilihan.nomor()
        if i < 0:
            self.umpan.tampilkan("", "Pilih dulu tebakan Anda.")
            return
        jenis, satu, dua, jawaban = self.tebakan
        benar = (klip.AMAN, klip.BERUBAH, klip.RUSAK)[i] == jawaban
        self.dijawab = True
        self.umpan.tampilkan(*(("tepat", "Benar! Lihat hasilnya di meja.") if benar else
                               ("salah", f"Jawabannya: {jawaban.lower()}.")))
        self.tombol.setText("Soal berikutnya")
        self.jenis.setCurrentIndex(self.jenis.findData(jenis))
        self._ganti()
        for kanal, titik in enumerate((satu, dua)):
            if titik is not None:
                self.alat.atur_klip(kanal, titik)
        self.kemajuan.catat_latihan("klip", benar)
        self.hasil.emit(benar, "klip")


# --- Kasus perbaikan -----------------------------------------------------

def atur_layar(o):
    """Menyetel layar supaya semua sinyalnya terlihat jelas, juga tegangan yang rata."""
    o.pesan = ""
    o.autoset()
    if o.pesan:  # tegangan DC tidak ditangkap Autoset
        o.pesan = ""
        o.i_waktu = WAKTU_DIV.index(2.5e-3)
        for k in o.kanal:
            puncak = max(map(abs, k.ujung()))
            if puncak > 0:
                k.posisi = 0.0
                k.i_volt = next((j for j, v in enumerate(VOLT_DIV)
                                 if puncak / (v * k.probe) <= 3.5), len(VOLT_DIV) - 1)
    o._ubah()


class HalamanKasus(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.kasus, self.rusak, self.selesai = None, None, False
        self.dilihat = set()
        self.judul = label(nama="judul")
        self.cerita = label()
        self.titik = label(nama="redup")
        self.pilihan = Daftar()
        self.tombol = tombol("Perbaiki", self._tombol_ditekan)
        self.umpan = Umpan()
        self.bukti = label()
        for w in (self.judul, self.cerita, self.titik, self.pilihan, self.tombol, self.umpan,
                  self.bukti):
            self.isi.addWidget(w)
        self.isi.addWidget(label("Autoset tidak menangkap tegangan yang rata. Untuk itu, atur "
                                 "VOLTS/DIV sendiri dan bandingkan garisnya dengan tanda 1▸. "
                                 "Sinyal kecil di atas DC: pakai Coupling ~.",
                                 "redup"))
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        if self.kasus is None:
            self.kasus_baru()
        else:
            self._siapkan()

    def kasus_baru(self):
        self.mulai(random.choice([k for k in kasus.DAFTAR if k is not self.kasus]))

    def mulai(self, k):
        self.kasus = k
        self.rusak = random.choice(list(self.kasus.tindakan))
        self._siapkan()

    def _siapkan(self):
        k, a = self.kasus, self.alat
        self.selesai, self.dilihat = False, set()
        a.o.awal()
        for kanal in a.o.kanal:
            kanal.redam, kanal.probe, kanal.komp = 10, 10, 0.0
        for i in (0, 1):
            a.pasang(i, None)
        a.ganti_sumber(k.sumber(self.rusak))
        self.judul.setText(k.judul)
        self.cerita.setText(k.cerita)
        self.pilihan.clear()
        self.pilihan.addItem("Pilih perbaikannya…", None)
        for kunci in random.sample(list(k.tindakan), len(k.tindakan)):
            self.pilihan.addItem(k.tindakan[kunci], kunci)
        self.umpan.tampilkan()
        self.bukti.clear()
        self.tombol.setText("Perbaiki")
        self.saat_dioperasikan()

    def saat_dioperasikan(self):
        if self.kasus is None:
            return
        nama = self.alat.sumber.titik
        self.dilihat |= {t for t in self.alat.tempat if isinstance(t, int) and t < len(nama)}
        self.titik.setText("Titik yang sudah diperiksa: "
                           + (", ".join(nama[t] for t in sorted(self.dilihat)) or "belum ada") + ".")

    def _tombol_ditekan(self):
        if self.selesai:
            self.kasus_baru()
            return
        if not self.dilihat:
            self.umpan.tampilkan("", "Seret probe ke titik ukur dulu, jangan menebak.")
            return
        pilihan = self.pilihan.currentData()
        if pilihan is None:
            self.umpan.tampilkan("", "Pilih dulu perbaikannya dari daftar.")
            return
        benar = pilihan == self.rusak
        self.selesai = True
        self.umpan.tampilkan(*(("tepat", "Berhasil. Layar sekarang menunjukkan sinyal yang sehat.")
                               if benar else
                               ("salah", "Masih rusak. Yang benar: "
                                         f"{self.kasus.tindakan[self.rusak].lower()}.")))
        self.bukti.setText(self.kasus.bukti[self.rusak])
        self.tombol.setText("Kasus berikutnya")
        if benar:
            self.alat.ganti_sumber(self.kasus.sumber())
            atur_layar(self.alat.o)
        self.kemajuan.catat_latihan("kasus", benar)
        self.hasil.emit(benar, "kasus")


# --- Meja gabungan -------------------------------------------------------

class HalamanGabungan(Halaman):
    """Osiloskop dan multimeter mengukur titik yang sama."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.dijawab = None, False
        self.isi.addWidget(label("Osiloskop dan multimeter", "judul"))
        self.isi.addWidget(label("Keduanya mengukur titik yang sama. Baca gelombangnya, lalu "
                                 "perkirakan angka multimeternya."))
        self.tanya = label(nama="tebal")
        self.isi.addWidget(self.tanya)
        self.isi.addLayout(self._kolom_angka(self._tombol_ditekan))
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan = Umpan()
        self.penjelasan = label()
        self.lanjutan = label(nama="redup")
        for w in (self.tombol, self.umpan, self.penjelasan, self.lanjutan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        self.satuan.setText("V")
        alat.mode_meter.connect(self._ganti_mode)

    def masuk(self):
        self._bebaskan()
        if self.soal is None:
            self.soal_baru()
        else:
            self._tampilkan()

    def keluar(self):
        self.alat.meter = None

    def soal_baru(self):
        lama = self.soal
        while self.soal == lama:
            self.soal = gabungan.buat()
        self.dijawab = False
        self.jawaban.clear()
        self.tanya.setText(self.soal.tanya)
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.lanjutan.clear()
        self.tombol.setText("Periksa")
        self._tampilkan()

    def _tampilkan(self):
        a = self.alat
        a.ganti_sumber(self.soal.pasang(a.o))
        a.terkunci = not self.dijawab
        a.o.sembunyi = not self.dijawab
        a.pasang(0, 0)
        a.pasang(1, None)
        a.atur_meter(self.soal.mode, self._bacaan(self.soal.mode) if self.dijawab else None)
        a.segarkan()
        self.jawaban.setFocus()

    def _bacaan(self, mode):
        return gabungan.multimeter(self.alat.sumber, 0, mode)

    def _ganti_mode(self, mode):
        if self.dijawab and self.alat.meter is not None:
            volt = self._bacaan(mode)
            self.alat.atur_meter(mode, volt)
            self.lanjutan.setText(f"{mode} menunjukkan {satuan.tulis(volt, 'V')}.")

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        x = self._baca_angka("V")
        if x is None:
            return
        status, pesan = gabungan.periksa(self.soal, x)
        self.dijawab = True
        self.umpan.tampilkan(status, pesan)
        self.penjelasan.setText(self.soal.jelaskan())
        self.lanjutan.setText("Coba klik DCV dan ACV pada multimeternya untuk membandingkan.")
        self.tombol.setText("Soal berikutnya")
        self.alat.terkunci = self.alat.o.sembunyi = False
        self.alat.atur_meter(self.soal.mode, self._bacaan(self.soal.mode))
        self.kemajuan.catat_latihan("gabungan", status == "tepat")
        self.hasil.emit(status == "tepat", self.soal.jenis)
