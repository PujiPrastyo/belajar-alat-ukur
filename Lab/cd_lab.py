"""CD800a di meja lab, bergantian dengan YX360TRF. Batas ukurnya selalu dipilihkan.

Sama seperti multimeter analognya, alat ini ikut menjadi bagian rangkaian: 10 MΩ saat mengukur
tegangan, 1 Ω saat mengukur arus, dan baterai kecil saat mengukur hambatan atau dioda.
"""

from rangkaian import Bagian
from yx360 import SEKRING, Bacaan, Meter

MODE = {"DCV": "V DC", "ACV": "V AC", "OHM": "Ω", "DIODA": "Dioda", "BUNYI": "Bunyi", "DCA": "mA DC"}
R_VOLT, R_MA = 1e7, 1.0
UJI = {"OHM": (0.4, 1e4), "BUNYI": (0.4, 1e4), "DIODA": (1.5, 2200.0)}      # volt dan hambatan serinya
BUNYI_SAMPAI, OHM_MAKS = 60.0, 4e7
# (nilai penuh, pengali ke satuan yang tampil, angka di belakang koma, satuan)
_BATAS = {
    "DCV": ((0.4, 1e3, 1, "mV"), (4, 1, 3, "V"), (40, 1, 2, "V"), (400, 1, 1, "V")),
    "ACV": ((4, 1, 3, "V"), (40, 1, 2, "V"), (400, 1, 1, "V")),
    "DCA": ((0.04, 1e3, 2, "mA"), (0.4, 1e3, 1, "mA")),
    "OHM": ((400, 1, 1, "Ω"), (4e3, 1e-3, 3, "kΩ"), (4e4, 1e-3, 2, "kΩ"), (4e5, 1e-3, 1, "kΩ"),
            (4e6, 1e-6, 3, "MΩ"), (4e7, 1e-6, 2, "MΩ")),
    "BUNYI": ((400, 1, 1, "Ω"),), "DIODA": ((1.5, 1, 3, "V"),),
}


def tulis_layar(mode, bacaan):
    """(angka, satuan) seperti di layarnya."""
    daftar = _BATAS[mode]
    if bacaan.kode in ("buka", "lebih", "tegangan"):
        return "OL", daftar[-1][3]
    x = bacaan.nilai or 0.0
    penuh, kali, desimal, satuan = next((b for b in daftar if abs(x) < b[0]), daftar[-1])
    teks = f"{x * kali:.{desimal}f}"
    return (teks[1:] if float(teks) == 0 and teks.startswith("-") else teks), satuan


class MeterCd(Meter):
    digital = True

    @property
    def mode(self):
        return self._mode

    @mode.setter
    def mode(self, fungsi):
        self._mode, self.batas = fungsi, None

    @property
    def nama(self):
        return MODE[self._mode]

    def geser(self, arah):
        return False

    def bagian(self):
        a, b = self.titik["merah"], self.titik["hitam"]
        if not a or not b or a == b or self._mode == "DCA" and not self.sekring:
            return []
        if self._mode in UJI:                # merah yang positif, kebalikan alat analog
            return [Bagian("E", (a, b), *UJI[self._mode])]
        return [Bagian("R", (a, b), R_MA if self._mode == "DCA" else R_VOLT)]

    def periksa(self, r):
        if self._mode != "DCA" or not self.bagian():
            return False
        if max(abs(x) / R_MA for x in r.selisih(self.titik["merah"], self.titik["hitam"])) <= SEKRING:
            return False
        self.sekring = False
        return True

    def bacaan(self, r):
        a, b, m = self.titik["merah"], self.titik["hitam"], self._mode
        if m == "DCA" and not self.sekring:
            return Bacaan("sekring", pesan="Sekring 0,5 A putus")
        if not r or not a or not b:
            return Bacaan("lepas")
        if m in UJI:
            return self._uji(r, a, b, m)
        x = 0.0 if a == b else r.meter(a, b, "ACV" if m == "ACV" else "DCV")
        if m == "DCA":
            x /= R_MA
            if abs(x) >= 0.4:
                return Bacaan("lebih", nilai=x, pesan="OL: lebih dari 400 mA")
        return Bacaan("pas", nilai=x)

    def _uji(self, r, a, b, m):
        if any(r.rel.values()):
            return Bacaan("tegangan", pesan="Matikan catu dulu")
        buka, seri = UJI[m]
        volt = 0.0 if a == b else r._rata_rata(r.selisih(a, b))
        arus = (buka - volt) / seri
        if m == "DIODA":
            return (Bacaan("pas", nilai=max(volt, 0.0)) if volt < 0.97 * buka else
                    Bacaan("buka", pesan="Tidak menghantar"))
        if arus <= 0 or volt / arus >= (400 if m == "BUNYI" else OHM_MAKS):
            return Bacaan("buka", pesan="Tidak tersambung")
        return Bacaan("pas", nilai=max(volt / arus, 0.0))

    def berbunyi(self, bacaan):
        return self._mode == "BUNYI" and bacaan.kode == "pas" and bacaan.nilai <= BUNYI_SAMPAI
