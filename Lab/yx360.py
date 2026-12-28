"""Sanwa YX360TRF di meja lab, sebagai bagian dari rangkaian yang diukurnya.

Di DCV dan ACV ia sebuah resistor besar, di DCA resistor yang sangat kecil, dan di ohm baterai
3 V dengan hambatan seri. Jadi beban, jarum mentok, dan sekring putus muncul dari hitungannya.
"""

from dataclasses import dataclass

import satuan
from rangkaian import Bagian

BATERAI = 3.0                 # dua baterai 1,5 V di dalam alat
SEKRING = 0.5                 # ampere
OHM_TENGAH = 20               # angka di tengah skala ohm, sama dengan hambatan dalam di x1
MENTOK, KIRI = 1.03, -0.05    # letak jarum paling kanan dan paling kiri
SKALA_OTOMATIS = (0.1, 0.25, 2.5, 10, 50, 250, 1000)


@dataclass(frozen=True)
class Batas:
    fungsi: str               # "DCV", "ACV", "DCA", atau "OHM"
    nilai: float              # volt atau ampere saat jarum penuh; untuk ohm: pengalinya
    label: str

    @property
    def nama(self):
        return f"{'Ω' if self.fungsi == 'OHM' else self.fungsi} {self.label}"

    @property
    def ohm(self):
        """Hambatan dalam alat di batas ini."""
        if self.fungsi == "DCA":
            return (0.1 if self.nilai < 1e-4 else 0.25) / self.nilai
        if self.fungsi == "OHM":
            return OHM_TENGAH * self.nilai
        return self.nilai * (20000 if self.fungsi == "DCV" and self.nilai <= 50 else 9000)


BATAS = {
    "DCV": tuple(Batas("DCV", x, f"{x:g}".replace(".", ",")) for x in SKALA_OTOMATIS),
    "ACV": (*(Batas("ACV", x, f"{x}") for x in (10, 50, 250)), Batas("ACV", 1000, "750")),
    "DCA": (Batas("DCA", 5e-5, "50µ"), Batas("DCA", 2.5e-3, "2,5m"), Batas("DCA", 0.025, "25m"),
            Batas("DCA", 0.25, "0,25")),
    "OHM": tuple(Batas("OHM", x, f"×{t}") for x, t in (
        (1, "1"), (10, "10"), (100, "100"), (1000, "1k"), (100000, "100k"))),
}


def cari(nama):
    """"DCV 10" menjadi Batas-nya."""
    return next(b for daftar in BATAS.values() for b in daftar if b.nama == nama)


@dataclass(frozen=True)
class Bacaan:
    """kode: lepas, pas, lebih (mentok), terbalik, buka (ohm tak hingga), tegangan, atau sekring."""
    kode: str
    jarum: float = 0.0
    nilai: float = None       # volt, ampere, atau ohm menurut jarumnya
    pesan: str = ""


class Meter:
    """batas None: otomatis. Batas ukurnya dipilihkan, dan alatnya tidak membebani rangkaian."""
    digital = False           # True untuk CD800a, lihat cd_lab.py

    def __init__(self):
        self._mode, self.batas, self.sekring = "DCV", None, True
        self.titik = {"merah": None, "hitam": None}

    @property
    def mode(self):
        return self.batas.fungsi if self.batas else self._mode

    @mode.setter
    def mode(self, fungsi):
        """Kembali ke otomatis pada fungsi ini."""
        self._mode, self.batas = fungsi, None

    @property
    def nama(self):
        return self.batas.nama if self.batas else f"{self._mode} oto"

    def geser(self, arah):
        """Batas berikutnya dalam fungsi yang sama. False jika sudah di ujung."""
        if self.batas is None:
            return False
        daftar = BATAS[self.batas.fungsi]
        i = daftar.index(self.batas) + arah
        if not 0 <= i < len(daftar):
            return False
        self.batas = daftar[i]
        return True

    # --- Sebagai bagian rangkaian ----------------------------------------

    def bagian(self):
        """Yang ditambahkan ke rangkaian oleh alat ini."""
        a, b = self.titik["merah"], self.titik["hitam"]
        if self.batas is None or not self.sekring or not a or not b or a == b:
            return []
        if self.batas.fungsi == "OHM":       # kabel hitam terhubung ke plus baterainya
            return [Bagian("E", (b, a), BATERAI, self.batas.ohm)]
        return [Bagian("R", (a, b), self.batas.ohm)]

    def _arus(self, r):
        """Arus yang masuk dari kabel merah, sepanjang satu periode. Positif: jarum ke kanan."""
        v = r.selisih(self.titik["merah"], self.titik["hitam"])
        if self.batas.fungsi == "OHM":
            return [(x + BATERAI) / self.batas.ohm for x in v]
        return [x / self.batas.ohm for x in v]

    def periksa(self, r):
        """Dipanggil setelah rangkaiannya dihitung. True jika sekringnya baru saja putus."""
        if self.batas is None or self.batas.fungsi not in ("DCA", "OHM") or not self.bagian():
            return False
        if max(map(abs, self._arus(r))) <= SEKRING:
            return False
        self.sekring = False
        return True

    # --- Bacaan ----------------------------------------------------------

    def baca(self, r):
        """Volt, ampere, atau ohm yang terbaca, atau None."""
        return self.bacaan(r).nilai

    def bacaan(self, r):
        a, b = self.titik["merah"], self.titik["hitam"]
        if not self.sekring:
            return Bacaan("sekring", pesan="Sekring 0,5 A putus")
        if not r or not a or not b:
            return Bacaan("lepas")
        if self.batas is None:
            volt = r.meter(a, b, self._mode)
            return Bacaan("pas", abs(volt) / otomatis(volt), volt)
        if self.batas.fungsi == "OHM":
            return self._ohm(r, a == b)
        if a == b:
            return Bacaan("pas", 0.0, 0.0)
        x = r.meter(a, b, "ACV" if self.batas.fungsi == "ACV" else "DCV")
        if self.batas.fungsi == "DCA":
            x /= self.batas.ohm
        return self._lurus(x)

    def _lurus(self, x):
        jarum = x / self.batas.nilai
        if jarum < -0.01:
            return Bacaan("terbalik", max(jarum, KIRI), x, "Terbalik: tukar kabelnya")
        if jarum > 1.0001 or self.batas.label == "750" and x > 750:
            return Bacaan("lebih", min(jarum, MENTOK), x, "Mentok: pilih batas lebih besar")
        return Bacaan("pas", jarum, x)

    def _ohm(self, r, disatukan):
        if disatukan:
            return Bacaan("pas", 1.0, 0.0)
        jarum = r._rata_rata(self._arus(r)) * self.batas.ohm / BATERAI
        if any(r.rel.values()):
            return Bacaan("tegangan", min(max(jarum, KIRI), MENTOK), None, "Matikan catu dulu")
        if jarum < 2e-4:
            return Bacaan("buka", max(jarum, 0.0), None, "Tak hingga")
        return Bacaan("pas", min(jarum, MENTOK), max(self.batas.ohm * (1 / jarum - 1), 0.0))


def otomatis(volt):
    """Batas ukur yang dipilihkan di mode otomatis."""
    return next((b for b in SKALA_OTOMATIS if abs(volt) <= b), 1000)


def tulis(meter, nilai):
    """Nilai bacaan dengan satuannya."""
    return satuan.tulis(nilai, {"DCA": "A", "OHM": "Ω"}.get(meter.mode, "V"))
