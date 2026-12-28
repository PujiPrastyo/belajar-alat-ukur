"""Soal membaca sinyal digital: rekaman acak, pemeriksaan, dan langkah penyelesaiannya."""

import random
import re
from dataclasses import dataclass

import satuan
from jalur import Papan, i2c, pwm, spi, tetap, uart

JENIS = {"kursor": "Lebar dan frekuensi pulsa", "uart": "UART", "i2c": "I²C", "spi": "SPI"}
KESALAHAN = {"satuan": "Salah awalan satuan", "tukar": "Tertukar antara lebar pulsa dan periode",
             "baud": "Baud rate keliru", "urut": "Urutan bit atau byte keliru",
             "rw": "Bit R/W ikut dibaca sebagai alamat", "baca": "Angkanya keliru dibaca"}
BAUD = (2400, 4800, 9600, 19200, 38400, 57600, 115200)
ALAMAT = {0x68: "DS1307", 0x48: "LM75", 0x50: "24C32", 0x3C: "SSD1306", 0x27: "PCF8574", 0x76: "BMP280"}


@dataclass(frozen=True)
class Soal:
    jenis: str
    apa: str                  # lebar, frek, duty, baud, byte, alamat, data, mosi, atau miso
    frek: float               # frekuensi, baud rate, atau clock
    a: int = 0                # duty dalam persen, byte, atau alamat
    b: int = 0                # byte kedua

    @property
    def satuan(self):
        return {"lebar": "s", "frek": "Hz", "duty": "%", "baud": "baud"}.get(self.apa, "hex")

    @property
    def tanya(self):
        return {
            "lebar": "Berapa lebar pulsa tingginya?", "frek": "Berapa frekuensinya?",
            "duty": "Berapa duty cycle-nya?", "baud": "Berapa baud rate sinyal ini?",
            "byte": f"Baud rate-nya {self.frek:g}, 8N1. Byte pertama yang dikirim?",
            "alamat": "Alamat perangkat yang dipanggil (7 bit)?",
            "data": "Byte data pertama setelah alamatnya?",
            "mosi": "Byte pertama yang dikirim mikrokontroler (MOSI)? Mode SPI 0.",
            "miso": "Byte kedua yang dijawab perangkatnya (MISO)? Mode SPI 0."}[self.apa]

    @property
    def jawaban(self):
        if self.apa == "lebar":
            return self.a / 100 / self.frek
        return {"frek": self.frek, "baud": self.frek, "data": self.b, "miso": self.b}.get(self.apa,
                                                                                          self.a)

    @property
    def lama(self):
        """Panjang satu kiriman, atau beberapa periode, dalam detik."""
        return {"kursor": 4, "uart": 30, "i2c": 30, "spi": 32}[self.jenis] / self.frek

    def papan(self):
        """Papan dengan sinyal soal ini."""
        if self.jenis == "kursor":
            pin = {"OUT": pwm(self.frek, self.a / 100)}
        elif self.jenis == "uart":
            isi = bytes((self.a, self.b, 0x0D))
            pin = {"TX": uart(isi, self.frek, max(0.01, 60 / self.frek))}
        elif self.jenis == "i2c":
            pin = dict(zip(("SCL", "SDA"), i2c([(self.a, "w", (self.b, 0x10), (1, 1, 1), False)],
                                               self.frek, 0.005)))
        else:
            pin = dict(zip(("CS", "CLK", "MOSI", "MISO"),
                           spi((self.a, 0, 0), (0, self.b, 0x55), self.frek, 0.002)))
        return Papan("soal", "Papan soal", "?", "", {"GND": tetap(0, 0.0), **pin})

    def setelan(self):
        """(kabel, laju, banyak, pemicu) supaya sinyalnya langsung terekam dengan baik."""
        pin = [n for n in self.papan().pin if n != "GND"]
        kabel = {"GND": "GND", **dict(enumerate(pin))}
        if self.jenis == "kursor":
            sempit = min(self.a, 100 - self.a) / 100 / self.frek     # paling sedikit 99 cuplikan
            return kabel, next(x for x in (1e6, 4e6, 8e6, 24e6) if x * sempit > 99), 10_000, {0: "r"}
        if self.jenis == "uart":
            return kabel, *((1e6, 100_000) if self.frek < 5e4 else (4e6, 10_000)), {0: "f"}
        if self.jenis == "i2c":
            return kabel, 4e6, 10_000, {1: "f"}
        return kabel, 24e6, 10_000, {0: "f"}


