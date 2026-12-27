"""Ujian campuran: membaca layar, multimeter, klip ground, teori, dan kasus perbaikan."""

import random
from dataclasses import dataclass, field

import gabungan
import kasus
import klip
import pelajaran
import satuan
import soal

WAKTU = 12 * 60               # detik
NILAI_LULUS = 75
SUSUNAN = (("baca", 4), ("gabungan", 1), ("klip", 1), ("teori", 4), ("kasus", 2))

# Pertanyaan teori: (materi, pertanyaan, jawaban benar, dua jawaban salah).
TEORI = (
    ("uji", "Gelombang kotak sinyal uji puncaknya miring. Apa yang dilakukan?",
     "Putar sekrup kompensasi di probe", "Ganti sekering osiloskop", "Putar trigger LEVEL"),
    ("uji", "Sakelar probe di ×10, menu Probe di x1. Tegangan yang terbaca...",
     "10 kali terlalu kecil", "10 kali terlalu besar", "tetap benar"),
    ("tegangan", "Gelombangnya melewati tepi atas dan bawah layar. Apa yang diputar?",
     "VOLTS/DIV ke angka yang lebih besar", "VOLTS/DIV ke angka yang lebih kecil", "TIME/DIV"),
    ("waktu", "Satu periode 4 kotak pada 250 µs/div. Berapa frekuensinya?",
     "1 kHz", "4 kHz", "250 Hz"),
    ("skala", "Hasil bacaan paling teliti didapat jika tinggi gelombangnya...",
     "3 sampai 7 kotak", "kurang dari 1 kotak", "tepat 8 kotak atau lebih"),
    ("trigger", "Gelombangnya terus bergeser ke samping. Penyebab yang paling mungkin?",
     "Level trigger di luar gelombang", "Probe terlalu panjang", "VOLTS/DIV terlalu besar"),
    ("trigger", "Kejadiannya hanya sekali, misalnya saat alat dinyalakan. Tombol apa yang dipakai?",
     "SINGLE", "Autoset", "Hardcopy"),
    ("trigger", "Apa beda mode Auto dan Normal?",
     "Auto tetap menggambar walaupun tidak ada trigger",
     "Normal tetap menggambar walaupun tidak ada trigger", "Auto mengatur VOLTS/DIV sendiri"),
    ("dc", "Kopling AC (~) dipakai untuk...",
     "melihat riak kecil di atas tegangan DC", "mengukur tegangan baterai",
     "mengukur tegangan yang lebih tinggi"),
    ("dc", "Dengan kopling AC, baterai 9 V terlihat sebagai...",
     "garis di 0 V", "garis di 9 V", "sinus 9 V"),
    ("riak", "Riak adaptor dengan empat dioda di listrik 50 Hz berfrekuensi...",
     "100 Hz", "50 Hz", "25 Hz"),
    ("ukur", "Sinyal 5 V tinggi selama 2 ms dan rendah selama 6 ms. Berapa duty cycle-nya?",
     "25%", "33%", "75%"),
    ("ambil", "Sinyal berulang tertutup derau acak. Mode Acquire apa yang membersihkannya?",
     "Average", "Peak-Detect", "Normal"),
    ("ambil", "Kapan Average tidak boleh dipakai?",
     "Saat mencari kejadian yang jarang muncul", "Saat sinyalnya berulang",
     "Saat memakai probe ×10"),
    ("fase", "CH2 tertinggal 1 kotak dan satu periodenya 8 kotak. Berapa beda fasenya?",
     "45°", "8°", "90°"),
    ("lanjut", "FFT menunjukkan...",
     "frekuensi apa saja yang ada di dalam sinyal", "beda fase dua kanal",
     "sinyal tanpa derau"),
    ("lanjut", "Di mode X-Y, dua sinus yang sama tanpa beda fase membentuk...",
     "garis miring", "lingkaran", "kotak"),
    ("klip", "Klip ground CH1 dan CH2 dijepitkan di dua titik yang berbeda. Akibatnya?",
     "Kedua titik itu terhubung singkat", "Tegangan kedua titik dijumlahkan",
     "Tidak ada, keduanya terpisah"),
    ("klip", "Cara aman mengukur tegangan resistor yang kedua ujungnya bukan ground?",
     "Dua probe, lalu MATH CH1−CH2", "Klip ground di salah satu ujungnya",
     "Lepas kabel ground osiloskop"),
    ("jebakan", "Layar menunjukkan 300 Hz, penghitung di bawah layar menunjukkan 1 MHz. Artinya?",
     "Gelombangnya palsu, TIME/DIV terlalu lambat", "Penghitungnya rusak",
     "Probenya harus di ×1"),
    ("jebakan", "Sinus 25 MHz, 1 Vpp di osiloskop 25 MHz terbaca sekitar...",
     "0,7 Vpp", "1 Vpp", "1,4 Vpp"),
    ("jebakan", "Di titik berhambatan besar, probe mana yang paling sedikit mengganggu?",
     "×10", "×1", "Sama saja"),
)


