"""Tampilan utama GPP-4323: catu daya di kiri, panel di kanan."""

import psu_pelajaran
import psu_ringkasan
from alat_psu import MejaPsu
from psu_halaman import (BebasPsu, HalamanSetel, HarianPsu, KemajuanPsu, KenaliPsu, MisiPsu,
                         PelajaranPsu, PraktikPsu, UjianPsu)
from tampilan import Aplikasi as AplikasiOsiloskop


class Aplikasi(AplikasiOsiloskop):
    KELOMPOK = [
        ("Belajar", [("pelajaran", "Pelajaran", PelajaranPsu), ("harian", "Harian", HarianPsu),
                     ("kemajuan", "Kemajuan", KemajuanPsu)]),
        ("Latihan", [("setel", "Setel", HalamanSetel), ("praktik", "Praktik", PraktikPsu),
                     ("kenali", "Kenali", KenaliPsu), ("ujian", "Ujian", UjianPsu)]),
        ("Alat", [("bebas", "Coba bebas", BebasPsu), ("misi", "Misi alat asli", MisiPsu)]),
    ]
    JUDUL, PDF = "Belajar Catu Daya GPP-4323", "Ringkasan GPP-4323.pdf"
    PELAJARAN = psu_pelajaran.DAFTAR
    TANPA_TAB = ()
    LATIH = "setel"
    simpan_pdf = staticmethod(psu_ringkasan.simpan)

    def _buat_alat(self):
        alat = MejaPsu()
        alat.folder_usb = self.kemajuan.berkas.parent / "usb"
        alat.psu.memori = self.kemajuan.data["memori"]
        alat.psu.saat_memori = lambda: self.kemajuan.simpan_memori(alat.psu.memori)
        return alat

    def _sambungkan(self):
        pass
