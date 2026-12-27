"""Benda yang bisa diukur: baterai, stopkontak, resistor, komponen, dan rangkaian.

Setiap benda punya beberapa titik sentuh dan tahu apa yang terlihat (Setara)
jika probe merah dan hitam menyentuh dua titik di antaranya.
"""

import random
from math import inf

import meter
from ukur import Setara

PUTUS = Setara(r=inf)


class Benda:
    kunci = ""             # menentukan gambarnya
    nama = ""
    fungsi = "OHM"         # fungsi sakelar yang cocok
    nilai = 0.0            # nilai tertulis, dalam V, A, atau ohm
    titik = ("-", "+")
    utama = ("+", "-")     # tempat probe merah dan hitam yang lazim
    bertegangan = False
    baca = ""              # skala khusus yang dibaca, misalnya "DB" atau "HFE"

    def setara(self, merah, hitam):
        raise NotImplementedError

    def skala_baca(self, batas):
        """Batas ukur yang skalanya dibaca saat sakelar berada di batas ini."""
        return batas

    def cek_batas(self, batas):
        """Apakah posisi sakelar ini layak untuk mengukur benda ini?"""
        return meter.batas_cocok(batas, self.fungsi, self.nilai)


class Misteri(Benda):
    """Kotak tanda tanya untuk latihan baca skala. Jarumnya digerakkan langsung."""
    kunci = "MISTERI"

    def __init__(self, teks=""):
        self.teks = teks

    def setara(self, merah, hitam):
        return None


class Digital(Benda):
    """Multimeter digital sebagai pembanding. Angkanya diisi oleh halamannya."""
    kunci = "DIGITAL"

    def __init__(self, angka="", satuan="", fungsi_putar="OFF"):
        self.angka, self.satuan, self.fungsi_putar = angka, satuan, fungsi_putar

    def setara(self, merah, hitam):
        return None


def angka_digital(nilai):
    """Angka seperti di layar 3½ digit: paling banyak 1999, titik desimal otomatis.

    nilai dalam satuan yang tampil. 9.0412 -> '9.04', 0.5 -> '0.500'.
    """
    if abs(nilai) >= 1999.5:
        return "OL"
    for desimal in (3, 2, 1, 0):
        teks = f"{nilai:.{desimal}f}"
        if abs(float(teks)) * 10 ** desimal < 1999.5:
            return teks
    return "OL"


class Sumber(Benda):
    _JENIS = {  # kunci: (nama, hambatan dalam)
        "AA": ("Baterai AA", 0.2), "9V": ("Baterai kotak", 1.5), "AKI": ("Aki mobil", 0.01),
        "CATU": ("Catu daya DC", 0.05), "TRAFO": ("Trafo", 0.5), "PLN": ("Stopkontak", 0.3),
        "AUDIO": ("Sinyal audio", 600.0),
    }
    bertegangan = True

    def __init__(self, kunci, volt, ac=False, tertulis=None):
        self.kunci = kunci
        self.nama, self.r = self._JENIS[kunci]
        self.volt, self.ac = volt, ac
        self.nilai = volt if tertulis is None else tertulis
        self.fungsi = "ACV" if ac else "DCV"
        self.teks = meter.tulis_nilai(self.nilai, "V") + ("~" if ac else "")

    def setara(self, merah, hitam):
        if self.ac:
            return Setara(ac=self.volt, r=self.r)
        return Setara(dc=self.volt if merah == "+" else -self.volt, r=self.r)


class Resistor(Benda):
    kunci = "RESISTOR"
    nama = "Resistor"
    titik = ("kiri", "kanan")
    utama = ("kanan", "kiri")

    def __init__(self, ohm, tertulis=None):
        self.ohm = ohm
        self.nilai = ohm if tertulis is None else tertulis
        self.gelang = meter.gelang_resistor(self.nilai)

    def setara(self, merah, hitam):
        return Setara(r=self.ohm)


class Arus(Benda):
    """Rangkaian baterai dan beban yang kabelnya dipotong untuk mengukur arus."""
    kunci = "ARUS"
    nama = "Arus rangkaian"
    fungsi = "DCA"
    bertegangan = True
    volt = 9.0

    def __init__(self, ampere, tertulis=None):
        self.ohm = self.volt / ampere if ampere else inf
        self.nilai = ampere if tertulis is None else tertulis

    def setara(self, merah, hitam):
        return Setara(dc=self.volt if merah == "+" else -self.volt, r=self.ohm)


