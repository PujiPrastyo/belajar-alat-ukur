"""Ujian DE-5000: teori dan mengukur komponen."""

import random
from dataclasses import dataclass, field

import lcr_pelajaran
import lcr_soal
import satuan
from ujian import nilai, perlu_diulang  # noqa: F401  (dipakai halaman ujian)

WAKTU = 15 * 60
NILAI_LULUS = 75
SUSUNAN = (("teori", 6), ("ukur", 4))

# (materi, pertanyaan, jawaban benar, dua jawaban salah)
TEORI = (
    ("panel", "Bagaimana LCR meter mengukur?",
     "Memberi sinyal AC kecil, lalu mengukur arus dan fasenya",
     "Mengukur tegangan yang ada di komponen", "Mengisi komponen dengan arus DC"),
    ("panel", "Bolehkah mengukur komponen di rangkaian yang menyala?", "Tidak pernah",
     "Boleh, asal di bawah 5 V", "Boleh, asal memakai GUARD"),
    ("nilai", "Mode otomatis memilih R. Artinya?", "Sudut fasenya hampir nol",
     "Komponennya pasti resistor", "Komponennya korslet"),
    ("nilai", "Mode yang tidak pernah dipilih otomatis?", "DCR", "L", "R"),
    ("frek", "Frekuensi untuk induktor 10 µH?", "100 kHz", "120 Hz", "1 kHz"),
    ("frek", "Frekuensi untuk elektrolit 1000 µF?", "100 atau 120 Hz", "10 kHz", "100 kHz"),
    ("frek", "Kapasitor 100 µF diukur di 100 kHz menunjukkan OL. Sebabnya?",
     "Di luar batas ukur frekuensi itu", "Kapasitornya putus", "Baterai alatnya habis"),
    ("cal", "Urutan menolkan?", "Jepitan terbuka, lalu disatukan", "Disatukan, lalu terbuka",
     "Sambil menjepit komponennya"),
    ("cal", "Pengukuran yang paling perlu dinolkan dulu?", "Resistor 0,22 Ω", "Resistor 4,7 kΩ",
     "Kapasitor 1 µF"),
    ("rugi", "Kapasitor: C turun 50%, ESR naik 30 kali. Kesimpulannya?", "Mengering, ganti",
     "Masih baik", "Salah memilih mode"),
    ("rugi", "D = 0,02. Berapa Q-nya?", "50", "0,02", "2"),
    ("rugi", "Induktor: DCR normal, Q sangat rendah. Kemungkinan?", "Lilitannya korslet",
     "Kawatnya putus", "Induktornya bagus sekali"),
    ("susun", "Kapasitor 100 pF di 1 kHz sebaiknya diukur sebagai...", "Cp", "Cs", "DCR"),
    ("susun", "Ls dan Lp jauh berbeda. Artinya?", "Ruginya besar", "Komponennya sempurna",
     "Baterainya lemah"),
    ("dcr", "Speaker 8 Ω terbaca DCR 6,6 Ω. Artinya?", "Normal", "Korslet", "Hampir putus"),
    ("selisih", "REL % tidak mau aktif. Sebab yang paling mungkin?", "Masih di LCR otomatis",
     "Frekuensinya 1 kHz", "Kapasitornya terlalu bagus"),
    ("sortir", "Acuan 10 nF, toleransi 5%. Kapasitor 10,6 nF?", "FAIL", "PASS", "OL"),
    ("aman", "Sebelum mengukur elektrolit dari catu daya?", "Kosongkan lewat resistor",
     "Panaskan dulu", "Balik polaritasnya"),
)


@dataclass
class Butir:
    jenis: str
    isi: object
    pilihan: list = field(default_factory=list)
    benar: bool = False
    dijawab: str = ""

    @property
    def satuan(self):
        return self.isi.satuan if self.jenis == "ukur" else ""

    @property
    def materi(self):
        return self.isi[0] if self.jenis == "teori" else self.isi.jenis

    @property
    def tanya(self):
        return self.isi[1] if self.jenis == "teori" else self.isi.tanya

    @property
    def kunci_jawaban(self):
        return self.isi[2] if self.jenis == "teori" else "\n" + lcr_soal.langkah(self.isi)

    def jawab_pilihan(self, i):
        self.dijawab, self.benar = self.pilihan[i]

    def jawab_angka(self, x):
        self.dijawab = f"{x:g}%".replace(".", ",") if self.satuan == "%" else satuan.tulis(
            x, self.satuan, 4)
        self.benar = lcr_soal.periksa(self.isi, x)[0] == "tepat"


def buat(acak=random):
    jumlah, hasil = dict(SUSUNAN), []
    for isi in acak.sample(TEORI, jumlah["teori"]):
        b = Butir("teori", isi, [(t, i == 0) for i, t in enumerate(isi[2:])])
        acak.shuffle(b.pilihan)
        hasil.append(b)
    for jenis in acak.sample(list(lcr_soal.JENIS), jumlah["ukur"]):
        s = lcr_soal.buat(jenis, acak)
        while not s.satuan:                  # D dan Q tidak bersatuan, jadi yang ditanya ESR
            s = lcr_soal.buat(jenis, acak)
        hasil.append(Butir("ukur", s))
    return hasil


def nama_materi(kunci):
    return next(p.judul for p in lcr_pelajaran.DAFTAR if p.kunci == kunci)
