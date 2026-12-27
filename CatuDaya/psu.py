"""Mesin catu daya GPP-4323: empat kanal, tombol, proteksi, seri/paralel, dan mode Load.

Rentang dan urutan tombolnya mengikuti buku manual seri GPP. Tidak bergantung pada Qt.
Titik sambung bernama "1+", "1-", sampai "4-", dan "GND".
"""

import math
from dataclasses import dataclass

from psu_lanjut import Lanjut

OPP = 50.0                    # watt, batas tetap mode Load per kanal
MEMORI = 10                   # setelan yang bisa disimpan


@dataclass(frozen=True)
class Batas:
    v: float                  # Vset terbesar
    i: float                  # Iset terbesar
    ovp: float
    ocp: float


BATAS = {1: Batas(33.0, 3.2, 35.0, 3.5), 2: Batas(33.0, 3.2, 35.0, 3.5),
         3: Batas(5.5, 1.1, 6.0, 1.2), 4: Batas(16.0, 1.1, 16.5, 1.2)}
# medan -> (jumlah angka di belakang koma, satuan F1, satuan F2)
MEDAN = {"v": (3, "V", "mV"), "i": (4, "A", "mA"), "ovp": (1, "V", "mV"), "ocp": (2, "A", "mA"),
         "lv": (2, "V", "mV"), "li": (3, "A", "mA"), "lr": (0, "OHM", "")}
TERMINAL = ("4+", "4-", "1+", "1-", "GND", "2+", "2-", "3+", "3-")


class Kanal:
    def __init__(self, nomor):
        b = BATAS[nomor]
        self.nomor = nomor
        self.v, self.i = 0.0, 3.0 if b.i > 2 else 1.0
        self.ovp, self.ocp = 5.5 if nomor == 3 else b.ovp, b.ocp    # seperti di foto alat aslinya
        self.ovp_nyala = self.ocp_nyala = False
        self.keluar = False
        self.trip = ""                       # "", "OVP", "OCP", atau "OPP"
        self.load, self.jenis = False, "CC"  # mode Load, dan CC, CV, atau CR
        self.lv, self.li, self.lr = 1.5, 0.0, 1000.0
        self.volt, self.arus, self.cc = 0.0, 0.0, False    # hasil ukur

    def setelan(self):
        return [self.v, self.i, self.ovp, self.ocp, self.ovp_nyala, self.ocp_nyala, self.load,
                self.jenis, self.lv, self.li, self.lr]

    def pakai(self, isi):
        (self.v, self.i, self.ovp, self.ocp, self.ovp_nyala, self.ocp_nyala, self.load,
         self.jenis, self.lv, self.li, self.lr) = isi


