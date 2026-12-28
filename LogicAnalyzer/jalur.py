"""Sinyal digital di papan uji: tepi-tepinya terhadap waktu, berulang setiap periode."""

import math
import random
from bisect import bisect_right
from dataclasses import dataclass, field


class Jalur:
    """Tingkat logika satu jalur. tepi: saat-saat tingkatnya berganti, dalam [0, periode)."""

    rendah = 0.0                             # tegangan terendahnya; di bawah −0,5 V berbahaya

    def __init__(self, awal, tepi=(), periode=1.0, volt=5.0):
        self.awal, self.tepi = int(awal), sorted(tepi)
        self.periode, self.volt = periode, volt
        if len(self.tepi) % 2:
            raise ValueError("Jumlah tepinya harus genap supaya bisa berulang")

    def nilai(self, t):
        # Dihitung persis seperti antara(), supaya tepi yang jatuh tepat di t tidak dihitung dua kali.
        dasar = math.floor(t / self.periode) * self.periode
        return (self.awal + bisect_right(self.tepi, t, key=lambda x: dasar + x)) & 1

    def antara(self, t0, t1):
        """Semua tepi sesudah t0 sampai t1."""
        if not self.tepi:
            return
        putaran = math.floor(t0 / self.periode)
        while putaran * self.periode <= t1:
            dasar = putaran * self.periode
            for x in self.tepi:
                t = dasar + x
                if t > t1:
                    return
                if t > t0:
                    yield t
            putaran += 1


class _Tulis:
    """Mencatat perubahan tingkat menurut waktu, lalu menjadikannya Jalur."""

    def __init__(self, awal=1):
        self.awal = self.kini = awal
        self.tepi = []

    def ke(self, t, tingkat):
        if tingkat != self.kini:
            self.tepi.append(t)
            self.kini = tingkat

    def jadi(self, periode, volt):
        if self.kini != self.awal:
            raise ValueError("Jalurnya tidak kembali ke tingkat awal")
        return Jalur(self.awal, self.tepi, periode, volt)


def pwm(frek, duty, volt=5.0):
    return Jalur(1, (duty / frek, 0.999999999 / frek), 1 / frek, volt)


def tetap(tingkat, volt=5.0):
    return Jalur(tingkat, volt=volt)


def uart(isi, baud, periode, bit=8, paritas="none", stop=1, jeda=0.0, mulai=1e-3, volt=5.0):
    """isi: bytes. jeda: detik antara dua byte."""
    j, w, t = _Tulis(1), 1 / baud, mulai
    for b in isi:
        bingkai = [0] + [b >> i & 1 for i in range(bit)]
        if paritas != "none":
            bingkai.append((sum(bingkai) + (paritas == "odd")) & 1)
        for i, x in enumerate(bingkai):
            j.ke(t + i * w, x)
        t += len(bingkai) * w
        j.ke(t, 1)
        t += stop * w + jeda
    if t > periode:
        raise ValueError("Periodenya terlalu pendek")
    return j.jadi(periode, volt)


def i2c(transaksi, frek, periode, mulai=5e-4, volt=3.3):
    """transaksi: [(alamat 7 bit, "w" atau "r", isi, ack, ulang)]. ack: jawaban untuk tiap byte
    termasuk alamatnya. ulang: transaksi berikutnya dimulai tanpa STOP. -> (SCL, SDA)"""
    scl, sda, w, t = _Tulis(1), _Tulis(1), 1 / frek, mulai
    for alamat, arah, isi, ack, ulang in transaksi:
        sda.ke(t, 0)                                     # START
        t += w / 2
        for ke, b in enumerate((alamat << 1 | (arah == "r"), *isi)):
            for x in [b >> i & 1 for i in range(7, -1, -1)] + [0 if ack[ke] else 1]:
                scl.ke(t, 0)
                sda.ke(t + w / 4, x)
                scl.ke(t + w / 2, 1)
                t += w
            if not ack[ke] and arah == "w":
                break
        scl.ke(t, 0)
        if ulang:                                        # SDA naik dulu, lalu START lagi
            sda.ke(t + w / 4, 1)
            scl.ke(t + w / 2, 1)
            t += w
        else:
            sda.ke(t + w / 4, 0)
            scl.ke(t + w / 2, 1)
            sda.ke(t + w, 1)                             # STOP
            t += w + 3e-4
    return scl.jadi(periode, volt), sda.jadi(periode, volt)


