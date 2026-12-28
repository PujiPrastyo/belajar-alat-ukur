"""Tampilan utama SFG-2110: meja di kiri, panel di kanan."""

import sfg_pelajaran
import sfg_ringkasan
from alat_sfg import MejaSfg
from sfg_halaman import (BebasSfg, HalamanMisteri, HalamanSetel, HarianSfg, KemajuanSfg, KenaliSfg,
                         LembarSfg, MisiSfg, PelajaranSfg, PraktikSfg, UjianSfg)
from tampilan import Aplikasi as AplikasiOsiloskop


class Aplikasi(AplikasiOsiloskop):
    KELOMPOK = [
        ("Belajar", [("pelajaran", "Pelajaran", PelajaranSfg), ("harian", "Harian", HarianSfg),
                     ("kemajuan", "Kemajuan", KemajuanSfg)]),
        ("Latihan", [("setel", "Setel", HalamanSetel), ("praktik", "Praktik", PraktikSfg),
                     ("kenali", "Kenali", KenaliSfg), ("ujian", "Ujian", UjianSfg)]),
        ("Rangkaian", [("misteri", "Kotak misteri", HalamanMisteri)]),
        ("Alat", [("bebas", "Coba bebas", BebasSfg)]),
        ("Alat asli", [("misi", "Misi", MisiSfg), ("lembar", "Lembar", LembarSfg)]),
    ]
    JUDUL, PDF = "Belajar Pembangkit SFG-2110", "Ringkasan SFG-2110.pdf"
    PELAJARAN = sfg_pelajaran.DAFTAR
    TANPA_TAB = ()
    LATIH = "setel"
    simpan_pdf = staticmethod(sfg_ringkasan.simpan)

    def _buat_alat(self):
        alat = MejaSfg(self.kemajuan.berkas.parent / "kartu_sd")
        # Memori osiloskop bernama S1-S15 dan memori SFG 0-9, jadi bisa berbagi satu tempat.
        alat.o.memori = alat.sfg.memori = self.kemajuan.data["memori"]
        simpan = lambda: self.kemajuan.simpan_memori(self.kemajuan.data["memori"])  # noqa: E731
        alat.o.saat_memori = alat.sfg.saat_memori = simpan
        alat.sfg.redam_offset = self.kemajuan.setelan("redam_offset", False)
        alat.pasang(0, 0, langsung=True)
        alat.o.autoset()
        return alat

    def _sambungkan(self):
        pass
