"""Memilih apa yang ditawarkan di bagian atas beranda. Tidak bergantung pada Qt."""

from dataclasses import dataclass
from datetime import datetime

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
         "Oktober", "November", "Desember")


@dataclass(frozen=True)
class Ajakan:
    alat: str                 # kunci alat yang dibuka
    judul: str
    uraian: str
    tombol: str
    halaman: str = ""         # halaman alatnya, atau "" untuk melanjutkan pelajarannya


def salam(kini=None):
    """"Selamat malam. Minggu, 27 Desember"."""
    kini = kini or datetime.now()
    waktu = ("malam", "pagi", "siang", "sore", "malam")[
        sum(kini.hour >= j for j in (4, 11, 15, 18))]
    return f"Selamat {waktu}. {HARI[kini.weekday()]}, {kini.day} {BULAN[kini.month - 1]}"


def utama(semua):
    """semua: {kunci: ringkasan}, lihat Alat.ringkas. Alat yang terakhir dipelajari didahulukan."""
    calon = [(max(r["per_hari"], default=""), r["lulus"] / r["semua"], -i, k)
             for i, (k, r) in enumerate(semua.items()) if r["berikut"] and r["harian"] is not None]
    if calon:
        kunci = max(calon)[3]
        r = semua[kunci]
        return Ajakan(kunci, r["berikut"], f"{r['nama']}, pelajaran {r['lulus'] + 1} dari "
                      f"{r['semua']}", "Lanjutkan belajar" if r["lulus"] else "Mulai belajar")
    for kunci, r in semua.items():
        if r["berikut"]:
            return Ajakan(kunci, r["berikut"], f"Semua pelajaran selesai. {r['nama']}, proyek "
                          f"{r['lulus'] + 1} dari {r['semua']}", "Buka proyek")
    for kunci, r in semua.items():
        if r.get("kasus"):
            return Ajakan(kunci, f"Cari kerusakannya: {r['kasus']}", "Semua pelajaran dan proyek "
                          "selesai. Satu komponennya rusak, dan Anda yang menemukannya.",
                          "Buka kasus", "kasus")
    return Ajakan("lab", "Semua sudah selesai", "Ukur rangkaian sungguhan dengan lembar kerja di "
                  "Meja lab.", "Buka meja lab")


def harian(semua, dulukan=""):
    """Alat yang latihan hariannya belum dikerjakan, atau "" jika tidak ada."""
    belum = [k for k, r in semua.items() if r["harian"] is False and r["lulus"]]
    return dulukan if dulukan in belum else belum[0] if belum else ""