class Psu:
    def __init__(self):
        self.kanal = {n: Kanal(n) for n in BATAS}
        self.nyala, self.aktif = True, 1
        self.rangkai = ""                    # "", "SER", atau "PAR"
        self.menu = "utama"                  # utama, lindung, memori, atau lanjut
        self.medan, self.ketik, self.kursor = "", "", 0
        self.kunci = False
        self.memori, self.nomor_memori = {}, 0
        self.saat_memori = None
        self.pesan = ""
        self.beban = {}                      # (terminal merah, terminal hitam) -> benda
        self.kini = 0.0
        self.lanjut = Lanjut(self)           # menu System dan Advance

    # --- Bantuan ---------------------------------------------------------

    @property
    def k(self):
        return self.kanal[self.aktif]

    def terkunci(self, medan):
        """Setelan CH2 yang mengikuti CH1 saat seri atau paralel."""
        return self.aktif == 2 and (self.rangkai == "SER" and medan == "v"
                                    or self.rangkai == "PAR" and medan in ("v", "i"))

    def _rentang(self, medan, nomor=None):
        b = BATAS[nomor or self.aktif]
        return {"v": (0.0, b.v), "i": (0.0, b.i), "ovp": (0.5, b.ovp), "ocp": (0.05, b.ocp),
                "lv": (1.5, 33.0), "li": (0.0, 3.2), "lr": (1.0, 1000.0)}[medan]

    def _matikan(self, *nomor):
        for n in nomor or self.kanal:
            self.kanal[n].keluar = False

    # --- Tombol ----------------------------------------------------------

    def label_fungsi(self):
        """Tulisan keenam tombol fungsi di bawah layar."""
        if self.menu == "lanjut":
            return self.lanjut.label_fungsi()
        if self.ketik:
            _, satu, dua = MEDAN[self.medan]
            return [satu, dua, "", "", "", "Cancel"]
        if self.menu == "memori":
            return ["", "", "Save", "Recall", "", "Return"]
        if self.menu == "lindung":
            return ["OVP", "OCP", f"OVP {'OFF' if self.k.ovp_nyala else 'ON'}",
                    f"OCP {'OFF' if self.k.ocp_nyala else 'ON'}", "", "Return"]
        if self.k.load:
            lain = [j for j in ("CV", "CC", "CR") if j != self.k.jenis]
            return [{"CV": "Vset", "CC": "Iset", "CR": "Rset"}[self.k.jenis], "", "Protect", *lain,
                    "PWR Mode"]
        return ["Voltage", "Current", "Protect",
                "Independ" if self.rangkai == "SER" else "Series",
                "Independ" if self.rangkai == "PAR" else "Parallel", "Load Mode"]

    def tekan(self, nama):
        if nama == "POWER":
            self.nyala = not self.nyala
            self._matikan()
            self._batal()
            self.menu, self.kunci = "utama", False
            self.lanjut.henti_semua()
            if self.nyala and self.lanjut.saat_nyala == "Default":
                self.pabrik()
            return self.hitung()
        if not self.nyala:
            return None
        self.pesan = ""
        if nama == "Lock":
            self.kunci = True
        elif self.kunci and not nama.startswith("OUT") and nama != "ALL":
            if nama == "F6":                 # F6 membuka kunci
                self.kunci = False
            else:
                self.pesan = "Panel terkunci. Tekan F6."
        elif nama in ("CH1", "CH2", "CH3", "CH4"):
            self.aktif = int(nama[2])
            self.menu = "lanjut" if self.menu == "lanjut" else "utama"
            self.lanjut.isian = None
            self._batal()
        elif nama.startswith("OUT"):
            self._ganti_keluaran(int(nama[3]))
        elif nama == "ALL":
            sama = len({k.keluar for k in self.kanal.values()}) == 1
            nyala = sama and not self.k.keluar
            for k in self.kanal.values():
                k.keluar, k.trip = nyala, "" if nyala else k.trip
        elif nama == "Memory":
            self.menu = "utama" if self.menu == "memori" else "memori"
            self._batal()
        elif nama in ("System", "Advance"):
            self._batal()
            self.lanjut.buka(nama)
        elif self.menu == "lanjut":
            if nama[0] == "F":
                self.lanjut.fungsi(int(nama[1]))
            else:
                self.lanjut.tekan(nama)
        elif nama in ("KIRI", "KANAN"):
            if self.lanjut.tampil > 5 and not self.medan:
                pilih = "vip"
                i = pilih.index(self.lanjut.acuan_pilih) + (1 if nama == "KANAN" else -1)
                self.lanjut.acuan_pilih = pilih[i % 3]
            self._geser(1 if nama == "KIRI" else -1)
        elif nama == "Enter":
            if self.ketik:
                self._terapkan(1.0)
        elif nama[0] == "F":
            self._fungsi(int(nama[1]))
        elif self.medan:
            if nama != "." or "." not in self.ketik:
                self.ketik = (self.ketik + nama)[:7]
        return self.hitung()

    def _batal(self):
        self.medan, self.ketik, self.kursor = "", "", 0

    def _ganti_keluaran(self, n):
        k = self.kanal[n]
        k.keluar = not k.keluar
        if k.keluar:
            k.trip = ""

    def _fungsi(self, n):
        label = self.label_fungsi()[n - 1]
        if not label:
            return
        if self.ketik:
            if label == "Cancel":
                self.ketik = ""
            else:
                self._terapkan(1e-3 if label[0] == "m" else 1.0)
        elif label == "Return":
            self.menu = "utama"
            self._batal()
        elif label in ("Save", "Recall"):
            self._memori(label)
        elif label in ("OVP ON", "OVP OFF"):
            self.k.ovp_nyala = label == "OVP ON"
        elif label in ("OCP ON", "OCP OFF"):
            self.k.ocp_nyala = label == "OCP ON"
        elif label == "Protect":
            self.menu = "lindung"
            self._batal()
        elif label in ("CV", "CC", "CR"):
            self.k.jenis = label
            self._batal()
        elif label in ("Series", "Parallel", "Independ"):
            self._rangkaikan({"Series": "SER", "Parallel": "PAR"}.get(label, ""))
        elif label in ("Load Mode", "PWR Mode"):
            self._mode_load(label == "Load Mode")
        else:
            self._buka({"Voltage": "v", "Current": "i", "OVP": "ovp", "OCP": "ocp", "Vset": "lv",
                        "Iset": "li", "Rset": "lr"}[label])

    def _buka(self, medan):
        if self.terkunci(medan):
            self.pesan = "CH2 mengikuti CH1. Tekan CH1 dulu."
            return
        self.medan, self.ketik = medan, ""
        self.kursor = 0

    def _rangkaikan(self, jenis):
        """Beralih mandiri, seri, atau paralel. Keluaran CH1 dan CH2 mati otomatis."""
        if self.kanal[1].load or self.kanal[2].load:
            self.pesan = "Seri dan paralel tidak bisa saat mode Load."
            return
        self.rangkai = jenis
        self._matikan(1, 2)
        self._ikuti()
        self._batal()

    def _mode_load(self, nyala):
        if self.aktif not in (1, 2):
            self.pesan = "Mode Load hanya ada di CH1 dan CH2."
            return
        if nyala and self.rangkai:
            self.pesan = "Kembalikan ke Independent dulu."
            return
        self.k.load = nyala
        self._matikan(self.aktif)
        self._batal()

    def _ikuti(self):
        if self.rangkai:
            self.kanal[2].v = self.kanal[1].v
            if self.rangkai == "PAR":
                self.kanal[2].i = self.kanal[1].i

    def _memori(self, label):
        n = str(self.nomor_memori)
        if label == "Save":
            self.memori[n] = [self.rangkai] + [k.setelan() for k in self.kanal.values()]
            self.pesan = f"Tersimpan di {n}"
            if self.saat_memori:
                self.saat_memori()
        elif n in self.memori:
            self.rangkai, *isi = self.memori[n]
            for k, x in zip(self.kanal.values(), isi):
                k.pakai(x)
            self._matikan()                  # Recall selalu mematikan keluaran
            self.pesan = f"Dipanggil dari {n}"
        else:
            self.pesan = f"Memori {n} kosong"

    # --- Mengubah nilai --------------------------------------------------

    def _atur(self, medan, nilai):
        desimal = MEDAN[medan][0]
        bawah, atas = self._rentang(medan)
        self.setel(self.aktif, medan, round(min(max(nilai, bawah), atas), desimal))

    def setel(self, nomor, medan, nilai):
        setattr(self.kanal[nomor], medan, nilai)
        self._ikuti()

    def _terapkan(self, kali):
        teks, self.ketik = self.ketik, ""
        if not teks.strip("."):
            return
        nilai = float(teks) * kali
        bawah, atas = self._rentang(self.medan)
        if nilai > atas + 1e-9 or nilai < bawah - 1e-9:
            self.pesan = "Di luar rentang"
            return
        self._atur(self.medan, nilai)

    def _geser(self, arah):
        if self.medan and not self.ketik:
            desimal = MEDAN[self.medan][0]
            atas = desimal + len(str(int(self._rentang(self.medan)[1]))) - 1
            self.kursor = min(max(self.kursor + arah, 0), atas)

    def putar(self, arah):
        """Kenop: mengubah angka bergaris bawah, atau memilih nomor memori."""
        if not self.nyala or self.kunci:
            return None
        if self.menu == "lanjut":
            self.lanjut.putar(arah)
        elif self.menu == "memori":
            self.nomor_memori = (self.nomor_memori + arah) % MEMORI
        elif self.lanjut.tampil > 5 and not self.medan:
            a = self.lanjut.acuan            # tampilan gelombang: menggeser garis nolnya
            a[self.lanjut.acuan_pilih] = min(max(a[self.lanjut.acuan_pilih] + arah, -8), 8)
        elif self.medan and not self.ketik:
            langkah = 10.0 ** (self.kursor - MEDAN[self.medan][0])
            self._atur(self.medan, getattr(self.k, self.medan) + arah * langkah)
        return self.hitung()

    def pabrik(self):
        """Setelan awal semua kanal. Isi memori tidak ikut terhapus."""
        self.rangkai, self.aktif = "", 1
        self._matikan()
        for n, k in self.kanal.items():
            k.pakai(Kanal(n).setelan())
            k.trip = ""

    def detak(self, kini):
        """Waktu berjalan. (keluaran berubah, layar perlu digambar ulang)"""
        self.kini = kini
        return self.lanjut.detak() if self.nyala else (False, False)

    # --- Rangkaian luar --------------------------------------------------

    def potensial(self):
        """Titik sambung -> (kelompok, tegangan tanpa beban). Kelompok berbeda tidak terhubung."""
        hasil = {"GND": ("tanah", 0.0)}
        for n, k in self.kanal.items():
            v = k.v if self.nyala and k.keluar and not k.load else 0.0
            kelompok = 1 if n == 2 and self.rangkai else n
            if n == 2 and self.rangkai == "SER":         # CH2+ tersambung ke CH1-
                hasil["2+"], hasil["2-"] = (kelompok, 0.0), (kelompok, -v)
            else:
                hasil[f"{n}+"], hasil[f"{n}-"] = (kelompok, v), (kelompok, 0.0)
        return hasil

    def _jalur(self, a, b):
        """(tegangan, batas arus, kanal yang dilewati) antara dua titik, atau None."""
        p = self.potensial()
        if a not in p or b not in p or a == b or p[a][0] != p[b][0]:
            return None
        kanal = sorted({int(x[0]) for x in (a, b)})
        if self.rangkai == "SER" and p[a][0] == 1:
            kanal = {("1+", "2-"): [1, 2], ("1+", "2+"): [1], ("1-", "2-"): [2],
                     ("1-", "2+"): []}.get(tuple(sorted((a, b))), kanal)
        if self.rangkai == "PAR" and p[a][0] == 1:
            kanal = [1, 2]
        elif len(kanal) == 2 and self.rangkai != "SER":
            return None
        hidup = [self.kanal[n] for n in kanal]
        if not kanal or not self.nyala:
            return 0.0, 0.0, []
        if self.rangkai == "PAR" and len(kanal) == 2:
            hidup = [k for k in hidup if k.keluar]
            return p[a][1] - p[b][1] if hidup else 0.0, sum(k.i for k in hidup), hidup
        if not all(k.keluar for k in hidup):
            return 0.0, 0.0, []
        return p[a][1] - p[b][1], min(k.i for k in hidup), hidup

    def hitung(self):
        """Titik kerja setiap kanal dengan benda yang sedang tersambung."""
        for k in self.kanal.values():
            k.arus, k.cc = 0.0, False
            k.volt = k.v if self.nyala and k.keluar and not k.load else 0.0
        if not self.nyala:
            return
        for (merah, hitam), benda in self.beban.items():
            benda.volt = benda.arus = 0.0
            n = int(merah[0]) if merah[0].isdigit() else 0
            if n in (1, 2) and self.kanal[n].load and {merah, hitam} == {f"{n}+", f"{n}-"}:
                self._sebagai_beban(self.kanal[n], benda, merah[1] == "+")
                continue
            jalur = self._jalur(merah, hitam)
            if jalur is None or not jalur[2]:
                continue
            v, batas, hidup = jalur
            v, i, cc = titik_kerja(benda, abs(v), batas, 1 if v >= 0 else -1)
            benda.volt, benda.arus = v, i
            self._bagi(hidup, abs(v), abs(i), cc)
        self._proteksi()

    def _bagi(self, hidup, v, i, cc):
        """Membagikan hasilnya ke kanal yang dilewati arusnya."""
        if len(hidup) == 2 and self.rangkai == "PAR":
            jumlah = sum(k.i for k in hidup) or 1.0
            for k in hidup:
                k.volt, k.arus, k.cc = v, i * k.i / jumlah, cc
        elif len(hidup) == 2:                # seri: kanal yang batasnya paling kecil membatasi
            sisa = v
            kecil = min(hidup, key=lambda k: k.i)
            for k in sorted(hidup, key=lambda k: k is kecil):
                k.arus = i
                k.volt = min(k.v, sisa) if k is not kecil or cc else k.v
                k.cc = cc and k is kecil
                sisa -= k.volt
        else:
            hidup[0].volt, hidup[0].arus, hidup[0].cc = v, i, cc

    def _sebagai_beban(self, k, benda, searah):
        """Mode Load: kanal menarik arus dari benda yang punya tegangan sendiri."""
        e, r = getattr(benda, "emf", 0.0), getattr(benda, "dalam", 1.0)
        if not searah or e < 1.0:
            return
        k.volt = benda.volt = e
        if not k.keluar:
            return
        i = {"CC": k.li, "CV": max(e - k.lv, 0.0) / r, "CR": e / (r + k.lr)}[k.jenis]
        i = min(i, 3.2, e / r)
        k.arus, k.volt = i, e - i * r
        benda.arus, benda.volt = -i, k.volt
        if k.volt * i > OPP:
            k.keluar, k.trip, k.arus, k.volt, benda.arus = False, "OPP", 0.0, e, 0.0

    def _proteksi(self):
        jatuh = False
        for k in self.kanal.values():
            if not k.keluar:
                continue
            if k.ovp_nyala and k.volt > k.ovp + 1e-6:
                k.trip = "OVP"
            elif k.ocp_nyala and k.arus >= k.ocp - 1e-6 and k.arus > 0:
                k.trip = "OCP"
            else:
                continue
            k.keluar, jatuh = False, True
        if jatuh:
            self.hitung()


