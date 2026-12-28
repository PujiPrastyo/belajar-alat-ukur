"""Kasus di meja lab: rangkaian proyek dengan satu komponen yang rusak. Tidak bergantung pada Qt.

Yang rusak dihitung sebagai hambatan pengganti, sedangkan gambarnya tetap komponen aslinya. Setiap
kerusakan yang ditanyakan bisa dibedakan dari yang lain dengan alat di meja, lihat uji_kasus.py.
"""

from dataclasses import dataclass, field
from functools import lru_cache

import satuan
from lab import RakitanLab
from psu import Psu
from rakitan import _isi
from rangkaian import JENIS as KOMPONEN
from rangkaian import Bagian, Papan, _rel
from setelan import siapkan_psu, siapkan_sfg
from sfg import Sfg

R_PUTUS, R_KORSLET, NAIK = 1e12, 0.5, 10
C_LIAR = 2e-11            # yang tersisa di papan saat kapasitornya putus
TITIK_WAKTU = ("A3", "C2")           # yang mengatur periode IC 555 di papan ini

# jenis komponen -> {kunci: tulisan di daftar pilihan}
KERUSAKAN = {
    "R": {"putus": "putus", "naik": "nilainya naik jauh"},
    "C": {"putus": "putus di dalam (kering)", "korslet": "korslet"},
    "D": {"putus": "putus", "korslet": "korslet"},
    "L": {"putus": "putus", "korslet": "korslet"},
    "Z": {"putus": "putus", "korslet": "korslet"},
    "Q": {"putus": "tidak menghantar lagi", "korslet": "kolektor-emitor korslet"},
    "M": {"putus": "tidak menghantar lagi", "korslet": "drain-source korslet"},
    "U": {"mati": "mati"},
    "T": {"mati": "mati"},
}


def pengganti(b, jenis):
    """Bagian yang dihitung untuk komponen b yang rusak."""
    if jenis == "naik":
        return Bagian("R", b.kaki, b.nilai * NAIK)
    if b.jenis == "C" and jenis == "putus":
        return Bagian("C", b.kaki, C_LIAR)
    kaki = {"Q": b.kaki[1:], "M": b.kaki[1:], "U": b.kaki[-2:]}.get(b.jenis, b.kaki[:2])
    return Bagian("R", kaki, R_KORSLET if jenis == "korslet" else R_PUTUS)


@dataclass(frozen=True)
class Rusak:
    keluhan: str              # kunci di KasusLab.keluhan
    bukti: str                # titik yang paling jelas menunjukkannya, "A7 A6" untuk beda keduanya
    sebab: str
    ohm: str = ""             # pembeda dari kerusakan lain yang tegangannya sama


