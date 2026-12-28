"""Halaman-halaman CD800a di panel kanan. Kerangkanya dipakai bersama multimeter analog."""

import random
import re
from dataclasses import dataclass

from PyQt5.QtWidgets import QWidget

import benda as bnd
import cd_lembar
import cd_pelajaran
import cd_soal
import gambar_cd
from cd800a import NAMA
from cd_soal import koma, nama_fungsi
from halaman import CariKerusakan, Halaman, HalamanDiagnosis, HalamanKemajuan, HalamanUkur
from halaman_belajar import Belajar, Kenali, Ujian
from halaman_lanjut import HalamanKasus, Harian
from halaman_lembar import HalamanLembarAlat
from widget import (Daftar, DaftarLangkah, PilihanGanda, TombolProbe, Umpan, label, tombol)

GAWAT = ("fungsi", "bahaya", "putus", "sekring", "kecil")


def pesan(b, alat):
    """(status, kalimat) untuk isi layar yang perlu dijelaskan."""
    if b.kode == "off":
        return "", "Layarnya mati. Putar sakelarnya ke fungsi yang sesuai."
    if b.kode == "lepas":
        return "", "Tempelkan kedua probe ke benda."
    if b.kode == "fungsi":
        return "hampir", f"Yang diukur {NAMA[b.jenis]}. Tekan SELECT sampai tandanya sesuai."
    if b.kode == "bahaya":
        return "salah", ("Bahaya! Ada tegangan, padahal alatnya sedang mengukur "
                         f"{NAMA[alat.fungsi]}. Lepaskan probe, lalu putar ke V.")
    if b.kode == "putus":
        return "salah", ("Sekring putus! Di posisi mA, alatnya hanya sekitar 1 Ω, jadi arusnya lebih "
                         "dari 0,5 A.")
    if b.kode == "sekring":
        return "salah", "Arus selalu terbaca nol karena sekringnya putus. Ganti dulu sekringnya."
    if b.kode == "kecil":
        return "hampir", "Sinyalnya di bawah 4 Vrms, jadi frekuensinya tidak terbaca."
    if b.kode == "ol":
        fungsi = alat.fungsi
        if fungsi == "CAP":
            return "", "OL: lebih dari 100 µF, atau kapasitornya korslet."
        if fungsi in ("OHM", "BUNYI", "DIODA"):
            return "", "OL: tidak tersambung ke arah ini."
        return "hampir", "OL: melebihi batas ukurnya. Tahan RANGE satu detik untuk kembali ke AUTO."
    return "", ""


class _Ukur(HalamanUkur):
    """Kalimatnya untuk alat digital."""
    GAWAT = GAWAT

    def _pesan(self, bacaan):
        return pesan(bacaan, self.alat)


class PelajaranCd(Belajar):
    DAFTAR, ISTILAH = cd_pelajaran.DAFTAR, gambar_cd.ISTILAH


class KenaliCd(Kenali):
    BAGIAN = gambar_cd.BAGIAN
    KETERANGAN = {
        "layar": "Angka, satuan, dan tanda fungsinya. AUTO berarti batas ukurnya dipilihkan.",
        "SELECT": "Berganti fungsi di posisi yang sama: DC atau AC, dan Ω, dioda, bunyi, atau "
                  "kapasitor.",
        "RANGE": "Mengunci batas ukur. Tahan satu detik untuk kembali ke AUTO.",
        "REL": "Menganggap angka yang tampil sekarang sebagai nol.",
        "HOLD": "Membekukan layar, dengan tanda DH.",
        "HZ": "Berganti antara frekuensi dan duty cycle.",
        "sakelar": "Menyalakan alat dan memilih kelompok ukurannya.",
        "V": "Untuk tegangan, sampai 600 V.",
        "OHM": "Untuk hambatan, dioda, bunyi sambungan, dan kapasitor. Tanpa tegangan.",
        "MA": "Untuk arus sampai 400 mA, dipasang seri, dengan sekring 0,5 A.",
        "merah": "Untuk kutub plus. Di Ω dan dioda, probe ini juga yang positif.",
        "hitam": "Untuk kutub minus, atau ground.",
    }


