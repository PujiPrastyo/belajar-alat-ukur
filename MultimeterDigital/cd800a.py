"""Mesin hitung Sanwa CD800a: apa yang tampil di layarnya. Tidak bergantung pada Qt.

Batas ukur, ketelitian, dan hambatan dalamnya mengikuti buku petunjuk alatnya. Yang diukur diringkas
menjadi rangkaian pengganti, sama dengan multimeter analog: lihat Setara di ukur.py.
"""

from dataclasses import dataclass
from math import inf

HITUNGAN = 4000
POSISI = ("OFF", "V", "OHM", "HZ", "MA")                 # searah jarum jam
# Fungsi di tiap posisi sakelar, berganti dengan tombol SELECT (di HZ: tombol Hz/%).
FUNGSI = {"OFF": (), "V": ("DCV", "ACV"), "OHM": ("OHM", "DIODA", "BUNYI", "CAP"),
          "HZ": ("HZ", "DUTY"), "MA": ("DCA", "ACA")}
SEKRING, R_MA, BUNYI_SAMPAI = 0.5, 1.0, 60.0             # 60 Ω: di antara 10 dan 120 Ω
BUKA_OHM, BUKA_DIODA = 0.4, 1.5                          # tegangan ujung probe saat terbuka
LIAR = 0.12e-9                                           # kapasitansi kabel probenya
HZ_PALING_KECIL = 4.0                                    # volt rms supaya frekuensinya terbaca


@dataclass(frozen=True)
class Batas:
    fungsi: str
    penuh: float              # dalam satuan dasar: volt, ampere, ohm, farad, atau hertz
    kali: float               # satuan dasar -> satuan yang tampil
    desimal: int
    satuan: str
    persen: float             # ketelitian: persen dari bacaan, ditambah sekian angka terakhir
    angka: int
    ohm: float = 0.0          # hambatan dalam

    @property
    def nama(self):
        """"400 mV" atau "40 kΩ"."""
        return f"{self.penuh * self.kali:g} {self.satuan}"

    @property
    def langkah(self):
        """Nilai satu angka terakhir, dalam satuan dasar."""
        return 10 ** -self.desimal / self.kali

    def tulis(self, x):
        return f"{x * self.kali:.{self.desimal}f}"

    def galat(self, x):
        """Selisih terbesar yang masih wajar pada bacaan x."""
        return abs(x) * self.persen / 100 + self.angka * self.langkah


def _daftar(fungsi, *isi):
    return tuple(Batas(fungsi, *x) for x in isi)


BATAS = {
    "DCV": _daftar("DCV", (0.4, 1e3, 1, "mV", 0.7, 3, 1e8), (4.0, 1, 3, "V", 1.1, 3, 11e6),
                   (40.0, 1, 2, "V", 1.1, 3, 1e7), (400.0, 1, 1, "V", 1.1, 3, 1e7),
                   (600.0, 1, 0, "V", 1.1, 3, 1e7)),
    "ACV": _daftar("ACV", (4.0, 1, 3, "V", 1.6, 9, 11e6), (40.0, 1, 2, "V", 1.6, 5, 1e7),
                   (400.0, 1, 1, "V", 1.6, 5, 1e7), (600.0, 1, 0, "V", 1.6, 5, 1e7)),
    "OHM": _daftar("OHM", (400.0, 1, 1, "Ω", 1.5, 5), (4e3, 1e-3, 3, "kΩ", 1.2, 5),
                   (4e4, 1e-3, 2, "kΩ", 1.2, 5), (4e5, 1e-3, 1, "kΩ", 1.2, 5),
                   (4e6, 1e-6, 3, "MΩ", 2.0, 3), (4e7, 1e-6, 2, "MΩ", 4.0, 3)),
    "CAP": _daftar("CAP", (5e-8, 1e9, 2, "nF", 5.0, 10), (5e-7, 1e9, 1, "nF", 5.0, 10),
                   (5e-6, 1e6, 3, "µF", 5.0, 10), (5e-5, 1e6, 2, "µF", 5.0, 10),
                   (1e-4, 1e6, 1, "µF", 5.0, 10)),
    "HZ": _daftar("HZ", (5.0, 1, 3, "Hz", 0.5, 3), (50.0, 1, 2, "Hz", 0.5, 3),
                  (500.0, 1, 1, "Hz", 0.5, 3), (5e3, 1e-3, 3, "kHz", 0.5, 3),
                  (5e4, 1e-3, 2, "kHz", 0.5, 3), (1e5, 1e-3, 1, "kHz", 0.5, 3)),
    "DUTY": _daftar("DUTY", (100.0, 1, 1, "%", 0.5, 5)),
    "DCA": _daftar("DCA", (0.04, 1e3, 2, "mA", 2.2, 5, R_MA), (0.4, 1e3, 1, "mA", 2.2, 5, R_MA)),
    "ACA": _daftar("ACA", (0.04, 1e3, 2, "mA", 2.8, 5, R_MA), (0.4, 1e3, 1, "mA", 2.8, 5, R_MA)),
    "DIODA": _daftar("DIODA", (4.0, 1, 3, "V", 1.1, 3)),
    "BUNYI": _daftar("BUNYI", (400.0, 1, 1, "Ω", 1.5, 5)),
}
BISA_MANUAL = ("DCV", "ACV", "OHM", "DCA", "ACA")
NAMA = {"DCV": "tegangan DC", "ACV": "tegangan AC", "OHM": "hambatan", "DIODA": "uji dioda",
        "BUNYI": "uji sambungan", "CAP": "kapasitansi", "HZ": "frekuensi", "DUTY": "duty cycle",
        "DCA": "arus DC", "ACA": "arus AC"}


