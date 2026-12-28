"""Kasus DE-5000: menilai komponen yang dilepas dari barang rusak.

Setiap kasus berisi tiga atau empat komponen. Satu di antaranya rusak dengan salah satu cara di
bawah. Nilai yang sehat pun meleset sedikit, sesuai toleransinya.
"""

import random
from dataclasses import dataclass
from math import inf, pi

import satuan
from de5000 import De5000, Dut
from lcr_komponen import Komponen, rupa_untuk

SATUAN = {"R": "Ω", "L": "H", "C": "F"}


def tulis(nilai, jenis):
    """Seperti di komponennya: 1000 µF dan 0,22 Ω, bukan 1 mF dan 220 mΩ."""
    if jenis == "C" and nilai >= 1e-3:
        return f"{nilai * 1e6:.4g} µF"
    if jenis == "R" and nilai < 1:
        return f"{nilai:.2g} Ω".replace(".", ",")
    return satuan.tulis(nilai, SATUAN[jenis])


@dataclass(frozen=True)
class Bagian:
    nama: str                 # C1, L1, ...
    jenis: str
    nilai: float              # yang tertulis
    esr: float = 0.0
    bocor: float = inf
    rupa: str = ""            # "" berarti dipilihkan dari jenis dan nilainya
    tulisan: str = ""
    muatan: float = 0.0
    frek: float = 1e3         # frekuensi yang cocok untuk memeriksanya
    toleransi: float = 4.0    # persen


# --- Cara rusak: (Dut sehat, acak, frekuensi periksanya) -> Dut rusak ---------------------------

def _kering(d, a, f):
    return Dut("C", d.nilai * a.uniform(0.2, 0.42), d.esr * a.uniform(25, 60), d.bocor, 0.1)


def _menyusut(d, a, f):
    return Dut("C", d.nilai * a.uniform(0.25, 0.5), d.esr * a.uniform(1, 2), d.bocor)


def _tembus(d, a, f):
    return Dut("R", a.uniform(0.6, 3.5))


def _putus(d, a, f):
    return Dut("C", a.uniform(0.3e-12, 1.2e-12))


def _hubung(d, a, f):
    """Beberapa lilitan bersentuhan: L turun dan Q jatuh ke sekitar 1, DCR hampir tetap."""
    nilai = d.nilai * a.uniform(0.5, 0.65)
    return Dut("L", nilai, d.esr * 0.95, 2 * pi * f * nilai * a.uniform(0.7, 1.2), liar=d.liar)


def _retak(d, a, f):
    """Inti feritnya retak: L turun jauh, Q masih wajar."""
    return Dut("L", d.nilai * a.uniform(0.28, 0.45), d.esr, d.bocor, liar=d.liar)


def _naik(d, a, f):
    return Dut("R", d.nilai * a.uniform(1.8, 3.4))


CARA = {"kering": (_kering, "{} mengering, ganti"), "menyusut": (_menyusut, "{} nilainya turun, ganti"),
        "tembus": (_tembus, "{} korslet, ganti"), "putus": (_putus, "{} putus, ganti"),
        "hubung": (_hubung, "{} lilitannya korslet"), "retak": (_retak, "{} inti feritnya retak"),
        "naik": (_naik, "{} hambatannya naik, ganti")}


@dataclass(frozen=True)
class KasusLcr:
    kunci: str                # disimpan di lcr.json, jangan diubah
    judul: str
    cerita: str
    bagian: tuple
    rusak: tuple              # ((nama bagian, cara rusak), ...)
    nol: bool = True          # False: kabel jepitnya belum dinolkan, dan ceritanya memintanya

    @property
    def tindakan(self):
        return {f"{n}|{c}": CARA[c][1].format(n) for n, c in self.rusak}

    def komponen(self, rusak=None, acak=random):
        """Semua komponennya, urut seperti di papan. rusak: "C1|kering" atau None."""
        nama, _, cara = (rusak or "||").partition("|")
        hasil = []
        for b in self.bagian:
            d = Dut(b.jenis, b.nilai * (1 + acak.uniform(-b.toleransi, b.toleransi) / 100),
                    b.esr * acak.uniform(0.85, 1.15), b.bocor,
                    0.02 if b.jenis == "C" and b.nilai > 9e-6 else 0.0)
            if b.nama == nama:
                d = CARA[cara][0](d, acak, b.frek)
            rupa = ({"rupa": b.rupa, "tulisan": b.tulisan} if b.rupa else
                    rupa_untuk(b.jenis, b.nilai))
            hasil.append(Komponen(b.nama, f"{b.nama}, tertulis {tulis(b.nilai, b.jenis)}",
                                  d, {**rupa, "label": b.nama}, "", b.muatan))
        return hasil


def _elko(nama, nilai, esr, muatan=0.0):
    return Bagian(nama, "C", nilai, esr, 5e5, muatan=muatan, frek=120.0, toleransi=9)


