"""DE-5000 dan logic analyzer di meja lab, memakai komponen dan titik dari papan rakitnya."""

import math

import satuan
from alat_la import MejaLogika
from alat_lcr import MejaLcr
from de5000 import Dut
from jalur import Jalur, Papan
from lcr_komponen import Komponen, rupa_untuk
from logika import V_RENDAH, V_TINGGI

BISA_LCR = {"R": ("Resistor", "Ω", "R"), "C": ("Kapasitor", "F", "C"), "I": ("Induktor", "H", "L")}
MENYALA = 0.1                                # volt di rel: komponennya belum boleh dilepas
PESAN_MENYALA = "Matikan dulu keluaran catu daya, baru lepaskan komponennya."
PALING_PIN = 9
KIRI_KANAN = {"-": "GND", "+": "+V", "N": "NV", "S": "SV"}


# --- DE-5000 -------------------------------------------------------------

def dut(b, pengganti=None):
    """Bagian papan sebagai komponen yang dilepas. pengganti: isi Rakitan.rusak untuknya."""
    x = pengganti or b
    if x.jenis == "R":
        return Dut("C", 1e-12) if x.nilai > 1e9 else Dut("R", x.nilai)       # putus: tinggal pF
    if x.jenis == "C":
        besar = x.nilai >= 9e-6
        esr = 0.08 / (2 * math.pi * 120 * x.nilai) if besar else 0.3
        return Dut("C", x.nilai, esr=esr, bocor=5e5 if besar else math.inf,
                   turun=0.02 if besar else 0.0)
    return Dut("L", x.nilai, esr=x.lilitan, liar=2e-11)


def komponen_papan(r):
    """[Komponen] R, C, dan induktor di papan, dengan keadaan sebenarnya masing-masing."""
    hasil = []
    for i, b in enumerate(r.papan.bagian):
        if b.jenis not in BISA_LCR:
            continue
        nama, satu, jenis = BISA_LCR[b.jenis]
        letak = [k.replace("-", "−") for k in b.kaki]
        hasil.append(Komponen(
            f"{i}", f"{nama} {satuan.tulis(b.nilai, satu)}, {letak[0]} ke {letak[1]}",
            dut(b, r.rusak.get(i)), {**rupa_untuk(jenis, b.nilai), "label": "·".join(letak)}))
    return hasil


class LcrLab(MejaLcr):
    """Komponennya dilepas satu per satu dari papan rakit, lalu dijepit."""
    sebut_nama = True

    def __init__(self):
        super().__init__()
        self.r, self._isi = None, None
        self.awal()

    def muat(self, r):
        """Menyamakan kotak komponennya dengan papan sekarang."""
        self.r = r
        isi = [(b.listrik, getattr(r.rusak.get(i), "listrik", None)) for i,
               b in enumerate(r.papan.bagian)]
        if isi != self._isi:
            self._isi = isi
            self.rak, self.ke_rak = komponen_papan(r), 0
            self.ganti_komponen(None)
        elif self.menyala and self.komponen is not None:
            self.ganti_komponen(None)        # sudah dipasang lagi di papan yang menyala
        self.segarkan()

    @property
    def menyala(self):
        return self.r is not None and any(abs(v) > MENYALA for v in self.r.rel.values())

    def ambil(self, ke):
        if self.menyala:
            self.pesan = PESAN_MENYALA
            self.bunyi.emit("salah")
            self.catatan.emit(self.pesan)
            self.segarkan()
            self.dioperasikan.emit()
            return
        super().ambil(ke)


# --- Logic analyzer ------------------------------------------------------

def jalur_titik(waktu, volt):
    """Tegangan satu periode sebagai sinyal digital: naik di 2,0 V, turun lagi di 0,8 V."""
    tinggi, rendah, periode = max(volt), min(volt), waktu[-1]
    tingkat = int(volt[0] > (V_TINGGI + V_RENDAH) / 2)
    for _ in range(2):                       # putaran pertama hanya mencari tingkat awalnya
        awal, tepi = tingkat, []
        for a, b, p, q in zip(volt, volt[1:], waktu, waktu[1:]):
            batas = V_RENDAH if tingkat else V_TINGGI
            if (b < batas <= a) if tingkat else (a < batas <= b):
                tepi.append(min(p + (q - p) * (batas - a) / (b - a), periode * (1 - 1e-9)))
                tingkat ^= 1
    if len(tepi) % 2:                        # sinyal yang tidak kembali ke awalnya: dianggap tetap
        awal, tepi = int(volt[0] > V_TINGGI), []
    j = Jalur(awal, tepi, periode, tinggi)
    j.rendah = rendah
    return j


def titik_papan(r):
    """[nama titik] yang dipakai komponen, satu nama untuk yang tersambung. Yang berubah dulu."""
    h, hasil = r.hitungan, {}
    for b in r.papan.bagian:
        for k in b.kaki:
            akar = h.akar(KIRI_KANAN.get(k[0], k))
            if h.nomor.get(akar, -1) >= 0 and (akar not in hasil or len(k) < len(hasil[akar])):
                hasil[akar] = {"+": "+V", "N": "NV", "S": "SV"}.get(k[0], k)

    def bergerak(nama):
        v = r.tegangan(nama)
        return max(v) - min(v) > 0.05
    urut = sorted(hasil.values(), key=lambda n: (not bergerak(n), n))
    return urut[:PALING_PIN]


def papan_logika(r):
    """Papan uji berisi titik-titik rangkaian yang sedang dirakit."""
    waktu = r.hasil.waktu
    pin = {n: jalur_titik(waktu, r.tegangan(n)) for n in titik_papan(r)}
    tanah = Jalur(0, volt=0.0)
    return Papan("lab", "Papan rakit", "Rangkaian Anda", "", {"GND": tanah, **pin})


class LogikaLab(MejaLogika):
    """PulseView untuk titik mana pun di papan rakit."""

    def __init__(self):
        super().__init__()
        self._isi = None
        self.awal(laju=1e6, banyak=100_000)
        self.pv.boleh_berkas = False

    def muat(self, r):
        """Titik dan sinyalnya mengikuti rangkaian sekarang. Kabel yang masih cocok tetap terpasang."""
        if r.hasil is self._isi:
            return
        self._isi = r.hasil
        lama, self.papan = self.kabel, papan_logika(r)
        self.kabel, self.pesan = {}, ""
        for k, pin in lama.items():
            if pin in self.papan.pin:
                if self.bahaya(pin) and k != "GND":
                    self.pesan = self.bahaya(pin)
                else:
                    self.kabel[k] = pin
        if self.pesan:
            self.bunyi.emit("putus")
            self.catatan.emit(self.pesan)
        self.sesi.menunggu = False
        self.bangku.rapikan()
        self.segarkan()