def titik_kerja(benda, v, batas, arah=1):
    """(tegangan, arus, CC?) saat benda disambung ke sumber v volt dengan batas arus tertentu."""
    if v <= 0:
        return 0.0, 0.0, False
    if abs(benda.tarik(arah * v)) <= batas + 1e-12:
        return arah * v, benda.tarik(arah * v), False
    a, b = 0.0, v                            # arus naik dengan tegangan, jadi bisa dibagi dua
    for _ in range(getattr(benda, "putaran", 60)):
        c = (a + b) / 2
        if abs(benda.tarik(arah * c)) > batas:
            b = c
        else:
            a = c
    return arah * a, math.copysign(batas, arah), True


# --- Benda yang disambungkan ---------------------------------------------

class Benda:
    """Benda dengan dua kaki. tarik(v): arus pada tegangan v dari merah ke hitam."""
    nama, uraian = "", ""
    v_wajar, v_rusak, i_rusak = 0.0, math.inf, math.inf
    pesan_rusak = ""

    def __init__(self):
        self.volt = self.arus = 0.0
        self.rusak = False

    def tarik(self, v):
        raise NotImplementedError

    def periksa(self):
        """True jika benda ini baru saja rusak oleh tegangan atau arusnya sekarang."""
        if not self.rusak and (abs(self.volt) > self.v_rusak or abs(self.arus) > self.i_rusak):
            self.rusak = True
            return True
        return False


