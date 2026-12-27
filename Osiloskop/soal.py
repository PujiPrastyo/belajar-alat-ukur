"""Soal membaca layar: hitung kotaknya, lalu kalikan dengan skalanya."""

import random
from dataclasses import dataclass, field

import satuan
from osilo import VOLT_DIV, WAKTU_DIV
from sinyal import Gelombang, Pembangkit

JENIS = {"vpp": "Tegangan (Vpp)", "periode": "Periode", "frek": "Frekuensi",
         "dc": "Tegangan DC", "duty": "Duty cycle", "fase": "Beda fase"}
SATUAN = {"vpp": "V", "periode": "s", "frek": "Hz", "dc": "V", "duty": "%", "fase": "°"}
TANYA = {"vpp": "Berapa tegangan puncak ke puncak (Vpp)?",
         "periode": "Berapa periode gelombangnya?", "frek": "Berapa frekuensinya?",
         "dc": "Berapa tegangan DC-nya terhadap ground (tanda 1▸)?",
         "duty": "Berapa duty cycle-nya?",
         "fase": "Berapa derajat CH2 tertinggal dari CH1?"}
# Selisih yang masih dianggap tepat dan hampir, dalam kotak layar.
TEPAT, HAMPIR = 0.16, 0.4


@dataclass(frozen=True)
class Soal:
    jenis: str
    i_volt: int
    i_waktu: int
    tinggi: float       # tinggi gelombang, atau letak garis DC, dalam kotak
    lebar: float        # satu periode dalam kotak
    bentuk: str = "sinus"
    duty: float = 0.5
    fase: float = 0.0   # derajat CH2 tertinggal
    posisi: float = 0.0
    probe: int = 10

    @property
    def volt(self):
        return VOLT_DIV[self.i_volt] * self.probe

    @property
    def waktu(self):
        return WAKTU_DIV[self.i_waktu]

    @property
    def jawaban(self):
        return {"vpp": self.tinggi * self.volt, "dc": self.tinggi * self.volt,
                "periode": self.lebar * self.waktu, "frek": 1 / (self.lebar * self.waktu),
                "duty": 100 * self.duty, "fase": self.fase}[self.jenis]

    @property
    def satuan(self):
        return SATUAN[self.jenis]

    def pasang(self, o):
        """Menyiapkan osiloskop supaya menampilkan soal ini."""
        o.awal()
        o.sembunyi = True
        o.i_waktu = self.i_waktu
        f, vpp = 1 / (self.lebar * self.waktu), self.tinggi * self.volt
        if self.jenis == "dc":
            satu = Gelombang("sinus", 1000, 1e-6, vpp)
            o.level = vpp / 2
        else:
            satu = Gelombang(self.bentuk, f, vpp, duty=self.duty)
        sumber = Pembangkit(satu, Gelombang("sinus", f, vpp, fase=-self.fase))
        for i, k in enumerate(o.kanal):
            k.sambung, k.redam, k.probe, k.komp = (sumber, i), 10, self.probe, 0.0
            k.i_volt = self.i_volt
            k.nyala = i == 0 or self.jenis == "fase"
            k.posisi = self.posisi if self.jenis != "fase" else 0.0
        return sumber


def buat(jenis, mudah=True, acak=random):
    """mudah: tinggi dan lebarnya tepat di garis kotak."""
    if jenis == "campur":
        jenis = acak.choice(list(JENIS))
    langkah = 1.0 if mudah else 0.2

    def antara(a, b):
        return round(a + langkah * acak.randint(0, round((b - a) / langkah)), 2)

    i_volt = acak.randint(3, 9)       # 200 mV/div sampai 20 V/div dengan probe x10
    i_waktu = acak.randint(WAKTU_DIV.index(1e-6), WAKTU_DIV.index(1e-2))
    lebar, tinggi = antara(2, 5), antara(3 if mudah else 2, 7)
    bentuk = acak.choice(("sinus", "kotak", "segitiga"))
    if jenis == "dc":
        tinggi = antara(1, 6)
        return Soal(jenis, i_volt, i_waktu, tinggi, lebar, posisi=-3.0)
    if jenis == "duty":
        lebar = 5.0 if mudah else acak.choice((4.0, 5.0))
        duty = acak.choice([x / 5 for x in range(1, 5)] if mudah
                           else [x / 20 for x in range(3, 18)])
        return Soal(jenis, i_volt, i_waktu, 4.0, lebar, "kotak", duty)
    if jenis == "fase":
        lebar = acak.choice((4.0, 8.0)) if mudah else 8.0
        fase = acak.choice((45, 90, 135) if lebar == 8 else (90, 45))
        if not mudah:
            fase = acak.choice((27, 36, 45, 54, 63, 72, 81, 99, 108, 126))
        return Soal(jenis, i_volt, i_waktu, 6.0, lebar, fase=float(fase))
    if jenis == "vpp":
        lebar = antara(2, 4)
    return Soal(jenis, i_volt, i_waktu, tinggi, lebar, bentuk)


