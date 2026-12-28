"""Halaman-halaman di panel kanan. Semuanya memakai satu multimeter yang sama."""

import random

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLineEdit,
                             QProgressBar, QVBoxLayout, QWidget)

import benda as bnd
import harian
import meter
import pelajaran
import soal
from kemajuan import kategori_baca
from widget import Daftar, DaftarLangkah, TombolProbe, Umpan, label, tombol

NAMA_FUNGSI = {"DCV": "tegangan DC", "ACV": "tegangan AC", "DCA": "arus DC",
               "OHM": "hambatan", "CAP": "kapasitas"}
GAWAT = ("lebih", "terbalik", "bahaya", "putus", "sekring", "fungsi")


def tulis_fungsi(fungsi):
    return {"OHM": "Ω", "CAP": "C(µF)", "NULL": "±DCV"}.get(fungsi, fungsi)


def pesan_bacaan(b, batas, benda):
    """Menerjemahkan hasil ukur menjadi (status, kalimat). Lihat kode di ukur.Bacaan."""
    if b.kode == "off":
        return "", "Sakelar di OFF. Putar ke batas ukur yang sesuai."
    if b.kode == "lepas" and batas.fungsi == "NULL":
        if abs(b.posisi - 0.5) < 0.008:
            return "", "Jarum tepat di tengah. Sekarang tempelkan probe ke benda."
        arah = "kanan" if b.posisi < 0.5 else "kiri"
        return "", (f"Di ±DCV, nol ada di tengah. Putar 0Ω ADJ ke {arah} sampai jarum tepat "
                    "di 0.")
    if b.kode == "lepas":
        return "", "Tempelkan kedua probe ke benda."
    if b.kode == "nol":
        if abs(b.posisi - 1) < 0.008:
            return "tepat", "Jarum tepat di 0 Ω. Kalibrasi selesai."
        arah = "kanan" if b.posisi < 1 else "kiri"
        return "hampir", f"Jarum belum tepat di 0 Ω. Putar 0Ω ADJ sedikit ke {arah}."
    if b.kode == "buka":
        return "", "Jarum diam di ∞, artinya tidak tersambung ke arah ini."
    if b.kode == "ayun":
        return "", "Jarum berayun lalu kembali: kapasitor sedang terisi."
    if b.kode == "lebih" and batas.fungsi == "CAP":
        return "salah", ("Lebih dari 10 µF, di luar skala C. Uji saja di Ω ×1k: jarum harus "
                         "berayun lalu kembali.")
    if b.kode == "lebih":
        saran = meter.saran_batas(batas.fungsi, b.nilai)
        lanjut = f"Pindah ke {saran.nama}." if saran else "Alat ini tidak sanggup mengukurnya."
        return "salah", f"Melebihi batas ukur, jarum mentok! {lanjut}"
    if b.kode == "terbalik":
        return "salah", "Probe terbalik, jarum mentok ke kiri. Tukar merah dan hitam."
    if b.kode == "fungsi":
        return "hampir", (f"Yang diukur adalah {NAMA_FUNGSI[b.jenis]}, jadi pindahkan "
                          f"sakelar ke {tulis_fungsi(b.jenis)}.")
    if b.kode == "bahaya":
        if batas.fungsi == "OHM":
            return "salah", ("Bahaya! Ada tegangan, padahal sakelar di Ω. Alat bisa rusak. "
                             "Lepaskan probe.")
        return "salah", ("Bahaya! Arus tidak boleh diukur langsung di sumber tegangan. "
                         "Lepaskan probe.")
    if b.kode == "putus":
        return "salah", "Sekring putus! Arus lebih dari 0,5 A mengalir lewat alat."
    if b.kode == "sekring":
        return "salah", "Alat mati karena sekringnya putus. Ganti dulu sekringnya."
    return "", ""


class Halaman(QWidget):
    hasil = pyqtSignal(bool)  # satu soal selesai: benar atau tidak

    def __init__(self, alat, kemajuan):
        super().__init__()
        self.alat, self.kemajuan = alat, kemajuan
        self.isi = QVBoxLayout(self)
        self.isi.setContentsMargins(0, 0, 0, 0)
        self.isi.setSpacing(9)

    def masuk(self):
        """Dipanggil setiap kali halaman ini dibuka."""

    def keluar(self):
        """Dipanggil saat pindah ke halaman lain."""

    def saat_terukur(self, bacaan):
        """Dipanggil setiap kali hasil ukur berubah."""

    def saat_catatan(self, teks):
        """Dipanggil saat alat punya pesan tentang cara memakainya."""

    def _baris_jawaban(self):
        baris = QHBoxLayout()
        self.jawaban = QLineEdit(placeholderText="Jawaban Anda")
        self.jawaban.returnPressed.connect(self._tombol_ditekan)
        self.satuan = label(nama="judul")
        self.satuan.setWordWrap(False)
        baris.addWidget(self.jawaban, 1)
        baris.addWidget(self.satuan)
        return baris

    def _baca_jawaban(self, batas):
        """Nilai jawaban, atau None sambil menampilkan pesannya."""
        try:
            return meter.baca_jawaban(self.jawaban.text(), batas)
        except meter.SatuanSalah:
            self.umpan.tampilkan("", f"Soal ini memakai satuan {batas.satuan}.")
        except ValueError:
            self.umpan.tampilkan("", "Tulis angka dulu, misalnya 7,5.")
        return None


