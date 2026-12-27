"""Menu System dan Advance pada GPP-4323: tampilan, Sequence, Delay, Monitor, dan Recorder.

Mengikuti buku manual seri GPP. Tidak bergantung pada Qt.
"""

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Callable

GRUP_MAKS, SIKLUS_MAKS = 2048, 9999
JEDA_REKAM_LAYAR = 0.25                      # detik antara dua titik di tampilan gelombang
JENIS_TEMPLET = ("Sine", "Pulse", "Ramp", "Stair Up", "Stair Dn", "Stair UpDn", "Exp Rise",
                 "Exp Fall")
TERANG = ("Low", "Middle", "High")
SATUAN_PANTAU = {"v": ("V", "mV"), "i": ("A", "mA"), "p": ("W", "mW")}


@dataclass
class Isian:
    """Satu angka yang sedang diubah: merah di layar."""
    kunci: str
    baca: Callable
    tulis: Callable
    bawah: float
    atas: float
    desimal: int = 0
    satuan: tuple = (("Done", 1.0),)         # tulisan F1 dan F2 beserta pengalinya
    kursor: int = 0
    ketik: str = ""

    def atur(self, x):
        x = round(min(max(x, self.bawah), self.atas), self.desimal)
        self.tulis(x if self.desimal else int(x))

    def terapkan(self, kali):
        """True jika diterima."""
        teks, self.ketik = self.ketik, ""
        if not teks.strip("."):
            return True
        x = float(teks) * kali
        if not self.bawah - 1e-9 <= x <= self.atas + 1e-9:
            return False
        self.atur(x)
        return True

    def geser(self, arah):
        atas = self.desimal + len(str(int(self.atas))) - 1
        self.kursor = min(max(self.kursor + arah, 0), atas)

    def putar(self, arah):
        self.atur(self.baca() + arah * 10.0 ** (self.kursor - self.desimal))


@dataclass
class Urutan:
    """Dasar Sequence dan Delay: grup yang dijalankan berurutan."""
    siklus: int = 1
    tak_hingga: bool = False
    awal: int = 0
    grup: int = 2
    akhir: str = "Output Off"
    isi: dict = field(default_factory=dict)  # nomor -> isi grup, yang belum diubah tidak disimpan
    nomor: int = 0
    mulai: float = None                      # waktu mulai, None jika tidak berjalan
    kini: int = None                         # nomor grup yang sedang berjalan
    tuntas: bool = False                     # grup terakhirnya pernah tercapai

    BAWAAN = ()

    def baris(self, n):
        return self.isi.get(n, list(self.BAWAAN))

    def ubah(self, n, kolom, x):
        self.isi[n] = [x if i == kolom else y for i, y in enumerate(self.baris(n))]

    def lama(self, n):
        raise NotImplementedError

    def posisi(self, waktu):
        """Nomor grup pada waktu ini (detik sejak mulai), atau None jika sudah selesai."""
        nomor = range(self.awal, min(self.awal + self.grup, GRUP_MAKS))
        jumlah = sum(map(self.lama, nomor))
        if not self.tak_hingga and waktu >= jumlah * self.siklus - 1e-9:
            return None
        sisa = waktu % jumlah
        for n in nomor:
            sisa -= self.lama(n)
            if sisa < -1e-9:
                return n
        return nomor[-1]

    def simpan(self):
        return [self.siklus, self.tak_hingga, self.awal, self.grup, self.akhir,
                [[n, *x] for n, x in sorted(self.isi.items())]]

    def pakai(self, isi):
        self.siklus, self.tak_hingga, self.awal, self.grup, self.akhir, baris = isi
        self.isi = {n: x for n, *x in baris}


class Sequence(Urutan):
    BAWAAN = (0.0, 0.1, 1)                   # volt, ampere, detik

    def lama(self, n):
        return self.baris(n)[2]


class Delay(Urutan):
    BAWAAN = (False, 1)                      # keluaran menyala atau tidak, detik

    def lama(self, n):
        return self.baris(n)[1]


