"""Lembar kerja untuk alat sungguhan, lalu perbandingan hasilnya dengan simulasi.

Semua rangkaiannya di bawah 13 V. Tidak ada yang menyentuh listrik PLN.
"""

import math
from dataclasses import dataclass, field, replace
from itertools import combinations
from typing import Callable

import satuan
from rakitan import _isi
from rangkaian import Bagian, Papan, Rakitan
from sinyal import Gelombang

# Nama gelombang di sebelah sumbernya pada skema.
BENTUK = {"sinus": "sinus", "kotak": "kotak"}

OHM_PER_VOLT = 20000                         # YX360TRF di DCV
OHM_PROBE = 1e7                              # probe osiloskop x10
TELITI_METER = 0.03                          # bagian dari skala penuh, menurut buku manual
TELITI_LAYAR = 0.06                          # 3% dari alatnya, 3% dari membaca kotak
TERUKUR = 0.03                               # toleransi komponen yang nilainya sudah diukur


@dataclass(frozen=True)
class Komponen:
    nama: str                 # "R1", sama dengan di skema
    nomor: int                # nomornya di Lembar.isi
    toleransi: float


@dataclass(frozen=True)
class Ukur:
    kunci: str                # disimpan di lab.json, jangan diubah
    nama: str
    satuan: str
    cara: str
    hitung: Callable          # (Simulasi) -> nilai yang seharusnya terbaca
    teliti: Callable          # (nilai) -> kesalahan baca yang masih wajar
    kali: tuple = ()          # (pengali, penyebabnya): salah baca yang sering terjadi
    longgar: float = 0.0      # beda sifat dioda atau transistor yang masih wajar


@dataclass(frozen=True)
class Lembar:
    kunci: str                # disimpan di lab.json, jangan diubah
    judul: str
    tujuan: str
    bahan: tuple
    alat: tuple               # cara menyetel tiap alat
    langkah: tuple
    isi: tuple                # rangkaiannya, seperti di rakitan.CONTOH
    komponen: tuple
    ukur: tuple
    skema: tuple              # lihat skema.py
    arti: str                 # yang dibuktikan jika semua hasilnya cocok
    tanya: str                # untuk dipikirkan, ditulis di lembar cetaknya
    catu: float = 0.0
    g: tuple = ("sinus", 1000.0, 1e-6, 0.0)
    probe: tuple = (None, None)
    meter: tuple = (None, None)
    salah: tuple = ()         # (penyebab, fungsi pengubah isi) selain yang umum

    catu_tulis: str = ""      # keterangan catunya di skema jika berubah-ubah

    @property
    def bergenerator(self):
        return self.g[2] > 1e-3

    @property
    def sumber(self):
        """Keterangan sumbernya di skema."""
        if not self.bergenerator:
            return self.catu_tulis or satuan.tulis(self.catu, "V")
        bentuk, f, x, _ = self.g
        return f"{BENTUK[bentuk]}\n{satuan.tulis(x, 'V')}pp\n{satuan.tulis(f, 'Hz')}"

    def papan(self):
        return Papan(_isi(*self.isi), Gelombang(*self.g), self.catu, 0.0, 0.0)


class Simulasi:
    """Rangkaian satu lembar dengan nilai tertentu. Setiap keadaannya dihitung sekali saja."""

    def __init__(self, lembar, nilai=None, ubah=None, kali_g=1.0, kali_catu=1.0):
        """nilai: {nama komponen: nilai terukur}. ubah: (isi) -> isi yang salah pasang."""
        self.lembar, self.kali_g, self.kali_catu = lembar, kali_g, kali_catu
        isi = _isi(*lembar.isi)
        for k in lembar.komponen:
            if (nilai or {}).get(k.nama):
                isi[k.nomor] = replace(isi[k.nomor], nilai=nilai[k.nama])
        self.isi = ubah(isi) if ubah else isi
        self._ingat = {}

    def rakit(self, tambah=(), catu=None, frek=None, ganti=None):
        """tambah: Bagian lain, misalnya hambatan dalam alat. ganti: {nomor: kaki baru}."""
        isi = [b if i not in (ganti or {}) or b is None else replace(b, kaki=ganti[i])
               for i, b in enumerate(self.isi)]
        isi = [b for b in isi if b is not None] + list(tambah)
        bentuk, f, vpp, offset = self.lembar.g
        g = (bentuk, frek or f, vpp * self.kali_g, offset * self.kali_g)
        catu = (self.lembar.catu if catu is None else catu) * self.kali_catu
        kunci = tuple(b.listrik for b in isi), g, catu
        if kunci not in self._ingat:
            self._ingat[kunci] = Rakitan(Papan(isi, Gelombang(*g), catu, 0.0, 0.0))
        return self._ingat[kunci]

    def beda(self, a, b, ohm, **keadaan):
        """Tegangan rata-rata yang dibaca alat dengan hambatan dalam ohm."""
        r = self.rakit((Bagian("R", (a, b), ohm),), **keadaan)
        return r._rata_rata(r.tegangan(a)) - r._rata_rata(r.tegangan(b))

    def vpp(self, titik, frek=None):
        v = self.rakit(frek=frek).tegangan(titik)
        return max(v) - min(v)


