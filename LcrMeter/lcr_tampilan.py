"""Tampilan utama DE-5000: LCR meter di kiri, panel di kanan."""

import lcr_pelajaran
import lcr_ringkasan
from alat_lcr import MejaLcr
from lcr_halaman import (BebasLcr, HalamanUkur, HarianLcr, KasusLcrMeter, KemajuanLcr, KenaliLcr,
                         LembarLcr, MisiLcr, PelajaranLcr, PraktikLcr, UjianLcr)
from lcr_komponen import SEMUA
from tampilan import Aplikasi as AplikasiOsiloskop


class Aplikasi(AplikasiOsiloskop):
    KELOMPOK = [
        ("Belajar", [("pelajaran", "Pelajaran", PelajaranLcr), ("harian", "Harian", HarianLcr),
                     ("kemajuan", "Kemajuan", KemajuanLcr)]),
        ("Latihan", [("ukur", "Ukur", HalamanUkur), ("praktik", "Praktik", PraktikLcr),
                     ("kenali", "Kenali", KenaliLcr), ("ujian", "Ujian", UjianLcr)]),
        ("Rangkaian", [("kasus", "Kasus", KasusLcrMeter)]),
        ("Alat", [("bebas", "Coba bebas", BebasLcr)]),
        ("Alat asli", [("misi", "Misi", MisiLcr), ("lembar", "Lembar", LembarLcr)]),
    ]
    JUDUL, PDF = "Belajar LCR Meter DE-5000", "Ringkasan DE-5000.pdf"
    PELAJARAN = lcr_pelajaran.DAFTAR
    TANPA_TAB = ()
    LATIH = "ukur"
    simpan_pdf = staticmethod(lcr_ringkasan.simpan)

    def _buat_alat(self):
        alat = MejaLcr()
        alat.awal(komponen=SEMUA["c104"])
        return alat

    def _sambungkan(self):
        pass