class KapasitorBernilai(Benda):
    """Kapasitor yang diukur kapasitasnya di posisi C(µF)."""
    kunci = "KAPASITOR"
    nama = "Kapasitor"
    fungsi = "CAP"
    utama = ("-", "+")  # buku manual: kaki + kapasitor ke probe hitam

    def __init__(self, farad, tertulis=None):
        self.farad = farad
        self.nilai = farad if tertulis is None else tertulis
        self.teks = meter.tulis_nilai(self.nilai, "F")

    def setara(self, merah, hitam):
        return Setara(kapasitas=self.farad) if self.farad else PUTUS


class SinyalAudio(Sumber):
    """Keluaran penguat audio: tegangan AC yang dibaca sebagai dB."""
    baca = "DB"

    def __init__(self, db, tertulis=None):
        super().__init__("AUDIO", 0.775 * 10 ** (db / 20), ac=True)
        self.db = db
        self.teks = meter.tulis_nilai(db if tertulis is None else tertulis, "dB")

    def skala_baca(self, batas):
        if batas is None or batas.fungsi != "ACV":
            return batas
        return next(b for b in meter.DB if b.label == batas.label)


# --- Komponen ------------------------------------------------------------

BAIK, TERPUTUS, KORSLET = "baik", "putus", "korslet"


class Komponen(Benda):
    kondisi_mungkin = (BAIK, TERPUTUS, KORSLET)
    petunjuk = ""
    kesimpulan = {}

    def __init__(self, kondisi=BAIK):
        self.kondisi = kondisi

    def setara(self, merah, hitam):
        if self.kondisi == BAIK:
            return self._baik(merah, hitam)
        return Setara(r=0.2) if self.kondisi == KORSLET else PUTUS


class Dioda(Komponen):
    kunci = "DIODA"
    nama = "Dioda"
    titik = ("anoda", "katoda")
    utama = ("anoda", "katoda")
    petunjuk = ("Ukur dua arah di Ω ×10. Ingat: saat mengukur Ω, probe hitam justru "
                "positif. Gelang perak menandai katoda.")
    kesimpulan = {
        BAIK: "Jarum bergerak hanya saat hitam di anoda dan merah di katoda. Itu tanda "
              "dioda baik.",
        TERPUTUS: "Jarum diam di kedua arah, jadi dioda putus.",
        KORSLET: "Jarum ke nol di kedua arah, jadi dioda korslet.",
    }

    jatuh = 0.65  # tegangan maju, volt

    def _baik(self, merah, hitam):
        return Setara(r=2, jatuh=self.jatuh) if hitam == "anoda" else PUTUS


class Led(Dioda):
    kunci = "LED"
    nama = "LED"
    jatuh = 1.8


class Kabel(Komponen):
    kunci = "KABEL"
    nama = "Kabel"
    titik = ("kiri", "kanan")
    utama = ("kanan", "kiri")
    kondisi_mungkin = (BAIK, TERPUTUS)
    petunjuk = "Ukur kedua ujungnya di Ω ×1. Kabel yang baik hampir 0 Ω."
    kesimpulan = {
        BAIK: "Jarum hampir ke 0 Ω, jadi kabel tersambung baik.",
        TERPUTUS: "Jarum diam di ∞, jadi kabel putus di dalam.",
    }

    def _baik(self, merah, hitam):
        return Setara(r=0.2)


class Kapasitor(Komponen):
    kunci = "KAPASITOR"
    nama = "Kapasitor"
    utama = ("-", "+")  # di posisi ohm, probe hitam positif
    farad = 100e-6
    teks = "100 µF"
    petunjuk = ("Ukur di Ω ×1k, hitam ke +. Perhatikan jarumnya: berayun lalu kembali, "
                "atau diam?")
    kesimpulan = {
        BAIK: "Jarum berayun ke kanan lalu kembali ke ∞ karena kapasitor terisi. Itu "
              "tanda baik.",
        TERPUTUS: "Jarum tidak berayun sama sekali, jadi kapasitor putus atau kering.",
        KORSLET: "Jarum ke nol dan tidak kembali, jadi kapasitor korslet.",
    }

    def _baik(self, merah, hitam):
        return Setara(kapasitas=self.farad)


