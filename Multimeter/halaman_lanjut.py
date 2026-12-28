"""Latihan harian, misi alat asli, pengaruh alat, kasus, rakit, dan digital."""

import math
import random

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QButtonGroup, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

import benda as bnd
import harian
import kasus
import meter
import misi
import mm_lembar
import pelajaran
import soal
from halaman import GAWAT, Halaman, HalamanUkur, pesan_bacaan
from halaman_belajar import SesiSoal
from halaman_lembar import HalamanLembarAlat
from ukur import adj_pas, ukur
from widget import Daftar, PilihanGanda, TombolProbe, Umpan, label, tombol


# --- Latihan harian ------------------------------------------------------

class Harian(SesiSoal):
    susun = staticmethod(harian.susun)

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.dijawab = False
        self._awal()

    def _awal(self):
        super()._awal()
        self.umpan.tampilkan()
        self.judul.setText("Latihan harian")
        ulangan, runtun = len(self.kemajuan.jatuh_tempo()), self.kemajuan.runtun()
        baris = [f"Lima soal setiap hari. Soal yang pernah salah muncul lagi setelah "
                 f"{', '.join(map(str, harian.JEDA[:-1]))}, dan {harian.JEDA[-1]} hari sampai "
                 "Anda ingat."]
        if ulangan:
            baris.append(f"Soal ulangan hari ini: {ulangan}.")
        if runtun:
            baris.append(f"Berturut-turut: {runtun} hari.")
        if self.kemajuan.harian_sudah():
            baris.append("Hari ini sudah selesai. Anda tetap boleh berlatih lagi.")
        self.uraian.setText("\n\n".join(baris))
        self.tombol.setText("Mulai")

    def masuk(self):
        super().masuk()
        if not self.berjalan:
            self.pembahasan.clear()
            self._awal()
        elif self.dijawab:
            self._umpan_balik(self.soal[self.ke])

    def _tombol_ditekan(self):
        if not self.berjalan:
            self.soal, self.ke, self.berjalan = self.susun(self.kemajuan), 0, True
            self._lanjut()
        elif not self.dijawab:
            self._jawab()
        else:
            self.ke += 1
            if self.ke < len(self.soal):
                self._lanjut()
            else:
                self._selesai()

    def _lanjut(self):
        self.dijawab = False
        self.pembahasan.clear()
        self._tampilkan()

    def _setelah_jawab(self, s):
        self.dijawab = True
        if s.kategori:
            self.kemajuan.catat(s.kategori, s.benar)
        self.kemajuan.catat_ulang(s.kunci, s.benar)
        self._umpan_balik(s)
        self.hasil.emit(s.benar)

    def _umpan_balik(self, s):
        self.umpan.tampilkan(*(("tepat", "Benar!") if s.benar else ("salah", "Belum tepat.")))
        self.pembahasan.setText(self._jelaskan(s))
        self.tombol.setText("Berikutnya" if self.ke + 1 < len(self.soal) else "Selesai")
        self.tombol.setFocus()

    def _jelaskan(self, s):
        """Penjelasan satu soal setelah dijawab."""
        if s.jenis == "baca":
            self.alat.sorot(s.isi.batas)
            return soal.jelaskan(s.isi.batas, s.isi.nilai)
        if s.jenis == "batas":
            return f"Yang paling pas: {meter.saran_batas(s.isi.fungsi, s.isi.nilai).nama}."
        return f"{s.isi.pilihan[0]}. {s.isi.alasan}"

    def _selesai(self):
        benar = sum(s.benar for s in self.soal)
        self.berjalan = False
        self.kemajuan.catat_harian()
        self.alat.sorot(None)
        self._awal()
        self.judul.setText(f"Selesai: {benar} dari {len(self.soal)} benar")
        self.pembahasan.setText("" if benar == len(self.soal) else
                                "Yang salah akan muncul lagi besok.")
        self.tombol.setText("Latihan lagi")


# --- Misi alat asli ------------------------------------------------------