@dataclass
class Pantau:
    """Monitor satu kanal: syarat berhenti dan yang dilakukan saat terpenuhi."""
    nilai: dict = field(default_factory=lambda: {"v": 5.0, "i": 1.0, "p": 5.0})
    tanda: dict = field(default_factory=lambda: {"v": "", "i": "", "p": ""})   # "", ">", atau "<"
    logika: str = "OR"
    henti: set = field(default_factory=lambda: {"Outoff"})
    jalan: bool = False
    terpicu: bool = False                    # pernah menghentikan sesuatu

    def kena(self, k):
        ukur = {"v": k.volt, "i": k.arus, "p": k.volt * k.arus}
        hasil = [ukur[n] > self.nilai[n] if t == ">" else ukur[n] < self.nilai[n]
                 for n, t in self.tanda.items() if t]
        return bool(hasil) and (all(hasil) if self.logika == "AND" else any(hasil))


def templet(jenis, atas, bawah, titik, balik=False):
    """Nilai setiap titik sebuah bentuk bawaan."""
    hasil = []
    for i in range(titik):
        x = i / max(titik - 1, 1)
        if jenis == "Sine":
            y = 0.5 + 0.5 * math.sin(2 * math.pi * i / titik)
        elif jenis == "Pulse":
            y = float(i % 2 == 0)
        elif jenis in ("Ramp", "Stair Up"):
            y = x if jenis == "Ramp" else math.floor(x * 4.999) / 4
        elif jenis == "Stair Dn":
            y = 1 - math.floor(x * 4.999) / 4
        elif jenis == "Stair UpDn":
            y = math.floor((1 - abs(2 * x - 1)) * 4.999) / 4
        else:
            y = (1 - math.exp(-4 * x)) / (1 - math.exp(-4))
            y = 1 - y if jenis == "Exp Fall" else y
        hasil.append(bawah + (atas - bawah) * (1 - y if balik else y))
    return hasil


