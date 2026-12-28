"""Komponen untuk diukur dengan DE-5000: nilai sebenarnya dan rupanya."""

import math
from dataclasses import dataclass, field

from de5000 import Dut


@dataclass(frozen=True)
class Komponen:
    kunci: str
    nama: str
    dut: Dut
    rupa: dict = field(hash=False)
    uraian: str = ""
    muatan: float = 0.0       # volt yang masih tersimpan di kapasitornya


def _k(kunci, nama, dut, uraian, muatan=0.0, **rupa):
    return Komponen(kunci, nama, dut, rupa, uraian, muatan)


SEMUA = {k.kunci: k for k in (
    _k("r10", "Resistor 10 Ω", Dut("R", 9.91), "Gelang cokelat, hitam, hitam.", rupa="resistor",
       kode=10),
    _k("r4k7", "Resistor 4,7 kΩ", Dut("R", 4652.0), "Gelang kuning, ungu, merah: 4,7 kΩ ±5%.",
       rupa="resistor", kode=4700),
    _k("r1m", "Resistor 1 MΩ", Dut("R", 1.013e6, liar=0), "Gelang cokelat, hitam, hijau.",
       rupa="resistor", kode=1e6),
    _k("shunt", "Resistor 0,22 Ω", Dut("R", 0.221), "Kabel jepitnya sendiri sekitar 0,09 Ω, jadi "
       "nolkan dulu dengan CAL.", rupa="semen", tulisan="5W 0R22J"),
    _k("c22p", "Keramik 22 pF", Dut("C", 2.21e-11, esr=1.5), "Tulisan 22 berarti 22 pF. Pakai "
       "frekuensi tinggi.", rupa="keramik", tulisan="22"),
    _k("c103", "Keramik 10 nF", Dut("C", 9.2e-9, esr=2.0, bocor=9e6, turun=0.004),
       "Kode 103: 10 diikuti tiga nol, dalam pF.", rupa="keramik", tulisan="103"),
    _k("c104", "Film 100 nF", Dut("C", 9.86e-8, esr=0.12), "Kode 104 = 100 nF. Ruginya sangat "
       "kecil.", rupa="film", tulisan="104J"),
    _k("c105", "Film 1 µF", Dut("C", 1.018e-6, esr=0.06), "Kode 105 = 1 µF.", rupa="film",
       tulisan="105K", bawah="250V"),
    _k("elko", "Elektrolit 100 µF", Dut("C", 1.04e-4, esr=0.19, bocor=6e5, turun=0.02),
       "Masih baik. Ukur di 100 atau 120 Hz.", rupa="elko", tulisan="100µF"),
    _k("kering", "Elektrolit 100 µF, bekas", Dut("C", 4.3e-5, esr=7.2, bocor=6e5, turun=0.1),
       "Dari catu daya yang berdengung. Bandingkan C dan ESR-nya dengan yang baik.", rupa="elko",
       tulisan="100µF"),
    _k("isi", "Elektrolit 470 µF, 35 V", Dut("C", 4.62e-4, esr=0.09, bocor=2e5, turun=0.02),
       "Baru dilepas dari catu daya, mungkin masih berisi.", muatan=24.0, rupa="elko",
       tulisan="470µF", bawah="35V"),
    _k("l10u", "Induktor 10 µH", Dut("L", 1.03e-5, esr=0.43, liar=1.2e-11), "Gelang cokelat, hitam, "
       "hitam, dalam µH.", rupa="choke", kode=10, tol=10),
    _k("l1m", "Induktor 1 mH", Dut("L", 1.02e-3, esr=2.4, liar=2e-11), "Tulisan 102: 10 diikuti dua "
       "nol, dalam µH.", rupa="drum", tulisan="102"),
    _k("toroid", "Toroid 220 µH", Dut("L", 2.26e-4, esr=0.12, liar=3e-11, bocor=9e3),
       "Kawat tebal di inti cincin.", rupa="toroid"),
    _k("hubung", "Induktor 1 mH, bekas", Dut("L", 5.9e-4, esr=2.3, liar=2e-11, bocor=9.0),
       "Sebagian lilitannya bersentuhan. DCR-nya hampir normal, tetapi Q-nya sangat rendah.",
       rupa="drum", tulisan="102"),
    _k("speaker", "Speaker 8 Ω", Dut("L", 4.1e-4, esr=6.7, bocor=60.0), "8 Ω adalah impedansinya. "
       "DCR-nya lebih kecil.", rupa="speaker", tulisan="8Ω 5W"),
    _k("trafo", "Primer trafo 220 V", Dut("L", 11.8, esr=412.0, bocor=1.6e5, liar=2e-10),
       "Induktansinya besar, jadi ukur di 100 atau 120 Hz. Lepaskan dulu dari listrik.",
       rupa="trafo", tulisan="220V", bawah="12V 1A"),
)}