def spi(kirim, terima, frek, periode, mode=0, mulai=2e-4, volt=3.3):
    """-> (CS, CLK, MOSI, MISO), bit paling tinggi lebih dulu."""
    cpol, cpha = mode >> 1, mode & 1
    cs, clk, mosi, miso = _Tulis(1), _Tulis(cpol), _Tulis(0), _Tulis(0)
    w, t = 1 / frek, mulai
    cs.ke(t, 0)
    t += w
    for a, b in zip(kirim, terima):
        for i in range(7, -1, -1):
            data = t + w / 8 if cpha else t - 3 * w / 8  # sedikit sesudah tepi pasangannya
            mosi.ke(data, a >> i & 1)
            miso.ke(data, b >> i & 1)
            clk.ke(t, 1 - cpol)
            clk.ke(t + w / 2, cpol)
            t += w
        t += 2 * w
    cs.ke(t, 1)
    mosi.ke(t + w, 0)
    miso.ke(t + w, 0)
    return tuple(j.jadi(periode, volt) for j in (cs, clk, mosi, miso))


def onewire(isi, periode, mulai=1e-3, volt=5.0):
    """Reset, jawaban hadir, lalu semua byte. Yang mengirim perintah dan yang menjawab satu jalur."""
    d, t = _Tulis(1), mulai
    for rendah, tunggu in ((500e-6, 30e-6), (120e-6, 400e-6)):
        d.ke(t, 0)
        d.ke(t + rendah, 1)
        t += rendah + tunggu
    for x in isi:
        for n in range(8):
            d.ke(t, 0)
            d.ke(t + (6e-6 if x >> n & 1 else 60e-6), 1)
            t += 70e-6
        t += 40e-6
    return d.jadi(periode, volt)


def crc_dallas(isi):
    """Byte pemeriksa DS18B20."""
    crc = 0
    for x in isi:
        for _ in range(8):
            crc, x = crc >> 1 ^ (0x8C if (crc ^ x) & 1 else 0), x >> 1
    return crc


def pantul(periode=0.2, benih=3, volt=5.0):
    """Tombol ke GND: kontaknya memantul beberapa kali saat ditekan dan saat dilepas."""
    acak, tepi = random.Random(benih), []
    for awal in (0.02, 0.11):
        t = awal
        tepi.append(t)
        for _ in range(6):
            t += acak.uniform(6e-5, 7e-4)
            tepi.append(t)
    return Jalur(1, tepi, periode, volt)


