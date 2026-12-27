"""Sumber sinyal yang bisa diukur osiloskop.

Setiap sinyal adalah fungsi waktu yang pasti, dalam detik dan volt. Batas
frekuensi alat dan probe dinyatakan sebagai waktu naik (tr): makin besar tr,
makin landai tepi sinyal yang terlihat.
"""

import math
from dataclasses import dataclass

DUA_PI = 2 * math.pi


@dataclass
class Gelombang:
    """Satu keluaran pembangkit fungsi."""
    bentuk: str = "sinus"   # "sinus", "kotak", "segitiga", atau "gergaji"
    frek: float = 1000.0
    vpp: float = 2.0
    offset: float = 0.0
    fase: float = 0.0       # derajat
    duty: float = 0.5       # hanya untuk kotak

    def _x(self, t):
        return (t * self.frek + self.fase / 360) % 1.0

    def nilai(self, t, tr=0.0):
        x, a = self._x(t), self.vpp / 2
        if self.bentuk == "sinus":
            susut = 1 / math.sqrt(1 + (self.frek * tr / 0.35) ** 2)
            return self.offset + a * susut * math.sin(DUA_PI * x)
        if self.bentuk == "kotak":
            lebar = min(tr * self.frek, 0.9 * min(self.duty, 1 - self.duty))
            if x < lebar:
                y = -1 + 2 * _halus(x / lebar)
            elif x < self.duty:
                y = 1.0
            elif x < self.duty + lebar:
                y = 1 - 2 * _halus((x - self.duty) / lebar)
            else:
                y = -1.0
            return self.offset + a * y
        if self.bentuk == "segitiga":
            return self.offset + a * (1 - 4 * abs((x + 0.25) % 1.0 - 0.5))
        return self.offset + a * (2 * x - 1)

    def rata(self):
        if self.bentuk == "kotak":
            return self.offset + self.vpp * (self.duty - 0.5)
        return self.offset

    def lambat(self, t, tau):
        """Sinyal ini setelah melewati penyaring RC dengan tetapan waktu tau."""
        a = self.vpp / 2
        if self.bentuk == "sinus":
            wt = DUA_PI * self.frek * tau
            return self.offset + a / math.hypot(1, wt) * math.sin(
                DUA_PI * self._x(t) - math.atan(wt))
        if self.bentuk == "kotak":
            x, periode = self._x(t), 1 / self.frek
            e1 = math.exp(-self.duty * periode / tau)
            e2 = math.exp(-(1 - self.duty) * periode / tau)
            tinggi, rendah = a, -a
            awal = (rendah * (1 - e2) + tinggi * e2 * (1 - e1)) / (1 - e1 * e2)
            if x < self.duty:
                return self.offset + tinggi - (tinggi - awal) * math.exp(-x * periode / tau)
            puncak = tinggi - (tinggi - awal) * e1
            return self.offset + rendah + (puncak - rendah) * math.exp(
                -(x - self.duty) * periode / tau)
        return self.nilai(t)


def _halus(x):
    return x * x * (3 - 2 * x)


class Sumber:
    """Benda di meja dengan dua titik ukur, nomor 0 dan 1."""
    nama = ""
    keterangan = ""
    titik = ("OUT 1", "OUT 2")
    rendah = tinggi = 1000.0
    derau = (0.0, 0.0)        # simpangan baku derau tiap titik, volt
    hambatan = (0.0, 0.0)     # hambatan sumber tiap titik, ohm; besar = mudah terbebani

    def volt(self, k, t, tr=0.0):
        raise NotImplementedError

    def rata(self, k):
        return 0.0

    def lambat(self, k, t, tau):
        return self.volt(k, t)

    def frekuensi(self, k):
        """Frekuensi dasar dalam hertz, atau None jika bukan sinyal berulang."""
        return None

    def rentang(self, k, t0, t1, tr=0.0):
        """(terkecil, terbesar) di antara dua waktu, dipakai Peak-Detect."""
        v = [self.volt(k, t0 + (t1 - t0) * i / 7, tr) for i in range(8)]
        return min(v), max(v)

    def pita(self, k):
        """(frekuensi terendah, tertinggi) di sebuah titik, penentu ketelitian pencarian."""
        return self.rendah, self.tinggi

    def jendela(self, k, lalu, kini):
        """(awal, panjang) waktu untuk mencari trigger, atau None jika tidak ada."""
        return kini, 2.2 / self.pita(k)[0]


class Pembangkit(Sumber):
    """Pembangkit fungsi dua kanal yang bisa diatur."""
    nama = "Pembangkit fungsi"
    keterangan = "Dua keluaran yang bentuk, frekuensi, dan tegangannya bisa diatur."

    def __init__(self, satu=None, dua=None):
        self.g = [satu or Gelombang(), dua or Gelombang("kotak", 1000, 3)]

    def pita(self, k):
        return self.g[k].frek, self.g[k].frek

    def volt(self, k, t, tr=0.0):
        return self.g[k].nilai(t, tr)

    def rata(self, k):
        return self.g[k].rata()

    def lambat(self, k, t, tau):
        return self.g[k].lambat(t, tau)

    def frekuensi(self, k):
        return self.g[k].frek


