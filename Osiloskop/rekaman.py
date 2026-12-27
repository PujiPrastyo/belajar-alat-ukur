"""Membaca berkas CSV dari osiloskop asli dan memutarnya lagi di simulator.

Susunan berkas GDS-1022 tidak tertulis di buku manualnya, jadi pembaca ini mencari kolom menurut
namanya. Yang tertulis di manual: satu kotak berisi 25 titik, mendatar maupun tegak. Manual
pemrograman seri GDS-1000B menulis tegangan = angka / 25 x Vertical Scale.
"""

import math
import re
from dataclasses import dataclass, field

import satuan
from sinyal import Sumber

PER_KOTAK = 25
PALING_BANYAK = 200_000        # titik per kanal


class CsvSalah(ValueError):
    """Berkasnya tidak bisa dibaca sebagai gelombang. Pesannya untuk ditampilkan."""


@dataclass
class Kanal:
    nama: str
    volt: list
    dt: float                  # detik, None jika tidak tertulis di berkas
    volt_div: float = None
    waktu_div: float = None
    kode: bool = False         # angkanya kode 25 per kotak, bukan volt
    catatan: list = field(default_factory=list)


def _angka(teks):
    """Angka dari satu sel, atau None. Menerima '1.2E-03', '1,2', dan '500us'."""
    teks = teks.strip().strip('"')
    cocok = re.fullmatch(r"([-+]?\d*[.,]?\d+(?:[eE][-+]?\d+)?|[-+]?\d+[.,])\s*"
                         r"([GMkmuµnp]?)(?:[VvSs]|Hz|Sa/s)?", teks)
    if not cocok:
        return None
    kali = {"": 1, "G": 1e9, "M": 1e6, "k": 1e3, "m": 1e-3, "u": 1e-6, "µ": 1e-6, "n": 1e-9,
            "p": 1e-12}[cocok.group(2)]
    return float(cocok.group(1).replace(",", ".")) * kali


def _pecah(teks):
    baris = [b for b in teks.replace("\r\n", "\n").replace("\r", "\n").split("\n") if b.strip()]
    if not baris:
        raise CsvSalah("Berkasnya kosong.")
    jumlah = {p: sum(p in b for b in baris) for p in ";\t,"}
    pemisah = next((p for p in ";\t," if jumlah[p] > len(baris) / 2), None)
    return [b.split(pemisah) if pemisah else [b] for b in baris]


def baca(teks):
    """Daftar Kanal dari isi sebuah berkas CSV."""
    baris = _pecah(teks)
    awal = next((i for i, b in enumerate(baris) if "waveform data" in ",".join(b).lower()), None)
    kanal = _berkepala(baris, awal) if awal is not None else _tabel(baris)
    kanal = [k for k in kanal if len(k.volt) >= 20]
    if not kanal:
        raise CsvSalah("Tidak ada data gelombang di berkas ini. Pilih berkas CSV hasil Save "
                       "Waveform atau Save All.")
    return kanal[:3]


def _berkepala(baris, awal):
    """Kepala 'nama, nilai' berpasangan, lalu 'Waveform Data', lalu angka-angkanya."""
    kepala = {}
    for b in baris[:awal]:
        for j in range(0, len(b) - 1, 2):
            if b[j].strip():
                kepala.setdefault(j, {})[b[j].strip().lower()] = b[j + 1].strip()
    hasil = []
    data = [[_angka(x) for x in b] for b in baris[awal + 1:]]
    # Baris 'Waveform Data' kadang langsung memuat angka pertama.
    pertama = [_angka(x) for x in baris[awal]]
    if any(x is not None for x in pertama):
        data.insert(0, pertama)
    if len(data) < 20 and data and max(map(len, data)) > 20:     # datanya mendatar
        data = [[x] for b in data for x in b if x is not None]
    for j, h in sorted(kepala.items()):
        kiri = [b[j] if j < len(b) else None for b in data]
        kanan = [b[j + 1] if j + 1 < len(b) else None for b in data]
        berpasangan = sum(x is not None and y is not None
                          for x, y in zip(kiri, kanan)) > len(data) / 2
        volt = [x for x in (kanan if berpasangan else kiri) if x is not None]
        if not volt:
            continue
        nama = next((h[n] for n in ("source", "channel") if h.get(n)), "") or f"CH{j // 2 + 1}"
        k = Kanal(nama, volt[:PALING_BANYAK], None, _angka(h.get("vertical scale", "")),
                  _angka(h.get("horizontal scale", "")))
        jarak = _angka(h.get("sampling period", ""))
        if berpasangan:
            w = [x for x in kiri if x is not None]
            jarak = (w[-1] - w[0]) / (len(w) - 1)
        _lengkapi(k, jarak)
        letak = _angka(h.get("vertical position", ""))
        if k.kode and letak and h.get("format", "") != "1.0B":
            k.volt = [v - letak for v in k.volt]
            k.catatan.append("0 V dihitung dari Vertical Position di berkas.")
        hasil.append(k)
    return hasil