def buat(jenis, acak=random):
    if jenis == "campur":
        jenis = acak.choice(list(JENIS))
    if jenis == "kursor":
        apa = acak.choice(("lebar", "frek", "duty"))
        return Soal(jenis, apa, float(acak.choice((500, 800, 1000, 1250, 2000, 2500, 4000, 5000, 8000,
                                                   10000))), acak.choice((10, 20, 25, 40, 60, 75, 80)))
    if jenis == "uart":
        apa = acak.choice(("baud", "byte"))
        # Untuk mencari baud rate, byte pertamanya punya pulsa selebar satu bit.
        a = 0x55 if apa == "baud" else acak.randint(0x21, 0x7E)
        return Soal(jenis, apa, float(acak.choice(BAUD)), a, acak.randint(0x21, 0x7E))
    if jenis == "i2c":
        return Soal(jenis, acak.choice(("alamat", "data")), acak.choice((1e5, 4e5)),
                    acak.choice(list(ALAMAT)), acak.randint(1, 254))
    return Soal(jenis, acak.choice(("mosi", "miso")), acak.choice((5e5, 1e6, 2e6)),
                acak.randint(1, 254), acak.randint(1, 254))


# --- Jawaban -------------------------------------------------------------

class BukanHeks(ValueError):
    pass


def baca_heks(teks):
    """'0x9F', '9f', atau '9Fh' -> 159"""
    cocok = re.fullmatch(r"\s*(?:0x)?([0-9a-fA-F]{1,2})h?\s*", teks)
    if not cocok:
        raise BukanHeks(teks)
    return int(cocok.group(1), 16)


def _balik(x):
    return int(f"{x:08b}"[::-1], 2)


def periksa(s, x):
    """(status, pesan, kesalahan)"""
    benar = s.jawaban
    if s.satuan == "hex":
        return _periksa_heks(s, int(x))
    if s.apa == "duty":
        if abs(x - benar) <= 1.5:
            return "tepat", "Tepat!", ""
        if abs(100 - x - benar) <= 1.5:
            return "hampir", "Itu bagian rendahnya. Duty cycle menghitung bagian yang tinggi.", "tukar"
        return "salah", "Belum tepat. Duty cycle = lebar pulsa tinggi ÷ periode × 100%.", "baca"
    if s.apa == "baud":
        if abs(x / benar - 1) <= 0.03:
            return "tepat", "Tepat!", ""
        return "salah", "Belum tepat. Baud rate = 1 ÷ lebar pulsa yang paling sempit.", "baud"
    if abs(x / benar - 1) <= 0.02:
        return "tepat", "Tepat!", ""
    if any(abs(x * 10.0 ** k / benar - 1) <= 0.02 for k in (-9, -6, -3, 3, 6, 9)):
        return "hampir", "Angkanya benar, tetapi awalan satuannya keliru.", "satuan"
    periode, tinggi = 1 / s.frek, s.a / 100 / s.frek
    if s.apa == "lebar" and min(abs(x / periode - 1), abs(x / (periode - tinggi) - 1)) <= 0.02:
        return "salah", "Itu bukan bagian yang tinggi. Ukur dari tepi naik ke tepi turun.", "tukar"
    if s.apa == "frek" and min(abs(x * tinggi - 1), abs(x * (periode - tinggi) - 1)) <= 0.02:
        return "salah", "Itu dari lebar pulsanya. Ukur satu periode: tepi naik ke tepi naik.", "tukar"
    return "salah", "Belum tepat. Perbesar gambarnya, lalu tempelkan kursor ke tepinya.", "baca"


