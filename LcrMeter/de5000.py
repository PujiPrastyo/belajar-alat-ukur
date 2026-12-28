"""Mesin hitung LCR meter DER EE DE-5000. Tidak bergantung pada Qt.

Alat ini memberi sinyal kecil pada frekuensi tertentu, lalu menghitung impedansinya. L, C, R, D, Q,
ESR, dan sudutnya semua berasal dari impedansi itu. Batas ukur dan ketelitiannya mengikuti lembar
data alatnya.
"""

import cmath
import math
from dataclasses import dataclass
from math import inf, pi

FREKUENSI = (1e3, 1e4, 1e5, 100.0, 120.0)                # urutan tombol FREQ
MODE = ("AUTO", "L", "C", "R", "DCR")                     # urutan tombol LCR AUTO
KEDUA = ("D", "Q", "ESR", "θ")                           # urutan tombol D/Q/ESR/θ
TOLERANSI = ("0.25%", "0.5%", "1%", "2%", "5%", "10%", "20%", "-20/+80%")
# Kabel TL-21 dan jepitannya sebelum dinolkan dengan CAL.
KABEL_R, KABEL_L, KABEL_C = 0.09, 0.35e-6, 3.2e-12
PALING_SEDIKIT = 200                                     # hitungan, supaya SORTING mau dipakai
TAHAN_CAL = 2.0                                          # detik


# --- Komponen yang diukur ------------------------------------------------

@dataclass(frozen=True)
class Dut:
    """Rangkaian pengganti sebuah komponen: seri R-L-C, dengan bocoran paralel."""
    jenis: str                # "R", "L", atau "C"
    nilai: float
    esr: float = 0.0          # hambatan seri: ESR kapasitor, atau kawat induktor
    bocor: float = inf        # hambatan paralel
    turun: float = 0.0        # kapasitas elektrolit yang hilang tiap dekade frekuensi
    liar: float = 0.0         # kapasitansi antar-lilitan induktor

    def z(self, f):
        w = 2 * pi * f
        if self.jenis == "R":
            return complex(self.nilai, w * 8e-9)
        if self.jenis == "C":
            c = self.nilai * (1 - self.turun * math.log10(max(f, 100.0) / 100.0))
            hasil = self.esr + 1 / complex(1 / self.bocor, w * c)
            return hasil + 1j * w * 6e-9
        hasil = complex(self.esr, w * self.nilai)
        return _paralel(hasil, 1 / complex(1 / self.bocor, w * self.liar)
                        if self.liar or self.bocor < inf else inf)

    @property
    def dc(self):
        """Hambatan DC-nya."""
        return {"R": self.nilai, "L": self.esr, "C": self.bocor + self.esr}[self.jenis]


def _paralel(a, b):
    if abs(b) == inf:
        return a
    return b if abs(a) == inf else a * b / (a + b)


# --- Batas ukur ----------------------------------------------------------

@dataclass(frozen=True)
class Batas:
    penuh: float              # satuan dasar
    kali: float
    desimal: int
    satuan: str
    teliti: tuple             # ((persen, angka) atau None) untuk 100/120, 1k, 10k, dan 100k

    def di(self, f):
        """(persen, angka) pada frekuensi ini, atau None jika batasnya tidak dipakai."""
        return self.teliti[0 if f < 500 else {1e3: 1, 1e4: 2, 1e5: 3}[f]]

    def tulis(self, x):
        return f"{x * self.kali:.{self.desimal}f}"

    @property
    def langkah(self):
        return 10 ** -self.desimal / self.kali


def _b(penuh, kali, desimal, satuan, *teliti):
    return Batas(penuh, kali, desimal, satuan, teliti)


