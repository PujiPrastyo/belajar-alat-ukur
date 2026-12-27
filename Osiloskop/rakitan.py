"""Contoh rangkaian dan tantangan untuk papan rakit."""

from dataclasses import dataclass, field
from typing import Callable

from rangkaian import Bagian, Papan, Rakitan, _rel
from sinyal import Gelombang


def _isi(*baris):
    """('R', 'GEN B2', 1000) menjadi Bagian. Potensiometer bisa ditambah posisinya."""
    return [Bagian(jenis, tuple(kaki.split()), float(nilai), *posisi)
            for jenis, kaki, nilai, *posisi in baris]


_BIAS = (("C", "GEN B2", 1e-5), ("R", "+2 B2", 47e3), ("R", "B2 -2", 1e4), ("Q", "B2 A4 C4", 0),
         ("R", "+4 A4", 4700), ("R", "C4 -4", 1000), ("C", "A4 A6", 1e-5), ("R", "A6 -6", 1e5))
_KEDIP = (("T", "+4 -3 C2 C2 A3 C4", 0), ("R", "+3 A3", 10e3), ("R", "A3 C2", 68e3),
          ("C", "C2 -1", 1e-5), ("R", "C4 C5", 470), ("L", "C5 -6", 0))
# PWM: dua dioda memisahkan jalur mengisi dan mengosongkan, potensiometer membagi waktunya.
_PWM = (("T", "+4 -3 C2 C2 A3 C4", 0), ("R", "+3 A3", 1e3), ("D", "A3 A2", 0), ("D", "B1 A3", 0),
        ("V", "A2 C2 B1", 1e5, 0.5), ("C", "C2 -1", 1e-7), ("R", "C4 C5", 100),
        ("M", "C5 A6 -6", 0), ("L", "A7 A6", 0), ("R", "+8 A7", 330))
_OPAMP = (("W", "GEN C2", 0), ("U", "C2 A2 B4 +3 N3", 0), ("R", "A2 A1", 1e3), ("W", "A1 -1", 0),
          ("R", "A2 A4", 9e3), ("W", "A4 B4", 0), ("R", "B4 -5", 1e4))
_SAKLAR = (("R", "GEN B2", 1e4), ("Q", "B2 B3 -3", 0), ("L", "A3 B3", 0), ("R", "+3 A3", 470))


@dataclass(frozen=True)
class Contoh:
    kunci: str
    judul: str
    uraian: str
    g: tuple            # bentuk, frekuensi, Vpp, offset
    catu: float
    isi: tuple
    probe: tuple        # titik CH1 dan CH2, None jika tidak dipasang
    catu_n: float = field(default=9.0, kw_only=True)     # rel N, volt di bawah ground
    catu_s: float = field(default=5.0, kw_only=True)     # rel S

    def papan(self, kosong=False):
        return Papan([] if kosong else _isi(*self.isi), Gelombang(*self.g), self.catu, self.catu_n,
                     self.catu_s)


