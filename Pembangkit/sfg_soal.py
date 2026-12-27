"""Soal menyetel SFG-2110: sasaran acak, pemeriksaan, dan langkah penyelesaiannya."""

import math
import random
from dataclasses import dataclass

import satuan
from rangkaian import Bagian, Papan
from sfg import KotakPenguat, KotakRangkaian, tulis_frekuensi

JENIS = {"frek": "Frekuensi", "tegangan": "Tegangan", "duty": "Duty cycle", "offset": "Offset",
         "kecil": "Tegangan kecil", "beban": "Dengan beban 50 Ω"}
NAMA_BENTUK = {"sinus": "sinus", "kotak": "kotak", "segitiga": "segitiga"}
KESALAHAN = {
    "bentuk": "Bentuk gelombang keliru", "frek": "Frekuensi keliru",
    "satuan": "Salah menekan MHz, kHz, atau Hz", "tegangan": "Tegangan belum tepat",
    "redam": "Lupa −20 dB", "offset": "Offset belum tepat", "tarik": "Kenop OFFSET belum ditarik",
    "modus": "SWEEP, AM, atau FM masih menyala", "duty": "Duty cycle keliru", "beban": "Beban 50 Ω tertukar"}
DUA_REDAM = 0.15        # di bawah ini satu peredam saja membuat AMPL terlalu peka
_FREK = (25, 60, 120, 250, 400, 850, 1000, 1500, 2200, 3700, 5000, 8000, 12500, 20000, 45000, 75000,
         120000, 330000, 600000)
_FREK_MHZ = (1.2e6, 2.5e6, 4e6, 7.5e6, 10e6)


@dataclass(frozen=True)
class Soal:
    jenis: str
    bentuk: str
    f: int              # persepuluh hertz
    vpp: float          # volt puncak ke puncak yang terbaca di osiloskop
    offset: float = 0.0
    duty: int = 50
    beban: bool = False

    @property
    def tanya(self):
        angka, satu = tulis_frekuensi(self.f)
        angka = angka.rstrip("0").rstrip(".").replace(".", ",")
        baris = [f"Buat gelombang {NAMA_BENTUK[self.bentuk]} {angka} {satu}"]
        if self.jenis != "frek":
            baris.append(f"{satuan.tulis(self.vpp, 'V')}pp")
        if self.offset:
            tanda = "+" if self.offset > 0 else ""
            baris.append(f"offset {tanda}{satuan.tulis(self.offset, 'V')}")
        if self.duty != 50:
            baris.append(f"duty {self.duty}%")
        akhir = ", dengan beban 50 Ω terpasang." if self.beban else "."
        return ", ".join(baris) + akhir


def buat(jenis, acak=random):
    if jenis == "campur":
        jenis = acak.choice(list(JENIS))
    bentuk = "kotak" if jenis == "duty" else acak.choice(("sinus", "kotak", "segitiga"))
    f = acak.choice(_FREK)
    if jenis == "frek" and bentuk != "segitiga" and acak.random() < 0.35:
        f = acak.choice(_FREK_MHZ)
    vpp = {"kecil": (0.05, 0.1, 0.2, 0.25)}.get(jenis, (1.0, 2.0, 3.0, 4.0, 5.0))
    offset = acak.choice((-3.0, -2.0, -1.0, 1.0, 2.0, 3.0)) if jenis == "offset" else 0.0
    return Soal(jenis, bentuk, round(f * 10), acak.choice(vpp), offset,
                acak.choice((20, 25, 30, 40, 60, 70, 75, 80)) if jenis == "duty" else 50,
                jenis == "beban")