@dataclass(frozen=True)
class KasusLab:
    kunci: str                # disimpan di lab.json, jangan diubah
    judul: str
    uraian: str               # cara kerjanya saat sehat
    isi: tuple
    probe: tuple              # letak awal CH1 dan CH2: masukan dan keluarannya
    keluhan: dict
    rusak: dict               # {(nomor komponen, jenis kerusakan): Rusak}
    g: dict = field(default_factory=lambda: {"vpp": 0.01})
    catu: tuple = (0.0, 0.1)  # volt dan batas arus CH1
    lain: dict = field(default_factory=dict)

    def siapkan(self, sfg, psu):
        siapkan_sfg(sfg, **self.g)
        siapkan_psu(psu, *self.catu, self.catu[0] > 0, self.lain)

    def papan(self):
        return Papan(_isi(*self.isi), catu=0.0)

    def pengganti(self, kunci):
        """Isi Rakitan.rusak untuk satu kerusakan. kunci None: sehat."""
        if kunci is None:
            return {}
        i, jenis = kunci
        return {i: pengganti(self.papan().bagian[i], jenis)}

    def rakitan(self, kunci=None):
        """Rangkaiannya dengan SFG dan catu daya sendiri, terpisah dari yang ada di meja."""
        s, p = Sfg(), Psu()
        self.siapkan(s, p)
        r = RakitanLab(self.papan(), s, p)
        if kunci is not None:
            r.rusak = self.pengganti(kunci)
        r.segarkan()
        return r

    # --- Tulisan ---------------------------------------------------------

    def titik(self):
        """Lubang yang dipakai, satu nama untuk yang tersambung kabel."""
        h, hasil = acuan(self.kunci).hitungan, {}
        for n in sorted({k for b in self.papan().bagian for k in b.kaki if k[0] in "ABC"}):
            akar = h.akar(n)
            if h.nomor.get(akar, -1) >= 0 and akar not in map(h.akar, ("GEN", "+V", "NV", "SV")):
                hasil[akar] = n
        return list(hasil.values())

    def komponen(self):
        """[(nomor, nama)] yang bisa rusak. Yang namanya sama dibedakan dengan letaknya."""
        bagian = [(i, b, _nama(b)) for i, b in enumerate(self.papan().bagian)
                  if b.jenis in KERUSAKAN]
        semua = [n for *_, n in bagian]
        return [(i, n if semua.count(n) == 1 else f"{n}, {b.kaki[0]} ke {b.kaki[1]}")
                for i, b, n in bagian]

    def sebut(self, kunci):
        """"Kapasitor 10 µF, GEN ke B2: korslet"."""
        i, jenis = kunci
        return (f"{dict(self.komponen())[i]}: "
                f"{KERUSAKAN[self.papan().bagian[i].jenis][jenis]}")

    def sehat(self):
        """[(titik, "4,8 V, 1,7 Vpp")] untuk dibandingkan dengan hasil ukur."""
        r = acuan(self.kunci)
        hasil = [(n, tulis_ukur(*ukur(r, n))) for n in self.titik()]
        if r.hasil.sendiri:
            hasil.append(("Periode", satuan.tulis(1 / r.frek, "s", 2)))
        return hasil

    def bukti(self, kunci):
        """Kalimat yang membandingkan titik buktinya: terukur dan seharusnya."""
        x, sakit, sehat = self.rusak[kunci], self.rakitan(kunci), acuan(self.kunci)
        if x.bukti == "periode":
            a, b = (satuan.tulis(1 / r.frek, "s", 2) for r in (sakit, sehat))
            return f"Periodenya {a}, seharusnya {b}."
        titik = x.bukti.split()
        nama = titik[0] if len(titik) == 1 else f"Antara {titik[0]} dan {titik[1]}"
        a, b = ukur(sakit, *titik), ukur(sehat, *titik)
        return f"{nama} terukur {tulis_ukur(*a)}. Seharusnya {tulis_ukur(*b)}."

    def petunjuk(self, kunci):
        """Dari tempat mengukur sampai tinggal dua kemungkinan. Jawabannya tidak pernah disebut."""
        x, nama = self.rusak[kunci], dict(self.komponen())
        if x.bukti == "periode":
            titik = TITIK_WAKTU
            awal = (f"Hitung periodenya di {self.probe[0]} dengan osiloskop, lalu bandingkan "
                    "dengan nilai sehatnya.")
        else:
            titik = x.bukti.split()
            awal = (f"Ukur {titik[0]} dulu, lalu bandingkan dengan nilai sehatnya."
                    if len(titik) == 1 else
                    f"Ukur beda tegangan antara {titik[0]} dan {titik[1]}, bukan ke ground.")
        h = acuan(self.kunci).hitungan
        simpul = {h.akar(t) for t in titik}
        dekat = [i for i, b in enumerate(self.papan().bagian) if i in nama and (
            i == kunci[0] or simpul & {h.akar(_rel(k)) for k in b.kaki})]
        hasil = [awal, f"{self.bukti(kunci)} Yang memengaruhinya: "
                       f"{'; '.join(nama[i] for i in dekat)}."]
        if x.ohm:
            hasil.append("Ada kerusakan lain yang tegangannya sama persis. Matikan catu dayanya, "
                         f"lalu ukur hambatan {titik[0]} ke ground.")
        lain = [i for i in dekat if i != kunci[0]] or [i for i in nama if i != kunci[0]]
        dua = sorted((kunci[0], lain[(kunci[0] + len(x.sebab)) % len(lain)]))
        return [*hasil, f"Tinggal dua kemungkinan: {nama[dua[0]]}; atau {nama[dua[1]]}."]


