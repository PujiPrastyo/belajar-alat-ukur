"""Kasus perbaikan: mencari kerusakan dari bentuk gelombang di beberapa titik."""

import math
from dataclasses import dataclass
from typing import Callable

from sinyal import DUA_PI, DataSerial, Gelombang, Sumber


@dataclass
class Titik:
    """Sinyal di satu titik ukur."""
    nama: str
    fungsi: Callable          # (t, tr) -> volt
    frek: float = None        # None jika tegangannya rata atau tidak berulang
    rata: float = 0.0
    derau: float = 0.0
    pita: tuple = (1000.0, 1000.0)


def _rata(nama, volt, derau=0.004):
    return Titik(nama, lambda t, tr: volt, None, volt, derau, (50.0, 1000.0))


def _bebas(nama, fungsi, frek, derau=0.004, pita=None):
    """Titik dengan bentuk sendiri. Rata-ratanya dihitung dari satu periode."""
    rata = sum(fungsi((i + 0.5) / 500 / frek, 0.0) for i in range(500)) / 500
    return Titik(nama, fungsi, frek, rata, derau, pita or (frek, frek))


def _gelombang(nama, g):
    return Titik(nama, lambda t, tr: g.nilai(t, max(tr, 5e-8)), g.frek, g.rata(),
                 pita=(g.frek, g.frek))


class SumberKasus(Sumber):
    tanpa_layar = True        # frekuensinya bagian dari yang harus dicari

    def __init__(self, nama, keterangan, isi):
        self.nama, self.keterangan, self.isi = nama, keterangan, isi
        self.titik = tuple(x.nama for x in isi)
        self.derau = tuple(x.derau for x in isi)
        self.hambatan = (0.0,) * len(isi)

    def volt(self, k, t, tr=0.0):
        return self.isi[k].fungsi(t, tr)

    def rata(self, k):
        return self.isi[k].rata

    def frekuensi(self, k):
        return self.isi[k].frek

    def pita(self, k):
        return self.isi[k].pita


# --- Rangkaian-rangkaiannya ----------------------------------------------

def _adaptor(rusak):
    ac = Gelombang("sinus", 50, 0.001 if rusak == "trafo" else 25.4)

    def dc(t, tr):
        if rusak == "trafo":
            return 0.0
        if rusak == "kapasitor":                   # hampir tidak diratakan lagi
            return max(12 * abs(math.sin(DUA_PI * 50 * t)) - 0.7, 4.8)
        f, riak = (50, 2.0) if rusak == "dioda" else (100, 0.3)
        x = (t * f) % 1.0
        y = x / 0.15 if x < 0.15 else 1 - (x - 0.15) / 0.85
        return 11.3 - riak * (1 - y)

    frek = {"trafo": None, "dioda": 50.0}.get(rusak, 100.0)
    rata = {"trafo": 0.0, "kapasitor": 8.1, "dioda": 10.3}.get(rusak, 11.15)
    masuk = _gelombang("AC trafo", ac)
    if rusak == "trafo":
        masuk = _rata("AC trafo", 0.0)
    return [masuk, Titik("DC keluar", dc, frek, rata, 0.01, (50.0, 400.0))]


def _kipas(rusak):
    pwm = Gelombang("kotak", 1000, 3.3, 1.65, duty=0.4)
    gerbang = Gelombang("kotak", 1000, 12, 6, duty=0.4)
    motor = Gelombang("kotak", 1000, -12, 6, duty=0.4)
    motor_rata = 12 * 0.6
    hasil = [_gelombang("PWM", pwm), _gelombang("Gerbang", gerbang),
             Titik("Motor", lambda t, tr: motor.nilai(t, max(tr, 5e-8)), 1000.0, motor_rata)]
    if rusak == "mikro":
        hasil[0] = _rata("PWM", 0.0)
    if rusak in ("mikro", "driver"):
        hasil[1] = _rata("Gerbang", 0.0)
    if rusak in ("mikro", "driver", "putus"):
        hasil[2] = _rata("Motor", 12.0)
    if rusak == "korslet":
        hasil[2] = _rata("Motor", 0.05)
    return hasil