# --- 1. Baca skala -------------------------------------------------------

class BacaSkala(Halaman):
    JENIS = [("DCV: tegangan DC", "DCV"), ("ACV: tegangan AC", "ACV"),
             ("DCA: arus DC", "DCA"), ("Ω: hambatan", "OHM"),
             ("Campuran dasar", "CAMPUR"),
             ("±DCV: nol di tengah", "NULL"), ("C(µF): kapasitor", "CAP"),
             ("LI: arus komponen", "LI"), ("LV: tegangan komponen", "LV"),
             ("dB: level sinyal", "DB"), ("hFE: penguatan transistor", "HFE"),
             ("Campuran skala lain", "LAIN"), ("Campuran semua", "SEMUA")]
    TANYA = {"CAP": "Jarum berayun sejauh ini. Berapa kapasitasnya?",
             "LI": "Berapa arus menurut skala LI?", "LV": "Berapa tegangan menurut skala LV?",
             "DB": "Berapa level menurut skala dB?", "HFE": "Berapa hFE transistornya?",
             "NULL": "Berapa tegangannya? Tulis juga tanda minusnya."}
    KETERANGAN = {
        "NULL": "Minus berarti probe terbalik terhadap sumbernya.",
        "CAP": "Yang dibaca adalah titik terjauh ayunan jarum.",
        "LI": "LI adalah arus yang lewat komponen saat diukur di Ω.",
        "LV": "LV adalah tegangan pada komponen saat diukur di Ω, misalnya tegangan maju "
              "dioda.",
        "DB": "0 dB sama dengan 0,775 V. Di atas ACV 10, hasilnya ditambah.",
        "HFE": "Di alat asli, hFE diukur dengan probe tambahan HFE-6T.",
    }

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal = None
        self.sudah_dijawab = False

        self.jenis = Daftar()
        for teks, jenis in self.JENIS:
            self.jenis.addItem(teks, jenis)
        self.jenis.setMaxVisibleItems(len(self.JENIS))
        self.jenis.activated.connect(lambda _: self.soal_baru())
        self.isi.addWidget(self.jenis)
        self.mudah = QCheckBox("Mudah: jarum tepat di angka tertulis", checked=True)
        self.mudah.clicked.connect(lambda _: self.soal_baru())
        self.isi.addWidget(self.mudah)
        self.isi.addSpacing(4)

        self.pertanyaan = label(nama="judul")
        self.isi.addWidget(self.pertanyaan)
        self.isi.addLayout(self._baris_jawaban())
        self.keterangan = label(nama="redup")
        self.isi.addWidget(self.keterangan)
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.isi.addWidget(self.tombol)
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.penjelasan = label()
        self.isi.addWidget(self.penjelasan)
        self.isi.addStretch()
        self.isi.addWidget(label("Tahan klik di papan skala untuk memakai kaca pembesar.",
                                 "redup"))

    def masuk(self):
        if self.soal is None:
            self.soal_baru()
        else:
            self._tampilkan()

    def pilih_jenis(self, jenis):
        self.jenis.setCurrentIndex(self.jenis.findData(jenis))
        self.soal_baru()

    def _bobot(self):
        """Jenis yang lemah lebih sering muncul. Skala lain berbagi satu nilai."""
        nilai = self.kemajuan.bobot()
        return {f: nilai[kategori_baca(f)] for f in meter.BACA}

    def soal_baru(self):
        lama = self.soal
        while self.soal == lama:
            self.soal = soal.buat_soal(self.jenis.currentData(), self.mudah.isChecked(),
                                       bobot=self._bobot())
        self.sudah_dijawab = False
        self.jawaban.clear()
        batas = self.soal.batas
        self.satuan.setText(batas.satuan)
        tanya = self.TANYA.get(batas.fungsi, "Berapa hasil pengukurannya?")
        self.pertanyaan.setText(f"Sakelar di {batas.nama}.\n{tanya}")
        self.keterangan.setText(self.KETERANGAN.get(batas.fungsi,
                                                    "Contoh: 7,5 atau 1500 atau 1,5k"))
        self.tombol.setText("Periksa")
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self._tampilkan()

    def _tampilkan(self):
        batas, nilai = self.soal.batas, self.soal.nilai
        teks = meter.tulis_nilai(nilai, batas.satuan) if self.sudah_dijawab else ""
        self.alat.peraga(bnd.Misteri(teks), batas, meter.posisi_jarum(batas, nilai))
        self.alat.sorot(batas if self.sudah_dijawab else None)
        self.jawaban.setFocus()

    def _tombol_ditekan(self):
        if self.sudah_dijawab:
            self.soal_baru()
            return
        batas = self.soal.batas
        nilai = self._baca_jawaban(batas)
        if nilai is None:
            return
        hasil = soal.periksa(self.soal, nilai)
        self.sudah_dijawab = True
        self.kemajuan.catat(kategori_baca(batas.fungsi), hasil.status == "tepat", hasil.kesalahan)
        self.kemajuan.catat_ulang(harian.SoalSesi("baca", self.soal).kunci,
                                  hasil.status == "tepat")
        self.umpan.tampilkan(hasil.status, hasil.pesan)
        self.penjelasan.setText(soal.jelaskan(batas, self.soal.nilai))
        self.tombol.setText("Soal berikutnya")
        self._tampilkan()
        self.hasil.emit(hasil.status == "tepat")


