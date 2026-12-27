"""Ujian SFG-2110: teori, menyetel dari permintaan, dan satu kotak misteri."""

import random
from dataclasses import dataclass, field

import satuan
import sfg_pelajaran
import sfg_soal
from ujian import nilai, perlu_diulang  # noqa: F401  (dipakai halaman ujian)

WAKTU = 12 * 60
NILAI_LULUS = 75
SUSUNAN = (("teori", 5), ("setel", 4), ("misteri", 1))

# (materi, pertanyaan, jawaban benar, dua jawaban salah)
TEORI = (
    ("frek", "Cara mengisi 1,5 kHz?", "1 . 5 kHz", "1 5 0 0 kHz", "1 . 5 MHz"),
    ("frek", "Salah ketik satu angka. Bagaimana menghapusnya?", "SHIFT, lalu MHz", "SHIFT, lalu 2",
     "Tekan WAVE"),
    ("frek", "Apa yang terjadi setelah SHIFT, lalu 2?", "Kembali ke sinus 10 kHz",
     "Frekuensinya dikali 2", "Setelan nomor 2 dipanggil"),
    ("tegangan", "Di mana tegangan keluaran SFG-2110 terbaca?", "Di osiloskop atau alat ukur lain",
     "Di layar SFG", "Di skala kenop AMPL"),
    ("tegangan", "Sinyal 5 Vpp diredam −20 dB menjadi...", "0,5 Vpp", "4,8 Vpp", "0,05 Vpp"),
    ("tegangan", "Kedua peredam −20 dB dinyalakan. Sinyalnya menjadi...", "seperseratus",
     "seperduapuluh", "sepersepuluh"),
    ("bentuk", "Muncul duty-Err1. Artinya?", "Bentuk gelombangnya bukan kotak",
     "Duty di luar 20–80%", "Frekuensinya terlalu tinggi"),
    ("bentuk", "Muncul FrEq-Err2 saat mengisi 3 MHz. Artinya?", "Segitiga hanya sampai 1 MHz",
     "SFG-nya rusak", "Duty harus 50%"),
    ("bentuk", "Rentang duty cycle SFG-2110?", "20 sampai 80%", "1 sampai 99%", "50% saja"),
    ("offset", "Kenop OFFSET sudah diputar, tetapi gelombangnya tidak bergeser. Kenapa?",
     "Kenopnya belum ditarik", "Frekuensinya terlalu rendah", "WAVE harus kotak"),
    ("offset", "Puncak sinus rata di +10 V. Penyebabnya?", "AMPL dan offset melewati batas keluaran",
     "Osiloskopnya rusak", "Duty cycle terlalu besar"),
    ("offset", "Offset tidak terlihat di osiloskop. Apa yang diperiksa?",
     "Kopling osiloskop, harus DC", "TIME/DIV", "Tombol STORE"),
    ("beban", "8 Vpp di osiloskop. Setelah diberi beban 50 Ω menjadi...", "4 Vpp", "8 Vpp", "16 Vpp"),
    ("beban", "Kenapa 20 Vpp bisa terlihat di osiloskop, padahal spesifikasinya 10 Vpp?",
     "10 Vpp itu dengan beban 50 Ω", "Osiloskop selalu melipatgandakan", "Karena offset"),
    ("ttl", "Rangkaian logika 5 V paling cocok diberi sinyal dari...",
     "TTL/CMOS OUTPUT, kenopnya ditekan", "OUTPUT dengan AMPL penuh",
     "TTL/CMOS OUTPUT, kenopnya ditarik penuh"),
    ("ttl", "Kenop TTL/CMOS ditarik. Tinggi keluarannya bisa...", "diatur 4 sampai 15 V",
     "tetap 3 V", "diatur ±10 V"),
    ("memori", "Yang tidak ikut tersimpan di memori?", "Letak kenop AMPL dan OFFSET",
     "Bentuk gelombang", "Frekuensi"),
    ("sweep", "Sweep mulai dari 500 Hz dengan SWEEP SPAN 20 kali. Akhirnya di...", "10 kHz",
     "20 kHz", "520 Hz"),
    ("sweep", "Untuk melihat tapis dari 100 Hz sampai 10 kHz, sapuan mana yang lebih cocok?",
     "LOG", "LIN", "Sama saja"),
    ("sweep", "Kenop SWEEP TIME ditarik. Artinya?", "Sapuannya LOG", "Sapuannya lebih cepat",
     "Sweep dimatikan"),
    ("modulasi", "Pada AM, yang berubah mengikuti pemodulasi adalah...", "tinggi gelombangnya",
     "frekuensinya", "offsetnya"),
    ("modulasi", "AM sudah menyala, tetapi tingginya tidak berubah. Kenapa?",
     "SWEEP SPAN belum ditarik dan diputar", "Frekuensinya terlalu rendah", "WAVE harus kotak"),
    ("modulasi", "Muncul FrEq-Err3 saat menyalakan FM di 100 kHz. Artinya?",
     "Frekuensi tengahnya harus sedikitnya 300 kHz", "Duty cycle harus 50%",
     "Kabelnya belum terpasang"),
    ("counter", "Gate time dinaikkan dari 0,1 ke 1 detik. Hasilnya...",
     "lebih banyak angka, lebih jarang diperbarui", "lebih sedikit angka, lebih cepat",
     "frekuensinya menjadi 10 kali"),
    ("counter", "Tegangan paling besar untuk COUNTER INPUT?", "30 V rms", "300 V rms", "5 V rms"),
    ("misteri", "CH2 mengecil saat frekuensi dinaikkan. Isi kotaknya kemungkinan...",
     "tapis lolos rendah", "tapis lolos tinggi", "penguat"),
    ("misteri", "Untuk mengukur penguatan, sinyal masukannya sebaiknya...",
     "cukup kecil supaya keluarannya tidak terpotong", "sebesar mungkin", "selalu 20 Vpp"),
)