CONTOH = [
    Contoh("rendah", "Tapis lolos rendah",
           "R dan C membuang frekuensi tinggi. Naikkan frekuensi pembangkit, lalu lihat CH2 "
           "mengecil.", ("sinus", 1000.0, 10.0, 0.0), 9.0,
           (("R", "GEN B2", 1590), ("C", "B2 -2", 1e-7)), ("GEN", "B2")),
    Contoh("penyearah", "Penyearah dengan kapasitor",
           "Dioda hanya meneruskan bagian positif, lalu kapasitor meratakannya. Perkecil "
           "kapasitornya dan lihat riaknya membesar.", ("sinus", 50.0, 20.0, 0.0), 9.0,
           (("D", "GEN B2", 0), ("C", "B2 -2", 1e-4), ("R", "B2 -4", 1000)), ("GEN", "B2")),
    Contoh("pembatas", "Pembatas tegangan",
           "Dua dioda berlawanan arah menahan tegangan di sekitar ±0,6 V.",
           ("sinus", 1000.0, 10.0, 0.0), 9.0,
           (("R", "GEN B2", 1000), ("D", "B2 -2", 0), ("D", "-3 B2", 0)), ("GEN", "B2")),
    Contoh("saklar", "Transistor sebagai sakelar",
           "Arus basis yang kecil menyalakan LED. CH2 di kolektor: 0 V berarti transistor "
           "menyambung.", ("kotak", 100.0, 5.0, 2.5), 9.0, _SAKLAR, ("GEN", "B3")),
    Contoh("penguat", "Penguat satu transistor",
           "Sinyal kecil di basis menjadi sekitar 4 kali lebih besar dan terbalik di keluaran.",
           ("sinus", 1000.0, 0.4, 0.0), 9.0, _BIAS, ("GEN", "A6")),
    Contoh("pelipat", "Pelipat tegangan",
           "Dua dioda dan dua kapasitor menghasilkan DC hampir sebesar Vpp masukannya.",
           ("sinus", 1000.0, 10.0, 0.0), 9.0,
           (("C", "GEN B2", 1e-5), ("D", "-2 B2", 0), ("D", "B2 B4", 0), ("C", "B4 -4", 1e-5),
            ("R", "B4 -5", 1e5)), ("GEN", "B4")),
    Contoh("opamp", "Penguat op-amp 10 kali",
           "Penguatan ditentukan dua resistor: 1 + 9 kΩ ÷ 1 kΩ = 10. Besarkan sinyalnya sampai "
           "keluarannya mentok di dekat catunya.", ("sinus", 1000.0, 1.0, 0.0), 12.0,
           _OPAMP, ("GEN", "B4"), catu_n=12.0),
    Contoh("kedip", "Lampu kedip IC 555",
           "555 mengisi dan mengosongkan kapasitor terus-menerus, tanpa pembangkit. Kecilkan "
           "kapasitornya supaya kedipnya lebih cepat.", ("sinus", 1000.0, 1.0, 0.0), 9.0, _KEDIP,
           ("C2", "C4")),
    Contoh("pwm", "Peredup LED (PWM)",
           "Putar potensiometernya dengan roda mouse: LED meredup, tetapi frekuensinya tetap.",
           ("sinus", 1000.0, 1.0, 0.0), 9.0, _PWM,
           ("C4", "A6")),
    Contoh("resonansi", "Resonansi LC",
           "Induktor 10 mH dan kapasitor 100 nF beresonansi di 5 kHz. Geser frekuensi di "
           "sekitarnya dan lihat CH2 membesar.", ("sinus", 5000.0, 1.0, 0.0), 9.0,
           (("I", "GEN B2", 1e-2), ("C", "B2 -2", 1e-7), ("R", "B2 -4", 1e4)), ("GEN", "B2")),
    Contoh("pnp", "Sakelar sisi atas dengan PNP",
           "PNP menyambungkan beban ke rel +. Ia menyala saat basisnya ditarik ke bawah oleh "
           "transistor NPN.", ("kotak", 100.0, 5.0, 2.5), 9.0,
           (("R", "GEN B1", 1e4), ("Q", "B1 A2 -2", 0), ("R", "A2 A3", 4700), ("R", "+3 A3", 1e4),
            ("P", "A3 A5 +5", 0), ("R", "A5 A6", 330), ("L", "A6 -6", 0)), ("GEN", "A5")),
]


# --- Tantangan -----------------------------------------------------------

@dataclass(frozen=True)
class Tantangan(Contoh):
    """isi dan probe adalah salah satu jawabannya. CH1 menunjukkan keluarannya."""
    periksa: Callable = None    # (Rakitan, titik CH1) -> (status, pesan)
    petunjuk: str = ""


def _ukur(r, titik):
    v = r.tegangan(titik)
    return min(v), max(v), r._rata_rata(v)


def _vpp(r, titik):
    lo, hi, _ = _ukur(r, titik)
    return hi - lo


def _di_frekuensi(r, titik, frek):
    """Vpp di titik itu jika frekuensi pembangkit diganti."""
    g = r.papan.g
    lain = Gelombang(g.bentuk, frek, g.vpp, g.offset, 0.0, g.duty)
    return _vpp(Rakitan(Papan(r.papan.bagian, lain, r.papan.catu)), titik)


