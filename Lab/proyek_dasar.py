"""Kerangka proyek terpandu: langkah, pemeriksaan keadaan alat, dan penilaian jawaban."""

import math
from dataclasses import dataclass
from typing import Callable

import rakitan
import satuan
from osilo import BELUM_NYALA
from rangkaian import Bagian, Papan

_E12 = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)


@dataclass(frozen=True)
class Langkah:
    judul: str
    uraian: str
    cara: str
    cek: Callable             # (meja) -> yang masih kurang, atau ""
    lihat: str = "papan"      # tampilan yang dibuka: papan, sfg, psu, atau kurva
    meter: bool = False       # multimeter diperlihatkan
    dengar: bool = False      # tombol mendengarkan diperlihatkan
    tanya: str = ""
    satuan: str = ""
    jawaban: Callable = None  # (meja) -> angka yang benar
    terima: Callable = None   # (jawaban, meja) -> "" atau alasan; menggantikan toleransi
    toleransi: float = 0.1
    ubah: Callable = None     # (meja, jawaban): mengubah papan setelah langkah ini benar
    setelah: str = ""         # keterangan setelah benar
    catat: str = ""           # nama besaran di laporan


@dataclass(frozen=True)
class Proyek:
    kunci: str                # disimpan di lab.json, jangan diubah
    judul: str
    tujuan: str
    alat: str
    isi: tuple                # komponen awal di papan
    langkah: tuple
    kesimpulan: Callable      # ({nama besaran: angka jawaban}) -> daftar kalimat

    def papan(self):
        return Papan(rakitan._isi(*self.isi), catu=0.0)


# --- Pemeriksaan ---------------------------------------------------------

def _dekat(x, sasaran, toleransi):
    return abs(x - sasaran) <= toleransi * max(abs(sasaran), 1e-9)


def _tulis(x, satu):
    return satuan.tulis(x, satu)


def cek_psu(volt, batas, nyala=True, atas=None):
    """CH1: tegangan, batas arus paling besar, dan keluarannya."""
    def cek(m):
        k = m.psu.kanal[1]
        if m.psu.rangkai or k.load:
            return "Kembalikan CH1 ke mode biasa: matikan Series, Parallel, atau Load."
        if not _dekat(k.v, volt, 0.02):
            return f"Vset CH1 masih {_tulis(k.v, 'V')}, seharusnya {_tulis(volt, 'V')}."
        if k.i > batas * 1.01:
            return f"Batas arusnya masih {_tulis(k.i, 'A')}. Setel {_tulis(batas, 'A')}."
        if atas and k.i < atas:
            return f"Batas arusnya terlalu kecil. Setel {_tulis(batas, 'A')}."
        if nyala and not k.keluar:
            return "Keluaran CH1 belum menyala. Tekan On/Off di bawah CH1."
        return "Matikan dulu keluaran CH1." if not nyala and k.keluar else ""
    return cek


def cek_sfg(frek, bawah, atas, modus=""):
    """Sinus di frekuensi tertentu dengan Vpp di antara dua batas."""
    def cek(m):
        s = m.sfg
        if not s.nyala:
            return "SFG-2110 masih mati. Tekan POWER."
        if s.modus != modus:
            return ("Matikan SWEEP, AM, atau FM dulu." if not modus else
                    "AM belum menyala. Tekan SHIFT, lalu titik (.).")
        if s.bentuk != "sinus":
            return "Bentuknya belum sinus. Tekan WAVE."
        if not _dekat(s.frek, frek, 0.02):
            return f"Frekuensinya {_tulis(s.frek, 'Hz')}, seharusnya {_tulis(frek, 'Hz')}."
        if not bawah <= s.vpp <= atas:
            return (f"Amplitudonya {_tulis(s.vpp, 'V')}pp. Putar AMPL sampai antara "
                    f"{_tulis(bawah, 'V')} dan {_tulis(atas, 'V')}.")
        if abs(s.offset_volt) > 0.05:
            return "Tekan kenop OFFSET ke dalam supaya offset-nya nol."
        return ""
    return cek