class Lanjut:
    """Keadaan kedua menu. psu.menu == "lanjut" selama halamannya terbuka."""

    def __init__(self, psu):
        self.psu = psu
        self.tulis_usb = None                # (nama, isi teks atau None untuk gambar layar) -> bool
        self.saat_bunyi = None               # dipanggil saat alarm berbunyi
        self.awal()

    def awal(self):
        """Setelan pabrik (System, Preset)."""
        self.tampil, self.terang, self.bunyi, self.saat_nyala = 1, "High", True, "Default"
        self.antarmuka = "USB"
        self.seq = {n: Sequence() for n in (1, 2)}
        self.dly = {n: Delay() for n in (1, 2)}
        self.pantau = {n: Pantau() for n in (1, 2, 3, 4)}
        self.objek, self.jenis = "Volt", "Sine"
        self.atas, self.bawah, self.mulai, self.titik, self.jeda, self.balik = 5.0, 0.0, 0, 8, 1, False
        self.cara_waktu, self.langkah = "FixTime", 1
        self.dasar_waktu, self.lama_nyala, self.lama_mati = 1, 1, 1
        self.henti_dly = {1: ["", ">", 5.0], 2: ["", ">", 5.0]}   # besaran, tanda, nilai
        self.rekam_jeda, self.rekam_grup, self.rekam_kanal = 1, 2048, {1}
        self.rekam_mulai, self.data_rekam = None, []
        self.berkas, self.tempat = 0, "MEM"
        self.riwayat, self._terakhir = deque(maxlen=161), None
        self.acuan, self.acuan_pilih = {"v": 0, "i": 0, "p": 0}, "v"
        self.halaman, self.isian = "system", None
        self._usb = 0

    # --- Halaman dan tombol fungsinya ------------------------------------

    INDUK = {"poweron": "system", "setting": "system", "versi": "system", "antarmuka": "system",
             "bahasa": "setting", "cahaya": "setting", "beeper": "setting", "display": "advance",
             "normal": "display", "waveform": "display", "seq": "advance", "seq_set": "seq",
             "seq_edit": "seq", "templet": "seq", "templet2": "templet", "jenis": "templet",
             "jenis2": "jenis", "seq_mem": "seq", "dly": "advance", "dly_set": "dly",
             "dly_edit": "dly", "dly_state": "dly_edit", "dly_pola": "dly_edit",
             "dly_waktu": "dly_edit", "dly_henti": "dly", "dly_mem": "dly", "monitor": "advance",
             "pantau_v": "monitor", "pantau_i": "monitor", "pantau_p": "monitor",
             "henti": "monitor", "recorder": "advance", "rekam_kanal": "recorder",
             "rekam_mem": "recorder"}

    @property
    def kanal(self):
        """Kanal yang diatur Sequence dan Delay: CH1 atau CH2."""
        return self.psu.aktif if self.psu.aktif in (1, 2) else 1

    def _ke(self, halaman):
        def pindah():
            self.halaman, self.isian = halaman, None
        return pindah

    def _set(self, nama, nilai, kembali=False):
        def ubah():
            setattr(self, nama, nilai)
            if kembali:
                self._keluar()
        return ubah

    def _angka(self, *arg, **kw):
        def buka():
            self.isian = Isian(*arg, **kw)
        return buka

    def _milik(self, benda, nama, label, bawah, atas, **kw):
        return label, self._angka(nama, lambda: getattr(benda, nama),
                                  lambda x: setattr(benda, nama, x), bawah, atas, **kw)

    def _keluar(self):
        self.psu.menu, self.isian = "utama", None

    def tombol(self):
        """[(tulisan, tindakan)] untuk F1 sampai F6 di halaman ini."""
        isi = getattr(self, f"_h_{self.halaman}")()
        isi += [("", None)] * (5 - len(isi))
        induk = self.INDUK.get(self.halaman)
        return isi + [("Return", self._ke(induk) if induk else self._keluar)]

    def _h_system(self):
        return [("Interface", self._ke("antarmuka")), ("Power On", self._ke("poweron")),
                ("Setting", self._ke("setting")), ("Version", self._ke("versi")),
                ("Preset", self._preset)]

    def _preset(self):
        self.psu.pabrik()
        self.awal()
        self.psu.menu, self.psu.pesan = "utama", "Kembali ke setelan pabrik"

    def _h_antarmuka(self):
        return [(n, self._set("antarmuka", n)) for n in ("RS232", "USB")]

    def _h_versi(self):
        return []

    def _h_poweron(self):
        return [(n, self._set("saat_nyala", n)) for n in ("Last", "Default")]

    def _h_setting(self):
        return [("Language", self._ke("bahasa")), ("Backlight", self._ke("cahaya")),
                ("Beeper", self._ke("beeper")), ("Upgrade", self._pesan(
                    "Simulator tidak perlu firmware baru")), ("Hardcopy", self._hardcopy)]

    def _pesan(self, isi):
        return lambda: setattr(self.psu, "pesan", isi)

    def _h_bahasa(self):
        return [("English", self._pesan("Bahasanya sudah English")),
                ("Chinese", self._pesan("Simulator hanya punya English"))]

    def _h_cahaya(self):
        return [(n, self._set("terang", n)) for n in TERANG]

    def _h_beeper(self):
        return [("On", self._set("bunyi", True)), ("Off", self._set("bunyi", False))]

    def _hardcopy(self):
        self._usb += 1
        nama = f"HC{self._usb:04d}.PNG"
        jadi = self.tulis_usb and self.tulis_usb(nama, None)
        self.psu.pesan = f"Tersimpan: USB\\{nama}" if jadi else "Flashdisk USB tidak terpasang"

    def _h_advance(self):
        return [("Display", self._ke("display")), ("Sequence", self._ke("seq")),
                ("Delay", self._ke("dly")), ("Monitor", self._ke("monitor")),
                ("Recorder", self._ke("recorder"))]

    def _h_display(self):
        return [("Normal", self._ke("normal")), ("Waveform", self._ke("waveform"))]

    def _h_normal(self):
        return [(f"Type{n}", self._set("tampil", n, True)) for n in (1, 2, 3, 4, 5)]

    def _h_waveform(self):
        return [(f"Type{n}", self._set("tampil", n, True)) for n in (6, 7)]

    # --- Sequence --------------------------------------------------------

    def _h_seq(self):
        s, lain = self.seq[self.kanal], self.seq[3 - self.kanal]
        if s.mulai is not None:
            return [("Restart", lambda: self._jalankan(self.seq, self.kanal)),
                    ("Sync", self._sync(self.seq)) if lain.mulai is not None else ("", None),
                    ("", None), ("", None), ("SEQ.Off", lambda: self._hentikan(self.seq, self.kanal))]
        return [("Set", self._ke("seq_set")), ("Edit", self._ke("seq_edit")),
                ("Templet", self._ke("templet")), ("Memory", self._ke("seq_mem")),
                ("SEQ.On", lambda: self._jalankan(self.seq, self.kanal))]

    def _h_set(self, s, akhir):
        def ganti():
            s.akhir = akhir[(akhir.index(s.akhir) + 1) % len(akhir)]

        def tanpa_akhir():
            s.tak_hingga = not s.tak_hingga

        return [self._milik(s, "siklus", "Cycles", 1, SIKLUS_MAKS),
                self._milik(s, "awal", "Start", 0, GRUP_MAKS - 1),
                self._milik(s, "grup", "Groups", 1, GRUP_MAKS), ("End State", ganti),
                ("Infinite", tanpa_akhir)]

    def _h_seq_set(self):
        return self._h_set(self.seq[self.kanal], ("Output Off", "Last"))

    def _kolom(self, s, kolom, nama, label, bawah, atas, **kw):
        return label, self._angka(nama, lambda: s.baris(s.nomor)[kolom],
                                  lambda x: s.ubah(s.nomor, kolom, x), bawah, atas, **kw)

    def _h_seq_edit(self):
        s = self.seq[self.kanal]
        if self.isian and self.isian.kunci == "nomor":
            return self._h_nomor(s)
        detik = {"satuan": (("Second", 1.0),)}
        return [self._milik(s, "nomor", "No.", 0, GRUP_MAKS - 1),
                self._kolom(s, 2, "lama", "Time", 1, 300, **detik),
                self._kolom(s, 0, "volt", "Voltage", 0.0, 33.0, desimal=3,
                            satuan=(("V", 1.0), ("mV", 1e-3))),
                self._kolom(s, 1, "arus", "Current", 0.0, 3.2, desimal=4,
                            satuan=(("A", 1.0), ("mA", 1e-3)))]

    def _h_nomor(self, s):
        """Saat nomor grup sedang diubah: pindah halaman, delapan grup sekaligus."""
        def loncat(d):
            return lambda: setattr(s, "nomor", min(max(s.nomor + d, 0), GRUP_MAKS - 1))
        return [("Done", self._ke(self.halaman)), ("", None), ("", None), ("Page Up", loncat(-8)),
                ("Page Down", loncat(8))]

    def _h_templet(self):
        volt = self.objek == "Volt"
        kw = {"desimal": 3 if volt else 4,
              "satuan": (("V", 1.0), ("mV", 1e-3)) if volt else (("A", 1.0), ("mA", 1e-3))}
        puncak = 33.0 if volt else 3.2

        def objek():
            self.objek = "Curr" if volt else "Volt"
            self.atas, self.bawah = (1.0, 0.0) if volt else (5.0, 0.0)

        return [("Object", objek), ("Type", self._ke("jenis")),
                self._milik(self, "atas", "Max Value", 0.0, puncak, **kw),
                self._milik(self, "bawah", "Min Value", 0.0, puncak, **kw),
                ("More", self._ke("templet2"))]

    def _h_templet2(self):
        return [self._milik(self, "mulai", "Start", 0, GRUP_MAKS - 1),
                self._milik(self, "titik", "Points", 2, 256),
                self._milik(self, "jeda", "Interval", 1, 300, satuan=(("Second", 1.0),)),
                ("Inverted", lambda: setattr(self, "balik", not self.balik)),
                ("Construct", self._bangun)]

    def _pilih_jenis(self, n):
        def pilih():
            self.jenis, self.halaman = n, "templet"
        return pilih

    def _h_jenis(self):
        return [(n, self._pilih_jenis(n)) for n in JENIS_TEMPLET[:4]] + [
            ("More", self._ke("jenis2"))]

    def _h_jenis2(self):
        return [(n, self._pilih_jenis(n)) for n in JENIS_TEMPLET[4:]]

    def _bangun(self):
        """Mengisi grup Sequence dengan bentuk bawaan."""
        s = self.seq[self.kanal]
        titik = min(self.titik, GRUP_MAKS - self.mulai)
        nilai = templet(self.jenis, max(self.atas, self.bawah), min(self.atas, self.bawah), titik,
                        self.balik)
        for i, x in enumerate(nilai):
            s.ubah(self.mulai + i, 0 if self.objek == "Volt" else 1,
                   round(x, 3 if self.objek == "Volt" else 4))
            s.ubah(self.mulai + i, 2, self.jeda)
        s.awal, s.grup, s.nomor = self.mulai, titik, self.mulai
        self.halaman, self.psu.pesan = "seq", f"{self.jenis} {titik} titik dibuat"

    def _h_memori(self, awalan, s):
        kunci, m = f"{awalan}{self.berkas}", self.psu.memori

        def simpan():
            m[kunci] = s.simpan()
            self.psu.pesan = f"Tersimpan di {kunci}"
            if self.psu.saat_memori:
                self.psu.saat_memori()

        def ambil():
            if kunci in m:
                s.pakai(m[kunci])
            self.psu.pesan = f"Dipanggil dari {kunci}" if kunci in m else f"{kunci} kosong"

        return [("", None), ("", None), ("Save", simpan), ("Recall", ambil)]

    def _h_seq_mem(self):
        return self._h_memori("SEQ", self.seq[self.kanal])

    # --- Delay -----------------------------------------------------------

    def _h_dly(self):
        s, lain = self.dly[self.kanal], self.dly[3 - self.kanal]
        if s.mulai is not None:
            return [("Restart", lambda: self._jalankan(self.dly, self.kanal)),
                    ("Sync", self._sync(self.dly)) if lain.mulai is not None else ("", None),
                    ("", None), ("", None),
                    ("Delay Off", lambda: self._hentikan(self.dly, self.kanal))]
        return [("Set", self._ke("dly_set")), ("Edit", self._ke("dly_edit")),
                ("Stop", self._ke("dly_henti")), ("Memory", self._ke("dly_mem")),
                ("Delay On", lambda: self._jalankan(self.dly, self.kanal))]

    def _h_dly_set(self):
        return self._h_set(self.dly[self.kanal], ("Output Off", "Output On", "Last"))

    def _h_dly_edit(self):
        s = self.dly[self.kanal]
        if self.isian and self.isian.kunci == "nomor":
            return self._h_nomor(s)
        return [self._milik(s, "nomor", "No.", 0, GRUP_MAKS - 1), ("State", self._ke("dly_state")),
                self._kolom(s, 1, "lama", "Time", 1, 300, satuan=(("Second", 1.0),)),
                ("Pattern", self._ke("dly_pola")), ("Time Set", self._ke("dly_waktu"))]

    def _h_dly_state(self):
        s = self.dly[self.kanal]

        def atur(x):
            return lambda: s.ubah(s.nomor, 0, x if x is not None else not s.baris(s.nomor)[0])

        def pindah(d):
            return lambda: setattr(s, "nomor", min(max(s.nomor + d, 0), GRUP_MAKS - 1))

        return [("On", atur(True)), ("Off", atur(False)), ("Inverted", atur(None)),
                ("Last", pindah(-1)), ("Next", pindah(1))]

    def _h_dly_pola(self):
        s = self.dly[self.kanal]

        def pola(pertama):
            def isi():
                for i in range(s.grup):
                    s.ubah(s.awal + i, 0, (i % 2 == 0) == pertama)
                self.halaman = "dly_edit"
            return isi

        return [("01 Patt", pola(False)), ("10 Patt", pola(True))]

    def _h_dly_waktu(self):
        cara = ("FixTime", "Increase", "Decline")
        detik = {"satuan": (("Second", 1.0),)}

        def ganti():
            self.cara_waktu = cara[(cara.index(self.cara_waktu) + 1) % 3]

        dua = [self._milik(self, "lama_nyala", "On Delay", 1, 300, **detik),
               self._milik(self, "lama_mati", "Off Delay", 1, 300, **detik)] if (
            self.cara_waktu == "FixTime") else [
            self._milik(self, "dasar_waktu", "Base Time", 1, 300, **detik),
            self._milik(self, "langkah", "Step", 1, 300, **detik)]
        return [("Time Gen", ganti), *dua, ("", None), ("Construct", self._isi_waktu)]

    def _isi_waktu(self):
        s = self.dly[self.kanal]
        for i in range(s.grup):
            n = s.awal + i
            if self.cara_waktu == "FixTime":
                x = self.lama_nyala if s.baris(n)[0] else self.lama_mati
            else:
                x = self.dasar_waktu + i * self.langkah * (1 if self.cara_waktu == "Increase" else -1)
            s.ubah(n, 1, min(max(x, 1), 300))
        self.halaman = "dly_edit"

    def _h_dly_henti(self):
        syarat = self.henti_dly[self.kanal]

        def pilih(besaran):
            def buka():
                if syarat[0] == besaran:     # ditekan lagi: ganti arah syaratnya
                    syarat[1] = "<" if syarat[1] == ">" else ">"
                syarat[0] = besaran
                satu, kecil = SATUAN_PANTAU[besaran]
                self.isian = Isian("henti", lambda: syarat[2], lambda x: syarat.__setitem__(2, x),
                                   0.0, 110.0 if besaran == "p" else 33.0, 3,
                                   ((satu, 1.0), (kecil, 1e-3)))
            return buka

        return [("None", lambda: syarat.__setitem__(0, "")), ("Voltage", pilih("v")),
                ("Current", pilih("i")), ("Power", pilih("p"))]

    def _h_dly_mem(self):
        return self._h_memori("DLY", self.dly[self.kanal])

    # --- Menjalankan Sequence dan Delay ----------------------------------

    def _jalankan(self, kelompok, n):
        psu = self.psu
        if psu.kanal[n].load:
            psu.pesan = "Kembalikan CH" + str(n) + " dari mode Load dulu."
            return
        for lain in (self.seq, self.dly):    # hanya satu yang berjalan di sebuah kanal
            lain[n].mulai = lain[n].kini = None
        kelompok[n].mulai, kelompok[n].tuntas = self.psu.kini, False
        psu.kanal[n].keluar, psu.kanal[n].trip = True, ""
        self._terapkan(n)

    def _sync(self, kelompok):
        def sama():
            for s in kelompok.values():
                s.mulai, s.kini = self.psu.kini, None
            for n in kelompok:
                self._terapkan(n)
        return sama

    def _hentikan(self, kelompok, n):
        s = kelompok[n]
        s.mulai = s.kini = None
        self.psu.kanal[n].keluar = s.akhir == "Output On" or (
            s.akhir == "Last" and self.psu.kanal[n].keluar)

    def _terapkan(self, n):
        """Menyetel kanal n menurut grup yang sedang berjalan. True jika ada yang berubah."""
        k, berubah = self.psu.kanal[n], False
        for kelompok in (self.seq, self.dly):
            s = kelompok[n]
            if s.mulai is None:
                continue
            if k.trip or kelompok is self.seq and not k.keluar:
                s.mulai = s.kini = None      # proteksi atau tombol On/Off menghentikannya
                return True
            besaran, tanda, batas = self.henti_dly[n]
            ukur = {"v": k.volt, "i": k.arus, "p": k.volt * k.arus}.get(besaran, 0.0)
            henti = kelompok is self.dly and besaran and k.keluar and s.kini is not None and (
                ukur > batas if tanda == ">" else ukur < batas)
            nomor = None if henti else s.posisi(self.psu.kini - s.mulai)
            if nomor is None:
                self._hentikan(kelompok, n)
                return True
            if nomor != s.kini:
                s.kini, berubah = nomor, True
                s.tuntas |= nomor == min(s.awal + s.grup, GRUP_MAKS) - 1
                if kelompok is self.seq:
                    k.v, k.i, _ = s.baris(nomor)
                else:
                    k.keluar = s.baris(nomor)[0]
        return berubah

    # --- Monitor ---------------------------------------------------------

    @property
    def m(self):
        return self.pantau[self.psu.aktif]

    def _h_monitor(self):
        def jalan():
            if not self.m.jalan and not any(self.m.tanda.values()):
                self.psu.pesan = "Tentukan syaratnya dulu: F1, F2, atau F3"
                return
            self.m.jalan = not self.m.jalan
        return [("Voltage", self._ke("pantau_v")), ("Current", self._ke("pantau_i")),
                ("Power", self._ke("pantau_p")), ("Stop Type", self._ke("henti")),
                ("MON.Off" if self.m.jalan else "MON.On", jalan)]

    def _h_pantau(self, besaran):
        m, (satu, kecil) = self.m, SATUAN_PANTAU[besaran]
        tanda, logika = ("", ">", "<"), {"OR": "AND", "AND": "OR"}
        return [("Set", self._angka(besaran, lambda: m.nilai[besaran],
                                    lambda x: m.nilai.__setitem__(besaran, x), 0.0,
                                    {"v": 35.0, "i": 3.5, "p": 110.0}[besaran], 3,
                                    ((satu, 1.0), (kecil, 1e-3)))), ("", None), ("", None),
                ("Define", lambda: m.tanda.__setitem__(
                    besaran, tanda[(tanda.index(m.tanda[besaran]) + 1) % 3])),
                ("Logic", lambda: setattr(m, "logika", logika[m.logika]))]

    def _h_pantau_v(self):
        return self._h_pantau("v")

    def _h_pantau_i(self):
        return self._h_pantau("i")

    def _h_pantau_p(self):
        return self._h_pantau("p")

    def _h_henti(self):
        def ganti(n):
            return lambda: self.m.henti.symmetric_difference_update({n})
        return [(n, ganti(n)) for n in ("Outoff", "Alarm", "Beeper")]

    def _pantau_semua(self):
        kena = False
        for n, m in self.pantau.items():
            k = self.psu.kanal[n]
            if not m.jalan or not k.keluar or not m.kena(k):
                continue
            kena, m.jalan, m.terpicu = True, False, True
            if "Outoff" in m.henti:
                k.keluar = False
            if "Alarm" in m.henti:
                self.psu.pesan = f"Monitor CH{n}: batasnya terlampaui"
            if "Beeper" in m.henti and self.bunyi and self.saat_bunyi:
                self.saat_bunyi()
        return kena

    # --- Recorder --------------------------------------------------------

    def _h_recorder(self):
        def jalan():
            if self.rekam_mulai is None:
                self.rekam_mulai, self.data_rekam = self.psu.kini, []
                self._rekam()
            else:
                self.rekam_mulai = None
        return [self._milik(self, "rekam_jeda", "Period", 1, 300, satuan=(("s", 1.0),)),
                self._milik(self, "rekam_grup", "Groups", 1, 2048),
                ("Channel", self._ke("rekam_kanal")), ("Memory", self._ke("rekam_mem")),
                ("REC.On" if self.rekam_mulai is None else "REC.Off", jalan)]

    def _h_rekam_kanal(self):
        def ganti(n):
            def ubah():
                if self.rekam_kanal != {n}:  # paling sedikit satu kanal
                    self.rekam_kanal ^= {n}
            return ubah
        return [(f"CH{n}", ganti(n)) for n in (1, 2, 3, 4)]

    def _h_rekam_mem(self):
        kunci, m = f"REC{self.berkas}", self.psu.memori

        def simpan():
            if not self.data_rekam:
                self.psu.pesan = "Belum ada rekaman. Tekan REC.On dulu"
            elif self.tempat == "USB":
                nama = f"RECORD0{self.berkas}.CSV"
                jadi = self.tulis_usb and self.tulis_usb(nama, self.csv())
                self.psu.pesan = (f"Tersimpan: USB\\{nama}" if jadi else
                                  "Flashdisk USB tidak terpasang")
            else:
                m[kunci] = [list(x) for x in self.data_rekam]
                self.psu.pesan = f"Tersimpan di RECORD0{self.berkas}"
                if self.psu.saat_memori:
                    self.psu.saat_memori()

        def ambil():
            if kunci in m:
                self.data_rekam = [tuple(x) for x in m[kunci]]
            self.psu.pesan = (f"RECORD0{self.berkas}: {len(m[kunci])} baris" if kunci in m else
                              f"RECORD0{self.berkas} kosong")

        return [("", None), ("", None), ("Save", simpan),
                ("Recall", ambil) if self.tempat == "MEM" else ("", None)]

    def _rekam(self):
        """Mencatat satu baris jika sudah waktunya."""
        if self.rekam_mulai is None:
            return
        while len({x[0] for x in self.data_rekam}) <= (
                self.psu.kini - self.rekam_mulai) / self.rekam_jeda:
            waktu = len({x[0] for x in self.data_rekam}) * self.rekam_jeda
            for n in sorted(self.rekam_kanal):
                k = self.psu.kanal[n]
                self.data_rekam.append((waktu, n, round(k.volt, 4), round(k.arus, 4),
                                        round(k.volt * k.arus, 3)))
            if len({x[0] for x in self.data_rekam}) >= self.rekam_grup:
                self.rekam_mulai = None
                self.psu.pesan = "Rekaman selesai"
                return

    def csv(self):
        baris = ["Waktu (s);Kanal;Tegangan (V);Arus (A);Daya (W)"]
        baris += [f"{t};CH{n};{v:.4f};{i:.4f};{p:.3f}".replace(".", ",")
                  for t, n, v, i, p in self.data_rekam]
        return "\r\n".join(baris) + "\r\n"

    # --- Tombol ----------------------------------------------------------

    def buka(self, nama):
        """Tombol System atau Advance. Ditekan lagi berarti kembali ke tampilan utama."""
        halaman = {"System": "system", "Advance": "advance"}[nama]
        akar = self.halaman
        while akar in self.INDUK:
            akar = self.INDUK[akar]
        if self.psu.menu == "lanjut" and akar == halaman:
            self._keluar()
            return
        self.psu.menu, self.halaman, self.isian = "lanjut", halaman, None

    def label_fungsi(self):
        if self.isian and (self.isian.ketik or self.isian.kunci != "nomor"):
            satu = [n for n, _ in self.isian.satuan]
            return (satu + [""] * 5)[:5] + ["Cancel" if self.isian.ketik else "Return"]
        return [n for n, _ in self.tombol()]

    def fungsi(self, n):
        isian = self.isian
        if isian and (isian.ketik or isian.kunci != "nomor"):
            if n == 6:
                if isian.ketik:
                    isian.ketik = ""
                else:
                    self.isian = None
            elif n <= len(isian.satuan):
                if not isian.terapkan(isian.satuan[n - 1][1]):
                    self.psu.pesan = "Di luar rentang"
                elif isian.kunci != "nomor":
                    self.isian = None
            return
        tindakan = self.tombol()[n - 1][1]
        if tindakan:
            tindakan()

    def tekan(self, nama):
        if nama in ("KIRI", "KANAN"):
            if self.isian and not self.isian.ketik:
                self.isian.geser(1 if nama == "KIRI" else -1)
            elif self.halaman == "rekam_mem":
                self.tempat = "MEM" if nama == "KIRI" else "USB"
        elif nama == "Enter":
            if self.isian and self.isian.ketik and not self.isian.terapkan(1.0):
                self.psu.pesan = "Di luar rentang"
        elif self.isian and (nama != "." or self.isian.desimal and "." not in self.isian.ketik):
            self.isian.ketik = (self.isian.ketik + nama)[:7]

    def putar(self, arah):
        if self.isian and not self.isian.ketik:
            self.isian.putar(arah)
        elif self.halaman in ("seq_mem", "dly_mem", "rekam_mem"):
            self.berkas = (self.berkas + arah) % 10
        elif self.halaman in ("seq_edit", "dly_edit", "dly_state"):
            s = (self.seq if self.halaman == "seq_edit" else self.dly)[self.kanal]
            s.nomor = min(max(s.nomor + arah, 0), GRUP_MAKS - 1)

    # --- Waktu -----------------------------------------------------------

    def berjalan(self):
        """Tulisan di baris atas layar: [(nama, kanal yang memakainya)]"""
        hasil = [(nama, [n for n, s in kelompok.items() if s.mulai is not None])
                 for nama, kelompok in (("SEQ", self.seq), ("DLY", self.dly))]
        hasil.append(("MON", [n for n, m in self.pantau.items() if m.jalan]))
        hasil.append(("REC", sorted(self.rekam_kanal) if self.rekam_mulai is not None else []))
        return [x for x in hasil if x[1]]

    def henti_semua(self):
        """Alat dimatikan: tidak ada lagi yang berjalan."""
        for s in (*self.seq.values(), *self.dly.values()):
            s.mulai = s.kini = None
        for m in self.pantau.values():
            m.jalan = False
        self.rekam_mulai = None
        self.riwayat.clear()

    def detak(self):
        """(keluaran berubah, layar perlu digambar ulang)"""
        berubah = any([self._terapkan(n) for n in (1, 2)])
        if berubah:
            self.psu.hitung()
        if self._pantau_semua():
            self.psu.hitung()
            berubah = True
        self._rekam()
        gambar = bool(self.berjalan())
        if self._terakhir is None or self.psu.kini - self._terakhir >= JEDA_REKAM_LAYAR:
            self._terakhir = self.psu.kini
            self.riwayat.append((self.psu.kini, [(k.volt, k.arus) for k in
                                                 self.psu.kanal.values()]))
            gambar |= self.tampil > 5
        return berubah, gambar
