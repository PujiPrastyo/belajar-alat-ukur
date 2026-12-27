"""Mesin SFG-2110: tombol, layar sembilan angka, sweep, AM, FM, counter, dan keluarannya.

Aturannya mengikuti buku manual seri SFG-2000/2100. Tidak bergantung pada Qt.
Frekuensi disimpan dalam persepuluh hertz, sama dengan ketelitian alatnya.
"""

import cmath
import math
import random

from rangkaian import Rakitan
from sinyal import Gelombang, Sumber

MAKS, MAKS_SEGITIGA = 100_000_000, 10_000_000   # 10 MHz dan 1 MHz
SATUAN = {"MHz": 10_000_000, "kHz": 10_000, "Hz": 10}
BENTUK = ("sinus", "kotak", "segitiga")
LAMA_PESAN, LAMA_DUTY, LAMA_KEDIP = 1.5, 5.0, 6.0     # detik
VOLT_MAKS = 10.0                                      # batas keluaran tanpa beban, ±10 V
TTL_TINGGI = 3.5
TR_KELUAR, TR_TTL, TR_CMOS = 18e-9, 20e-9, 110e-9
FM_BAWAH, FM_ATAS = 3_000_000, 97_000_000             # frekuensi tengah FM: 300 kHz - 9,7 MHz
FM_LEBAR = 50e3                                       # simpangan terbesar, hertz
F_DALAM = 400.0                                       # pemodulasi dari dalam
GERBANG = (0.01, 0.1, 1.0, 10.0)                      # gate time counter, detik
COUNTER_BAWAH, COUNTER_ATAS = 5.0, 150e6
MODUS = {"5": "sweep", ".": "am", "4": "fm"}


def tulis_frekuensi(f):
    """(teks, satuan) untuk layar: 100000 -> ('10.0000', 'kHz')"""
    if f >= SATUAN["MHz"]:
        return f"{f // 10_000_000}.{f % 10_000_000:07d}", "MHz"
    if f >= SATUAN["kHz"]:
        return f"{f // 10_000}.{f % 10_000:04d}", "kHz"
    return f"{f // 10}.{f % 10}", "Hz"


def tulis_counter(f, gerbang):
    """(teks, satuan) hasil counter. Gate time lebih lama memberi lebih banyak angka."""
    if f <= 0:
        return "0", "Hz"
    angka = min((5 if f < 10 else 6) + gerbang, 9)
    satuan, bagi = next((s, b) for s, b in (("MHz", 1e6), ("kHz", 1e3), ("Hz", 1.0))
                        if f >= b or s == "Hz")
    x = f / bagi
    return f"{x:.{max(angka - len(str(int(x))), 0)}f}", satuan