def _serial(rusak):
    data = DataSerial()
    lama_bit = 1 / data.BAUD

    def lambat(t, tau):
        """Data yang tepinya melandai karena kabel terlalu panjang (penyaring RC)."""
        n = math.floor(t / lama_bit) - 9
        y = data.volt(0, (n + 0.5) * lama_bit)
        for i in range(n, n + 10):
            sisa = min(lama_bit, t - i * lama_bit)
            x = data.volt(0, (i + 0.5) * lama_bit)
            y = x + (y - x) * math.exp(-sisa / tau)
        return y

    def gangguan(t):
        return 0.6 * math.sin(DUA_PI * 47000 * t) * (0.6 + 0.4 * math.sin(DUA_PI * 900 * t))

    pita = (100.0, 9600.0)
    tx = Titik("TX", lambda t, tr: data.volt(0, t), None, data.rata(0), pita=pita)
    rx = Titik("RX", lambda t, tr: data.volt(0, t), None, data.rata(0), pita=pita)
    catu = _rata("Catu 3,3 V", 3.3)
    if rusak == "tx":
        tx, rx = _rata("TX", 3.3), _rata("RX", 3.3)
    elif rusak == "kabel":
        rx = _rata("RX", 3.3)
    elif rusak == "lambat":
        rx = Titik("RX", lambda t, tr: lambat(t, 9e-5), None, data.rata(0), pita=pita)
    elif rusak == "catu":
        rx = Titik("RX", lambda t, tr: data.volt(0, t) + gangguan(t), None, data.rata(0),
                   pita=(100.0, 47000.0))
        catu = Titik("Catu 3,3 V", lambda t, tr: 3.3 + gangguan(t), 47000.0, 3.3,
                     pita=(47000.0, 47000.0))
    return [tx, rx, catu]


def _audio(rusak):
    masuk = Gelombang("sinus", 1000, 0.4)

    def keluar(t, tr):
        v = 4 * math.sin(DUA_PI * 1000 * t)
        if rusak == "mati":
            return 0.0
        if rusak == "terpotong":
            return max(-1.8, min(1.8, v))
        if rusak == "offset":
            return v + 5
        if rusak == "dengung":
            return 0.6 * v + 2 * math.sin(DUA_PI * 100 * t)
        return v

    return [_gelombang("Masukan", masuk),
            _rata("Keluaran", 0.0) if rusak == "mati" else
            Titik("Keluaran", keluar, 100.0 if rusak == "dengung" else 1000.0,
                  5.0 if rusak == "offset" else 0.0, 0.01,
                  (100.0, 1000.0) if rusak == "dengung" else (1000.0, 1000.0))]


def _switching(rusak):
    """Penurun tegangan 12 V ke 5 V: masukan, titik sakelar, dan keluaran."""
    f = 100e3
    sakelar = Gelombang("kotak", f, 12, 6, duty=0.43)
    riak = Gelombang("segitiga", f, 1.4 if rusak == "kapasitor" else 0.05, 5.0)
    masuk = _rata("Masukan", 0.0 if rusak == "sekering" else 12.0, 0.01)
    if rusak in ("sekering", "kontroler"):
        return [masuk, _rata("Sakelar", 0.0), _rata("Keluaran", 0.0)]
    if rusak == "kumparan":
        return [masuk, _gelombang("Sakelar", sakelar), _rata("Keluaran", 0.0)]
    return [masuk, _gelombang("Sakelar", sakelar), _gelombang("Keluaran", riak)]


def _osilator(rusak):
    """Osilator kristal 8 MHz di mikrokontroler."""
    besar = 0.25 if rusak == "kapasitor" else 1.0
    satu = Gelombang("sinus", 8e6, 1.2 * besar, 1.6)
    dua = Gelombang("sinus", 8e6, 2.4 * besar, 1.6, 180)
    if rusak == "regulator":
        return [_rata("Catu 3,3 V", 0.0), _rata("XTAL1", 0.0), _rata("XTAL2", 0.0)]
    catu = _rata("Catu 3,3 V", 3.3)
    if rusak == "kristal":
        return [catu, _rata("XTAL1", 1.6), _rata("XTAL2", 1.6)]
    return [catu, _gelombang("XTAL1", satu), _gelombang("XTAL2", dua)]


# Kontak yang memantul: (awal, akhir) saat kontaknya sempat terbuka lagi, dalam detik.
_PANTUL = ((0.0004, 0.0007), (0.0011, 0.0013), (0.0018, 0.0021))