KELOMPOK = {
    "Kapasitor": ("c104", "c22p", "c103", "c105", "elko", "kering"),
    "Induktor": ("l1m", "l10u", "toroid", "hubung", "speaker", "trafo"),
    "Resistor": ("r4k7", "r10", "r1m", "shunt"),
    "Kapasitor berisi": ("isi",),
}


def pilih(*kunci):
    return [SEMUA[k] for k in kunci]


def kotak_sortir(acak, nominal=1e-8, tulisan="103"):
    """Enam kapasitor sejenis: dua sampai empat di dalam 5%, sisanya di luar, urutannya acak."""
    lulus = acak.choice((2, 3, 4))
    beda = [acak.uniform(-0.04, 0.04) if i < lulus else
            acak.choice((-1, 1)) * acak.uniform(0.065, 0.16) for i in range(6)]
    acak.shuffle(beda)
    return [Komponen(f"s{i}", f"Kapasitor {i + 1}", Dut("C", nominal * (1 + b), esr=0.6),
                     {"rupa": "film", "tulisan": tulisan + "J", "bawah": f"no. {i + 1}"},
                     "Nilai tertulisnya 10 nF ±5%.") for i, b in enumerate(beda)]


def sepasang(selisih=0.052, dasar=9.71e-8):
    """Dua kapasitor 100 nF yang akan dibandingkan."""
    return [Komponen(f"p{i}", f"Kapasitor {i + 1}", Dut("C", dasar * (1 + i * selisih), esr=0.12),
                     {"rupa": "film", "tulisan": "104J", "bawah": f"no. {i + 1}"}) for i in (0, 1)]


# --- Tulisan di badan komponen -------------------------------------------

def kode_tiga(nilai, dasar):
    """100 nF dengan dasar 1 pF -> "104". Di bawah 100 ditulis apa adanya."""
    x = nilai / dasar
    if x < 99.5:
        return f"{x:.2g}".replace(".", "R") if x < 9.95 else f"{x:.0f}"
    pangkat = math.floor(math.log10(x) + 1e-9) - 1
    return f"{round(x / 10 ** pangkat)}{pangkat}"


def rupa_untuk(jenis, tertulis):
    """Rupa yang masuk akal untuk komponen dengan nilai tertulis ini."""
    if jenis == "R":
        return {"rupa": "resistor", "kode": tertulis}
    if jenis == "C":
        if tertulis >= 9.9e-6:
            return {"rupa": "elko", "tulisan": f"{tertulis * 1e6:g}µF"}
        return {"rupa": "film" if tertulis >= 9.9e-9 else "keramik",
                "tulisan": kode_tiga(tertulis, 1e-12) + ("J" if tertulis >= 9.9e-9 else "")}
    if tertulis < 0.99e-4:
        return {"rupa": "choke", "kode": tertulis * 1e6, "tol": 10}
    return {"rupa": "drum", "tulisan": kode_tiga(tertulis, 1e-6)}