# --- Jenis pengukuran -----------------------------------------------------

_KALI_10 = ((10, "Sakelar probe-nya di ×1, tetapi menu Probe di osiloskop x10: hasilnya 10 kali "
                 "terlalu besar."),
            (0.1, "Sakelar probe-nya di ×10, tetapi menu Probe di osiloskop x1: hasilnya 10 kali "
                  "terlalu kecil."))
_VPP = _KALI_10 + (
    (0.5, "Itu tegangan puncak (Vp). Vpp dihitung dari lembah sampai puncak, jadi dua kalinya."),
    (2 ** -1.5, "Itu angka rms, seperti yang ditunjukkan ACV multimeter. Vpp = rms × 2,83."))
_WAKTU = ((2, "Hasilnya dua kali lipat. Periksa TIME/DIV, atau mungkin Anda mengukur dua bagian."),
          (0.5, "Hasilnya setengahnya. Periksa TIME/DIV dan hitung kotaknya lagi."),
          (10, "Hasilnya 10 kali terlalu besar. Periksa satuan TIME/DIV: ms atau µs."),
          (0.1, "Hasilnya 10 kali terlalu kecil. Periksa satuan TIME/DIV: ms atau µs."),
          (1000, "Tulis satuannya juga, misalnya 1 ms."))
_BARIS = {
    10: ((25, "Yang dibaca baris 0–250. Untuk DCV 10, baca baris 0–10."),
         (5, "Yang dibaca baris 0–50. Untuk DCV 10, baca baris 0–10.")),
    2.5: ((100, "Baris 0–250 benar, tetapi belum dikali 0,01."),
          (4, "Yang dibaca baris 0–10. Untuk DCV 2,5, baca baris 0–250 lalu kali 0,01."),
          (10, "Letak komanya bergeser. Baca baris 0–250, lalu kali 0,01.")),
}
_TERBALIK = (-1, "Hasilnya minus: kabel merah dan hitamnya tertukar.")


def dcv(kunci, nama, merah, hitam, batas=10, longgar=0.0, **keadaan):
    """Tegangan DC dengan multimeter, termasuk pengaruh hambatan dalamnya."""
    angka = f"{batas}".replace(".", ",")
    return Ukur(kunci, nama, "V", f"DCV {angka}. Merah di {_titik(merah)}, hitam di {_titik(hitam)}.",
                lambda s: s.beda(merah, hitam, OHM_PER_VOLT * batas, **keadaan),
                lambda x: TELITI_METER * batas, (*_BARIS[batas], _TERBALIK), longgar)


def _titik(nama):
    return {"+": "kutub + catu", "-": "GND"}.get(nama[0], nama)


def vpp(kunci, nama, kanal, titik, frek=None, acuan=None, longgar=0.0):
    """Vpp di layar osiloskop. acuan: Vpp yang dijaga di pembangkitnya dengan melihat CH1."""
    def hitung(s):
        x = s.vpp(titik, frek)
        return x * acuan * s.kali_g / s.vpp("GEN", frek) if acuan else x

    f = f" pada {satuan.tulis(frek, 'Hz')}" if frek else ""
    return Ukur(kunci, nama, "V", f"CH{kanal} di {titik}{f}. Hitung kotak dari lembah ke puncak.",
                hitung, lambda x: TELITI_LAYAR * abs(x) + 0.01, _VPP, longgar)


# --- Isi tiap lembar ------------------------------------------------------

def _arus_led(s):
    """Multimeter seri dengan R1. Di 25 mA hambatan dalamnya 10 ohm."""
    r1 = s.isi[0]
    if r1 is None:
        return 0.0
    r = s.rakit(ganti={0: ("+2", "A2")}, tambah=(Bagian("R", ("A2", "B2"), 10.0),))
    return (r._rata_rata(r.tegangan("A2")) - r._rata_rata(r.tegangan("B2"))) / 10


