"""Menghitung tegangan rangkaian rakitan sendiri: komponen pasif, dioda, transistor, dan IC.

Titik di papan bernama "A1" sampai "C8", "GEN" (pembangkit, hambatan dalam 50 ohm), dan empat rel:
"+1".."+8" (catu utama), "S1".."S8" (catu kedua), "N1".."N8" (catu negatif), "-1".."-8" (ground).
Yang dihitung adalah satu periode dalam keadaan mantap: tegangan di akhir periode sama dengan di
awalnya. Rangkaian yang berosilasi sendiri, misalnya IC 555, memakai periodenya sendiri.
"""

import math
from bisect import bisect_right
from dataclasses import dataclass, field

import satuan
from sinyal import Gelombang, Sumber

KOLOM, BARIS = 8, "ABC"
LUBANG = tuple(f"{b}{k}" for b in BARIS for k in range(1, KOLOM + 1))
VT = 0.02585
R_GEN, R_CATU = 50.0, 0.2
GMIN = 1e-9
LANGKAH = 400                  # langkah hitung dalam satu periode; di tepi tajam lebih rapat

# jenis -> (nama, satuan nilai, nilai awal, jumlah kaki)
JENIS = {
    "R": ("Resistor", "Ω", 1000.0, 2),
    "C": ("Kapasitor", "F", 1e-7, 2),
    "D": ("Dioda", "", 0.0, 2),
    "L": ("LED", "", 0.0, 2),
    "Z": ("Zener", "V", 5.1, 2),
    "Q": ("Transistor NPN", "", 0.0, 3),
    "P": ("Transistor PNP", "", 0.0, 3),
    "M": ("MOSFET N 2N7000", "", 0.0, 3),
    "V": ("Potensiometer", "Ω", 1e4, 3),
    "I": ("Induktor", "H", 1e-2, 2),
    "U": ("Op-amp", "", 0.0, 5),
    "T": ("IC 555", "", 0.0, 6),
    "W": ("Kabel", "", 0.0, 2),
}
BATAS_NILAI = {"R": (1, 1e7), "C": (1e-11, 1e-2), "Z": (2, 30), "V": (100, 1e6),
               "I": (1e-6, 10)}
KAKI = {"D": ("anoda", "katoda"), "L": ("anoda", "katoda"), "Z": ("anoda", "katoda"),
        "Q": ("basis", "kolektor", "emitor"), "P": ("basis", "kolektor", "emitor"),
        "M": ("gate", "drain", "source"), "V": ("ujung 1", "kaki tengah", "ujung 2"),
        "U": ("masukan +", "masukan −", "keluaran", "catu +", "catu −"),
        "T": ("VCC (8)", "GND (1)", "TRIG (2)", "THRES (6)", "DISCH (7)", "OUT (3)")}
# Batas aman: arus puncak LED dan dioda, daya resistor dan transistor.
MAKS_LED, MAKS_DIODA, MAKS_R, MAKS_Q, MAKS_Z = 0.03, 1.0, 0.25, 0.5, 0.5
MAKS_M, MAKS_I, MAKS_555 = 0.4, 1.0, 0.2
MAKS_CATU = {"U": 32.0, "T": 16.0}       # tegangan catu terbesar tiap IC

_DIODA = {"D": (1e-9, 1.8 * VT), "L": (1e-18, 2 * VT), "Z": (1e-13, 1.1 * VT)}
_IS_Q, BETA, BETA_BALIK = 1e-14, 200.0, 4.0
_VZ, _IZ = 0.04, 5e-3          # ketajaman dan arus uji zener
_VT_M, _K_M = 2.1, 0.035       # MOSFET 2N7000: tegangan ambang dan A/V^2
# Op-amp seperti LM358: penguatan 100 ribu, 1 MHz, 0,5 V/us, keluaran sampai 1,5 V di bawah catu.
_A_U, _C_U, _I_U = 1e5, 1e-9, 5e-4
_GM_U, _RO_U, _IO_U = 2 * math.pi * 1e6 * _C_U, 75.0, 0.03
_ATAS_U, _BAWAH_U, _JEPIT_U, _GESER_U = 1.5, 0.02, 0.1, 1e-3
_RO_T, _TURUN_T, _RB_T, _RD_T = 12.0, 1.4, 8.0, 12.0      # keluaran dan kaki DISCH 555
JATAH = 18000                  # hitungan paling banyak untuk satu rangkaian, sekitar 2 s
CATU_IC = 3.0                  # di bawah ini IC-nya belum bekerja


@dataclass
class Bagian:
    jenis: str
    kaki: tuple
    nilai: float = 0.0
    posisi: float = 0.5        # potensiometer: 0 di ujung 1, 1 di ujung 2
    letak: tuple = None        # (x, y, arah) badannya jika diatur sendiri, None jika otomatis

    def tulis(self):
        isi = [*self.listrik[:1], list(self.kaki), self.nilai]
        if self.jenis == "V" or self.letak:
            isi.append(self.posisi)
        return isi + [list(self.letak)] if self.letak else isi

    @property
    def listrik(self):
        """Semua yang memengaruhi rangkaiannya, tanpa letak gambarnya."""
        return self.jenis, self.kaki, self.nilai, self.posisi

    @property
    def belah(self):
        """Dua hambatan potensiometer: ujung 1 ke tengah, dan tengah ke ujung 2."""
        return max(self.nilai * self.posisi, 1.0), max(self.nilai * (1 - self.posisi), 1.0)

    @property
    def lilitan(self):
        """Hambatan kawat induktor, seperti gulungan kecil yang biasa dijual."""
        return 3.0 * math.sqrt(self.nilai / 1e-3)


def baca_bagian(isi):
    """Kebalikan Bagian.tulis. ValueError jika isinya bukan komponen yang sah."""
    try:
        jenis, kaki, nilai, *lain = isi
        posisi = min(max(float(lain[0]), 0.0), 1.0) if lain else 0.5
        letak = tuple(int(x) for x in lain[1]) if len(lain) > 1 else None
        if letak is not None and (len(letak) != 3 or letak[2] not in (-1, 0, 1, 2, 3)):
            raise ValueError(isi)
        b = Bagian(jenis, tuple(kaki), float(nilai), posisi, letak)
        sah = (len(b.kaki) == JENIS[jenis][3] and all(map(titik_sah, b.kaki))
               and (jenis not in BATAS_NILAI
                    or BATAS_NILAI[jenis][0] <= b.nilai <= BATAS_NILAI[jenis][1]))
    except (TypeError, KeyError) as e:
        raise ValueError(isi) from e
    if not sah:
        raise ValueError(isi)
    return b


def titik_sah(nama):
    return nama == "GEN" or nama in LUBANG or (
        isinstance(nama, str) and nama[:1] in ("+", "-", "N", "S") and nama[1:] in "12345678"
        and len(nama) == 2)


def _rel(nama):
    """Semua lubang di satu rel adalah titik yang sama."""
    return {"+": "+V", "-": "GND", "N": "NV", "S": "SV"}.get(nama[0], nama)


class _Mantap:
    """Hasil hitungan satu periode."""

    def __init__(self, waktu, volt, hambatan, sampai, simpanan=(), sendiri=False):
        self.waktu, self.volt, self.hambatan, self.sampai = waktu, volt, hambatan, sampai
        self.simpanan = simpanan             # tegangan kapasitor atau arus induktor tiap saat
        self.sendiri = sendiri               # periodenya bukan dari pembangkit


