"""Memilih apa yang ditawarkan di panggung beranda. Tidak bergantung pada Qt."""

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


def untuk(kunci, r):
    """Langkah berikutnya di satu alat. r: ringkasannya, lihat Alat.ringkas."""
    lab = r["harian"] is None                # Meja lab: proyek dan kasus, bukan pelajaran
    if r["berikut"]:
        urutan = f"{r['lulus'] + 1} dari {r['semua']}"
        if lab:
            return Ajakan(kunci, r["berikut"], f"Proyek {urutan}", "Buka proyek")
        return Ajakan(kunci, r["berikut"], f"Pelajaran {urutan}",
                      "Lanjutkan belajar" if r["lulus"] else "Mulai belajar")
    if r.get("kasus"):
        return Ajakan(kunci, f"Cari kerusakannya: {r['kasus']}", "Semua proyek selesai. Satu "
                      "komponennya rusak, dan Anda yang menemukannya.", "Buka kasus", "kasus")
    if lab:
        return Ajakan(kunci, "Semua sudah selesai", "Ukur rangkaian sungguhan dengan lembar kerja.",
                      "Buka lembar kerja", "lembar")
    return Ajakan(kunci, "Semua pelajaran lulus", "Latihan harian menjaganya tetap diingat.",
                  "Buka pelajaran")


def utama(semua):
    """semua: {kunci: ringkasan}. Alat yang terakhir dipelajari didahulukan, Meja lab terakhir."""
    calon = [(max(r["per_hari"], default=""), r["lulus"] / r["semua"], -i, k)
             for i, (k, r) in enumerate(semua.items()) if r["berikut"] and r["harian"] is not None]
    kunci = max(calon)[3] if calon else next(
        (k for k, r in semua.items() if r["harian"] is None), next(iter(semua)))
    return untuk(kunci, semua[kunci])
