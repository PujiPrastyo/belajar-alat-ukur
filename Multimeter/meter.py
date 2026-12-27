"""Data multimeter: batas ukur, bentuk skala, dan cara menulis atau membaca angka.

File ini tidak berisi tampilan sama sekali, jadi mudah diuji (lihat uji.py).
Baris skala dan pengalinya mengikuti tabel SCALE READING di buku manual. Letak
garis diukur dari gambar papan skala di buku manual itu.

Posisi jarum selalu ditulis sebagai pecahan:
    0.0 = jarum diam di ujung kiri
    1.0 = jarum penuh di ujung kanan
"""

import math
import re
from dataclasses import dataclass

# Angka di tengah skala ohm (buku manual: "Center value 20 ohm").
OHM_TENGAH = 20


# --- Bentuk setiap skala -------------------------------------------------

def _deret(awal, akhir, langkah):
    return [round(awal + i * langkah, 4) for i in range(round((akhir - awal) / langkah) + 1)]


# Angka yang tertulis pada tiap baris skala.
TERTULIS = {
    "OHM": [0, 1, 2, 5, 10, 20, 30, 50, 100, 200, 500, 1000, 2000],
    "V250": _deret(0, 250, 50), "V50": _deret(0, 50, 10), "V10": _deret(0, 10, 2),
    "AC10": _deret(0, 10, 2),
    "C": [0, 0.01, 0.05, 0.1, 0.2, 0.5, 1, 5, 10],
    "N25": _deret(-25, 25, 5), "N5": _deret(-5, 5, 1),
    "LI": [0, 5, 10, 15], "LV": [0, 1, 2, 3],
    "HFE": [0, 50, 100, 200, 500, 1000],
    "DB": [-10, 0, 10, 15, 20, 22],
}

# Semua garis pada tiap baris skala, termasuk yang tertulis angkanya.
GARIS = {
    "OHM": (_deret(0, 2, 0.2) + _deret(2.5, 10, 0.5) + _deret(11, 20, 1) + _deret(22, 50, 2)
            + _deret(55, 100, 5) + _deret(120, 200, 20) + [250, 300, 400, 500, 1000, 2000]),
    "V250": _deret(0, 250, 5), "V50": _deret(0, 50, 1), "V10": _deret(0, 10, 0.2),
    "AC10": _deret(0, 10, 0.2),
    "C": (_deret(0, 0.1, 0.01) + _deret(0.15, 0.5, 0.05) + _deret(0.6, 1, 0.1)
          + [1.5, 2, 2.5] + _deret(3, 10, 1)),
    "N25": _deret(-25, 25, 1), "N5": _deret(-5, 5, 0.2),
    "LI": _deret(0, 15, 0.5), "LV": _deret(0, 3, 0.1),
    "HFE": (_deret(0, 100, 10) + _deret(120, 300, 20) + _deret(350, 500, 50)
            + _deret(600, 1000, 100)),
    "DB": [-10] + _deret(0, 10, 2) + _deret(11, 22, 1),
}

# Skala yang tidak punya rumus sederhana: (angka, posisi) hasil pengukuran gambar.
_TABEL = {
    "AC10": [(0, 0), (1, 0.0728), (2, 0.1716), (3, 0.2747), (4, 0.3762), (5, 0.4799),
             (6, 0.5843), (7, 0.6888), (8, 0.7928), (9, 0.896), (10, 1)],
    "C": [(0, 0), (0.01, 0.049), (0.02, 0.096), (0.03, 0.136), (0.04, 0.17), (0.05, 0.198),
          (0.06, 0.222), (0.07, 0.244), (0.08, 0.264), (0.09, 0.284), (0.1, 0.304),
          (0.15, 0.372), (0.2, 0.424), (0.25, 0.466), (0.3, 0.504), (0.35, 0.536),
          (0.4, 0.562), (0.45, 0.584), (0.5, 0.604), (0.6, 0.636), (0.7, 0.664),
          (0.8, 0.689), (0.9, 0.711), (1, 0.732), (1.5, 0.783), (2, 0.816), (2.5, 0.84),
          (3, 0.86), (4, 0.886), (5, 0.904), (6, 0.918), (7, 0.926), (8, 0.935), (9, 0.944),
          (10, 0.951)],
    "HFE": [(0, 0), (10, 0.0586), (20, 0.1145), (30, 0.1596), (40, 0.1992), (50, 0.2337),
            (60, 0.2655), (70, 0.2944), (80, 0.3204), (90, 0.3448), (100, 0.3657),
            (120, 0.3999), (140, 0.4305), (160, 0.4553), (180, 0.4776), (200, 0.4998),
            (240, 0.5349), (300, 0.5744), (350, 0.5943), (400, 0.6133), (450, 0.6275),
            (500, 0.6432), (600, 0.6667), (700, 0.6858), (800, 0.6992), (900, 0.7144),
            (1000, 0.7272)],
}