def _periksa_heks(s, x):
    if x == s.jawaban:
        return "tepat", "Tepat!", ""
    if s.apa == "alamat" and x >> 1 == s.a:
        return "hampir", "Itu 8 bit termasuk R/W. Alamat 7 bitnya tanpa bit terakhir.", "rw"
    if x == _balik(s.jawaban):
        awal = "rendah" if s.jenis == "uart" else "tinggi"
        return "salah", f"Urutan bitnya terbalik. Di sini bit paling {awal} dikirim lebih dulu.", "urut"
    if x in (s.a, s.b):
        return "salah", "Itu byte yang lain. Perhatikan urutan dan jalurnya.", "urut"
    if s.apa == "byte":
        return "salah", f"Belum tepat. Periksa apakah baud rate-nya sudah {s.frek:g}.", "baud"
    return "salah", "Belum tepat. Periksa kanal yang dipilih di pembacanya.", "baca"


def tulis_jawaban(s):
    if s.satuan == "hex":
        return f"0x{s.jawaban:02X}"
    if s.satuan in ("%", "baud"):
        return f"{s.jawaban:g}{'%' if s.satuan == '%' else ' baud'}"
    return satuan.tulis(s.jawaban, s.satuan, 4)


def langkah(s):
    kursor = "Tekan tombol kursor, lalu seret kedua garisnya"
    if s.jenis == "kursor":
        apa = {"lebar": [f"{kursor} ke tepi naik dan tepi turun pulsa yang sama.",
                         "Baca angka pertama di antara kedua bendera."],
               "frek": [f"{kursor} ke dua tepi naik yang berurutan.",
                        "Baca angka kedua di antara kedua bendera."],
               "duty": [f"{kursor} ke satu pulsa tinggi, lalu ke satu periode.",
                        "Bagi keduanya, kali 100%."]}[s.apa]
        baris = ["Putar roda mouse sampai beberapa periode terlihat jelas.", *apa]
    elif s.apa == "baud":
        baris = ["Perbesar sampai pulsa yang paling sempit terlihat jelas.",
                 f"{kursor} ke kedua tepinya. Angka keduanya adalah baud rate.",
                 "Pilih baud rate standar yang paling dekat."]
    else:
        pilih = {"uart": f"RX = D0, Baud rate = {s.frek:g}", "i2c": "SCL = D0, SDA = D1",
                 "spi": "CLK = D1, MOSI = D2, MISO = D3, CS# = D0"}[s.jenis]
        baca = {"byte": "Baca data pertama setelah Start.", "alamat": "Baca angka setelah “Address "
                                                                      "write”.",
                "data": "Baca “Data write” yang pertama.", "mosi": "Baca angka pertama di baris "
                                                                   "MOSI data.",
                "miso": "Baca angka kedua di baris MISO data."}[s.apa]
        nama = {"uart": "UART", "i2c": "I²C", "spi": "SPI"}[s.jenis]
        baris = [f"Tekan tombol pembaca protokol (segi enam kuning-hijau), pilih {nama}.",
                 f"Setel {pilih}.", baca]
    baris.append(f"Jawabannya {tulis_jawaban(s)}.")
    return "\n".join(f"{i}. {b}" for i, b in enumerate(baris, 1))


# --- Latihan harian ------------------------------------------------------

BANYAK = 5


def kunci(s):
    return f"{s.jenis}|{s.apa}|{s.frek}|{s.a}|{s.b}"


def dari_kunci(teks):
    try:
        jenis, apa, frek, a, b = teks.split("|")
        s = Soal(jenis, apa, float(frek), int(a), int(b))
        if jenis not in JENIS or not s.tanya or not 0 <= s.a <= 255 or not 0 <= s.b <= 255:
            return None
        s.papan()
        s.setelan()
        return s
    except (ValueError, KeyError, ZeroDivisionError, StopIteration):
        return None


def susun(kemajuan, acak=random):
    """Soal ulangan yang jatuh tempo lebih dulu, lalu soal baru sampai lima."""
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo()) if s][:BANYAK]
    while len(daftar) < BANYAK:
        s = buat("campur", acak)
        if s not in daftar:
            daftar.append(s)
    return daftar