def _putaran(rusak):
    """Sakelar magnet penghitung putaran: 40 kali per detik, menyambung 8 ms."""
    f = 40.0

    def kontak(t, tr):
        x = (t % (1 / f))
        if x > 0.008 or any(a <= x < b for a, b in _PANTUL):
            return 5.0
        return 0.05

    def bersih(t, tr):
        return 5.0 if (t % (1 / f)) < 0.003 or (t % (1 / f)) > 0.011 else 0.05

    def dengung(t, tr):
        return 0.5 + 0.45 * math.sin(DUA_PI * 50 * t)

    halus = (f, 2000.0)
    if rusak == "tahanan":
        return [_bebas("Sakelar", dengung, 50.0), _rata("Ke penghitung", 0.05)]
    if rusak == "sakelar":
        return [_rata("Sakelar", 5.0), _rata("Ke penghitung", 5.0)]
    return [_bebas("Sakelar", kontak, f, pita=halus),
            _bebas("Ke penghitung", kontak if rusak == "kapasitor" else bersih, f, pita=halus)]


def _getaran(rusak):
    """Sensor getaran 100 Hz dan penguatnya, 20 kali."""
    def sensor(t, tr):
        v = 0.5 + 0.05 * math.sin(DUA_PI * 100 * t)
        return v + 0.12 * math.sin(DUA_PI * 50 * t) if rusak == "kabel" else v

    def keluar(t, tr):
        return min(max(2.5 + 20 * (sensor(t, tr) - 0.5), 0.05), 4.95)

    dasar = 50.0 if rusak == "kabel" else 100.0
    if rusak == "sensor":
        return [_rata("Sensor", 0.5), _rata("Setelah penguat", 2.5)]
    return [_bebas("Sensor", sensor, dasar, 0.001, (dasar, 100.0)),
            _rata("Setelah penguat", 4.95) if rusak == "penguat" else
            _bebas("Setelah penguat", keluar, dasar, 0.004, (dasar, 100.0))]


def _lampu(rusak):
    """Lampu LED 12 V yang diredupkan dengan PWM 1 kHz."""
    f = 40.0 if rusak == "program" else 1000.0
    pwm = Gelombang("kotak", f, 5, 2.5, duty=0.5)

    def catu(t, tr):
        if rusak != "kapasitor":
            return 12.0
        return max(12 * abs(math.sin(DUA_PI * 50 * t)), 5.0)

    def lampu(t, tr):
        if rusak == "gerbang":                     # MOSFET membuka dan menutup perlahan
            return catu(t, tr) * min(max(pwm.lambat(t, 1.6e-4) / 5, 0.0), 1.0)
        return catu(t, tr) * (pwm.nilai(t, max(tr, 5e-8)) / 5)

    if rusak == "kapasitor":
        return [_bebas("Catu 12 V", catu, 100.0), _gelombang("PWM", pwm),
                _bebas("Lampu", lampu, 100.0, pita=(100.0, 1000.0))]
    return [_rata("Catu 12 V", 12.0), _gelombang("PWM", pwm), _bebas("Lampu", lampu, f)]


_SDA = (0, 1, 0, 1, 1, 0, 0, 0, 1, 0, 0, 1)        # isi SDA yang diulang terus


def _bus(rusak):
    """Bus I2C 100 kHz: turun ditarik chip, naik ditarik resistor pull-up."""
    lama, jumlah = 1e-5, len(_SDA)
    tau = 4e-6 if rusak == "besar" else 2e-7

    def garis(tinggi):
        """tinggi: (t) -> (True jika dilepas, lamanya sejak dilepas)"""
        def volt(t, tr):
            lepas, sejak = tinggi(t)
            return 3.3 * (1 - math.exp(-sejak / tau)) + 0.05 if lepas else 0.05
        return volt

    def scl(t):
        x = (t / lama) % 1.0
        return x >= 0.5, (x - 0.5) * lama

    def sda(t):
        n = math.floor(t / lama)
        if not _SDA[n % jumlah]:
            return False, 0.0
        awal = n
        while _SDA[(awal - 1) % jumlah]:
            awal -= 1
        return True, t - awal * lama

    f = 1 / lama
    if rusak == "putus":
        return [_rata("SDA", 0.05), _rata("SCL", 0.05)]
    data = _bebas("SDA", garis(sda), f / jumlah, pita=(f / jumlah, 2 * f))
    return [_rata("SDA", 0.05) if rusak == "macet" else data,
            _bebas("SCL", garis(scl), f, pita=(f, 2 * f))]