class Kompensasi(Pembangkit):
    """Terminal sinyal uji di panel depan: gelombang kotak 2 Vpp."""
    nama = "Sinyal uji"
    keterangan = "Gelombang kotak 2 Vpp dari osiloskop itu sendiri."

    def __init__(self):
        g = Gelombang("kotak", 1000, 2, 1)
        super().__init__(g, g)

    def atur(self, frek=None, duty=None):
        g = self.g[0]
        g.frek = frek or g.frek
        g.duty = duty or g.duty


class Adaptor(Sumber):
    nama = "Adaptor 12 V"
    keterangan = ("OUT 1 keluaran DC dengan riak 100 Hz. OUT 2 tegangan AC dari trafo, "
                  "sebelum disearahkan.")
    titik = ("DC", "AC trafo")
    rendah, tinggi = 50.0, 500.0
    derau = (0.006, 0.0)
    riak = 0.6

    def volt(self, k, t, tr=0.0):
        if k == 1:
            return 12.7 * math.sin(DUA_PI * 50 * t)
        x = (t * 100) % 1.0
        y = (0.5 - 0.5 * math.cos(math.pi * x / 0.22)) if x < 0.22 else 1 - (x - 0.22) / 0.78
        return 12 + self.riak * (y - 0.5)

    def rata(self, k):
        return 0.0 if k else 12.0

    def frekuensi(self, k):
        return 50.0 if k else 100.0


class Pwm(Sumber):
    nama = "PWM mikrokontroler"
    keterangan = "OUT 1 sinyal PWM 5 V. OUT 2 hasilnya setelah penyaring RC."
    titik = ("PWM", "Setelah RC")
    rendah = tinggi = 1000.0
    tau = 1.5e-3

    def __init__(self, duty=0.3):
        self.g = Gelombang("kotak", 1000, 5, 2.5, duty=duty)

    def volt(self, k, t, tr=0.0):
        return self.g.lambat(t, self.tau) if k else self.g.nilai(t, max(tr, 5e-8))

    def rata(self, k):
        return self.g.rata()

    def lambat(self, k, t, tau):
        return self.g.lambat(t, self.tau if k else tau)

    def frekuensi(self, k):
        return self.g.frek


class PenyaringRc(Sumber):
    nama = "Penyaring RC"
    keterangan = "OUT 1 masukan sinus. OUT 2 keluarannya: lebih kecil dan terlambat."
    titik = ("Masukan", "Keluaran")

    def __init__(self, frek=1000.0, fc=1000.0, vpp=4.0):
        self.frek, self.fc = frek, fc
        self.g = Gelombang("sinus", frek, vpp)
        self.rendah = self.tinggi = frek

    @property
    def beda_fase(self):
        """Keterlambatan keluaran dalam derajat."""
        return math.degrees(math.atan(self.frek / self.fc))

    def volt(self, k, t, tr=0.0):
        return self.g.lambat(t, 1 / (DUA_PI * self.fc)) if k else self.g.nilai(t, tr)

    def frekuensi(self, k):
        return self.frek


class Berderau(Sumber):
    nama = "Sensor berderau"
    keterangan = "Sinyal kecil 60 mVpp, 2 kHz, yang tertutup derau."
    rendah = tinggi = 2000.0
    derau = (0.014, 0.014)

    def volt(self, k, t, tr=0.0):
        return 0.03 * math.sin(DUA_PI * 2000 * t)

    def frekuensi(self, k):
        return 2000.0


class PulsaTunggal(Sumber):
    nama = "Tombol, satu pulsa"
    keterangan = "Hanya mengirim satu pulsa 3,3 V setiap kali tombolnya ditekan."
    rendah, tinggi = 500.0, 50000.0
    LEBAR = 200e-6

    def __init__(self):
        self.saat = None  # waktu tombol terakhir ditekan

    def tekan(self, t):
        self.saat = t

    def volt(self, k, t, tr=0.0):
        if self.saat is None or not 0 <= t - self.saat < 0.002:
            return 0.0
        x = t - self.saat
        naik = 1 - math.exp(-x / 6e-6)
        if x < self.LEBAR:
            return 3.3 * naik
        return 3.3 * math.exp(-(x - self.LEBAR) / 12e-6)

    def jendela(self, k, lalu, kini):
        if self.saat is None or not lalu < self.saat <= kini:
            return None
        return self.saat - 1e-4, 6e-4


class Campuran(Sumber):
    nama = "Nada campuran"
    keterangan = "Tiga sinus sekaligus. Bentuknya rumit, tetapi FFT memisahkannya."
    NADA = ((1000, 1.0), (3000, 0.4), (5000, 0.2))  # hertz, volt puncak
    rendah, tinggi = 1000.0, 5000.0

    def volt(self, k, t, tr=0.0):
        return sum(a * math.sin(DUA_PI * f * t) for f, a in self.NADA)

    def frekuensi(self, k):
        return 1000.0