def _naik(bawah, atas):
    """Waktu di B2 dari satu bagian ke bagian lain saat naik. bawah 0: sejak tepi naiknya."""
    def hitung(s):
        r = s.rakit()
        v, w = r.tegangan("B2"), r.hasil.waktu
        lo, hi = min(v), max(v)
        if hi - lo < 1e-3:
            return 0.0
        penuh = s.lembar.g[2] * s.kali_g
        awal = v.index(lo)

        def saat(bagian):
            """Pertama kali melewati bagian ini dari tegangan pembangkit, sejak titik terendah."""
            for i in range(len(v) - 1):
                a, b = (awal + i) % (len(v) - 1), (awal + i) % (len(v) - 1) + 1
                if v[a] < bagian * penuh <= v[b]:
                    t = w[a] + (w[b] - w[a]) * (bagian * penuh - v[a]) / (v[b] - v[a])
                    return (t - w[awal]) % w[-1]
            return 0.0
        return saat(atas) - (saat(bawah) if bawah else 0.0)
    return hitung


def _puncak(s):
    return max(s.rakit().tegangan("B2"))


_KIRI = (("sumber", 40, 24, 156), ("kawat", 40, 24, 170, 24), ("kawat", 40, 156, 170, 156),
         ("gnd", 100, 156))
_KIRI_G = (("gen", 40, 40, 156), ("kawat", 40, 40, 60, 40), ("titik", 60, 40, "GEN"),
           ("gnd", 100, 156))
_PSU = "GPP-4323 CH1: {} V, batas arus 0,05 A. Nyalakan keluarannya setelah rangkaiannya diperiksa."
_GDS = "GDS-1022: probe ×10 di CH1 dan CH2, menu Probe x10. Klip hitam keduanya di GND."