@dataclass(frozen=True)
class Hasil:
    status: str
    pesan: str
    kesalahan: str = field(default="")


KESALAHAN = {"skala": "Lupa mengalikan dengan skala", "setengah": "Vp tertukar dengan Vpp",
             "kebalikan": "Periode tertukar dengan frekuensi",
             "awalan": "Salah awalan satuan (m, µ, k)"}


def _ke_kotak(s, x):
    """Jawaban dinyatakan sebagai jumlah kotak di layar."""
    if s.jenis in ("vpp", "dc"):
        return x / s.volt
    if s.jenis == "periode":
        return x / s.waktu
    if s.jenis == "frek":
        return 1 / (x * s.waktu) if x > 0 else 1e9
    return x / (100 if s.jenis == "duty" else 360) * s.lebar


def _mirip(a, b):
    return abs(a - b) <= 0.05 * abs(b)


def periksa(s, x):
    selisih = abs(_ke_kotak(s, x) - _ke_kotak(s, s.jawaban))
    if selisih <= TEPAT:
        return Hasil("tepat", "Tepat!")
    benar = s.jawaban
    kotak = _ke_kotak(s, benar)
    if s.jenis in ("vpp", "dc", "periode") and _mirip(x, kotak):
        return Hasil("salah", "Itu jumlah kotaknya. Kalikan dulu dengan skalanya.", "skala")
    if s.jenis == "vpp" and _mirip(x, benar / 2):
        return Hasil("salah", "Itu dari tengah ke puncak (Vp). Vpp diukur dari puncak bawah ke "
                              "puncak atas.", "setengah")
    if s.jenis in ("periode", "frek") and x and _mirip(x, 1 / benar):
        return Hasil("salah", "Periode dan frekuensi tertukar. Frekuensi = 1 ÷ periode.",
                     "kebalikan")
    if x and any(_mirip(abs(x) * 10 ** p, benar) for p in (-9, -6, -3, 3, 6, 9)):
        return Hasil("salah", "Angkanya benar, tetapi awalan satuannya salah. Tulis misalnya "
                              "250 us atau 2 kHz.", "awalan")
    if selisih <= HAMPIR:
        return Hasil("hampir", "Hampir. Hitung lagi garis kecilnya: satu garis = 0,2 kotak.")
    return Hasil("salah", "Belum tepat. Lihat cara membacanya di bawah.")


def jelaskan(s):
    def angka(x):
        return f"{x:g}".replace(".", ",")

    v, t = satuan.tulis(s.volt, "V"), satuan.tulis(s.waktu, "s")
    if s.jenis == "vpp":
        return (f"1. Tinggi dari bawah ke atas: {angka(s.tinggi)} kotak.\n"
                f"2. Skala CH1: {v} per kotak.\n"
                f"3. {angka(s.tinggi)} × {v} = {satuan.tulis(s.jawaban, 'V')}")
    if s.jenis == "dc":
        return (f"1. Tanda 1▸ di kiri adalah 0 V.\n"
                f"2. Garisnya {angka(s.tinggi)} kotak di atas tanda itu.\n"
                f"3. {angka(s.tinggi)} × {v} = {satuan.tulis(s.jawaban, 'V')}")
    if s.jenis in ("periode", "frek"):
        teks = (f"1. Satu gelombang penuh: {angka(s.lebar)} kotak.\n"
                f"2. Skala waktu: {t} per kotak.\n"
                f"3. Periode = {angka(s.lebar)} × {t} = {satuan.tulis(s.lebar * s.waktu, 's')}")
        if s.jenis == "frek":
            teks += f"\n4. Frekuensi = 1 ÷ periode = {satuan.tulis(s.jawaban, 'Hz')}"
        return teks
    if s.jenis == "duty":
        return (f"1. Satu periode: {angka(s.lebar)} kotak.\n"
                f"2. Bagian atasnya: {angka(round(s.lebar * s.duty, 2))} kotak.\n"
                f"3. {angka(round(s.lebar * s.duty, 2))} ÷ {angka(s.lebar)} = "
                f"{angka(round(s.jawaban, 1))}%")
    geser = round(s.lebar * s.fase / 360, 2)
    return (f"1. Satu periode: {angka(s.lebar)} kotak = 360°.\n"
            f"2. CH2 terlambat {angka(geser)} kotak.\n"
            f"3. {angka(geser)} ÷ {angka(s.lebar)} × 360° = {angka(s.fase)}°")