def _bagi(r, titik):
    x = _vpp(r, titik) / r.papan.g.vpp
    if 0.45 <= x <= 0.55:
        return "tepat", "Keluarannya setengah dari masukan."
    return "salah", (f"Keluarannya {100 * x:.0f}% dari masukan. " + (
        "Dua resistor yang sama besar membagi dua." if x > 0.02 else
        "Pastikan CH1 berada di antara kedua resistor."))


def _rendah(r, titik):
    f = r.papan.g.frek
    x, bawah, atas = (_di_frekuensi(r, titik, k * f) / r.papan.g.vpp for k in (1, 0.1, 10))
    if bawah < 0.9:
        return "salah", (f"Pada {0.1 * f:.0f} Hz saja sinyalnya tinggal {100 * bawah:.0f}%. "
                         "Frekuensi rendah seharusnya lewat utuh.")
    if atas > 0.25:
        return "salah", f"Pada {f / 100:.0f} kHz masih {100 * atas:.0f}%. Belum ada yang menapis."
    if 0.65 <= x <= 0.77:
        return "tepat", (f"Tepat di frekuensi potongnya: {100 * x:.0f}%. Pada frekuensi 10 kali "
                         f"lebih tinggi tinggal {100 * atas:.0f}%.")
    return "salah", (f"Pada {f / 1000:.0f} kHz keluarannya {100 * x:.0f}%, seharusnya 70%. "
                     + ("Perbesar" if x > 0.7 else "Perkecil") + " R atau C.")


def _searah(r, titik):
    lo, hi, _ = _ukur(r, titik)
    if hi < 3:
        return "salah", "Bagian positifnya belum sampai ke CH1. Periksa arah diodanya."
    if lo < -0.3:
        return "salah", f"Masih ada tegangan negatif, sampai {lo:.1f} V.".replace(".", ",", 1)
    return "tepat", "Bagian negatifnya sudah hilang."


def _beban(r, titik, batas):
    """Ada resistor paling besar batas ohm dari titik itu ke ground?"""
    a = r.hitungan.akar
    tujuan = {a(_rel(titik)), "GND"}
    return any(b.jenis == "R" and b.nilai <= batas * 1.01
               and {a(_rel(k)) for k in b.kaki} == tujuan for b in r.papan.bagian)


def _ratakan(r, titik):
    lo, hi, rata = _ukur(r, titik)
    if not _beban(r, titik, 1000):
        return "salah", "Pasang dulu beban 1 kΩ dari CH1 ke ground."
    if rata < 5:
        return "salah", f"Rata-ratanya baru {rata:.1f} V, seharusnya di atas 5 V.".replace(
            ".", ",", 1)
    if (hi - lo) > 0.1 * rata:
        return "salah", (f"Riaknya masih {100 * (hi - lo) / rata:.0f}% dari rata-ratanya. Perbesar "
                         "kapasitornya.")
    return "tepat", f"Riaknya tinggal {100 * (hi - lo) / rata:.0f}%."


def _zener(r, titik):
    _, hi, _ = _ukur(r, titik)
    if hi > 5.8:
        return "salah", f"Puncaknya masih {hi:.1f} V.".replace(".", ",", 1)
    if hi < 4.5:
        return "salah", (f"Puncaknya hanya {hi:.1f} V. Zener ditahan dari arah katodanya."
                         .replace(".", ",", 1))
    return "tepat", "Tegangannya tertahan di sekitar 5 V walaupun masukannya 12 V."


def _saklar(r, titik):
    led = [i for i, b in enumerate(r.papan.bagian) if b.jenis == "L"]
    if not led or not any(b.jenis == "Q" for b in r.papan.bagian):
        return "salah", "Rangkaiannya membutuhkan satu LED dan satu transistor."
    arus, _ = r.arus(led[0])
    gen = r.tegangan("GEN")
    nyala = max(a for a, v in zip(arus, gen) if v > 2.5)
    mati = max((abs(a) for a, v in zip(arus, gen) if v < 0.5), default=0.0)
    if nyala < 0.003:
        return "salah", "LED belum menyala. Periksa arah LED dan jalur dari kolektor ke rel +."
    if mati > 2e-4:
        return "salah", "LED tidak pernah padam. Transistornya belum mengendalikan arusnya."
    if (5 - max(gen)) / 50 > 0.002:
        return "salah", "Pembangkit masih memberi arus besar. Perbesar resistor basisnya."
    return "tepat", f"LED menyala dengan {1000 * nyala:.0f} mA dan padam saat pembangkit 0 V."