def _tabel(baris):
    """Tabel biasa: mungkin berjudul, kolom pertamanya mungkin waktu."""
    judul = []
    while baris and sum(_angka(x) is not None for x in baris[0]) < max(1, len(baris[0]) / 2):
        judul = [x.strip().strip('"') for x in baris.pop(0)]
    data = [[_angka(x) for x in b] for b in baris]
    lebar = max(map(len, data), default=0)
    kolom = [[b[j] for b in data if j < len(b) and b[j] is not None] for j in range(lebar)]
    kolom = [(judul[j] if j < len(judul) else "", k) for j, k in enumerate(kolom)
             if len(k) > len(data) / 2]
    jarak = None
    if len(kolom) > 1:
        w = kolom[0][1]
        langkah = (w[-1] - w[0]) / max(len(w) - 1, 1)
        if langkah > 0 and all(abs(b - a - langkah) < 0.5 * langkah for a, b in zip(w, w[1:])):
            jarak = langkah
            kolom = kolom[1:]
            if jarak >= 0.5:           # kolom pertamanya nomor urut, bukan waktu
                jarak = None
    hasil = []
    for i, (nama, isi) in enumerate(kolom):
        nama = re.sub(r"\s*\(.*\)", "", nama) or f"CH{i + 1}"
        k = Kanal(nama, isi[:PALING_BANYAK], None)
        _lengkapi(k, jarak, "(v" in "".join(judul).lower())
        hasil.append(k)
    return hasil


def _lengkapi(k, jarak, sudah_volt=False):
    """Mengubah kode menjadi volt dan mencari jarak antar titik."""
    if not sudah_volt and all(float(v).is_integer() for v in k.volt) and max(map(abs, k.volt)) <= 32768:
        k.kode = True
        if k.volt_div:
            k.volt = [v / PER_KOTAK * k.volt_div for v in k.volt]
    if jarak:
        k.dt = jarak
    elif k.waktu_div:
        k.dt = k.waktu_div / PER_KOTAK
        k.catatan.append("Jarak waktu dihitung dari 25 titik per kotak.")


def kurang(kanal):
    """Yang belum diketahui dari berkas: 'volt', 'waktu', keduanya, atau kosong."""
    hasil = []
    if any(k.kode and not k.volt_div for k in kanal):
        hasil.append("volt")
    if any(not k.dt for k in kanal):
        hasil.append("waktu")
    return hasil


def isi_kurang(kanal, volt_div=None, waktu_div=None):
    """Melengkapi dengan angka yang dibaca pengguna di layar alatnya."""
    for k in kanal:
        if volt_div and k.kode and not k.volt_div:
            k.volt_div = volt_div
            k.volt = [v / PER_KOTAK * volt_div for v in k.volt]
        if waktu_div and not k.dt:
            k.waktu_div, k.dt = waktu_div, waktu_div / PER_KOTAK


def frekuensi(volt, dt):
    """(frekuensi, titik awal, titik akhir) dari siklus penuh, atau None jika tidak berulang."""
    lo, hi = min(volt), max(volt)
    if hi - lo <= 0:
        return None
    atas, bawah = lo + 0.6 * (hi - lo), lo + 0.4 * (hi - lo)
    tengah, naik, siap = (lo + hi) / 2, [], False
    for i, v in enumerate(volt):
        if v < bawah:
            siap = True
        elif siap and v > atas:
            j = i
            while j > 0 and volt[j - 1] >= tengah:
                j -= 1
            a, b = volt[j - 1], volt[j]
            naik.append(j - 1 + (tengah - a) / (b - a) if b != a else float(j))
            siap = False
    if len(naik) < 2:
        return None
    jarak = [b - a for a, b in zip(naik, naik[1:])]
    rata = sum(jarak) / len(jarak)
    if any(abs(x - rata) > 0.3 * rata for x in jarak):
        return None
    return 1 / (rata * dt), naik[0], naik[-1]


class Rekaman(Sumber):
    """Gelombang dari berkas, diputar berulang supaya bisa diukur dengan kenop."""
    tanpa_layar = True
    keterangan = "Rekaman dari osiloskop asli."

    def __init__(self, nama, kanal):
        self.nama, self.kanal = nama, kanal
        self.titik = tuple(k.nama for k in kanal) if len(kanal) > 1 else (kanal[0].nama, "–")
        self.derau = (0.0,) * len(self.titik)
        self.hambatan = (0.0,) * len(self.titik)
        self._potong = []
        for k in kanal:
            f = frekuensi(k.volt, k.dt)
            a, b = (f[1], f[2]) if f else (0.0, len(k.volt) - 1.0)
            self._potong.append((f[0] if f else None, a, b - a))

    def _data(self, k):
        return self.kanal[k] if k < len(self.kanal) else None

    def volt(self, k, t, tr=0.0):
        d = self._data(k)
        if d is None:
            return 0.0
        _, awal, panjang = self._potong[k]
        x = awal + (t / d.dt) % panjang
        i = min(int(x), len(d.volt) - 2)
        return d.volt[i] + (d.volt[i + 1] - d.volt[i]) * (x - i)

    def rata(self, k):
        d = self._data(k)
        if d is None:
            return 0.0
        _, awal, panjang = self._potong[k]
        isi = d.volt[int(awal):int(awal + panjang) + 1]
        return sum(isi) / len(isi)

    def frekuensi(self, k):
        return self._potong[k][0] if k < len(self.kanal) else None

    def pita(self, k):
        d = self._data(k)
        if d is None:
            return 1000.0, 1000.0
        f = self._potong[k][0] or 1 / (self._potong[k][2] * d.dt)
        return f, max(f, min(20 * f, 1 / (4 * d.dt)))

    def ringkas(self, k):
        """Kalimat hasil ukur kanal nomor k."""
        v = self.kanal[k].volt
        f = self.frekuensi(k)
        return (f"{self.kanal[k].nama}: {satuan.tulis(max(v) - min(v), 'V')}pp, rata-rata "
                f"{satuan.tulis(self.rata(k), 'V')}, "
                + (satuan.tulis(f, "Hz") if f else "tidak berulang") + ".")