class Sfg:
    def __init__(self):
        self.memori = {}             # "0" sampai "9"
        self.saat_memori = None      # dipanggil setelah memori berubah
        self.nyala = True
        self.kini = 0.0
        # Kenop AMPL, OFFSET, dan TTL/CMOS: letaknya, dan apakah sedang ditarik.
        self.ampl, self.ampl_tarik = 0.2, False
        self.offset, self.offset_tarik = 0.0, False
        self.cmos, self.cmos_tarik = 0.0, False
        # SWEEP SPAN (ditekan: FM Dev, ditarik: AM %) dan SWEEP TIME (ditekan: LIN, ditarik: LOG).
        self.span, self.span_tarik = 0.3, False
        self.waktu, self.waktu_tarik = 0.5, False
        self.am_dalam, self.fm_simpang = 0.0, 0.3    # terakhir diatur, bagian dari maksimumnya
        self.gerbang = 1             # nomor di GERBANG
        self.masuk_counter = None    # () -> frekuensi di COUNTER INPUT, atau None
        self.masuk_mod = None        # (t) -> volt di EXT MOD, panel belakang; None jika kosong
        self._terhitung, self._hitung_lagi = 0.0, 0.0
        self._mulai_sweep = 0.0
        self.redam_offset = False    # apakah -20 dB ikut mengecilkan offset; lihat misi
        self._pesan, self._sampai = "", 0.0
        self.awal()

    def awal(self):
        """Shift + 2. Kenop tidak berubah karena letaknya diatur tangan."""
        self.bentuk, self.f, self.duty = "sinus", 100_000, 50
        self.ttl = self.redam = False
        self.modus, self.ext, self.hitung = "", False, False   # modus: "", sweep, am, atau fm
        self.shift, self.mode, self.ketik = False, "frek", ""   # mode: frek, duty, simpan, ambil
        self.kursor, self._kedip_sampai = 1, 0.0
        self._ubah()

    def _ubah(self):
        self._g = None

    # --- Tombol ----------------------------------------------------------

    def tekan(self, nama):
        if nama == "POWER":
            self.nyala = not self.nyala
            self.shift, self.mode, self.ketik = False, "frek", ""
            if self.nyala:
                self._tampilkan("SFG-2110")
            self._ubah()
            return
        if not self.nyala:
            return
        self._pesan = ""
        if nama == "SHIFT":
            self.shift = not self.shift
            return
        if self.shift:
            self.shift = False
            self._fungsi(nama)
        elif self.mode in ("simpan", "ambil"):
            self._memori(nama)
        elif nama == "WAVE":
            self._ganti_bentuk()
        elif self.hitung:
            return                   # layarnya dipakai counter; SHIFT 1 untuk keluar
        elif nama in ("KIRI", "KANAN"):
            self._geser_kursor(1 if nama == "KIRI" else -1)
        elif nama in SATUAN:
            self._selesai_ketik(nama)
        elif nama == ".":
            if "." not in self.ketik:
                self.ketik += "." if self.ketik else "0."
        elif len(self.ketik.replace(".", "")) < 9:
            self.ketik += nama
        self._sibuk()

    def _fungsi(self, nama):
        """Tombol yang ditekan setelah SHIFT, tulisan biru di atasnya."""
        self._sibuk()
        if nama == "MHz":
            self.ketik = self.ketik[:-1]
            return
        self.ketik = ""
        if nama == "7":
            self._buka_duty()
        elif nama == "8":
            self.redam = not self.redam
        elif nama == "9":
            self.ttl = not self.ttl
        elif nama == "2":
            self.awal()
            self._tampilkan("done")
        elif nama in ("6", "3"):
            self.mode = "simpan" if nama == "6" else "ambil"
        elif nama in MODUS:
            self._ganti_modus(MODUS[nama])
        elif nama == "0":
            self.ext = not self.ext
        elif nama == "1":
            self.hitung = not self.hitung
            self.mode, self._terhitung, self._hitung_lagi = "frek", 0.0, 0.0
        self._ubah()

    def _ganti_modus(self, modus):
        """Sweep dan modulasi tidak bisa bersamaan, jadi yang baru menggantikan yang lama."""
        self.modus = "" if self.modus == modus else modus
        self._mulai_sweep = self.kini
        self._periksa_fm()

    def _periksa_fm(self):
        """FM batal jika frekuensi tengahnya di luar batas."""
        atas = MAKS_SEGITIGA if self.bentuk == "segitiga" else FM_ATAS
        simpang = round(10 * FM_LEBAR * self.fm_simpang) if self.bentuk == "segitiga" else 0
        if self.modus == "fm" and not FM_BAWAH <= self.f <= atas - simpang:
            self.modus = ""
            self._tampilkan("FrEq-Err3")

    @property
    def duty_terkunci(self):
        """Saat sweep atau FM, duty selalu 50%."""
        return self.modus in ("sweep", "fm")

    def _buka_duty(self):
        if self.mode == "duty":
            self.mode = "frek"
        elif self.duty_terkunci:
            return
        elif self.bentuk != "kotak" and not self.ttl:
            self._tampilkan("duty-Err1")
        elif not 20 <= self.f <= MAKS_SEGITIGA:
            self._tampilkan("duty-Err2")
        else:
            self.mode, self.kursor = "duty", 0

    def _memori(self, nama):
        if not nama.isdigit():
            self.mode = "frek"
            return
        if self.mode == "simpan":
            self.memori[nama] = [self.bentuk, self.f, self.duty, self.ttl, self.redam,
                                 self.modus, self.ext]
            if self.saat_memori:
                self.saat_memori()
        elif nama in self.memori:
            # Memori dari versi sebelumnya belum berisi modus dan EXT.
            isi = [*self.memori[nama], "", False][:7]
            (self.bentuk, self.f, self.duty, self.ttl, self.redam, self.modus, self.ext) = isi
            self._mulai_sweep = self.kini
            self._ubah()
        self.mode = "frek"
        self._tampilkan("done")

    def _ganti_bentuk(self):
        self.bentuk = BENTUK[(BENTUK.index(self.bentuk) + 1) % 3]
        self.mode, self.ketik = "frek", ""
        if self.bentuk == "segitiga" and self.f > MAKS_SEGITIGA:
            self.f = MAKS_SEGITIGA
            self._tampilkan("FrEq-Err2")
        self._periksa_fm()
        self._ubah()

    def _selesai_ketik(self, satuan):
        if not self.ketik.strip("."):
            self.ketik = ""
            return
        x, self.ketik = float(self.ketik), ""
        if self.mode == "duty":
            if satuan != "Hz":
                return
            if not 20 <= round(x) <= 80:
                self._tampilkan("duty-Err3")
                return
            self.duty = round(x)
        else:
            self._atur_frekuensi(round(x * SATUAN[satuan]), True)
        self._ubah()

    def _atur_frekuensi(self, f, pesan=False):
        batas = MAKS_SEGITIGA if self.bentuk == "segitiga" else MAKS
        if f > batas and pesan:
            self._tampilkan("FrEq-Err2" if self.bentuk == "segitiga" else "FrEq-Err1")
        self.f = min(max(f, 1), batas)
        self._periksa_fm()
        self._ubah()

    # --- Kenop dan kursor ------------------------------------------------

    def _geser_kursor(self, arah):
        batas = 1 if self.mode == "duty" else len(str(self.f)) - 1
        self.kursor = min(max(self.kursor + arah, 0), max(batas, 1))
        self._kedip_sampai = self.kini + LAMA_KEDIP

    def putar(self, arah):
        """Kenop besar: mengubah angka yang ditunjuk kursor, atau gate time saat counter."""
        if not self.nyala or self.mode in ("simpan", "ambil"):
            return
        if self.hitung:
            self.gerbang = min(max(self.gerbang + arah, 0), len(GERBANG) - 1)
            self._hitung_lagi = self.kini
            return
        self._pesan, self.ketik = "", ""
        if self.mode == "duty":
            self.duty = min(max(self.duty + arah * 10 ** self.kursor, 20), 80)
        else:
            self._atur_frekuensi(self.f + arah * 10 ** self.kursor)
        self._kedip_sampai = self.kini + LAMA_KEDIP
        self._sibuk()
        self._ubah()

    def atur(self, kenop, nilai):
        """Kenop kecil: 0 sampai 1, atau -1 sampai 1 untuk 'offset'."""
        setattr(self, kenop, min(max(nilai, -1.0 if kenop == "offset" else 0.0), 1.0))
        if kenop == "span":
            self._pakai_span()
        self._ubah()

    def _pakai_span(self):
        """SWEEP SPAN mengatur kedalaman AM saat ditarik, dan simpangan FM saat ditekan."""
        if self.span_tarik:
            self.am_dalam = self.span
        else:
            self.fm_simpang = self.span

    def tarik(self, kenop):
        """Menarik kenop kecil keluar, atau mendorongnya masuk lagi."""
        setattr(self, f"{kenop}_tarik", not getattr(self, f"{kenop}_tarik"))
        if kenop == "span":
            self._pakai_span()
        self._ubah()

    # --- Waktu dan layar -------------------------------------------------

    def _sibuk(self):
        self._terakhir = self.kini

    def _tampilkan(self, pesan):
        self._pesan, self._sampai = pesan, self.kini + LAMA_PESAN

    def detak(self, kini):
        """Menghapus pesan yang sudah lewat, dan keluar dari duty setelah 5 detik diam."""
        self.kini = kini
        if self._pesan and kini >= self._sampai:
            self._pesan = ""
        if self.hitung and kini >= self._hitung_lagi:
            f = self.masuk_counter() if self.masuk_counter else None
            f = f if f and COUNTER_BAWAH <= f <= COUNTER_ATAS else 0.0
            if f:                    # angka terakhir selalu bisa meleset satu
                teks, satuan = tulis_counter(f, self.gerbang)
                desimal = len(teks.partition(".")[2])
                f += random.choice((-1, 0, 0, 1)) * 10 ** -desimal * SATUAN[satuan] / 10
            self._terhitung, self._hitung_lagi = f, kini + GERBANG[self.gerbang]
        if self.mode == "duty" and not self.ketik and kini - self._terakhir >= LAMA_DUTY:
            self.mode, self.kursor = "frek", 1

    def layar(self):
        """(teks tujuh segmen, nomor angka yang berkedip atau None, lampu yang menyala)"""
        if not self.nyala:
            return "", None, frozenset()
        lampu = {self.bentuk}
        lampu |= {n for n, y in (("TTL", self.ttl), ("-20dB", self.redam), ("SHIFT", self.shift),
                                 ("DUTY", self.mode == "duty"), ("SWEEP", self.modus == "sweep"),
                                 ("AM", self.modus == "am"), ("FM", self.modus == "fm"),
                                 ("EXT", self.ext or self.hitung), ("COUNT", self.hitung)) if y}
        if self._pesan:
            return self._pesan, None, frozenset(lampu)
        if self.mode in ("simpan", "ambil"):
            return ("StorE   0" if self.mode == "simpan" else "rEcALL  0"), None, frozenset(lampu)
        if self.hitung:
            teks, satuan = tulis_counter(self._terhitung, self.gerbang)
            lampu |= {"MHz": {"M", "Hz"}, "kHz": {"k", "Hz"}, "Hz": {"Hz"}}[satuan]
            if self._terhitung and (self._hitung_lagi - self.kini) * 4 % 1 < 0.5:
                lampu.add("GATE")
            return teks, None, frozenset(lampu)
        if self.ketik:
            return self.ketik, None, frozenset(lampu)
        if self.mode == "duty":
            teks = str(self.duty)
            lampu.add("%")
        else:
            teks, satuan = tulis_frekuensi(self.f)
            lampu |= {"MHz": {"M", "Hz"}, "kHz": {"k", "Hz"}, "Hz": {"Hz"}}[satuan]
        kedip = self.kursor if self.kini < self._kedip_sampai and self.kini * 2 % 1 < 0.5 else None
        return teks, kedip, frozenset(lampu)

    # --- Keluaran --------------------------------------------------------

    @property
    def frek(self):
        return self.f / 10

    @property
    def vpp(self):
        """Vpp di OUTPUT tanpa beban, sebelum terpotong."""
        return (20 * (0.02 + 0.98 * self.ampl) * (0.1 if self.redam else 1)
                * (0.1 if self.ampl_tarik else 1))

    @property
    def offset_volt(self):
        """Offset di OUTPUT tanpa beban."""
        x = VOLT_MAKS * self.offset if self.offset_tarik else 0.0
        if self.redam_offset:
            x *= (0.1 if self.redam else 1) * (0.1 if self.ampl_tarik else 1)
        return x

    @property
    def cmos_volt(self):
        return 4 + 11 * self.cmos if self.cmos_tarik else TTL_TINGGI

    @property
    def ttl_hidup(self):
        """Keluaran TTL/CMOS selalu hidup saat gelombang kotak dipilih."""
        return self.nyala and (self.ttl or self.bentuk == "kotak")

    @property
    def terpotong(self):
        return self.nyala and abs(self.offset_volt) + self.vpp / 2 > VOLT_MAKS * 1.005

    @property
    def duty_dipakai(self):
        """Di luar 2 Hz sampai 1 MHz, saat sweep, dan saat FM, duty selalu 50%."""
        return self.duty / 100 if (20 <= self.f <= MAKS_SEGITIGA
                                   and not self.duty_terkunci) else 0.5

    # --- Sweep, AM, dan FM -----------------------------------------------

    @property
    def rasio(self):
        """Frekuensi akhir sweep dibagi frekuensi awalnya, 1 sampai 100."""
        return 100.0 ** self.span

    @property
    def lama_sweep(self):
        """Lama satu sapuan: SLOW 30 detik, FAST 1 detik."""
        return 30.0 ** (1 - self.waktu)

    @property
    def f_akhir(self):
        """Frekuensi akhir sweep dalam hertz, dibatasi kemampuan alatnya."""
        batas = MAKS_SEGITIGA if self.bentuk == "segitiga" else MAKS
        return min(self.frek * self.rasio, batas / 10)

    @property
    def f_pemodulasi(self):
        return 1000.0 if self.ext else F_DALAM

    def _pemodulasi(self, t):
        """Sinyal pemodulasi, -1 sampai 1."""
        if not self.ext:
            return math.sin(2 * math.pi * F_DALAM * t)
        return max(-1.0, min(1.0, self.masuk_mod(t) / 5)) if self.masuk_mod else 0.0

    def di(self, t):
        """(fase dalam putaran, frekuensi, pengali amplitudo) pada waktu t."""
        f0 = self.frek
        if self.modus == "sweep":
            lama = self.lama_sweep
            u, r = ((t - self._mulai_sweep) % lama) / lama, self.rasio
            batas = (MAKS_SEGITIGA if self.bentuk == "segitiga" else MAKS) / 10
            log = self.waktu_tarik and r > 1.0001
            # Bagian sapuan saat frekuensinya mencapai batas alat, lalu tetap di sana.
            uc = 1.0
            if f0 * r > batas:
                uc = math.log(batas / f0) / math.log(r) if log else (batas / f0 - 1) / (r - 1)
            v = min(u, uc)
            if log:
                f = f0 * r ** v
                fase = f0 * lama * (r ** v - 1) / math.log(r)
            else:
                f = f0 * (1 + (r - 1) * v)
                fase = f0 * lama * (v + (r - 1) * v * v / 2)
            return fase + batas * lama * max(u - uc, 0.0), min(f, batas), 1.0
        if self.modus == "am":
            # Puncaknya tetap setinggi setelan AMPL pada kedalaman 100%.
            return f0 * t, f0, (1 + self.am_dalam * self._pemodulasi(t)) / 2
        if self.modus == "fm":
            simpang = FM_LEBAR * self.fm_simpang
            if self.ext:
                if self.masuk_mod is None:
                    return f0 * t, f0, 1.0
                w = 2 * math.pi * 1000.0         # pemodulasi luar untuk FM selalu 1 kHz
            else:
                w = 2 * math.pi * F_DALAM
            return (f0 * t + simpang / w * (1 - math.cos(w * t)), f0 + simpang * math.sin(w * t),
                    1.0)
        return f0 * t, f0, 1.0

    def gelombang(self):
        """Gelombang di OUTPUT dan di TTL/CMOS, tanpa beban."""
        if self._g is None:
            d = self.duty_dipakai
            utama = Gelombang(self.bentuk, self.frek, self.vpp, self.offset_volt, 0.0, d)
            v = self.cmos_volt
            self._g = utama, Gelombang("kotak", self.frek, v, v / 2, 0.0, d)
        return self._g