def _sisip(tabel, x, dari=0, ke=1):
    """Interpolasi lurus di antara titik tabel; di luar tabel, garisnya diteruskan."""
    i = 1
    while i < len(tabel) - 1 and x > tabel[i][dari]:
        i += 1
    a, b = tabel[i - 1], tabel[i]
    return a[ke] + (x - a[dari]) * (b[ke] - a[ke]) / (b[dari] - a[dari])


def posisi_angka(baris, angka):
    """Posisi jarum yang menunjuk angka tertentu pada sebuah baris skala."""
    if baris == "OHM":
        return OHM_TENGAH / (OHM_TENGAH + angka)  # terbalik: 0 ohm di kanan
    if baris in ("N25", "N5"):
        return 0.5 + angka / (2 * int(baris[1:]))
    if baris == "LI":
        return angka / 15
    if baris == "LV":
        return 1 - angka / 3
    if baris == "DB":  # 0 dB = 0,775 V, dibaca lewat garis AC10V
        return posisi_angka("AC10", 0.775 * 10 ** (angka / 20))
    if baris in _TABEL:
        return _sisip(_TABEL[baris], angka)
    return angka / TERTULIS[baris][-1]


def angka_di(baris, posisi):
    """Kebalikan posisi_angka: angka yang ditunjuk jarum pada sebuah baris skala."""
    if baris == "OHM":
        return OHM_TENGAH / max(posisi, 1e-9) - OHM_TENGAH
    if baris in ("N25", "N5"):
        return (posisi - 0.5) * 2 * int(baris[1:])
    if baris == "LI":
        return posisi * 15
    if baris == "LV":
        return 3 * (1 - posisi)
    if baris == "DB":
        return 20 * math.log10(max(angka_di("AC10", posisi), 1e-3) / 0.775)
    if baris in _TABEL:
        return _sisip(_TABEL[baris], posisi, dari=1, ke=0)
    return posisi * TERTULIS[baris][-1]


# --- Batas ukur ----------------------------------------------------------

_BASIS = {"mA": 1e-3, "µA": 1e-6, "µF": 1e-6}
_NAMA_BARIS = {
    "OHM": "skala Ω paling atas (0 ada di kanan)",
    "AC10": "garis merah muda AC10V dengan angka 0–10",
    "C": "skala C(µF), tepat di bawah AC10V",
    "N25": "skala merah ±DCV, angka di atasnya (−25 sampai +25)",
    "N5": "skala merah ±DCV, angka di bawahnya (−5 sampai +5)",
    "LI": "skala LI, angka 0–15",
    "LV": "skala LV, angka 3–0 (0 ada di kanan)",
    "HFE": "skala hFE",
    "DB": "skala dB paling bawah",
}


