"""Lembar kerja untuk satu alat asli: yang diukur, yang wajar, dan penyebab hasil yang meleset.

Dipakai semua alat kecuali multimeter. Lembar Meja lab, yang memakai papan rakit, ada di Lab/lembar.py.
"""

from dataclasses import dataclass
from datetime import date
from typing import Callable

import satuan


@dataclass(frozen=True)
class Isian:
    """Keterangan barang milik pengguna, misalnya nilai yang tertulis di kapasitornya."""
    kunci: str
    nama: str
    satuan: str
    bawaan: float


@dataclass(frozen=True)
class Ukur:
    kunci: str                # disimpan di berkas kemajuan, jangan diubah
    nama: str
    satuan: str
    cara: str
    harap: Callable           # ({kunci: angka}) -> (seharusnya, paling kecil, paling besar) atau None
    kali: tuple = ()          # (pengali, penyebabnya): salah baca yang sering terjadi
    kecil: str = "Terlalu kecil. Ukur sekali lagi, dan periksa satuannya."
    besar: str = "Terlalu besar. Ukur sekali lagi, dan periksa satuannya."


@dataclass(frozen=True)
class Lembar:
    kunci: str                # disimpan di berkas kemajuan, jangan diubah
    judul: str
    tujuan: str
    bahan: tuple
    langkah: tuple
    isian: tuple
    ukur: tuple
    arti: str                 # kesimpulan jika semuanya cocok
    tanya: str
    kode: str = ""            # program Arduino yang dipakai


@dataclass(frozen=True)
class Hasil:
    ukur: Ukur
    nilai: float
    wajar: tuple              # (seharusnya, paling kecil, paling besar) atau None: hanya dicatat
    status: str
    pesan: str = ""


def tulis(x, satu):
    """Angka dengan satuannya. Yang tanpa satuan, seperti D dan Q, tidak diberi awalan."""
    if satu in ("", "%"):
        return f"{x:.3g}{satu}".replace(".", ",").replace("-", "−")
    return satuan.tulis(x, satu, 4)


def persen(nilai, p):
    """Ukur.harap: nilai (fungsi dari isian) dengan p persen yang masih wajar."""
    return lambda x: (nilai(x), nilai(x) * (1 - p / 100), nilai(x) * (1 + p / 100))


def bandingkan(lembar, isian, ukur):
    """[Hasil] untuk yang sudah diukur. isian dan ukur: {kunci: angka}"""
    semua = {**{i.kunci: i.bawaan for i in lembar.isian}, **isian, **ukur}
    return [_nilai(u, ukur[u.kunci], u.harap(semua)) for u in lembar.ukur if u.kunci in ukur]


def _nilai(u, x, wajar):
    if wajar is None:
        return Hasil(u, x, None, "", "Dicatat. Dipakai untuk menghitung yang lain.")
    benar, kecil, besar = wajar
    if kecil <= x <= besar:
        return Hasil(u, x, wajar, "tepat")
    for kali, pesan in u.kali:
        if min(kecil * kali, besar * kali) <= x <= max(kecil * kali, besar * kali):
            return Hasil(u, x, wajar, "hampir", pesan)
    longgar = (besar - kecil) / 2
    status = "hampir" if kecil - longgar <= x <= besar + longgar else "salah"
    return Hasil(u, x, wajar, status, u.kecil if x < kecil else u.besar)


def status(hasil):
    urut = [h.status for h in hasil]
    return "salah" if "salah" in urut else "hampir" if "hampir" in urut else "tepat"


def simpanan(lembar, isian, ukur, hasil):
    """Yang disimpan di berkas kemajuan."""
    return {"tanggal": date.today().isoformat(), "ukur": ukur, "bahan": isian,
            "lengkap": len(ukur) == len(lembar.ukur) and status(hasil) != "salah"}


# Salah awalan satuan, berlaku untuk hampir semua pengukuran.
SERIBU = ((1000, "Hasilnya 1000 kali terlalu besar. Periksa awalan satuannya."),
          (0.001, "Hasilnya 1000 kali terlalu kecil. Periksa awalan satuannya."))