def cek_probe(ch1, ch2=None):
    """Probe di titik yang benar dan gelombangnya terlihat wajar di layar."""
    def cek(m):
        if not m.o.siap:
            return BELUM_NYALA
        for i, titik in enumerate((ch1, ch2)):
            if titik is None:
                continue
            tempat = m.tempat[i]
            if not isinstance(tempat, int) or m.r.simpul[tempat] != m.r.simpul[
                    m.r.titik.index(titik)]:
                return f"Pasang probe CH{i + 1} di {titik}."
            if not m.o.kanal[i].nyala:
                return f"Nyalakan CH{i + 1} dengan menekan tombol CH{i + 1}."
        return ""
    return cek


_JARUM = {
    "lebih": "Jarumnya mentok. Pilih batas ukur yang lebih besar.",
    "terbalik": "Jarumnya bergerak ke kiri. Tukar kabel merah dan hitamnya.",
    "sekring": "Sekring multimeternya putus. Klik multimeternya untuk mengganti sekringnya.",
}


def cek_meter(merah, hitam, mode="DCV"):
    def cek(m):
        t = m.meter_lab.titik
        if t["merah"] is None or t["hitam"] is None:
            return f"Seret kabel merah ke {merah} dan kabel hitam ke {hitam}."
        if m.meter_lab.mode != mode:
            return f"Klik batas ukur di multimeternya, lalu pilih {mode}."
        if not _sama(m, t["merah"], merah) or not _sama(m, t["hitam"], hitam):
            return f"Kabel merah di {merah}, kabel hitam di {hitam}."
        return _JARUM.get(m.meter_lab.bacaan(m.r).kode, "")
    return cek


def _sama(m, a, b):
    """Dua lubang yang terhubung menunjuk simpul yang sama."""
    from rangkaian import _rel
    h = m.r.hitungan
    return h.akar(_rel(a)) == h.akar(_rel(b))


def semua(*cek):
    return lambda m: next(filter(None, (c(m) for c in cek)), "")


def _vpp(m, titik):
    v = m.r.tegangan(titik)
    return max(v) - min(v)


def ganti(jenis, kaki, nilai):
    """Mengganti komponen di kaki yang sama, atau menambahkannya."""
    kaki = tuple(kaki.split())

    def ubah(m, jawab):
        x = nilai(jawab) if callable(nilai) else nilai
        isi = m.r.papan.bagian
        isi[:] = [b for b in isi if b.kaki != kaki] + [Bagian(jenis, kaki, x)]
    return ubah


def e12(ohm):
    """Nilai resistor standar terdekat."""
    k = 10 ** math.floor(math.log10(ohm))
    return min((x * k * y for x in _E12 for y in (1, 10)), key=lambda x: abs(math.log(x / ohm)))


# --- Penilaian ----------------------------------------------------------

def periksa(langkah, m, jawab):
    """(status, pesan, jawaban yang benar). jawab: angka, atau None."""
    kurang = langkah.cek(m)
    if kurang:
        return "", kurang, None
    if not langkah.tanya:
        return "tepat", langkah.setelah or "Benar.", None
    benar = langkah.jawaban(m)
    if langkah.terima:
        alasan = langkah.terima(jawab, m)
        return ("salah", alasan, benar) if alasan else ("tepat", langkah.setelah, benar)
    if _dekat(abs(jawab), abs(benar), langkah.toleransi):
        return "tepat", f"Benar. {langkah.setelah}", benar
    for kali in (1e-6, 1e-3, 1e3, 1e6):
        if _dekat(abs(jawab) * kali, abs(benar), langkah.toleransi):
            return "salah", "Angkanya benar, tetapi satuannya keliru.", benar
    return "salah", "Belum tepat. Baca sekali lagi.", benar