# --- Dasar untuk halaman yang memegang alat sendiri ----------------------

class HalamanUkur(Halaman):
    GAWAT = GAWAT

    def _pesan(self, bacaan):
        """(status, kalimat) untuk sebuah hasil ukur."""
        return pesan_bacaan(bacaan, self.alat.batas, self.benda)

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.umpan = Umpan()
        self.catatan = label(nama="redup")
        self.tombol_sekring = tombol("Ganti sekring", self._ganti_sekring, "peringatan")
        self.catatan.hide()
        self.tombol_sekring.hide()

    def _ganti_sekring(self):
        self.alat.ganti_sekring()
        self.tombol_sekring.hide()

    def saat_terukur(self, bacaan):
        self.tombol_sekring.setVisible(not self.alat.sekring)

    def saat_catatan(self, teks):
        self.catatan.setText(teks)
        self.catatan.setVisible(bool(teks))

    def _mulai(self, benda):
        """Menyiapkan alat dari awal: sakelar OFF, probe di laci."""
        self.alat.sorot(None)
        self.alat.sorot_adj = False
        self.alat.sekring = True
        self.alat.putar(meter.INDEKS_OFF)
        self.alat.pasang(benda)
        self.saat_catatan("")


# --- 2. Praktik mengukur -------------------------------------------------