def periksa(s, meja):
    """(benar, pesan, jenis kesalahan) untuk setelan SFG sekarang."""
    g = meja.sfg
    if not g.nyala:
        return False, "SFG-nya masih mati. Tekan POWER.", ""
    if g.modus:
        return False, (f"{g.modus.upper()} masih menyala. Matikan dengan SHIFT "
                       f"{ {'sweep': '5', 'am': '.', 'fm': '4'}[g.modus]}, atau SHIFT 2."), "modus"
    if g.bentuk != s.bentuk:
        return False, (f"Gelombangnya masih {NAMA_BENTUK[g.bentuk]}. Tekan WAVE sampai lambang "
                       f"{NAMA_BENTUK[s.bentuk]} menyala."), "bentuk"
    if abs(g.f - s.f) > max(1, 0.002 * s.f):
        kali = g.f / s.f
        if any(abs(kali / x - 1) < 0.002 for x in (1e-6, 1e-3, 1e3, 1e6)):
            return False, "Angkanya benar, tetapi satuannya keliru: MHz, kHz, atau Hz.", "satuan"
        teks, satu = tulis_frekuensi(g.f)
        return False, f"Frekuensinya {teks.replace('.', ',')} {satu}.", "frek"
    if meja.beban != s.beban and s.jenis != "frek":
        return False, ("Beban 50 Ω-nya belum terpasang." if s.beban else
                       "Lepaskan dulu beban 50 Ω-nya."), "beban"
    if s.duty != g.duty and s.bentuk == "kotak":
        return False, f"Duty-nya {g.duty}%.", "duty"
    if s.jenis == "frek":
        return True, "Tepat!", ""
    vpp, offset = g.vpp * meja.bagian, g.offset_volt * meja.bagian
    if abs(vpp - s.vpp) > 0.08 * s.vpp:
        if vpp > 8 * s.vpp:
            return False, (f"Tegangannya {satuan.tulis(vpp, 'V', 2)}pp, jauh terlalu besar. Pakai "
                           "−20 dB."), "redam"
        return False, (f"Tegangannya {satuan.tulis(vpp, 'V', 2)}pp. Putar AMPL sambil melihat "
                       "osiloskop."), "tegangan"
    if abs(offset - s.offset) > max(0.15, 0.08 * abs(s.offset)):
        if s.offset and not g.offset_tarik:
            return False, "Offset baru bekerja setelah kenopnya ditarik (klik kenopnya).", "tarik"
        return False, (f"Offsetnya {satuan.tulis(offset, 'V', 2)}. Titik tengah gelombangnya harus "
                       f"di {satuan.tulis(s.offset, 'V')}."), "offset"
    return True, "Tepat!", ""


def langkah(s):
    """Urutan yang harus ditekan dan diputar."""
    angka, satu = tulis_frekuensi(s.f)
    angka = angka.rstrip("0").rstrip(".")
    baris = [f"WAVE sampai {NAMA_BENTUK[s.bentuk]} menyala.",
             f"{' '.join(angka)} {'Hz/%' if satu == 'Hz' else satu}"]
    if s.duty != 50:
        baris.append(f"SHIFT 7, lalu {' '.join(str(s.duty))} Hz/%")
    if s.beban:
        baris.append("Pasang beban 50 Ω. Tegangannya turun menjadi setengah.")
    if s.jenis == "kecil":
        baris.append("SHIFT 8, dan klik AMPL untuk menariknya. Dua kali −20 dB = seperseratus."
                     if s.vpp < DUA_REDAM else "SHIFT 8 (−20 dB), supaya AMPL mudah diatur.")
    if s.jenis != "frek":
        baris.append(f"Putar AMPL sampai osiloskop menunjukkan {satuan.tulis(s.vpp, 'V')}pp.")
    if s.offset:
        baris.append(f"Klik OFFSET untuk menariknya, lalu putar sampai titik tengahnya "
                     f"{satuan.tulis(s.offset, 'V')}.")
    return "\n".join(f"{i}. {b}" for i, b in enumerate(baris, 1))


def kerjakan(s, meja):
    """Menyetel SFG persis seperti yang diminta. Dipakai pengujian."""
    g = meja.sfg
    g.awal()
    while g.bentuk != s.bentuk:
        g.tekan("WAVE")
    g.f, g.duty, meja.beban = s.f, s.duty, s.beban
    g.redam = s.jenis == "kecil"
    g.ampl_tarik = g.redam and s.vpp < DUA_REDAM
    g.offset_tarik = bool(s.offset)
    g.atur("offset", s.offset / 10)
    kali = (0.1 if g.redam else 1) * (0.1 if g.ampl_tarik else 1)
    g.atur("ampl", (s.vpp / meja.bagian / kali / 20 - 0.02) / 0.98)


# --- Latihan harian ------------------------------------------------------

BANYAK = 5


def kunci(s):
    """Tulisan yang disimpan supaya soalnya bisa diulang."""
    return f"{s.jenis}|{s.bentuk}|{s.f}|{s.vpp}|{s.offset}|{s.duty}"


def dari_kunci(teks):
    """Kebalikan kunci(), atau None jika tidak terbaca."""
    try:
        jenis, bentuk, f, vpp, offset, duty = teks.split("|")
        s = Soal(jenis, bentuk, int(f), float(vpp), float(offset), int(duty), jenis == "beban")
    except ValueError:
        return None
    sah = jenis in JENIS and bentuk in NAMA_BENTUK and 1 <= s.f <= 10 ** 8 and 20 <= s.duty <= 80
    return s if sah else None