def _penguat(r, titik):
    lo, hi, rata = _ukur(r, titik)
    x = (hi - lo) / r.papan.g.vpp
    if x < 5:
        return "salah", f"Penguatannya baru {x:.1f} kali.".replace(".", ",", 1)
    if not 0.75 <= (hi - rata) / max(rata - lo, 1e-9) <= 1.33:
        return "salah", (f"Sudah {x:.0f} kali, tetapi bentuknya cacat: bagian atas dan bawahnya "
                         "tidak sama tinggi.")
    return "tepat", f"Penguatannya {x:.0f} kali tanpa cacat yang terlihat."


TANTANGAN = [
    Tantangan("bagi", "Bagi dua tegangan",
              "Buat keluaran yang besarnya setengah dari pembangkit, lalu pasang CH1 di sana.",
              ("sinus", 1000.0, 10.0, 0.0), 9.0,
              (("R", "GEN B2", 1e4), ("R", "B2 -2", 1e4)), ("B2", "GEN"), _bagi,
              "Dua resistor berurutan dari GEN ke ground. Ukur titik tengahnya."),
    Tantangan("tapis", "Tapis 1 kHz",
              "Buat tapis lolos rendah yang meneruskan 70% pada 1 kHz.",
              ("sinus", 1000.0, 10.0, 0.0), 9.0,
              (("R", "GEN B2", 1590), ("C", "B2 -2", 1e-7)), ("B2", "GEN"), _rendah,
              "f = 1 ÷ (2π × R × C). Dengan C 100 nF, R sekitar 1,6 kΩ."),
    Tantangan("searah", "Buang bagian negatif",
              "Buat keluaran yang hanya berisi bagian positif sinusnya.",
              ("sinus", 1000.0, 10.0, 0.0), 9.0,
              (("D", "GEN B2", 0), ("R", "B2 -2", 1e4)), ("B2", "GEN"), _searah,
              "Dioda dari GEN, lalu resistor ke ground supaya titiknya bisa kembali ke 0 V."),
    Tantangan("ratakan", "Dari AC menjadi DC",
              "Dari sinus 50 Hz, beri beban 1 kΩ tegangan DC di atas 5 V dengan riak paling besar "
              "10%.", ("sinus", 50.0, 20.0, 0.0), 9.0,
              (("D", "GEN B2", 0), ("C", "B2 -2", 4.7e-4), ("R", "B2 -4", 1000)), ("B2", "GEN"),
              _ratakan, "Kapasitor sejajar dengan beban. Coba 100 µF dulu, lalu perbesar."),
    Tantangan("zener", "Tahan di 5 V",
              "Masukannya sampai 12 V. Jaga keluarannya supaya tidak melewati 5,8 V.",
              ("sinus", 100.0, 24.0, 0.0), 9.0,
              (("R", "GEN B2", 1000), ("Z", "-2 B2", 5.1)), ("B2", "GEN"), _zener,
              "Resistor berurutan dengan zener 5,1 V. Katoda zener di sisi keluaran."),
    Tantangan("saklar", "LED lewat transistor",
              "Pembangkit 0–5 V harus menyalakan dan memadamkan LED dari catu 9 V. Arus dari "
              "pembangkit paling besar 2 mA. Pasang CH1 di kolektor.",
              ("kotak", 100.0, 5.0, 2.5), 9.0, _SAKLAR, ("B3", "GEN"), _saklar,
              "Rel + → resistor 470 Ω → LED → kolektor. Emitor ke ground. GEN → 10 kΩ → basis."),
    Tantangan("penguat", "Penguat lima kali",
              "Perbesar sinyal 0,4 Vpp sedikitnya 5 kali tanpa cacat.",
              ("sinus", 1000.0, 0.4, 0.0), 9.0,
              tuple((j, k, 680 if (j, k) == ("R", "C4 -4") else n) for j, k, n in _BIAS),
              ("A6", "GEN"), _penguat,
              "Mulai dari contoh penguat. Penguatannya kira-kira R kolektor ÷ R emitor."),
]