DAFTAR = (
    Lembar(
        "pembagi", "Pembagi tegangan",
        "Membuktikan bahwa tegangan pada dua resistor seri dijumlah sama dengan tegangan catunya.",
        ("R1 1 kΩ (coklat hitam merah)", "R2 2,2 kΩ (merah merah merah)", "Papan rakit dan kabel"),
        (_PSU.format(9), "YX360TRF: DCV 10, jarum tepat di nol."),
        ("Pasang R1 dan R2 seperti skema. Keluaran catu masih mati.",
         "Nyalakan keluaran CH1. Arusnya di layar harus sekitar 3 mA.",
         "Ukur ketiga tegangan di tabel. Baca baris 0–10.",
         "Jumlahkan tegangan R1 dan R2, lalu bandingkan dengan tegangan catu."),
        (("R", "+2 B2", 1e3), ("R", "B2 -2", 2.2e3)),
        (Komponen("R1", 0, 0.05), Komponen("R2", 1, 0.05)),
        (dcv("vs", "Tegangan catu", "+2", "-2"), dcv("v1", "Tegangan R1", "+2", "B2"),
         dcv("v2", "Tegangan R2", "B2", "-2")),
        (*_KIRI, ("R", 170, 24, 170, 90, "R1  1 kΩ"), ("titik", 170, 90, "B2"),
         ("R", 170, 90, 170, 156, "R2  2,2 kΩ")),
        "Tegangan R1 dan R2 dijumlah sama dengan tegangan catu, dan resistor yang lebih besar "
        "mendapat bagian yang lebih besar.",
        "Berapa tegangan R2 jika R1 diganti 2,2 kΩ? Hitung dulu, lalu coba.",
        catu=9.0, meter=("B2", "-2")),
    Lembar(
        "led", "Arus dan resistor LED",
        "Mengukur arus LED dengan dua cara: langsung, dan dari tegangan resistornya.",
        ("R1 470 Ω (kuning ungu coklat)", "LED merah 5 mm, kaki panjang ke arah R1",
         "Papan rakit dan kabel"),
        (_PSU.format(9), "YX360TRF: batasnya mengikuti tabel. Matikan catu setiap memindah sakelar."),
        ("Pasang R1 dan LED seperti skema, lalu nyalakan keluaran CH1.",
         "Ukur tegangan R1 dan tegangan LED.",
         "Matikan catu. Lepas sambungan R1 ke LED, lalu sisipkan multimeter di DCA 25m: merah ke "
         "R1, hitam ke LED.",
         "Nyalakan catu dan baca arusnya. Matikan lagi, lalu kembalikan sakelar ke DCV.",
         "Hitung tegangan R1 ÷ 470 Ω. Hasilnya harus dekat dengan arus tadi."),
        (("R", "+2 B2", 470), ("L", "B2 -2", 0)),
        (Komponen("R1", 0, 0.05),),
        (dcv("v1", "Tegangan R1", "+2", "B2", longgar=0.2),
         dcv("vled", "Tegangan LED", "B2", "-2", 2.5, longgar=0.2),
         Ukur("arus", "Arus LED", "A", "DCA 25m, seri di antara R1 dan LED. Tulis misalnya 15 mA.",
              _arus_led, lambda x: TELITI_METER * 0.025,
              ((10, "Yang dibaca baris 0–250. Untuk DCA 25m, bagi 10."),
               (0.1, "Letak komanya bergeser: hasilnya 10 kali terlalu kecil."),
               (1000, "Satuannya mA. Tulis hasilnya dengan mA, misalnya 15 mA.")), 0.0005)),
        (*_KIRI, ("R", 170, 24, 170, 90, "R1  470 Ω"), ("titik", 170, 90, "B2"),
         ("LED", 170, 90, 170, 156, "LED")),
        "Tegangan LED tetap sekitar 2 V, dan sisa tegangan catu ditanggung resistor. Resistorlah "
        "yang menentukan arusnya.",
        "Resistor berapa yang membuat arusnya 5 mA?",
        catu=9.0, meter=("B2", "-2")),
    Lembar(
        "beban", "Alat ukur ikut membebani",
        "Melihat sendiri kapan multimeter mengubah tegangan yang sedang diukurnya.",
        ("R1 dan R2 100 kΩ (coklat hitam kuning)", "Papan rakit dan kabel"),
        (_PSU.format(9), "YX360TRF: DCV 10. Hambatan dalamnya 20 kΩ/V × 10 = 200 kΩ.",
         "GDS-1022: probe ×10 di CH1, menu Probe x10, kopling DC. Hambatannya 10 MΩ."),
        ("Pasang R1 dan R2 seperti skema, lalu nyalakan keluaran CH1.",
         "Ukur tegangan catu, lalu tegangan B2, dengan multimeter.",
         "Lepas multimeternya. Ukur B2 dengan osiloskop: garisnya naik berapa kotak?",
         "Pasang keduanya bersamaan. Garis di osiloskop turun saat multimeter menempel."),
        (("R", "+2 B2", 1e5), ("R", "B2 -2", 1e5)),
        (Komponen("R1", 0, 0.05), Komponen("R2", 1, 0.05)),
        (dcv("vs", "Tegangan catu", "+2", "-2"),
         dcv("meter", "B2 dengan multimeter", "B2", "-2"),
         Ukur("layar", "B2 dengan osiloskop", "V", "CH1 di B2, kopling DC. Kotak dari tanda 1▸ ke "
              "garisnya × VOLTS/DIV.", lambda s: s.beda("B2", "-2", OHM_PROBE),
              lambda x: TELITI_LAYAR * abs(x) + 0.05, _KALI_10)),
        (*_KIRI, ("R", 170, 24, 170, 90, "R1  100 kΩ"), ("titik", 170, 90, "B2"),
         ("R", 170, 90, 170, 156, "R2  100 kΩ")),
        "Multimeter 200 kΩ menurunkan B2 dari 4,5 V menjadi sekitar 3,6 V. Osiloskop hampir tidak "
        "membebani. Pada resistor kecil, bedanya tidak terlihat.",
        "Mengapa di lembar Pembagi tegangan pengaruh ini tidak terasa?",
        catu=9.0, probe=("B2", None), meter=("B2", "-2")),
    Lembar(
        "tapis", "Tapis RC lolos rendah",
        "Mencari frekuensi saat keluaran tapis tinggal 70% dari masukannya.",
        ("R1 1,5 kΩ (coklat hijau merah)", "C1 100 nF (tertulis 104)", "Papan rakit dan kabel"),
        ("SFG-2110: sinus, OFFSET ditekan, tanpa −20 dB.", _GDS),
        ("Pasang R1 dan C1 seperti skema. CH1 di GEN, CH2 di B2.",
         "Atur AMPL sampai CH1 tepat 5 Vpp. Ulangi setiap mengganti frekuensi.",
         "Ukur Vpp di CH2 pada 100 Hz, 1 kHz, dan 10 kHz.",
         "Putar frekuensi sampai CH2 tinggal 3,5 Vpp. Itulah frekuensi potongnya."),
        (("R", "GEN B2", 1500), ("C", "B2 -2", 1e-7)),
        (Komponen("R1", 0, 0.05), Komponen("C1", 1, 0.1)),
        (vpp("v100", "CH2 di 100 Hz", 2, "B2", 100.0, 5.0),
         vpp("v1k", "CH2 di 1 kHz", 2, "B2", 1000.0, 5.0),
         vpp("v10k", "CH2 di 10 kHz", 2, "B2", 10000.0, 5.0),
         Ukur("fc", "Frekuensi potong", "Hz", "Frekuensi saat CH2 3,5 Vpp dan CH1 tetap 5 Vpp.",
              lambda s: _potong(s), lambda x: 0.08 * x,
              ((2 * math.pi, "Itu 1 ÷ RC. Frekuensi potongnya 1 ÷ (2π × RC)."),
               (0.001, "Tulis satuannya juga, misalnya 1 kHz.")))),
        (*_KIRI_G, ("R", 60, 40, 190, 40, "R1  1,5 kΩ"), ("titik", 190, 40, "B2"),
         ("C", 190, 40, 190, 156, "C1  100 nF"), ("kawat", 40, 156, 190, 156)),
        "Frekuensi rendah lewat hampir utuh, frekuensi tinggi tertahan. Batasnya "
        "1 ÷ (2π × R × C), sekitar 1 kHz.",
        "Kapasitor berapa yang memindahkan batasnya ke 100 Hz?",
        g=("sinus", 1000.0, 5.0, 0.0), probe=("GEN", "B2")),
    Lembar(
        "waktu", "Tetapan waktu RC",
        "Mengukur berapa lama kapasitor terisi melalui resistor.",
        ("R1 10 kΩ (coklat hitam jingga)", "C1 100 nF (tertulis 104)", "Papan rakit dan kabel"),
        ("SFG-2110: kotak 100 Hz, 5 Vpp. Tarik OFFSET dan naikkan sampai gelombangnya dari 0 ke 5 V.",
         _GDS + " Kopling DC."),
        ("Pasang R1 dan C1 seperti skema. CH1 di GEN, CH2 di B2.",
         "Pastikan CH1 bergerak dari 0 V ke 5 V. Atur TIME/DIV ke 500 µs.",
         "Cari saat CH2 melewati 3,2 V (63% dari 5 V). Hitung waktunya sejak CH1 naik.",
         "Ukur juga waktu CH2 dari 0,5 V ke 4,5 V."),
        (("R", "GEN B2", 1e4), ("C", "B2 -2", 1e-7)),
        (Komponen("R1", 0, 0.05), Komponen("C1", 1, 0.1)),
        (Ukur("tau", "Waktu sampai 63%", "s", "CH2 dari tepi naik CH1 sampai 3,2 V. Tulis misalnya "
              "1 ms.", _naik(0, 0.632), lambda x: 0.05 * x + 5e-5, _WAKTU),
         Ukur("naik", "Waktu 10% ke 90%", "s", "CH2 dari 0,5 V ke 4,5 V. Pakai Cursor atau hitung "
              "kotaknya.", _naik(0.1, 0.9), lambda x: 0.05 * x + 5e-5, _WAKTU)),
        (*_KIRI_G, ("R", 60, 40, 190, 40, "R1  10 kΩ"), ("titik", 190, 40, "B2"),
         ("C", 190, 40, 190, 156, "C1  100 nF"), ("kawat", 40, 156, 190, 156)),
        "Setelah satu tetapan waktu (R × C = 1 ms) kapasitor terisi 63%. Waktu 10% ke 90% sekitar "
        "2,2 kalinya.",
        "Berapa lama sampai kapasitornya hampir penuh (99%)?",
        g=("kotak", 100.0, 5.0, 2.5), probe=("GEN", "B2")),
    Lembar(
        "penyearah", "Penyearah dan riaknya",
        "Mengubah AC menjadi DC dengan satu dioda, lalu mengukur riak yang tersisa.",
        ("D1 1N4148 atau 1N4007, gelang ke arah B2", "C1 10 µF 25 V, kaki minus ke GND",
         "R1 10 kΩ (coklat hitam jingga)", "Papan rakit dan kabel"),
        ("SFG-2110: sinus 50 Hz, atur AMPL sampai CH1 menunjukkan 10 Vpp.", _GDS,
         "YX360TRF: DCV 10."),
        ("Pasang seperti skema. Periksa lagi arah dioda dan kutub kapasitornya.",
         "CH1 di GEN, CH2 di B2, keduanya kopling DC. Ukur puncak CH2 dari tanda 2▸.",
         "Ganti kopling CH2 ke AC dan kecilkan VOLTS/DIV. Ukur Vpp riaknya.",
         "Lepas probe CH2, lalu ukur B2 dengan multimeter."),
        (("D", "GEN B2", 0), ("C", "B2 -2", 1e-5), ("R", "B2 -4", 1e4)),
        (Komponen("C1", 1, 0.2), Komponen("R1", 2, 0.05)),
        (Ukur("puncak", "Puncak di B2", "V", "CH2 di B2, kopling DC. Dari tanda 2▸ ke titik "
              "tertinggi.", _puncak, lambda x: TELITI_LAYAR * abs(x) + 0.05, _KALI_10, 0.15),
         Ukur("riak", "Riak Vpp di B2", "V", "CH2 di B2, kopling AC. Dari lembah ke puncak.",
              lambda s: s.vpp("B2"), lambda x: TELITI_LAYAR * abs(x) + 0.03, _VPP[:3]),
         dcv("rata", "Rata-rata di B2", "B2", "-2", longgar=0.15)),
        (*_KIRI_G, ("D", 60, 40, 170, 40, "D1"), ("titik", 170, 40, "B2"),
         ("tulis", 156, 86, "+"), ("C", 170, 40, 170, 156, "C1\n10 µF"), ("kawat", 170, 40, 250, 40),
         ("R", 250, 40, 250, 156, "R1\n10 kΩ"), ("kawat", 40, 156, 250, 156)),
        "Dioda memotong sekitar 0,6 V dari puncaknya, dan kapasitor menahan tegangan di antara dua "
        "puncak. Riaknya mengecil jika kapasitornya diperbesar.",
        "Apa yang terjadi pada riak jika frekuensinya 100 Hz?",
        g=("sinus", 50.0, 10.0, 0.0), probe=("GEN", "B2"), meter=("B2", "-2")),
    Lembar(
        "transistor", "Transistor sebagai sakelar",
        "Menyalakan LED dengan arus basis yang kecil, dan mengukur transistor saat hidup dan mati.",
        ("Q1 2N3904 (atau BC547, cek urutan kakinya)", "R1 470 Ω (kuning ungu coklat)",
         "R2 10 kΩ (coklat hitam jingga)", "LED merah 5 mm", "Papan rakit dan kabel"),
        (_PSU.format(9), "YX360TRF: batasnya mengikuti tabel."),
        ("Pasang seperti skema, dengan ujung R2 ke kutub +. LED menyala.",
         "Ukur tegangan basis (B2) dan kolektor (B3). Keduanya di bawah 1 V.",
         "Ukur tegangan R1 di DCV 10.",
         "Pindahkan ujung R2 dari kutub + ke GND. LED mati. Ukur lagi kolektor di DCV 10."),
        (("R", "+3 A3", 470), ("L", "A3 B3", 0), ("Q", "B2 B3 -3", 0), ("R", "+1 B2", 1e4)),
        (Komponen("R1", 0, 0.05), Komponen("R2", 3, 0.05)),
        (dcv("vbe", "Basis saat hidup", "B2", "-3", 2.5, longgar=0.08),
         dcv("vce", "Kolektor saat hidup", "B3", "-3", 2.5, longgar=0.12),
         dcv("vr", "Tegangan R1 saat hidup", "+3", "A3", longgar=0.25),
         dcv("mati", "Kolektor saat mati", "B3", "-3", longgar=0.3, ganti={3: ("-1", "B2")})),
        (("sumber", 40, 14, 166), ("kawat", 40, 14, 210, 14), ("kawat", 40, 166, 210, 166),
         ("gnd", 70, 166), ("R", 120, 14, 120, 118, "R2\n10 kΩ"), ("kawat", 120, 118, 178, 118),
         ("titik", 146, 118, "B2"), ("R", 210, 14, 210, 52, "R1  470 Ω"),
         ("titik", 210, 54, "<A3"), ("LED", 210, 52, 210, 92, "LED"), ("titik", 210, 90, "<B3"),
         ("NPN", 196, 118), ("kawat", 210, 144, 210, 166), ("tulis", 226, 122, "Q1")),
        "Arus basis di bawah 1 mA mengendalikan arus LED sekitar 15 mA. Saat hidup, kolektor hampir "
        "0 V: transistornya seperti sakelar yang tertutup.",
        "Berapa kali arus kolektor dibanding arus basisnya?",
        catu=9.0, meter=("B3", "-3")),
    Lembar(
        "zener", "Zener penahan tegangan",
        "Melihat tegangan keluaran yang tetap walaupun tegangan catunya berubah.",
        ("Z1 zener 5,1 V 0,5 W, gelang ke arah B2", "R1 470 Ω (kuning ungu coklat)",
         "Papan rakit dan kabel"),
        ("GPP-4323 CH1: mulai dari 4 V, batas arus 0,05 A.", "YX360TRF: DCV 10, merah di B2."),
        ("Pasang seperti skema. Gelang zenernya ke arah R1.",
         "Setel catu 4 V, nyalakan, lalu ukur B2.",
         "Naikkan catu ke 8 V, lalu 12 V. Ukur B2 setiap kali.",
         "Raba R1 sebentar di 12 V: hangat itu wajar, karena sisa tegangannya ada di sana."),
        (("R", "+2 B2", 470), ("Z", "-2 B2", 5.1)),
        (Komponen("R1", 0, 0.05), Komponen("Z1", 1, 0.05)),
        (dcv("v4", "B2 saat catu 4 V", "B2", "-2", longgar=0.15, catu=4.0),
         dcv("v8", "B2 saat catu 8 V", "B2", "-2", longgar=0.1, catu=8.0),
         dcv("v12", "B2 saat catu 12 V", "B2", "-2", longgar=0.1, catu=12.0)),
        (*_KIRI, ("R", 170, 24, 170, 90, "R1  470 Ω"), ("titik", 170, 90, "B2"),
         ("Z", 170, 156, 170, 90, "Z1  5,1 V")),
        "Di bawah 5,1 V zener belum bekerja. Di atasnya, tegangan B2 tetap dan kelebihannya "
        "ditanggung R1.",
        "Berapa arus zener saat catunya 12 V?",
        catu=8.0, meter=("B2", "-2"), catu_tulis="4, 8,\n12 V"),
)


