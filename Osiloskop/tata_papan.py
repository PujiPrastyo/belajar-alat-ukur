"""Menyusun papan rakit: letak lubang, badan komponen, dan jalur kabelnya. Tanpa Qt.

Badan komponen dicarikan tempat yang tidak menutupi lubang atau komponen lain. Kabelnya lalu
dicarikan jalan mendatar dan tegak yang tidak melewati lubang milik sambungan lain.
"""

import heapq
import math
from functools import lru_cache

from rangkaian import KOLOM, LUBANG

X = {k: 152 + 100 * (k - 1) for k in range(1, KOLOM + 1)}
Y = {"+": 477, "S": 498, "A": 530, "B": 572, "C": 614, "-": 646, "N": 667}
GEN = (66, 572)
REL = {"+": "#c8281e", "S": "#cf7414", "-": "#2458b0", "N": "#6a3fb0"}

# Garis-garis yang boleh dilewati kabel.
_XS = [66, *range(82, 903, 10)]
_YS = [477, 487, 498, 509, 519, 530, 540, 551, 561, 572, 582, 593, 603, 614, 625, 635, 646, 656, 667]
_IX, _IY = {x: i for i, x in enumerate(_XS)}, {y: i for i, y in enumerate(_YS)}
_BARIS_REL = {_IY[Y[r]] for r in REL}

# Badan setiap jenis: setengah lebar dan setengah tinggi saat kakinya mendatar atau di bawah.
UKURAN = {"Q": (17, 16), "P": (17, 16), "M": (17, 16), "V": (17, 17), "U": (38, 15), "T": (38, 15)}
_DUA_KAKI = (22, 10)
# Kaki terhadap tengah badan: (geser x, geser garis y), menurut urutan KAKI di rangkaian.py. IC
# memakai nomor kaki sungguhan: 1 sampai 4 di bawah, 8 sampai 5 di atas. Transistor E-B-C.
KAKI = {
    "Q": ((0, 2), (10, 2), (-10, 2)), "P": ((0, 2), (10, 2), (-10, 2)),
    "M": ((0, 2), (10, 2), (-10, 2)), "V": ((-10, 2), (0, 2), (10, 2)),
    "U": ((10, 2), (-10, 2), (-30, 2), (-30, -2), (30, 2)),
    "T": ((-30, -2), (-30, 2), (-10, 2), (10, -2), (-10, -2), (10, 2)),
}
NOMOR_KAKI = {"U": (3, 2, 1, 8, 4), "T": (8, 1, 2, 6, 7, 3)}


def letak(nama):
    """Tengah sebuah lubang."""
    if nama == "GEN":
        return GEN
    if nama in ("+V", "SV", "NV"):
        return X[1] - 44, Y[nama[0]]
    return X[int(nama[1:])], Y[nama[0]]


_SEMUA_LUBANG = {letak(n): n for n in (*LUBANG, "GEN", *(f"{r}{k}" for r in REL for k in X))}


def _kaki(jenis, x, y, arah):
    """Letak setiap kaki.

    arah komponen dua kaki: 0 mendatar, 1 tegak, 2 dan 3 sama tetapi terbalik. Yang lain: 1 kakinya
    di bawah, -1 di atas.
    """
    if jenis not in KAKI:
        i = _IY[y]
        dua = ((x - 30, y), (x + 30, y)) if arah % 2 == 0 else (
            (x, _YS[max(i - 2, 0)]), (x, _YS[min(i + 2, len(_YS) - 1)]))
        return dua if arah < 2 else dua[::-1]
    i = _IY[y]
    return tuple((x + dx, _YS[min(max(i + arah * dy, 0), len(_YS) - 1)]) for dx, dy in KAKI[jenis])


def _kotak(jenis, x, y, arah):
    """(kiri, atas, kanan, bawah) badan komponen."""
    a, b = UKURAN.get(jenis, _DUA_KAKI)
    if jenis not in KAKI and arah % 2:
        a, b = b, a
    return x - a, y - b, x + a, y + b


@lru_cache(maxsize=None)
def _tertutup(jenis, x, y, arah):
    """Lubang-lubang yang tertutup badan ini."""
    a, b, c, d = _kotak(jenis, x, y, arah)
    return tuple(n for (p, q), n in _SEMUA_LUBANG.items() if a - 7 < p < c + 7 and b - 7 < q < d + 7)