class Glitch(Sumber):
    nama = "Jam digital dengan gangguan"
    keterangan = "Gelombang kotak 5 V, 1 kHz, dengan paku sangat sempit yang mudah terlewat."
    rendah = tinggi = 1000.0
    LEBAR = 120e-9

    def __init__(self):
        self.g = Gelombang("kotak", 1000, 5, 2.5)

    def _paku(self, t0, t1):
        """Apakah ada paku di antara dua waktu? Muncul di 70% setiap periode ketiga."""
        n = math.floor(t0 * 1000 / 3)
        return any(t0 <= (3 * m + 0.7) / 1000 <= t1 or
                   t0 <= (3 * m + 0.7) / 1000 + self.LEBAR <= t1 for m in range(n, n + 1 + int(
                       (t1 - t0) * 1000 / 3) + 1))

    def volt(self, k, t, tr=0.0):
        x = (t * 1000 / 3) % 1.0
        if 0 <= x - 0.7 / 3 < self.LEBAR * 1000 / 3:
            return 4.0
        return self.g.nilai(t, max(tr, 3e-8))

    def rentang(self, k, t0, t1, tr=0.0):
        a, b = super().rentang(k, t0, t1, tr)
        return (min(a, 0.0), max(b, 4.0)) if self._paku(t0, t1) else (a, b)

    def rata(self, k):
        return 2.5

    def frekuensi(self, k):
        return 1000.0


class DataSerial(Sumber):
    nama = "Data serial 9600"
    keterangan = "Huruf U dan K lewat UART 9600 baud, 3,3 V. Satu bit = 104 µs."
    rendah, tinggi = 100.0, 9600.0
    BAUD = 9600

    def __init__(self):
        bit = []
        for huruf in b"UK":
            bit += [0] + [huruf >> i & 1 for i in range(8)] + [1]
        self.bit = bit + [1] * 40

    def volt(self, k, t, tr=0.0):
        return 3.3 * self.bit[int(t * self.BAUD) % len(self.bit)]

    def rata(self, k):
        return 3.3 * sum(self.bit) / len(self.bit)

    def jendela(self, k, lalu, kini):
        return kini, 1.1 * len(self.bit) / self.BAUD


class Mengambang(Sumber):
    """Probe yang tidak menyentuh apa pun menangkap dengung listrik 50 Hz."""
    nama = "Tidak terhubung"
    rendah = tinggi = 50.0
    derau = (0.004, 0.004)

    def volt(self, k, t, tr=0.0):
        return 0.02 * math.sin(DUA_PI * 50 * t)

    def frekuensi(self, k):
        return 50.0


class HambatanBesar(Sumber):
    """Rangkaian lemah: arus ke probe saja sudah menurunkan tegangannya."""
    nama = "Rangkaian hambatan besar"
    keterangan = "OUT 1 gelombang kotak 4 Vpp lewat hambatan 470 kΩ. OUT 2 sinyal aslinya."
    titik = ("Lewat 470 kΩ", "Asli")
    hambatan = (470e3, 0.0)

    def __init__(self):
        self.g = Gelombang("kotak", 1000, 4, 2)

    def volt(self, k, t, tr=0.0):
        return self.g.nilai(t, max(tr, 5e-8))

    def lambat(self, k, t, tau):
        return self.g.lambat(t, tau)

    def rata(self, k):
        return self.g.rata()

    def frekuensi(self, k):
        return self.g.frek


class SinyalTv(Sumber):
    """Video komposit PAL: 15625 baris per detik, delapan batang abu-abu."""
    nama = "Sinyal TV (PAL)"
    keterangan = "Video komposit 1 Vpp. Trigger Edge sulit diam, trigger Video bisa."
    titik = ("Video", "Video")
    rendah = tinggi = 15625.0
    standar = "PAL"
    BARIS, BARIS_MEDAN = 64e-6, 312

    def volt(self, k, t, tr=0.0):
        nomor, x = divmod(t, self.BARIS)
        x *= 1e6
        if nomor % self.BARIS_MEDAN < 3:            # sinkron tegak: tiga baris pertama
            return 0.0 if x < 59 else 0.3
        if x < 4.7:
            return 0.0                              # sinkron baris
        if x < 12 or x > 62.5:
            return 0.3
        batang = 7 - int((x - 12) / 50.5 * 8)
        return 0.3 + 0.7 * batang / 7 * (1 if nomor % 2 else 0.8)

    def rata(self, k):
        return 0.55

    def frekuensi(self, k):
        return 15625.0

    def awal_baris(self, kini, medan, baris):
        """Waktu mulainya sebuah baris berikutnya. medan 0 = medan mana saja."""
        panjang = self.BARIS * self.BARIS_MEDAN
        n = math.ceil(kini / panjang)
        if medan and n % 2 != medan - 1:
            n += 1
        return n * panjang + (baris - 1) * self.BARIS


SUMBER = (Pembangkit, Adaptor, Pwm, PenyaringRc, Berderau, PulsaTunggal, Campuran, Glitch,
          DataSerial, HambatanBesar, SinyalTv)