def _potong(s):
    """Frekuensi saat keluarannya 1/√2 kali masukannya. 0 jika tidak pernah."""
    h = s.rakit().hitungan
    simpul = [h.nomor.get(h.akar(k)) for k in ("GEN", "B2")]

    def sisa(f):
        if None in simpul:
            return -1
        v = h.respon(f)
        masuk, keluar = (abs(v[k]) for k in simpul)
        return keluar / masuk - 0.7071 if masuk > 1e-9 else -1
    a, b = 1.0, 1e6
    if sisa(a) < 0 or sisa(b) > 0:
        return 0.0
    for _ in range(24):
        c = math.sqrt(a * b)
        a, b = (c, b) if sisa(c) > 0 else (a, c)
    return math.sqrt(a * b)


# --- Kesalahan yang mungkin terjadi --------------------------------------

def _ubah(nomor, fungsi):
    """Pengubah isi: komponen nomor sekian diganti fungsi(b), None berarti dilepas."""
    return lambda isi: [fungsi(b) if i == nomor else b for i, b in enumerate(isi)]


def _tukar(i, j):
    def ubah(isi):
        isi = list(isi)
        isi[i], isi[j] = replace(isi[i], nilai=isi[j].nilai), replace(isi[j], nilai=isi[i].nilai)
        return isi
    return ubah


