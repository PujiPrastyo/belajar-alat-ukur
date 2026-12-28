"""Benda, soal, dan kemajuan untuk latihan CD800a. Tidak bergantung pada Qt."""

import random
from dataclasses import dataclass
from datetime import date

import benda as bnd
import meter
from cd800a import BATAS, NAMA, Batas
from cd_pelajaran import TEORI
from kemajuan import Kemajuan
from pelajaran import asli

KATEGORI = {"DCV": "Ukur tegangan DC", "ACV": "Ukur tegangan AC", "OHM": "Ukur hambatan",
            "CAP": "Ukur kapasitor", "DCA": "Ukur arus", "HZ": "Frekuensi dan duty cycle",
            "fungsi": "Memilih fungsi", "satuan": "Membaca satuan", "teliti": "Ketelitian",
            "komponen": "Uji komponen", "alat": "Cek alat", "rangkaian": "Cari kerusakan",
            "kasus": "Kasus perbaikan"}
KESALAHAN = {"koma": "Salah letak koma atau satuan", "digit": "Lupa menambahkan angka terakhir"}


class KemajuanCd(Kemajuan):
    KATEGORI = KATEGORI


# --- Benda ---------------------------------------------------------------

class Sinyal(bnd.Sumber):
    """Pembangkit sinyal dengan frekuensi dan duty cycle tertentu."""

    def __init__(self, frek, duty=50.0, fungsi="HZ", volt=5.0):
        super().__init__("AUDIO", volt, ac=True)
        self.nama, self.r = "Pembangkit sinyal", 50.0
        self.frek, self.duty, self.fungsi = frek, duty, fungsi
        self.nilai = frek if fungsi == "HZ" else duty
        self.teks = "Sinyal ?"


class KapasitorFilm(bnd.Kapasitor):
    """Cukup kecil untuk diukur di posisi kapasitor."""
    farad = 1e-6
    teks = "1 µF"


def _antara(acak, a, b):
    return meter.bulatkan(acak.uniform(a, b))


def acak_benda(acak=random, hanya=None):
    """Benda untuk diukur. hanya: batasi ke satu kategori, misalnya "DCV"."""
    fungsi = hanya or acak.choice(("DCV", "ACV", "OHM", "CAP", "DCA", "HZ"))
    if fungsi == "DCV":
        return acak.choice((
            lambda: bnd.Sumber("AA", _antara(acak, 1.15, 1.6), tertulis=1.5),
            lambda: bnd.Sumber("9V", _antara(acak, 7.4, 9.4), tertulis=9),
            lambda: bnd.Sumber("AKI", _antara(acak, 11.6, 12.8), tertulis=12),
            lambda: bnd.Sumber("CATU", _antara(acak, 23, 25), tertulis=24)))()
    if fungsi == "ACV":
        kunci, a, b, tertulis = acak.choice((("TRAFO", 5.7, 6.4, 6), ("TRAFO", 11.5, 12.8, 12),
                                             ("PLN", 212, 230, 220)))
        return bnd.Sumber(kunci, _antara(acak, a, b), ac=True, tertulis=tertulis)
    if fungsi == "OHM":
        ohm = acak.choice((47, 100, 330, 470, 1000, 2200, 4700, 10000, 47000, 220000, 1e6, 2.2e6))
        return bnd.Resistor(ohm * acak.uniform(0.96, 1.04), ohm)
    if fungsi == "CAP":
        farad = acak.choice((1e-8, 4.7e-8, 1e-7, 4.7e-7, 1e-6, 4.7e-6))
        return bnd.KapasitorBernilai(farad * acak.uniform(0.92, 1.08), farad)
    if fungsi == "DCA":
        ampere = acak.choice((1.5e-3, 5e-3, 12e-3, 20e-3, 60e-3, 0.12))
        return bnd.Arus(ampere * acak.uniform(0.96, 1.04), ampere)
    if acak.random() < 0.6:
        return Sinyal(acak.choice((50.0, 120.0, 440.0, 1000.0, 5200.0, 15000.0, 40000.0)))
    return Sinyal(1000.0, float(acak.choice((25, 30, 40, 60, 75))), "DUTY")


def kategori(b):
    return "HZ" if b.fungsi in ("HZ", "DUTY") else b.fungsi


# --- Soal ----------------------------------------------------------------

@dataclass(frozen=True)
class Tampilan:
    """Isi layar untuk ditanyakan."""
    batas: Batas
    nilai: float              # dalam satuan dasar, sudah dibulatkan ke angka terakhirnya

    @property
    def teks(self):
        return f"{self.batas.tulis(self.nilai)} {self.batas.satuan}"


_KE = {"mV": ("V", 1.0), "kΩ": ("Ω", 1.0), "MΩ": ("kΩ", 1e-3), "µF": ("nF", 1e9), "nF": ("µF", 1e6),
       "mA": ("A", 1.0), "kHz": ("Hz", 1.0)}        # satuan yang diminta, dan pengali dari dasarnya


