"""Meja gabungan: apa yang ditunjukkan multimeter saat osiloskop melihat gelombangnya."""

import math
import random
from dataclasses import dataclass

import satuan
from osilo import VOLT_DIV, WAKTU_DIV
from sinyal import Gelombang, Pembangkit

JENIS = ("pwm", "sinus", "offset", "riak")


def multimeter(sumber, k, mode):
    """Bacaan multimeter analog. DCV: rata-rata. ACV: ayunan rata-rata x 1,11.

    Pengali 1,11 membuat ACV tepat hanya untuk sinus, seperti alat aslinya.
    """
    if mode == "DCV":
        return sumber.rata(k)
    f = sumber.frekuensi(k)
    if not f:
        return 0.0
    n, rata = 400, sumber.rata(k)
    return 1.11 * sum(abs(sumber.volt(k, (i + 0.5) / n / f) - rata) for i in range(n)) / n


@dataclass(frozen=True)
class SoalMeter:
    jenis: str
    i_volt: int
    i_waktu: int
    tinggi: float      # kotak
    lebar: float       # kotak per periode
    duty: float = 0.5
    dasar: float = 0.0  # letak garis tengah sinyal terhadap 0 V, dalam kotak

    @property
    def volt(self):
        return VOLT_DIV[self.i_volt] * 10

    @property
    def mode(self):
        return "ACV" if self.jenis == "sinus" else "DCV"

    @property
    def jawaban(self):
        if self.jenis == "pwm":
            return self.tinggi * self.volt * self.duty
        if self.jenis == "sinus":
            return self.tinggi * self.volt / 2 / math.sqrt(2)
        return self.dasar * self.volt

    @property
    def tanya(self):
        return (f"Multimeter di {self.mode} mengukur titik yang sama. Berapa volt yang "
                "ditunjukkannya?")

    def sumber(self):
        f, v = 1 / (self.lebar * WAKTU_DIV[self.i_waktu]), self.volt
        if self.jenis == "pwm":
            g = Gelombang("kotak", f, self.tinggi * v, self.tinggi * v / 2, duty=self.duty)
        else:
            bentuk = {"sinus": "sinus", "offset": "segitiga", "riak": "gergaji"}[self.jenis]
            g = Gelombang(bentuk, f, self.tinggi * v, self.dasar * v)
        return Pembangkit(g, g)

    def pasang(self, o):
        o.awal()
        o.sembunyi = True
        o.i_waktu = self.i_waktu
        s = self.sumber()
        for i, k in enumerate(o.kanal):
            k.sambung, k.redam, k.probe, k.komp = (s, i), 10, 10, 0.0
            k.i_volt, k.nyala = self.i_volt, i == 0
        o.kanal[0].posisi = 0.0 if self.jenis == "sinus" else -3.0
        o.level = s.rata(0) + (0.0 if self.jenis != "pwm" else (0.5 - self.duty)
                               * self.tinggi * self.volt)
        return s

    def jelaskan(self):
        def v(x):
            return satuan.tulis(x, "V")

        if self.jenis == "pwm":
            return (f"DCV menunjukkan rata-ratanya.\n1. Tinggi pulsa: {v(self.tinggi * self.volt)}."
                    f"\n2. Duty cycle: {self.duty * 100:g}%.\n3. {v(self.tinggi * self.volt)} × "
                    f"{self.duty:g} = {v(self.jawaban)}".replace(".", ".").replace("0.", "0,"))
        if self.jenis == "sinus":
            return (f"ACV menunjukkan nilai efektif (rms).\n1. Vpp di layar: "
                    f"{v(self.tinggi * self.volt)}.\n2. Untuk sinus: rms = Vpp ÷ 2,83.\n"
                    f"3. {v(self.tinggi * self.volt)} ÷ 2,83 = {v(self.jawaban)}")
        teks = f"DCV menunjukkan rata-ratanya, yaitu garis tengah gelombang = {v(self.jawaban)}"
        if self.jenis == "riak":
            teks = ("Multimeter hanya menunjukkan rata-ratanya. Riaknya sama sekali tidak terlihat "
                    f"di sana.\n\nGaris tengahnya = {v(self.jawaban)}")
        return teks


def buat(acak=random, jenis=None):
    jenis = jenis or acak.choice(JENIS)
    i_volt, i_waktu = acak.randint(5, 8), acak.randint(WAKTU_DIV.index(1e-5),
                                                       WAKTU_DIV.index(1e-3))
    if jenis == "pwm":
        return SoalMeter(jenis, i_volt, i_waktu, float(acak.randint(3, 6)), 5.0,
                         acak.choice((0.2, 0.4, 0.6, 0.8)))
    if jenis == "sinus":
        return SoalMeter(jenis, i_volt, i_waktu, float(acak.randint(3, 7)), 4.0)
    if jenis == "offset":
        return SoalMeter(jenis, i_volt, i_waktu, float(acak.choice((2, 4))), 4.0,
                         dasar=float(acak.randint(2, 4)))
    return SoalMeter(jenis, i_volt, i_waktu, 0.8, 2.5, dasar=float(acak.randint(3, 6)))


def periksa(s, x):
    """(status, pesan)"""
    if abs(x - s.jawaban) <= max(0.07 * s.jawaban, 0.1 * s.volt):
        return "tepat", "Tepat!"
    if s.jenis == "sinus" and abs(x - s.tinggi * s.volt) <= 0.05 * x:
        return "salah", "Itu Vpp. Multimeter menunjukkan nilai efektifnya, yang lebih kecil."
    if s.jenis == "sinus" and abs(x - s.tinggi * s.volt / 2) <= 0.05 * x:
        return "salah", "Itu puncaknya (Vp). Bagi lagi dengan 1,41."
    if s.jenis == "pwm" and abs(x - s.tinggi * s.volt) <= 0.05 * x:
        return "salah", "Itu tinggi pulsanya. DCV menunjukkan rata-ratanya."
    return "salah", "Belum tepat. Lihat penjelasannya di bawah."