class Resistor(Benda):
    def __init__(self, ohm, watt=50.0):
        super().__init__()
        self.ohm, self.watt = ohm, watt
        self.nama = f"Resistor {ohm:g} Ω"
        self.uraian = f"Resistor daya {watt:g} W."
        self.pesan_rusak = f"Resistornya terbakar: dayanya melebihi {watt:g} W."

    def tarik(self, v):
        return 0.0 if self.rusak else v / self.ohm

    def periksa(self):
        if not self.rusak and abs(self.volt * self.arus) > self.watt * 1.05:
            self.rusak = True
            return True
        return False


class Led(Benda):
    i_rusak = 0.035
    pesan_rusak = "LED-nya putus: arusnya melebihi 35 mA."

    def __init__(self, ohm=0.0):
        super().__init__()
        self.ohm = ohm
        self.nama = f"LED dengan {ohm:g} Ω" if ohm else "LED tanpa resistor"
        self.uraian = "LED merah, sekitar 2 V, paling besar 30 mA."

    def tarik(self, v):
        if self.rusak or v <= 0:
            return 0.0
        a, b = 0.0, 5.0                       # arus: v = i*ohm + tegangan LED(i)
        for _ in range(50):
            i = (a + b) / 2
            if i * (self.ohm + 4) + 0.052 * math.log(i / 1e-18 + 1) > v:
                b = i
            else:
                a = i
        return a

    @property
    def terang(self):
        return 0.0 if self.rusak else min(max(self.arus, 0.0) / 0.02, 1.0)