_ = None
BATAS = {
    "R": (_b(20, 1, 3, "Ω", _, (1.0, 3), (1.0, 3), (2.0, 3)),
          _b(200, 1, 2, "Ω", (1.0, 3), (0.3, 2), (0.3, 2), (0.6, 3)),
          _b(2e3, 1e-3, 4, "kΩ", (0.3, 2), (0.3, 2), (0.3, 2), (0.6, 3)),
          _b(2e4, 1e-3, 3, "kΩ", (0.3, 2), (0.3, 2), (0.3, 2), (0.6, 3)),
          _b(2e5, 1e-3, 2, "kΩ", (0.5, 2), (0.5, 2), (0.5, 2), (1.0, 3)),
          _b(2e6, 1e-6, 4, "MΩ", (1.0, 3), (1.0, 3), (1.0, 3), _),
          _b(2e6, 1e-6, 3, "MΩ", _, _, _, (2.0, 3)),
          _b(2e7, 1e-6, 3, "MΩ", (2.0, 3), (2.0, 3), _, _),
          _b(2e7, 1e-6, 2, "MΩ", _, _, (2.0, 3), _),
          _b(2e8, 1e-6, 1, "MΩ", (2.0, 3), (2.0, 3), _, _)),
    "C": (_b(2e-10, 1e12, 2, "pF", _, _, (1.2, 5), (2.0, 5)),
          _b(2e-9, 1e12, 1, "pF", _, (2.0, 3), (0.3, 2), (0.6, 3)),
          _b(2e-8, 1e9, 3, "nF", (2.0, 3), (0.3, 2), (0.3, 2), (0.6, 3)),
          _b(2e-7, 1e9, 2, "nF", (0.3, 2), (0.3, 2), (0.3, 2), (0.6, 3)),
          _b(2e-6, 1e9, 1, "nF", (0.3, 2), (0.3, 2), (0.6, 2), (2.0, 5)),
          _b(2e-5, 1e6, 3, "µF", (0.3, 2), (0.6, 2), (1.2, 5), _),
          _b(1e-5, 1e6, 2, "µF", _, _, _, (3.0, 5)),
          _b(2e-4, 1e6, 2, "µF", (0.6, 2), (1.0, 3), _, _), _b(1e-4, 1e6, 1, "µF", _, _, (3.0, 5), _),
          _b(2e-3, 1e6, 1, "µF", (1.0, 3), _, _, _), _b(2e-3, 1e6, 0, "µF", _, (1.2, 3), _, _),
          _b(2e-2, 1e3, 2, "mF", (1.2, 3), _, _, _)),
    "L": (_b(2e-5, 1e6, 3, "µH", _, _, _, (2.5, 5)), _b(2e-4, 1e6, 2, "µH", _, _, (1.2, 5), (0.6, 3)),
          _b(2e-3, 1e6, 1, "µH", _, (2.0, 5), (0.6, 3), (0.6, 3)),
          _b(2e-2, 1e3, 3, "mH", (1.2, 5), (1.0, 5), (0.3, 2), (0.6, 3)),
          _b(0.2, 1e3, 2, "mH", (0.3, 2), (0.6, 3), (0.3, 2), (1.2, 5)),
          _b(2.0, 1e3, 1, "mH", (0.3, 2), (0.3, 2), (0.6, 3), _),
          _b(20.0, 1, 3, "H", (0.3, 2), (0.6, 3), (1.2, 5), _),
          _b(200.0, 1, 1, "H", (0.6, 3), (1.2, 5), _, _),
          _b(2000.0, 1e-3, 3, "kH", (1.2, 5), _, _, _)),
    "DCR": tuple(_b(p, k, d, s, t, t, t, t) for p, k, d, s, t in (
        (200, 1, 2, "Ω", (1.0, 3)), (2e3, 1e-3, 4, "kΩ", (0.2, 2)), (2e4, 1e-3, 3, "kΩ", (0.2, 2)),
        (2e5, 1e-3, 2, "kΩ", (0.5, 2)), (2e6, 1e-6, 4, "MΩ", (1.0, 3)), (2e7, 1e-6, 3, "MΩ", (2.0, 3)),
        (2e8, 1e-6, 1, "MΩ", (2.0, 3)))),
}


def pilih_batas(jenis, x, f):
    """Batas terkecil yang memuat x pada frekuensi ini, atau None (OL)."""
    ada = [b for b in BATAS[jenis] if b.di(f)]
    return next((b for b in ada if abs(x) < b.penuh * (1 - 1e-9)), None)


# --- Isi layar -----------------------------------------------------------