def acak_tampilan(jenis, acak=random):
    """jenis: "satuan" atau "teliti"."""
    pilihan = [b for f in ("DCV", "OHM", "CAP", "DCA", "HZ", "ACV") for b in BATAS[f]
               if (jenis == "teliti" and f not in ("HZ",)) or b.satuan in _KE and jenis == "satuan"]
    b = acak.choice(pilihan)
    if jenis == "teliti":                    # angka bulat supaya bisa dihitung di kepala
        angka = acak.choice((500, 1000, 1500, 2000, 3000))
        return Tampilan(b, angka * b.langkah) if angka * b.langkah < b.penuh else Tampilan(
            b, 100 * b.langkah)
    paling = min(round(b.penuh / b.langkah), 4000)
    return Tampilan(b, acak.randrange(paling // 10 + 1, paling - 1) * b.langkah)


@dataclass
class Soal:
    """Satu soal di ujian atau latihan harian."""
    jenis: str                # "fungsi", "satuan", "teliti", atau "teori"
    isi: object               # benda, Tampilan, atau Teori
    jawaban: str = "tidak dijawab"
    benar: bool = False

    @property
    def kunci(self):
        """Penanda untuk diulang di hari lain. Kosong jika tidak bisa diulang."""
        if self.jenis == "teori":
            return f"teori|{asli(self.isi.tanya)}"
        if self.jenis in ("satuan", "teliti"):
            b = self.isi.batas
            return f"{self.jenis}|{b.fungsi}|{BATAS[b.fungsi].index(b)}|{self.isi.nilai:.9g}"
        return ""

    @property
    def kategori(self):
        return "" if self.jenis == "teori" else self.jenis

    @property
    def satuan(self):
        b = self.isi.batas
        return _KE[b.satuan][0] if self.jenis == "satuan" else b.satuan

    @property
    def hasil(self):
        """Angka yang benar dalam satuan yang diminta."""
        b, x = self.isi.batas, self.isi.nilai
        return x * _KE[b.satuan][1] if self.jenis == "satuan" else b.galat(x) * b.kali

    @property
    def tanya(self):
        if self.jenis == "satuan":
            return f"Layar menampilkan {self.isi.teks}. Berapa dalam {self.satuan}?"
        b = self.isi.batas
        return (f"Layar menampilkan {self.isi.teks} di batas {b.nama}, dengan ketelitian "
                f"±({koma(b.persen)}% + {b.angka}). Berapa selisih terbesarnya?")

    @property
    def alasan(self):
        b, x = self.isi.batas, self.isi.nilai
        if self.jenis == "satuan":
            return f"{self.isi.teks} = {koma(self.hasil)} {self.satuan}."
        a, c = x * b.kali * b.persen / 100, b.angka * 10 ** -b.desimal
        return (f"{koma(b.persen)}% × {self.isi.teks} = {koma(a)}, ditambah {b.angka} angka terakhir = "
                f"{koma(c)}. Jumlahnya ±{koma(self.hasil)} {b.satuan}.")

    def periksa(self, angka):
        """(benar, kesalahan) untuk jawaban berupa angka."""
        x = self.hasil
        if abs(angka - x) <= abs(x) * (0.004 if self.jenis == "satuan" else 0.06):
            return True, ""
        if angka and any(abs(angka / x / 10 ** n - 1) < 0.06 for n in range(-9, 10) if n):
            return False, "koma"
        b = self.isi.batas
        tanpa = self.isi.nilai * b.kali * b.persen / 100
        return False, "digit" if self.jenis == "teliti" and abs(angka - tanpa) < 0.06 * tanpa else ""


def koma(x):
    """4 angka penting dengan koma desimal: 0.0047 -> "0,0047"."""
    return f"{float(f'{x:.4g}'):.12f}".rstrip("0").rstrip(".").replace(".", ",")


def dari_kunci(kunci):
    """Kebalikan Soal.kunci. None jika soalnya sudah tidak ada."""
    jenis, _, sisa = kunci.partition("|")
    if jenis == "teori":
        return next((Soal("teori", t) for t in TEORI if asli(t.tanya) == sisa), None)
    try:
        fungsi, nomor, nilai = sisa.split("|")
        return Soal(jenis, Tampilan(BATAS[fungsi][int(nomor)], float(nilai)))
    except (ValueError, KeyError, IndexError):
        return None


def buat(jenis, acak=random):
    if jenis == "teori":
        return Soal("teori", acak.choice(TEORI))
    if jenis == "fungsi":
        return Soal("fungsi", acak_benda(acak))
    return Soal(jenis, acak_tampilan(jenis, acak))


def buat_ujian(acak=random):
    """Sepuluh soal: 3 memilih fungsi, 2 satuan, 2 ketelitian, dan 3 teori."""
    daftar = [Soal("teori", t) for t in acak.sample(TEORI, 3)]
    fungsi = acak.sample(("DCV", "ACV", "OHM", "CAP", "DCA", "HZ"), 3)
    daftar += [Soal("fungsi", acak_benda(acak, f)) for f in fungsi]
    for jenis in ("satuan", "satuan", "teliti", "teliti"):
        s = buat(jenis, acak)
        while s.kunci in [x.kunci for x in daftar]:
            s = buat(jenis, acak)
        daftar.append(s)
    acak.shuffle(daftar)
    return daftar


def susun(kemajuan, acak=random, hari=None):
    """Lima soal harian: paling banyak tiga ulangan, sisanya dari jenis yang paling perlu."""
    hari = hari or date.today()
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo(hari)) if s][:3]
    calon = ("fungsi", "satuan", "teliti", "teori")
    bobot = [kemajuan.perlu_dilatih(k, hari) for k in calon]
    while len(daftar) < 5:
        s = buat(acak.choices(calon, bobot)[0], acak)
        if not s.kunci or all(s.kunci != x.kunci for x in daftar):
            daftar.append(s)
    return daftar


def nama_fungsi(fungsi):
    """"kapasitansi (Ω, SELECT tiga kali)"."""
    cara = {"DCV": "V", "ACV": "V, lalu SELECT", "OHM": "Ω", "DIODA": "Ω, SELECT sekali",
            "BUNYI": "Ω, SELECT dua kali", "CAP": "Ω, SELECT tiga kali", "HZ": "Hz %",
            "DUTY": "Hz %, lalu tombol Hz/%", "DCA": "mA", "ACA": "mA, lalu SELECT"}[fungsi]
    return f"{NAMA[fungsi]} ({cara})"