def _selesaikan(m, kanan):
    """Eliminasi Gauss untuk beberapa ruas kanan sekaligus. m dan kanan ikut berubah."""
    n = len(m)
    for i in range(n):
        p = max(range(i, n), key=lambda j: abs(m[j][i]))
        if p != i:
            m[i], m[p], kanan[i], kanan[p] = m[p], m[i], kanan[p], kanan[i]
        baris, k0, besar = m[i], kanan[i], m[i][i] or 1e-12
        baris[i] = besar
        for j in range(i + 1, n):
            f = m[j][i] / besar
            if f:
                b = m[j]
                for c in range(i + 1, n):
                    b[c] -= f * baris[c]
                k = kanan[j]
                for c in range(len(k)):
                    k[c] -= f * k0[c]
    for i in range(n - 1, -1, -1):
        baris, k = m[i], kanan[i]
        for c in range(len(k)):
            k[c] = (k[c] - sum(baris[j] * kanan[j][c] for j in range(i + 1, n))) / baris[i]
    return kanan


def _batasi(baru, lama, nvt, kritis):
    """Pembatas langkah untuk sambungan PN, supaya eksponensialnya tidak meledak."""
    if baru > kritis and abs(baru - lama) > 2 * nvt:
        if lama > 0:
            x = 1 + (baru - lama) / nvt
            return lama + nvt * math.log(x) if x > 0 else kritis
        return nvt * math.log(max(baru / nvt, 1e-3))
    return baru


def _eks(x):
    return math.exp(min(x, 80.0))