@dataclass
class Butir:
    jenis: str
    isi: object
    pilihan: list = field(default_factory=list)
    benar: bool = False
    dijawab: str = ""

    @property
    def materi(self):
        if self.jenis == "teori":
            return self.isi[0]
        if self.jenis == "misteri":
            return "misteri"
        return {"frek": "frek", "tegangan": "tegangan", "kecil": "tegangan", "duty": "bentuk",
                "offset": "offset", "beban": "beban"}[self.isi.jenis]

    @property
    def tanya(self):
        if self.jenis == "misteri":
            return f"{self.isi.judul}. {self.isi.tanya}"
        return self.isi[1] if self.jenis == "teori" else self.isi.tanya

    @property
    def satuan(self):
        return self.isi.satuan if self.jenis == "misteri" else ""

    @property
    def kunci_jawaban(self):
        if self.jenis == "teori":
            return self.isi[2]
        if self.jenis == "misteri":
            return satuan.tulis(self.isi.nilai, self.satuan, 2)
        return "\n" + sfg_soal.langkah(self.isi)

    def jawab_angka(self, x):
        self.benar = sfg_soal.periksa_misteri(self.isi, x)[0] == "tepat"
        self.dijawab = satuan.tulis(x, self.satuan)

    def jawab_pilihan(self, i):
        self.dijawab, self.benar = self.pilihan[i]


def buat(acak=random):
    jumlah, hasil = dict(SUSUNAN), []
    for isi in acak.sample(TEORI, jumlah["teori"]):
        b = Butir("teori", isi, [(t, i == 0) for i, t in enumerate(isi[2:])])
        acak.shuffle(b.pilihan)
        hasil.append(b)
    hasil += [Butir("setel", sfg_soal.buat(j, acak))
              for j in acak.sample(list(sfg_soal.JENIS), jumlah["setel"])]
    return hasil + [Butir("misteri", sfg_soal.misteri(acak)) for _ in range(jumlah["misteri"])]


def nama_materi(kunci):
    return next(p.judul for p in sfg_pelajaran.DAFTAR if p.kunci == kunci)