@lru_cache(None)
def acuan(kunci):
    """Rangkaian yang sehat, dihitung sekali saja. Hanya untuk dibaca."""
    return next(k for k in DAFTAR if k.kunci == kunci).rakitan()


def ukur(r, titik, ke="-1"):
    """(volt DC, Vpp) antara dua titik."""
    v = r.selisih(titik, ke)
    return r._rata_rata(v), max(v) - min(v)


def tulis_ukur(dc, vpp):
    """Yang terlalu kecil untuk terlihat di alat ditulis 0 V."""
    volt = satuan.tulis(dc, "V", 2) if abs(dc) >= 0.02 else "0 V"
    return f"{volt}, {satuan.tulis(vpp, 'V', 2)}pp" if vpp >= 0.02 else volt


def _nama(b):
    nama, satu, _, _ = KOMPONEN[b.jenis]
    return f"{nama} {satuan.tulis(b.nilai, satu, 3)}" if satu else nama


_MATI_LED = "“LED-nya tidak mau menyala.”"

ADAPTOR = KasusLab(
    "adaptor", "Adaptor radio",
    "Dioda mengubah AC menjadi DC, lalu kapasitor meratakannya. Resistor 1 kΩ mewakili radionya.",
    (("D", "GEN B2", 0), ("C", "B2 -2", 4.7e-4), ("R", "B2 -4", 1e3)), ("GEN", "B2"),
    {"mati": "“Radionya mati sama sekali.”",
     "hangat": "“Radionya mati, dan kapasitornya terasa hangat.”",
     "dengung": "“Radionya berdengung keras.”",
     "normal": "“Radionya mati, padahal adaptornya masih mengeluarkan tegangan.”"},
    {
        (0, "putus"): Rusak(
            "mati", "B2",
            "Dioda yang putus tidak mengalirkan arus, jadi kapasitornya tidak pernah terisi."),
        (0, "korslet"): Rusak(
            "hangat", "B2",
            "Dioda yang korslet meneruskan kedua arah, jadi yang sampai ke radio tetap AC. "
            "Kapasitor polar bisa rusak karenanya."),
        (1, "putus"): Rusak(
            "dengung", "B2",
            "Tanpa kapasitor, tegangannya jatuh ke nol di setiap siklus. Radio "
            "memperdengarkannya sebagai dengung."),
        (1, "korslet"): Rusak(
            "mati", "B2",
            "Kapasitor yang korslet menyambungkan keluarannya langsung ke ground."),
        (2, "putus"): Rusak(
            "normal", "B2",
            "Adaptornya sehat. Tegangannya malah naik karena tidak ada yang memakai arusnya: "
            "radionya sendiri yang putus."),
    },
    g={"frek": 50.0, "vpp": 20.0})