@dataclass(frozen=True)
class BatasUkur:
    fungsi: str         # kunci di BACA: "DCV", "ACV", "OHM", ...
    nilai: float        # nilai saat jarum penuh; untuk OHM: pengali (1, 10, ...)
    label: str          # tulisan pada sakelar
    baris: str          # baris skala yang dibaca, kunci di TERTULIS
    satuan: str = "V"
    batas_atas: float = 0  # diisi jika nilai terbesar lebih kecil dari skala penuh
    faktor: float = 1.0    # angka pada skala x faktor = hasil pengukuran
    tambah: float = 0.0    # khusus dB: ditambahkan, bukan dikalikan

    @property
    def maks(self):
        return self.batas_atas or self.nilai

    @property
    def basis(self):
        """1 mA = 0.001 A, jadi basis untuk mA adalah 0.001."""
        return _BASIS.get(self.satuan, 1)

    @property
    def nama(self):
        """Posisi sakelarnya, misalnya 'DCV 10' atau 'Ω ×1'."""
        awalan = {"OHM": "Ω ", "LI": "Ω ", "LV": "Ω ", "HFE": "Ω ", "DB": "ACV ",
                  "NULL": "DCV ", "CAP": ""}.get(self.fungsi, self.fungsi + " ")
        return awalan + self.label

    @property
    def nama_baris(self):
        return _NAMA_BARIS.get(self.baris, f"baris 0–{self.baris[1:]}")


DCV = [
    BatasUkur("DCV", 0.1, "0,1", "V10", faktor=0.01),
    BatasUkur("DCV", 0.25, "0,25", "V250", faktor=0.001),
    BatasUkur("DCV", 2.5, "2,5", "V250", faktor=0.01),
    BatasUkur("DCV", 10, "10", "V10"),
    BatasUkur("DCV", 50, "50", "V50"),
    BatasUkur("DCV", 250, "250", "V250"),
    BatasUkur("DCV", 1000, "1000", "V10", faktor=100),
]

# ACV 750 dibaca di baris 0-10 dikali 100: jarum penuh berarti 1000 V, tetapi
# tegangan yang diizinkan hanya sampai 750 V.
ACV = [
    BatasUkur("ACV", 10, "10", "AC10"),
    BatasUkur("ACV", 50, "50", "V50"),
    BatasUkur("ACV", 250, "250", "V250"),
    BatasUkur("ACV", 1000, "750", "V10", batas_atas=750, faktor=100),
]

DCA = [
    BatasUkur("DCA", 50, "50µ", "V50", "µA"),
    BatasUkur("DCA", 2.5, "2,5m", "V250", "mA", faktor=0.01),
    BatasUkur("DCA", 25, "25m", "V250", "mA", faktor=0.1),
    BatasUkur("DCA", 250, "0,25", "V250", "mA"),
]

OHM = [BatasUkur("OHM", kali, label, "OHM", "Ω", faktor=kali)
       for kali, label in ((1, "×1"), (10, "×10"), (100, "×100"), (1000, "×1k"),
                           (100000, "×100k"))]

NULL = [BatasUkur("NULL", 5, "±5", "N5"), BatasUkur("NULL", 25, "±25", "N25")]

CAP = [BatasUkur("CAP", 10, "C(µF)", "C", "µF")]

# Empat skala berikut dibaca pada posisi sakelar milik fungsi lain.
LI = [BatasUkur("LI", penuh, label, "LI", satuan, faktor=kali)
      for penuh, label, satuan, kali in (
          (150, "×1", "mA", 10), (15, "×10", "mA", 1), (1.5, "×100", "mA", 0.1),
          (150, "×1k", "µA", 10), (1.5, "×100k", "µA", 0.1))]
LV = [BatasUkur("LV", 3, "×10", "LV")]
HFE = [BatasUkur("HFE", 1000, "×10", "HFE", "")]
DB = [BatasUkur("DB", 22 + tambah, label, "DB", "dB", tambah=tambah)
      for label, tambah in (("10", 0), ("50", 14), ("250", 28), ("750", 40))]

# Fungsi yang benar-benar bisa dipakai mengukur di simulator.
SEMUA = {"DCV": DCV, "ACV": ACV, "DCA": DCA, "OHM": OHM, "NULL": NULL, "CAP": CAP}
# Semua skala yang bisa dilatih membacanya.
BACA = {**SEMUA, "LI": LI, "LV": LV, "DB": DB, "HFE": HFE}
DASAR = ("DCV", "ACV", "DCA", "OHM")