# --- Kotak uji -----------------------------------------------------------

def _harmonisa(bentuk):
    """(nomor, besar) komponen sinus sebuah bentuk gelombang."""
    if bentuk == "sinus":
        return ((1, 1.0),)
    ganjil = range(1, 26, 2)
    if bentuk == "kotak":
        return tuple((n, 4 / math.pi / n) for n in ganjil)
    return tuple((n, 8 / math.pi ** 2 / n ** 2 * (1 if n % 4 == 1 else -1)) for n in ganjil)


_HARMONISA = {b: _harmonisa(b) for b in BENTUK}


class KotakRangkaian:
    """Kotak berisi R dan C, dihitung dengan mesin rangkaian."""

    def __init__(self, papan, titik="B2", respon=None):
        """respon: (frekuensi) -> penguatan kompleks, dipakai saat sweep dan modulasi."""
        self.papan, self.titik, self.respon = papan, titik, respon
        self._untuk = self._r = None

    def volt_modus(self, g, fase, f, susut, batas):
        """Keluaran saat frekuensi atau amplitudonya berubah perlahan."""
        x = 2 * math.pi * (fase % 1.0)
        v = sum(besar * (self.respon(n * f) * cmath.exp(1j * n * x)).imag
                for n, besar in _HARMONISA[g.bentuk])
        return max(-batas, min(batas, g.offset)) * abs(self.respon(0.0)) + g.vpp / 2 * susut * v

    def _hitung(self, g):
        kunci = (g.bentuk, g.frek, g.vpp, g.offset, g.duty)
        if self._untuk != kunci:
            self.papan.g = g
            self._r, self._untuk = Rakitan(self.papan), kunci
        return self._r

    def volt(self, g, t, batas):
        r = self._hitung(g)
        return r.volt(r.titik.index(self.titik), t)

    def rata(self, g, batas):
        r = self._hitung(g)
        return r.rata(r.titik.index(self.titik))


