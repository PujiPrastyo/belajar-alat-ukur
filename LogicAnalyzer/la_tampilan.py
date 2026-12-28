"""Tampilan utama logic analyzer: PulseView dan papan uji di kiri, panel di kanan."""

import la_pelajaran
import la_ringkasan
from alat_la import MejaLogika
from la_halaman import (BebasLa, HalamanBaca, HarianLa, KasusLogika, KemajuanLa, KenaliLa, LembarLa,
                        MisiLa,
                        PelajaranLa, PraktikLa, RekamanLa, UjianLa, contoh_uart)
from tampilan import Aplikasi as AplikasiOsiloskop


class Aplikasi(AplikasiOsiloskop):
    KELOMPOK = [
        ("Belajar", [("pelajaran", "Pelajaran", PelajaranLa), ("harian", "Harian", HarianLa),
                     ("kemajuan", "Kemajuan", KemajuanLa)]),
        ("Latihan", [("baca", "Baca", HalamanBaca), ("praktik", "Praktik", PraktikLa),
                     ("kenali", "Kenali", KenaliLa), ("ujian", "Ujian", UjianLa)]),
        ("Rangkaian", [("kasus", "Kasus", KasusLogika)]),
        ("Alat", [("bebas", "Coba bebas", BebasLa)]),
        ("Alat asli", [("misi", "Misi", MisiLa), ("rekaman", "Rekaman", RekamanLa),
                       ("lembar", "Lembar", LembarLa)]),
    ]
    JUDUL, PDF = "Belajar Logic Analyzer 24 MHz", "Ringkasan logic analyzer.pdf"
    PELAJARAN = la_pelajaran.DAFTAR
    TANPA_TAB = ()
    LATIH = "baca"
    simpan_pdf = staticmethod(la_ringkasan.simpan)

    def _buat_alat(self):
        alat = MejaLogika()
        contoh_uart(alat)
        return alat

    def _sambungkan(self):
        pass