def _jarak_antara(a, b):
    """Celah antara dua kotak; negatif jika bertumpuk."""
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


class Tata:
    """Susunan sebuah papan. Komponen yang ditambahkan belakangan tidak menggeser yang lama."""

    def __init__(self):
        self.kunci = ()            # (jenis, kaki) tiap komponen
        self.letak = ()            # letak yang diatur sendiri, None jika otomatis
        self.pusat = []            # (x, y, arah); None untuk kabel
        self.jalur = []            # per komponen: daftar garis, satu untuk tiap kaki
        self._tepi = {}            # ruas yang sudah dipakai -> sambungannya
        self._titik = {}

    def salin(self, n):
        """Tata baru yang berisi n komponen pertama."""
        t = Tata()
        t.kunci, t.pusat, t.jalur = self.kunci[:n], self.pusat[:n], self.jalur[:n]
        t.letak = self.letak[:n]
        for i, daftar in enumerate(t.jalur):
            for garis, nama in zip(daftar, t.kunci[i][1]):
                t._catat(garis, nama)
        return t

    def _catat(self, garis, jaring):
        for a, b in zip(garis, garis[1:]):
            for ruas in _ruas(a, b):
                self._tepi[ruas] = jaring
                self._titik[ruas[0]] = self._titik[ruas[1]] = jaring

    def tambah(self, jenis, kaki, tempat=None):
        self.kunci += ((jenis, kaki),)
        self.letak += (tempat,)
        if jenis == "W":
            self.pusat.append(None)
            garis = self._jalan(letak(kaki[0]), letak(kaki[1]), kaki, kaki[0], False)
            self.jalur.append([garis])
            self._catat(garis, kaki[0])
            return
        x, y, arah = di_kisi(jenis, *tempat) if tempat else self._tempat(jenis, kaki)
        self.pusat.append((x, y, arah))
        daftar = []
        for ujung, nama in zip(_kaki(jenis, x, y, arah), kaki):
            garis = self._jalan(letak(nama), ujung, kaki, nama)
            daftar.append(garis)
            self._catat(garis, nama)
        self.jalur.append(daftar)

    # --- Letak badan -----------------------------------------------------

    def _tempat(self, jenis, kaki):
        titik = [letak(k) for k in kaki]
        if jenis in ("U", "T"):              # IC ditarik oleh kaki sinyalnya, bukan catunya
            sinyal = [letak(k) for k in dict.fromkeys(kaki) if k[0] not in REL and k != "GEN"]
            titik_tarik = sinyal or titik
        else:
            titik_tarik = titik
        tx, ty = (sum(z) / len(titik_tarik) for z in zip(*titik_tarik))
        badan = [_kotak(j, *q) for (j, _), q in zip(self.kunci, self.pusat) if q]
        arah_boleh = (0, 1, 2, 3) if jenis not in KAKI else (1,) if jenis in ("U", "T") else (1, -1)
        terbaik, nilai = None, math.inf
        for jangkau in (150, 1000):
            for x in _XS[1:]:
                if abs(x - tx) > jangkau:
                    continue
                for y in _YS[2:-2]:
                    if abs(y - ty) > jangkau * 0.7:
                        continue
                    dasar = math.hypot(x - tx, y - ty) * 0.6
                    if dasar >= nilai:
                        continue
                    for arah in arah_boleh:
                        biaya = dasar + self._biaya(jenis, x, y, arah, kaki, titik, badan)
                        if biaya < nilai:
                            terbaik, nilai = (x, y, arah), biaya
            if nilai < 900:
                break
        return terbaik

    def _biaya(self, jenis, x, y, arah, kaki, titik, badan):
        kotak = _kotak(jenis, x, y, arah)
        if kotak[0] < 120 or kotak[2] > 884:
            return 5000.0
        biaya = 0.0
        for nama in _tertutup(jenis, x, y, arah):
            biaya += 45 if nama[0] in REL else 90
        for lain in badan:
            celah = _jarak_antara(kotak, lain)
            if celah < 12:
                biaya += 1000 - 50 * celah if celah < 0 else 60 - 5 * celah
        ujung = _kaki(jenis, x, y, arah)
        for (a, b), (c, d) in zip(ujung, titik):
            biaya += 0.5 * (abs(a - c) + abs(b - d)) + (5 if a != c and b != d else 0)
            if (a, b) != (c, d):             # kakinya tidak menempel di lubang orang lain
                biaya += 90 * ((a, b) in _SEMUA_LUBANG) + 12 * len(_sekitar((a, b)))
        # Kabel lama yang lewat di bawah badan ini.
        return biaya + 4 * sum(q in self._titik for q in _isi_kotak(*kotak))

    # --- Jalur kabel -----------------------------------------------------

    def _jalan(self, awal, akhir, kaki, jaring, berbadan=True):
        """Garis patah dari lubang ke kaki, atau garis lurus jika tidak ada jalan."""
        if awal == akhir:
            return [awal, akhir]
        milik = {letak(k) for k in kaki}
        # Titik kisi yang tertutup badan, kecuali ujung badan komponen ini sendiri.
        tertutup, akhir_ = {}, len(self.pusat) - 1
        for i, ((j, _), q) in enumerate(zip(self.kunci, self.pusat)):
            if q:
                a, b, c, d = _kotak(j, *q)
                s = -6 if i == akhir_ and berbadan else 2
                for z in _isi_kotak(a - s, b - s, c + s, d + s):
                    tertutup[z] = tertutup.get(z, 0) + 30
        mulai, tuju = (_IX[awal[0]], _IY[awal[1]]), (_IX[akhir[0]], _IY[akhir[1]])
        rel_awal, rel_akhir = _IY[awal[1]], _IY[akhir[1]]
        antre, biaya, asal = [(0.0, 0, (*mulai, 0))], {(*mulai, 0): 0.0}, {}
        urut = 0
        while antre:
            _, _, kini = heapq.heappop(antre)
            ix, iy, lama = kini
            if (ix, iy) == tuju:
                garis = [(_XS[ix], _YS[iy])]
                while kini in asal:
                    kini = asal[kini]
                    garis.append((_XS[kini[0]], _YS[kini[1]]))
                return _rapikan(garis[::-1])
            for arah, dx, dy in ((1, 1, 0), (1, -1, 0), (2, 0, 1), (2, 0, -1)):
                jx, jy = ix + dx, iy + dy
                if not (0 <= jx < len(_XS) and 0 <= jy < len(_YS)):
                    continue
                a, b = (_XS[ix], _YS[iy]), (_XS[jx], _YS[jy])
                x = biaya[kini] + (abs(a[0] - b[0]) + abs(a[1] - b[1])) / 10
                if lama and arah != lama:
                    x += 2.2
                nama = _SEMUA_LUBANG.get(b)
                if nama and b not in milik and not (nama[0] in REL and nama[0] == jaring[0]):
                    x += 40                  # melewati lubang orang lain
                elif b != akhir and _dekat_lubang(b, milik):
                    x += 2.5
                if arah == 1 and jy in _BARIS_REL and not (jy == rel_awal and jaring[0] in REL):
                    x += 5                   # hanya menyusuri relnya sendiri
                if b != akhir:
                    x += tertutup.get(b, 0)
                dipakai = self._tepi.get((min(a, b), max(a, b)))
                if dipakai is not None and dipakai != jaring:
                    x += 14
                elif b in self._titik and self._titik[b] != jaring:
                    x += 1.6
                baru = (jx, jy, arah)
                if x < biaya.get(baru, math.inf) - 1e-9:
                    biaya[baru], asal[baru] = x, kini
                    urut += 1
                    sisa = (abs(_XS[jx] - akhir[0]) + abs(_YS[jy] - akhir[1])) / 10
                    heapq.heappush(antre, (x + sisa, urut, baru))
        return [awal, akhir]


