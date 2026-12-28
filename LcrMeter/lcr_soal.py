"""Soal mengukur dengan DE-5000: komponen acak, pemeriksaan, dan langkah penyelesaiannya."""

import random
from dataclasses import dataclass

import satuan
from de5000 import FREKUENSI, De5000, Dut
from lcr_komponen import Komponen, rupa_untuk

JENIS = {"nilai": "Nilai R, L, dan C", "rugi": "D, Q, dan ESR", "dcr": "Hambatan DC",
         "selisih": "Selisih dari nilai tertulis"}
KESALAHAN = {"satuan": "Salah awalan satuan", "frek": "Frekuensi uji keliru",
             "kedua": "Tertukar antara D, Q, dan ESR", "ac": "Tertukar antara DCR dan hambatan AC",
             "tanda": "Tanda plus atau minusnya terbalik", "baca": "Angkanya keliru dibaca"}
NAMA = {"R": "hambatan", "L": "induktansi", "C": "kapasitansi"}
SATUAN = {"R": "Ω", "L": "H", "C": "F"}


@dataclass(frozen=True)
class Soal:
    jenis: str
    apa: str                  # R, L, C, D, Q, ESR, DCR, atau %
    komponen: str             # R, L, atau C
    tertulis: float
    nilai: float
    esr: float
    frek: float

    @property
    def satuan(self):
        return {"ESR": "Ω", "DCR": "Ω", "%": "%"}.get(self.apa) or SATUAN.get(self.apa, "")

    @property
    def tanya(self):
        f = satuan.tulis(self.frek, "Hz")
        if self.apa == "DCR":
            return "Berapa hambatan DC (DCR) induktor ini?"
        if self.apa == "%":
            return (f"Tertulis {satuan.tulis(self.tertulis, SATUAN[self.komponen])}. Berapa persen "
                    f"selisih {NAMA[self.komponen]} sebenarnya, di {f}?")
        if self.apa in NAMA:
            return f"Berapa {NAMA[self.apa]} komponen ini di {f}?"
        return f"Berapa {self.apa} {'kapasitor' if self.komponen == 'C' else 'induktor'} ini di {f}?"

    @property
    def dut(self):
        return Dut(self.komponen, self.nilai, esr=self.esr)

    def buat_komponen(self):
        return Komponen("soal", "", self.dut, rupa_untuk(self.komponen, self.tertulis))


_DERET = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)


def _dekat(acak, x, persen):
    return float(f"{x * (1 + acak.uniform(-persen, persen) / 100):.4g}")


def frekuensi(komponen, nilai):
    """Frekuensi yang cocok untuk nilai ini."""
    if komponen == "R":
        return 1e3
    if komponen == "C":
        return 1e5 if nilai < 9e-10 else 1e4 if nilai < 9e-9 else 1e3 if nilai < 8e-6 else 120.0
    return 1e5 if nilai < 1.6e-4 else 1e4 if nilai < 9e-3 else 1e3 if nilai < 0.5 else 120.0


def buat(jenis, acak=random):
    if jenis == "campur":
        jenis = acak.choice(list(JENIS))
    e = acak.choice(_DERET)
    k = acak.choice({"nilai": "RLC", "rugi": "LC", "dcr": "L", "selisih": "C"}[jenis])
    if k == "R":
        tertulis = e * 10 ** acak.randint(1, 5)
        return Soal(jenis, "R", k, tertulis, _dekat(acak, tertulis, 4.5), 0.0, 1e3)
    if k == "C":
        pangkat = -5 if jenis == "rugi" else acak.choice((-10, -9, -8, -7, -5) if jenis == "nilai"
                                                        else (-9, -8, -7))
        tertulis = float(f"{e * 10.0 ** pangkat:.3g}")
        nilai = _dekat(acak, tertulis, 12 if pangkat == -5 else 9)
        if jenis == "selisih":                           # selisih yang hampir nol tidak ada gunanya
            nilai = _dekat(acak, tertulis * (1 + acak.choice((-1, 1)) * acak.uniform(0.025, 0.09)), 0)
        esr = _dekat(acak, 0.9 if pangkat == -5 else 0.4, 80)
    else:
        tertulis = float(f"{e * 10.0 ** acak.choice((-5, -4, -3)):.3g}")
        nilai, esr = _dekat(acak, tertulis, 9), _dekat(acak, 40 * tertulis ** 0.45, 40)
    f = 1e3 if jenis == "rugi" and k == "C" else frekuensi(k, tertulis)
    apa = {"nilai": k, "dcr": "DCR", "selisih": "%",
           "rugi": acak.choice(("D", "ESR") if k == "C" else ("Q", "ESR"))}[jenis]
    return Soal(jenis, apa, k, tertulis, nilai, esr, f)


# --- Jawaban benar dan penyebab jawaban yang salah -----------------------

def baca(s, mode=None, frek=None, kedua=None):
    """Bacaan alat yang sudah dinolkan."""
    a = De5000()
    a.awal()
    a.setel(mode or s.komponen, frek or s.frek, kedua)
    return a.ukur(s.dut)