class KotakPenguat:
    """Penguat yang puncaknya terpotong di ±batas volt."""

    def __init__(self, kali, puncak=12.0):
        self.kali, self.puncak = kali, puncak

    def volt(self, g, t, batas):
        v = max(-batas, min(batas, g.nilai(t, 1e-7)))
        return max(-self.puncak, min(self.puncak, v * self.kali))

    def volt_modus(self, g, fase, f, susut, batas):
        v = max(-batas, min(batas, _di_fase(g, fase, f, susut, 1e-7)))
        return max(-self.puncak, min(self.puncak, v * self.kali))

    def rata(self, g, batas):
        return sum(self.volt(g, i / 200 / g.frek, batas) for i in range(200)) / 200


def _di_fase(g, fase, f, susut, tr):
    """Nilai gelombang g pada sebuah fase, dengan frekuensi sesaat f."""
    v = Gelombang(g.bentuk, f, g.vpp, 0.0, 0.0, g.duty).nilai((fase % 1.0) / f, tr)
    return g.offset + susut * v


class SinyalLuar:
    """Sinyal dari alat lain, untuk COUNTER INPUT atau EXT MOD di panel belakang."""

    def __init__(self, frek=1000.0, rahasia=False, tujuan=None):
        self.frek, self.rahasia, self.tujuan = frek, rahasia, tujuan  # None, "counter", "mod"

    def volt(self, t):
        return 5 * math.sin(2 * math.pi * self.frek * t)