class HalamanMisi(Halaman):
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
        for m in misi.DAFTAR:
            t = tombol("", lambda m=m: self.buka(m), "pelajaran")
            self.tombol_misi.append(t)
            kotak.addWidget(t)
        self.isi.addWidget(self.daftar)

        self.rinci = QWidget()
        kotak = QVBoxLayout(self.rinci)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(9)
        self.siapkan, self.langkah = label(), label()
        kotak.addWidget(self.siapkan)
        kotak.addWidget(self.langkah)
        self.batas = Daftar()
        for b in meter.OHM:
            self.batas.addItem(f"Posisi {b.nama}", b)
        self.acuan, self.jawaban = QLineEdit(), QLineEdit()
        self.jawaban.returnPressed.connect(self._periksa)
        self.pilihan = PilihanGanda()
        for w in (self.batas, self.acuan, self.jawaban, self.pilihan):
            kotak.addWidget(w)
        self.tombol = tombol("Periksa hasil", self._periksa)
        kotak.addWidget(self.tombol)
        self.umpan = Umpan()
        kotak.addWidget(self.umpan)
        self.tombol_lanjut = tombol("Misi berikutnya", self._lanjut)
        kotak.addWidget(self.tombol_lanjut)
        kotak.addWidget(tombol("Kembali ke daftar", self.masuk, "kecil"))
        self.isi.addWidget(self.rinci)
        self.isi.addStretch()

    def masuk(self):
        self.alat.sorot(None)
        self.alat.putar(meter.INDEKS_OFF)
        self.alat.pasang(None)
        selesai = sum(self.kemajuan.misi_selesai(m.kunci) for m in misi.DAFTAR)
        self.judul.setText("Misi dengan alat asli")
        self.status.setText(f"{selesai} dari {len(misi.DAFTAR)} misi selesai. Kerjakan dengan "
                            "Sanwa Anda, hanya dengan baterai dan komponen kecil.")
        for i, (m, t) in enumerate(zip(misi.DAFTAR, self.tombol_misi), 1):
            t.setText(f"{'✓' if self.kemajuan.misi_selesai(m.kunci) else '○'}  {i}. {m.judul}")
        self.rinci.hide()
        self.daftar.show()

    def buka(self, m):
        self.misi = m
        self.judul.setText(f"{misi.DAFTAR.index(m) + 1}. {m.judul}")
        self.siapkan.setText(f"Siapkan: {m.siapkan}")
        self.langkah.setText(m.langkah + "\n\nJarum di gambar menunjukkan contohnya.")
        self.batas.setVisible(bool(m.acuan))
        self.batas.setCurrentIndex(meter.OHM.index(m.batas) if m.acuan else 0)
        self.acuan.setVisible(bool(m.acuan))
        self.acuan.setPlaceholderText(f"{m.acuan}, misalnya 2,2k")
        self.jawaban.setVisible(not m.pilihan)
        self.jawaban.setPlaceholderText(f"Hasil Anda, dalam {m.batas.satuan}")
        self.pilihan.setVisible(bool(m.pilihan))
        self.pilihan.isi([p[0] for p in m.pilihan])
        self.acuan.clear()
        self.jawaban.clear()
        self.umpan.tampilkan()
        self.tombol_lanjut.hide()
        self.daftar.hide()
        self.rinci.show()
        self.alat.peraga(m.contoh, m.batas, meter.posisi_jarum(m.batas, m.nilai),
                         tempel=m.contoh is not None, balik=m.balik)
        self.alat.sorot(m.batas)

    def _periksa(self):
        m = self.misi
        if m.pilihan:
            i = self.pilihan.nomor()
            if i < 0:
                self.umpan.tampilkan("", "Pilih dulu yang Anda lihat.")
                return
            status, pesan = m.pilihan[i][1:]
        else:
            batas = self.batas.currentData() if m.acuan else m.batas
            try:
                hasil = self._angka(self.jawaban.text(), batas)
                acuan = meter.baca_jawaban(self.acuan.text(), batas) if m.acuan else m.nilai
            except ValueError:
                self.umpan.tampilkan("", f"Tulis hasilnya sebagai angka, dalam {batas.satuan}.")
                return
            if m.acuan and acuan <= 0:
                self.umpan.tampilkan("", "Nilai gelang warnanya harus lebih dari 0.")
                return
            status, pesan = misi.periksa_angka(m, hasil, acuan, batas)
            self.kemajuan.tambah_catatan({
                "batas": batas.nama, "acuan": self._tulis(acuan, batas),
                "hasil": self._tulis(hasil, batas), "wajar": status == "tepat"})
        self.umpan.tampilkan(status, pesan)
        if status == "tepat":
            self.kemajuan.catat_misi(m.kunci)
            self.tombol_lanjut.setVisible(m is not misi.DAFTAR[-1])
        self.hasil.emit(status == "tepat")

    @staticmethod
    def _angka(teks, batas):
        return meter.baca_jawaban(teks, batas)

    @staticmethod
    def _tulis(nilai, batas):
        return meter.tulis_nilai(meter.bulatkan(nilai), batas.satuan)

    def _lanjut(self):
        self.buka(misi.DAFTAR[misi.DAFTAR.index(self.misi) + 1])