class Transistor(Komponen):
    kunci = "TRANSISTOR"
    nama = "Transistor NPN"
    titik = ("E", "B", "C")
    utama = ("E", "B")
    petunjuk = ("Ukur di Ω ×10. Tempel hitam di B, lalu merah ke E dan ke C: harus "
                "bergerak. Antara C dan E harus diam.")
    kesimpulan = {
        BAIK: "Hitam di B: jarum bergerak ke E dan ke C, sedangkan C–E diam. Itu tanda "
              "NPN baik.",
        TERPUTUS: "Hitam di B, merah di E: jarum tetap diam. Sambungan B–E putus.",
        KORSLET: "C–E menunjuk nol di kedua arah, jadi transistor korslet.",
    }

    def setara(self, merah, hitam):
        pasangan = {merah, hitam}
        if self.kondisi == KORSLET and pasangan == {"C", "E"}:
            return Setara(r=0.2)
        if self.kondisi == TERPUTUS and pasangan == {"B", "E"}:
            return PUTUS
        return Setara(r=2, jatuh=0.65) if hitam == "B" else PUTUS


KOMPONEN = (Dioda, Kabel, Kapasitor, Transistor)


# --- Rangkaian -----------------------------------------------------------

def _hitung(titik, elemen, sumber, suntik=None):
    """Tegangan setiap titik dengan metode simpul.

    elemen: (titik, titik, ohm). sumber: (titik +, titik -, volt, ohm).
    suntik: (titik, titik) yang dialiri 1 A, dipakai untuk mencari hambatan.
    """
    n = len(titik)
    ke = {t: i for i, t in enumerate(titik)}
    # Kebocoran sangat kecil ke tanah supaya titik yang terputus tetap terhitung.
    m = [[1e-10 if i == j else 0.0 for j in range(n)] + [0.0] for i in range(n)]

    def sambung(a, b, g):
        for x, y, tanda in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            m[ke[x]][ke[y]] += tanda * g

    for a, b, r in elemen:
        if r != inf:
            sambung(a, b, 1 / max(r, 1e-3))
    for a, b, volt, r in sumber:
        sambung(a, b, 1 / r)
        if not suntik:
            m[ke[a]][n] += volt / r
            m[ke[b]][n] -= volt / r
    if suntik:
        m[ke[suntik[0]]][n] += 1
        m[ke[suntik[1]]][n] -= 1

    for i in range(n):  # eliminasi Gauss
        p = max(range(i, n), key=lambda k: abs(m[k][i]))
        m[i], m[p] = m[p], m[i]
        for k in range(n):
            if k != i and m[k][i]:
                f = m[k][i] / m[i][i]
                m[k] = [x - f * y for x, y in zip(m[k], m[i])]
    return {t: m[i][n] / m[i][i] for t, i in ke.items()}


class RangkaianDasar(Benda):
    """Rangkaian dengan beberapa titik uji dan satu kerusakan yang dicari."""
    fungsi = "DCV"
    judul = ""
    petunjuk = ""
    KERUSAKAN = {}  # kunci: (nama, bukti yang terlihat saat diukur)
    LAMPU = {}      # nama: (titik, titik, ohm, arus saat terang)

    def __init__(self, kerusakan=None, menyala=True):
        self.kerusakan = kerusakan
        self.menyala = menyala  # posisi sakelar

    def _elemen(self):
        """Daftar (titik, titik, ohm)."""
        raise NotImplementedError

    def _sumber(self):
        """Daftar (titik +, titik -, volt, ohm, bolak-balik)."""
        raise NotImplementedError

    @property
    def bertegangan(self):
        return self.menyala and any(volt for _, _, volt, _, _ in self._sumber())

    def _r(self, nama, ohm):
        """Hambatan sebuah bagian: tak hingga jika bagian itu yang putus."""
        return inf if self.kerusakan == nama else ohm

    def _tegangan(self, ac, tambahan=()):
        sumber = [(a, b, volt if bolak == ac else 0.0, r)
                  for a, b, volt, r, bolak in self._sumber()]
        return _hitung(self.titik, [*self._elemen(), *tambahan], sumber)

    def setara(self, merah, hitam):
        diam = [(a, b, 0.0, r) for a, b, _, r, _ in self._sumber()]
        v = _hitung(self.titik, self._elemen(), diam, (merah, hitam))
        r = v[merah] - v[hitam]
        if r > 1e8:
            return PUTUS
        volt = []
        for ac in (False, True):
            v = self._tegangan(ac)
            beda = v[merah] - v[hitam]
            volt.append(0.0 if abs(beda) < 1e-4 else abs(beda) if ac else beda)
        return Setara(dc=volt[0], ac=volt[1], r=max(r, 0.0))

    def nyala(self, jembatan=None):
        """Terang setiap lampu, 0 sampai 1. jembatan: (titik, titik, ohm alat ukur)."""
        tambahan = [jembatan] if jembatan else []
        v = {}
        for ac in (False, True):
            for t, x in self._tegangan(ac, tambahan).items():
                v[t] = v.get(t, 0.0) + x
        return {nama: 0.0 if self.kerusakan == nama
                else min(abs(v[a] - v[b]) / ohm / penuh, 1.0)
                for nama, (a, b, ohm, penuh) in self.LAMPU.items()}