# Urutan posisi sakelar searah jarum jam, mulai dari atas: (tulisan, batas ukur).
POSISI_SAKELAR = [
    ("±25", NULL[1]), ("±5", NULL[0]),
    ("750", ACV[3]), ("250", ACV[2]), ("50", ACV[1]), ("10", ACV[0]),
    ("C(µF)", OHM[4]), ("OFF", None),
    ("×1k", OHM[3]), ("×100", OHM[2]), ("×10", OHM[1]), ("×1", OHM[0]),
    ("0,25", DCA[3]), ("25m", DCA[2]), ("2,5m", DCA[1]),
    ("0,1", DCV[0]), ("0,25", DCV[1]), ("2,5", DCV[2]), ("10", DCV[3]),
    ("50", DCV[4]), ("250", DCV[5]), ("1000", DCV[6]),
]
INDEKS_OFF = 7

# Dua posisi melayani dua fungsi, tergantung apa yang sedang diukur.
_BERSAMA = {6: CAP[0], 15: DCA[0]}
INDEKS_C, INDEKS_50U = 6, 15


def batas_di(indeks, fungsi=None):
    """Batas ukur pada sebuah posisi sakelar, untuk benda dengan fungsi tertentu."""
    lain = _BERSAMA.get(indeks)
    if lain and lain.fungsi == fungsi:
        return lain
    return POSISI_SAKELAR[indeks][1]


def indeks_dari(batas):
    for i, b in _BERSAMA.items():
        if b == batas:
            return i
    fungsi = {"LI": "OHM", "LV": "OHM", "HFE": "OHM", "DB": "ACV"}.get(batas.fungsi,
                                                                      batas.fungsi)
    return next(i for i, (_, b) in enumerate(POSISI_SAKELAR)
                if b and (b.fungsi, b.label) == (fungsi, batas.label))


def angka_pada_skala(batas, nilai):
    """Angka yang ditunjuk jarum pada skala, sebelum dikalikan atau ditambah."""
    return nilai / batas.faktor - batas.tambah


def dari_angka(batas, angka):
    """Kebalikannya: angka pada skala menjadi hasil pengukuran."""
    return (angka + batas.tambah) * batas.faktor


def nilai_di(batas, posisi):
    """Hasil pengukuran yang ditunjukkan jarum pada posisi tertentu."""
    return dari_angka(batas, angka_di(batas.baris, posisi))


def posisi_jarum(batas, nilai):
    """Posisi jarum untuk nilai dalam satuan batas itu. > 1 = melebihi batas."""
    return posisi_angka(batas.baris, angka_pada_skala(batas, nilai))


def saran_batas(fungsi, nilai):
    """Batas ukur paling enak dibaca. nilai dalam V, A, Ω, atau F."""
    if fungsi == "OHM":
        # Pilih yang jarumnya paling dekat ke tengah.
        return min(OHM, key=lambda b: abs(posisi_jarum(b, nilai) - 0.5))
    # Batas terkecil yang masih lebih besar dari nilainya.
    return next((b for b in SEMUA[fungsi] if abs(nilai) <= b.maks * b.basis * 1.000001), None)


def batas_cocok(batas, fungsi, nilai):
    """Apakah pilihan ini layak dipakai untuk mengukur nilai tersebut?"""
    if batas is None or batas.fungsi != fungsi:
        return False
    if batas == saran_batas(fungsi, nilai):
        return True
    # Untuk ohm, jarum di sekitar tengah busur masih mudah dibaca.
    return fungsi == "OHM" and 0.25 <= posisi_jarum(batas, nilai) <= 0.8


# --- Menulis dan membaca angka -------------------------------------------

def bulatkan(x, angka=3):
    """Membulatkan ke sejumlah angka penting: 8.9743 -> 8.97"""
    return float(f"{x:.{angka}g}")


def tulis_angka(x):
    """1.5 -> '1,5' (koma desimal, tanpa nol berlebih)."""
    teks = f"{x:.4f}".rstrip("0").rstrip(".").replace(".", ",").replace("-", "−")
    return "0" if teks == "−0" else teks


