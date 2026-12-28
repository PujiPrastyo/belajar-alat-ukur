"""Mesin meja lab: papan rakit yang diberi sinyal SFG-2110 dan tegangan GPP-4323.

OUTPUT SFG tersambung ke GEN. CH1 catu daya mengisi rel +, CH2 rel N (negatif), dan CH3 atau CH4
rel S. Tidak bergantung pada Qt.
"""

import cmath
import math
import struct
import wave

import satuan
from psu import Benda
from rangkaian import Penghitung, Rakitan, _rel
from sfg import _HARMONISA, VOLT_MAKS
from sinyal import Gelombang

REL = ("+V", "NV", "SV")          # CH1, CH2 (negatif), dan CH3 atau CH4
R_NYALA, R_MATI = 0.01, 1e5       # hambatan keluaran catu daya saat menyala dan mati
F_AM = 400.0
PEMBAWA_MAKS = 60e3               # batas AM di papan, supaya hitungannya tetap cepat
FAKTOR_ACV = math.pi / (2 * math.sqrt(2))   # alat searah rata-rata dikalibrasi untuk sinus


class Terpotong:
    """Keluaran SFG yang puncaknya terpotong di ±10 V."""

    def __init__(self, g):
        self.g = g
        self.bentuk, self.frek, self.duty, self.langkah = g.bentuk, g.frek, g.duty, 400
        self.vpp, self.offset = g.vpp, g.offset

    def nilai(self, t, tr=0.0):
        return max(-VOLT_MAKS, min(VOLT_MAKS, self.g.nilai(t, tr)))

    def rata(self):
        return sum(self.nilai((i + 0.5) / 400 / self.frek) for i in range(400)) / 400


class GelombangAm:
    """Pembawa yang tingginya naik-turun 400 kali per detik. Satu periodenya 2,5 ms."""
    duty = 0.5

    def __init__(self, g, dalam):
        self.kali = max(1, round(g.frek / F_AM))
        self.pembawa = self.kali * F_AM      # dibulatkan supaya periodenya pas
        self.bentuk, self.frek, self.dalam = "sinus" if g.bentuk == "sinus" else "am", F_AM, dalam
        self.vpp, self.offset = g.vpp, g.offset
        self.g = Gelombang(g.bentuk, self.pembawa, g.vpp, 0.0)
        self.langkah = max(400, 32 * self.kali)

    def nilai(self, t, tr=0.0):
        susut = (1 + self.dalam * math.sin(2 * math.pi * F_AM * t)) / 2
        return self.offset + susut * self.g.nilai(t, tr)

    def rata(self):
        return self.offset


