"""Ujian GPP-4323: teori dan menyetel dari permintaan."""

import random
from dataclasses import dataclass, field

import psu_pelajaran
import psu_soal
from ujian import nilai, perlu_diulang  # noqa: F401  (dipakai halaman ujian)

WAKTU = 12 * 60
NILAI_LULUS = 75
SUSUNAN = (("teori", 6), ("setel", 4))

# (materi, pertanyaan, jawaban benar, dua jawaban salah)
TEORI = (
    ("volt", "Yang disetel lebih dulu sebelum menyambungkan rangkaian baru?",
     "Tegangan dan batas arus", "Hanya tegangan", "Tidak perlu, langsung nyalakan"),
    ("volt", "Rangkaian 5 V menarik 80 mA. Batas arus yang masuk akal?", "sekitar 0,2 A", "3 A",
     "0,05 A"),
    ("cc", "Layar menunjukkan CC merah. Artinya?", "Arusnya ditahan di batas, tegangannya turun",
     "Catu dayanya rusak", "Tegangannya terlalu tinggi"),
    ("cc", "Vset 12 V, Iset 0,5 A, beban 10 Ω. Tegangan keluarannya?", "5 V", "12 V", "0,5 V"),
    ("cc", "Vset 12 V, Iset 3 A, beban 10 Ω. Yang tertulis di layar?", "CV, 1,2 A", "CC, 3 A",
     "CC, 1,2 A"),
    ("lindung", "Beda OCP dengan batas arus?", "OCP mematikan keluaran, batas arus menahannya",
     "OCP menahan arus, batas arus mematikan", "Tidak ada bedanya"),
    ("lindung", "Untuk rangkaian yang rusak di atas 6 V, proteksi yang tepat?", "OVP 5,5 V",
     "OCP 6 A", "OVP 35 V"),
    ("lindung", "Tulisan OVP berwarna abu-abu. Artinya?", "OVP-nya belum dinyalakan",
     "OVP baru saja memutus", "Tegangannya nol"),
    ("seri", "Mode seri, Vset CH1 20 V. Tegangan CH1+ ke CH2−?", "40 V", "20 V", "10 V"),
    ("seri", "Untuk mendapat ±12 V, titik 0 V-nya di...", "COM, yaitu terminal CH1−",
     "terminal GND", "terminal CH2−"),
    ("paralel", "Mode paralel, Iset CH1 2 A. Arus paling besar di keluaran?", "4 A", "2 A", "1 A"),
    ("paralel", "Pada mode paralel, kabelnya diambil dari...", "CH1+ dan CH1−", "CH1+ dan CH2−",
     "CH1+ dan GND"),
    ("load", "Aki 12,6 V turun ke 12,0 V saat ditarik 2 A. Hambatan dalamnya?", "0,3 Ω", "6 Ω",
     "1,2 Ω"),
    ("load", "Batas daya mode Load tiap kanal?", "50 W", "96 W", "217 W"),
    ("aman", "Panel dikunci dengan Lock. Tombol yang tetap bekerja?", "On/Off", "Voltage", "Memory"),
    ("panel", "Terminal GND terhubung ke...", "tanah lewat steker", "CH1−", "semua kutub −"),
)


@dataclass
class Butir:
    jenis: str
    isi: object
    pilihan: list = field(default_factory=list)
    benar: bool = False
    dijawab: str = ""
    satuan = ""

    @property
    def materi(self):
        return self.isi[0] if self.jenis == "teori" else self.isi.jenis

    @property
    def tanya(self):
        return self.isi[1] if self.jenis == "teori" else self.isi.tanya

    @property
    def kunci_jawaban(self):
        return self.isi[2] if self.jenis == "teori" else "\n" + psu_soal.langkah(self.isi)

    def jawab_pilihan(self, i):
        self.dijawab, self.benar = self.pilihan[i]


def buat(acak=random):
    jumlah, hasil = dict(SUSUNAN), []
    for isi in acak.sample(TEORI, jumlah["teori"]):
        b = Butir("teori", isi, [(t, i == 0) for i, t in enumerate(isi[2:])])
        acak.shuffle(b.pilihan)
        hasil.append(b)
    return hasil + [Butir("setel", psu_soal.buat(j, acak))
                    for j in acak.sample(list(psu_soal.JENIS), jumlah["setel"])]


def nama_materi(kunci):
    return next(p.judul for p in psu_pelajaran.DAFTAR if p.kunci == kunci)
