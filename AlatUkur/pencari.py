"""Mencari pelajaran, tugas, bagian panel, proyek, kasus, dan lembar di semua alat. Tanpa Qt."""

import difflib
import re
from dataclasses import dataclass, field

JENIS = {"pelajaran": "Pelajaran", "tugas": "Tugas", "bagian": "Bagian alat", "proyek": "Proyek",
         "kasus": "Kasus", "lembar": "Lembar kerja"}
_BOBOT = {"pelajaran": 3, "proyek": 2, "kasus": 2, "tugas": 1, "lembar": 1, "bagian": 0}
_GANTI = str.maketrans({"²": "2", "µ": "u", "μ": "u", "θ": " fase ", "Ω": " ohm ", "−": "-"})
# Kata-kata yang artinya sama. Yang mana pun yang diketik, semuanya ikut dicari.
SERUPA = ("kapasitor kondensator", "elektrolit elko elco", "induktor kumparan coil",
          "hambatan tahanan resistansi", "tegangan voltase volt", "arus ampere", "catu psu",
          "riak ripple", "derau noise", "pemicu trigger", "korslet konslet short", "uart serial",
          "menolkan kalibrasi", "gnd ground", "cuplik sampling", "gelombang sinyal", "naik rising",
          "turun falling", "multimeter avometer")
SEBUTAN = {k: tuple(x.split()) for x in SERUPA for k in x.split()}
SEDIKIT = 6                   # di bawah ini, hasil yang kurang satu kata ikut ditampilkan
_AWALAN = re.compile(r"^(meng|meny|mem|men|me|peng|peny|pem|pen|pe|ber|ter|di)(?=\w{4})")
_AKHIRAN = re.compile(r"(?<=\w{4})(kannya|kan|nya|an)$")


@dataclass(frozen=True)
class Temuan:
    alat: str                 # kunci alatnya
    jenis: str                # kunci di JENIS
    kunci: str
    judul: str
    isi: str = ""
    nomor: int = 0            # urutan pelajaran, 0 jika tidak bernomor
    kata_judul: tuple = field(default=(), compare=False)
    kata_isi: frozenset = field(default=frozenset(), compare=False)


def kata(teks):
    """"D/Q/ESR/θ" -> ["d", "q", "esr", "fase"]"""
    return re.findall(r"[a-z0-9%]+", teks.translate(_GANTI).lower())


def butir(alat, jenis, kunci, judul, isi="", nomor=0):
    return Temuan(alat, jenis, kunci, judul, isi, nomor, tuple(kata(judul)), frozenset(kata(isi)))


def dasar(k):
    """Kata tanpa imbuhan yang umum: "mengukurnya" -> "ukur"."""
    return _AKHIRAN.sub("", _AWALAN.sub("", k))


def _nilai(k, t):
    """Seberapa cocok satu kata dengan satu butir. 0: tidak ada sama sekali."""
    if k in t.kata_judul:
        return 12
    if any(x.startswith(k) for x in t.kata_judul):
        return 9
    if len(k) > 3 and any(k in x for x in t.kata_judul):
        return 6
    if k in t.kata_isi:
        return 4
    if len(k) > 1 and any(x.startswith(k) for x in t.kata_isi):
        return 2
    return 1 if len(k) > 3 and any(k in x for x in t.kata_isi) else 0


def _terbaik(k, t, nama):
    """Nilai kata ini, sebutan lainnya, atau bentuk dasarnya. nama: kata pada nama alatnya."""
    calon = {k, *SEBUTAN.get(k, ()), dasar(k)} - {""}
    lain = max((_nilai(x, t) - 1 for x in calon - {k}), default=0)      # kata aslinya didahulukan
    return max(_nilai(k, t), lain, 3 if calon & nama else 0)


def cari(teks, semua, nama=None, paling=30):
    """Butir yang memuat semua kata di teks, yang paling cocok lebih dulu. nama: {alat: namanya}

    Jika hasilnya sedikit, yang kurang satu kata ikut ditampilkan di bawahnya.
    """
    dicari = kata(teks)
    if not dicari:
        return []
    nama = {k: set(kata(x)) for k, x in (nama or {}).items()}
    hasil = []
    for urut, t in enumerate(semua):
        nilai = [_terbaik(k, t, nama.get(t.alat, set())) for k in dicari]
        kurang = nilai.count(0)
        if kurang <= (len(dicari) > 1):
            hasil.append((kurang, -sum(nilai) - _BOBOT[t.jenis] / 10, urut, t))
    hasil.sort(key=lambda x: x[:3])
    lengkap = sum(x[0] == 0 for x in hasil)
    return [x[3] for x in hasil[:paling if lengkap < SEDIKIT else lengkap][:paling]]


def saran(teks, semua):
    """Kata yang mirip, untuk salah ketik. "" jika tidak ada yang mirip."""
    ada = {k for t in semua for k in (*t.kata_judul, *t.kata_isi) if len(k) > 3}
    hasil, berubah = [], False
    for k in kata(teks):
        if k in ada or k in SEBUTAN or any(x.startswith(k) for x in ada):
            hasil.append(k)
            continue
        mirip = difflib.get_close_matches(k, sorted(ada | set(SEBUTAN)), 1, 0.72)
        if not mirip:
            return ""
        hasil.append(mirip[0])
        berubah = True
    return " ".join(hasil) if berubah else ""


def cuplikan(teks, t, panjang=110):
    """Potongan isi di sekitar kata yang dicari."""
    isi = " ".join(t.isi.replace("•", " ").split())
    letak = -1
    for k in kata(teks):
        for x in (k, *SEBUTAN.get(k, ()), dasar(k)):
            letak = isi.lower().find(x)
            if letak >= 0:
                break
        if letak >= 0:
            break
    if letak < panjang * 0.7:
        return isi[:panjang].rstrip() + ("…" if len(isi) > panjang else "")
    awal = isi.rfind(" ", 0, letak - 30) + 1
    return "…" + isi[awal:awal + panjang].rstrip() + ("…" if len(isi) > awal + panjang else "")
