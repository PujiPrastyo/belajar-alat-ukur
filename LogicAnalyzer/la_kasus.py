"""Kasus logic analyzer: barang yang tidak bekerja, dan sebabnya terlihat di jalur digitalnya."""

from dataclasses import dataclass, field
from typing import Callable

from jalur import Jalur, Papan, derau, i2c, pantul, pwm, spi, tetap, uart


@dataclass(frozen=True)
class KasusLa:
    kunci: str                # disimpan di logika.json, jangan diubah
    judul: str
    cerita: str
    ic: str                   # tulisan di keping utamanya
    pin: Callable             # (kerusakan atau None) -> {nama pin: Jalur}
    tindakan: dict = field(hash=False)
    bukti: dict = field(hash=False)

    def papan(self, rusak=None):
        return Papan(self.kunci, "Papan yang diperiksa", self.ic, "",
                     {"GND": tetap(0, 0.0), **self.pin(rusak)})


def _balik(j):
    """Tingkatnya dibalik."""
    return Jalur(1 - j.awal, j.tepi, j.periode, j.volt)


def _suhu(rusak):
    alamat, ada = 0x4F if rusak == "alamat" else 0x48, rusak not in ("alamat", "mati")
    scl, sda = i2c([(alamat, "r", (0x19, 0x80), (1, 1, 0), False) if ada else
                    (alamat, "w", (), (0,), False)], 1e5, 0.004)
    if rusak == "pullup":
        sda = tetap(0, 0.3)
    if rusak == "tukar":
        scl, sda = sda, scl
    return {"SCL": scl, "SDA": sda, "VS": tetap(0, 0.0) if rusak == "mati" else tetap(1, 3.3)}


def _terminal(rusak):
    if rusak == "kosong":
        return {"TX": tetap(1), "VCC": tetap(1)}
    j = uart(b"SUHU 27C\r\n", 19200 if rusak == "baud" else 9600, 0.05,
             paritas="even" if rusak == "paritas" else "none")
    return {"TX": _balik(j) if rusak == "balik" else j, "VCC": tetap(1)}


def _flash(rusak):
    sunyi = (0xFF,) * 4
    jawab = sunyi if rusak in ("cs", "mode", "miso") else (0, 0xEF, 0x40, 0x16)
    cs, clk, mosi, miso = spi((0x9F, 0, 0, 0), jawab, 1e6, 0.002, 1 if rusak == "mode" else 0)
    if rusak in ("cs", "mode", "miso"):
        miso = tetap(1, 3.3)
    if rusak == "cs":
        cs = tetap(1, 3.3)
    if rusak == "tukar":
        mosi, miso = miso, mosi
    return {"CS": cs, "CLK": clk, "MOSI": mosi, "MISO": miso}


def _servo(rusak):
    if rusak == "goyang":
        tepi = []
        for i, lebar in enumerate((1.5e-3, 1.12e-3, 1.83e-3, 1.31e-3, 1.95e-3)):
            tepi += [i * 0.02 + 1e-3, i * 0.02 + 1e-3 + lebar]
        return {"SIG": Jalur(0, tepi, 0.1), "VCC": tetap(1)}
    periode, lebar = 0.005 if rusak == "periode" else 0.02, 4e-4 if rusak == "lebar" else 1.5e-3
    return {"SIG": pwm(1 / periode, lebar / periode, 1.8 if rusak == "volt" else 5.0), "VCC": tetap(1)}


def _tombol(rusak):
    if rusak == "melayang":
        return {"KEY": derau(11), "VCC": tetap(1)}
    if rusak == "macet":
        return {"KEY": tetap(0, 0.1), "VCC": tetap(1)}
    return {"KEY": pantul() if rusak else Jalur(1, (0.02, 0.11), 0.2), "VCC": tetap(1)}


def _gps(rusak):
    if rusak == "mati":
        return {"TX": tetap(0, 0.0), "VCC": tetap(0, 0.0)}
    isi = b"$GPGLL,,,,,V\r\n" if rusak == "antena" else b"$GPGLL,0614.5,S,A\r\n"
    return {"TX": uart(isi, 4800 if rusak == "baud" else 9600, 0.08, volt=3.3), "VCC": tetap(1, 3.3)}