class Lampu(Benda):
    nama, uraian = "Lampu 12 V", "Lampu pijar 12 V, 1,2 A. Saat dingin hambatannya kecil."
    v_wajar, v_rusak = 12.0, 17.0
    pesan_rusak = "Lampunya putus: tegangannya terlalu tinggi."

    def tarik(self, v):
        return 0.0 if self.rusak else math.copysign(1.2 * (abs(v) / 12) ** 0.6, v)

    @property
    def terang(self):
        return 0.0 if self.rusak else min((abs(self.volt) / 12) ** 2, 1.3)


class Papan5V(Benda):
    nama, uraian = "Papan mikrokontroler 5 V", "Bekerja di 4,5 sampai 5,5 V, menarik 80 mA."
    v_wajar, v_rusak = 5.0, 6.0
    pesan_rusak = "Papannya rusak: tegangannya di atas 6 V atau terbalik."

    def tarik(self, v):
        if self.rusak:
            return v / 1.5                    # IC yang rusak hampir korslet
        return 0.08 * min(max(v, 0.0) / 4.5, 1.0) + (v / 2 if v < -0.7 else 0.0)

    def periksa(self):
        if not self.rusak and (self.volt > self.v_rusak or self.volt < -0.8):
            self.rusak = True
            return True
        return False

    @property
    def terang(self):
        return 1.0 if not self.rusak and 4.5 <= self.volt <= 5.6 else 0.0


class Korslet(Benda):
    nama, uraian = "Kabel korslet", "Kedua kabelnya saling menempel."

    def tarik(self, v):
        return v / 0.05


class Aki(Benda):
    nama, uraian = "Aki 12 V", "Untuk dites dengan mode Load. Hambatan dalamnya 0,15 Ω."
    emf, dalam = 12.6, 0.15

    def tarik(self, v):
        return max((v - self.emf) / self.dalam, 0.0)


class AkiLemah(Aki):
    nama, uraian = "Aki 12 V yang lemah", "Tegangannya masih 12,4 V, tetapi hambatan dalamnya 2 Ω."
    emf, dalam = 12.4, 2.0


BENDA = {"r10": lambda: Resistor(10, 50), "r10kuat": lambda: Resistor(10, 200),
         "r100": lambda: Resistor(100, 5),
         "led": lambda: Led(330), "led0": lambda: Led(0), "lampu": Lampu, "papan": Papan5V,
         "korslet": Korslet, "aki": Aki, "aki_lemah": AkiLemah}