# --- Pengaruh alat -------------------------------------------------------

class PengaruhAlat(HalamanUkur):
    """Mengapa alat 20 kΩ/V membaca terlalu rendah di rangkaian berhambatan besar."""
    PILIHAN = ("Hampir tepat 6 V", "Jauh lebih rendah dari 6 V", "Jauh lebih tinggi dari 6 V")
    # Pasangan yang pengaruhnya jelas kecil (< 3%) atau jelas besar (> 15%).
    SOAL = [(1000, 3), (1000, 4), (4700, 3), (10000, 3), (10000, 4), (100000, 3), (220000, 3),
            (470000, 3), (470000, 4), (1000000, 3), (1000000, 4)]

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal = None
        self.judul = label(nama="judul")
        self.uraian = label("Tebak dulu, lalu lihat jarumnya. Anda juga boleh mengukurnya sendiri "
                            "sebelum menjawab.")
        self.pilihan = PilihanGanda()
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.penjelasan = label()
        for w in (self.judul, self.uraian, TombolProbe(alat), self.pilihan, self.tombol,
                  self.umpan, self.tombol_sekring, self.penjelasan, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        if self.soal is None:
            self.soal_baru()
        else:
            self._siapkan()

    def soal_baru(self):
        self.soal = random.choice([s for s in self.SOAL if s != self.soal])
        self._siapkan()

    def _siapkan(self):
        ohm, i = self.soal
        self.selesai = False
        self._mulai(bnd.PembagiUji(ohm))
        self.judul.setText(f"R1 dan R2 masing-masing {meter.tulis_nilai(ohm, 'Ω')}. Jika B diukur "
                           f"di {meter.DCV[i].nama}, hasilnya...")
        self.pilihan.isi(self.PILIHAN)
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Periksa")

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        if self.soal and not self.selesai:
            if bacaan.kode in GAWAT:
                self.umpan.tampilkan(*pesan_bacaan(bacaan, self.alat.batas, self.alat.benda))
            else:
                self.umpan.tampilkan()

    def _tombol_ditekan(self):
        if self.selesai:
            self.soal_baru()
            return
        nomor = self.pilihan.nomor()
        if nomor < 0:
            self.umpan.tampilkan("", "Pilih dulu tebakan Anda.")
            return
        ohm, i = self.soal
        batas = meter.DCV[i]
        volt = ukur(batas, bnd.PembagiUji(ohm).setara("B", "C")).nilai
        turun = 1 - volt / 6
        benar = nomor == (1 if turun > 0.1 else 0)
        self.selesai = True
        self.alat.putar_ke(batas)
        self.alat.tempel()
        self.alat.sorot(batas)
        self.umpan.tampilkan(*(("tepat", "Benar!") if benar else
                               ("salah", f"Belum tepat. Jawabannya: {self.PILIHAN[turun > 0.1]}.")))
        self.penjelasan.setText(
            f"Hambatan alat di {batas.nama}: {meter.tulis_nilai(batas.nilai * 20000, 'Ω')}.\n"
            f"Hambatan rangkaian dilihat dari B: {meter.tulis_nilai(ohm / 2, 'Ω')}.\n"
            f"Jarum menunjukkan {meter.tulis_nilai(meter.bulatkan(volt), 'V')}, turun "
            f"{meter.tulis_angka(round(100 * turun, 0 if turun > 0.02 else 1))}%.")
        self.tombol.setText("Soal berikutnya")
        self.kemajuan.catat("beban", benar)
        self.hasil.emit(benar)


# --- Kasus perbaikan -----------------------------------------------------

class HalamanKasus(HalamanUkur):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.kasus = self.benda = None
        self.selesai = False
        self.judul = label(nama="judul")
        self.cerita = label()
        self.buku = label(nama="redup")
        self.pilihan = Daftar()
        self.tombol = tombol("Perbaiki", self._tombol_ditekan)
        self.penjelasan = label()
        for w in (self.judul, self.cerita, TombolProbe(alat), self.buku, self.pilihan,
                  self.tombol, self.umpan, self.tombol_sekring, self.penjelasan, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        # Dicatat setelah jarum tenang, supaya posisi yang hanya dilewati tidak dihitung.
        self.jeda = QTimer(self, interval=700, singleShot=True)
        self.jeda.timeout.connect(self._catat_ukuran)

    def masuk(self):
        if self.kasus is None:
            self.kasus_baru()
        else:
            self._siapkan()

    def keluar(self):
        self.jeda.stop()

    def kasus_baru(self):
        self.mulai(random.choice([k for k in kasus.DAFTAR if k is not self.kasus]))

    def mulai(self, k):
        self.kasus = k
        self.benda = self.kasus.kelas(random.choice(list(self.kasus.tindakan)))
        self._siapkan()

    def _siapkan(self):
        self.selesai, self.ukuran, self.putus = False, {}, 0
        self.benda.menyala = True
        self._mulai(self.benda)
        self.judul.setText(self.kasus.judul)
        self.cerita.setText(self.kasus.cerita)
        self.cerita.show()
        self.pilihan.clear()
        self.pilihan.addItem("Pilih perbaikannya…", None)
        for kunci in random.sample(list(self.kasus.tindakan), len(self.kasus.tindakan)):
            self.pilihan.addItem(self.kasus.tindakan[kunci], kunci)
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Perbaiki")
        self._tulis_buku()

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        if self.kasus is None or self.selesai:
            return
        self.putus += bacaan.kode == "putus"
        if bacaan.kode in self.GAWAT:
            self.umpan.tampilkan(*self._pesan(bacaan))
        else:
            self.umpan.tampilkan()
        self.jeda.start()

    def _catat_ukuran(self):
        b, batas = self.alat.bacaan, self.alat.batas
        merah, hitam = self.alat.kontak["merah"], self.alat.kontak["hitam"]
        teks = "" if self.selesai or not (merah and hitam) else self._tulis_ukuran(b, batas)
        if not teks:
            return
        saklar = "" if self.benda.menyala else ", sakelar OFF"
        self.ukuran[f"{merah}–{hitam} di {batas.nama}{saklar}"] = teks
        self._tulis_buku()

    @staticmethod
    def _tulis_ukuran(b, batas):
        """Hasil ukur untuk dicatat, atau "" jika tidak bisa dipakai."""
        if b.kode == "buka":
            return "tidak tersambung"
        if b.kode not in ("pas", "terbalik"):
            return ""
        nilai = meter.bulatkan(b.nilai / batas.basis, 2)
        return meter.tulis_nilai(0.0 if abs(b.posisi) < 0.004 else nilai, batas.satuan)

    def _tulis_buku(self):
        if not self.ukuran:
            self.buku.setText("Ukur di mana saja. Setiap hasil dicatat di sini.")
            return
        baris = [f"{k}: {v}" for k, v in list(self.ukuran.items())[-6:]]
        self.buku.setText(f"Pengukuran Anda ({len(self.ukuran)}):\n" + "\n".join(baris))

    def _tombol_ditekan(self):
        if self.selesai:
            self.kasus_baru()
            return
        if not self.ukuran:
            self.umpan.tampilkan("", "Ukur dulu, jangan menebak.")
            return
        pilihan = self.pilihan.currentData()
        if pilihan is None:
            self.umpan.tampilkan("", "Pilih dulu perbaikannya dari daftar.")
            return
        rusak = self.benda.kerusakan
        benar = pilihan == rusak
        self.selesai = True
        self.umpan.tampilkan(*(("tepat", "Berhasil, kerusakannya hilang.") if benar else
                               ("salah", "Masih rusak. Yang benar: "
                                         f"{self.kasus.tindakan[rusak].lower()}.")))
        banyak = len(self.ukuran)
        teks = (f"{self.benda.KERUSAKAN[rusak][1]}\n\nAnda memakai {banyak} pengukuran. Untuk kasus "
                f"ini, {self.kasus.wajar} sudah cukup.")
        if self.putus:
            teks += f"\nSekring putus {self.putus} kali. Di alat asli, itu harus diganti."
        self.cerita.hide()
        self.penjelasan.setText(teks)
        self.tombol.setText("Kasus berikutnya")
        if benar:
            self.benda.kerusakan = None  # tunjukkan rangkaiannya bekerja lagi
            self.alat.segarkan()
        self.kemajuan.catat("kasus", benar)
        self.hasil.emit(benar)


# --- Rakit rangkaian -----------------------------------------------------

class Rakit(HalamanUkur):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.papan = None
        self.urung = []
        self.isi.addWidget(label("Rakit rangkaian sendiri", "judul"))
        baris = QHBoxLayout()
        self.mode = QButtonGroup(self)
        for i, isi in enumerate(("1. Susun", "2. Ukur")):
            t = QPushButton(isi, objectName="tab", checkable=True, checked=i == 0)
            self.mode.addButton(t, i)
            baris.addWidget(t)
        self.mode.idClicked.connect(lambda _: self._ganti_mode())
        self.isi.addLayout(baris)
        self.petunjuk = label()
        self.isi.addWidget(self.petunjuk)

        self.alat_susun = QWidget()
        kotak = QVBoxLayout(self.alat_susun)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(8)
        self.bagian = Daftar()
        for kunci, nama in bnd.Papan.JENIS.items():
            self.bagian.addItem(nama, kunci)
        self.bagian.addItem("Hapus bagian", None)
        kotak.addWidget(self.bagian)
        baris = QHBoxLayout()
        self.tombol_urung = tombol("Urungkan", self._urungkan, "kecil")
        baris.addWidget(self.tombol_urung)
        baris.addWidget(tombol("Kosongkan", lambda: self._muat([]), "kecil"))
        kotak.addLayout(baris)
        self.contoh = Daftar()
        self.contoh.addItem("Muat contoh…", None)
        for nama in bnd.CONTOH_RAKITAN:
            self.contoh.addItem(nama, nama)
        self.contoh.activated.connect(self._muat_contoh)
        kotak.addWidget(self.contoh)
        self.isi.addWidget(self.alat_susun)
        self.tombol_probe = TombolProbe(alat, tempel=False)
        self.penjelasan = label()
        for w in (self.tombol_probe, self.umpan, self.tombol_sekring, self.penjelasan,
                  self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        alat.ruas.connect(self._pasang)

    def masuk(self):
        if self.papan is None:
            self.papan = bnd.Papan(self.kemajuan.data["rakitan"]
                                   or bnd.CONTOH_RAKITAN["Lampu dan sakelar"])
        self._mulai(self.papan)
        self._ganti_mode()

    def _ganti_mode(self):
        susun = self.mode.checkedId() == 0
        self.alat_susun.setVisible(susun)
        self.tombol_probe.setVisible(not susun)
        self.petunjuk.setText(
            "Pilih bagian, lalu klik garis putus-putus di papan. Klik baterai sekali lagi untuk "
            "membalik kutubnya." if susun else
            "Putar sakelar alat, lalu seret probe ke titik mana pun. Klik sakelar di papan untuk "
            "ON/OFF.")
        self.saat_catatan("")
        self.alat.atur_susun(susun)
        self._perbarui()

    # --- Menyusun

    def _simpan_urung(self):
        self.urung = (self.urung + [self.papan.ke_data()])[-50:]

    def _pasang(self, ruas):
        self._simpan_urung()
        self.papan.pasang(ruas, self.bagian.currentData())
        self.alat.bunyi.emit("klik")
        self._perbarui()

    def _muat(self, data):
        self._simpan_urung()
        self._isi(data)

    def _muat_contoh(self, _):
        nama = self.contoh.currentData()
        self.contoh.setCurrentIndex(0)
        if nama:
            self._muat(bnd.CONTOH_RAKITAN[nama])

    def _urungkan(self):
        if self.urung:
            self._isi(self.urung.pop())

    def _isi(self, data):
        self.papan = bnd.Papan(data)
        self.alat.benda = self.papan
        self._perbarui()

    def _perbarui(self):
        self.tombol_urung.setEnabled(bool(self.urung))
        self.kemajuan.simpan_rakitan(self.papan.ke_data())
        self.alat.segarkan()
        if self.mode.checkedId() == 0:
            self.umpan.tampilkan(*self._keadaan())

    def _keadaan(self):
        if self.papan.korslet():
            return "salah", ("Korslet! Baterai terhubung langsung tanpa beban. Di dunia nyata "
                             "kabelnya bisa panas.")
        if not self.papan.isi:
            return "", "Papan masih kosong."
        lampu = self.papan.nyala().values()
        if lampu and max(lampu) > 0.05:
            return "tepat", "Lampunya menyala."
        return "", ""

    # --- Mengukur

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        self.penjelasan.clear()
        if self.papan is None or self.mode.checkedId() == 0:
            return
        batas = self.alat.batas
        self.alat.sorot(batas)
        if self.papan.korslet():
            self.umpan.tampilkan(*self._keadaan())
        elif bacaan.kode == "pas":
            self.umpan.tampilkan()
            self.penjelasan.setText(soal.jelaskan(batas, bacaan.nilai / batas.basis))
        else:
            self.umpan.tampilkan(*pesan_bacaan(bacaan, batas, self.papan))


# --- Multimeter digital --------------------------------------------------

class HalamanDigital(Halaman):
    """Analog dan digital mengukur benda yang sama, lalu dibandingkan."""
    # (nama, benda, batas ukur analog, probe terbalik, penjelasan)
    CONTOH = [
        ("Baterai 9 V", bnd.Sumber("9V", 9.04), meter.DCV[3], False,
         "Keduanya cocok. Digital langsung menunjukkan 9.04, sedangkan di analog Anda "
         "memperkirakan letak jarum di antara dua garis."),
        ("Probe terbalik", bnd.Sumber("AA", 1.56), meter.DCV[2], True,
         "Jarum analog mentok ke kiri. Digital hanya menambah tanda minus."),
        ("Tegangan naik-turun", None, meter.DCV[3], False,
         "Jarum bergerak mengikuti tegangannya, jadi arah dan iramanya terlihat. Angka digital "
         "berganti-ganti dan sulit dibaca. Di sini analog lebih unggul."),
        ("Pembagi tegangan 1 MΩ", bnd.PembagiUji(1000000), meter.DCV[3], False,
         "Seharusnya 6 V. Hambatan analog di DCV 10 hanya 200 kΩ, sehingga hasilnya jatuh. "
         "Digital sekitar 10 MΩ, jadi jauh lebih dekat."),
        ("Resistor 2,2 kΩ", bnd.Resistor(2180, 2200), meter.OHM[2], False,
         "Analog harus dikalibrasi 0 Ω dan dikalikan. Digital memilih batasnya sendiri. Ingat: "
         "di Ω, probe positifnya hitam pada analog, tetapi merah pada digital."),
        ("Stopkontak 220 V", bnd.Sumber("PLN", 221, ac=True), meter.ACV[2], False,
         "Keduanya cocok. Digital harus diputar ke V~, analog ke ACV 250."),
        ("Arus 15 mA", bnd.Arus(0.0152), meter.DCA[2], False,
         "Keduanya dipasang seri. Pada digital, probe merah dipindah dulu ke lubang mA."),
    ]

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Analog dan digital", "judul"))
        self.contoh = Daftar()
        for nama, *_ in self.CONTOH:
            self.contoh.addItem(nama)
        self.contoh.activated.connect(lambda _: self._tampilkan())
        self.isi.addWidget(self.contoh)
        self.bacaan = label(nama="tebal")
        self.isi.addWidget(self.bacaan)
        self.penjelasan = label()
        self.isi.addWidget(self.penjelasan)
        self.isi.addSpacing(8)
        self.tanya = label(nama="tebal")
        self.isi.addWidget(self.tanya)
        self.pilihan = PilihanGanda()
        self.isi.addWidget(self.pilihan)
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.isi.addWidget(self.tombol)
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.isi.addStretch()
        self.teori = None
        self.detak = QTimer(self, interval=50)
        self.detak.timeout.connect(self._goyang)
        self._soal_baru()

    def masuk(self):
        self._tampilkan()

    def keluar(self):
        self.detak.stop()

    def _tampilkan(self):
        _, benda, batas, balik, teks = self.CONTOH[self.contoh.currentIndex()]
        self.penjelasan.setText(teks)
        self.detak.stop()
        putaran = {"DCV": "V⎓", "ACV": "V~", "OHM": "Ω", "DCA": "mA"}[batas.fungsi]
        self.meter = bnd.Digital("0.00", "V", putaran)
        if benda is None:
            self.waktu = 0
            self.alat.peraga(self.meter, batas, 0.5, tempel=False)
            self.bacaan.setText("Lihat jarum dan angkanya bergerak.")
            self.alat.sorot(batas)
            self.detak.start()
            return
        merah, hitam = reversed(benda.utama) if balik else benda.utama
        s = benda.setara(merah, hitam)
        hasil = ukur(batas, s, adj_pas(batas) if batas.fungsi == "OHM" else 0)
        self.meter.angka, self.meter.satuan = self._digital(batas.fungsi, s)
        self.alat.peraga(self.meter, batas, hasil.posisi, tempel=False)
        self.alat.sorot(batas)
        analog = ("mentok ke kiri" if hasil.kode == "terbalik" else meter.tulis_nilai(
            meter.bulatkan(hasil.nilai / batas.basis, 2 if batas.fungsi == "OHM" else 3),
            batas.satuan))
        self.bacaan.setText(f"Analog di {batas.nama}: {analog}\n"
                            f"Digital: {self.meter.angka} {self.meter.satuan}")

    @staticmethod
    def _digital(fungsi, s):
        """Angka dan satuan di layar, untuk alat digital berhambatan 10 MΩ."""
        if fungsi == "OHM":
            for batas, satuan in ((1e6, "MΩ"), (1e3, "kΩ")):
                if s.r >= batas:
                    return bnd.angka_digital(s.r / batas), satuan
            return bnd.angka_digital(s.r), "Ω"
        if fungsi == "DCA":
            return bnd.angka_digital(1000 * s.dc / (s.r + 1)), "mA"
        return bnd.angka_digital((s.dc or s.ac) * 1e7 / (1e7 + s.r)), "V"

    def _goyang(self):
        """Tegangan 3 sampai 7 V yang naik-turun. Layar digital berganti tiap 0,4 detik."""
        self.waktu += 1
        t = self.waktu * 0.05
        volt = 5 + 1.6 * math.sin(1.7 * t) + 0.4 * math.sin(4.1 * t)
        if self.waktu % 8 == 0:
            self.meter.angka = bnd.angka_digital(volt)
        self.alat.gerakkan(volt / 10)

    def _soal_baru(self):
        self.teori = random.choice([t for t in pelajaran.DIGITAL if t is not self.teori])
        self.dijawab = False
        self.tanya.setText(self.teori.tanya)
        self.urutan = random.sample(self.teori.pilihan, 3)
        self.pilihan.isi(self.urutan)
        self.umpan.tampilkan()
        self.tombol.setText("Periksa")

    def _tombol_ditekan(self):
        if self.dijawab:
            self._soal_baru()
            return
        nomor = self.pilihan.nomor()
        if nomor < 0:
            self.umpan.tampilkan("", "Pilih dulu salah satu jawaban.")
            return
        benar = self.urutan[nomor] == self.teori.pilihan[0]
        self.dijawab = True
        awalan = "Benar!" if benar else f"Jawabannya: {self.teori.pilihan[0]}."
        self.umpan.tampilkan("tepat" if benar else "salah", f"{awalan} {self.teori.alasan}")
        self.tombol.setText("Soal berikutnya")
        self.hasil.emit(benar)


# --- Lembar kerja alat asli ----------------------------------------------

class LembarMultimeter(HalamanLembarAlat):
    DAFTAR, ALAT = mm_lembar.DAFTAR, "YX360TRF"
    # Contoh di simulator: bendanya, lalu batas ukurnya.
    CONTOH = {"baterai": (lambda: bnd.Sumber("AA", 1.56, tertulis=1.5), meter.DCV[2]),
              "resistor": (lambda: bnd.Resistor(1000), meter.OHM[2]),
              "arus": (lambda: bnd.Arus(7.0e-3), meter.DCA[2]),
              "beban": (lambda: bnd.PembagiUji(100e3), meter.DCV[3])}

    def _bebaskan(self):
        """Alat analog disiapkan seluruhnya oleh _pasang()."""

    def _pasang(self, lembar):
        a = self.alat
        a.sorot(None)
        if lembar is None:
            a.putar(meter.INDEKS_OFF)
            a.pasang(None)
            return
        buat, batas = self.CONTOH[lembar.kunci]
        a.pasang(buat())
        a.putar_ke(batas)
        a.tempel()