PENGUAT = KasusLab(
    "penguat", "Penguat suara",
    "Dua resistor di basis mengatur titik kerjanya. Sinyal masuk lewat kapasitor di B2, dan keluar "
    "diperkuat di A6.",
    (("C", "GEN B2", 1e-5), ("R", "+2 B2", 47e3), ("R", "B2 -2", 1e4), ("Q", "B2 A4 C4", 0),
     ("R", "+4 A4", 4700), ("R", "C4 -4", 1000), ("C", "A4 A6", 1e-5), ("R", "A6 -6", 1e5)),
    ("GEN", "A6"),
    {"hilang": "“Suaranya hilang.”", "pelan": "“Suaranya jauh lebih pelan daripada biasanya.”",
     "pecah": "“Suaranya keras, tetapi pecah.”",
     "duk": "“Suaranya ada, tetapi speaker-nya berbunyi ‘duk’ setiap kali dinyalakan.”"},
    {
        (0, "putus"): Rusak(
            "hilang", "B2",
            "Sinyalnya berhenti di kapasitor masukan. Titik kerja transistornya tetap benar, "
            "jadi semua tegangan DC-nya tampak sehat."),
        (0, "korslet"): Rusak(
            "hilang", "B2",
            "Kapasitor masukan yang korslet menarik basis ke ground lewat pembangkitnya. "
            "Transistornya mati dan kolektornya naik ke 9 V.",
            "Dengan catu mati, B2 ke ground hanya sekitar 50 Ω."),
        (1, "putus"): Rusak(
            "hilang", "B2",
            "Basisnya tidak lagi mendapat tegangan dari rel +. Transistornya mati dan "
            "kolektornya naik ke 9 V.",
            "Dengan catu mati, B2 ke ground masih di atas 1 kΩ, jadi kapasitor masukannya tidak"
            " korslet."),
        (2, "putus"): Rusak(
            "pelan", "B2",
            "Tegangan basisnya naik terlalu tinggi, jadi transistornya jenuh: kolektornya "
            "hampir sama dengan emitornya."),
        (3, "putus"): Rusak(
            "hilang", "C4",
            "Basisnya mendapat tegangan, tetapi tidak ada arus yang lewat. Emitornya 0 V dan "
            "kolektornya 9 V."),
        (3, "korslet"): Rusak(
            "hilang", "A4 C4",
            "Kolektor dan emitornya selalu sama, karena keduanya tersambung di dalam "
            "transistor."),
        (4, "putus"): Rusak(
            "pelan", "A4",
            "Kolektornya tidak mendapat tegangan dari rel +. Arus emitornya kini hanya datang "
            "dari basis, jadi basisnya ikut turun."),
        (4, "naik"): Rusak(
            "pecah", "A4",
            "Resistor kolektor yang terlalu besar menjatuhkan hampir semua tegangannya. "
            "Kolektornya tinggal sedikit, jadi gelombangnya terpotong."),
        (5, "putus"): Rusak(
            "hilang", "A4",
            "Arus emitor tidak punya jalan ke ground, jadi transistornya mati. Kolektornya 9 V,"
            " tetapi emitornya masih mengikuti basis."),
        (5, "naik"): Rusak(
            "pelan", "A4",
            "Arus kolektornya turun sekitar sepuluh kali, dan penguatannya ikut turun."),
        (6, "putus"): Rusak(
            "hilang", "A6",
            "Kolektornya bekerja normal, tetapi sinyalnya tidak sampai ke keluaran."),
        (6, "korslet"): Rusak(
            "duk", "A6",
            "DC dari kolektor ikut lolos ke keluaran. Kapasitor yang sehat menahannya, jadi A6 "
            "seharusnya 0 V."),
    },
    g={"vpp": 0.4}, catu=(9.0, 0.05))

OPAMP = KasusLab(
    "opamp", "Penguat op-amp",
    "Keluarannya sepuluh kali masukannya, ditentukan resistor 9 kΩ dan 1 kΩ. Catunya +12 V dan "
    "−12 V.",
    (("W", "GEN C2", 0), ("U", "C2 A2 B4 +3 N3", 0), ("R", "A2 A1", 1e3), ("W", "A1 -1", 0),
     ("R", "A2 A4", 9e3), ("W", "A4 B4", 0), ("R", "B4 -5", 1e4)), ("GEN", "B4"),
    {"mati": "“Keluarannya mati, padahal masukannya ada.”",
     "kecil": "“Keluarannya jauh terlalu kecil.”",
     "pecah": "“Keluarannya cacat: puncaknya rata seperti gelombang kotak.”"},
    {
        (1, "mati"): Rusak(
            "mati", "B4",
            "Masukan dan catunya ada, tetapi keluarannya tetap 0 V."),
        (2, "putus"): Rusak(
            "kecil", "B4",
            "Tanpa resistor ke ground, umpan baliknya tidak lagi dibagi, jadi penguatannya "
            "tinggal satu kali."),
        (2, "naik"): Rusak(
            "kecil", "B4",
            "Penguatannya 1 + 9/10, jadi tinggal hampir dua kali."),
        (4, "putus"): Rusak(
            "pecah", "A2",
            "Tanpa umpan balik, op-amp memperbesar selisih sekecil apa pun, jadi keluarannya "
            "mentok di dekat catunya. A2 tidak lagi mengikuti masukan."),
        (4, "naik"): Rusak(
            "pecah", "B4",
            "Penguatannya naik menjadi 91 kali, jadi keluarannya mentok. Di A2 masih ada sinyal"
            " kecil, berbeda dengan resistor yang putus."),
    },
    g={"vpp": 1.0}, catu=(12.0, 0.05), lain={2: 12.0})