class Meja(Sumber):
    """Kedua keluaran SFG-2110, dan keluaran kotak uji jika ada."""
    nama = "SFG-2110"
    titik = ("OUTPUT", "TTL/CMOS", "Kotak uji")
    derau = (0.0008, 0.0008, 0.0008)
    hambatan = (0.0, 0.0, 0.0)

    def __init__(self, sfg):
        self.sfg = sfg
        self.beban = False         # beban 50 ohm di ujung kabel OUTPUT
        self.kotak = None
        self.luar = None           # SinyalLuar, atau None
        sfg.masuk_counter = self._ke_counter

    def _ke_counter(self):
        return self.luar.frek if self.luar and self.luar.tujuan == "counter" else None

    def sambung_luar(self, tujuan):
        """Memindahkan kabel sinyal luar: None, "counter", atau "mod"."""
        self.luar.tujuan = tujuan
        self._pasang_mod()

    def ganti_luar(self, luar):
        self.luar = luar
        self._pasang_mod()

    def _pasang_mod(self):
        terpasang = self.luar is not None and self.luar.tujuan == "mod"
        self.sfg.masuk_mod = self.luar.volt if terpasang else None

    @property
    def bagian(self):
        """Tegangan yang tersisa: beban 50 ohm dan hambatan keluaran 50 ohm membaginya dua."""
        return 0.5 if self.beban else 1.0

    def volt(self, k, t, tr=0.0):
        s = self.sfg
        if not s.nyala:
            return 0.0
        utama, ttl = s.gelombang()
        if s.modus and not (k == 1 and s.modus == "am"):
            return self._volt_modus(k, t, tr)
        if k == 1:
            return ttl.nilai(t, math.hypot(tr, TR_CMOS if s.cmos_tarik else TR_TTL)) * (
                1.0 if s.ttl_hidup else 0.0)
        if k == 2:
            return self.kotak.volt(utama, t, VOLT_MAKS) if self.kotak else 0.0
        v = utama.nilai(t, math.hypot(tr, TR_KELUAR))
        return max(-VOLT_MAKS, min(VOLT_MAKS, v)) * self.bagian

    def _volt_modus(self, k, t, tr):
        """Tegangan saat sweep, AM, atau FM."""
        s = self.sfg
        utama, ttl = s.gelombang()
        fase, f, susut = s.di(t)
        if k == 1:
            return _di_fase(ttl, fase, f, 1.0, math.hypot(
                tr, TR_CMOS if s.cmos_tarik else TR_TTL)) if s.ttl_hidup else 0.0
        if k == 2:
            return self.kotak.volt_modus(utama, fase, f, susut, VOLT_MAKS) if self.kotak else 0.0
        v = _di_fase(utama, fase, f, susut, math.hypot(tr, TR_KELUAR))
        return max(-VOLT_MAKS, min(VOLT_MAKS, v)) * self.bagian

    def rata(self, k):
        s = self.sfg
        if not s.nyala or (k == 1 and not s.ttl_hidup):
            return 0.0
        utama, ttl = s.gelombang()
        if k == 1:
            return ttl.rata()
        if k == 2:
            return self.kotak.rata(utama, VOLT_MAKS) if self.kotak else 0.0
        if s.terpotong:
            return sum(self.volt(0, i / 400 / s.frek) for i in range(400)) / 400
        return utama.rata() * self.bagian

    def frekuensi(self, k):
        s = self.sfg
        hidup = s.nyala and {0: True, 1: s.ttl_hidup, 2: self.kotak is not None}[k]
        return s.di(s.kini)[1] if hidup and s.modus == "sweep" else s.frek if hidup else None

    def pita(self, k):
        s = self.sfg
        if s.modus == "sweep":
            f = s.di(s.kini)[1]
            return f, f
        # AM: pencarian trigger harus mencakup satu gelombang pembungkusnya.
        return (min(s.f_pemodulasi, s.frek), s.frek) if s.modus == "am" else (s.frek, s.frek)