class Rangkaian(RangkaianDasar):
    """baterai(+) -A- sakelar -B- resistor -C- lampu -D- kabel -E- baterai(-)"""
    kunci = "SERI"
    nama = "Lampu seri"
    titik = ("A", "B", "C", "D", "E")
    utama = ("A", "E")
    judul = "Lampunya tidak menyala terang. Bagian mana yang rusak?"
    petunjuk = ("Pakai DCV 10. Taruh hitam di E, lalu geser merah dari A ke B, C, dan D. "
                "Kerusakan ada di tempat tegangannya hilang.")
    LAMPU = {"lampu": ("C", "D", 50, 0.06)}
    KERUSAKAN = {
        "baterai": ("Baterai lemah", "A–E hanya sekitar 2,4 V, padahal seharusnya 9 V."),
        "sakelar": ("Sakelar tidak menyambung", "Sakelar sudah ON, tetapi 9 V di A hilang "
                                                "di B."),
        "resistor": ("Resistor putus", "Tegangan masih 9 V di B, lalu hilang di C."),
        "lampu": ("Lampu putus", "Tegangan masih 9 V di C, lalu hilang di D."),
        "kabel": ("Kabel D–E putus", "Terhadap E, titik D masih 9 V. Kabel yang baik "
                                     "seharusnya 0 V."),
    }

    def _elemen(self):
        return [("A", "B", self._r("sakelar", 0.02) if self.menyala else inf),
                ("B", "C", self._r("resistor", 100.0)), ("C", "D", self._r("lampu", 50.0)),
                ("D", "E", self._r("kabel", 0.02))]

    def _sumber(self):
        return [("A", "E", 2.4 if self.kerusakan == "baterai" else 9.0, 0.5, False)]

    def terang_lampu(self, jembatan=None):
        return self.nyala(jembatan)["lampu"]


class Paralel(RangkaianDasar):
    """Dua lampu paralel di belakang satu sakelar."""
    kunci = "PARALEL"
    nama = "Lampu paralel"
    titik = ("A", "B", "C", "D", "E")
    utama = ("B", "E")
    judul = "Dua lampu paralel ini bermasalah. Bagian mana yang rusak?"
    petunjuk = ("Pakai DCV 10 dengan hitam di E. Jika satu lampu saja yang mati, periksa "
                "cabangnya: titik C untuk L1, titik D untuk L2. Lampu yang mendapat 9 V tetapi "
                "tetap mati berarti putus.")
    LAMPU = {"lampu1": ("B", "C", 100, 0.09), "lampu2": ("B", "D", 100, 0.09)}
    KERUSAKAN = {
        "baterai": ("Baterai lemah", "Kedua lampu redup, dan A–E hanya sekitar 2,4 V."),
        "sakelar": ("Sakelar tidak menyambung", "Kedua lampu mati. A masih 9 V, B 0 V."),
        "lampu1": ("Lampu L1 putus", "L1 mati padahal di antara B dan C ada 9 V."),
        "lampu2": ("Lampu L2 putus", "L2 mati padahal di antara B dan D ada 9 V."),
        "kabel1": ("Kabel C–E putus", "L1 mati, tetapi C terhadap E tetap 9 V."),
        "kabel2": ("Kabel D–E putus", "L2 mati, tetapi D terhadap E tetap 9 V."),
    }

    def _elemen(self):
        return [("A", "B", self._r("sakelar", 0.02) if self.menyala else inf),
                ("B", "C", self._r("lampu1", 100.0)), ("C", "E", self._r("kabel1", 0.02)),
                ("B", "D", self._r("lampu2", 100.0)), ("D", "E", self._r("kabel2", 0.02))]

    def _sumber(self):
        return [("A", "E", 2.4 if self.kerusakan == "baterai" else 9.0, 0.5, False)]