KEDIP = KasusLab(
    "kedip", "Lampu kedip IC 555",
    "Kapasitor di C2 terisi dan kosong bergantian antara 3 V dan 6 V. Keluaran di C4 menyalakan "
    "LED-nya, sekitar sekali per detik.",
    (("T", "+4 -3 C2 C2 A3 C4", 0), ("R", "+3 A3", 1e4), ("R", "A3 C2", 68e3), ("C", "C2 -1", 1e-5),
     ("R", "C4 C5", 470), ("L", "C5 -6", 0)), ("C4", None),
    {"mati": _MATI_LED, "terus": "“LED-nya menyala terus, tidak berkedip.”",
     "lama": "“Kedipnya melambat, dan nyalanya jadi lebih lama daripada padamnya.”",
     "lambat": "“Kedipnya lambat sekali, sekitar sepuluh detik sekali.”"},
    {
        (0, "mati"): Rusak(
            "mati", "C4",
            "Kapasitornya terisi penuh, tetapi keluarannya tetap 0 V. IC yang hidup "
            "mengosongkannya lagi begitu mencapai 6 V."),
        (1, "putus"): Rusak(
            "terus", "A3",
            "Tidak ada arus dari rel +, jadi kapasitornya tidak pernah mencapai 6 V dan IC-nya "
            "tidak pernah mematikan LED-nya."),
        (1, "naik"): Rusak(
            "lama", "periode",
            "Resistor ini hanya dilewati saat mengisi kapasitor, jadi yang memanjang cuma waktu"
            " nyalanya."),
        (2, "putus"): Rusak(
            "terus", "A3",
            "Jalan mengisi kapasitornya terputus di antara A3 dan C2. A3 penuh 9 V, tetapi C2 "
            "tidak pernah mencapai 6 V."),
        (2, "naik"): Rusak(
            "lambat", "periode",
            "Resistor ini dilewati saat mengisi dan mengosongkan, jadi nyala dan padamnya sama-"
            "sama memanjang."),
        (3, "putus"): Rusak(
            "terus", "periode",
            "Tanpa kapasitor, tidak ada yang memperlambat IC-nya. LED-nya tetap berkedip, "
            "tetapi terlalu cepat untuk terlihat."),
        (3, "korslet"): Rusak(
            "terus", "C2",
            "Kapasitor yang korslet menahan C2 di 0 V, jadi IC-nya tidak pernah mematikan LED-"
            "nya."),
        (4, "putus"): Rusak(
            "mati", "C5",
            "Keluaran IC-nya berkedip normal di C4, tetapi tidak sampai ke C5.",
            "Dengan catu mati, C5 ke ground masih seperti dioda, jadi LED-nya tidak korslet."),
        (5, "putus"): Rusak(
            "mati", "C5",
            "C5 sama tinggi dengan C4, jadi tidak ada arus yang lewat. LED yang sehat "
            "menahannya di sekitar 2 V."),
        (5, "korslet"): Rusak(
            "mati", "C5",
            "Arusnya mengalir, tetapi C5 tetap 0 V: kedua kaki LED-nya tersambung di dalam.",
            "Dengan catu mati, C5 ke ground hampir 0 Ω ke dua arah."),
    },
    catu=(9.0, 0.05))

