"""Rangkaian untuk belajar menaruh klip ground.

        sumber(+) -A- R1 -B- R2 -C- sumber(-)

Klip hitam kedua probe terhubung ke tanah lewat kabel listrik osiloskop. Titik
yang dijepit ikut menjadi 0 V, dan dua titik yang dijepit menjadi tersambung.
"""

import math

from sinyal import DUA_PI, Gelombang, Sumber

BAIK, KORSLET, UBAH, MENGAMBANG, BAHAYA = "baik", "korslet", "ubah", "mengambang", "bahaya"


class RangkaianKlip(Sumber):
    titik = ("A", "B", "C")
    derau = hambatan = (0.0, 0.0, 0.0)
    JENIS = {
        "baterai": ("Rangkaian baterai", "Baterai tidak terhubung ke tanah, jadi rangkaiannya "
                                         "mengambang."),
        "bumi": ("Catu daya dengan ground", "Kutub minus (C) catu daya ini sudah terhubung ke "
                                            "tanah lewat steker tiga kakinya."),
        "pln": ("Rangkaian di listrik PLN", "A fasa 220 V, C netral. Hanya simulasi: jangan "
                                            "pernah dicoba di alat asli."),
    }

    def __init__(self, jenis="bumi"):
        self.jenis = jenis
        self.nama, self.keterangan = self.JENIS[jenis]
        self.klip = [None, None]   # titik yang dijepit klip tiap kanal: 0, 1, 2, atau None
        self.g = (Gelombang("sinus", 50, 622) if jenis == "pln"
                  else Gelombang("kotak", 1000, 10, 5))
        self.rendah = self.tinggi = self.g.frek

    def _ke_tanah(self):
        """Titik-titik yang tersambung ke tanah."""
        return {k for k in self.klip if k is not None} | ({2} if self.jenis != "baterai" else set())

    def _bagian(self):
        """Tegangan A, B, C terhadap tanah, dibagi tegangan sumber. None = mengambang."""
        tanah = self._ke_tanah()
        if not tanah:
            return None
        if {0, 2} <= tanah:
            return 0.0, 0.0, 0.0
        if {1, 2} <= tanah:
            return 1.0, 0.0, 0.0       # R2 terhubung singkat
        if {0, 1} <= tanah:
            return 0.0, 0.0, -1.0      # R1 terhubung singkat
        pusat = (1.0, 0.5, 0.0)[next(iter(tanah))]
        return 1.0 - pusat, 0.5 - pusat, -pusat

    @property
    def keadaan(self):
        tanah = self._ke_tanah()
        if {0, 2} <= tanah:
            return KORSLET
        if self.jenis == "pln" and any(k is not None for k in self.klip):
            return BAHAYA
        if len(tanah) > 1:
            return UBAH
        return BAIK if tanah else MENGAMBANG

    def penjelasan(self):
        """(status, kalimat) untuk ditampilkan di panel."""
        huruf = [self.titik[k] for k in self.klip if k is not None]
        if self.keadaan == KORSLET and self.jenis == "baterai":
            return "salah", ("Korslet! Kedua klip saling terhubung di dalam osiloskop, jadi A dan "
                             "C tersambung langsung. Arus besar mengalir lewat kabel klip.")
        if self.keadaan == KORSLET:
            return "salah", (f"Korslet! Klip di {'A' if 'A' in huruf else huruf[0]} menyambung A "
                             "langsung ke tanah. Arus besar mengalir lewat kabel klip.")
        if self.keadaan == BAHAYA:
            return "salah", ("Berbahaya! Klip tidak boleh menyentuh rangkaian PLN, bahkan di "
                             "netral. Lepaskan klipnya.")
        if self.keadaan == UBAH:
            hilang = "R2" if {1, 2} <= self._ke_tanah() else "R1"
            return "salah", (f"Klipnya menghubungkan dua titik lewat ground, sehingga {hilang} "
                             "terhubung singkat. Rangkaiannya berubah, jadi hasilnya salah.")
        if self.keadaan == MENGAMBANG:
            return "hampir", ("Belum ada klip yang terpasang. Tanpa titik acuan, layar hanya "
                              "menangkap dengung.")
        if self.jenis == "pln":
            return "", "Klip belum menyentuh apa pun. Biarkan begitu."
        if not huruf:
            return "tepat", "Aman. C sudah menjadi 0 V lewat ground catu dayanya."
        return "tepat", f"Aman. Titik {huruf[0]} menjadi 0 V, semua tegangan dihitung dari sana."

    def volt(self, k, t, tr=0.0):
        bagian = self._bagian()
        if bagian is None:
            return 0.4 * math.sin(DUA_PI * 50 * t)
        return bagian[k] * self.g.nilai(t, max(tr, 5e-8))

    def lambat(self, k, t, tau):
        bagian = self._bagian()
        return self.volt(k, t) if bagian is None else bagian[k] * self.g.lambat(t, tau)

    def rata(self, k):
        bagian = self._bagian()
        return 0.0 if bagian is None else bagian[k] * self.g.rata()

    def frekuensi(self, k):
        bagian = self._bagian()
        if bagian is None:
            return 50.0
        return self.g.frek if bagian[k] else None


# Tebakan: (jenis rangkaian, klip CH1, klip CH2, jawaban).
AMAN, RUSAK, BERUBAH = "Aman", "Korslet", "Rangkaiannya berubah"
TEBAKAN = [
    ("bumi", 2, None, AMAN), ("bumi", 2, 2, AMAN), ("bumi", 0, None, RUSAK),
    ("bumi", 1, None, BERUBAH), ("bumi", 2, 1, BERUBAH), ("bumi", 0, 2, RUSAK),
    ("baterai", 1, None, AMAN), ("baterai", 0, None, AMAN), ("baterai", 2, None, AMAN),
    ("baterai", 1, 1, AMAN), ("baterai", 1, 2, BERUBAH), ("baterai", 0, 1, BERUBAH),
    ("baterai", 0, 2, RUSAK),
]


def jawaban_tebakan(jenis, satu, dua):
    r = RangkaianKlip(jenis)
    r.klip = [satu, dua]
    return {KORSLET: RUSAK, UBAH: BERUBAH}.get(r.keadaan, AMAN)