class Pembagi(RangkaianDasar):
    """Pembagi tegangan: 12 V dibagi dua resistor 1 k, keluarannya 6 V di B."""
    kunci = "PEMBAGI"
    nama = "Pembagi tegangan"
    ohm = 1000.0  # nilai R1 dan R2
    titik = ("A", "B", "C")
    utama = ("B", "C")
    judul = "Keluaran di B seharusnya 6 V. Mengapa sekarang tidak?"
    petunjuk = ("Pakai DCV 50, lalu DCV 10 jika tegangannya kecil. Taruh hitam di C, ukur A "
                "dulu, lalu B. R1 dan R2 sama besar, jadi B harus setengah dari A.")
    KERUSAKAN = {
        "catu": ("Catu daya lemah", "A hanya sekitar 7 V. B tetap setengahnya, jadi kedua "
                                    "resistor baik."),
        "r1": ("R1 putus", "A 12 V, tetapi B 0 V: tidak ada yang mengalir lewat R1."),
        "r2": ("R2 putus", "B sama dengan A, 12 V: tidak ada yang menurunkan tegangannya."),
        "r1_naik": ("Nilai R1 naik", "A 12 V, tetapi B hanya sekitar 2 V. R1 menahan "
                                     "terlalu banyak."),
    }

    def _elemen(self):
        r1 = self.ohm * (4.7 if self.kerusakan == "r1_naik" else 1)
        return [("A", "B", self._r("r1", r1)), ("B", "C", self._r("r2", self.ohm))]

    def _sumber(self):
        if not self.menyala:
            return []
        return [("A", "C", 7.0 if self.kerusakan == "catu" else 12.0, 0.1, False)]


class Adaptor(RangkaianDasar):
    """Trafo, dioda penyearah, dan kapasitor: 220 V AC menjadi 11 V DC."""
    kunci = "ADAPTOR"
    nama = "Adaptor"
    titik = ("L", "N", "S1", "S2", "P", "M")
    utama = ("P", "M")
    judul = "Adaptor ini tidak mengeluarkan 11 V DC. Bagian mana yang rusak?"
    petunjuk = ("Telusuri dari depan: L–N 220 V AC (ACV 250), S1–S2 sekitar 9 V AC (ACV 50), "
                "lalu P–M 11 V DC (DCV 50, merah di P). Hati-hati, L dan N bertegangan "
                "tinggi.")
    LAMPU = {"led": ("P", "M", 1000, 0.0113)}
    KERUSAKAN = {
        "kabel": ("Kabel PLN putus", "L–N 0 V: listrik tidak sampai ke trafo."),
        "trafo": ("Trafo putus", "L–N 220 V AC, tetapi S1–S2 0 V."),
        "dioda": ("Dioda penyearah putus", "S1–S2 9 V AC, tetapi P–M 0 V DC."),
        "kapasitor": ("Kapasitor kering", "P–M hanya sekitar 7 V DC karena tegangannya "
                                          "tidak lagi diratakan."),
    }

    def _elemen(self):
        return [("L", "N", 800.0), ("S1", "S2", 2000.0), ("P", "M", 1000.0)]

    def _sumber(self):
        if not self.menyala or self.kerusakan == "kabel":
            return []
        daftar = [("L", "N", 220.0, 0.3, True)]
        if self.kerusakan != "trafo":
            daftar.append(("S1", "S2", 9.0, 1.0, True))
            if self.kerusakan != "dioda":
                dc = 6.8 if self.kerusakan == "kapasitor" else 11.3
                daftar.append(("P", "M", dc, 2.0, False))
        return daftar


