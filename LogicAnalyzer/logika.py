"""Logic analyzer 8 kanal 24 MHz (fx2lafw) dan sesi PulseView-nya. Tidak bergantung pada Qt."""

import math
import random
from bisect import bisect_left, bisect_right
from functools import lru_cache

import pembaca
from jalur import derau

LAJU = (20e3, 25e3, 50e3, 100e3, 200e3, 250e3, 500e3, 1e6, 2e6, 3e6, 4e6, 6e6, 8e6, 12e6, 16e6, 24e6)
BANYAK = (1000, 10_000, 100_000, 500_000, 1_000_000)
V_TINGGI, V_RENDAH, V_PALING, V_MINUS = 2.0, 0.8, 5.25, -0.5      # batas masukannya
PEMICU = ("", "0", "1", "r", "f", "e")                   # tanpa, rendah, tinggi, naik, turun, berubah
PALING_BANYAK_TEPI = 250_000                             # supaya rekamannya tetap ringan


class Kanal:
    """Satu kanal yang sudah direkam: tingkat awalnya, lalu nomor cuplikan tempat ia berganti."""

    def __init__(self, awal=0, tepi=()):
        self.awal, self.tepi = awal, tepi

    def nilai(self, i):
        return (self.awal + bisect_right(self.tepi, i)) & 1

    def tepi_sesudah(self, i, tingkat=None):
        """Tepi pertama di cuplikan >= i, yang menuju tingkat itu. None jika tidak ada."""
        k = bisect_left(self.tepi, i)
        if tingkat is not None and k < len(self.tepi) and (self.awal + k + 1) & 1 != tingkat:
            k += 1
        return self.tepi[k] if k < len(self.tepi) else None


def cuplik(jalur, t0, laju, banyak):
    """Merekam satu jalur. Dua tepi di antara dua cuplikan saling menghapus, seperti aslinya."""
    tepi = []
    for t in jalur.antara(t0, t0 + (banyak - 1) / laju):
        i = math.ceil((t - t0) * laju - 1e-6)
        if tepi and tepi[-1] == i:
            tepi.pop()
        elif i < banyak:
            tepi.append(i)
    awal = jalur.nilai(t0)
    if tepi and tepi[0] == 0:
        awal ^= 1
        del tepi[0]
    return Kanal(awal, tepi)


class Rekaman:
    def __init__(self, laju, banyak, kanal, picu=0, dipicu=False):
        self.laju, self.banyak, self.kanal, self.dipicu = laju, banyak, kanal, dipicu
        self.picu = picu                                 # nomor cuplikan yang dianggap t = 0

    def waktu(self, i):
        return (i - self.picu) / self.laju

    @property
    def lama(self):
        return self.banyak / self.laju


class Sesi:
    """Isi satu jendela PulseView: alat, setelan, rekaman, kursor, dan pembacanya."""

    def __init__(self, acak=None):
        self.acak = acak or random.Random()
        self.awal()

    def awal(self, tersambung=True):
        self.tersambung = tersambung                     # alatnya sudah dipilih di PulseView
        self.laju, self.banyak, self.pra = 20e3, 1_000_000, 5
        self.pemicu = {}
        self.nama = {i: f"D{i}" for i in range(8)}
        self.tampil = set(range(8))
        self.pembaca, self.rekaman = [], None
        self.menunggu = False
        self.kursor = None                               # (detik, detik) atau None
        self.berkas = ""                                 # nama .sr yang sedang dibuka

    # --- Merekam ---------------------------------------------------------

    def rekam(self, jalur):
        """jalur: {kanal: Jalur}. True jika terekam, False jika pemicunya belum terpenuhi."""
        self.menunggu = False
        if not self.tersambung or self.berkas:
            return False
        t0 = self.acak.uniform(1.0, 2.0)
        picu = {k: s for k, s in self.pemicu.items() if s}
        if picu:
            # Mulai menunggu sebelum kirimannya, supaya pemicunya tidak jatuh di tengah-tengahnya.
            lama = max((j.periode for j in jalur.values()), default=1.0)
            t = self._cari(jalur, math.floor(t0 / lama) * lama, picu)
            if t is None:
                self.menunggu = True
                return False
            t0 = t
        banyak = self._muat(jalur)
        pra = round(banyak * self.pra / 100) if picu else 0
        t0 -= pra / self.laju
        isi = {i: cuplik(jalur[i], t0, self.laju, banyak) if i in jalur else Kanal() for i in range(8)}
        self.rekaman = Rekaman(self.laju, banyak, isi, pra, bool(picu))
        self.baca()
        return True

    def buka_berkas(self, isi, nama):
        """Rekaman dari berkas .sr menggantikan yang sekarang. isi: berkas_sr.Isi"""
        self.awal()
        self.rekaman, self.berkas = isi.rekaman, nama
        self.nama.update(isi.nama)
        self.tampil = set(isi.nama)

    def _muat(self, jalur):
        """Banyak cuplikan. Rekaman yang sangat panjang dipotong supaya programnya tetap lancar."""
        cepat = max((len(j.tepi) / j.periode for j in jalur.values()), default=0)
        return self.banyak if not cepat else max(
            1000, min(self.banyak, int(PALING_BANYAK_TEPI / cepat * self.laju)))

    def _cari(self, jalur, t0, picu):
        """Saat pertama semua syarat pemicunya terpenuhi bersamaan."""
        lama = 2.2 * max((j.periode for j in jalur.values() if j.tepi), default=0.01)
        banyak = max(10, int(lama * self.laju))
        isi = {i: cuplik(jalur[i], t0, self.laju, banyak) if i in jalur else Kanal() for i in picu}
        calon = {1, *(x for k in isi.values() for x in k.tepi)}
        for i in sorted(calon):
            if i >= 1 and all(self._cocok(isi[k], i, s) for k, s in picu.items()):
                return t0 + i / self.laju
        return None

    @staticmethod
    def _cocok(kanal, i, syarat):
        kini, tadi = kanal.nilai(i), kanal.nilai(i - 1)
        return {"0": not kini, "1": bool(kini), "r": kini > tadi, "f": kini < tadi,
                "e": kini != tadi}[syarat]

    # --- Pembaca protokol ------------------------------------------------

    def tambah_pembaca(self, jenis):
        p = pembaca.Pembaca(jenis)
        self.pembaca.append(p)
        self.baca()
        return p

    def baca(self):
        for p in self.pembaca:
            p.baca(self.rekaman)

    # --- Kursor ----------------------------------------------------------

    @property
    def beda(self):
        """Jarak kedua kursor dalam detik."""
        return abs(self.kursor[1] - self.kursor[0]) if self.kursor else None


def jalur_terpasang(papan, kabel):
    """{kanal: Jalur} yang benar-benar dilihat alatnya. kabel: {0..7: pin, "GND": pin}"""
    hasil, ada_gnd = {}, kabel.get("GND") == "GND"
    for k, pin in kabel.items():
        if k == "GND" or not pin:
            continue
        j = papan.pin[pin]
        if not ada_gnd:
            hasil[k] = derau_untuk(k)
        elif pin == "GND" or j.volt < V_TINGGI:          # tidak pernah mencapai batas tinggi
            hasil[k] = _RENDAH
        else:
            hasil[k] = j
    return hasil


@lru_cache
def derau_untuk(k):
    return derau(k)


class _Rendah:
    """Jalur yang selalu rendah."""
    tepi, periode, volt = (), 1.0, 0.0

    @staticmethod
    def nilai(_):
        return 0

    @staticmethod
    def antara(*_):
        return ()


_RENDAH = _Rendah()