# --- Praktik -------------------------------------------------------------

class PraktikCd(_Ukur):
    """Pilih fungsinya, tempelkan probe, lalu tulis isi layarnya."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.benda = self.hanya = None
        self.judul, self.langkah = label(nama="judul"), DaftarLangkah()
        self.kotak_jawaban = QWidget()
        kotak = self._baris_jawaban()
        kotak.setContentsMargins(0, 0, 0, 0)
        self.kotak_jawaban.setLayout(kotak)
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.penjelasan = label()
        for w in (self.judul, self.langkah, TombolProbe(alat), self.kotak_jawaban, self.tombol,
                  self.umpan, self.tombol_sekring, self.penjelasan, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def atur_hanya(self, fungsi):
        self.hanya = fungsi
        if self.benda and fungsi and cd_soal.kategori(self.benda) != fungsi:
            self.benda = None

    def masuk(self):
        if self.benda is None:
            self.benda_baru()
        else:
            self._siapkan()

    def benda_baru(self):
        lama = self.benda
        while self.benda is None or lama and (self.benda.kunci, self.benda.nilai) == (
                lama.kunci, lama.nilai):
            self.benda = cd_soal.acak_benda(hanya=self.hanya)
        self._siapkan()

    def _siapkan(self):
        b = self.benda
        self.urutan = ["fungsi", *(["nol"] if b.fungsi == "CAP" else []), "tempel", "baca"]
        self.ke, self.selesai, self.dicatat = 0, False, False
        self._mulai(b)
        self.judul.setText({
            "HZ": "Ukur frekuensi sinyal ini.", "DUTY": "Ukur duty cycle sinyal ini.",
            "DCA": "Ukur arus rangkaian ini.", "OHM": "Ukur resistor ini.",
            "CAP": f"Ukur kapasitor bertulisan {b.teks if b.fungsi == 'CAP' else ''} ini.",
            }.get(b.fungsi, f"Ukur tegangan {b.nama[0].lower()}{b.nama[1:]} ini."))
        teks = {"fungsi": f"Pilih fungsi untuk {NAMA[b.fungsi]}",
                "nol": "Tekan ΔREL sebelum menempelkan probe",
                "tempel": "Pasang probe seri di celah kabel, merah ke +" if b.fungsi == "DCA" else
                          "Seret probe ke benda" + (", merah ke +" if b.fungsi == "DCV" else ""),
                "baca": "Tulis isi layarnya, lengkap dengan satuannya"}
        self.langkah.isi([teks[u] for u in self.urutan])
        self.penjelasan.clear()
        self.umpan.tampilkan()
        self.tombol.setText("Periksa langkah ini")
        self._perbarui_langkah()

    @property
    def sekarang(self):
        return self.urutan[self.ke] if self.ke < len(self.urutan) else ""

    def _perbarui_langkah(self):
        self.langkah.ke(self.ke)
        self.kotak_jawaban.setVisible(self.sekarang == "baca")
        if self.sekarang == "baca":
            self.jawaban.clear()
            self.jawaban.setPlaceholderText("Misalnya 1,56 V")
            self.satuan.setText("")
            self.jawaban.setFocus()

    def _maju(self, kalimat):
        self.ke += 1
        self.umpan.tampilkan("tepat", kalimat)
        self._perbarui_langkah()

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        if self.benda is None or self.selesai:
            return
        if bacaan.kode in GAWAT:
            self.umpan.tampilkan(*self._pesan(bacaan))
        elif self.umpan.property("status") != "tepat":
            self.umpan.tampilkan()

    def _tombol_ditekan(self):
        if self.selesai:
            self.benda_baru()
            return
        {"fungsi": self._periksa_fungsi, "nol": self._periksa_nol, "tempel": self._periksa_tempel,
         "baca": self._periksa_baca}[self.sekarang]()

    def _periksa_fungsi(self):
        f, b = self.alat.fungsi, self.benda
        if not f:
            self.umpan.tampilkan("", "Alatnya masih mati. Putar sakelarnya dulu.")
            return
        if not self.dicatat:
            self.kemajuan.catat("fungsi", f == b.fungsi)
            self.dicatat = True
        if f == b.fungsi:
            self._maju(f"Benar, {nama_fungsi(f)}.")
        else:
            self.umpan.tampilkan("salah", f"Layarnya sedang di {NAMA[f]}. Yang dibutuhkan "
                                          f"{NAMA[b.fungsi]}.")

    def _periksa_nol(self):
        if self.alat.mesin.acuan is None:
            self.umpan.tampilkan("", "Tekan ΔREL selagi probenya belum menyentuh apa pun.")
        else:
            self._maju("Kapasitansi kabelnya sekarang dianggap nol.")

    def _periksa_tempel(self):
        b = self.alat.bacaan
        if self.alat.fungsi != self.benda.fungsi:
            self.ke = 0
            self._perbarui_langkah()
            self.umpan.tampilkan("hampir", "Fungsinya berubah. Pilih lagi fungsinya.")
        elif b.kode == "pas" and all(self.alat.kontak.values()):
            self._maju("Terbaca. Tunggu angkanya tenang, lalu tulis."
                       + (" Tanda minus berarti probenya terbalik." if b.angka.startswith("-")
                          else ""))
        else:
            self.umpan.tampilkan(*(self._pesan(b) if self._pesan(b)[1] else
                                   ("", "Tempelkan kedua probe ke benda.")))

    def _periksa_baca(self):
        b = self.alat.bacaan
        if b.kode != "pas":
            self.umpan.tampilkan(*self._pesan(b))
            return
        nilai = baca_angka(self.jawaban.text(), b.batas.satuan)
        if nilai is None:
            self.umpan.tampilkan("", f"Tulis angka dan satuannya, misalnya 12,3 {b.satuan}.")
            return
        benar = abs(abs(nilai) - abs(b.nilai)) <= max(3 * b.batas.langkah, abs(b.nilai) * 0.004)
        self.selesai = True
        self.kemajuan.catat(cd_soal.kategori(self.benda), benar, "" if benar else "koma" if any(
            b.nilai and abs(abs(nilai / b.nilai) / 10 ** n - 1) < 0.01 for n in range(-9, 10) if n)
            else "")
        self.kotak_jawaban.hide()
        self.langkah.ke(len(self.urutan) + (0 if benar else -1))
        self.umpan.tampilkan(*(("tepat", "Tepat!") if benar else
                               ("salah", f"Belum tepat. Layarnya {b.angka} {b.satuan}.")))
        self.penjelasan.setText(
            f"Batas {b.batas.nama}, ketelitian ±({koma(b.batas.persen)}% + {b.batas.angka}). Nilai "
            f"sebenarnya di antara {koma((abs(b.nilai) - b.batas.galat(b.nilai)) * b.batas.kali)} dan "
            f"{koma((abs(b.nilai) + b.batas.galat(b.nilai)) * b.batas.kali)} {b.satuan}.")
        self.tombol.setText("Benda berikutnya")
        self.hasil.emit(benar)


_PENGALI = {"n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6, "": 1.0}


def baca_angka(teks, satuan):
    """"4,7 kΩ" menjadi 4700. Tanpa satuan: dianggap memakai satuan di layar. None jika salah."""
    m = re.fullmatch(r"([-+−]?[\d.,]+)\s*([^\d\s]*)", teks.replace("\u00a0", " ").strip())
    if not m:
        return None
    angka, tulis = m.groups()
    try:
        x = float(angka.replace("−", "-").replace(",", "."))
    except ValueError:
        return None
    tulis = (tulis or satuan).replace("ohm", "Ω").replace("Ohm", "Ω")
    if tulis == "%":
        return x
    dasar = next((d for d in ("Hz", "V", "A", "Ω", "F") if tulis.endswith(d)), None)
    awalan = tulis[:-len(dasar)] if dasar else tulis
    if awalan == "K":
        awalan = "k"
    if awalan not in _PENGALI or dasar and not satuan.endswith(dasar):
        return None
    return x * _PENGALI[awalan]


# --- Komponen, cek alat, dan rangkaian -----------------------------------

class KomponenCd(_Ukur, HalamanDiagnosis):
    kategori, ukuran_sah = "komponen", ("pas", "ol")
    ISI = {
        bnd.Dioda: ("Pakai uji dioda. Ukur dua arah: merah ke anoda, lalu ditukar. Gelang perak "
                    "menandai katoda.", {
                        "baik": "Sekitar 0,6 V saat merah di anoda, dan OL saat dibalik. Itu tanda "
                                "dioda baik.",
                        "putus": "OL di kedua arah, jadi diodanya putus.",
                        "korslet": "Hampir 0 V di kedua arah, jadi diodanya korslet."}),
        bnd.Kabel: ("Pakai uji bunyi, lalu ukur kedua ujungnya.", {
            "baik": "Berbunyi dan hambatannya hampir nol, jadi kabelnya tersambung.",
            "putus": "Tidak berbunyi dan tampil OL, jadi kabelnya putus di dalam."}),
        cd_soal.KapasitorFilm: ("Pakai posisi kapasitor. Bandingkan dengan tulisan di badannya.", {
            "baik": "Terbaca sekitar 1 µF, sama dengan tulisannya.",
            "putus": "Hanya terbaca sebagian kecil nF, yaitu kabel probenya sendiri. "
                     "Kapasitornya putus di dalam.",
            "korslet": "Tampil OL di posisi kapasitor, dan hampir 0 Ω di posisi hambatan. "
                       "Kapasitornya korslet."}),
        bnd.Transistor: ("Pakai uji dioda. Merah di B, lalu hitam ke E dan ke C. Antara C dan E harus "
                         "OL di kedua arah.", {
                             "baik": "Merah di B: sekitar 0,6 V ke E dan ke C, sedangkan C–E tampil "
                                     "OL. Itu tanda NPN baik.",
                             "putus": "Merah di B, hitam di E: tetap OL. Sambungan B–E putus.",
                             "korslet": "C–E hampir 0 V di kedua arah, jadi transistornya "
                                        "korslet."}),
    }

    def _buat(self):
        kelas = random.choice([k for k in self.ISI if not isinstance(self.benda, k)])
        return kelas(random.choice(list(self.ISI[kelas][1])))

    def _siapkan(self):
        super()._siapkan()
        nama = self.benda.nama               # singkatan seperti LED tetap berhuruf besar
        self.judul.setText(
            f"Bagaimana kondisi {nama if nama.isupper() else nama[0].lower() + nama[1:]} ini?")
        self.petunjuk.setText(self.ISI[type(self.benda)][0])

    def _daftar_pilihan(self):
        nama = {"baik": "Baik", "putus": "Putus", "korslet": "Korslet"}
        return [(k, nama[k]) for k in self.ISI[type(self.benda)][1]]

    def _kunci(self):
        return self.benda.kondisi

    def _penjelasan(self):
        return self.ISI[type(self.benda)][1][self.benda.kondisi]


@dataclass(frozen=True)
class Gangguan:
    jenis: str                # kunci di CekCd.PILIHAN


class CekCd(_Ukur, HalamanDiagnosis):
    kategori = "alat"
    PILIHAN = {
        "baik": ("Alat siap dipakai", "Tidak ada tanda baterai, ujung probe yang disatukan berbunyi, "
                                      "dan arusnya terbaca."),
        "baterai": ("Baterainya lemah", "Tanda baterai menyala, artinya di bawah sekitar 2,4 V. "
                                        "Hasil ukurnya tidak bisa dipercaya lagi."),
        "kabel": ("Kabel probenya putus", "Ujung probe disatukan di posisi bunyi, tetapi tetap OL."),
        "sekring": ("Sekringnya putus", "Fungsi lain normal, tetapi arus rangkaian ini terbaca nol "
                                        "padahal bebannya terpasang."),
        "tidur": ("Alatnya tidur, bukan rusak", "Layarnya kosong padahal sakelarnya di V. Satu "
                                                "tombol apa saja membangunkannya."),
    }

    def _buat(self):
        return Gangguan(random.choice([j for j in self.PILIHAN
                                       if not self.benda or j != self.benda.jenis]))

    def _siapkan(self):
        super()._siapkan()
        self.judul.setText("Apakah alat ini siap dipakai?")
        self.petunjuk.setText(
            "1. Lihat layarnya. Kosong? Tekan salah satu tombolnya.\n"
            "2. Putar ke Ω, SELECT sampai tanda bunyi, lalu tekan Satukan.\n"
            "3. Putar ke mA, lalu tekan Tempel. Arusnya seharusnya sekitar 10 mA.")

    def _mulai(self, gangguan):
        super()._mulai(bnd.Arus(0.01))
        m, jenis = self.alat.mesin, gangguan.jenis
        self.alat.gangguan = "kabel" if jenis == "kabel" else None
        self.alat.putar("V")
        m.sekring, m.baterai_lemah, m.tidur = jenis != "sekring", jenis == "baterai", jenis == "tidur"
        self.alat.segarkan()

    def keluar(self):
        self.alat.mesin.baterai_lemah = self.alat.mesin.tidur = False

    def saat_terukur(self, bacaan):
        """Tanpa petunjuk: pengguna menyimpulkan sendiri dari layarnya."""
        if self.benda is not None and bacaan.kode != "off" and (
                self.alat.menyatu or self.alat.fungsi == "DCA" and all(self.alat.kontak.values())):
            self.sudah_ukur = True

    def _tombol_ditekan(self):
        m = self.alat.mesin
        if self.benda.jenis == "tidur" and not m.tidur or m.baterai_lemah:
            self.sudah_ukur = True           # cukup dengan melihat layarnya
        if not self.selesai and not self.sudah_ukur:
            self.umpan.tampilkan("", "Uji dulu: bangunkan layarnya, satukan probenya, atau ukur "
                                     "arusnya.")
            return
        super()._tombol_ditekan()

    def _daftar_pilihan(self):
        return [(k, nama) for k, (nama, _) in self.PILIHAN.items()]

    def _kunci(self):
        return self.benda.jenis

    def _penjelasan(self):
        return self.PILIHAN[self.benda.jenis][1]


class KerusakanCd(_Ukur, CariKerusakan):
    ukuran_sah = ("pas", "ol")
    PETUNJUK = {
        "SERI": "Pakai V DC. Taruh hitam di E, lalu geser merah dari A ke B, C, dan D. Kerusakan ada "
                "di tempat tegangannya hilang.",
        "PARALEL": "Pakai V DC dengan hitam di E. Jika satu lampu saja yang mati, periksa cabangnya.",
        "PEMBAGI": "Pakai V DC. Taruh hitam di C, ukur A lalu B. Perhatikan satuannya, mV atau V.",
        "ADAPTOR": "Telusuri dari depan: L–N 220 V AC, S1–S2 sekitar 9 V AC, lalu P–M 11 V DC. "
                   "Tekan SELECT untuk berganti AC dan DC. Hati-hati, L dan N bertegangan PLN.",
        "RUMAH": "Pakai V AC. Taruh hitam di G (netral), lalu geser merah dari F ke S, T, dan N.",
    }

    def _siapkan(self):
        super()._siapkan()
        self.petunjuk.setText(self.PETUNJUK[self.benda.kunci]
                              + "\nKlik sakelar di gambar untuk ON/OFF.")


class KasusCd(_Ukur, HalamanKasus):
    @staticmethod
    def _tulis_ukuran(b, batas):
        if b.kode == "ol":
            return "tidak tersambung"
        return f"{b.angka} {b.satuan}" if b.kode in ("pas", "fungsi") else ""

    def _catat_ukuran(self):
        super()._catat_ukuran()
        # Batas ukurnya dipilihkan, jadi yang dicatat fungsinya.
        rapi = {re.sub(r" di [\d.]+ (mV|V|Ω|kΩ|MΩ)", "", k): v for k, v in self.ukuran.items()}
        if rapi != self.ukuran:
            self.ukuran = rapi
            self._tulis_buku()


# --- Satuan dan ketelitian -----------------------------------------------

class BacaCd(Halaman):
    """Mengubah satuan dan menghitung ketelitian dari isi layar."""
    JENIS = (("Campur", ""), ("Membaca satuan", "satuan"), ("Ketelitian", "teliti"))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.dijawab = None, False
        self.jenis = Daftar()
        for nama, kunci in self.JENIS:
            self.jenis.addItem(nama, kunci)
        self.jenis.activated.connect(lambda _: self.soal_baru())
        self.pertanyaan = label(nama="judul")
        self.isi.addWidget(self.jenis)
        self.isi.addWidget(self.pertanyaan)
        self.isi.addLayout(self._baris_jawaban())
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan, self.penjelasan = Umpan(), label()
        for w in (self.tombol, self.umpan, self.penjelasan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def pilih_jenis(self, jenis):
        self.jenis.setCurrentIndex(max(self.jenis.findData(jenis), 0))
        self.soal_baru()

    def masuk(self):
        if self.soal is None:
            self.soal_baru()
        else:
            self.alat.tampilkan(self.soal.isi.batas, self.soal.isi.nilai)

    def soal_baru(self):
        lama = self.soal.kunci if self.soal else ""
        while self.soal is None or self.soal.kunci == lama:
            self.soal = cd_soal.buat(self.jenis.currentData() or random.choice(("satuan", "teliti")))
        self.dijawab = False
        self.pertanyaan.setText(self.soal.tanya)
        self.satuan.setText(self.soal.satuan)
        self.jawaban.clear()
        self.jawaban.setPlaceholderText("Jawaban Anda")
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Periksa")
        self.masuk()
        self.jawaban.setFocus()

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        nilai = _angka(self.jawaban.text())
        if nilai is None:
            self.umpan.tampilkan("", "Tulis angkanya saja, misalnya 0,47.")
            return
        self.dijawab = True
        benar, salah = self.soal.periksa(nilai)
        self.kemajuan.catat(self.soal.jenis, benar, salah)
        self.kemajuan.catat_ulang(self.soal.kunci, benar)
        self.umpan.tampilkan(*(("tepat", "Tepat!") if benar else (
            "salah", {"koma": "Letak komanya belum tepat.",
                      "digit": "Persennya benar, tetapi angka terakhirnya belum ditambahkan."}.get(
                          salah, "Belum tepat."))))
        self.penjelasan.setText(self.soal.alasan)
        self.tombol.setText("Soal berikutnya")
        self.hasil.emit(benar)


def _angka(teks):
    m = re.match(r"\s*[-+]?[\d.,]+", teks)
    try:
        return float(m.group().replace(",", ".")) if m else None
    except ValueError:
        return None


# --- Ujian dan latihan harian --------------------------------------------

class _Sesi:
    """Cara menampilkan dan menilai soal CD800a, untuk ujian dan latihan harian."""

    def _tampilkan(self):
        s = self.soal[self.ke]
        self.nomor.setText(f"Soal {self.ke + 1} dari {len(self.soal)}")
        self.baris_nomor.show()
        self.umpan.tampilkan()
        self.tombol.setText("Jawab")
        self.uraian.setText("")
        self.kotak_jawaban.setVisible(s.jenis in ("satuan", "teliti"))
        self.pilihan.setVisible(s.jenis == "teori")
        if s.jenis in ("satuan", "teliti"):
            self.judul.setText(s.tanya)
            self.satuan.setText(s.satuan)
            self.jawaban.clear()
            self.alat.tampilkan(s.isi.batas, s.isi.nilai)
            self.jawaban.setFocus()
            return
        self.alat.putar("OFF")
        if s.jenis == "fungsi":
            self.judul.setText("Pilih fungsi yang tepat dengan sakelar dan tombolnya.")
            self.uraian.setText(f"Yang diukur: {self._nama_benda(s.isi)}.")
            self.alat.pajang(s.isi)
        else:
            self.judul.setText(s.isi.tanya)
            self.pilihan.isi(random.sample(s.isi.pilihan, 3))
            self.alat.pajang(None)

    @staticmethod
    def _nama_benda(b):
        return {"HZ": "frekuensi sebuah sinyal", "DUTY": "duty cycle sebuah sinyal",
                "DCA": "arus rangkaian baterai"}.get(b.fungsi, f"{NAMA[b.fungsi]} "
                                                     f"{b.nama[0].lower()}{b.nama[1:]}")

    def _jawab(self):
        s = self.soal[self.ke]
        if s.jenis == "fungsi":
            f = self.alat.fungsi
            if not f:
                self.umpan.tampilkan("", "Alatnya masih mati.")
                return
            s.jawaban, s.benar = nama_fungsi(f), f == s.isi.fungsi
        elif s.jenis == "teori":
            pilihan = self.pilihan.terpilih()
            if pilihan is None:
                self.umpan.tampilkan("", "Pilih dulu salah satu jawaban.")
                return
            s.jawaban, s.benar = pilihan, pilihan.replace("\u00a0", " ") == s.isi.pilihan[0]
        else:
            nilai = _angka(self.jawaban.text())
            if nilai is None:
                self.umpan.tampilkan("", "Tulis angkanya saja, misalnya 0,47.")
                return
            s.jawaban, s.benar = f"{koma(nilai)} {s.satuan}", s.periksa(nilai)[0]
        self._setelah_jawab(s)

    def _bahas(self, s):
        if s.jenis == "fungsi":
            tanya, benar = f"Fungsi untuk {self._nama_benda(s.isi)}", nama_fungsi(s.isi.fungsi)
        elif s.jenis == "teori":
            tanya, benar = s.isi.tanya, f"{s.isi.pilihan[0]}. {s.isi.alasan}"
        else:
            tanya, benar = s.tanya, s.alasan
        return f"{tanya}\nJawaban Anda: {s.jawaban}.\nSeharusnya: {benar.rstrip('.')}."


class UjianCd(_Sesi, Ujian):
    buat = staticmethod(cd_soal.buat_ujian)


class HarianCd(_Sesi, Harian):
    susun = staticmethod(cd_soal.susun)

    def _jelaskan(self, s):
        if s.jenis == "fungsi":
            return f"Yang tepat: {nama_fungsi(s.isi.fungsi)}."
        return f"{s.isi.pilihan[0]}. {s.isi.alasan}" if s.jenis == "teori" else s.alasan


class KemajuanHalamanCd(HalamanKemajuan):
    DAFTAR, KESALAHAN = cd_pelajaran.DAFTAR, cd_soal.KESALAHAN


# --- Coba bebas dan misi -------------------------------------------------

class BebasCd(_Ukur):
    BENDA = (
        ("Baterai AA", lambda: bnd.Sumber("AA", 1.54, tertulis=1.5)),
        ("Baterai 9 V", lambda: bnd.Sumber("9V", 8.93, tertulis=9)),
        ("Stopkontak 220 V", lambda: bnd.Sumber("PLN", 221.4, ac=True, tertulis=220)),
        ("Resistor 4,7 kΩ", lambda: bnd.Resistor(4712, 4700)),
        ("Resistor 10 MΩ", lambda: bnd.Resistor(1.003e7, 1e7)),
        ("Dioda silikon", bnd.Dioda), ("LED", bnd.Led), ("Kabel", bnd.Kabel),
        ("Kapasitor 100 nF", lambda: bnd.KapasitorBernilai(1.02e-7, 1e-7)),
        ("Transistor NPN", bnd.Transistor), ("Rangkaian 9 V, 10 mA", lambda: bnd.Arus(0.01)),
        ("Sinyal 1 kHz, duty 30%", lambda: cd_soal.Sinyal(1000.0, 30.0)),
        ("Lampu seri", bnd.Rangkaian), ("Pembagi tegangan", bnd.Pembagi))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.benda = None
        self.pilih = Daftar()
        for nama, _ in self.BENDA:
            self.pilih.addItem(nama)
        self.pilih.setMaxVisibleItems(len(self.BENDA))
        self.pilih.activated.connect(lambda _: self.ganti_benda())
        self.keadaan = label(nama="tebal")
        for w in (label("Coba bebas", "judul"),
                  label("Pilih benda, putar sakelarnya, lalu seret probenya. Tombol RANGE bisa "
                        "ditahan."), self.pilih, TombolProbe(alat), self.keadaan, self.umpan,
                  self.tombol_sekring, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self.ganti_benda()

    def ganti_benda(self):
        self.benda = self.BENDA[self.pilih.currentIndex()][1]()
        self._mulai(self.benda)

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        f = self.alat.fungsi
        self.keadaan.setText(f"Fungsi: {NAMA[f]}." if f else "Alatnya mati.")
        self.umpan.tampilkan(*pesan(bacaan, self.alat))


class MisiCd(Halaman):
    """Tugas dengan CD800a sungguhan, lalu satu pertanyaan tentang hasilnya."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.misi = None
        self.judul, self.uraian = label(nama="judul"), label()
        self.isi.addWidget(self.judul)
        self.isi.addWidget(self.uraian)
        self.tombol_misi = []
        for m in cd_pelajaran.MISI:
            t = tombol("", lambda m=m: self.buka(m), "pelajaran")
            self.tombol_misi.append(t)
            self.isi.addWidget(t)
        self.pilihan, self.umpan = PilihanGanda(), Umpan()
        self.tombol = tombol("Periksa hasil", self._periksa)
        self.kembali = tombol("Kembali ke daftar", self.masuk, "kecil")
        for w in (self.pilihan, self.tombol, self.umpan, self.kembali):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def _tampak(self, daftar):
        for t in self.tombol_misi:
            t.setVisible(daftar)
        for w in (self.pilihan, self.tombol, self.kembali):
            w.setVisible(not daftar)
        self.umpan.tampilkan()

    def masuk(self):
        self.alat.putar("OFF")
        self.alat.pasang(None)
        semua = cd_pelajaran.MISI
        selesai = [self.kemajuan.misi_selesai(m.kunci) for m in semua]
        self.judul.setText("Misi dengan alat asli")
        self.uraian.setText(f"{sum(selesai)} dari {len(semua)} misi selesai. Kerjakan dengan CD800a "
                            "Anda, hanya dengan baterai dan komponen kecil.")
        for i, (m, t, ya) in enumerate(zip(semua, self.tombol_misi, selesai), 1):
            t.setText(f"{'✓' if ya else '○'}  {i}. {m.judul}")
        self._tampak(True)

    def buka(self, m):
        self.misi = m
        self.judul.setText(m.judul)
        self.uraian.setText(f"Siapkan: {m.siapkan}\n\n{m.langkah}\n\n{m.tanya}")
        self.pilihan.isi(random.sample(m.pilihan, len(m.pilihan)))
        self._tampak(False)

    def _periksa(self):
        pilihan = self.pilihan.terpilih()
        if pilihan is None:
            self.umpan.tampilkan("", "Pilih dulu yang Anda lihat pada alatnya.")
            return
        benar = pilihan.replace("\u00a0", " ") == self.misi.pilihan[0]
        if benar:
            self.kemajuan.catat_misi(self.misi.kunci)
        self.umpan.tampilkan(*(("tepat", f"Benar. {self.misi.alasan}") if benar else
                               ("hampir", f"Biasanya tidak begitu. {self.misi.alasan} Coba ulangi "
                                          "langkahnya.")))
        self.hasil.emit(benar)


# --- Lembar kerja alat asli ----------------------------------------------

class LembarCd(HalamanLembarAlat):
    DAFTAR, ALAT = cd_lembar.DAFTAR, "CD800a"
    # Contoh di simulator: bendanya, lalu fungsi alatnya.
    CONTOH = {"rel": (lambda: bnd.Sumber("AA", 1.56, tertulis=1.5), "DCV"),
              "dioda": (bnd.Dioda, "DIODA"),
              "kapasitor": (lambda: bnd.KapasitorBernilai(100e-9), "CAP"),
              "pembagi": (lambda: bnd.PembagiUji(100e3), "DCV")}

    def _bebaskan(self):
        """Alatnya disiapkan seluruhnya oleh _pasang()."""

    def _pasang(self, lembar):
        a = self.alat
        if lembar is None:
            a.putar("OFF")
            a.pasang(None)
            return
        buat, fungsi = self.CONTOH[lembar.kunci]
        a.pasang(buat())
        a.ke_fungsi(fungsi)
        a.tempel()