class Rumah(RangkaianDasar):
    """Saklar lampu rumah: MCB -F- saklar -S- kabel -T- lampu -N- kabel -G- netral"""
    kunci = "RUMAH"
    nama = "Saklar lampu rumah"
    fungsi = "ACV"
    titik = ("F", "S", "T", "N", "G")
    utama = ("F", "G")
    judul = "Lampu rumah tidak menyala. Bagian mana yang rusak?"
    petunjuk = ("Pakai ACV 250. Taruh hitam di G (netral), lalu geser merah dari F ke S, T, "
                "dan N. Ini hanya simulasi: di rumah, matikan MCB dan minta bantuan teknisi "
                "listrik.")
    LAMPU = {"lampu": ("T", "N", 4840, 220 / 4840)}
    KERUSAKAN = {
        "mcb": ("MCB turun atau rusak", "F terhadap G 0 V: listrik tidak keluar dari MCB."),
        "saklar": ("Saklar rusak", "F 220 V, tetapi S 0 V walaupun saklar ON."),
        "kabel": ("Kabel fasa S–T putus", "S 220 V, tetapi T 0 V."),
        "lampu": ("Lampu putus", "T 220 V, tetapi N 0 V."),
        "netral": ("Kabel netral N–G putus", "N terhadap G 220 V. Kabel netral yang baik "
                                             "seharusnya 0 V."),
    }

    def _elemen(self):
        return [("F", "S", self._r("saklar", 0.02) if self.menyala else inf),
                ("S", "T", self._r("kabel", 0.05)), ("T", "N", self._r("lampu", 4840.0)),
                ("N", "G", self._r("netral", 0.05))]

    def _sumber(self):
        return [("F", "G", 0.0 if self.kerusakan == "mcb" else 220.0, 0.3, True)]

    @property
    def bertegangan(self):
        return self.kerusakan != "mcb"  # F tetap bertegangan walaupun saklar OFF


RANGKAIAN = (Rangkaian, Paralel, Pembagi, Adaptor, Rumah)


class PembagiUji(Pembagi):
    """Pembagi tegangan sehat dengan resistor pilihan, untuk halaman Pengaruh alat."""

    def __init__(self, ohm):
        super().__init__()
        self.ohm = float(ohm)


# --- Papan rakit ---------------------------------------------------------

class Papan(RangkaianDasar):
    """Papan 4 x 4 titik. Setiap ruas di antara dua titik bisa diisi satu bagian."""
    kunci = "RAKIT"
    nama = "Rangkaian rakitan"
    titik = tuple(f"{k}{b}" for b in "1234" for k in "ABCD")
    utama = ("A1", "A4")
    RUAS = tuple((f"{k}{b}", f"{chr(ord(k) + 1)}{b}") for b in "1234" for k in "ABC") + tuple(
        (f"{k}{b}", f"{k}{int(b) + 1}") for b in "123" for k in "ABCD")
    BATERAI = {"B9": (9.0, 1.5), "B15": (1.5, 0.2)}  # volt, hambatan dalam
    RESISTOR = {"R100": 100.0, "R1K": 1000.0, "R10K": 10000.0}
    JENIS = {"KABEL": "Kabel", "B9": "Baterai 9 V", "B15": "Baterai AA 1,5 V",
             "R100": "Resistor 100 Ω", "R1K": "Resistor 1 kΩ", "R10K": "Resistor 10 kΩ",
             "LAMPU": "Lampu", "SAKLAR": "Sakelar"}
    OHM_LAMPU, ARUS_LAMPU = 150.0, 0.055
    ARUS_KORSLET = 2.0

    def __init__(self, data=()):
        super().__init__()
        self.isi = {}  # ruas: [jenis, balik, menyala]
        self._ingatan = {}
        for a, b, jenis, balik, menyala in data:
            if (a, b) in self.RUAS and jenis in self.JENIS:
                self.isi[a, b] = [jenis, bool(balik), bool(menyala)]

    def ke_data(self):
        return [[*ruas, *bagian] for ruas, bagian in self.isi.items()]

    def pasang(self, ruas, jenis):
        """Mengisi ruas. Baterai yang diklik lagi berbalik arah. None mengosongkan."""
        lama = self.isi.get(ruas)
        if jenis is None:
            self.isi.pop(ruas, None)
        elif lama and lama[0] == jenis and jenis in self.BATERAI:
            lama[1] = not lama[1]
        else:
            self.isi[ruas] = [jenis, False, True]
        self._ingatan.clear()

    def balik_sakelar(self, ruas):
        self.isi[ruas][2] = not self.isi[ruas][2]
        self._ingatan.clear()

    @property
    def LAMPU(self):
        return {ruas: (*ruas, self.OHM_LAMPU, self.ARUS_LAMPU)
                for ruas, (jenis, _, _) in self.isi.items() if jenis == "LAMPU"}

    def _elemen(self):
        daftar = []
        for (a, b), (jenis, _, menyala) in self.isi.items():
            ohm = {"KABEL": 0.01, "LAMPU": self.OHM_LAMPU,
                   "SAKLAR": 0.02 if menyala else inf, **self.RESISTOR}.get(jenis)
            if ohm is not None:
                daftar.append((a, b, ohm))
        return daftar

    def _sumber(self):
        daftar = []
        for (a, b), (jenis, balik, _) in self.isi.items():
            if jenis in self.BATERAI:
                volt, ohm = self.BATERAI[jenis]
                daftar.append((*((a, b) if balik else (b, a)), volt, ohm, False))
        return daftar

    @property
    def bertegangan(self):
        return bool(self._sumber())

    def _ingat(self, kunci, hitung):
        """Hasil disimpan sampai susunannya berubah, karena gambar sering diperbarui."""
        if kunci not in self._ingatan:
            self._ingatan[kunci] = hitung()
        return self._ingatan[kunci]

    def setara(self, merah, hitam):
        return self._ingat((merah, hitam), lambda: super(Papan, self).setara(merah, hitam))

    def nyala(self, jembatan=None):
        return self._ingat(("nyala", jembatan), lambda: super(Papan, self).nyala(jembatan))

    def korslet(self):
        """True jika ada baterai yang arusnya jauh di atas wajar."""
        def hitung():
            v = self._tegangan(False)
            return any(abs(volt - (v[a] - v[b])) / ohm > self.ARUS_KORSLET
                       for a, b, volt, ohm, _ in self._sumber())
        return self._ingat("korslet", hitung)


