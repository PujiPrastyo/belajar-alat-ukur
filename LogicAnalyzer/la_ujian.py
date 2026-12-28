"""Ujian logic analyzer: teori dan membaca rekaman."""

import random
from dataclasses import dataclass, field

import la_pelajaran
import la_soal
from ujian import nilai, perlu_diulang  # noqa: F401  (dipakai halaman ujian)

WAKTU = 15 * 60
NILAI_LULUS = 75
SUSUNAN = (("teori", 6), ("baca", 4))

# (materi, pertanyaan, jawaban benar, dua jawaban salah)
TEORI = (
    ("panel", "Yang tidak bisa dilihat dengan logic analyzer?", "Bentuk tegangan yang miring atau "
     "bergelombang", "Urutan bit", "Lebar pulsa"),
    ("panel", "Kapan logic analyzer lebih cocok daripada osiloskop dua kanal?", "Melihat SPI empat "
                                                                                "jalur",
     "Mengukur riak catu daya", "Melihat sinyal audio"),
    ("sambung", "Kabel yang dipasang lebih dulu?", "GND", "CH0", "CLK"),
    ("sambung", "Driver PulseView untuk alat 24 MHz 8 kanal?", "fx2lafw", "demo", "saleae-logic16"),
    ("sambung", "Tegangan masukan paling tinggi?", "5,25 V", "12 V", "24 V"),
    ("cuplik", "SPI dengan clock 2 MHz. Laju paling rendah yang masih layak?", "8 MHz", "2 MHz",
     "500 kHz"),
    ("cuplik", "1 M cuplikan di 4 MHz. Panjang rekamannya?", "0,25 detik", "4 detik", "1 detik"),
    ("cuplik", "Clock 2 MHz direkam di 1 MHz. Yang terlihat?", "Sinyal pelan atau diam", "Clock 2 MHz",
     "Clock 1 MHz"),
    ("picu", "Pemicu yang cocok untuk awal byte UART?", "Turun", "Naik", "Tinggi"),
    ("picu", "Dua kanal sama-sama diberi pemicu. Rekaman mulai saat...", "keduanya terpenuhi bersamaan",
     "salah satunya terpenuhi", "yang pertama dipasang terpenuhi"),
    ("kursor", "Di antara kursor tertulis 20 ms / 50 Hz. Itu diukur dari...",
     "tepi naik ke tepi naik berikutnya", "tepi naik ke tepi turun", "awal ke akhir rekaman"),
    ("uart", "Pulsa paling sempit 8,7 µs. Baud rate-nya?", "115200", "9600", "87000"),
    ("uart", "Urutan bit data UART?", "Dari yang paling rendah", "Dari yang paling tinggi",
     "Tergantung baud rate"),
    ("uart", "Banyak Frame error. Sebab yang paling mungkin?", "Baud rate keliru", "Kabelnya terlalu "
     "pendek", "Laju cuplik terlalu tinggi"),
    ("i2c", "Start pada I²C?", "SDA turun saat SCL tinggi", "SCL turun saat SDA tinggi",
     "SDA naik saat "
     "SCL tinggi"),
    ("i2c", "Setelah alamat muncul NACK. Artinya?", "Tidak ada perangkat yang menjawab",
     "Datanya diterima", "Perangkatnya sibuk mengirim"),
    ("i2c", "Lembar data menulis alamat tulis 0xD0. Alamat 7 bitnya?", "0x68", "0xD0", "0xD1"),
    ("spi", "CLK tinggi saat diam. Berarti...", "CPOL = 1", "CPHA = 1", "CPOL = 0"),
    ("spi", "Jalur dari perangkat ke mikrokontroler?", "MISO", "MOSI", "CS"),
    ("rusak", "Semua kanal naik turun tidak beraturan. Periksa...", "GND", "baud rate", "mode SPI"),
    ("rusak", "TX 1,8 V selalu terbaca rendah. Sebabnya?", "Di bawah batas tinggi 2,0 V",
     "Laju cupliknya terlalu cepat", "Pembacanya belum ditambahkan"),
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
        return self.isi.satuan if self.jenis == "baca" else ""

    @property
    def materi(self):
        return self.isi[0] if self.jenis == "teori" else self.isi.jenis

    @property
    def tanya(self):
        return self.isi[1] if self.jenis == "teori" else self.isi.tanya

    @property
    def kunci_jawaban(self):
        return self.isi[2] if self.jenis == "teori" else "\n" + la_soal.langkah(self.isi)

    def jawab_pilihan(self, i):
        self.dijawab, self.benar = self.pilihan[i]

    def jawab_angka(self, x, tertulis=""):
        self.dijawab = tertulis or f"{x:g}"
        self.benar = la_soal.periksa(self.isi, x)[0] == "tepat"


def buat(acak=random):
    jumlah, hasil = dict(SUSUNAN), []
    for isi in acak.sample(TEORI, jumlah["teori"]):
        b = Butir("teori", isi, [(t, i == 0) for i, t in enumerate(isi[2:])])
        acak.shuffle(b.pilihan)
        hasil.append(b)
    return hasil + [Butir("baca", la_soal.buat(j, acak))
                    for j in acak.sample(list(la_soal.JENIS), jumlah["baca"])]


def nama_materi(kunci):
    return next(p.judul for p in la_pelajaran.DAFTAR if p.kunci == kunci)
