"""Menghitung apa yang ditunjukkan jarum saat probe menyentuh sesuatu.

Apa pun yang diukur diringkas menjadi rangkaian pengganti (Setara): sebuah
sumber tegangan dengan hambatan seri. Dari situ jarum dihitung seperti pada
alat asli, termasuk sekring yang putus dan titik nol ohm yang bergeser.
"""

from dataclasses import dataclass
from math import inf

import meter

BATERAI_DALAM = 3.0     # dua baterai 1,5 V di dalam alat
ARUS_SEKRING = 0.5      # ampere
JARUM_MENTOK = 1.03

# Posisi kenop 0 ohm (-1 sampai 1) yang membuat jarum tepat di nol. Setiap batas
# ukur berbeda sedikit, sehingga kalibrasi diulang setiap kali batas diganti.
_ADJ_PAS = {("OHM", 1): 0.45, ("OHM", 10): 0.15, ("OHM", 100): -0.10, ("OHM", 1000): -0.30,
            ("OHM", 100000): 0.30, ("CAP", 10): 0.30, ("NULL", 5): -0.20, ("NULL", 25): -0.20}


@dataclass(frozen=True)
class Setara:
    """Yang terlihat dari ujung probe merah terhadap probe hitam."""
    dc: float = 0.0
    ac: float = 0.0
    r: float = 0.0          # hambatan seri; inf berarti terputus
    jatuh: float = 0.0      # tegangan maju dioda
    kapasitas: float = 0.0  # farad


@dataclass(frozen=True)
class Bacaan:
    """Hasil pengukuran.

    kode: off      sakelar di OFF
          lepas    probe belum menyentuh dua titik
          nol      kedua ujung probe disatukan
          pas      jarum menunjukkan nilai yang bisa dibaca
          buka     ohm: tidak tersambung, jarum diam di tak hingga
          ayun     kapasitor sedang diisi: jarum berayun ke posisi, lalu kembali
          lebih    melebihi batas ukur
          terbalik polaritas probe terbalik
          fungsi   fungsi sakelar tidak cocok dengan yang diukur
          bahaya   ada tegangan saat sakelar di ohm, atau arus langsung ke sumber
          putus    sekring baru saja putus
          sekring  sekring sudah putus, alat mati
    """
    kode: str
    posisi: float = 0.0
    nilai: float = 0.0  # menurut jarum, dalam V, A, ohm, atau farad
    tau: float = 0.0    # lama ayunan kapasitor, detik
    jenis: str = ""     # untuk kode "fungsi": fungsi sakelar yang seharusnya


def adj_pas(batas):
    """Posisi kenop yang membuat kalibrasi tepat pada batas ukur ini."""
    return _ADJ_PAS[batas.fungsi, batas.nilai]


def geser_nol(batas, adj):
    """0.0 = kalibrasi pas. Negatif berarti jarum terlalu ke kiri."""
    return 0.10 * (adj - adj_pas(batas))


def _hambatan_volt(batas):
    if batas.fungsi == "NULL":
        per_volt = 40000
    else:
        per_volt = 20000 if batas.fungsi == "DCV" and batas.nilai <= 50 else 9000
    return batas.maks * per_volt


def hambatan_arus(batas):
    jatuh = 0.1 if batas.satuan == "µA" else 0.25  # dari buku manual
    return jatuh / (batas.nilai * batas.basis)


def ukur(batas, setara, adj=0.0, sekring=True, daya=1.0):
    """daya: kekuatan baterai di dalam alat, 1.0 = baru."""
    if batas is None:
        return Bacaan("off")
    if not sekring:
        return Bacaan("sekring")
    if setara is None:
        # Di ±DCV jarum berdiri di tengah walaupun probe belum menyentuh apa pun.
        return Bacaan("lepas", 0.5 + geser_nol(batas, adj) if batas.fungsi == "NULL" else 0.0)
    if batas.fungsi in ("OHM", "CAP"):
        return (_ohm if batas.fungsi == "OHM" else _cap)(batas, setara, adj, daya)
    return {"DCV": _dcv, "ACV": _acv, "DCA": _dca, "NULL": _null}[batas.fungsi](
        batas, setara, adj)