@dataclass(frozen=True)
class Bacaan:
    """Isi layar saat ini.

    kode: off      sakelar di OFF, atau alatnya tidur
          lepas    probe belum menyentuh dua titik
          pas      angkanya bisa dipakai
          ol       melebihi batas ukurnya, atau tidak tersambung
          kecil    sinyalnya terlalu kecil untuk frekuensi
          fungsi   fungsinya tidak cocok dengan yang diukur
          bahaya   ada tegangan saat mengukur hambatan, atau arus langsung ke sumber
          putus    sekring baru saja putus
          sekring  sekring sudah putus, arus tidak terbaca
    """
    kode: str
    angka: str = ""           # yang tertulis di layar, termasuk tanda minusnya
    satuan: str = ""
    nilai: float = None       # menurut layarnya, dalam satuan dasar
    batas: Batas = None
    bunyi: bool = False
    jenis: str = ""           # untuk kode "fungsi": fungsi yang seharusnya
    relatif: bool = False


class Cd800a:
    """Sakelar, tombol, dan layarnya."""

    def __init__(self):
        self.posisi = "OFF"
        self.sekring = True
        self.baterai_lemah = False
        self.tidur = False
        self.kabel_putus = False
        self._mulai()

    def _mulai(self):
        self.pilihan = 0                     # urutan di FUNGSI
        self.hz = 0                          # di V dan mA: 0 biasa, 1 Hz, 2 duty
        self.manual = None                   # nomor batas ukur, None jika otomatis
        self.acuan = None                    # REL: nilai yang dianggap nol
        self.tahan = None                    # HOLD: Bacaan yang dibekukan

    # --- Tombol ----------------------------------------------------------

    @property
    def fungsi(self):
        """Yang sedang diukur, atau "" saat OFF."""
        if self.posisi == "OFF" or self.tidur:
            return ""
        if self.hz and self.posisi in ("V", "MA"):
            return ("HZ", "DUTY")[self.hz - 1]
        return FUNGSI[self.posisi][self.pilihan]

    @property
    def dasar(self):
        """Fungsi menurut sakelar dan SELECT, walaupun layarnya sedang menampilkan Hz."""
        return FUNGSI[self.posisi][self.pilihan] if self.posisi != "OFF" else ""

    def putar(self, posisi):
        """Memutar sakelar mengembalikan semua tombolnya ke awal, dan membangunkan alatnya."""
        if posisi != self.posisi:
            self.posisi, self.tidur = posisi, False
            self._mulai()

    def tekan(self, nama, bacaan=None):
        """nama: SELECT, RANGE, RANGE_LAMA (ditahan), REL, HOLD, atau HZ. bacaan: isi layarnya."""
        if self.posisi == "OFF":
            return False
        if self.tidur:                       # tombol apa pun membangunkannya
            self.tidur = False
            return True
        if nama == "HOLD":
            if self.fungsi in ("HZ", "DUTY"):
                return False
            self.tahan = None if self.tahan else bacaan
            return True
        if self.tahan:                       # layar yang dibekukan tidak menerima tombol lain
            return False
        if nama == "SELECT" and self.posisi != "HZ":
            self.pilihan = (self.pilihan + 1) % len(FUNGSI[self.posisi])
            self.hz, self.manual, self.acuan = 0, None, None
        elif nama == "HZ" and self.posisi != "OHM":
            if self.posisi == "HZ":
                self.pilihan = 1 - self.pilihan
            else:
                self.hz = (self.hz + 1) % 3
            self.manual = self.acuan = None
        elif nama == "RANGE" and self.fungsi in BISA_MANUAL:
            daftar = BATAS[self.fungsi]
            if self.manual is None:          # mulai dari batas yang sedang dipakai
                kini = bacaan.batas if bacaan is not None else None
                self.manual = daftar.index(kini) if kini in daftar else 0
            else:
                self.manual = (self.manual + 1) % len(daftar)
            self.acuan = None
        elif nama == "RANGE_LAMA" and self.manual is not None:
            self.manual = self.acuan = None
        elif nama == "REL" and self.fungsi and self.fungsi not in ("HZ", "DUTY"):
            if self.acuan is not None:
                self.acuan = None
            elif bacaan is not None and bacaan.nilai is not None:
                self.acuan = bacaan.nilai
            else:
                return False
        else:
            return False
        return True

    # --- Mengukur --------------------------------------------------------

    def ukur(self, s, frek=50.0, duty=50.0, geser=0):
        """s: Setara, atau None jika probe belum tersambung. geser: angka terakhir yang goyang."""
        if self.posisi == "OFF" or self.tidur:
            return Bacaan("off")
        if self.tahan:
            return self.tahan
        if self.kabel_putus:
            s = None
        fungsi = self.fungsi
        if fungsi in ("DCA", "ACA") or self.posisi == "MA":
            return self._arus(s, fungsi, frek, duty, geser)
        if fungsi in ("HZ", "DUTY"):
            return self._frekuensi(s, fungsi, frek, duty)
        if fungsi in ("DCV", "ACV"):
            return self._volt(s, fungsi, geser)
        if s is not None and (abs(s.dc) > 0.05 or s.ac > 0.05):
            return Bacaan("bahaya", "OL", BATAS[fungsi][0].satuan, batas=BATAS[fungsi][0],
                          jenis="ACV" if s.ac else "DCV")
        return {"OHM": self._ohm, "BUNYI": self._bunyi, "DIODA": self._dioda,
                "CAP": self._kapasitor}[fungsi](s, geser)

    def _batas(self, fungsi, x):
        """Batas manualnya, atau yang paling kecil yang masih memuat x."""
        daftar = BATAS[fungsi]
        if self.manual is not None:
            return daftar[self.manual]
        return next((b for b in daftar if abs(x) < b.penuh * (1 - 1e-9)), daftar[-1])

    def _tampil(self, fungsi, x, geser=0, **lain):
        """Bacaan biasa: dibulatkan ke angka terakhir, dan OL jika terlalu besar."""
        b = self._batas(fungsi, x)
        if self.acuan is not None:
            x -= self.acuan
        # Batas 600 V tidak pernah menampilkan OL; yang lain sampai seluruh angkanya habis.
        if b.satuan != "V" or b.penuh != 600:
            if abs(x) >= b.penuh:
                return Bacaan("ol", "OL", b.satuan, batas=b, relatif=self.acuan is not None, **lain)
        langkah = b.langkah
        nilai = (round(x / langkah) + geser) * langkah
        teks = b.tulis(nilai)
        if float(teks) == 0:
            teks = b.tulis(0.0)
        return Bacaan("pas", teks, b.satuan, nilai, b, relatif=self.acuan is not None, **lain)

    def _volt(self, s, fungsi, geser):
        if s is None:                        # ujungnya menggantung: beberapa angka saja
            b = self._batas(fungsi, 0.0)
            sisa = 6 if fungsi == "ACV" and b.penuh == 4.0 else 0
            return Bacaan("lepas", b.tulis((sisa + geser) * b.langkah if sisa else 0.0), b.satuan,
                          batas=b)
        x = s.dc if fungsi == "DCV" else s.ac
        if s.r == inf:
            x = 0.0
        elif x:
            x *= (ohm := self._batas(fungsi, x).ohm) / (ohm + s.r)
        if not x and (s.dc or s.ac):         # AC di posisi DC terbaca nol, begitu juga sebaliknya
            b = self._batas(fungsi, 0.0)
            return Bacaan("fungsi", b.tulis(0.0), b.satuan, 0.0, b, jenis="ACV" if s.ac else "DCV")
        return self._tampil(fungsi, x, geser if x else 0)

    def _arus(self, s, fungsi, frek, duty, geser):
        ac = self.dasar == "ACA"
        if not self.sekring:
            b = self._batas(self.dasar, 0.0)
            return Bacaan("sekring", b.tulis(0.0), b.satuan, batas=b)
        if s is None:
            b = self._batas(self.dasar, 0.0)
            return Bacaan("lepas", b.tulis(0.0), b.satuan, batas=b)
        volt = s.ac if ac else s.dc
        total = 0.0 if s.r == inf else (abs(s.dc) + s.ac) / (s.r + R_MA)
        if total > SEKRING:
            self.sekring = False
            b = BATAS[self.dasar][-1]
            return Bacaan("putus", "OL", b.satuan, batas=b)
        x = 0.0 if s.r == inf else volt / (s.r + R_MA)
        if fungsi in ("HZ", "DUTY"):
            return self._frekuensi(s, fungsi, frek, duty) if ac else Bacaan("kecil", "0.000", "Hz")
        if not x and total > 1e-6:
            b = self._batas(fungsi, 0.0)
            return Bacaan("fungsi", b.tulis(0.0), b.satuan, 0.0, b, jenis="ACA" if s.ac else "DCA")
        return self._tampil(fungsi, x, geser if x else 0)

    def _frekuensi(self, s, fungsi, frek, duty):
        daftar = BATAS[fungsi]
        if s is None or s.ac < HZ_PALING_KECIL or s.r == inf:
            return Bacaan("lepas" if s is None else "kecil", daftar[0].tulis(0.0), daftar[0].satuan,
                          batas=daftar[0])
        return self._tampil(fungsi, frek if fungsi == "HZ" else duty)

    def _ohm(self, s, geser):
        b = BATAS["OHM"][self.manual if self.manual is not None else -1]
        # Tegangan ujungnya cuma 0,4 V, jadi dioda tidak ikut menghantar.
        if s is None or s.r == inf or s.jatuh >= BUKA_OHM or s.kapasitas:
            return Bacaan("lepas" if s is None else "ol", "OL", b.satuan, batas=b)
        return self._tampil("OHM", s.r, geser if s.r > 1 else 0)

    def _bunyi(self, s, geser):
        b = BATAS["BUNYI"][0]
        if s is None or s.r >= b.penuh or s.jatuh >= BUKA_OHM or s.kapasitas:
            return Bacaan("lepas" if s is None else "ol", "OL", b.satuan, batas=b)
        return self._tampil("BUNYI", s.r, bunyi=s.r <= BUNYI_SAMPAI)

    def _dioda(self, s, geser):
        b = BATAS["DIODA"][0]
        if s is None or s.r == inf or s.jatuh >= BUKA_DIODA or s.kapasitas:
            return Bacaan("lepas" if s is None else "ol", "OL", b.satuan, batas=b)
        # Arus ujinya sekitar 0,4 mA lewat hambatan di dalam alat.
        volt = s.jatuh + (BUKA_DIODA - s.jatuh) * s.r / (s.r + 2200.0)
        return self._tampil("DIODA", volt, geser if s.jatuh else 0)

    def _kapasitor(self, s, geser):
        farad = LIAR + (s.kapasitas if s is not None else 0.0)
        if s is not None and not s.kapasitas and s.r < 1e6:
            return Bacaan("ol", "OL", "µF", batas=BATAS["CAP"][-1])      # korslet atau resistor
        if s is None and self.acuan is None:
            b = BATAS["CAP"][0]
            return Bacaan("lepas", b.tulis(farad), b.satuan, farad, b)
        return self._tampil("CAP", farad)