def kesalahan(lembar):
    """[(penyebab, pilihan untuk Simulasi)] yang bisa dicoba pada lembar ini."""
    hasil = []
    isi, nama = _isi(*lembar.isi), {k.nomor: k.nama for k in lembar.komponen}
    for a, b in combinations([i for i, x in enumerate(isi) if x.jenis == "R"], 2):
        if isi[a].nilai != isi[b].nilai:
            hasil.append((f"{nama[a]} dan {nama[b]} tertukar.", {"ubah": _tukar(a, b)}))
    for i, b in enumerate(isi):
        n = nama.get(i, JENIS_NAMA.get(b.jenis, ""))
        if b.jenis in "RC":
            for kali, kata in ((10, "besar"), (0.1, "kecil")):
                hasil.append((
                    f"{n} 10 kali terlalu {kata}. "
                    + ("Baca lagi gelang pengalinya." if b.jenis == "R" else
                       "Baca lagi kode kapasitornya."),
                    {"ubah": _ubah(i, lambda b, k=kali: replace(b, nilai=b.nilai * k))}))
        if b.jenis in "DLZ":
            hasil.append((f"{n} terbalik arahnya.", {"ubah": _ubah(
                i, lambda b: replace(b, kaki=b.kaki[::-1]))}))
        if b.jenis == "Q":
            hasil.append(("Kaki kolektor dan emitor Q1 tertukar.", {"ubah": _ubah(
                i, lambda b: replace(b, kaki=(b.kaki[0], b.kaki[2], b.kaki[1])))}))
        hasil.append((f"{n} tidak tersambung. Periksa lubang dan kakinya.",
                      {"ubah": _ubah(i, lambda b: None)}))
    if lembar.catu:
        hasil.append(("Catunya belum keluar. Tekan On/Off di bawah CH1, dan periksa apakah batas "
                      "arusnya tercapai.", {"kali_catu": 0.0}))
    if lembar.bergenerator:
        hasil += [("Amplitudo pembangkitnya setengah dari yang diminta.", {"kali_g": 0.5}),
                  ("Amplitudo pembangkitnya dua kali dari yang diminta.", {"kali_g": 2.0})]
    return hasil + [(p, {"ubah": u}) for p, u in lembar.salah]