class Penghitung:
    def __init__(self, bagian, g, catu, r_catu=R_CATU, lain=None):
        """lain: {"NV": (volt, hambatan), "SV": (volt, hambatan)} untuk dua rel lainnya."""
        self.g, self.catu, self.r_catu = g, catu, r_catu
        rel = {"+V": (catu, r_catu), **(lain or {})}
        dipakai = {_rel(k) for b in bagian for k in b.kaki}
        rel = {n: x for n, x in rel.items() if n == "+V" or n in dipakai}
        gabung = {}

        def akar(x):
            while gabung.get(x, x) != x:
                x = gabung[x]
            return x

        for b in bagian:
            if b.jenis == "W":
                x, y = akar(_rel(b.kaki[0])), akar(_rel(b.kaki[1]))
                if x != y:
                    # Ground selalu menjadi akarnya.
                    gabung[x if y == "GND" else y] = y if y == "GND" else x
        hidup = [akar(n) for n, (v, _) in rel.items() if v]
        self.korslet = "GND" in hidup or len(set(hidup)) < len(hidup)
        self.bagian = [(b, [akar(_rel(k)) for k in b.kaki]) for b in bagian if b.jenis != "W"]
        nama = {n: akar(n) for n in ("GEN", *rel)}
        # Bagian yang tidak tersambung ke sumber mana pun tidak ikut dihitung: tegangannya 0.
        hidup, tumbuh = {"GND", *nama.values()}, True
        # Baterai di dalam multimeter ("E") menghidupkan bagian yang disentuhnya.
        hidup |= {k for b, kaki in self.bagian if b.jenis == "E" for k in kaki}
        while tumbuh:
            tumbuh = False
            for _, kaki in self.bagian:
                if hidup & set(kaki) and not hidup >= set(kaki):
                    hidup |= set(kaki)
                    tumbuh = True
        self.bagian = [(b, kaki) for b, kaki in self.bagian if hidup >= set(kaki)]
        semua = [k for _, kaki in self.bagian for k in kaki] + list(nama.values())
        # Setiap op-amp punya satu titik di dalamnya, sebelum penguat akhirnya.
        semua += [("X", i) for i, (b, _) in enumerate(self.bagian) if b.jenis == "U"]
        self.nomor = {"GND": -1}
        for k in semua:
            self.nomor.setdefault(k, len(self.nomor) - 1)
        self.n = len(self.nomor) - 1
        self.akar = akar
        self.simpul = [(b, [self.nomor[k] for k in kaki] + (
            [self.nomor["X", i]] if b.jenis == "U" else [])) for i, (b, kaki) in enumerate(
                self.bagian)]
        # Yang menyimpan energi: (jenis, nilai, simpul x, simpul y, hambatan seri).
        self.c = [(b.jenis, b.nilai, *k, b.lilitan if b.jenis == "I" else 0.0)
                  for b, k in self.simpul if b.jenis in "CI" and k[0] != k[1]]
        self.c += [("C", _C_U, k[5], -1, 0.0) for b, k in self.simpul if b.jenis == "U"]
        self.tak_lurus = [(b, k) for b, k in self.simpul if b.jenis in "DLZQPMUT"]
        self.sambungan = {i: [0.0, 0, 0.0] if b.jenis in "UT" else [0.5, 0.5]
                          for i, (b, _) in enumerate(self.tak_lurus)}
        self.ada_opamp = any(b.jenis == "U" for b, _ in self.tak_lurus)
        self.ada_555 = any(b.jenis == "T" for b, _ in self.tak_lurus)
        self.tinggi = {i: False for i, (b, _) in enumerate(self.tak_lurus) if b.jenis == "T"}
        self.jumlah = self.meleset = 0       # banyaknya hitungan, dan yang tidak ketemu
        self.jatah = min(JATAH, JATAH * (9.4 / max(self.n, 1)) ** 2)     # supaya tidak lama
        self.jenuh = False                   # op-amp pernah mentok atau tidak sanggup mengikuti
        self.pakai_gen = nama["GEN"] in {k for _, kaki in self.bagian for k in kaki}
        self.baterai = []                    # (simpul plus, simpul minus, arus hubung singkat)
        self.dasar = [[0.0] * self.n for _ in range(self.n)]
        for i in range(self.n):
            self.dasar[i][i] += GMIN
        for b, k in self.simpul:
            if b.jenis == "R":
                self._hantar(self.dasar, *k, 1 / b.nilai)
            elif b.jenis == "E":             # nilai: volt, posisi: hambatan serinya
                self._hantar(self.dasar, *k, 1 / b.posisi)
                self.baterai.append((*k, b.nilai / b.posisi))
            elif b.jenis == "V":
                self._hantar(self.dasar, k[0], k[1], 1 / b.belah[0])
                self._hantar(self.dasar, k[1], k[2], 1 / b.belah[1])
            elif b.jenis == "U":             # arus diam, dan hambatan di titik dalamnya
                self._hantar(self.dasar, k[3], k[4], 1 / 2e4)
                self._hantar(self.dasar, k[5], -1, _GM_U / _A_U)
            elif b.jenis == "T":             # tiga resistor 5k di dalam 555
                self._hantar(self.dasar, k[0], k[1], 1 / 15e3)
        self.i_gen, self.i_catu = self.nomor[nama["GEN"]], self.nomor[nama["+V"]]
        self._hantar(self.dasar, self.i_gen, -1, 1 / R_GEN)
        self.sumber = [(n, self.nomor[nama[n]], *x) for n, x in rel.items()]
        for _, i, _, r in self.sumber:
            self._hantar(self.dasar, i, -1, 1 / r)
        self._cadangan = {}

    @staticmethod
    def _hantar(m, x, y, g):
        if x >= 0:
            m[x][x] += g
        if y >= 0:
            m[y][y] += g
        if x >= 0 and y >= 0:
            m[x][y] -= g
            m[y][x] -= g

    def _matriks(self, h):
        """Bagian yang lurus untuk panjang langkah h (None: kapasitor dianggap lepas)."""
        if h not in self._cadangan:
            m = [b[:] for b in self.dasar]
            for jenis, c, x, y, r in self.c:
                if jenis == "I":
                    self._hantar(m, x, y, 1 / (r + (c / h if h else 0.0)))
                elif h is not None:
                    self._hantar(m, x, y, c / h)
            if len(self._cadangan) > 300:    # langkah yang berubah-ubah tidak perlu diingat semua
                self._cadangan.clear()
            self._cadangan[h] = m
        return self._cadangan[h]

    def _langkah(self, vg, muatan, h, awal, peka=None):
        """Satu langkah waktu. muatan: tegangan kapasitor atau arus induktor sebelumnya."""
        lurus, v = self._matriks(h), awal
        dasar = [0.0] * self.n
        if self.i_gen >= 0:
            dasar[self.i_gen] += vg / R_GEN
        for _, i, volt, r in self.sumber:
            if i >= 0:
                dasar[i] += volt / r
        for x, y, arus in self.baterai:
            if x >= 0:
                dasar[x] += arus
            if y >= 0:
                dasar[y] -= arus
        dorong = [self._dorong(c, h) for c in self.c]
        if h is not None:
            for (_, _, x, y, _), d, q in zip(self.c, dorong, muatan):
                if x >= 0:
                    dasar[x] += d * q
                if y >= 0:
                    dasar[y] -= d * q
        self.macet = False
        for putaran in range(30 if self.ada_opamp or self.ada_555 else 90):
            self.jumlah += 1
            m, b = [r[:] for r in lurus], dasar[:]
            tepat = self._linearkan(m, b, v) if self.tak_lurus else True
            simpan = [r[:] for r in m] if peka else None
            baru = [r[0] for r in _selesaikan(m, [[x] for x in b])]
            geser = max((abs(p - q) for p, q in zip(baru, v)), default=0.0)
            # Bolak-balik di antara dua dugaan: selanjutnya diambil tengahnya.
            v = baru if putaran < 15 else [(p + q) / 2 for p, q in zip(baru, v)]
            if not self.tak_lurus or tepat and geser < 1e-6 and putaran:
                break
        else:
            self.macet = True                # langkahnya terlalu besar, atau tidak ketemu
            self.meleset += 1
        if not peka:
            return v, None
        # Turunan tegangan terhadap muatan awal, untuk mencari keadaan mantap.
        kanan = [[0.0] * len(self.c) for _ in range(self.n)]
        for (_, _, x, y, _), d, s in zip(self.c, dorong, peka):
            for j, q in enumerate(s):
                if x >= 0:
                    kanan[x][j] += d * q
                if y >= 0:
                    kanan[y][j] -= d * q
        dv = _selesaikan(simpan, kanan)
        nol = [0.0] * len(self.c)
        baru = []
        for (jenis, c, x, y, r), s in zip(self.c, peka):
            p, q = dv[x] if x >= 0 else nol, dv[y] if y >= 0 else nol
            u = [a - b for a, b in zip(p, q)]
            if jenis == "I":
                u = [(a + c / h * b) / (r + c / h) for a, b in zip(u, s)]
            baru.append(u)
        return v, baru

    @staticmethod
    def _dorong(c, h):
        """Arus yang didorong isi lama sebuah kapasitor atau induktor, untuk tiap volt atau ampere."""
        if h is None:
            return 0.0
        jenis, nilai, _, _, r = c
        return nilai / h if jenis == "C" else -(nilai / h) / (r + nilai / h)

    def _simpanan(self, v, muatan, h):
        """Isi kapasitor dan induktor sesudah langkah ini."""
        hasil = []
        for (jenis, c, x, y, r), q in zip(self.c, muatan):
            u = (v[x] if x >= 0 else 0.0) - (v[y] if y >= 0 else 0.0)
            if jenis == "I":
                u = u / r if h is None else (u + c / h * q) / (r + c / h)
            hasil.append(u)
        return hasil

    def _linearkan(self, m, b, v):
        """Mengganti dioda dan transistor dengan garis singgungnya. True jika sudah tepat."""
        def di(k):
            return v[k] if k >= 0 else 0.0

        def arus(x, i):
            if x >= 0:
                b[x] += i

        def tambah(x, y, g):
            if x >= 0 and y >= 0:
                m[x][y] += g

        tepat = True
        for nomor, (bagian, kaki) in enumerate(self.tak_lurus):
            lama = self.sambungan[nomor]
            if bagian.jenis in "MUT":
                tepat &= {"M": self._mosfet, "U": self._opamp, "T": self._timer}[bagian.jenis](
                    nomor, kaki, lama, di, arus, tambah)
                continue
            if bagian.jenis in "QP":
                kb, kc, ke = kaki
                tanda = 1 if bagian.jenis == "Q" else -1      # PNP: semua tandanya terbalik
                kritis = VT * math.log(VT / (1.414 * _IS_Q))
                vbe = _batasi(tanda * (di(kb) - di(ke)), lama[0], VT, kritis)
                vbc = _batasi(tanda * (di(kb) - di(kc)), lama[1], VT, kritis)
                tepat &= abs(vbe - lama[0]) < 1e-5 and abs(vbc - lama[1]) < 1e-5
                lama[:] = vbe, vbc
                f, r = _IS_Q * _eks(vbe / VT), _IS_Q * _eks(vbc / VT)
                gf, gr = f / VT + 1e-12, r / VT + 1e-12
                ic = f - r - (r - _IS_Q) / BETA_BALIK
                ib = (f - _IS_Q) / BETA + (r - _IS_Q) / BETA_BALIK
                # ic = ic0 + gf*dvbe - gr*(1+1/BR)*dvbc; ib = ib0 + gf/B*dvbe + gr/BR*dvbc
                a, c = gf, -gr * (1 + 1 / BETA_BALIK)
                d, e = gf / BETA, gr / BETA_BALIK
                ic0, ib0 = ic - a * vbe - c * vbc, ib - d * vbe - e * vbc
                for x, p, q, i0 in ((kc, a, c, ic0), (kb, d, e, ib0),
                                    (ke, -(a + d), -(c + e), -(ic0 + ib0))):
                    tambah(x, kb, p + q)
                    tambah(x, ke, -p)
                    tambah(x, kc, -q)
                    arus(x, -tanda * i0)
                continue
            x, y = kaki
            i_s, nvt = _DIODA[bagian.jenis]
            u = di(x) - di(y)
            if bagian.jenis == "Z" and u < -bagian.nilai / 2:
                balik = _batasi(-u - bagian.nilai, -lama[0] - bagian.nilai, _VZ, 0.0)
                u = -balik - bagian.nilai
            else:
                u = _batasi(u, lama[0], nvt, nvt * math.log(nvt / (1.414 * i_s)))
            tepat &= abs(u - lama[0]) < 1e-5
            lama[0] = u
            i, g = arus_dioda(bagian, u)
            self._hantar(m, x, y, g)
            arus(x, g * u - i)
            arus(y, i - g * u)
        return tepat

    # --- MOSFET dan IC ---------------------------------------------------

    @staticmethod
    def _mosfet(nomor, kaki, lama, di, arus, tambah):
        kg, kd, ks = kaki
        vgs, vds = di(kg) - di(ks), di(kd) - di(ks)
        vgs = lama[0] + min(max(vgs - lama[0], -3.0), 3.0)
        vsd = _batasi(-vds, -lama[1], _DIODA["D"][1], 0.75)   # dioda badan: source ke drain
        vds = -vsd if vsd > 0 else lama[1] + min(max(vds - lama[1], -20.0), 20.0)
        tepat = abs(vgs - lama[0]) < 1e-5 and abs(vds - lama[1]) < 1e-5
        lama[:] = vgs, vds
        i, gm, gd = arus_mosfet(vgs, vds)
        i0 = i - gm * vgs - gd * vds
        for x, t in ((kd, 1), (ks, -1)):
            tambah(x, kg, t * gm)
            tambah(x, kd, t * gd)
            tambah(x, ks, -t * (gm + gd))
            arus(x, -t * i0)
        return tepat

    def _opamp(self, nomor, kaki, lama, di, arus, tambah):
        """lama: [selisih masukan, daerah keluaran (-1 mentok bawah, 0, 1 mentok atas), arus]"""
        kp, kn, ko, ka, kb, kx = kaki
        atas, bawah = di(ka) - _ATAS_U, di(kb) + _BAWAH_U
        if di(ka) - di(kb) < CATU_IC:        # tanpa catu: keluarannya lepas
            tambah(kx, kx, 1.0)
            tepat = lama[1] == 9
            lama[:] = 0.0, 9, 0.0
            return tepat
        u = di(kp) - di(kn) + _GESER_U
        lebar = _I_U / _GM_U
        if u * lama[0] < 0 and abs(u) > lebar and abs(lama[0]) > 0.1 * lebar:
            u = math.copysign(lebar, u)      # tidak melompat dari ujung ke ujung
        t = math.tanh(u / lebar)
        i, g = _I_U * t, _GM_U * (1 - t * t) + 1e-9
        for x, a in ((kp, -g), (kn, g)):
            tambah(kx, x, a)
        arus(kx, i - g * (u - _GESER_U))
        vx = di(kx)
        daerah = 1 if vx > atas else -1 if vx < bawah else 0
        if daerah:                           # ditahan di batas keluarannya
            tambah(kx, kx, _JEPIT_U)
            tambah(kx, ka if daerah > 0 else kb, -_JEPIT_U)
            arus(kx, _JEPIT_U * (-_ATAS_U if daerah > 0 else _BAWAH_U))
        # Penguat akhir: 75 ohm, paling besar 30 mA, diambil dari catu + atau catu -. Dugaan yang
        # jauh di luar catunya ditarik masuk dulu, supaya hitungannya tidak melompat-lompat.
        beda = min(max(vx, bawah - 0.05), atas + 0.05) - min(max(di(ko), bawah - 1), atas + 1)
        s = math.tanh(beda / _RO_U / _IO_U)
        i, g = _IO_U * s, (1 - s * s) / _RO_U + 1e-7
        i0 = i - g * beda
        dari = ka if i > 0 else kb
        for x, a in ((ko, -1), (dari, 1)):
            tambah(x, kx, a * g)
            tambah(x, ko, -a * g)
            arus(x, -a * i0)
        tepat = abs(u - lama[0]) < 1e-7 + 1e-4 * abs(u) and daerah == lama[1] and abs(
            i - lama[2]) < 1e-6
        lama[:] = u, daerah, i
        return tepat

    def _timer(self, nomor, kaki, lama, di, arus, tambah):
        """555. self.tinggi[nomor]: keluarannya tinggi, tetap selama satu langkah waktu."""
        ka, kb, _, _, kd, ko = kaki
        hidup, tinggi = di(ka) - di(kb) >= CATU_IC, self.tinggi[nomor]

        def hantar(x, y, g, geser=0.0):      # arus g * (Vx - Vy - geser) dari x ke y
            for p, a in ((x, 1), (y, -1)):
                tambah(p, x, a * g)
                tambah(p, y, -a * g)
                arus(p, a * g * geser)

        daerah = 0
        if hidup and tinggi:
            daerah = 1 if di(ka) - di(ko) > _TURUN_T else 2
            if daerah == 1:                  # hanya bisa memberi arus
                hantar(ka, ko, 1 / _RO_T, _TURUN_T)
        elif hidup:
            daerah = 3
            hantar(ko, kb, 1 / _RB_T)
            hantar(kd, kb, 1 / _RD_T)
        tepat = daerah == lama[1]
        lama[1] = daerah
        return tepat

    def _balik_555(self, v):
        """Keadaan baru semua 555 menurut tegangan v: {nomor: (tinggi, jarak lewat ambangnya)}"""
        hasil = {}
        for nomor, tinggi in self.tinggi.items():
            _, k = self.tak_lurus[nomor]
            va, vb, vt, vh = (v[x] if x >= 0 else 0.0 for x in k[:4])
            catu = va - vb
            if catu < CATU_IC:
                if tinggi:
                    hasil[nomor] = False, 0.0
                continue
            bawah, atas = vb + catu / 3 - vt, vh - vb - 2 * catu / 3
            if not tinggi and bawah > 0:
                hasil[nomor] = True, bawah / catu
            elif tinggi and bawah <= 0 and atas > 0:
                hasil[nomor] = False, atas / catu
        return hasil

    def _bebas(self):
        """Menjalankan rangkaian dari keadaan mati sampai berulang, dengan periodenya sendiri.

        Dipakai untuk 555 dan op-amp yang berosilasi, juga saat pembangkit menyulut 555.
        """
        self.jenuh = True                    # respon() tidak berlaku untuk hasil ini
        g, ayun = self.g, self.pakai_gen and self.g.vpp > 1e-6
        periode = 1 / g.frek
        skala = max([abs(v) for _, _, v, _ in self.sumber] + [g.vpp if ayun else 0.0, 1.0])
        diam = 0.0 if ayun else g.rata()
        # Titik dalam op-amp berubah lurus saat berbalik, jadi langkahnya boleh lebih besar.
        dalam = sum(b.jenis == "U" for b, _ in self.tak_lurus)
        luar = len(self.c) - dalam
        bobot = [1.0] * luar + [12.0] * dalam
        h_maks = periode / 200 if ayun else 0.2
        t, h, muatan, v = 0.0, 1e-7, [0.0] * len(self.c), [0.0] * self.n
        for lama in self.sambungan.values():
            lama[:] = [0.0, 0, 0.0] if len(lama) == 3 else [0.5, 0.5]
        self.tinggi = dict.fromkeys(self.tinggi, False)
        jejak, tanda, sampai, hening = [(t, v, muatan)], [], False, 0
        utama = min(self.tinggi, default=None)
        penguat = next((k for b, k in self.tak_lurus if b.jenis == "U"), None)
        batas_periode = periode              # akhir periode pembangkit berikutnya
        self.jumlah = self.meleset = 0
        while self.jumlah < self.jatah and self.meleset < 60:
            h = min(h, h_maks)
            if ayun:
                h = min(h, max(batas_periode - t, 1e-12))
            ingat = [x[:] for x in self.sambungan.values()]
            for _ in range(40):
                vg = g.nilai(t + h * (1 - 1e-9)) if ayun else diam
                w, _ = self._langkah(vg, muatan, h, v)
                if self.macet and h > 1e-9:
                    h *= 0.2
                    for lama, x in zip(self.sambungan.values(), ingat):
                        lama[:] = x
                    continue
                isi, dipakai = self._simpanan(w, muatan, h), h
                geser = max((abs(a - b) / (0.2 * abs(a) + 1e-3 if c[0] == "I" else skala * w)
                             for a, b, c, w in zip(isi, muatan, self.c, bobot)), default=0.0)
                lewat = self._balik_555(w)
                jauh = max((x for _, x in lewat.values()), default=0.0)
                if geser > 0.008 and h > 1e-9:
                    h *= max(0.005 / geser, 0.1)
                elif jauh > 5e-4 and h > 1e-9:   # mendarat tepat di ambangnya
                    h *= max(1 - jauh / max(jauh + self._sisa_555(v, lewat), 1e-9), 0.05)
                else:
                    break
            t, naik = t + dipakai, False
            for nomor, (tinggi, _) in lewat.items():
                self.tinggi[nomor] = tinggi
                naik |= tinggi and nomor == utama
            if utama is None and penguat:    # osilator op-amp: keluarannya melewati tengah catu
                tengah = [(x[penguat[3]] if penguat[3] >= 0 else 0.0)
                          + (x[penguat[4]] if penguat[4] >= 0 else 0.0) for x in (v, w)]
                o = penguat[5]
                naik = v[o] < tengah[0] / 2 <= w[o]
            v, muatan = w, isi
            jejak.append((t, v, muatan))
            if ayun and t >= batas_periode - 1e-12:
                tanda.append(len(jejak) - 1)
                batas_periode += periode
                ulang = self._berulang(jejak, tanda, skala, 4, luar)
                if ulang:
                    return self._potong(jejak, tanda[-1 - ulang], tanda[-1], True, False)
                if len(tanda) > 60:
                    return self._potong(jejak, tanda[-2], tanda[-1], False, False)
            elif naik and not ayun:
                tanda.append(len(jejak) - 1)
                hening = 0
                if len(tanda) > 3 and self._berulang(jejak, tanda, skala, 1, luar):
                    sampai = True
                if sampai or len(tanda) > 80:
                    return self._potong(jejak, tanda[-2], tanda[-1], sampai, True)
            hening = hening + 1 if geser < 1e-6 and not lewat else 0
            if hening > 60 and not ayun and dipakai >= 0.05:
                break                        # tidak berosilasi: tegangannya diam
            if lewat:
                h = max(h * 0.05, 1e-8)      # sesudah berbalik, mulai lagi dengan langkah kecil
            elif geser < 0.005:
                h = dipakai * 1.4
        if len(tanda) > 1 and hening <= 60:
            return self._potong(jejak, tanda[-2], tanda[-1], False, not ayun)
        return _Mantap([0.0, periode], [(x, x) for x in v], self._hambatan(v), hening > 60,
                       [(x, x) for x in muatan])

    def _sisa_555(self, v, lewat):
        """Jarak dari keadaan sebelum langkah ke ambang yang terlewati, bagian dari catunya."""
        hasil = 1e-9
        for nomor, (tinggi, _) in lewat.items():
            _, k = self.tak_lurus[nomor]
            va, vb, vt, vh = (v[x] if x >= 0 else 0.0 for x in k[:4])
            catu = max(va - vb, 1e-9)
            hasil = max(hasil, (vt - vb) / catu - 1 / 3 if tinggi else 2 / 3 - (vh - vb) / catu)
        return hasil

    @staticmethod
    def _berulang(jejak, tanda, skala, paling_banyak, luar):
        """Setelah berapa tanda keadaannya kembali sama, atau 0. luar: tanpa titik dalam op-amp."""
        akhir = jejak[tanda[-1]]
        for n in range(1, paling_banyak + 1):
            if len(tanda) <= n + 1:
                return 0
            lama, lalu = jejak[tanda[-1 - n]], jejak[tanda[-2 - n]]
            p, q = akhir[0] - lama[0], lama[0] - lalu[0]
            if abs(p - q) < 0.002 * p and all(abs(a - b) < 0.003 * skala for a, b in zip(
                    akhir[2][:luar], lama[2])):
                return n
        return 0

    def _potong(self, jejak, a, b, sampai, sendiri):
        """Satu periode dari jejaknya sebagai hasil akhir."""
        awal = jejak[a][0]
        baris = jejak[a:b + 1]
        volt = [list(x) for x in zip(*(v for _, v, _ in baris))]
        for x in volt:
            x[0] = x[-1]
        return _Mantap([t - awal for t, _, _ in baris], volt,
                       self._hambatan(baris[len(baris) // 4][1]), sampai,
                       [list(x) for x in zip(*(m for _, _, m in baris))], sendiri)

    def _jaring(self):
        """Titik waktu dalam bagian periode: rapat sesudah tepi yang tajam."""
        langkah = getattr(self.g, "langkah", LANGKAH)   # gelombang termodulasi butuh lebih rapat
        if any(c[0] == "I" for c in self.c):
            langkah = max(langkah, 1200)     # supaya resonansinya tidak teredam oleh hitungannya
        x, kecil = {i / langkah for i in range(langkah + 1)}, max(1e-6, 1e-8 * self.g.frek)
        tepi = {"kotak": (0.0, self.g.duty), "gergaji": (0.0,)}.get(self.g.bentuk, ())
        for e in tepi:
            x.add(e)
            d = kecil
            while d < 1 / langkah:
                x.add(e + d)
                d *= 1.6
        hasil = [0.0]
        for a in sorted(x):
            if a - hasil[-1] > 0.6 * kecil and a <= 1.0:
                hasil.append(a)
        hasil[-1] = 1.0
        return hasil

    def _putar(self, awal, v, peka):
        """Satu periode penuh mulai dari muatan awal."""
        x, periode = self._x, 1 / self.g.frek
        s = [[float(i == j) for j in range(len(self.c))] for i in range(len(self.c))]
        muatan, hasil, self._isi = awal, [v], [awal]
        self.jenuh = False
        for a, b in zip(x, x[1:]):
            # Tepat di tepi masih memakai tegangan sebelum tepi itu.
            vg, h = self.g.nilai((b - 1e-9) * periode), round((b - a) * periode, 15)
            v, baru = self._langkah(vg, muatan, h, v, s if peka else None)
            if self.macet and self.ada_opamp:
                return None                  # diulang dengan langkah yang menyesuaikan diri
            if peka:
                s = baru
            muatan = self._simpanan(v, muatan, h)
            hasil.append(v)
            self._isi.append(muatan)
            if self.ada_opamp and not self.jenuh:
                self.jenuh = any(self.sambungan[i][1] or abs(self.sambungan[i][0]) > _I_U / _GM_U
                                 for i, (k, _) in enumerate(self.tak_lurus) if k.jenis == "U")
        return hasil, muatan, s

    def hitung(self):
        if self.ada_555 or self.ada_opamp and not self.pakai_gen:
            return self._bebas()
        hasil, s = self._mantap()
        if self.ada_opamp and (hasil is None or not hasil.sampai or _membesar(s)):
            return self._bebas()             # berosilasi sendiri, atau keluarannya berbalik-balik
        return hasil

    def _mula(self):
        """(tegangan, isi kapasitor dan induktor) sebagai tebakan awal."""
        rata = self.g.rata()
        if not self.ada_opamp:
            v, _ = self._langkah(rata, [], None, [0.0] * self.n)
            return v, self._simpanan(v, [0.0] * len(self.c), None)
        v, isi = [0.0] * self.n, [0.0] * len(self.c)
        for pangkat in range(-7, 2):         # op-amp: didekati dengan langkah waktu yang membesar
            h = 10.0 ** pangkat
            for _ in range(3):
                v, _ = self._langkah(rata, isi, h, v)
                isi = self._simpanan(v, isi, h)
        return v, isi

    def _mantap(self):
        g = self.g
        if isinstance(g, Gelombang):         # fasenya selalu mulai dari nol
            self.g = Gelombang(g.bentuk, g.frek, g.vpp, g.offset, 0.0, g.duty)
        self._x, n = self._jaring(), len(self.c)
        v, muatan = self._mula()
        sampai, s = False, []
        for putaran in range(9 if self.ada_opamp else 25):
            satu = self._putar(muatan, v, bool(n))
            if satu is None:
                return None, []
            hasil, akhir, s = satu
            if self.jumlah > self.jatah or self.meleset > 40:
                break                        # tidak akan ketemu: pakai perkiraan ini
            v = hasil[-1]
            beda = [a - b for a, b in zip(akhir, muatan)]
            if max(map(abs, beda), default=0.0) < 2e-5:
                sampai = self.meleset < 5
                break
            m = [[float(i == j) * (1 + 1e-9) - s[i][j] for j in range(n)] for i in range(n)]
            langkah = [r[0] for r in _selesaikan(m, [[x] for x in beda])]
            besar = max(map(abs, langkah))
            kali = min(1.0, 20.0 / besar) if besar else 1.0
            muatan = [a + kali * d for a, d in zip(muatan, langkah)]
        hasil[0], self._isi[0], self._kerja = hasil[-1], self._isi[-1], hasil[-1]
        return _Mantap([a / self.g.frek for a in self._x], list(zip(*hasil)),
                       self._hambatan(hasil[len(hasil) // 4]), sampai, list(zip(*self._isi))), s

    @property
    def lurus(self):
        """Berlaku respon(): hanya R, C, L, dan op-amp yang keluarannya tidak mentok."""
        return not self.jenuh and all(b.jenis == "U" for b, _ in self.tak_lurus)

    def respon(self, f):
        """Penguatan kompleks dari pembangkit ke setiap simpul pada frekuensi f."""
        m = [[complex(x) for x in b] for b in self.dasar]
        for jenis, c, x, y, r in self.c:
            z = 2j * math.pi * f * c
            self._hantar(m, x, y, z if jenis == "C" else 1 / (r + z))
        if self.tak_lurus:
            self._linearkan(m, [0.0] * self.n, self._kerja)
        kanan = [[0j] for _ in range(self.n)]
        if self.i_gen >= 0:
            kanan[self.i_gen][0] = 1 / R_GEN
        return [b[0] for b in _selesaikan(m, kanan)]

    def _hambatan(self, v):
        """Perkiraan hambatan sumber di tiap simpul, untuk beban probe."""
        w = 2 * math.pi * self.g.frek
        m = [r[:] for r in self.dasar]
        for jenis, c, x, y, r in self.c:
            self._hantar(m, x, y, w * c if jenis == "C" else 1 / math.hypot(r, w * c))
        if self.tak_lurus:
            self._linearkan(m, [0.0] * self.n, v)
        satu = [[float(i == j) for j in range(self.n)] for i in range(self.n)]
        balik = _selesaikan(m, satu)
        return [max(balik[i][i], 0.0) for i in range(self.n)]


def _arus_kabel(bagian, masuk, n):
    """{nomor kabel: [arus di kaki 1, arus di kaki 2]} dari arus komponen di kedua sisinya."""
    butuh, tetangga = {}, {}                 # yang diambil komponen di setiap lubang
    for b, arus in zip(bagian, masuk):
        for nama, x in zip(b.kaki, arus or ()):
            lama = butuh.get(_rel(nama))
            butuh[_rel(nama)] = list(x) if lama is None else [p + q for p, q in zip(lama, x)]
    for i, b in enumerate(bagian):
        if b.jenis == "W":
            x, y = map(_rel, b.kaki)
            tetangga.setdefault(x, []).append((i, y, 0))
            tetangga.setdefault(y, []).append((i, x, 1))
    hasil = {i: [[0.0] * n, [0.0] * n] for i, b in enumerate(bagian) if b.jenis == "W"}
    dilihat = set()
    sumber = [x for x in ("GND", "+V", "NV", "SV", "GEN") if x in tetangga]
    for akar in (*sumber, *tetangga):        # pohon kabel mulai dari sumbernya
        if akar in dilihat:
            continue
        dilihat.add(akar)
        urut, antre = [], [akar]
        while antre:
            x = antre.pop()
            for i, y, sisi in tetangga[x]:
                if y not in dilihat:
                    dilihat.add(y)
                    urut.append((x, y, i, sisi))
                    antre.append(y)
        jumlah = {}
        for x, y, i, sisi in reversed(urut):
            total = jumlah.get(y, [0.0] * n)
            if y in butuh:
                total = [p + q for p, q in zip(total, butuh[y])]
            hasil[i][sisi], hasil[i][1 - sisi] = total, [-p for p in total]
            jumlah[x] = [p + q for p, q in zip(jumlah.get(x, [0.0] * n), total)]
    return hasil


def _membesar(s):
    """Apakah gangguan kecil makin besar setiap periode, tanda rangkaiannya berosilasi sendiri."""
    x = [1.0 + 0.1 * i for i in range(len(s))]
    besar = 0.0
    for _ in range(40):
        y = [sum(a * b for a, b in zip(baris, x)) for baris in s]
        besar = max(map(abs, y), default=0.0)
        if besar < 1e-12:
            return False
        x = [a / besar for a in y]
    return besar > 1.02


def arus_mosfet(vgs, vds):
    """(arus drain, kemiringan terhadap Vgs, terhadap Vds), termasuk dioda badannya."""
    if vds < 0:                              # drain dan source bertukar peran
        i, a, b = _saluran(vgs - vds, -vds)
        i, gm, gd = -i, -a, a + b
        i_s, nvt = _DIODA["D"]
        e = _eks(-vds / nvt)
        return i - i_s * (e - 1), gm, gd + i_s * e / nvt + 1e-12
    i, gm, gd = _saluran(vgs, vds)
    return i, gm, gd + 1e-9


def _saluran(vgs, vds):
    lebih = vgs - _VT_M
    if lebih <= 0:
        return 0.0, 0.0, 0.0
    if vds >= lebih:
        return _K_M * lebih * lebih, 2 * _K_M * lebih, 0.0
    return _K_M * (2 * lebih - vds) * vds, 2 * _K_M * vds, 2 * _K_M * (lebih - vds)


def arus_dioda(bagian, u):
    """(arus, kemiringannya) dari anoda ke katoda pada tegangan u."""
    i_s, nvt = _DIODA[bagian.jenis]
    e = _eks(u / nvt)
    i, g = i_s * (e - 1), i_s * e / nvt + 1e-12
    if bagian.jenis == "Z":
        z = _IZ * _eks(-(u + bagian.nilai) / _VZ)
        i, g = i - z, g + z / _VZ
    return i, g


def arus_transistor(vbe, vbc):
    """(arus kolektor, arus basis)"""
    f, r = _IS_Q * _eks(vbe / VT), _IS_Q * _eks(vbc / VT)
    return (f - r - (r - _IS_Q) / BETA_BALIK,
            (f - _IS_Q) / BETA + (r - _IS_Q) / BETA_BALIK)


@dataclass
class Papan:
    """Isi papan rakit: komponen, pembangkit, dan catu daya."""
    bagian: list = field(default_factory=list)
    g: Gelombang = field(default_factory=lambda: Gelombang("sinus", 1000.0, 10.0))
    catu: float = 9.0
    catu_n: float = 9.0                      # rel N: volt di bawah ground
    catu_s: float = 5.0                      # rel S: catu kedua

    def tulis(self):
        g = self.g
        return {"bagian": [b.tulis() for b in self.bagian], "catu": self.catu,
                "catu_n": self.catu_n, "catu_s": self.catu_s,
                "g": [g.bentuk, g.frek, g.vpp, g.offset, g.duty]}


def baca_papan(isi):
    try:
        bentuk, frek, vpp, offset, duty = isi["g"]
        if bentuk not in ("sinus", "kotak", "segitiga", "gergaji"):
            raise ValueError(bentuk)
        return Papan([baca_bagian(b) for b in isi["bagian"]],
                     Gelombang(bentuk, float(frek), float(vpp), float(offset), 0.0, float(duty)),
                     float(isi["catu"]), float(isi.get("catu_n", 9.0)),
                     float(isi.get("catu_s", 5.0)))
    except (TypeError, KeyError) as e:
        raise ValueError(isi) from e


class Rakitan(Sumber):
    """Papan rakit sebagai sumber sinyal di meja."""
    nama = "Papan rakit"
    keterangan = "Rangkaian rakitan sendiri."
    titik = (*LUBANG, "GEN", "+V", "SV", "NV")
    tambahan = ()             # Bagian di luar papan yang ikut dihitung: multimeter di meja lab
    rusak = {}                # {nomor komponen: Bagian penggantinya}, lihat komponen

    @property
    def komponen(self):
        """Yang dihitung: isi papan, dan pengganti untuk yang rusak. Gambarnya tetap isi papan."""
        return [self.rusak.get(i, b) for i, b in enumerate(self.papan.bagian)]

    def __init__(self, papan):
        self.papan = papan
        self.derau = (0.0005,) * len(self.titik)
        self.ulang()

    def ulang(self):
        """Menghitung ulang setelah papannya berubah."""
        self.g = self.papan.g
        h = Penghitung(self.komponen, self.g, self.papan.catu, lain={
            "NV": (-self.papan.catu_n, R_CATU), "SV": (self.papan.catu_s, R_CATU)})
        self.korslet = h.korslet
        self._siapkan(h)

    def _siapkan(self, h):
        """Memakai hasil sebuah Penghitung."""
        self.hitungan, self.hasil = h, h.hitung()
        self._lambat = {}
        self.simpul = tuple(h.nomor.get(h.akar(n)) for n in self.titik)
        # Rel yang tidak dipakai komponen mana pun tetap bertegangan.
        self.tetap = {self.titik.index(n): v for n, v in (
            ("NV", -self.papan.catu_n), ("SV", self.papan.catu_s)) if h.akar(n) not in h.nomor}
        self.frek = 1 / self.hasil.waktu[-1]
        self._arus, self._kaki_saat = {}, None
        self.hambatan = tuple(0.0 if s is None or s < 0 else self.hasil.hambatan[s]
                              for s in self.simpul)
        self._rata = [self._rata_rata(v) for v in self.hasil.volt]

    def _rata_rata(self, v):
        t = self.hasil.waktu
        return sum((a + b) / 2 * (q - p) for a, b, p, q in zip(v, v[1:], t, t[1:])) / t[-1]

    def _baca(self, tabel, t):
        waktu = self.hasil.waktu
        x = (t % waktu[-1])
        i = min(bisect_right(waktu, x), len(waktu) - 1)
        a, b = waktu[i - 1], waktu[i]
        return tabel[i - 1] + (tabel[i] - tabel[i - 1]) * (x - a) / (b - a)

    def volt(self, k, t, tr=0.0):
        s = self.simpul[k]
        if s is None or s < 0:
            return self.tetap.get(k, 0.0)
        return self._baca(self.hasil.volt[s], t)

    def lambat(self, k, t, tau):
        """Tegangan setelah penyaring RC dengan tetapan waktu tau, dihitung sekali per titik."""
        s = self.simpul[k]
        if s is None or s < 0:
            return self.tetap.get(k, 0.0)
        kunci = s, round(tau * 1e12)
        if kunci not in self._lambat:
            v, w = self.hasil.volt[s], self.hasil.waktu
            y, susut = 0.0, 1.0
            susun = [0.0]
            for a, b, p, q in zip(v, v[1:], w, w[1:]):
                e, m = math.exp(-(q - p) / tau), (b - a) / (q - p)
                y = b - m * tau + (y - a + m * tau) * e
                susut *= e
                susun.append(y)
            awal = y / (1 - susut)       # keadaan mantap: awal = akhir
            self._lambat[kunci] = [x + awal * math.exp(-p / tau) for x, p in zip(susun, w)]
        return self._baca(self._lambat[kunci], t)

    def rata(self, k):
        s = self.simpul[k]
        return self.tetap.get(k, 0.0) if s is None or s < 0 else self._rata[s]

    def tegangan(self, nama):
        """Tegangan satu periode di sebuah titik papan, menurut namanya."""
        nama = _rel(nama)
        s = self.hitungan.nomor.get(self.hitungan.akar(nama))
        if s is None or s < 0:
            diam = self.tetap.get(self.titik.index(nama), 0.0) if nama in ("NV", "SV") else 0.0
            return [diam] * len(self.hasil.waktu)
        return self.hasil.volt[s]

    def frekuensi(self, k):
        s = self.simpul[k]
        if s is None or s < 0:
            return None
        v = self.hasil.volt[s]
        return self.frek if max(v) - min(v) > 1e-3 else None

    def pita(self, k):
        return self.frek, 4 * self.frek

    def rentang(self, k, t0, t1, tr=0.0):
        v = [self.volt(k, t0 + (t1 - t0) * i / 11) for i in range(12)]
        return min(v), max(v)

    # --- Besaran tiap komponen -------------------------------------------

    def arus(self, i):
        """(arus, daya) tiap saat dalam satu periode untuk komponen nomor i."""
        b, w = self.komponen[i], self.hasil.waktu
        v = [self.tegangan(k) for k in b.kaki]
        if b.jenis == "W":
            return [0.0] * len(w), [0.0] * len(w)
        if b.jenis in "QP":
            t = 1 if b.jenis == "Q" else -1
            pasangan = [arus_transistor(t * (x - z), t * (x - y)) for x, y, z in zip(*v)]
            return ([c for c, _ in pasangan],
                    [t * (c * (y - z) + a * (x - z)) for (c, a), x, y, z in zip(pasangan, *v)])
        if b.jenis == "M":
            arus = [arus_mosfet(x - z, y - z)[0] for x, y, z in zip(*v)]
            return arus, [a * (y - z) for a, y, z in zip(arus, v[1], v[2])]
        if b.jenis == "V":
            a, c = b.belah
            arus = [(x - y) / a for x, y, _ in zip(*v)]
            return arus, [i * i * a + (y - z) ** 2 / c for i, _, y, z in zip(arus, *v)]
        if b.jenis == "I":
            return self._arus_induktor(b)
        if b.jenis == "U":
            return self._arus_opamp(b, v)
        if b.jenis == "T":
            arus = [max(a - _TURUN_T - o, 0.0) / _RO_T if o > (a + g) / 2 else (g - o) / _RB_T
                    for a, g, *_, o in zip(*v)]
            return arus, [i * (a - o) if i > 0 else -i * (o - g) for i, a, g, o in zip(
                arus, v[0], v[1], v[5])]
        u = [x - y for x, y in zip(*v)]
        if b.jenis == "R":
            arus = [x / b.nilai for x in u]
        elif b.jenis == "C":
            arus = [b.nilai * (q - p) / (y - x) for p, q, x, y in zip(u, u[1:], w, w[1:])]
            arus.insert(0, arus[-1])
        else:
            arus = [arus_dioda(b, x)[0] for x in u]
        return arus, [x * y for x, y in zip(arus, u)]

    def arus_ingat(self, i):
        """Arus komponen nomor i sepanjang satu periode, dihitung sekali saja."""
        if i not in self._arus:
            self._arus[i] = self.arus(i)[0]
        return self._arus[i]

    def arus_led(self, i, t=None):
        """Arus yang membuat LED nomor i menyala, rata-rata jika tanpa t. Yang rusak selalu gelap."""
        if i in self.rusak:
            return 0.0
        return self.ringkas(i)[1] if t is None else self.arus_saat(i, t)

    def arus_saat(self, i, t):
        return self._baca(self.arus_ingat(i), t)

    def arus_kaki_saat(self, i, t):
        """Arus yang masuk ke setiap kaki komponen nomor i pada waktu t."""
        if self._kaki_saat is None:
            self._kaki_saat = self._semua_arus_kaki()
        w = self.hasil.waktu
        x = t % w[-1]
        k = min(bisect_right(w, x), len(w) - 1)
        u = (x - w[k - 1]) / (w[k] - w[k - 1])
        return [a[k - 1] + (a[k] - a[k - 1]) * u for a in self._kaki_saat[i]]

    def _semua_arus_kaki(self):
        """[komponen][kaki] -> arus masuk sepanjang satu periode. Kabel dihitung paling akhir."""
        hasil = [None if b.jenis == "W" else self._arus_kaki(i, b)
                 for i, b in enumerate(self.komponen)]
        luar = [self._arus_luar(b) for b in self.tambahan]
        kabel = _arus_kabel([*self.komponen, *self.tambahan], hasil + luar,
                            len(self.hasil.waktu))
        return [kabel[i] if x is None else x for i, x in enumerate(hasil)]

    def _arus_luar(self, b):
        """Arus di kedua kaki multimeter."""
        volt, ohm = (b.nilai, b.posisi) if b.jenis == "E" else (0.0, b.nilai)
        arus = [(x - y - volt) / ohm for x, y in zip(*map(self.tegangan, b.kaki))]
        return [arus, [-x for x in arus]]

    def _arus_kaki(self, i, b):
        arus = self.arus_ingat(i)
        if b.jenis not in "QPMVUT":
            return [arus, [-x for x in arus]]
        nol = [0.0] * len(arus)
        v = [self.tegangan(k) for k in b.kaki]
        if b.jenis in "QP":
            t = 1 if b.jenis == "Q" else -1
            basis = [t * arus_transistor(t * (x - z), t * (x - y))[1] for x, y, z in zip(*v)]
            kolektor = [t * x for x in arus]
            return [basis, kolektor, [-x - y for x, y in zip(basis, kolektor)]]
        if b.jenis == "M":
            return [nol, arus, [-x for x in arus]]
        if b.jenis == "V":
            dua = [(z - y) / b.belah[1] for _, y, z in zip(*v)]
            return [arus, [-x - y for x, y in zip(arus, dua)], dua]
        if b.jenis == "U":
            diam = [(x - y) / 2e4 for x, y in zip(v[3], v[4])]
            atas = [max(x, 0.0) + d for x, d in zip(arus, diam)]
            return [nol, nol, [-x for x in arus], atas, [x - y for x, y in zip(arus, atas)]]
        buang = [(d - g) / _RD_T if o < (a + g) / 2 and a - g > CATU_IC else 0.0
                 for a, g, _, _, d, o in zip(*v)]
        atas = [max(x, 0.0) + (a - g) / 15e3 for x, a, g in zip(arus, v[0], v[1])]
        return [atas, [x - y - z for x, y, z in zip(arus, atas, buang)], nol, nol, buang,
                [-x for x in arus]]

    def _arus_induktor(self, b):
        """Arusnya tersimpan saat menghitung. Dayanya panas di kawatnya."""
        h = self.hitungan
        kaki = [h.nomor.get(h.akar(_rel(k))) for k in b.kaki]
        nomor = next((n for n, c in enumerate(h.c) if c[:2] == ("I", b.nilai)
                      and [c[2], c[3]] == kaki), None)
        arus = [0.0] * len(self.hasil.waktu) if nomor is None else list(self.hasil.simpanan[nomor])
        return arus, [x * x * b.lilitan for x in arus]

    def _arus_opamp(self, b, v):
        """Arus keluaran op-amp, dan panas di dalamnya."""
        dalam = next((k[5] for c, k in self.hitungan.simpul if c.listrik == b.listrik), None)
        if dalam is None:
            return [0.0] * len(self.hasil.waktu), [0.0] * len(self.hasil.waktu)
        arus = [_IO_U * math.tanh((x - o) / _RO_U / _IO_U)
                for x, o in zip(self.hasil.volt[dalam], v[2])]
        return arus, [max(a * (p - o) if a > 0 else -a * (o - n), 0.0) + max(p - n, 0.0) ** 2 / 2e4
                      for a, o, p, n in zip(arus, *v[2:5])]

    def _catu_ic(self, i, b, puncak):
        """Peringatan catu daya op-amp dan 555: terbalik, terlalu tinggi, atau terlalu dibebani."""
        atas, bawah = (b.kaki[3], b.kaki[4]) if b.jenis == "U" else b.kaki[:2]
        v = self._rata_rata([x - y for x, y in zip(self.tegangan(atas), self.tegangan(bawah))])
        nama = "Op-amp" if b.jenis == "U" else "IC 555"
        if v < -0.5:
            return [(i, f"Catu {nama} terbalik. IC sungguhan akan rusak.")]
        if v > MAKS_CATU[b.jenis]:
            return [(i, f"Catu {nama} {satuan.tulis(v, 'V', 3)}, batasnya "
                        f"{MAKS_CATU[b.jenis]:.0f} V.")]
        if b.jenis == "T" and abs(puncak) > MAKS_555:
            return [(i, "Keluaran 555 dibebani lebih dari 200 mA.")]
        return []

    @property
    def catatan(self):
        """Peringatan jika hasilnya hanya perkiraan."""
        return "" if self.hasil.sampai else (
            "Rangkaian ini belum mencapai keadaan yang berulang, jadi hasilnya hanya perkiraan. "
            "Periksa sambungan kaki IC-nya.")

    def ringkas(self, i):
        """(arus terbesar, arus rata-rata, daya rata-rata) komponen nomor i."""
        arus, daya = self.arus(i)
        return max(arus, key=abs), self._rata_rata(arus), self._rata_rata(daya)

    def peringatan(self):
        """Daftar (nomor komponen, kalimat) untuk yang melewati batas amannya."""
        hasil = []
        if self.korslet:
            return [(None, "Korslet: rel + tersambung langsung ke ground. Catu daya dan kabelnya "
                           "akan panas.")]
        for i, b in enumerate(self.komponen):
            if b.jenis in "WC":
                continue
            puncak, _, daya = self.ringkas(i)
            if b.jenis == "L" and puncak > MAKS_LED:
                hasil.append((i, f"LED dialiri {satuan.tulis(puncak, 'A', 2)}, batasnya sekitar 30 mA. "
                                 "Pasang resistor yang lebih besar."))
            elif b.jenis == "D" and puncak > MAKS_DIODA:
                hasil.append((i, "Dioda dialiri lebih dari 1 A."))
            elif b.jenis == "R" and daya > MAKS_R:
                hasil.append((i, f"Resistornya menerima {satuan.tulis(daya, 'W', 2)}, padahal "
                                 "biasanya hanya kuat ¼ W."))
            elif b.jenis in MAKS_CATU:
                hasil += self._catu_ic(i, b, puncak)
            elif b.jenis == "V" and daya > MAKS_R:
                hasil.append((i, f"Potensiometernya menerima {satuan.tulis(daya, 'W', 2)}, padahal "
                                 "biasanya hanya kuat ¼ W."))
            elif b.jenis == "M" and daya > MAKS_M:
                hasil.append((i, f"MOSFET-nya menerima {satuan.tulis(daya, 'W', 2)}, batasnya "
                                 "sekitar 0,4 W."))
            elif b.jenis == "I" and abs(puncak) > MAKS_I:
                hasil.append((i, "Induktornya dialiri lebih dari 1 A."))
            elif b.jenis in "QP" and daya > MAKS_Q:
                hasil.append((i, "Transistornya menerima lebih dari ½ W dan akan panas."))
            elif b.jenis == "Z" and daya > MAKS_Z:
                hasil.append((i, "Zenernya menerima lebih dari ½ W dan akan panas."))
        return hasil