@lru_cache(maxsize=None)
def _isi_kotak(a, b, c, d):
    """Titik kisi yang tertutup kotak ini."""
    return [(x, y) for x in _XS if a < x < c for y in _YS if b < y < d]


@lru_cache(maxsize=None)
def _sekitar(titik):
    return tuple(q for q in _SEMUA_LUBANG if math.dist(q, titik) <= 10.5 and q != titik)


def _dekat_lubang(titik, milik):
    return any(q not in milik for q in _sekitar(titik))


def _ruas(a, b):
    """Semua ruas kisi di antara dua titik yang segaris."""
    if a[1] == b[1]:
        i, j = sorted((_IX[a[0]], _IX[b[0]]))
        return [((_XS[k], a[1]), (_XS[k + 1], a[1])) for k in range(i, j)]
    if a[0] == b[0]:
        i, j = sorted((_IY[a[1]], _IY[b[1]]))
        return [((a[0], _YS[k]), (a[0], _YS[k + 1])) for k in range(i, j)]
    return []


def _rapikan(garis):
    """Hanya menyisakan ujung dan beloknya."""
    hasil = [garis[0]]
    for a, b, c in zip(garis, garis[1:], garis[2:]):
        if (a[0] == b[0]) != (b[0] == c[0]):
            hasil.append(b)
    return hasil + [garis[-1]]