class RakitanLab(Rakitan):
    """Papan rakit yang mengikuti setelan SFG dan catu daya."""
    keterangan = "Rangkaian di meja lab."

    def __init__(self, papan, sfg, psu):
        self.sfg, self.psu = sfg, psu
        self.pesan = ""                      # hal yang tidak bisa dihitung
        self._gerak = False
        self.kanal_s = getattr(papan, "kanal_s", 3)  # kanal catu daya untuk rel S: 3 atau 4
        self.rel = dict.fromkeys(REL, 0.0)   # tegangan tiap rel yang sedang dihitung
        self._ingat, self._isi, self._terakhir = {}, None, None
        self.tambahan = []                   # multimeter, lihat yx360.Meter.bagian
        self.beban = {n: BebanPapan(self, n) for n in REL}
        super().__init__(papan)

    @property
    def tulisan_gen(self):
        """Dua baris di kotak GEN pada papan."""
        s = self.sfg
        if not s.nyala:
            return "SFG", "mati"
        modus = {"am": "AM ", "fm": "FM ", "sweep": "SWP "}.get(s.modus, "")
        return modus + satuan.tulis(s.frek, "Hz"), f"{satuan.tulis(s.vpp, 'V')}pp"

    # --- Hitungan --------------------------------------------------------

    def _gelombang(self):
        """Sinyal SFG yang dipakai mesin rangkaian. Mengisi pesan dan _gerak."""
        s = self.sfg
        self.pesan, self._gerak = "", False
        g = s.gelombang()[0]
        if not s.nyala:
            return Gelombang("sinus", s.frek, 1e-9)
        if s.modus == "am":
            if s.frek > PEMBAWA_MAKS:
                self.pesan = "AM di papan dihitung sampai 60 kHz. Turunkan frekuensinya."
            elif s.ext:
                self.pesan = "Pemodulasi luar tidak dihitung di papan. Matikan EXT (SHIFT 0)."
            else:
                return GelombangAm(g, s.am_dalam)
        elif s.modus:
            self._gerak = True
        return Terpotong(g) if s.terpotong else g

    def ulang(self):
        self.g = self._gelombang()
        self.papan.g = self.g
        p, volt = self.papan, self.rel
        p.catu, p.catu_n, p.catu_s = volt["+V"], volt["NV"], volt["SV"]
        r = {n: R_NYALA if v else R_MATI for n, v in volt.items()}
        h = Penghitung(self.komponen + self.tambahan, self.g, p.catu, r["+V"],
                       {"NV": (-p.catu_n, r["NV"]), "SV": (p.catu_s, r["SV"])})
        self.korslet = h.korslet
        self._siapkan(h)
        self.hambatan = tuple(min(x, 1e8) for x in self.hambatan)
        if self._gerak and not h.lurus:
            self._gerak = False
            self.pesan = ("Sweep dan FM di papan hanya dihitung untuk rangkaian R, C, L, dan op-amp yang "
                          "tidak mentok. Frekuensinya dianggap tetap.")

    def arus_rel(self):
        """Arus rata-rata yang diambil dari setiap rel. Catu daya tidak bisa menyerap arus."""
        hasil = dict.fromkeys(REL, 0.0)
        for nama, i, volt, r in self.hitungan.sumber:
            if i >= 0 and volt:
                beda = (volt - self._rata[i]) / r
                hasil[nama] = max(-beda if nama == "NV" else beda, 0.0)
        return hasil

    def di_rel(self, volt):
        """Arus setiap rel pada tegangan tertentu, diingat selama papannya tidak berubah."""
        kunci = tuple(round(volt[n], 5) for n in REL)
        if kunci not in self._ingat and self._terakhir in self._ingat and not self.hasil.sampai:
            return self._ingat[self._terakhir]       # yang sulit dihitung cukup sekali saja
        if kunci not in self._ingat:
            self.rel = dict(volt)
            self.ulang()
            self._ingat[kunci] = self.arus_rel()
            self._terakhir = kunci
        return self._ingat[kunci]

    def kanal(self, rel):
        """Kanal catu daya yang mengisi sebuah rel."""
        return self.psu.kanal[{"+V": 1, "NV": 2, "SV": self.kanal_s}[rel]]

    def _volt_rel(self, isi):
        """Tegangan setiap rel dari catu daya. isi: "v" (setelannya) atau "volt" (hasilnya)."""
        hasil = {}
        for n in REL:
            k = self.kanal(n)
            hidup = self.psu.nyala and k.keluar and not k.load and not (
                n == "NV" and self.psu.rangkai == "PAR")
            hasil[n] = getattr(k, isi) if hidup else 0.0
        return hasil

    def segarkan(self):
        """Dipanggil setelah papan, SFG, atau catu daya berubah."""
        s = self.sfg
        isi = ([b.listrik for b in self.komponen + self.tambahan], s.gelombang()[0], s.nyala,
               s.modus, s.ext, s.am_dalam, s.terpotong)
        if isi != self._isi:                 # selain itu, hitungan yang lama masih berlaku
            self._isi, self._ingat, self._terakhir = isi, {}, None
        # Kabelnya: CH1 ke rel +, CH2 terbalik ke rel N, CH3 atau CH4 ke rel S. Semuanya
        # bertemu di ground. Pada mode paralel, CH2 sudah tergabung ke CH1 di dalam alat.
        n = self.kanal_s
        self.psu.beban = {("1+", "1-"): self.beban["+V"], (f"{n}+", f"{n}-"): self.beban["SV"]}
        if self.psu.rangkai != "PAR":
            self.psu.beban["2+", "2-"] = self.beban["NV"]
        self.sekarang = self._volt_rel("v")
        for _ in range(3):                   # batas arus satu rel memengaruhi rel lain
            self.psu.hitung()
            baru = self._volt_rel("volt")
            if all(abs(baru[n] - self.sekarang[n]) < 1e-5 for n in REL):
                break
            self.sekarang = baru
        kunci = tuple(round(self.sekarang[n], 5) for n in REL)
        self.di_rel(self.sekarang)
        if self._terakhir != kunci:          # hitungan terakhir memakai tegangan lain
            self._ingat.pop(kunci, None)
            self.di_rel(self.sekarang)

    # --- Sinyal untuk osiloskop ------------------------------------------

    def _bergerak(self, k, t):
        """Tegangan saat sweep atau FM, untuk rangkaian R dan C."""
        s = self.simpul[k]
        fase, f, _ = self.sfg.di(t)
        kunci = round(f, 3 if f < 1e4 else 0)
        if kunci not in self._respon:
            if len(self._respon) > 4000:
                self._respon.clear()
            self._respon[kunci] = [self.hitungan.respon(n * f)
                                   for n, _ in _HARMONISA[self.g.bentuk]]
        x = 2 * math.pi * (fase % 1.0)
        return self._rata[s] + self.g.vpp / 2 * sum(
            besar * (h[s] * cmath.exp(1j * n * x)).imag
            for (n, besar), h in zip(_HARMONISA[self.g.bentuk], self._respon[kunci]))

    def volt(self, k, t, tr=0.0):
        s = self.simpul[k]
        if not self._gerak or s is None or s < 0:
            return super().volt(k, t, tr)
        return self._bergerak(k, t)

    def lambat(self, k, t, tau):
        return self.volt(k, t) if self._gerak else super().lambat(k, t, tau)

    def _pembawa_terlihat(self, k):
        """Saat AM: apakah pembawanya masih tampak di titik ini, atau tinggal pembungkusnya."""
        v = self.hasil.volt[self.simpul[k]]
        tengah = (max(v) + min(v)) / 2
        naik = sum(a < tengah <= b for a, b in zip(v, v[1:]))
        return naik > 4

    def frekuensi(self, k):
        s = self.simpul[k]
        if s is None or s < 0:
            return None
        if self._gerak:
            return self.sfg.di(self.sfg.kini)[1]
        v = self.hasil.volt[s]
        if max(v) - min(v) <= 1e-3:
            return None
        if isinstance(self.g, GelombangAm) and self._pembawa_terlihat(k):
            return self.g.pembawa
        return self.frek

    def pita(self, k):
        if self._gerak:
            f = self.sfg.di(self.sfg.kini)[1]
            return f, f
        if isinstance(self.g, GelombangAm):
            return F_AM, self.g.pembawa
        return self.frek, 4 * self.frek

    _respon = property(lambda self: self.__dict__.setdefault("_simpanan_respon", {}))

    # --- Alat lain -------------------------------------------------------

    def selisih(self, merah, hitam):
        """Tegangan antara dua titik selama satu periode."""
        return [a - b for a, b in zip(self.tegangan(merah), self.tegangan(hitam))]

    def meter(self, merah, hitam, mode):
        """Bacaan multimeter analog antara dua titik. mode: DCV atau ACV."""
        v = self.selisih(merah, hitam)
        rata = self._rata_rata(v)
        if mode == "DCV":
            return rata
        return FAKTOR_ACV * self._rata_rata([abs(x - rata) for x in v])

    def respon(self, titik, f):
        """Penguatan teoretis dari GEN ke sebuah titik, atau None jika ada dioda atau transistor."""
        if not self.hitungan.lurus:
            return None
        h = self.hitungan.respon(f)
        s, g = (self.hitungan.nomor.get(self.hitungan.akar(_rel(n))) for n in (titik, "GEN"))
        if s is None or s < 0 or g is None or g < 0 or abs(h[g]) < 1e-12:
            return 0.0
        return abs(h[s] / h[g])