DAFTAR = (
    KasusLcr("adaptor", "Adaptor TV berdengung",
             "TV-nya menyala dengan garis yang berjalan dan suara dengung. Tegangannya sudah "
             "diperiksa: "
             "riaknya besar. Komponen penyaringnya sudah dilepas. C1 mungkin masih berisi.",
             (_elko("C1", 1e-3, 0.045, 16.0), _elko("C2", 4.7e-4, 0.07),
              Bagian("L1", "L", 4.7e-5, 0.25, frek=1e5), Bagian("R1", "R", 10.0)),
             (("C1", "kering"), ("C2", "kering"), ("L1", "hubung"), ("R1", "putus"))),
    KasusLcr("crossover", "Nada tinggi hilang sebelah",
             "Kotak speaker kiri terdengar pengap. Komponen pembagi nadanya dilepas satu per satu, "
             "bersama tweeternya yang 8 Ω.",
             (Bagian("C1", "C", 4.7e-6, 0.02), Bagian("L1", "L", 3.3e-4, 0.35, frek=1e4),
              Bagian("R1", "R", 8.2), Bagian("SP", "L", 6e-5, 6.6, rupa="speaker", tulisan="8Ω 20W",
                                             frek=1e4)),
             (("C1", "menyusut"), ("C1", "putus"), ("L1", "putus"), ("SP", "putus"), ("R1", "naik"))),
    KasusLcr("led", "Lampu LED tidak mau menyala",
             "Papan driver lampu LED ini mati, dan sekringnya sudah diganti. R1 adalah pengukur "
             "arusnya, "
             "0,22 Ω, jadi nolkan dulu kabel jepitnya.",
             (_elko("C1", 2.2e-5, 0.4), Bagian("C2", "C", 2.2e-9, 1.2, frek=1e4),
              Bagian("T1", "L", 1.5e-3, 1.9, rupa="trafo", tulisan="1,5mH", frek=1e4),
              Bagian("R1", "R", 0.22, rupa="semen", tulisan="1W 0R22J")),
             (("T1", "hubung"), ("C1", "kering"), ("R1", "naik"), ("C2", "tembus")), nol=False),
    KasusLcr("radio", "Radio yang stasiunnya bergeser",
             "Skala radionya tidak cocok lagi, stasiun yang biasa ditemukan jauh di atasnya. Penalanya "
             "terdiri dari L1 dan C1, dengan C2 sebagai penghalus catu dayanya.",
             (Bagian("L1", "L", 1e-4, 1.1, frek=1e5), Bagian("C1", "C", 2.2e-10, 1.5, frek=1e5),
              _elko("C2", 1e-4, 0.2)),
             (("L1", "retak"), ("L1", "hubung"), ("C1", "menyusut"), ("C2", "kering"))),
    KasusLcr("relay", "Relay kipas diam",
             "Kipasnya tidak pernah berputar, relaynya juga tidak berbunyi klik. K1 adalah kumparan "
             "relay 12 V, seharusnya sekitar 360 Ω.",
             (Bagian("K1", "L", 0.33, 360.0, rupa="drum", tulisan="RELAY", frek=120.0, toleransi=6),
              Bagian("C1", "C", 1e-7, 0.4), Bagian("R1", "R", 1000.0)),
             (("K1", "putus"), ("C1", "tembus"), ("R1", "putus"), ("C1", "menyusut"))),
    KasusLcr("stereo", "Suara kiri dan kanan berbeda",
             "Filter nada penguat ini punya dua sisi yang seharusnya sama. C1 dan R1 di kiri, C2 "
             "dan R2 "
             "di kanan. REL % memudahkan membandingkannya.",
             (Bagian("C1", "C", 4.7e-8, 0.5), Bagian("C2", "C", 4.7e-8, 0.5), Bagian("R1", "R", 1e4),
              Bagian("R2", "R", 1e4)),
             (("C1", "menyusut"), ("C2", "menyusut"), ("R1", "naik"), ("R2", "naik"))),
)


# --- Yang terbaca pada komponen yang rusak -------------------------------

def _baca(dut, mode, frek, kedua=None):
    a = De5000()
    a.awal()
    a.setel(mode, frek, kedua)
    return a.ukur(dut)


def _tulis(b):
    return f"{b.angka.replace('.', ',')} {b.satuan}" if b.kode == "pas" else "OL"


def bukti(kasus, rusak, komponen):
    """Kalimat tentang komponen yang rusak, dengan angka yang benar-benar terbaca di alatnya."""
    nama, _, cara = rusak.partition("|")
    b = next(x for x in kasus.bagian if x.nama == nama)
    d = next(k for k in komponen if k.kunci == nama).dut
    tertulis = tulis(b.nilai, b.jenis)
    if cara == "putus":
        return f"{nama} putus: DCR-nya OL, dan sebagai kapasitor hanya terbaca sekitar 1 pF."
    if cara == "tembus":
        return f"{nama} terbaca sebagai hambatan, {_tulis(_baca(d, 'DCR',
                                                                b.frek))}. Kapasitor yang sehat OL."
    if cara == "naik":
        return f"{nama} terbaca {_tulis(_baca(d, 'R', b.frek))}, padahal tertulis {tertulis}."
    if cara in ("kering", "menyusut"):
        c, e = _baca(d, "C", b.frek), _baca(d, "C", 1e3, "ESR")
        hasil = f"{nama} terbaca {_tulis(c)}, padahal tertulis {tertulis}."
        return hasil if cara == "menyusut" else (
            f"{hasil} ESR-nya {e.angka2.replace('.', ',')} {e.satuan2}, seharusnya di bawah "
            f"{tulis(max(0.1, 3 * b.esr), 'R')}.")
    x = _baca(d, "L", b.frek, "Q")
    q = x.angka2.replace(".", ",")
    akhir = (f"Q-nya jatuh ke {q} walaupun DCR-nya hampir normal." if cara == "hubung" else
             f"Q-nya masih {q}, jadi lilitannya utuh. Intinya yang rusak.")
    return f"{nama} terbaca {_tulis(x)}, padahal tertulis {tertulis}. {akhir}"