def tulis_nilai(nilai, satuan):
    """1500, 'Ω' -> '1,5 kΩ'; 0.015, 'A' -> '15 mA'"""
    if satuan == "Ω":
        for batas, awalan in ((1e6, "M"), (1e3, "k")):
            if nilai >= batas:
                return f"{tulis_angka(nilai / batas)} {awalan}Ω"
    if satuan == "A":
        if nilai < 1e-3:
            return f"{tulis_angka(nilai * 1e6)} µA"
        if nilai < 1:
            return f"{tulis_angka(nilai * 1e3)} mA"
    if satuan == "F":
        return f"{tulis_angka(nilai * 1e6)} µF"
    return f"{tulis_angka(nilai)} {satuan}".rstrip()


_WARNA_ANGKA = ("hitam", "cokelat", "merah", "jingga", "kuning",
                "hijau", "biru", "ungu", "abu-abu", "putih")


def gelang_resistor(ohm):
    """Kode warna resistor: 4 gelang, atau 5 gelang jika perlu tiga angka.

    2200 -> ['merah', 'merah', 'merah', 'emas']. Daftar kosong jika nilainya
    di luar jangkauan kode warna.
    """
    if ohm <= 0:
        return ["hitam"]  # jumper 0 ohm
    for jumlah in (2, 3):
        pangkat = math.floor(math.log10(ohm)) - (jumlah - 1)
        angka = round(ohm / 10 ** pangkat)
        if angka == 10 ** jumlah:
            angka, pangkat = angka // 10, pangkat + 1
        if math.isclose(angka * 10 ** pangkat, ohm, rel_tol=1e-6):
            break
    if not -2 <= pangkat <= 9:
        return []
    pengali = {-1: "emas", -2: "perak"}.get(pangkat) or _WARNA_ANGKA[pangkat]
    return [_WARNA_ANGKA[int(a)] for a in str(angka)] + [pengali, "emas"]


_POLA = re.compile(r"(\d+(?:[.,]\d*)?|[.,]\d+)\s*([kKmMuµμ]?)\s*"
                   r"((?i:vac|vdc|volt|v|ohm|ω|a|farad|f|db))?")
_AWALAN = {"": 1, "k": 1e3, "K": 1e3, "m": 1e-3, "M": 1e6, "u": 1e-6, "µ": 1e-6, "μ": 1e-6}
_SATUAN = {"vac": "VAC", "vdc": "V", "volt": "V", "v": "V", "ohm": "Ω", "ω": "Ω", "a": "A",
           "farad": "F", "f": "F", "db": "dB"}


def _urai(teks):
    cocok = _POLA.fullmatch(teks.strip().replace("\u2126", "Ω"))
    if not cocok:
        raise ValueError(f"Bukan angka: {teks!r}")
    angka, awalan, satuan = cocok.groups()
    nilai = float(angka.replace(",", ".")) * _AWALAN[awalan]
    return nilai, awalan, _SATUAN[satuan.lower()] if satuan else None


def baca_masukan(teks):
    """'9 V' -> (9.0, 'V'), '470 ohm' -> (470.0, 'Ω'), '20 mA' -> (0.02, 'A').

    Satuannya 'V', 'VAC', 'Ω', 'A', 'F', 'dB', atau None jika tidak ditulis. Mengeluarkan
    ValueError jika teks bukan angka.
    """
    nilai, _, satuan = _urai(teks)
    return nilai, satuan


class SatuanSalah(ValueError):
    """Jawaban memakai satuan yang tidak cocok dengan soalnya."""


def baca_jawaban(teks, batas):
    """Membaca jawaban dan mengubahnya ke satuan batas ukur (V, Ω, mA, µF, ...)."""
    teks, tanda = teks.strip(), 1
    if batas.fungsi in ("NULL", "DB") and teks[:1] in ("-", "−", "+"):
        teks, tanda = teks[1:], 1 if teks[0] == "+" else -1
    nilai, awalan, satuan = _urai(teks)
    seharusnya = {"mA": "A", "µA": "A", "µF": "F"}.get(batas.satuan, batas.satuan)
    if satuan and satuan != seharusnya and not (satuan == "VAC" and seharusnya == "V"):
        raise SatuanSalah(teks)
    if batas.basis != 1 and not satuan and not awalan:
        return nilai * tanda  # angka polos dianggap sudah dalam mA, µA, atau µF
    return nilai * tanda / batas.basis