def jawaban(s, frek=None):
    if s.apa == "DCR":
        return baca(s, "DCR").nilai
    if s.apa == "%":
        return 100 * (baca(s).nilai / s.tertulis - 1)
    if s.apa in NAMA:
        return baca(s, frek=frek).nilai
    return baca(s, frek=frek, kedua=s.apa).nilai2


def _sama(x, benar, s):
    if s.apa == "%":
        return abs(x - benar) <= 0.6
    kecil = {"D": 0.0021, "Q": 0.021, "ESR": 0.0021, "DCR": 0.021}.get(s.apa, 0.0)
    return abs(x - benar) <= max(0.012 * abs(benar), kecil)


def periksa(s, x):
    """(status, pesan, kesalahan)"""
    benar = jawaban(s)
    if _sama(x, benar, s):
        return "tepat", "Tepat!", ""
    if s.apa == "%":
        if _sama(-x, benar, s):
            return "hampir", "Angkanya benar, tandanya terbalik. Minus berarti lebih kecil.", "tanda"
        return "salah", "Belum tepat. Selisih = (hasil − tertulis) ÷ tertulis × 100%.", "baca"
    if s.satuan and x and any(_sama(x * 10.0 ** k, benar, s) for k in (-12, -9, -6, -3, 3, 6, 9, 12)):
        return "hampir", "Angkanya benar, tetapi awalan satuannya keliru.", "satuan"
    if s.apa in ("D", "Q", "ESR"):
        lain = {n: baca(s, kedua=n).nilai2 for n in ("D", "Q", "ESR") if n != s.apa}
        lain = {n: v for n, v in lain.items() if v is not None and _sama(x, v, s)}
        if lain:
            return "salah", f"Itu {next(iter(lain))}. Tekan D/Q/ESR/θ sampai tertulis {s.apa}.", "kedua"
    if s.apa == "DCR":
        for f in FREKUENSI:
            v = baca(s, "R", f).nilai
            if v is not None and _sama(x, v, s):
                return "salah", "Itu hambatan AC (Rs). Tekan LCR AUTO sampai tertulis DCR.", "ac"
    else:
        for f in FREKUENSI:
            v = jawaban(s, f) if f != s.frek else None
            if v is not None and _sama(x, v, s):
                return "salah", (f"Itu hasil di {satuan.tulis(f, 'Hz')}. Tekan FREQ sampai "
                                 f"{satuan.tulis(s.frek, 'Hz')}."), "frek"
    return "salah", "Belum tepat. Baca sekali lagi angka dan satuannya.", "baca"


def tulis_jawaban(s):
    if s.apa == "%":
        return f"{jawaban(s):+.1f}%".replace(".", ",").replace("-", "−")
    if not s.satuan:
        return f"{jawaban(s):.3g}".replace(".", ",")
    return satuan.tulis(jawaban(s), s.satuan, 4)


def langkah(s):
    if s.apa == "DCR":
        baris = ["Tekan LCR AUTO sampai tertulis DCR.", "Baca angka besarnya."]
    else:
        mode = s.komponen
        baris = [f"Tekan LCR AUTO sampai tertulis {mode}s." if s.apa in ("D", "Q", "ESR") else
                 f"Biarkan otomatis, atau tekan LCR AUTO sampai tertulis {mode}s."]
        if s.frek != 1e3:
            baris.append(f"Tekan FREQ sampai {satuan.tulis(s.frek, 'Hz')}.")
        if s.apa in ("D", "Q", "ESR"):
            awal = "D" if mode == "C" else "Q"
            baris.append(f"Layar atas menunjukkan {awal}." if awal == s.apa else
                         f"Tekan D/Q/ESR/θ sampai layar atas menunjukkan {s.apa}.")
        elif s.apa == "%":
            baris.append(f"Hasilnya {satuan.tulis(baca(s).nilai, SATUAN[mode], 4)}, dibanding "
                         f"{satuan.tulis(s.tertulis, SATUAN[mode])}.")
        else:
            baris.append("Baca angka besarnya.")
    baris.append(f"Jawabannya {tulis_jawaban(s)}.")
    return "\n".join(f"{i}. {b}" for i, b in enumerate(baris, 1))


# --- Latihan harian ------------------------------------------------------

BANYAK = 5


def kunci(s):
    return f"{s.jenis}|{s.apa}|{s.komponen}|{s.tertulis}|{s.nilai}|{s.esr}|{s.frek}"


def dari_kunci(teks):
    try:
        jenis, apa, komponen, *angka = teks.split("|")
        s = Soal(jenis, apa, komponen, *map(float, angka))
        sah = (jenis in JENIS and komponen in NAMA and s.frek in FREKUENSI and s.nilai > 0
               and s.tertulis > 0 and jawaban(s) is not None)
    except (ValueError, TypeError, KeyError):
        return None
    return s if sah else None


def susun(kemajuan, acak=random):
    """Soal ulangan yang jatuh tempo lebih dulu, lalu soal baru sampai lima."""
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo()) if s][:BANYAK]
    while len(daftar) < BANYAK:
        s = buat("campur", acak)
        if s not in daftar:
            daftar.append(s)
    return daftar