PWM = KasusLab(
    "pwm", "Peredup LED",
    "IC 555 membuat gelombang kotak di C4. MOSFET menyalakan LED selama gelombangnya tinggi, jadi "
    "terangnya mengikuti lamanya.",
    (("T", "+4 -3 C2 C2 A3 C4", 0), ("R", "+3 A3", 1e3), ("D", "A3 A2", 0), ("D", "B1 A3", 0),
     ("V", "A2 C2 B1", 1e5, 0.5), ("C", "C2 -1", 1e-7), ("R", "C4 C5", 100), ("M", "C5 A6 -6", 0),
     ("L", "A7 A6", 0), ("R", "+8 A7", 330)), ("C4", None),
    {"mati": _MATI_LED, "terang": "“LED-nya terang terus dan tidak bisa diredupkan.”"},
    {
        (0, "mati"): Rusak(
            "mati", "C4",
            "Catunya ada, tetapi keluarannya tetap 0 V dan tidak ada gelombang di mana pun."),
        (1, "putus"): Rusak(
            "terang", "A3",
            "Tidak ada arus dari rel +, jadi kapasitornya tidak pernah mencapai 6 V dan "
            "keluarannya tetap tinggi."),
        (2, "putus"): Rusak(
            "terang", "A3",
            "Dioda ini jalan untuk mengisi kapasitornya. Tanpa jalan itu C2 tetap rendah, dan "
            "keluarannya tetap tinggi."),
        (3, "putus"): Rusak(
            "mati", "periode",
            "Dioda ini jalan untuk mengosongkan kapasitornya. Tanpa jalan itu C2 turun sangat "
            "lambat, jadi keluarannya hampir selalu 0 V."),
        (5, "korslet"): Rusak(
            "terang", "C2",
            "Kapasitor yang korslet menahan C2 di 0 V, jadi keluarannya tetap tinggi."),
        (7, "putus"): Rusak(
            "mati", "A6",
            "Gerbangnya mendapat gelombang yang benar di C5, tetapi drain-nya tidak pernah "
            "ditarik ke 0 V."),
        (7, "korslet"): Rusak(
            "terang", "A6",
            "Drain-nya tetap 0 V, juga saat gerbangnya 0 V."),
        (8, "putus"): Rusak(
            "mati", "A7",
            "A7 tetap penuh 9 V, jadi tidak ada arus lewat resistornya. LED yang putus memutus "
            "seluruh jalur itu."),
        (8, "korslet"): Rusak(
            "mati", "A7 A6",
            "A7 dan A6 selalu sama. Arusnya mengalir, tetapi tidak ada tegangan yang tersisa "
            "untuk LED-nya."),
        (9, "putus"): Rusak(
            "mati", "A7",
            "Tegangan dari rel + tidak sampai ke A7."),
    },
    catu=(9.0, 0.05))

REGULATOR = KasusLab(
    "regulator", "Catu 5 V",
    "Zener menahan basis transistor di 5,6 V. Keluarannya di B4 selalu sekitar 0,7 V di bawahnya.",
    (("R", "+2 B2", 470), ("Z", "-2 B2", 5.6), ("W", "+3 A3", 0), ("Q", "B2 A3 B4", 0),
     ("C", "B4 -4", 1e-5), ("R", "B4 -5", 1e3)), ("B4", None),
    {"mati": "“Alat yang dipasang di sini tidak mau hidup.”",
     "tinggi": "“Alat yang dipasang di sini langsung rusak.”",
     "cc": "“Alatnya tidak mau hidup, dan catu dayanya menunjukkan CC.”"},
    {
        (0, "putus"): Rusak(
            "mati", "B2",
            "Basis dan zener-nya tidak mendapat arus dari rel +, jadi transistornya mati.",
            "Dengan catu mati, B2 ke ground masih seperti dioda, jadi zener-nya tidak korslet."),
        (1, "putus"): Rusak(
            "tinggi", "B2",
            "Tidak ada lagi yang menahan basisnya di 5,6 V. Basisnya naik ke 12 V, dan "
            "keluarannya ikut naik."),
        (1, "korslet"): Rusak(
            "mati", "B2",
            "Zener yang korslet menahan basisnya di 0 V, jadi transistornya mati.",
            "Dengan catu mati, B2 ke ground hampir 0 Ω ke dua arah."),
        (3, "putus"): Rusak(
            "mati", "B4",
            "Basisnya benar 5,6 V, tetapi arusnya tidak sampai ke emitor."),
        (3, "korslet"): Rusak(
            "tinggi", "B4",
            "Basisnya benar 5,6 V, tetapi keluarannya 12 V: kolektor dan emitornya tersambung "
            "di dalam."),
        (4, "korslet"): Rusak(
            "cc", "B4",
            "Kapasitor yang korslet menyambungkan keluarannya ke ground. Arusnya sampai di "
            "batas 100 mA, jadi tegangan catunya ikut jatuh."),
    },
    catu=(12.0, 0.1))

DAFTAR = (ADAPTOR, PENGUAT, OPAMP, KEDIP, PWM, REGULATOR)