class Praktik(HalamanUkur):
    """Alur lengkap: pilih batas, kalibrasi, tempelkan probe, baca jarum."""

    LANGKAH = {
        "batas": "Putar sakelar ke batas ukur yang pas",
        "nol": "Satukan ujung probe, lalu putar 0Ω ADJ sampai jarum di 0 Ω",
        "klip": "Seret klip HFE-6T: hitam ke B, merah ke C",
        "tempel": "Seret probe ke benda",
        "baca": "Baca jarum dan tulis hasilnya",
    }

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.benda = None
        self.hanya = None  # batasi ke satu fungsi, dipakai jalur belajar
        self.judul = label(nama="judul")
        self.isi.addWidget(self.judul)
        self.langkah = DaftarLangkah()
        self.isi.addWidget(self.langkah)
        self.isi.addWidget(TombolProbe(alat, tempel=False))
        self.kotak_jawaban = QWidget()
        kotak = self._baris_jawaban()
        kotak.setContentsMargins(0, 0, 0, 0)
        self.kotak_jawaban.setLayout(kotak)
        self.isi.addWidget(self.kotak_jawaban)
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.isi.addWidget(self.tombol)
        self.isi.addWidget(self.umpan)
        self.isi.addWidget(self.tombol_sekring)
        self.penjelasan = label()
        self.isi.addWidget(self.penjelasan)
        self.isi.addWidget(self.catatan)
        self.isi.addStretch()

    def masuk(self):
        if self.benda is None:
            self.benda_baru()
        else:
            self._siapkan()

    def atur_hanya(self, fungsi):
        self.hanya = fungsi
        if self.benda and fungsi and (self.benda.baca or self.benda.fungsi) != fungsi:
            self.benda = None

    def benda_baru(self):
        lama = self.benda
        while self.benda is None or (lama and (self.benda.kunci, self.benda.nilai)
                                     == (lama.kunci, lama.nilai)):
            self.benda = bnd.acak_praktik(hanya=self.hanya)
        self._siapkan()

    def _siapkan(self):
        b = self.benda
        perlu_nol = b.fungsi in ("OHM", "CAP")
        self.urutan = ["batas", *(["nol"] if perlu_nol else []),
                       *(["klip"] if b.baca == "HFE" else []), "tempel", "baca"]
        if b.baca == "HFE":
            b.klip = {"hitam": None, "merah": None}
        self.ke = 0
        self.batas_dicatat = False
        self.selesai = False
        self._mulai(b)
        if perlu_nol:
            self.alat.setel_adj(random.choice((-1, 1)) * random.uniform(0.6, 0.95))
        self.judul.setText(self._judul())
        teks = dict(self.LANGKAH)
        teks["tempel"] = self._cara_tempel()
        if b.fungsi == "CAP":
            teks["baca"] = "Baca titik terjauh ayunan jarum (tempel ulang untuk mengulang)"
        elif b.baca:
            teks["baca"] = f"Baca {b.skala_baca(meter.ACV[0]).nama_baris}, tulis hasilnya"
        self.langkah.isi([teks[u] for u in self.urutan])
        self.penjelasan.clear()
        self.umpan.tampilkan()
        self.tombol.setText("Periksa langkah ini")
        self._perbarui_langkah()

    def _judul(self):
        b = self.benda
        if b.baca == "HFE":
            return f"Ukur hFE {b.nama.lower().replace(b.jenis.lower(), b.jenis)}, sekitar {b.hfe}."
        if b.baca == "DB":
            volt = meter.tulis_nilai(meter.bulatkan(b.nilai, 2), "V")
            return f"Ukur sinyal audio, sekitar {b.teks} ({volt} AC)."
        tulisan = meter.tulis_nilai(b.nilai, {"OHM": "Ω", "DCA": "A", "CAP": "F"}.get(b.fungsi,
                                                                                 "V"))
        return (f"Ukur {b.nama[0].lower()}{b.nama[1:]}, sekitar "
                f"{tulisan}{' AC' if b.fungsi == 'ACV' else ''}.")

    def _cara_tempel(self):
        b = self.benda
        if b.baca == "HFE":
            jack, emitor = ("hitam", "merah") if b.jenis == "NPN" else ("merah", "hitam")
            return f"{b.jenis}: seret probe {jack} ke JACK, {emitor} ke E"
        return {
            "OHM": "Seret probe ke kedua kaki resistor",
            "CAP": "Seret probe: hitam ke kaki +, merah ke kaki −",
            "ACV": "Seret probe ke kedua kutub (bebas terbalik)",
            "DCA": "Seret probe ke celah kabel: merah ke +, hitam ke −",
        }.get(b.fungsi, "Seret probe: merah ke +, hitam ke −")

    @property
    def sekarang(self):
        return self.urutan[self.ke] if self.ke < len(self.urutan) else ""

    def _perbarui_langkah(self):
        self.langkah.ke(self.ke)
        self.alat.sorot_adj = self.sekarang == "nol"
        self.alat.update()
        self.kotak_jawaban.setVisible(self.sekarang == "baca")
        if self.sekarang == "baca":
            self.jawaban.clear()
            self.satuan.setText(self.benda.skala_baca(self.alat.batas).satuan)
            self.jawaban.setFocus()

    def _maju(self, pesan):
        self.ke += 1
        self.umpan.tampilkan("tepat", pesan)
        self._perbarui_langkah()

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        if self.selesai:
            return
        if bacaan.kode in self.GAWAT:
            self.umpan.tampilkan(*self._pesan(bacaan))
        elif self.umpan.property("status") != "tepat":
            self.umpan.tampilkan()  # keadaannya sudah berubah, pesan lama tidak berlaku

    def _tombol_ditekan(self):
        if self.selesai:
            self.benda_baru()
        else:
            {"batas": self._periksa_batas, "nol": self._periksa_nol,
             "klip": self._periksa_klip, "tempel": self._periksa_tempel,
             "baca": self._periksa_baca}[self.sekarang]()

    def _periksa_batas(self):
        batas, b = self.alat.batas, self.benda
        if batas is None:
            self.umpan.tampilkan("", "Sakelar masih di OFF. Putar dulu ke batas ukur pilihan "
                                     "Anda.")
            return
        cocok = b.cek_batas(batas)
        if not self.batas_dicatat:
            self.kemajuan.catat("batas", cocok)
            self.batas_dicatat = True
        if cocok:
            self.alat.terkunci = True
            self._maju(f"{batas.nama} pilihan yang pas.")
        else:
            self.umpan.tampilkan("salah", self._alasan(batas))

    def _alasan(self, batas):
        b = self.benda
        if b.baca == "HFE":
            return "hFE diukur dengan HFE-6T di Ω ×10."
        if (batas.fungsi, b.fungsi) == ("NULL", "DCV"):
            return "±DCV juga bisa, tetapi DCV biasa lebih teliti. Coba pilih dari DCV."
        if batas.fungsi != b.fungsi:
            return (f"Yang diukur {NAMA_FUNGSI[b.fungsi]}, jadi pakai kelompok "
                    f"{tulis_fungsi(b.fungsi)}.")
        if b.fungsi == "OHM":
            sisi = "kiri" if meter.posisi_jarum(batas, b.nilai) < 0.5 else "kanan"
            return (f"Dengan {batas.nama}, jarum terlalu ke {sisi}. Pilih pengali yang "
                    "membuat jarum di sekitar tengah.")
        if b.nilai > batas.maks * batas.basis:
            return f"{batas.nama} terlalu kecil, jarum akan mentok."
        return (f"{batas.nama} terlalu besar, jarum hanya bergerak sedikit. Pilih yang "
                "lebih kecil, tetapi masih di atas nilainya.")

    def _periksa_nol(self):
        b = self.alat.bacaan
        if b.kode != "nol":
            self.umpan.tampilkan("", "Satukan dulu kedua ujung probe: seret salah satunya ke "
                                     "ujung yang lain, atau tekan Satukan.")
            return
        status, pesan = pesan_bacaan(b, self.alat.batas, self.benda)
        if status == "tepat":
            self._maju("Kalibrasi pas. Ulangi setiap kali batas Ω diganti.")
        else:
            self.umpan.tampilkan(status, pesan)

    def _periksa_klip(self):
        if self.benda.klip_benar:
            self._maju("Klip HFE-6T terpasang benar.")
        else:
            self.umpan.tampilkan("", "Klip belum benar. Seret klip hitam ke kaki B dan klip "
                                     "merah ke kaki C.")

    def _periksa_tempel(self):
        b = self.alat.bacaan
        if b.kode in ("pas", "ayun"):
            self._maju("Probe terpasang benar.")
        elif b.kode in GAWAT:
            self.umpan.tampilkan(*pesan_bacaan(b, self.alat.batas, self.benda))
        else:
            self.umpan.tampilkan("", "Kedua ujung probe belum menyentuh benda. Seret sampai "
                                     "menempel di titiknya.")

    def _periksa_baca(self):
        batas, b = self.alat.batas, self.alat.bacaan
        if b.kode not in ("pas", "ayun"):
            self.umpan.tampilkan("", "Tempelkan lagi kedua probe ke benda.")
            return
        skala = self.benda.skala_baca(batas)
        nilai = self._baca_jawaban(skala)
        if nilai is None:
            return
        # Yang dinilai adalah angka yang ditunjuk jarum saat ini.
        benar = meter.nilai_di(skala, b.posisi)
        hasil = soal.periksa(soal.Soal(skala, benar), nilai)
        self.kemajuan.catat(kategori_baca(skala.fungsi), hasil.status == "tepat", hasil.kesalahan)
        self.selesai = True
        self.ke += 1
        self._perbarui_langkah()
        self.umpan.tampilkan(hasil.status, hasil.pesan)
        self.penjelasan.setText(soal.jelaskan(skala, benar))
        self.alat.sorot(skala)
        self.tombol.setText("Benda berikutnya")
        self.tombol.setFocus()
        self.hasil.emit(hasil.status == "tepat")