@dataclass(frozen=True)
class Bacaan:
    """kode: off, pas, ol, cal (layar kalibrasi)."""
    kode: str
    jenis: str = ""           # "L", "C", "R", atau "DCR"
    susun: str = "s"          # "s" seri, "p" paralel
    angka: str = ""
    satuan: str = ""
    nilai: float = None       # satuan dasar, menurut layarnya
    batas: Batas = None
    kedua: str = ""           # tanda layar kedua: "D", "Q", "ESR", "RP", "θ", "%", atau ""
    angka2: str = ""
    satuan2: str = ""
    nilai2: float = None
    z: complex = 0j
    otomatis: bool = False    # LCR dipilihkan


_KECIL = ((2, 1, 3, "Ω"), (20, 1, 2, "Ω"), (200, 1, 1, "Ω"), (2e3, 1e-3, 3, "kΩ"),
          (2e4, 1e-3, 2, "kΩ"), (2e5, 1e-3, 1, "kΩ"), (2e6, 1e-6, 3, "MΩ"), (2e7, 1e-6, 2, "MΩ"))


def _tulis_kedua(nama, x):
    """(angka, satuan) layar kedua, paling banyak 2000 hitungan."""
    if nama == "θ":
        return f"{x:.1f}", "°"
    if nama in ("ESR", "RP"):
        for penuh, kali, desimal, satuan in _KECIL:
            if abs(x) < penuh:
                return f"{x * kali:.{desimal}f}", satuan
        return "OL", "MΩ"
    if nama == "%":
        return (f"{x:.1f}", "%") if abs(x) < 1000 else ("OL", "%")
    for penuh, desimal in ((2, 3), (20, 2), (200, 1), (2000, 0)):
        if abs(x) < penuh:
            return f"{x:.{desimal}f}", ""
    return "OL", ""