def _arah(batas, nilai):
    """Bacaan untuk volt dan arus, setelah nilainya diketahui."""
    penuh = batas.nilai * batas.basis
    if nilai < -0.002 * penuh:
        return Bacaan("terbalik", max(nilai / penuh, -0.05), nilai)
    if nilai > batas.maks * batas.basis * 1.000001:
        return Bacaan("lebih", min(nilai / penuh, JARUM_MENTOK), nilai)
    return Bacaan("pas", meter.posisi_jarum(batas, nilai / batas.basis), nilai)


def _dcv(batas, s, _):
    if s.ac:
        return Bacaan("fungsi", jenis="ACV")  # rata-rata tegangan bolak-balik adalah nol
    dalam = _hambatan_volt(batas)
    return _arah(batas, s.dc * dalam / (dalam + s.r))


def _null(batas, s, adj):
    """±DCV: nol di tengah, jadi polaritas terbaca tanpa menukar probe."""
    nol = 0.5 + geser_nol(batas, adj)
    if s.ac:
        return Bacaan("fungsi", nol, jenis="ACV")
    dalam = _hambatan_volt(batas)
    volt = s.dc * dalam / (dalam + s.r)
    posisi = nol + volt / (2 * batas.nilai)
    if abs(volt) > batas.nilai * 1.000001:
        return Bacaan("lebih", max(-0.05, min(posisi, JARUM_MENTOK)), volt)
    return Bacaan("pas", posisi, (posisi - 0.5) * 2 * batas.nilai)


def _cap(batas, s, adj, daya):
    """C(µF): yang dibaca adalah ayunan terjauh jarum saat kapasitor terisi."""
    if not s.kapasitas:
        return _ohm(meter.OHM[4], s, adj, daya)
    if s.dc or s.ac:
        return Bacaan("bahaya", JARUM_MENTOK)
    posisi = (1 + geser_nol(batas, adj)) * daya * meter.posisi_angka("C", s.kapasitas * 1e6)
    kode = "lebih" if s.kapasitas > batas.nilai * batas.basis * 1.000001 else "ayun"
    # Lamanya dibatasi supaya ayunannya sempat dibaca, tetapi tidak terlalu lama.
    tau = min(max(2e6 * s.kapasitas, 1.2), 8.0)
    return Bacaan(kode, min(posisi, JARUM_MENTOK), meter.angka_di("C", posisi) * 1e-6, tau)


def _acv(batas, s, _):
    if s.dc:
        return Bacaan("fungsi", jenis="DCV")
    dalam = _hambatan_volt(batas)
    return _arah(batas, s.ac * dalam / (dalam + s.r))


def _dca(batas, s, _):
    dalam = hambatan_arus(batas)
    arus = (s.dc or s.ac) / (dalam + s.r)
    arah = JARUM_MENTOK if arus >= 0 else -0.05
    if abs(arus) > ARUS_SEKRING:
        return Bacaan("putus", arah)
    if (s.dc or s.ac) and s.r < 5:  # hampir tanpa beban: langsung ke sumber
        return Bacaan("bahaya", arah)
    if s.ac:
        return Bacaan("fungsi", jenis="ACV")
    return _arah(batas, arus)


def _ohm(batas, s, adj, daya):
    tengah = meter.OHM_TENGAH * batas.nilai  # sama dengan hambatan dalam alat
    if abs(s.dc) > 0.01 or s.ac:
        if abs(s.dc or s.ac) / (tengah + s.r) > ARUS_SEKRING:
            return Bacaan("putus", JARUM_MENTOK)
        return Bacaan("bahaya", JARUM_MENTOK)
    nol = (1 + geser_nol(batas, adj)) * daya
    if s.kapasitas:
        return Bacaan("ayun", min(nol, JARUM_MENTOK), tau=tengah * s.kapasitas)
    if s.r == inf:
        return Bacaan("buka", nilai=inf)
    posisi = nol * (1 - s.jatuh / BATERAI_DALAM) * tengah / (tengah + s.r)
    return Bacaan("pas", min(posisi, JARUM_MENTOK), max(tengah / posisi - tengah, 0.0))