JENIS_NAMA = {"D": "D1", "L": "LED", "Z": "Z1", "Q": "Q1"}


# --- Membandingkan --------------------------------------------------------

@dataclass(frozen=True)
class Hasil:
    ukur: Ukur
    nilai: float              # hasil pengguna
    seharusnya: float
    wajar: tuple              # (dari, sampai)
    status: str               # "tepat", "hampir", atau "salah"
    pesan: str

    @property
    def selisih(self):
        """Dalam persen, atau None jika seharusnya terlalu dekat nol untuk dibandingkan."""
        if self.wajar[0] <= 0 <= self.wajar[1]:
            return None
        return 100 * (self.nilai - self.seharusnya) / abs(self.seharusnya)


@dataclass
class Perbandingan:
    hasil: list = field(default_factory=list)
    dugaan: list = field(default_factory=list)

    @property
    def status(self):
        semua = [h.status for h in self.hasil]
        return next((s for s in ("salah", "hampir") if s in semua), "tepat")


_INGAT = {}                                  # hitungan yang sudah pernah dilakukan


def _sekali(kunci, hitung):
    """Hasil hitung() untuk kunci ini, dihitung hanya saat pertama kali diminta."""
    if kunci not in _INGAT:
        if len(_INGAT) > 400:
            _INGAT.clear()
        _INGAT[kunci] = hitung()
    return _INGAT[kunci]