CONTOH_RAKITAN = {
    "Lampu dan sakelar": [
        ["A2", "A3", "B9", True, True], ["A1", "A2", "KABEL", False, True],
        ["A1", "B1", "SAKLAR", False, True], ["B1", "C1", "KABEL", False, True],
        ["C1", "C2", "KABEL", False, True], ["C2", "C3", "LAMPU", False, True],
        ["B3", "C3", "KABEL", False, True], ["A3", "B3", "KABEL", False, True]],
    "Dua lampu paralel": [
        ["A2", "A3", "B9", True, True], ["A2", "B2", "KABEL", False, True],
        ["B2", "C2", "KABEL", False, True], ["B2", "B3", "LAMPU", False, True],
        ["C2", "C3", "LAMPU", False, True], ["B3", "C3", "KABEL", False, True],
        ["A3", "B3", "KABEL", False, True]],
    "Pembagi tegangan": [
        ["A2", "A3", "B9", True, True], ["A1", "A2", "KABEL", False, True],
        ["A1", "B1", "KABEL", False, True], ["B1", "C1", "KABEL", False, True],
        ["C1", "C2", "R1K", False, True], ["C2", "C3", "R1K", False, True],
        ["C3", "C4", "KABEL", False, True], ["B4", "C4", "KABEL", False, True],
        ["A4", "B4", "KABEL", False, True], ["A3", "A4", "KABEL", False, True]],
}


# --- Transistor dengan probe HFE-6T --------------------------------------

class TransistorHfe(Benda):
    """Transistor yang diukur hFE-nya memakai probe tambahan HFE-6T.

    Menurut buku manual: sakelar di x10, probe hitam ke jack HFE-6T untuk NPN
    (merah untuk PNP), klip hitam ke basis, klip merah ke kolektor, dan probe yang
    tersisa ke emitor.
    """
    kunci = "HFE"
    titik = ("E", "B", "C", "JACK")
    baca = "HFE"

    def __init__(self, hfe, jenis="NPN", bocor=inf):
        self.hfe, self.jenis, self.bocor = hfe, jenis, bocor
        self.nilai = hfe
        self.nama = f"Transistor {jenis}"
        self.utama = ("E", "JACK") if jenis == "NPN" else ("JACK", "E")
        self.klip = {"hitam": None, "merah": None}

    @property
    def klip_benar(self):
        return self.klip == {"hitam": "B", "merah": "C"}

    def pasang_klip(self):
        self.klip = {"hitam": "B", "merah": "C"}

    def skala_baca(self, batas):
        return meter.HFE[0]

    def cek_batas(self, batas):
        return batas == meter.OHM[1]

    @staticmethod
    def _dari_hfe(hfe):
        posisi = meter.posisi_angka("HFE", hfe)
        return Setara(r=meter.OHM_TENGAH * 10 * (1 / posisi - 1))

    def setara(self, merah, hitam):
        npn = self.jenis == "NPN"
        if "JACK" in (merah, hitam):
            if (merah, hitam) != self.utama:
                return PUTUS
            if self.klip_benar:
                return self._dari_hfe(self.hfe)
            if self.klip == {"hitam": "C", "merah": "B"}:
                return self._dari_hfe(4)  # terbalik: penguatannya hampir tidak ada
            return PUTUS
        # Tanpa HFE-6T: uji sambungan biasa dan arus bocor ICEO.
        positif, negatif = (hitam, merah) if npn else (merah, hitam)
        if positif == "B":
            return Setara(r=2, jatuh=0.65)
        if (positif, negatif) == ("C", "E"):
            return Setara(r=self.bocor) if self.bocor != inf else PUTUS
        return PUTUS