def derau(benih):
    """Yang terbaca saat GND-nya tidak tersambung: naik turun tidak beraturan."""
    acak, t, tepi = random.Random(benih), 0.0, []
    while t < 0.02:
        t += acak.choice((3e-6, 2e-5, 9e-5, 4e-4)) * acak.uniform(0.4, 1.6)
        tepi.append(t)
    return Jalur(0, tepi[:len(tepi) // 2 * 2], 0.021)


# --- Papan yang diuji ----------------------------------------------------

@dataclass(frozen=True)
class Papan:
    kunci: str
    nama: str
    ic: str                   # tulisan di keping utamanya
    uraian: str
    pin: dict = field(hash=False)      # nama pin -> Jalur. "GND" selalu ada.


def _papan(kunci, nama, ic, uraian, **pin):
    return Papan(kunci, nama, ic, uraian, {"GND": tetap(0, 0.0), **pin})


def _hitung():
    """Pencacah 4 bit dari clock 40 kHz."""
    dasar = 1 / 40e3
    return {f"Q{i}": Jalur(0, [dasar * (2 ** i) * (k + 1) - (1e-9 if k == 2 ** (4 - i) - 1 else 0)
                               for k in range(2 ** (4 - i))], dasar * 16) for i in range(4)}


def _dua(nama, jalur):
    return dict(zip(nama, jalur))


# Isi memori DS18B20 di 27,06 °C: suhu, dua batas alarm, ketelitian 12 bit, lalu pemeriksanya.
_DS18B20 = (0xB1, 0x01, 0x4B, 0x46, 0x7F, 0xFF, 0x0C, 0x10)

PAPAN = {p.kunci: p for p in (
    _papan("pwm", "Penggerak motor", "ATmega328", "PWM untuk motor, pulsa untuk servo, dan clock 2 "
                                                  "MHz.",
           MOTOR=pwm(1000, 0.25), SERVO=pwm(50, 0.075), CLK=pwm(2e6, 0.5)),
    _papan("hitung", "Pencacah biner", "74HC161", "Empat keluaran pencacah. Q0 paling cepat.",
           **_hitung()),
    _papan("uart", "Mikrokontroler", "ATmega328", "Mengirim teks lewat TX, 9600 baud, 8N1.",
           TX=uart(b"HALO\r\n", 9600, 0.05), RX=uart(b"OK\r\n", 9600, 0.05, mulai=0.02),
           VCC=tetap(1)),
    _papan("gps", "Modul GPS", "NEO-6M", "Mengirim teks NMEA. Baud rate-nya belum diketahui.",
           TX=uart(b"$GPGLL,A\r\n", 38400, 0.02, volt=3.3), VCC=tetap(1, 3.3)),
    _papan("i2c", "Jam dan sensor suhu", "DS1307", "Dua perangkat di satu jalur I²C, 100 kHz.",
           **_dua(("SCL", "SDA"), i2c([
               (0x68, "w", (0x00,), (1, 1), True), (0x68, "r", (0x45, 0x30, 0x12), (1, 1, 1, 0), False),
               (0x48, "r", (0x19, 0x80), (1, 1, 0), False)], 1e5, 0.01, volt=5.0)), VCC=tetap(1)),
    _papan("nack", "EEPROM yang tidak menjawab", "24C32", "Programnya memanggil alamat 0x50, "
                                                          "tetapi datanya "
           "tidak pernah tersimpan.",
           **_dua(("SCL", "SDA"), i2c([(0x50, "w", (0x00, 0x10, 0x41), (0, 0, 0, 0), False)], 1e5,
                                      0.005)),
           VCC=tetap(1, 3.3)),
    _papan("onewire", "Sensor suhu 1-Wire", "DS18B20", "Perintah dan jawabannya lewat satu kabel, DQ.",
           DQ=onewire((0xCC, 0xBE, *_DS18B20, crc_dallas(_DS18B20)), 0.02)),
    _papan("spi", "Flash SPI", "W25Q32", "Mikrokontroler meminta identitas flash. SPI mode 0, 1 MHz.",
           **_dua(("CS", "CLK", "MOSI", "MISO"), spi((0x9F, 0, 0, 0), (0, 0xEF, 0x40, 0x16), 1e6,
                                                     0.002))),
    _papan("suhu", "Modul suhu PT100", "MAX31865", "Mikrokontroler membaca register 01 lewat SPI. "
           "Modenya belum diketahui.",
           **_dua(("CS", "CLK", "MOSI", "MISO"), spi((0x01, 0, 0), (0, 0x40, 0x52), 5e5, 0.002,
                                                     mode=1))),
    _papan("lemah", "Modul WiFi 1,8 V", "ESP-1V8", "Jalur TX-nya hanya 1,8 V.",
           TX=uart(b"READY\r\n", 115200, 0.01, volt=1.8), VCC=tetap(1, 1.8)),
    _papan("rs232", "Papan RS-232", "MAX232", "TTL sebelum MAX232, dan jalur ke konektor DB9.",
           TTL=uart(b"STATUS\r\n", 19200, 0.02), DB9=uart(b"STATUS\r\n", 19200, 0.02, volt=12.0),
           VCC=tetap(1)),
    _papan("tombol", "Tombol tekan", "ATmega328", "Sekali tekan, tetapi programnya menghitung "
                                                  "beberapa kali.",
           KEY=pantul(), VCC=tetap(1)),
)}