@dataclass(frozen=True)
class Kasus:
    kunci: str
    judul: str
    cerita: str
    isi: Callable        # (kerusakan) -> daftar Titik
    tindakan: dict       # kerusakan -> perbaikannya
    bukti: dict          # kerusakan -> yang terlihat di layar

    def sumber(self, rusak=None):
        return SumberKasus(self.judul, self.cerita, self.isi(rusak))


DAFTAR = [
    Kasus("adaptor", "Adaptor radio",
          "“Radio saya kadang berdengung, kadang mati.” Adaptornya seharusnya 11 V DC dengan riak "
          "0,3 V, 100 Hz.", _adaptor,
          {"kapasitor": "Ganti kapasitor perata", "dioda": "Ganti dioda penyearah",
           "trafo": "Ganti trafo"},
          {"kapasitor": "Keluarannya turun-naik beberapa volt pada 100 Hz. Kapasitornya sudah "
                        "tidak menyimpan muatan.",
           "dioda": "Riaknya 50 Hz, bukan 100 Hz. Artinya hanya setengah gelombang yang "
                    "disearahkan, jadi ada dioda yang putus.",
           "trafo": "Di titik AC trafo pun tidak ada tegangan."}),
    Kasus("kipas", "Kipas yang tidak bisa diatur",
          "“Kecepatan kipasnya tidak berubah lagi.” PWM dari mikrokontroler menggerakkan gerbang "
          "MOSFET, lalu MOSFET menyalakan motor 12 V.", _kipas,
          {"mikro": "Periksa program dan mikrokontroler", "driver": "Ganti driver gerbang",
           "putus": "Ganti MOSFET yang putus", "korslet": "Ganti MOSFET yang korslet"},
          {"mikro": "Di titik PWM saja sudah tidak ada sinyal.",
           "driver": "PWM ada, tetapi gerbangnya tetap 0 V.",
           "putus": "Gerbang bergerak 0–12 V, tetapi titik Motor tetap 12 V: MOSFET tidak pernah "
                    "menyambung.",
           "korslet": "Gerbang bergerak, tetapi titik Motor tetap 0 V: MOSFET menyambung terus."}),
    Kasus("serial", "Data serial yang kacau",
          "“Pesan dari sensor sering salah atau tidak sampai.” TX adalah pengirim, RX ujung kabel "
          "di penerima. Datanya 9600 baud, 3,3 V.", _serial,
          {"tx": "Periksa pengirimnya", "kabel": "Ganti kabel data",
           "lambat": "Pendekkan kabel atau perkuat sinyalnya",
           "catu": "Pasang kapasitor penyaring di catu daya"},
          {"tx": "TX diam di 3,3 V: pengirim tidak mengirim apa pun.",
           "kabel": "TX mengirim data, tetapi RX diam.",
           "lambat": "Di RX tepinya melengkung, sehingga bit yang pendek tidak sempat sampai.",
           "catu": "Di titik catu ada gangguan sekitar 47 kHz, dan gangguan itu ikut di RX."}),
    Kasus("audio", "Penguat suara yang cacat",
          "“Suaranya tidak enak.” Masukannya nada uji 1 kHz, 0,4 Vpp. Keluarannya seharusnya sinus "
          "8 Vpp di sekitar 0 V.", _audio,
          {"terpotong": "Periksa catu daya penguat", "offset": "Ganti kapasitor kopling keluaran",
           "mati": "Ganti IC penguat", "dengung": "Perbaiki ground dan perata catu daya"},
          {"terpotong": "Puncak gelombangnya rata di ±1,8 V karena catu dayanya terlalu rendah.",
           "offset": "Sinusnya bergeser 5 V ke atas. Kapasitor kopling tidak lagi menahan DC.",
           "mati": "Masukan ada, keluaran 0 V.",
           "dengung": "Nada 1 kHz menunggangi gelombang 100 Hz, yaitu dengung dari catu daya."}),
    Kasus("switching", "Adaptor switching yang mati",
          "“Keluarannya tidak 5 V lagi.” Rangkaian ini menurunkan 12 V menjadi 5 V. Titik Sakelar "
          "seharusnya naik-turun 0–12 V pada 100 kHz.", _switching,
          {"sekering": "Ganti sekering masukan", "kontroler": "Ganti IC pengendalinya",
           "kumparan": "Sambung lagi kumparannya", "kapasitor": "Ganti kapasitor keluaran"},
          {"sekering": "Di Masukan saja sudah 0 V, jadi listriknya tidak pernah masuk.",
           "kontroler": "Masukan 12 V ada, tetapi titik Sakelar diam.",
           "kumparan": "Sakelar bekerja, tetapi tidak ada yang sampai ke keluaran.",
           "kapasitor": "Keluarannya rata-rata 5 V, tetapi riaknya lebih dari 1 V pada 100 kHz."}),
    Kasus("osilator", "Mikrokontroler yang tidak jalan",
          "“Programnya sama sekali tidak bergerak.” Mikrokontroler ini membutuhkan kristal 8 MHz "
          "di antara XTAL1 dan XTAL2, sekitar 1,2 dan 2,4 Vpp.", _osilator,
          {"regulator": "Ganti regulator 3,3 V", "kristal": "Ganti kristalnya",
           "kapasitor": "Ganti kapasitor kristal dengan yang lebih kecil"},
          {"regulator": "Catu dayanya 0 V, jadi osilatornya tidak mungkin hidup.",
           "kristal": "Catu 3,3 V ada, tetapi kedua kaki kristal diam di 1,6 V.",
           "kapasitor": "Kristalnya bergetar 8 MHz, tetapi terlalu lemah: hanya seperempat dari "
                        "seharusnya."}),
    Kasus("putaran", "Penghitung putaran yang ngawur",
          "“Angkanya melompat atau tidak naik.” Sakelar magnet menutup sekali tiap putaran, 40 kali "
          "per detik. Resistor menariknya ke 5 V, lalu kapasitor menghaluskannya.", _putaran,
          {"kapasitor": "Ganti kapasitor penghalus", "tahanan": "Ganti resistor penarik ke 5 V",
           "sakelar": "Ganti sakelar magnetnya"},
          {"kapasitor": "Pantulan kontak sampai ke penghitung, jadi satu putaran terhitung empat "
                        "kali. Pantulan di Sakelar sendiri wajar.",
           "tahanan": "Sakelar tidak pernah naik ke 5 V dan hanya menangkap dengung 50 Hz.",
           "sakelar": "Titik Sakelar tetap 5 V: kontaknya tidak pernah menutup."}),
    Kasus("getaran", "Sensor getaran yang meragukan",
          "“Hasil ukurnya tidak masuk akal.” Sensornya memberi 0,1 Vpp, 100 Hz di sekitar 0,5 V. "
          "Penguat membesarkannya 20 kali menjadi 2 Vpp di sekitar 2,5 V.", _getaran,
          {"kabel": "Ganti kabel sensor dengan yang berpelindung", "penguat": "Ganti IC penguat",
           "sensor": "Ganti sensornya"},
          {"kabel": "Dengung 50 Hz lebih besar daripada sinyal 100 Hz-nya, dan sudah ada sejak "
                    "titik Sensor.",
           "penguat": "Sensornya sehat, tetapi keluaran penguat menempel di hampir 5 V.",
           "sensor": "Tegangan 0,5 V ada, tetapi getarannya tidak ada."}),
    Kasus("lampu", "Lampu LED yang berkedip",
          "“Kalau diredupkan, lampunya berkedip atau panas.” Lampu 12 V ini diredupkan dengan PWM "
          "1 kHz lewat MOSFET.", _lampu,
          {"program": "Naikkan frekuensi PWM di program", "kapasitor": "Ganti kapasitor catu daya",
           "gerbang": "Perkecil resistor gerbang MOSFET"},
          {"program": "PWM-nya hanya 40 Hz. Mata masih melihat kedipnya.",
           "kapasitor": "Catu 12 V turun sampai 5 V seratus kali per detik.",
           "gerbang": "PWM-nya tegak, tetapi tegangan Lampu naik dan turun perlahan. Selama itu "
                      "MOSFET-nya memanas."}),
    Kasus("bus", "Sensor I2C yang tidak menjawab",
          "“Mikrokontrolernya bilang sensor tidak ditemukan.” Chip hanya bisa menarik SDA dan SCL "
          "ke 0 V. Yang menaikkannya ke 3,3 V adalah resistor pull-up.", _bus,
          {"putus": "Pasang resistor pull-up yang terlepas",
           "besar": "Ganti pull-up dengan yang lebih kecil",
           "macet": "Matikan lalu nyalakan lagi sensornya"},
          {"putus": "SDA dan SCL sama-sama tidak pernah naik.",
           "besar": "Kedua sinyal naik terlalu lambat dan tidak sempat mencapai 3,3 V.",
           "macet": "SCL berdetak, tetapi SDA ditahan di 0 V oleh sensornya."}),
]