# --- Membuat benda -------------------------------------------------------

def dari_teks(teks):
    """'Baterai AA: 1,5 V' atau '330 ohm' menjadi benda. ValueError jika tidak jelas."""
    for jenis in KOMPONEN + (Led,):
        if teks.strip().lower() == jenis.nama.lower():
            return jenis()
    if "npn" in teks.lower():
        return TransistorHfe(200, "NPN")
    if "pnp" in teks.lower():
        return TransistorHfe(100, "PNP", bocor=12000.0)
    nilai, satuan = meter.baca_masukan(teks.split(":")[-1])
    if satuan == "dB":
        return SinyalAudio(nilai)
    if satuan == "Ω":
        return Resistor(nilai)
    if satuan == "A" and nilai > 0:
        return Arus(nilai)
    if satuan == "F" and nilai > 0:
        return KapasitorBernilai(nilai)
    if satuan == "VAC":
        return Sumber("PLN" if nilai >= 100 else "TRAFO", nilai, ac=True)
    if satuan == "V":
        return Sumber({1.5: "AA", 9: "9V", 12: "AKI"}.get(nilai, "CATU"), nilai)
    raise ValueError("Satuan belum ditulis")


def acak_praktik(acak=random, hanya=None):
    """Benda untuk halaman Praktik: nilai aslinya sedikit berbeda dari tulisannya.

    hanya: batasi ke satu fungsi, misalnya "DCV", untuk pelajaran tertentu.
    """
    while True:
        b = _acak_praktik(acak)
        if hanya is None or (b.baca or b.fungsi) == hanya:
            return b


def _acak_praktik(acak):
    def antara(a, b):
        return meter.bulatkan(acak.uniform(a, b))

    def resistor():
        tertulis = acak.choice([47, 100, 220, 330, 470, 1000, 2200, 4700, 10000, 22000,
                                47000, 1000000, 2200000])
        return Resistor(tertulis * acak.uniform(0.96, 1.04), tertulis)

    def arus():
        tertulis = acak.choice([30e-6, 40e-6, 1.5e-3, 2e-3, 10e-3, 15e-3, 20e-3, 60e-3,
                                120e-3])
        return Arus(tertulis * acak.uniform(0.96, 1.04), tertulis)

    def kapasitor():
        tertulis = acak.choice([0.1e-6, 0.22e-6, 0.47e-6, 1e-6, 2.2e-6, 4.7e-6])
        return KapasitorBernilai(tertulis * acak.uniform(0.92, 1.08), tertulis)

    def audio():
        db = acak.choice([8, 10, 12, 16, 18, 24, 28])
        return SinyalAudio(db + acak.uniform(-0.8, 0.8), db)

    def hfe():
        return TransistorHfe(acak.choice([60, 90, 120, 180, 250, 350, 450]),
                             acak.choice(["NPN", "PNP"]))

    return acak.choice([
        lambda: Sumber("AA", antara(1.2, 1.6), tertulis=1.5),
        lambda: Sumber("9V", antara(7.4, 9.4), tertulis=9),
        lambda: Sumber("AKI", antara(11.6, 12.8), tertulis=12),
        lambda: Sumber("CATU", antara(23, 25), tertulis=24),
        lambda: Sumber("TRAFO", antara(5.7, 6.4), ac=True, tertulis=6),
        lambda: Sumber("TRAFO", antara(11.5, 12.8), ac=True, tertulis=12),
        lambda: Sumber("PLN", antara(212, 230), ac=True, tertulis=220),
        resistor, resistor, resistor, arus, arus, kapasitor, audio, hfe,
    ])()