class BebanPapan(Benda):
    """Papan rakit dilihat dari catu daya."""
    nama = "Papan rakit"
    putaran = 11                             # tiap langkah menghitung ulang rangkaiannya

    def __init__(self, rakitan, rel):
        super().__init__()
        self.rakitan, self.rel = rakitan, rel

    def tarik(self, v):
        r = self.rakitan
        return r.di_rel({**r.sekarang, self.rel: v})[self.rel] if v > 0 else 0.0


# --- Mendengarkan --------------------------------------------------------

LAJU = 22050


def tulis_wav(berkas, rakitan, titik, detik=1.2):
    """Menulis suara dari sebuah titik. False jika tidak ada yang bisa didengar."""
    v = rakitan.tegangan(titik)
    lo, hi = min(v), max(v)
    if hi - lo < 1e-3:
        return False
    waktu, rata = rakitan.hasil.waktu, rakitan._rata_rata(v)
    periode = waktu[-1]
    # Tapis lolos rendah 6 kHz: telinga dan pengeras suara tidak mengikuti pembawa yang cepat.
    isi, y = [], 0.0
    halus = 4 if periode * LAJU > 8 else 16
    a = 1 - math.exp(-2 * math.pi * 6000 / (LAJU * halus))
    for i in range(int(LAJU * detik)):
        for j in range(halus):
            y += a * (rakitan._baca(v, (i + j / halus) / LAJU) - rata - y)
        isi.append(y)
    puncak = max(map(abs, isi[LAJU // 10:]))
    if puncak < 1e-4 * max(hi - lo, 1e-3) or puncak < 1e-3:
        return False
    kuat = 9000 * min(1.0, puncak / 0.5) ** 0.3 / puncak
    with wave.open(str(berkas), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(LAJU)
        tepi = LAJU // 50
        w.writeframes(b"".join(struct.pack("<h", max(-32000, min(32000, round(
            x * kuat * min(1, i / tepi, (len(isi) - i) / tepi))))) for i, x in enumerate(isi)))
    return True