_terakhir = []                     # beberapa susunan terakhir, supaya tidak dihitung ulang


def tata(papan):
    """Tata untuk isi papan ini. Bagian awal yang sama dengan susunan lama dipakai lagi."""
    kunci = tuple((b.jenis, b.kaki) for b in papan.bagian)
    letak = tuple(b.letak for b in papan.bagian)
    for t in _terakhir:
        if t.kunci == kunci and t.letak == letak:
            return t
    n, dasar = 0, None
    for t in _terakhir:
        sama = 0
        for a, b, p, q in zip(t.kunci, kunci, t.letak, letak):
            if a != b or p != q:
                break
            sama += 1
        if sama > n:
            n, dasar = sama, t
    baru = dasar.salin(n) if dasar else Tata()
    for (jenis, kaki), tempat in zip(kunci[n:], letak[n:]):
        baru.tambah(jenis, kaki, tempat)
    _terakhir.insert(0, baru)
    del _terakhir[6:]
    return baru


def di_kisi(jenis, x, y, arah):
    """Letak terdekat yang sah untuk badan komponen."""
    if jenis in ("U", "T"):
        arah = 1
    elif jenis in KAKI:
        arah = 1 if arah >= 0 else -1
    else:
        arah = max(arah, 0)
    a, b, c, d = _kotak(jenis, 0, 0, arah)
    calon = [z for z in _XS[1:] if z + a >= 116 and z + c <= 888]
    return min(calon, key=lambda z: abs(z - x)), min(_YS[2:-2], key=lambda z: abs(z - y)), arah


def putar(jenis, arah):
    """Arah berikutnya saat komponen diputar. IC hanya punya satu arah."""
    if jenis in ("U", "T"):
        return arah
    return -arah if jenis in KAKI else (arah + 1) % 4


def panjang(garis):
    return sum(math.dist(a, b) for a, b in zip(garis, garis[1:]))


def di_garis(garis, jarak):
    """Titik sejauh jarak dari awal garis."""
    for a, b in zip(garis, garis[1:]):
        d = math.dist(a, b)
        if jarak <= d and d:
            u = jarak / d
            return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        jarak -= d
    return garis[-1]


def ke_garis(garis, x, y):
    """Jarak sebuah titik ke garis patah."""
    hasil = math.inf
    for (ax, ay), (bx, by) in zip(garis, garis[1:]):
        dx, dy = bx - ax, by - ay
        u = ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1)
        u = min(max(u, 0.0), 1.0)
        hasil = min(hasil, math.dist((ax + u * dx, ay + u * dy), (x, y)))
    return hasil


def tengah(papan, i):
    """Titik di komponen nomor i: tengah badannya, atau tengah kabelnya."""
    t = tata(papan)
    if t.pusat[i]:
        return t.pusat[i][:2]
    garis = t.jalur[i][0]
    return di_garis(garis, panjang(garis) / 2)


def bagian_di(papan, x, y):
    """Nomor komponen di bawah mouse, atau None. Badan didahulukan, lalu kabel."""
    t = tata(papan)
    for i in reversed(range(len(t.kunci))):
        if t.pusat[i]:
            a, b, c, d = _kotak(t.kunci[i][0], *t.pusat[i])
            if a - 2 <= x <= c + 2 and b - 2 <= y <= d + 2:
                return i
    for i in reversed(range(len(t.kunci))):
        garis = t.jalur[i][0]
        if not t.pusat[i] and ke_garis(garis, x, y) < 7 and min(
                math.dist(garis[0], (x, y)), math.dist(garis[-1], (x, y))) > 11:
            return i
    return None


def kotak_badan(papan):
    """Kotak badan semua komponen, None untuk kabel."""
    t = tata(papan)
    return [_kotak(j, *q) if q else None for (j, _), q in zip(t.kunci, t.pusat)]