def _batas_wajar(lembar, bahan):
    """{kunci: (nilai seharusnya, lebar yang masih wajar)} dari toleransi dan ketelitian alat."""
    return _sekali((lembar.kunci, *sorted(bahan.items())), lambda: _hitung_wajar(lembar, bahan))


def _hitung_wajar(lembar, bahan):
    s = Simulasi(lembar, bahan)
    pokok = {u.kunci: u.hitung(s) for u in lembar.ukur}
    geser = {k: [] for k in pokok}
    lain = []
    for k in lembar.komponen:
        asli = s.isi[k.nomor].nilai
        t = TERUKUR if bahan.get(k.nama) else k.toleransi
        lain.append(Simulasi(lembar, {**bahan, k.nama: asli * (1 + t)}))
    if lembar.bergenerator:
        lain.append(Simulasi(lembar, bahan, kali_g=1.03))
    for x in lain:
        for u in lembar.ukur:
            geser[u.kunci].append(u.hitung(x) - pokok[u.kunci])
    return {u.kunci: (pokok[u.kunci], math.hypot(*geser[u.kunci]) + u.teliti(pokok[u.kunci])
                      + u.longgar) for u in lembar.ukur}


def bandingkan(lembar, nilai, bahan=None):
    """nilai: {kunci ukur: hasil alat asli}. bahan: {nama komponen: nilai terukur}, boleh kosong."""
    bahan = {k: v for k, v in (bahan or {}).items() if v}
    wajar, hasil = _batas_wajar(lembar, bahan), Perbandingan()
    for u in lembar.ukur:
        if u.kunci not in nilai:
            continue
        x, (benar, lebar) = nilai[u.kunci], wajar[u.kunci]
        jauh, batas = abs(x - benar) / lebar, [benar - lebar, benar + lebar]
        if benar >= 0:
            batas[0] = max(batas[0], 0.0)
        if jauh <= 1:
            status, pesan = "tepat", ""
        else:
            sebab = _salah_baca(u, x, benar, lebar)
            if sebab:
                status, pesan = "salah", sebab
            elif jauh <= 2:
                status, pesan = "hampir", "Sedikit di luar rentang wajar. Baca sekali lagi."
            else:
                status, pesan = "salah", "Jauh dari simulasi."
        hasil.hasil.append(Hasil(u, x, benar, tuple(batas), status, pesan))
    if hasil.status == "salah":
        hasil.dugaan = _dugaan(lembar, nilai, bahan, wajar)
    return hasil


def _salah_baca(u, x, benar, lebar):
    """Penyebab jika hasilnya tepat sekian kali dari seharusnya."""
    if abs(benar) <= lebar:
        return ""                            # terlalu dekat nol untuk ditebak
    calon = [(abs(x - benar * kali) / (abs(kali) * lebar), pesan) for kali, pesan in u.kali]
    jauh, pesan = min(calon, default=(9, ""))
    return pesan if jauh <= 1 else ""


def _dugaan(lembar, nilai, bahan, wajar):
    """Kesalahan pasang yang simulasinya menghasilkan angka seperti milik pengguna."""
    cocok = []
    for sebab, pilihan in kesalahan(lembar):
        kunci, buruk = (lembar.kunci, *sorted(bahan.items()), sebab), 0.0
        for u in lembar.ukur:
            if u.kunci not in nilai:
                continue
            x = _sekali((*kunci, u.kunci), lambda: u.hitung(_sekali(
                kunci, lambda: Simulasi(lembar, bahan, **pilihan))))
            benar, lebar = wajar[u.kunci]
            # Komponennya masih punya toleransi, jadi lebarnya mengikuti besar angkanya.
            lebar_x = max(u.teliti(x) + u.longgar,
                          lebar * max(abs(x / benar) if benar else 0, 0.05))
            buruk = max(buruk, abs(nilai[u.kunci] - x) / lebar_x)
            if buruk > 1.2:
                break
        else:
            cocok.append((buruk, sebab))
    cocok.sort(key=lambda c: c[0])
    return [sebab for _, sebab in cocok[:3]]