def susun(kemajuan, acak=random):
    """Soal ulangan yang jatuh tempo lebih dulu, lalu soal baru sampai lima."""
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo()) if s][:BANYAK]
    while len(daftar) < BANYAK:
        s = buat("campur", acak)
        if s not in daftar:
            daftar.append(s)
    return daftar


# --- Kotak misteri -------------------------------------------------------

@dataclass(frozen=True)
class Misteri:
    jenis: str          # "rendah", "tinggi", "penguat", "pembagi"
    nilai: float        # frekuensi potong dalam hertz, atau penguatan
    isi: tuple          # untuk membuat kotaknya

    @property
    def judul(self):
        return {"rendah": "Tapis lolos rendah", "tinggi": "Tapis lolos tinggi",
                "penguat": "Penguat", "pembagi": "Pembagi tegangan"}[self.jenis]

    @property
    def tanya(self):
        if self.jenis in ("rendah", "tinggi"):
            return "Di frekuensi berapa keluarannya tinggal 70% dari masukan?"
        return "Keluarannya berapa kali masukannya?"

    @property
    def satuan(self):
        return "Hz" if self.jenis in ("rendah", "tinggi") else "×"

    def kotak(self):
        if self.jenis == "penguat":
            return KotakPenguat(self.nilai, self.isi[0])
        a, b = ("C", "R") if self.jenis == "tinggi" else ("R", "R" if self.jenis == "pembagi"
                                                         else "C")
        x, y = self.isi

        def respon(f):
            """Penguatan kompleks, termasuk hambatan 50 ohm di dalam SFG."""
            w = 2j * math.pi * f
            if self.jenis == "rendah":
                return 1 / (1 + w * y * (x + 50))
            if self.jenis == "tinggi":
                return w * x * y / (1 + w * x * (y + 50))
            return complex(y / (x + y + 50))

        return KotakRangkaian(Papan([Bagian(a, ("GEN", "B2"), x), Bagian(b, ("B2", "-2"), y)]),
                              respon=respon)

    def jelaskan(self):
        if self.jenis in ("rendah", "tinggi"):
            arah = "di atas" if self.jenis == "rendah" else "di bawah"
            r, c = (self.isi if self.jenis == "rendah" else self.isi[::-1])
            return (f"Frekuensi potongnya {satuan.tulis(self.nilai, 'Hz', 2)}, dari R "
                    f"{satuan.tulis(r, 'Ω')} dan C {satuan.tulis(c, 'F')}. Sinyal {arah} "
                    "frekuensi itu makin mengecil.")
        if self.jenis == "penguat":
            return (f"Penguatannya {self.nilai:g} kali. Keluarannya terpotong di "
                    f"±{self.isi[0]:g} V, jadi masukannya harus cukup kecil.")
        return f"Keluarannya {satuan.tulis(self.nilai, '')}kali masukan, di semua frekuensi."


def misteri(acak=random):
    jenis = acak.choice(("rendah", "tinggi", "penguat", "pembagi"))
    if jenis == "penguat":
        return Misteri(jenis, acak.choice((3.0, 5.0, 8.0, 10.0)), (acak.choice((5.0, 9.0, 12.0)),))
    if jenis == "pembagi":
        r = acak.choice((1000.0, 4700.0, 10000.0))
        bagi = acak.choice((0.1, 0.2, 0.25, 0.5))
        return Misteri(jenis, bagi, (r * (1 - bagi) / bagi, r))
    r, c = acak.choice((1000.0, 2200.0, 4700.0, 10000.0)), acak.choice((1e-9, 1e-8, 4.7e-8, 1e-7))
    f = 1 / (2 * 3.14159265 * (r + 50) * c)
    return Misteri(jenis, f, (r, c) if jenis == "rendah" else (c, r))


def periksa_misteri(m, x):
    if abs(x / m.nilai - 1) <= (0.15 if m.satuan == "Hz" else 0.1):
        return "tepat", "Tepat!"
    if m.satuan == "Hz":
        return "salah", "Belum tepat. Putar frekuensinya sampai tinggi CH2 0,7 kali tinggi CH1."
    if m.jenis == "penguat" and x < m.nilai:
        return "salah", ("Belum tepat. Pastikan puncak CH2 tidak terpotong, lalu bagi Vpp CH2 dengan "
                         "Vpp CH1.")
    return "salah", "Belum tepat. Bagi Vpp CH2 dengan Vpp CH1."