DAFTAR = (
    KasusLa("suhu", "Termometer menunjukkan −127 °C",
            "Angka itu muncul saat sensornya tidak terbaca. Sensornya LM75 beralamat 48 "
            "(heksadesimal), "
            "di jalur I²C 100 kHz.", "ATmega328", _suhu,
            {"alamat": "Betulkan alamat sensor di programnya", "mati": "Sambungkan catu daya sensornya",
             "tukar": "Tukar kabel SCL dan SDA", "pullup": "Pasang resistor pull-up di SDA"},
            {"alamat": "Yang dipanggil alamat 4F, lalu NACK. Sensornya ada di 48.",
             "mati": "Alamatnya sudah benar, 48, tetapi dijawab NACK. Pin VS sensornya rendah.",
             "tukar": "Clock yang teratur justru ada di pin SDA. Setelah kanalnya ditukar, bacaannya "
                      "masuk akal.",
             "pullup": "SCL bekerja, tetapi SDA rendah terus. Tanpa pull-up tidak ada yang "
                       "menaikkannya."}),
    KasusLa("terminal", "Layar serial berisi huruf acak",
            "Modul ini mengirim suhu lewat TX. Programnya membaca dengan 9600 baud, 8 bit, tanpa "
            "paritas. Yang muncul hanya huruf acak, atau tidak ada sama sekali.", "SENSOR", _terminal,
            {"baud": "Ganti baud rate programnya ke 19200", "balik": "Pasang pembalik sinyal di TX",
             "paritas": "Setel paritas genap di programnya", "kosong": "Hidupkan pengiriman di "
                                                                       "modulnya"},
            {"baud": "Pulsa tersempitnya 52 µs, bukan 104 µs. 1 ÷ 52 µs = 19200 baud.",
             "balik": "Saat diam jalurnya rendah, padahal UART seharusnya tinggi. Sinyalnya terbalik.",
             "paritas": "Beberapa byte ditandai Frame error. Dengan Parity even semuanya terbaca: SUHU "
                        "27C.",
             "kosong": "TX tinggi terus. Modulnya hidup, tetapi tidak mengirim apa pun."}),
    KasusLa("flash", "Flash selalu dibaca FF",
            "Program meminta identitas flash dengan perintah 9F, lalu selalu menerima FF. Flash W25Q32 "
            "ini memakai SPI mode 0, 1 MHz.", "W25Q32", _flash,
            {"cs": "Betulkan nomor pin CS di programnya", "miso": "Sambungkan kembali jalur MISO",
             "mode": "Ganti programnya ke mode SPI 0", "tukar": "Tukar jalur MOSI dan MISO"},
            {"cs": "CS tidak pernah turun, jadi flash-nya tidak pernah dipilih.",
             "miso": "CS, CLK, dan perintah 9F benar, tetapi MISO tinggi terus. Jalurnya putus.",
             "mode": "Dengan mode 0, MOSI terbaca bukan 9F. Datanya berganti di tepi naik CLK: itu "
                     "mode 1.",
             "tukar": "Perintah 9F ada di pin MISO, dan jawabannya di pin MOSI."}),
    KasusLa("servo", "Servo bergetar atau diam",
            "Servo ini perlu pulsa 1 sampai 2 ms yang berulang setiap 20 ms. Mekaniknya sudah "
            "diperiksa "
            "dan baik.", "ESP32", _servo,
            {"periode": "Betulkan periode PWM-nya", "lebar": "Betulkan lebar pulsanya",
             "volt": "Pasang pengubah tingkat tegangan", "goyang": "Buat pulsanya dengan timer, bukan "
                                                                   "delay di program"},
            {"periode": "Pulsanya 1,5 ms sudah benar, tetapi berulang setiap 5 ms.",
             "lebar": "Periodenya 20 ms sudah benar, tetapi pulsanya hanya 0,4 ms.",
             "volt": "SIG terbaca rendah terus, padahal programnya berjalan. Tegangannya hanya 1,8 V.",
             "goyang": "Lebar pulsanya berganti-ganti, dari 1,1 sampai 1,95 ms."}),
    KasusLa("tombol", "Penghitung pintu selalu lebih",
            "Setiap pintu dibuka, tombol KEY seharusnya turun satu kali. Hitungannya jauh lebih "
            "banyak, "
            "atau tidak bertambah sama sekali.", "ATmega328", _tombol,
            {"pantul": "Tunggu 20 ms di program setelah tombol berubah",
             "melayang": "Pasang resistor pull-up di KEY", "macet": "Ganti tombolnya"},
            {"pantul": "Setiap ditekan, KEY turun beberapa kali dalam beberapa milidetik. Kontaknya "
                       "memantul.",
             "melayang": "KEY naik turun tidak beraturan walaupun tidak ditekan. Jalurnya mengambang.",
             "macet": "KEY rendah terus. Kontak tombolnya menempel."}),
    KasusLa("gps", "Alat pelacak tanpa lokasi",
            "Modul GPS-nya mengirim kalimat NMEA lewat TX, 9600 baud. Kalimat yang berisi lokasi "
            "berakhir dengan A, yang belum mendapat sinyal satelit berakhir dengan V.", "NEO-6M", _gps,
            {"antena": "Pindahkan antenanya ke tempat terbuka", "baud": "Ganti baud rate "
                                                                        "programnya ke 4800",
             "mati": "Periksa catu daya modulnya"},
            {"antena": "Kalimatnya utuh, tetapi kosong dan berakhir dengan V. Modulnya sehat, "
                       "sinyal satelitnya belum ada.",
             "baud": "Pulsa tersempitnya 208 µs, jadi baud rate-nya 4800.",
             "mati": "TX dan VCC sama-sama rendah. Modulnya tidak mendapat daya."}),
)
