"""Cara kerja osiloskop GDS-1022, tanpa tampilan.

Posisi di layar memakai satuan kotak (div): mendatar -5 sampai 5, tegak -4
sampai 4. Tegangan disimpan seperti yang ditulis alat, yaitu sudah dikalikan
faktor probe di menu, benar atau salah.
"""

import math
import random

import satuan
import ukuran
from sinyal import DUA_PI, Gelombang, Mengambang, SinyalTv

VOLT_DIV = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
WAKTU_DIV = tuple(round(a * 10.0 ** e, 12) for e in range(-9, 1) for a in (1, 2.5, 5)
                  ) + (10.0,)
WAKTU_DIV = tuple(x for x in WAKTU_DIV if x <= 10)
ROLL_MULAI = WAKTU_DIV.index(0.25)
KOLOM = 250        # titik data mendatar: 25 per kotak, seperti alat aslinya
TR_ALAT = 14e-9    # waktu naik alat 25 MHz
TR_PROBE = {1: 58e-9, 10: 5.8e-9}  # probe 6 MHz di x1, 60 MHz di x10
TAU_PROBE = 150e-6
BEBAN = {1: (1e6, 200e-12), 10: (10e6, 30e-12)}  # hambatan dan kapasitas masukan probe
RATA_RATA = (2, 4, 8, 16, 32, 64, 128, 256)
MODE_AUTO, MODE_NORMAL, MODE_LEVEL = "Auto", "Normal", "Auto Level"
_KOSONG = Mengambang()
LAMA_MULAI = 3.0   # detik sampai layar aktif; alat aslinya sekitar 10
BELUM_NYALA = "Osiloskopnya belum menyala. Tekan POWER di kiri bawah, lalu tunggu layarnya."


class Kanal:
    def __init__(self, nyala):
        self.sambung = None      # (Sumber, nomor titik), atau None jika probe lepas
        self.redam = 10          # sakelar di probe: 1 atau 10
        self.komp = 0.0          # sekrup kompensasi, 0 = tepat
        self.awal(nyala)

    def awal(self, nyala):
        self.nyala = nyala
        self.i_volt = 9
        self.posisi = 0.0
        self.kopling = "DC"      # "DC", "AC", atau "GND"
        self.balik = False
        self.probe = 1           # faktor di menu: 1, 10, atau 100

    @property
    def volt_div(self):
        return VOLT_DIV[self.i_volt] * self.probe

    @property
    def sumber(self):
        return self.sambung or (_KOSONG, 0)

    @property
    def kali(self):
        """Tegangan di layar dibagi tegangan sebenarnya. 1.0 jika probe diatur benar."""
        return self.probe / self.redam * (-1 if self.balik else 1)

    def tegangan(self, t):
        """Tegangan yang ditulis alat pada waktu t, tanpa derau."""
        if self.kopling == "GND":
            return 0.0
        s, titik = self.sumber
        sisa, tau = self._beban(s, titik)
        if tau:
            v = s.lambat(titik, t, tau) * sisa
        else:
            v = s.volt(titik, t, math.hypot(TR_ALAT, TR_PROBE[self.redam]))
        if self.redam == 10 and self.komp:
            v += 0.35 * self.komp * (v - s.lambat(titik, t, TAU_PROBE))
        if self.kopling == "AC":
            v -= s.rata(titik) * sisa
        return v * self.kali

    def _beban(self, s, titik):
        """(bagian tegangan yang tersisa, tetapan waktu) akibat probe membebani sumber."""
        rs = s.hambatan[titik]
        if not rs:
            return 1.0, 0.0
        r, c = BEBAN[self.redam]
        return r / (r + rs), rs * r / (r + rs) * c

    def rata(self):
        s, titik = self.sumber
        return 0.0 if self.kopling != "DC" else (
            s.rata(titik) * self._beban(s, titik)[0] * self.kali)

    def ujung(self):
        """(terkecil, terbesar) dalam beberapa periode, untuk Autoset dan level."""
        s, titik = self.sumber
        awal, panjang = 0.0123, 2.2 / s.pita(titik)[0]
        if s.jendela(titik, -1, 0) is None:
            return 0.0, 0.0
        v = [self.tegangan(awal + panjang * i / 400) for i in range(400)]
        return min(v), max(v)

    def derau(self):
        s, titik = self.sumber
        sendiri = 0.0 if self.kopling == "GND" else s.derau[titik] * abs(self.kali)
        return math.hypot(sendiri, 0.012 * self.volt_div)


class Rekam:
    """Satu kanal yang tertangkap: nilai tiap kolom, dan batas bawah-atasnya."""

    def __init__(self, v, lo, hi):
        self.v, self.lo, self.hi = v, lo, hi