@dataclass
class Butir:
    """Satu soal ujian. isi: Soal, SoalMeter, tebakan klip, teori, atau (Kasus, kerusakan)."""
    jenis: str
    isi: object
    pilihan: list = field(default_factory=list)   # (tulisan, benar atau tidak)
    benar: bool = False
    dijawab: str = ""

    @property
    def materi(self):
        """Kunci pelajaran yang membahasnya, atau 'kasus'."""
        if self.jenis == "baca":
            return {"vpp": "tegangan", "periode": "waktu", "frek": "waktu", "dc": "dc",
                    "duty": "ukur", "fase": "fase"}[self.isi.jenis]
        return {"gabungan": "dc", "klip": "klip", "kasus": "kasus"}.get(self.jenis) or self.isi[0]

    @property
    def tanya(self):
        if self.jenis == "baca":
            return soal.TANYA[self.isi.jenis]
        if self.jenis == "gabungan":
            return self.isi.tanya
        if self.jenis == "teori":
            return self.isi[1]
        if self.jenis == "kasus":
            return f"{self.isi[0].cerita} Apa yang harus dilakukan?"
        jenis, satu, dua, _ = self.isi
        letak = " dan ".join(f"klip CH{i + 1} di {'ABC'[k]}" for i, k in enumerate((satu, dua))
                             if k is not None)
        nama = {"baterai": "Rangkaian baterai", "bumi": "Catu daya dengan C di ground"}[jenis]
        return f"{nama}, {letak}. Apa akibatnya?"

    @property
    def satuan(self):
        """Satuan jawaban angka, atau kosong untuk soal pilihan."""
        return {"baca": getattr(self.isi, "satuan", ""), "gabungan": "V"}.get(self.jenis, "")

    @property
    def kunci_jawaban(self):
        if self.satuan:
            x = self.isi.jawaban
            return (f"{x:.0f}{self.satuan}" if self.satuan in "%°" else
                    satuan.tulis(x, self.satuan))
        return next(t for t, benar in self.pilihan if benar)

    def jawab_angka(self, x):
        if self.jenis == "baca":
            self.benar = soal.periksa(self.isi, x).status in ("tepat", "hampir")
        else:
            self.benar = gabungan.periksa(self.isi, x)[0] in ("tepat", "hampir")
        self.dijawab = f"{x:g}%" if self.satuan == "%" else (
            f"{x:g}°" if self.satuan == "°" else satuan.tulis(x, self.satuan))

    def jawab_pilihan(self, i):
        self.dijawab, self.benar = self.pilihan[i]


def _butir(jenis, isi, acak):
    b = Butir(jenis, isi)
    if jenis == "teori":
        b.pilihan = [(t, i == 0) for i, t in enumerate(isi[2:])]
        acak.shuffle(b.pilihan)
    elif jenis == "klip":
        b.pilihan = [(t, t == isi[3]) for t in (klip.AMAN, klip.BERUBAH, klip.RUSAK)]
    elif jenis == "kasus":
        b.pilihan = [(t, k == isi[1]) for k, t in isi[0].tindakan.items()]
        acak.shuffle(b.pilihan)
    return b


def buat(acak=random):
    """Dua belas soal: jenis bacaan, materi teori, dan kasusnya tidak ada yang kembar."""
    jumlah = dict(SUSUNAN)
    isi = [("baca", soal.buat(j, False, acak))
           for j in acak.sample(list(soal.JENIS), jumlah["baca"])]
    isi += [("gabungan", gabungan.buat(acak)) for _ in range(jumlah["gabungan"])]
    isi += [("klip", t) for t in acak.sample(klip.TEBAKAN, jumlah["klip"])]
    materi = acak.sample(sorted({t[0] for t in TEORI}), jumlah["teori"])
    isi += [("teori", acak.choice([t for t in TEORI if t[0] == m])) for m in materi]
    isi += [("kasus", (k, acak.choice(list(k.tindakan))))
            for k in acak.sample(kasus.DAFTAR, jumlah["kasus"])]
    return [_butir(j, x, acak) for j, x in isi]


def nilai(daftar):
    return round(100 * sum(b.benar for b in daftar) / len(daftar))


def nama_materi(kunci):
    return next((p.judul for p in pelajaran.DAFTAR if p.kunci == kunci), "Kasus perbaikan")


def perlu_diulang(riwayat):
    """Materi yang salah di tiga ujian terakhir, yang paling sering lebih dulu."""
    jumlah = {}
    for u in riwayat[-3:]:
        for m in u["salah"]:
            jumlah[m] = jumlah.get(m, 0) + 1
    return sorted(jumlah, key=lambda m: -jumlah[m])