class De5000:
    """Tombol, kalibrasi, dan layarnya."""

    def __init__(self):
        self.nyala = False
        self.terang = False
        self.nol_buka = self.nol_pendek = False      # hasil CAL terakhir
        self._mulai()

    def _mulai(self):
        self.mode, self.ke_frek = "AUTO", 0
        self.susun = {"L": "s", "C": "s", "R": "s"}
        self.kedua = {"L": "Q", "C": "D"}
        self.acuan = self.tahan = self.sortir = None
        self.cal = ""                                # "", OPEn, 30 sampai 1, PASS, FAIL, Srt
        self.tahap = ""                              # tahap CAL: buka, buka_jadi, pendek, pendek_jadi

    @property
    def frek(self):
        return FREKUENSI[self.ke_frek]

    def awal(self, nyala=True, nol=True):
        """Seperti baru dinyalakan. nol: OPEN dan SHORT sudah lulus."""
        self.nyala, self.terang = nyala, False
        self.nol_buka = self.nol_pendek = nol
        self._mulai()

    def setel(self, mode=None, frek=None, kedua=None, susun=None):
        """Langsung ke setelan ini, tanpa menekan tombolnya."""
        self.mode = mode or self.mode
        self.ke_frek = FREKUENSI.index(frek) if frek else self.ke_frek
        if kedua:
            self.kedua[self.mode] = kedua
        if susun:
            self.susun[self.mode] = susun

    # --- Tombol ----------------------------------------------------------

    def tekan(self, nama, bacaan=None):
        """True jika tombolnya berfungsi di mode ini (satu bip), False jika tidak (dua bip)."""
        if nama == "POWER":
            self.nyala = not self.nyala
            self._mulai()
            return True
        if not self.nyala:
            return False
        if nama == "LAMPU":
            self.terang = not self.terang
            return True
        if self.cal:
            return self._tekan_cal(nama)
        if self.sortir and self.sortir["setel"]:
            return self._setel_sortir(nama)
        if nama == "HOLD":
            self.tahan = None if self.tahan else bacaan
            return True
        if self.tahan:
            return False
        if nama == "LCR":
            self.mode = MODE[(MODE.index(self.mode) + 1) % len(MODE)]
            self.acuan = self.sortir = None
            return True
        if nama == "FREQ" and self.mode != "DCR":
            self.ke_frek = (self.ke_frek + 1) % len(FREKUENSI)
            self.acuan = None
            return True
        if nama == "DQ" and self.mode in ("L", "C") and not self.acuan and not self.sortir:
            self.kedua[self.mode] = KEDUA[(KEDUA.index(self.kedua[self.mode]) + 1) % 4]
            return True
        if nama == "SERPAL" and self.mode in ("L", "C", "R"):
            self.susun[self.mode] = "p" if self.susun[self.mode] == "s" else "s"
            self.acuan = None
            return True
        if nama == "REL" and self.mode != "AUTO" and not self.sortir:
            if self.acuan is not None:
                self.acuan = None
            elif bacaan is not None and bacaan.kode == "pas" and bacaan.nilai:
                self.acuan = bacaan.nilai
            else:
                return False
            return True
        if nama == "SORTING" and self.mode in ("L", "C", "R"):
            if self.sortir:
                self.sortir = None
            elif (bacaan is not None and bacaan.kode == "pas"
                  and bacaan.nilai >= PALING_SEDIKIT * bacaan.batas.langkah):
                self.sortir = {"acuan": bacaan.nilai, "batas": bacaan.batas, "tol": 2, "setel": ""}
                self.acuan = None
            else:
                return False
            return True
        if nama == "SETUP" and self.sortir:
            self.sortir["setel"], self.sortir["angka"] = "nilai", 0
            return True
        if nama == "CAL_LAMA":
            self.cal, self.tahap = "OPEn", "buka"
            return True
        return False

    def _tekan_cal(self, nama):
        if nama != "CAL" or self.cal.isdigit():
            return False
        lanjut = {"OPEn": "hitung", "Srt": "hitung"}
        if self.cal in lanjut:
            self.cal = "30"
        elif self.tahap == "buka" and self.cal == "PASS":
            self.cal, self.tahap = "Srt", "pendek"
        else:                                        # selesai, atau FAIL: keluar
            self.cal = self.tahap = ""
        return True

    def detak_cal(self, buka, pendek):
        """Satu hitungan mundur CAL. buka, pendek: keadaan jepitannya sekarang."""
        if not self.cal.isdigit():
            return False
        if int(self.cal) > 1:
            self.cal = str(int(self.cal) - 1)
        elif self.tahap == "buka":
            self.nol_buka = buka
            self.cal = "PASS" if buka else "FAIL"
        else:
            self.nol_pendek = pendek
            self.cal = "PASS" if pendek else "FAIL"
        return True

    def _setel_sortir(self, nama):
        """Mengubah nilai acuan lalu toleransinya: ◄ ► ▲ ▼ dan ENTER."""
        s = self.sortir
        if nama == "ENTER":
            s["setel"] = "tol" if s["setel"] == "nilai" else ""
            return True
        if s["setel"] == "tol" and nama in ("DQ", "SERPAL"):
            s["tol"] = (s["tol"] + (1 if nama == "SERPAL" else -1)) % len(TOLERANSI)
            return True
        if s["setel"] == "nilai" and nama in ("DQ", "SERPAL"):
            s["angka"] = (s["angka"] + (1 if nama == "SERPAL" else -1)) % len(self.angka_sortir())
            return True
        if s["setel"] == "nilai" and nama in ("PC", "REL"):
            teks = list(self.angka_sortir())
            if teks[s["angka"]].isdigit():
                teks[s["angka"]] = str((int(teks[s["angka"]]) + (1 if nama == "PC" else -1)) % 10)
                s["acuan"] = float("".join(teks)) / s["batas"].kali
            return True
        return False

    def angka_sortir(self):
        return self.sortir["batas"].tulis(self.sortir["acuan"])

    # --- Mengukur --------------------------------------------------------

    def impedansi(self, dut, f, pendek=False):
        """Yang dilihat alatnya, termasuk kabelnya jika belum dinolkan. dut None: jepitan terbuka."""
        w = 2 * pi * f
        z = 1e-3 + 0j if pendek else inf if dut is None else dut.z(f)
        if not self.nol_buka:
            z = _paralel(z, 1 / complex(1e-12, w * KABEL_C))
        elif z == inf:
            z = 1 / complex(1e-12, w * 1e-15)
        return z + (0 if self.nol_pendek else complex(KABEL_R, w * KABEL_L))

    def ukur(self, dut, pendek=False, geser=0):
        """dut: Dut atau None (jepitannya terbuka). pendek: kedua jepitannya disatukan."""
        if not self.nyala:
            return Bacaan("off")
        if self.cal:
            return Bacaan("cal", angka=self.cal)
        if self.tahan:
            return self.tahan
        if self.mode == "DCR":
            x = 0.0 if pendek else inf if dut is None else dut.dc
            return self._utama("DCR", "s", x + (0 if self.nol_pendek else KABEL_R), 0j, geser)
        f = self.frek
        z = self.impedansi(dut, f, pendek)
        q = z.imag / z.real if z.real > 0 else math.copysign(1e6, z.imag)
        jenis, susun = self.mode, "s"
        if jenis == "AUTO":
            jenis = "R" if abs(q) < 0.2 else "L" if q > 0 else "C"
            susun = "p" if abs(z) > 1e4 else "s"
        else:
            susun = self.susun[jenis]
        return self._utama(jenis, susun, self._nilai(jenis, susun, z, f), z, geser)

    @staticmethod
    def _nilai(jenis, susun, z, f):
        w = 2 * pi * f
        if susun == "p":
            y = 1 / z
            return {"R": lambda: 1 / y.real if y.real else inf, "C": lambda: y.imag / w,
                    "L": lambda: -1 / (w * y.imag) if y.imag else inf}[jenis]()
        return {"R": lambda: z.real, "C": lambda: -1 / (w * z.imag) if z.imag else inf,
                "L": lambda: z.imag / w}[jenis]()

    def _utama(self, jenis, susun, x, z, geser):
        f, auto = self.frek, self.mode == "AUTO"
        b = pilih_batas(jenis, x, f) if abs(x) < inf else None
        if b is None:
            satuan = [y for y in BATAS[jenis] if y.di(f)][-1].satuan
            hasil = dict(kode="ol", angka="OL", satuan=satuan)
        else:
            nilai = (round(x / b.langkah) + geser) * b.langkah
            teks = b.tulis(nilai)
            teks = b.tulis(0.0) if float(teks) == 0 else teks
            hasil = dict(kode="pas", angka=teks, satuan=b.satuan, nilai=nilai, batas=b)
        nama, nilai2 = self._kedua(jenis, susun, z, hasil.get("nilai"))
        angka2, satuan2 = _tulis_kedua(nama, nilai2) if nama else ("", "")
        return Bacaan(jenis=jenis, susun=susun, z=z, kedua=nama, angka2=angka2, satuan2=satuan2,
                      nilai2=nilai2, otomatis=auto, **hasil)

    def _kedua(self, jenis, susun, z, nilai):
        """(tanda, nilai) layar kedua."""
        if self.sortir:
            return "", None
        if self.acuan is not None:
            return "%", inf if nilai is None else 100 * (nilai / self.acuan - 1)
        if jenis == "DCR" or jenis == "R" and self.mode != "AUTO":
            return "", None
        if jenis == "R":
            return "θ", math.degrees(cmath.phase(z))
        nama = self.kedua[jenis] if self.mode != "AUTO" else {"L": "Q", "C": "D"}[jenis]
        if self.mode == "AUTO" and jenis == "C" and nilai is not None and nilai < 5e-12:
            nama = "RP"
        x, r = abs(z.imag), max(z.real, 1e-12)
        if nama == "ESR" and susun == "p":
            nama = "RP"
        return nama, {"D": lambda: r / x if x else inf, "Q": lambda: x / r,
                      "θ": lambda: math.degrees(cmath.phase(z)), "ESR": lambda: z.real,
                      "RP": lambda: 1 / (1 / z).real if (1 / z).real > 1e-11 else inf}[nama]()

    def lulus_sortir(self, bacaan):
        """True, False, atau None jika tidak sedang menyortir atau tidak ada komponennya."""
        if not self.sortir or self.sortir["setel"] or bacaan.kode != "pas":
            return None if not self.sortir or self.sortir["setel"] else False
        beda = 100 * (bacaan.nilai / self.sortir["acuan"] - 1)
        t = TOLERANSI[self.sortir["tol"]]
        return -20 <= beda <= 80 if t.startswith("-") else abs(beda) <= float(t[:-1])