class Osilo:
    def __init__(self):
        self.kanal = [Kanal(True), Kanal(False)]
        self.uji = None           # sinyal.Kompensasi, untuk menu ProbeComp
        self.ext = None           # Sumber yang keluaran SYNC-nya masuk ke EXT TRIG
        self.memori = {}          # setelan tersimpan: "S1" sampai "S15"
        self.saat_memori = None   # dipanggil setelah memori berubah, untuk disimpan
        self.tulis_kartu = None   # (jenis) -> pesan; menulis berkas ke "kartu SD"
        self.tinta_hemat, self.salin_semua = False, False
        self.sembunyi = False     # True saat kuis: hasil ukur otomatis ditutup
        self.pesan = ""
        self.bantuan = False
        self.tombol_terakhir = ""
        self.acuan = {"A": None, "B": None}  # gelombang acuan
        self.awal()

    def awal(self):
        """Default Setup."""
        self.nyalakan()
        for i, k in enumerate(self.kanal):
            k.awal(i == 0)
        self.i_waktu = WAKTU_DIV.index(2.5e-6)
        self.geser = 0.0          # waktu di tengah layar terhadap titik trigger, detik
        self.mode = "Main"        # "Main", "Window", "Zoom", "Roll", atau "XY"
        self.i_jendela = WAKTU_DIV.index(1e-6)
        self.geser_jendela = 0.0
        self.tipe = "Edge"        # "Edge", "Pulse", atau "Video"
        self.picu = "CH1"
        self.mode_picu = MODE_AUTO
        self.naik = True
        self.kopling_picu = "DC"
        self.tolak = "Off"
        self.tolak_derau = False
        self.level = 0.0
        self.syarat, self.lebar = "<", 100e-6
        self.level_ext = 0.0
        self.standar, self.sinkron_naik = "NTSC", False
        self.medan, self.baris_tv = 0, 1  # medan 0 = trigger di nomor baris tertentu
        self.jalan, self.tunggal = True, False
        self.akuisisi, self.i_rata, self.peak = "Normal", 3, False
        self.vektor, self.kumpul, self.kontras, self.kisi = True, False, 8, 0
        self.jejak = []           # rekaman lama untuk Accumulate
        self.kursor, self.sumbu, self.kursor_sumber = False, "X", 0
        self.x, self.y, self.kursor_pilih = [-2.0, 2.0], [2.0, -2.0], 0
        self.slot = [(0, "Vpp"), (1, "Vavg"), (0, "Freq"), (0, "Duty"), (0, "Risetime")]
        self.slot_pilih = None
        self.math, self.op, self.math_sumber = False, "+", 0
        self.i_fft, self.math_posisi, self.i_unit, self.i_db = 0, 0.0, 9, 1
        self.math_pilih = "posisi"
        self.uji_pilih = "frek"
        self.simpan_ke, self.simpan_dari, self.slot_memori = "A", 0, 1
        self.acuan_nyala = {"A": False, "B": False}
        self.menu = ""
        self.halaman = ""         # submenu yang sedang terbuka
        self.rekam = [None, None]
        self.spektrum = None
        self.saat = 0.0           # waktu titik trigger dari rekaman terakhir
        self.status = "Auto"
        self.terpicu = False
        self._lalu, self._berikut, self._hitung = -1.0, 0.0, 0

    # --- Tombol POWER ----------------------------------------------------

    @property
    def siap(self):
        """Menyala dan layarnya sudah aktif."""
        return self.hidup and not self.memuat

    def nyalakan(self):
        """Langsung menyala tanpa menunggu, untuk memulai soal atau halaman baru."""
        self.hidup, self.memuat, self._siap_pada = True, False, None

    def daya(self):
        """Tombol POWER ditekan. Setelannya tetap tersimpan, seperti di alat asli."""
        self.hidup = not self.hidup
        self.memuat, self._siap_pada = self.hidup, None
        self.pesan, self.bantuan = "", False
        self._buka("")
        self.rekam, self.jejak, self.spektrum = [None, None], [], None
        self.jalan, self.tunggal, self.terpicu, self.status = True, False, False, "Auto"
        self._lalu, self._berikut, self._hitung = -1.0, 0.0, 0

    def _muat(self, kini):
        """Menunggu layarnya aktif. True jika baru saja siap."""
        if not self.hidup:
            return False
        if self._siap_pada is None:
            self._siap_pada = kini + LAMA_MULAI
        if kini < self._siap_pada:
            return False
        self.memuat = False
        return True

    # --- Waktu -----------------------------------------------------------

    @property
    def waktu_div(self):
        """Time/div yang sedang dipakai menggambar."""
        return WAKTU_DIV[self.i_jendela if self.mode == "Zoom" else self.i_waktu]

    @property
    def tengah(self):
        """Waktu di tengah layar terhadap titik trigger."""
        return self.geser + (self.geser_jendela if self.mode == "Zoom" else 0.0)

    @property
    def roll(self):
        return self.mode == "Roll" or (self.mode in ("Main", "Window")
                                       and self.i_waktu >= ROLL_MULAI)

    @property
    def dt(self):
        return 10 * self.waktu_div / KOLOM

    # --- Trigger ---------------------------------------------------------

    def _fungsi_picu(self):
        """(fungsi waktu dikurangi level, Sumber, titiknya), atau None."""
        if self.picu == "Line":
            return lambda t: math.sin(DUA_PI * 50 * t), _KOSONG, 0
        if self.picu == "Ext":
            f = self.ext and self.ext.frekuensi(0)
            if not f:
                return None
            sync = Gelombang("kotak", f, 5, 2.5)
            return lambda t: sync.nilai(t, 2e-8) - self.level_ext, self.ext, 0
        k = self.kanal[self.picu == "CH2"]
        s, titik = k.sumber
        rata = k.rata()
        pusat = 0.0 if self.kopling_picu == "DC" else rata
        f = s.frekuensi(titik) or s.pita(titik)[1]
        kali = {"LF": min(1.0, f / 5e4), "HF": min(1.0, 5e4 / f)}.get(self.tolak, 1.0)
        level = self.level
        return (lambda t: (k.tegangan(t) - rata) * kali + rata - pusat - level), s, titik

    def _cari_picu(self, kini):
        """Waktu trigger pertama sejak saat ini, atau None."""
        if self.tipe == "Video":
            return self._cari_baris(kini)
        hasil = self._fungsi_picu()
        if hasil is None:
            return None
        f, s, titik = hasil
        jendela = s.jendela(titik, self._lalu, kini)
        if jendela is None:
            return None
        t, panjang = jendela
        if self.tipe == "Pulse":
            panjang *= 2
        langkah = max(min(panjang / 240, 1 / (24 * s.pita(titik)[1])), panjang / 5000)
        lama, naik_di = f(t), None
        for _ in range(int(panjang / langkah) + 1):
            baru = f(t + langkah)
            if (lama < 0) != (baru < 0):
                naik = baru >= 0
                tepat = self._persempit(f, t, t + langkah, naik)
                if self.tipe == "Edge":
                    if naik == self.naik:
                        return tepat
                elif naik:
                    naik_di = tepat
                elif naik_di is not None and self._cocok_lebar(tepat - naik_di):
                    return tepat
            lama = baru
            t += langkah
        return None

    def _cari_baris(self, kini):
        """Trigger Video: awal sebuah baris, jika sumbernya sinyal TV yang cocok."""
        s, _ = self.kanal[self.picu == "CH2"].sumber
        if not isinstance(s, SinyalTv) or s.standar != self.standar or self.sinkron_naik:
            return None
        return s.awal_baris(kini, self.medan, 1 if self.medan else self.baris_tv)

    @staticmethod
    def _persempit(f, a, b, naik):
        for _ in range(26):
            c = (a + b) / 2
            if (f(c) >= 0) == naik:
                b = c
            else:
                a = c
        return b

    def _cocok_lebar(self, lebar):
        sama = abs(lebar - self.lebar) <= 0.05 * self.lebar
        return {"<": lebar < self.lebar, ">": lebar > self.lebar, "=": sama,
                "≠": not sama}[self.syarat]

    def tengahkan_level(self):
        """Level ke tengah sinyal, seperti tombol FORCE dan mode Auto Level."""
        if self.picu in ("CH1", "CH2"):
            k = self.kanal[self.picu == "CH2"]
            lo, hi = k.ujung()
            self.level = (lo + hi) / 2 - (0.0 if self.kopling_picu == "DC" else k.rata())

    # --- Menangkap -------------------------------------------------------

    def maju(self, kini):
        """Dipanggil berkala dengan waktu sekarang. True jika layarnya berubah."""
        if not self.siap:
            return self._muat(kini)
        if not self.jalan or kini < self._berikut:
            return False
        if self.roll or self.mode == "XY":
            self.saat = kini - 5 * self.waktu_div if self.roll else kini
            self.terpicu, self.status = False, "Auto"
            self._tangkap()
            self._lalu = kini
            return True
        if self.mode_picu == MODE_LEVEL and not self.tunggal:
            self.tengahkan_level()
        tepat = self._cari_picu(kini)
        self._lalu = kini
        self.terpicu = tepat is not None
        if tepat is None:
            if self.tunggal or self.mode_picu == MODE_NORMAL:
                self.status = "Trig?"
                return True
            self.status, self.saat = "Auto", kini
        else:
            self.status, self.saat = "Trig'd", tepat
        self._tangkap()
        self._berikut = kini + min(10 * self.waktu_div, 1.0)
        if self.tunggal and tepat is not None:
            self.jalan, self.tunggal, self.status = False, False, "Stop"
        return True

    def _tangkap(self, segar=False):
        """Merekam kedua kanal di sekitar self.saat."""
        awal = self.saat + (0.0 if self.roll else self.tengah) - 5 * self.waktu_div
        lama = self.rekam
        self.rekam = [self._rekam_kanal(k, awal) if k.nyala or self.mode == "XY" else None
                      for k in self.kanal]
        if self.akuisisi == "Average" and self.terpicu and not segar:
            self._ratakan(lama)
        else:
            self._hitung = 0
        if self.kumpul:
            self.jejak = (self.jejak + [self.rekam])[-40:]
        if self.math and self.op == "FFT":
            k = self.kanal[self.math_sumber]
            jarak = 10 * self.waktu_div / 1024
            v = [k.tegangan(awal + i * jarak) + random.gauss(0, k.derau()) for i in range(1024)]
            self.spektrum = ukuran.spektrum(v, ukuran.JENDELA[self.i_fft])

    def _rekam_kanal(self, k, awal):
        s, titik = k.sumber
        # Satu tangkapan per titik gambar. Jika sinyalnya terlalu cepat untuk laju ini,
        # muncul gelombang palsu (aliasing), sama seperti di alat asli.
        dt, derau, langkah = self.dt, k.derau(), k.volt_div / 25
        v, lo, hi = [], [], []
        for i in range(KOLOM):
            t = awal + i * dt
            if self.peak and dt >= 5e-9 and k.kopling != "GND":
                pusat = s.rata(titik) if k.kopling == "AC" else 0.0
                a, b = (((x - pusat) * k.kali) for x in s.rentang(titik, t, t + dt))
                x = k.tegangan(t)
                a, b = min(a, b, x), max(a, b, x)
            else:
                x = a = b = k.tegangan(t)
            g = random.gauss(0, derau)
            # Pengubah 8 bit: tegangan dibulatkan ke 1/25 kotak.
            v.append(round((x + g) / langkah) * langkah)
            lo.append(round((a + g) / langkah) * langkah)
            hi.append(round((b + g) / langkah) * langkah)
        return Rekam(v, lo, hi)

    def _ratakan(self, lama):
        self._hitung += 1
        n = min(self._hitung, RATA_RATA[self.i_rata])
        for baru, dulu in zip(self.rekam, lama):
            if baru and dulu and n > 1:
                for nama in ("v", "lo", "hi"):
                    a, b = getattr(baru, nama), getattr(dulu, nama)
                    setattr(baru, nama, [y + (x - y) / n for x, y in zip(a, b)])

    def _ubah(self):
        """Setelah pengaturan berubah: ulang rata-rata, dan gambar ulang jika Stop."""
        self._hitung, self._berikut, self.jejak = 0, 0.0, []
        if not self.jalan and any(self.rekam):
            self._tangkap(segar=True)

    # --- Hasil -----------------------------------------------------------

    def ukur(self, nomor):
        """Semua hasil ukur sebuah kanal dari layar, atau None jika kanalnya mati."""
        r = self.rekam[nomor]
        if r is None or not self.siap:
            return None
        return ukuran.semua(r.v, self.dt, min(r.lo), max(r.hi))

    def teks_ukur(self, nomor, nama):
        if self.sembunyi:
            return "****"
        hasil = self.ukur(nomor)
        if hasil is None:
            return "chan off"
        x = hasil[nama]
        if x is None:
            return "?"
        satu = ukuran.SATUAN[nama]
        return f"{x:.2f}%" if satu == "%" else satuan.layar(x, satu, 4 if satu == "Hz" else 3)

    def teks_frekuensi(self):
        """Penghitung frekuensi enam angka di bawah layar."""
        if self.sembunyi:
            return "****"
        if self.picu not in ("CH1", "CH2") or not self.terpicu:
            return "<20Hz"
        s, titik = self.kanal[self.picu == "CH2"].sumber
        f = s.frekuensi(titik)
        return "<20Hz" if not f or f < 20 else satuan.layar(f, "Hz", 6)

    def gelombang_math(self):
        """Hasil CH1 + CH2 atau CH1 - CH2, atau None."""
        a, b = self.rekam
        if not self.math or self.op == "FFT" or not (a and b):
            return None
        tanda = 1 if self.op == "+" else -1
        return [x + tanda * y for x, y in zip(a.v, b.v)]

    @property
    def math_div(self):
        return VOLT_DIV[self.i_unit]

    @property
    def fft_div(self):
        """Hertz per kotak pada tampilan FFT."""
        return 2.5 / self.waktu_div

    def waktu_kursor(self):
        """(X1, X2) terhadap titik trigger. Pada FFT: frekuensi."""
        if self.math and self.op == "FFT" and self.kursor_sumber == 2:
            return tuple((x + 5) * self.fft_div for x in self.x)
        return tuple(self.tengah + x * self.waktu_div for x in self.x)

    def volt_kursor(self):
        if self.kursor_sumber == 2:
            return tuple((y - self.math_posisi) * self.math_div for y in self.y)
        k = self.kanal[self.kursor_sumber]
        return tuple((y - k.posisi) * k.volt_div for y in self.y)

    @property
    def level_div(self):
        """Letak level trigger di layar, atau None jika sumbernya bukan kanal."""
        if self.picu not in ("CH1", "CH2"):
            return None
        k = self.kanal[self.picu == "CH2"]
        pusat = 0.0 if self.kopling_picu == "DC" else k.rata()
        return (self.level + pusat) / k.volt_div + k.posisi

    # --- Kenop -----------------------------------------------------------

    def putar(self, nama, arah):
        """Memutar kenop satu langkah. arah: 1 = searah jarum jam."""
        if not self.siap:
            return
        self.pesan = ""
        if nama in ("volt1", "volt2"):
            k = self.kanal[nama == "volt2"]
            k.i_volt = _batas(k.i_volt - arah, len(VOLT_DIV))
        elif nama in ("pos1", "pos2"):
            k = self.kanal[nama == "pos2"]
            k.posisi = round(min(max(k.posisi + 0.2 * arah, -8), 8), 2)
        elif nama == "waktu":
            self._putar_waktu(arah)
        elif nama == "posh":
            if self.mode in ("Window", "Zoom"):
                self.geser_jendela -= 0.2 * arah * self.waktu_div
                tepi = 5 * WAKTU_DIV[self.i_waktu]
                self.geser_jendela = min(max(self.geser_jendela, -tepi), tepi)
            else:
                self.geser -= 0.2 * arah * self.waktu_div
                if abs(self.geser) < 0.01 * self.waktu_div:
                    self.geser = 0.0
        elif nama == "level":
            if self.picu in ("CH1", "CH2"):
                k = self.kanal[self.picu == "CH2"]
                self.level += 0.1 * arah * k.volt_div
                if abs(self.level) < 0.01 * k.volt_div:
                    self.level = 0.0
            elif self.picu == "Ext":
                self.level_ext = round(min(max(self.level_ext + 0.1 * arah, -15), 15), 2)
                self.pesan = f"Level EXT {satuan.layar(self.level_ext, 'V')}"
        elif nama == "var":
            self._putar_var(arah)
        self._ubah()

    def _putar_waktu(self, arah):
        if self.mode in ("Window", "Zoom"):
            batas = min(self.i_waktu, WAKTU_DIV.index(1e-3) + 1)
            self.i_jendela = _batas(self.i_jendela - arah, max(batas, 1))
            return
        self.i_waktu = _batas(self.i_waktu - arah, len(WAKTU_DIV))
        if self.mode == "Roll" and self.i_waktu < ROLL_MULAI:
            self.mode = "Main"

    def _putar_var(self, arah):
        if self.menu == "Cursor" and self.kursor:
            nilai, langkah, tepi = ((self.x, 0.04, 5) if self.sumbu == "X"
                                    else (self.y, 0.04, 4))
            for i in (0, 1) if self.kursor_pilih == 2 else (self.kursor_pilih,):
                nilai[i] = round(min(max(nilai[i] + arah * langkah, -tepi), tepi), 3)
        elif self.menu == "Measure" and self.slot_pilih is not None:
            self._ganti_ukuran(arah)
        elif self.menu == "Math":
            if self.math_pilih == "posisi":
                self.math_posisi = round(min(max(self.math_posisi + 0.2 * arah, -12), 12), 2)
            elif self.op != "FFT":
                self.i_unit = _batas(self.i_unit + arah, len(VOLT_DIV))
        elif self.menu == "Display":
            self.kontras = min(max(self.kontras + arah, 2), 10)
        elif self.menu == "Utility" and self.halaman == "ProbeComp" and self.uji:
            g = self.uji.g[0]
            if self.uji_pilih == "frek":
                self.uji.atur(frek=min(max(g.frek + 1000 * arah, 1000), 100000))
            else:
                self.uji.atur(duty=min(max(round(g.duty + 0.05 * arah, 2), 0.05), 0.95))
        elif self.menu == "Trigger" and self.tipe == "Video":
            akhir = 263 if self.standar == "NTSC" else 313
            self.baris_tv = (self.baris_tv - 1 + arah) % akhir + 1
        elif self.menu == "Save/Recall" and self.halaman in ("SaveSetup", "RecallSetup"):
            self.slot_memori = (self.slot_memori - 1 + arah) % 15 + 1
        elif self.menu == "Trigger" and self.tipe == "Pulse":
            self.lebar = min(max(self.lebar * (1.1 if arah > 0 else 1 / 1.1), 20e-9), 200e-6)

    def _ganti_ukuran(self, arah):
        kanal, nama = self.slot[self.slot_pilih]
        daftar = ukuran.VOLT if nama in ukuran.VOLT else ukuran.WAKTU
        self.slot[self.slot_pilih] = (kanal, daftar[(daftar.index(nama) + arah) % len(daftar)])

    # --- Tombol ----------------------------------------------------------

    def tekan(self, nama):
        """Menekan tombol di panel."""
        if nama == "POWER":
            self.daya()
            return
        if not self.siap:
            return
        self.pesan, self.tombol_terakhir = "", nama
        if nama == "Help":
            self.bantuan = not self.bantuan
            return
        if nama == "Run/Stop":
            self.jalan = not self.jalan or self.tunggal
            self.tunggal = False
            self.jalan, self.status = (True, "Auto") if self.jalan else (False, "Stop")
            self._berikut = 0.0
        elif nama == "Autoset":
            self.autoset()
        elif nama == "SINGLE":
            self.jalan, self.tunggal, self.status = True, True, "Trig?"
            self._berikut = 0.0
        elif nama == "FORCE":
            self.tengahkan_level()
            self._ubah()
        elif nama == "Hardcopy":
            self._ke_kartu("semua" if self.salin_semua else "gambar")
        elif nama in ("CH1", "CH2"):
            k = self.kanal[nama == "CH2"]
            if k.nyala and self.menu != nama:
                self._buka(nama)       # tekan pertama membuka menu, tekan lagi mematikan
            else:
                k.nyala = not k.nyala
                self._buka(nama if k.nyala else "")
                self._ubah()
        elif nama == "MATH":
            self.math = not (self.math and self.menu == "Math")
            self._buka("Math" if self.math else "")
            self._ubah()
        elif nama == "Cursor":
            self.kursor = not (self.kursor and self.menu == "Cursor")
            self._buka("Cursor" if self.kursor else "")
        elif nama == "Save/Recall":
            lanjut = self.menu == nama and not self.halaman
            self._buka(nama)
            self.halaman = "Save" if lanjut else ""
        else:
            self._buka({"H MENU": "Hor.MENU", "T MENU": "Trigger"}.get(nama, nama))

    def _buka(self, menu):
        self.menu, self.halaman, self.slot_pilih = menu, "", None

    def autoset(self):
        """Mencari skala, posisi, dan trigger yang cocok untuk sinyal di kanal yang nyala."""
        nyala = [i for i, k in enumerate(self.kanal) if k.nyala] or [0]
        self.kanal[nyala[0]].nyala = True
        cocok = []
        for i in nyala:
            k = self.kanal[i]
            s, titik = k.sumber
            if k.kopling == "GND":
                k.kopling = "DC"
            lo, hi = k.ujung()
            f = s.frekuensi(titik)
            if s is not _KOSONG and f and f >= 30 and (hi - lo) / k.probe >= 0.03:
                cocok.append((i, lo, hi, f))
        if not cocok:
            self.pesan = "Autoset gagal: sinyal < 30mV atau < 30Hz"
            return
        self.mode, self.geser, self.geser_jendela = "Main", 0.0, 0.0
        letak = {1: (0.0,), 2: (2.0, -2.0)}[len(nyala)]
        for i, lo, hi, _ in cocok:
            k = self.kanal[i]
            ruang = 6.4 if len(nyala) == 1 else 3.2
            besar = max(abs(lo), abs(hi)) * 2 if k.kopling == "DC" and lo * hi > 0 else hi - lo
            if k.kopling == "DC" and lo >= -0.02 * (hi - lo) and hi - lo < 0.5 * hi:
                besar = hi            # sinyal di atas tegangan DC: tampilkan mulai dari nol
            k.i_volt = next((j for j, v in enumerate(VOLT_DIV) if besar / (v * k.probe) <= ruang),
                            len(VOLT_DIV) - 1)
            pusat = (lo + hi) / 2 / k.volt_div
            k.posisi = round((letak[nyala.index(i)] - pusat) * 5) / 5
        i, lo, hi, f = cocok[0]
        self.i_waktu = next(j for j, w in enumerate(WAKTU_DIV) if 10 * w * f >= 2)
        self.tipe, self.picu, self.naik = "Edge", f"CH{i + 1}", True
        self.mode_picu, self.kopling_picu, self.tolak = MODE_AUTO, "DC", "Off"
        self.level = (lo + hi) / 2
        self.jalan, self.tunggal, self.status = True, False, "Auto"
        self._ubah()

    # --- Menu di sisi layar ----------------------------------------------

    def isi_menu(self):
        """(judul, lima isi). Tiap isi: (baris atas, baris bawah) atau None."""
        m, h = self.menu, self.halaman
        if m in ("CH1", "CH2"):
            k = self.kanal[m == "CH2"]
            return m, [("Coupling", {"DC": "⎓", "AC": "~", "GND": "⏚"}[k.kopling]),
                       ("Invert", _onoff(k.balik)), ("BW Limit", "Off"),
                       ("Probe", f"x{k.probe}"), None]
        if m == "Acquire":
            return m, [("Normal", "●" if self.akuisisi == "Normal" else ""),
                       ("Average", str(RATA_RATA[self.i_rata]) + (
                           " ●" if self.akuisisi == "Average" else "")),
                       ("Peak-Detect", _onoff(self.peak)), None, ("Mem Leng", "4k")]
        if m == "Display":
            return m, [("Type", "Vectors" if self.vektor else "Dots"),
                       ("Accumulate", _onoff(self.kumpul)), ("Refresh", ""),
                       ("Contrast", "■" * (self.kontras // 2)),
                       ("Grid", ("Full", "Cross", "Frame")[self.kisi])]
        if m == "Cursor":
            sumber = ("CH1", "CH2", "MATH")[self.kursor_sumber]
            a, b = self.waktu_kursor() if self.sumbu == "X" else self.volt_kursor()
            fft = self.math and self.op == "FFT" and self.kursor_sumber == 2
            satu = ("Hz" if fft else "s") if self.sumbu == "X" else "V"
            beda = abs(b - a)
            baris = f"Δ:{satuan.layar(beda, satu)}"
            if self.sumbu == "X" and not fft:
                baris += f"\nf:{satuan.layar(1 / beda, 'Hz') if beda else '?'}"
            tanda = ["▸" if self.kursor_pilih in (i, 2) else "" for i in (0, 1)]
            s = self.sumbu
            return m, [("Source", sumber), (f"{tanda[0]}{s}1", satuan.layar(a, satu)),
                       (f"{tanda[1]}{s}2", satuan.layar(b, satu)), (f"{s}1{s}2", baris),
                       ("X↔Y", "")]
        if m == "Measure":
            if self.slot_pilih is None:
                return m, [(n, f"{k + 1}: {self.teks_ukur(k, n)}") for k, n in self.slot]
            k, n = self.slot[self.slot_pilih]
            return m, [("Source", f"CH{k + 1}"), None,
                       ("Voltage" if n in ukuran.VOLT else "Time", ""), (n, "VAR ↻"),
                       ("Previous", "Menu")]
        if m == "Math":
            pilih = ["▸" if self.math_pilih == x else "" for x in ("posisi", "unit")]
            if self.op == "FFT":
                return m, [("Operation", "FFT"), ("Source", f"CH{self.math_sumber + 1}"),
                           ("Window", ukuran.JENDELA[self.i_fft]),
                           (pilih[0] + "Position", f"{self.math_posisi:.2f} Div"),
                           ("Unit/Div", f"{(20, 10, 5, 2, 1)[self.i_db]}dB")]
            return m, [("Operation", self.op), (f"CH1{self.op}CH2", ""), None,
                       (pilih[0] + "Position", f"{self.math_posisi:.2f} Div"),
                       (pilih[1] + "Unit/Div", satuan.skala(self.math_div, "V"))]
        if m == "Hor.MENU":
            nama = (("Main", "Main"), ("Window", "Window"), ("Zoom", "Window\nZoom"),
                    ("Roll", "Roll"), ("XY", "XY"))
            return m, [(teks, "●" if self.mode == x else "") for x, teks in nama]
        if m == "Trigger":
            return self._menu_picu()
        if m == "Utility":
            if h == "ProbeComp" and self.uji:
                g = self.uji.g[0]
                pilih = ["▸" if self.uji_pilih == x else "" for x in ("frek", "duty")]
                return "ProbeComp", [("Wave Type", "⊓⊔"),
                                     (pilih[0] + "Frequency", satuan.skala(g.frek, "Hz")),
                                     (pilih[1] + "Duty Cycle", f"{g.duty * 100:.0f}%"),
                                     ("Default", "1kHz"), ("Previous", "Menu")]
            if h == "Hardcopy":
                return h, [("Function", "SaveAll" if self.salin_semua else "SaveImage"),
                           ("Ink Saver", _onoff(self.tinta_hemat)), None, None,
                           ("Previous", "Menu")]
            if h == "More":
                return m, [("Self CAL", "Menu"), ("System", "Info."), None, None,
                           ("Previous", "Menu")]
            return m, [("Hardcopy", "Menu"), ("ProbeComp", "Menu"), ("Language", "English"),
                       None, ("More", "")]
        if m == "Save/Recall":
            if h == "Refs":
                return "Display Refs", [
                    (f"Ref.{x}", _onoff(self.acuan_nyala[x]) if self.acuan[x] else "kosong")
                    for x in "AB"] + [None, None, ("Previous", "Menu")]
            sebelum = ("Previous", "Menu")
            if h == "Save":
                return "Save", [("Save", "Setup"), ("Save", "Waveform"), ("Save", "Image"),
                                ("Save", "All"), None]
            if h in ("SaveSetup", "RecallSetup"):
                kata, arah = ("Save", "Destination") if h == "SaveSetup" else ("Recall", "Source")
                slot = f"S{self.slot_memori}"
                return f"{kata} Setup", [None, (arah, "Memory"),
                                         (f"▸{slot}", "terisi" if slot in self.memori
                                          else "kosong"), (kata, ""), sebelum]
            if h == "SaveWaveform":
                ke = "SD Card" if self.simpan_ke == "SD" else f"Ref.{self.simpan_ke}"
                return "Save Wave", [None, ("Source", f"CH{self.simpan_dari + 1}"),
                                     ("Destination", ke), ("Save", ""), sebelum]
            if h == "SaveImage":
                return "Save Image", [None, ("Ink Saver", _onoff(self.tinta_hemat)),
                                      ("Destination", "SD Card"), ("Save", ""), sebelum]
            return m, [("Default", "Setup"), None, ("Recall", "Setup"), ("Recall", "Waveform"),
                       ("Display", "Refs.")]
        return "", [None] * 5

    def _menu_picu(self):
        if self.halaman == "Slope":
            return "Trigger", [("Slope", "↗" if self.naik else "↘"),
                               ("Coupling", self.kopling_picu), ("Rejection", self.tolak),
                               ("Noise Rej", _onoff(self.tolak_derau)), ("Previous", "Menu")]
        if self.tipe == "Video":
            return "Trigger", [
                ("Type", "Video"), ("Source", self.picu if self.picu == "CH2" else "CH1"),
                ("Standard", self.standar), ("Polarity", "+" if self.sinkron_naik else "−"),
                (f"Field {self.medan}", "") if self.medan else ("Line", f"▸{self.baris_tv}")]
        tengah = (("When " + self.syarat, satuan.layar(self.lebar, "s"))
                  if self.tipe == "Pulse" else None)
        return "Trigger", [("Type", self.tipe), ("Source", self.picu), tengah,
                           ("Slope /", "Coupling"), ("Mode", self.mode_picu)]

    def tekan_f(self, i):
        """Menekan tombol fungsi F1 sampai F5 (i = 0 sampai 4)."""
        if not self.siap or self.isi_menu()[1][i] is None:
            return
        self.pesan = ""
        getattr(self, {"CH1": "_f_kanal", "CH2": "_f_kanal", "Hor.MENU": "_f_mendatar",
                       "Save/Recall": "_f_simpan"}.get(self.menu, f"_f_{self.menu.lower()}"))(i)
        self._ubah()

    def _f_kanal(self, i):
        k = self.kanal[self.menu == "CH2"]
        if i == 0:
            k.kopling = _putar_pilihan(("DC", "GND", "AC"), k.kopling)
        elif i == 1:
            k.balik = not k.balik
        elif i == 2:
            self.pesan = "BW Limit hanya di GDS-1062/1102"
        elif i == 3:
            lama = k.probe
            k.probe = _putar_pilihan((1, 10, 100), k.probe)
            if self.picu == self.menu:
                self.level *= k.probe / lama

    def _f_acquire(self, i):
        if i == 0:
            self.akuisisi = "Normal"
        elif i == 1:
            if self.akuisisi == "Average":
                self.i_rata = (self.i_rata + 1) % len(RATA_RATA)
            self.akuisisi = "Average"
        elif i == 2:
            self.peak = not self.peak

    def _f_display(self, i):
        if i == 0:
            self.vektor = not self.vektor
        elif i == 1:
            self.kumpul = not self.kumpul
        elif i == 3:
            self.pesan = "Putar VARIABLE untuk kontras"
        elif i == 4:
            self.kisi = (self.kisi + 1) % 3

    def _f_cursor(self, i):
        if i == 0:
            self.kursor_sumber = (self.kursor_sumber + 1) % (3 if self.math else 2)
        elif i == 4:
            self.sumbu = "Y" if self.sumbu == "X" else "X"
        else:
            self.kursor_pilih = i - 1

    def _f_measure(self, i):
        if self.slot_pilih is None:
            self.slot_pilih = i
            return
        kanal, nama = self.slot[self.slot_pilih]
        if i == 0:
            self.slot[self.slot_pilih] = (1 - kanal, nama)
        elif i == 2:
            self.slot[self.slot_pilih] = (kanal, "Freq" if nama in ukuran.VOLT else "Vpp")
        elif i == 3:
            self._ganti_ukuran(1)
        elif i == 4:
            self.slot_pilih = None

    def _f_math(self, i):
        if i == 0:
            self.op = _putar_pilihan(("+", "-", "FFT"), self.op)
            self.math_pilih, self.math_posisi = "posisi", 0.0
        elif i == 1:
            if self.op == "FFT":
                self.math_sumber = 1 - self.math_sumber
            else:
                self.op = "-" if self.op == "+" else "+"
        elif i == 2:
            self.i_fft = (self.i_fft + 1) % 4
        elif i == 3:
            self.math_pilih = "posisi"
        elif self.op == "FFT":
            self.i_db = (self.i_db + 1) % 5
        else:
            self.math_pilih = "unit"

    def _f_mendatar(self, i):
        self.mode = ("Main", "Window", "Zoom", "Roll", "XY")[i]
        if self.mode == "Roll":
            self.i_waktu = max(self.i_waktu, ROLL_MULAI)
        elif self.mode in ("Window", "Zoom"):
            self.i_jendela = min(self.i_jendela, max(self.i_waktu - 1, 0))
            if self.i_jendela < self.i_waktu - 4:
                self.i_jendela = max(self.i_waktu - 2, 0)
        else:
            self.geser_jendela = 0.0

    def _f_trigger(self, i):
        if self.halaman == "Slope":
            if i == 0:
                self.naik = not self.naik
            elif i == 1:
                self.kopling_picu = _putar_pilihan(("DC", "AC"), self.kopling_picu)
            elif i == 2:
                self.tolak = _putar_pilihan(("Off", "LF", "HF"), self.tolak)
            elif i == 3:
                self.tolak_derau = not self.tolak_derau
            else:
                self.halaman = ""
        elif i == 0:
            self.tipe = _putar_pilihan(("Edge", "Pulse", "Video"), self.tipe)
            if self.tipe == "Video" and self.picu not in ("CH1", "CH2"):
                self.picu = "CH1"
        elif self.tipe == "Video":
            if i == 1:
                self.picu = _putar_pilihan(("CH1", "CH2"), self.picu)
            elif i == 2:
                self.standar = _putar_pilihan(("NTSC", "SECAM", "PAL"), self.standar)
                self.baris_tv = min(self.baris_tv, 263 if self.standar == "NTSC" else 313)
            elif i == 3:
                self.sinkron_naik = not self.sinkron_naik
            else:
                self.medan = (self.medan + 1) % 3
        elif i == 1:
            self.picu = _putar_pilihan(("CH1", "CH2", "Ext", "Line"), self.picu)
        elif i == 2:
            self.syarat = _putar_pilihan(("<", ">", "=", "≠"), self.syarat)
        elif i == 3:
            self.halaman = "Slope"
        elif i == 4:
            self.mode_picu = _putar_pilihan((MODE_AUTO, MODE_NORMAL, MODE_LEVEL), self.mode_picu)

    def _f_utility(self, i):
        if self.halaman == "ProbeComp":
            if i == 1:
                self.uji_pilih = "frek"
            elif i == 2:
                self.uji_pilih = "duty"
            elif i == 3:
                self.uji.atur(1000.0, 0.5)
            elif i == 4:
                self.halaman = ""
        elif self.halaman == "Hardcopy":
            if i == 0:
                self.salin_semua = not self.salin_semua
            elif i == 1:
                self.tinta_hemat = not self.tinta_hemat
            else:
                self.halaman = ""
        elif self.halaman == "More":
            if i == 0:
                self.pesan = "Simulator tidak perlu dikalibrasi"
            elif i == 1:
                self.pesan = "Simulator GDS-1022, 25MHz 250MSa/s"
            else:
                self.halaman = ""
        elif i == 2:
            self.pesan = "Menu mengikuti manual: English"
        else:
            self.halaman = {0: "Hardcopy", 1: "ProbeComp", 4: "More"}[i]

    def _f_simpan(self, i):
        if self.halaman == "Refs":
            if i == 4:
                self.halaman = ""
            else:
                x = "AB"[i]
                self.acuan_nyala[x] = bool(self.acuan[x]) and not self.acuan_nyala[x]
        elif self.halaman == "Save":
            if i == 3:
                self._ke_kartu("semua")
            else:
                self.halaman = ("SaveSetup", "SaveWaveform", "SaveImage")[i]
        elif self.halaman and i == 4:
            self.halaman = "" if self.halaman == "RecallSetup" else "Save"
        elif self.halaman == "SaveSetup" and i == 3:
            self.memori[f"S{self.slot_memori}"] = self.potret()
            self.pesan = f"Setelan tersimpan di S{self.slot_memori}"
            if self.saat_memori:
                self.saat_memori()
        elif self.halaman == "RecallSetup" and i == 3:
            slot = f"S{self.slot_memori}"
            if slot in self.memori:
                self.terapkan(self.memori[slot])
                self.pesan = f"Setelan {slot} dipakai"
            else:
                self.pesan = f"{slot} masih kosong"
        elif self.halaman == "SaveWaveform":
            if i == 1:
                self.simpan_dari = 1 - self.simpan_dari
            elif i == 2:
                self.simpan_ke = _putar_pilihan(("A", "B", "SD"), self.simpan_ke)
            elif self.simpan_ke == "SD":
                self._ke_kartu("data")
            else:
                self._simpan_acuan()
        elif self.halaman == "SaveImage":
            if i == 1:
                self.tinta_hemat = not self.tinta_hemat
            elif i == 3:
                self._ke_kartu("gambar")
        elif self.halaman:
            pass
        elif i == 0:
            self.awal()
            self.pesan = "Default Setup"
        elif i == 2:
            self.halaman = "RecallSetup"
        elif i == 3:
            self.pesan = "Pakai Display Refs. untuk Ref.A dan B"
        else:
            self.halaman = "Refs"

    def _ke_kartu(self, jenis):
        """jenis: "gambar", "data", atau "semua"."""
        self.pesan = (self.tulis_kartu(jenis) if self.tulis_kartu
                      else "Kartu SD tidak terpasang")

    # Setelan yang ikut tersimpan di S1 sampai S15.
    _SETELAN = ("i_waktu", "geser", "mode", "i_jendela", "geser_jendela", "tipe", "picu",
                "mode_picu", "naik", "kopling_picu", "tolak", "tolak_derau", "level", "level_ext",
                "syarat", "lebar", "standar", "sinkron_naik", "medan", "baris_tv", "akuisisi",
                "i_rata", "peak", "vektor", "kumpul", "kontras", "kisi", "math", "op",
                "math_sumber", "i_fft", "math_posisi", "i_unit", "i_db")
    _SETELAN_KANAL = ("nyala", "i_volt", "posisi", "kopling", "balik", "probe")

    def potret(self):
        """Setelan panel sekarang, dalam bentuk yang bisa ditulis ke JSON."""
        return {"alat": {n: getattr(self, n) for n in self._SETELAN},
                "kanal": [{n: getattr(k, n) for n in self._SETELAN_KANAL} for k in self.kanal]}

    def terapkan(self, setelan):
        """Kebalikan potret(). Nama yang tidak dikenal diabaikan."""
        for tujuan, isi, nama in ((self, setelan["alat"], self._SETELAN),
                                  *((k, x, self._SETELAN_KANAL)
                                    for k, x in zip(self.kanal, setelan["kanal"]))):
            for n in nama:
                if n in isi:
                    setattr(tujuan, n, isi[n])
        self._ubah()

    def data_csv(self):
        """Isi layar sebagai teks CSV: waktu, lalu tegangan setiap kanal yang nyala."""
        aktif = [(i, r) for i, r in enumerate(self.rekam) if r]
        awal = self.tengah - 5 * self.waktu_div
        baris = ["Time(s)," + ",".join(f"CH{i + 1}(V)" for i, _ in aktif)]
        baris += [f"{awal + j * self.dt:.6e}," + ",".join(f"{r.v[j]:.5g}" for _, r in aktif)
                  for j in range(KOLOM)]
        return "\n".join(baris) + "\n"

    def _simpan_acuan(self):
        r, k = self.rekam[self.simpan_dari], self.kanal[self.simpan_dari]
        if r is None:
            self.pesan = f"CH{self.simpan_dari + 1} mati"
            return
        self.acuan[self.simpan_ke] = [v / k.volt_div + k.posisi for v in r.v]
        self.acuan_nyala[self.simpan_ke] = True
        self.pesan = f"Tersimpan di Ref.{self.simpan_ke}"


def _batas(i, n):
    return min(max(i, 0), n - 1)


def _onoff(x):
    return "On" if x else "Off"


def _putar_pilihan(daftar, kini):
    return daftar[(daftar.index(kini) + 1) % len(daftar)]