# --- 3 dan 4. Uji komponen dan cari kerusakan ----------------------------

class HalamanDiagnosis(HalamanUkur):
    """Mengukur sendiri, lalu memilih kesimpulan dari daftar."""
    kategori = ""
    ukuran_sah = ("pas", "buka", "ayun")
    ada_tempel = True

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.benda = None
        self.judul = label(nama="judul")
        self.petunjuk = label()
        self.pilihan = Daftar()
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.penjelasan = label()
        for w in (self.judul, self.petunjuk, TombolProbe(alat, self.ada_tempel), self.pilihan,
                  self.tombol,
                  self.umpan, self.tombol_sekring, self.penjelasan, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        if self.benda is None:
            self.soal_baru()
        else:
            self._siapkan()

    def soal_baru(self):
        self.benda = self._buat()
        self._siapkan()

    def _siapkan(self):
        self.selesai = self.sudah_ukur = False
        self._mulai(self.benda)
        self.pilihan.clear()
        self.pilihan.addItem("Pilih kesimpulan…", None)
        for kunci, isi in self._daftar_pilihan():
            self.pilihan.addItem(isi, kunci)
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.petunjuk.show()
        self.tombol.setText("Periksa")

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        if self.benda is None or self.selesai:
            return
        if bacaan.kode in self.ukuran_sah:
            self.sudah_ukur = True
        if bacaan.kode in self.GAWAT or bacaan.kode == "nol":
            self.umpan.tampilkan(*self._pesan(bacaan))
        elif not self.umpan.isHidden():
            self.umpan.tampilkan()

    def _tombol_ditekan(self):
        if self.selesai:
            self.soal_baru()
            return
        jawaban = self.pilihan.currentData()
        if not self.sudah_ukur:
            self.umpan.tampilkan("", "Ukur dulu bendanya, baru ambil kesimpulan.")
            return
        if jawaban is None:
            self.umpan.tampilkan("", "Pilih dulu kesimpulan Anda dari daftar.")
            return
        benar = jawaban == self._kunci()
        self.selesai = True
        self.kemajuan.catat(self.kategori, benar)
        nama = dict(self._daftar_pilihan())[self._kunci()]
        self.umpan.tampilkan(*(("tepat", "Benar!") if benar
                               else ("salah", f"Belum tepat. Jawabannya: {nama}.")))
        self.petunjuk.hide()
        self.penjelasan.setText(self._penjelasan())
        self.tombol.setText("Soal berikutnya")
        self.hasil.emit(benar)


class UjiKomponen(HalamanDiagnosis):
    kategori = "komponen"
    _NAMA = {bnd.BAIK: "Baik", bnd.TERPUTUS: "Putus", bnd.KORSLET: "Korslet"}

    def _buat(self):
        calon = [j for j in bnd.KOMPONEN if not isinstance(self.benda, j)]
        jenis = random.choice(calon)
        return jenis(random.choice(jenis.kondisi_mungkin))

    def _siapkan(self):
        super()._siapkan()
        nama = self.benda.nama
        # Huruf besarnya hanya di awal kalimat, dan itu berbeda di setiap bahasa.
        isi = f"{nama if nama.isupper() else nama[0].lower() + nama[1:]} ini masih baik?"
        self.judul.setText(isi[0].upper() + isi[1:])
        self.petunjuk.setText(self.benda.petunjuk)

    def _daftar_pilihan(self):
        return [(k, self._NAMA[k]) for k in self.benda.kondisi_mungkin]

    def _kunci(self):
        return self.benda.kondisi

    def _penjelasan(self):
        return self.benda.kesimpulan[self.benda.kondisi]


class CariKerusakan(HalamanDiagnosis):
    kategori = "rangkaian"

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.jenis = Daftar()
        self.jenis.addItem("Semua rangkaian (acak)", None)
        for kelas in bnd.RANGKAIAN:
            self.jenis.addItem(kelas.nama, kelas)
        self.jenis.activated.connect(lambda _: self.soal_baru())
        self.isi.insertWidget(0, self.jenis)

    def _buat(self):
        lama = self.benda
        kelas = self.jenis.currentData() or random.choice(
            [k for k in bnd.RANGKAIAN if not isinstance(lama, k)])
        return kelas(random.choice([k for k in kelas.KERUSAKAN
                                    if not (isinstance(lama, kelas) and k == lama.kerusakan)]))

    def _siapkan(self):
        self.benda.menyala = True
        super()._siapkan()
        self.judul.setText(self.benda.judul)
        self.petunjuk.setText(self.benda.petunjuk + "\nKlik sakelar di gambar untuk ON/OFF.")

    def _daftar_pilihan(self):
        return [(k, nama) for k, (nama, _) in self.benda.KERUSAKAN.items()]

    def _kunci(self):
        return self.benda.kerusakan

    def _penjelasan(self):
        return self.benda.KERUSAKAN[self.benda.kerusakan][1]


# --- 5. Coba bebas -------------------------------------------------------

class CobaBebas(HalamanUkur):
    BENDA = ["Baterai AA: 1,5 V", "Baterai kotak: 9 V", "Aki mobil: 12 V",
             "Trafo: 12 VAC", "Stopkontak: 220 VAC",
             "Resistor: 100 Ω", "Resistor: 2,2 kΩ", "Resistor: 1 MΩ",
             "Kapasitor: 0,47 µF", "Kapasitor: 2,2 µF",
             "Arus rangkaian: 15 mA", "Arus rangkaian: 40 µA",
             "Dioda", "LED", "Kabel", "Transistor NPN",
             "HFE-6T: transistor NPN", "HFE-6T: transistor PNP", "Sinyal audio: 10 dB"]

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Ukur sebuah benda", "judul"))
        self.isi.addWidget(label("Pilih dari daftar, atau tulis sendiri: 5 V, 24 VAC, "
                                 "330 ohm, 20 mA, 1 µF. Lalu putar sakelar dan seret probe."))
        self.benda = Daftar(editable=True, insertPolicy=QComboBox.NoInsert)
        self.benda.addItems(self.BENDA)
        self.benda.setCurrentIndex(1)
        self.benda.activated.connect(lambda _: self.ganti_benda())
        self.benda.lineEdit().returnPressed.connect(self.ganti_benda)
        self.isi.addWidget(self.benda)
        self.isi.addWidget(TombolProbe(alat))
        self.penjelasan = label()
        for w in (self.umpan, self.tombol_sekring, self.penjelasan, self.catatan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self.alat.sorot_adj = False
        self.alat.sekring = True
        self.alat.putar(meter.INDEKS_OFF)
        self.ganti_benda()

    def ganti_benda(self):
        self.saat_catatan("")
        try:
            benda = bnd.dari_teks(self.benda.currentText())
        except ValueError:
            self.alat.pasang(None)
            self.penjelasan.clear()
            self.umpan.tampilkan("", "Tulis nilai dan satuannya, misalnya 5 V, 24 VAC, "
                                     "330 ohm, 20 mA, atau 1 µF.")
            return
        self.alat.pasang(benda)

    def saat_terukur(self, bacaan):
        super().saat_terukur(bacaan)
        batas, benda = self.alat.batas, self.alat.benda
        self.penjelasan.clear()
        if isinstance(benda, bnd.TransistorHfe) and batas and batas.fungsi == "OHM" \
                and bacaan.kode in ("pas", "buka"):
            self._jelaskan_hfe(batas, benda, bacaan)
            return
        self.alat.sorot(benda.skala_baca(batas) if benda and benda.baca == "DB" else batas)
        if benda is None and bacaan.kode == "lepas":
            return
        if bacaan.kode == "ayun":
            if batas.fungsi == "CAP":
                self.umpan.tampilkan("", "Baca titik terjauh ayunan jarum. Tekan Tempel untuk "
                                         "mengulang.")
                self.penjelasan.setText(
                    soal.jelaskan(batas, bacaan.nilai / batas.basis)
                    + "\n\nDi alat asli, kosongkan kapasitor dulu dengan menyatukan kedua "
                      "kakinya.")
            else:
                self.umpan.tampilkan("", "Jarum berayun lalu kembali: kapasitor terisi. Untuk "
                                         "membaca nilainya, pindah ke C(µF).")
            return
        if bacaan.kode != "pas":
            self.umpan.tampilkan(*pesan_bacaan(bacaan, batas, benda))
            return
        cocok = batas.fungsi == benda.fungsi or (batas.fungsi, benda.fungsi) == ("NULL", "DCV")
        if not cocok:
            if benda.bertegangan:
                pesan = (f"Ini tegangan di celah kabel. Untuk mengukur arusnya, pindah ke "
                         f"{tulis_fungsi(benda.fungsi)}.")
            else:
                pesan = (f"{benda.nama} tidak punya tegangan sendiri, jadi jarum diam. Pindah "
                         f"ke {tulis_fungsi(benda.fungsi)}.")
            self.umpan.tampilkan("hampir", pesan)
            return
        if isinstance(benda, bnd.Komponen):
            self.umpan.tampilkan("", "Tersambung: jarum bergerak ke arah ini.")
            if isinstance(benda, (bnd.Dioda, bnd.Transistor)):
                self.penjelasan.setText(self._baca_li_lv(batas, bacaan.posisi))
            return
        if isinstance(benda, bnd.TransistorHfe):
            self.umpan.tampilkan("hampir", "Transistor tidak punya tegangan sendiri. Pakai Ω.")
            return
        saran = meter.saran_batas(batas.fungsi, bacaan.nilai)
        if meter.batas_cocok(batas, batas.fungsi, bacaan.nilai):
            self.umpan.tampilkan("tepat", "Batas ukur yang pas.")
        else:
            self.umpan.tampilkan("hampir", f"Bisa, tetapi {saran.nama} lebih mudah dibaca.")
        if benda.baca == "DB":
            skala = benda.skala_baca(batas)
            volt = meter.tulis_nilai(meter.bulatkan(bacaan.nilai), "V")
            self.penjelasan.setText(soal.jelaskan(skala, meter.nilai_di(skala, bacaan.posisi))
                                    + f"\n\nTegangannya {volt} AC.")
            return
        self.penjelasan.setText(soal.jelaskan(batas, bacaan.nilai / batas.basis)
                                + self._catatan_kalibrasi(batas, benda, bacaan))

    def _jelaskan_hfe(self, batas, benda, bacaan):
        """Transistor dengan HFE-6T: hFE lewat JACK, atau uji biasa di kaki-kakinya."""
        kontak = set(self.alat.kontak.values())
        skala = batas
        if "JACK" in kontak:
            jack, emitor = ("hitam", "merah") if benda.jenis == "NPN" else ("merah", "hitam")
            if bacaan.kode == "buka":
                self.umpan.tampilkan("hampir", (
                    f"Jarum diam. Untuk {benda.jenis}: klip hitam ke B, klip merah ke C, probe "
                    f"{jack} ke JACK, probe {emitor} ke E."))
            elif batas != meter.OHM[1]:
                self.umpan.tampilkan("hampir", "hFE hanya dibaca di Ω ×10.")
            else:
                skala = meter.HFE[0]
                benar = benda.klip_benar
                self.umpan.tampilkan(*(("tepat", "Pemasangan HFE-6T benar.") if benar else
                                       ("hampir", "Klip terbalik: hitam harus di B, merah di "
                                                  "C.")))
                self.penjelasan.setText(
                    soal.jelaskan(skala, meter.nilai_di(skala, bacaan.posisi))
                    + "\n\nLakukan 0 Ω dulu supaya hasilnya tepat.")
        elif bacaan.kode == "buka":
            self.umpan.tampilkan("", "Jarum diam: tidak ada arus ke arah ini.")
        elif kontak == {"C", "E"}:
            skala = next(b for b in meter.LI if b.label == batas.label)
            arus = meter.tulis_nilai(meter.bulatkan(bacaan.posisi * skala.nilai), skala.satuan)
            self.umpan.tampilkan("", "Ini arus bocor ICEO, dengan basis dibiarkan terbuka.")
            self.penjelasan.setText(f"Skala ICEO (baris LI): sekitar {arus}.\n\nTransistor "
                                    "germanium wajar bocor sedikit. Transistor silikon hampir "
                                    "nol.")
        else:
            self.umpan.tampilkan("", "Tersambung: jarum bergerak ke arah ini.")
            self.penjelasan.setText(self._baca_li_lv(batas, bacaan.posisi))
        self.alat.sorot(skala)

    @staticmethod
    def _catatan_kalibrasi(batas, benda, bacaan):
        if batas.fungsi == "OHM" and abs(bacaan.nilai - benda.ohm) > 0.05 * benda.ohm:
            return ("\n\nHasilnya meleset karena 0 Ω belum dikalibrasi. Tekan Satukan, lalu "
                    "putar 0Ω ADJ.")
        if (batas.fungsi == "NULL"
                and abs(abs(bacaan.nilai) - benda.volt) > 0.03 * batas.nilai):
            return ("\n\nHasilnya meleset karena jarum belum tepat di tengah. Tekan Simpan, "
                    "lalu putar 0Ω ADJ sampai jarum di 0.")
        return ""

    @staticmethod
    def _baca_li_lv(batas, posisi):
        """Arus dan tegangan komponen, dibaca dari skala LI dan LV sekaligus."""
        li = next(b for b in meter.LI if b.label == batas.label)
        arus = meter.tulis_nilai(meter.bulatkan(posisi * li.nilai), li.satuan)
        volt = meter.tulis_nilai(meter.bulatkan(3 * (1 - posisi), 2), "V")
        return (f"Skala LV: tegangan maju sekitar {volt}.\n"
                f"Skala LI: arus sekitar {arus}.")


# --- 6. Kemajuan ---------------------------------------------------------

class HalamanKemajuan(Halaman):
    latih = pyqtSignal(str)  # kategori yang ingin dilatih
    DAFTAR, KESALAHAN = pelajaran.DAFTAR, soal.KESALAHAN

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Kemajuan Anda", "judul"))
        self.hari_ini = label()
        self.isi.addWidget(self.hari_ini)
        self.ringkasan = label()
        self.isi.addWidget(self.ringkasan)
        self.isi.addWidget(label("Batang menunjukkan 20 soal terakhir.", "redup"))
        self.baris = {}
        for kunci, nama in kemajuan.KATEGORI.items():
            atas = QHBoxLayout()
            angka = label(nama="redup")
            angka.setWordWrap(False)
            atas.addWidget(label(nama), 1)
            atas.addWidget(angka)
            batang = QProgressBar(textVisible=False, maximum=100)
            kotak = QVBoxLayout()
            kotak.setSpacing(3)
            kotak.addLayout(atas)
            kotak.addWidget(batang)
            self.isi.addLayout(kotak)
            self.baris[kunci] = (angka, batang)
        self.isi.addSpacing(4)
        self.saran = label(nama="tebal")
        self.isi.addWidget(self.saran)
        self.tombol = tombol("Latih sekarang", lambda: self.latih.emit(self._terlemah))
        self.isi.addWidget(self.tombol)
        self.kesalahan = label()
        self.isi.addWidget(self.kesalahan)
        self.isi.addStretch()
        self.gagal = label("Kemajuan tidak bisa disimpan. Periksa izin tulis folder aplikasi.",
                           "redup")
        self.isi.addWidget(self.gagal)

    def masuk(self):
        k = self.kemajuan
        benar, jumlah = k.hari_ini()
        self.hari_ini.setText(f"Hari ini: {benar} tepat dari {jumlah} soal." if jumlah
                              else "Belum ada latihan hari ini.")
        lulus = sum(k.lulus(p.kunci) for p in self.DAFTAR)
        ujian = k.nilai_ujian()
        self.ringkasan.setText(
            f"Pelajaran lulus: {lulus} dari {len(self.DAFTAR)}.\n"
            + (f"Ujian: terakhir {ujian[0]}, terbaik {ujian[1]}." if ujian
               else "Ujian: belum pernah."))
        for kunci, (angka, batang) in self.baris.items():
            b, j = k.jumlah(kunci)
            angka.setText(f"{b} dari {j}" if j else "belum dicoba")
            batang.setValue(round(100 * (k.nilai(kunci) or 0)))
        self._terlemah = k.terlemah()
        if self._terlemah:
            self.saran.setText(f"Paling perlu dilatih: {k.KATEGORI[self._terlemah]}")
        elif all(k.jumlah(x)[1] >= 3 for x in k.KATEGORI):
            self.saran.setText("Semua jenis latihan sudah Anda kuasai.")
        else:
            self.saran.setText("Kerjakan sedikitnya 3 soal per jenis untuk melihat saran.")
        self.tombol.setVisible(bool(self._terlemah))
        sering = [f"• {self.KESALAHAN.get(x, x)} ({n}×)" for x, n in k.kesalahan_tersering()]
        self.kesalahan.setText("Kesalahan tersering:\n" + "\n".join(sering) if sering else "")
        self.gagal.setVisible(k.gagal_simpan)
