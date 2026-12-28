"""Tampilan utama CD800a: alat di kiri, panel di kanan. Rangkanya sama dengan multimeter analog."""

import cd_pelajaran
import cd_ringkasan
from alat_cd import MejaCd
from cd_halaman import (BacaCd, BebasCd, CekCd, HarianCd, KasusCd, KemajuanHalamanCd, KenaliCd,
                        KerusakanCd, KomponenCd, LembarCd, MisiCd, PelajaranCd, PraktikCd, UjianCd)
from cd_soal import KemajuanCd
from tampilan import Aplikasi as AplikasiMultimeter


class Aplikasi(AplikasiMultimeter):
    KELOMPOK = [
        ("Belajar", [("belajar", "Pelajaran", PelajaranCd), ("harian", "Harian", HarianCd),
                     ("kemajuan", "Kemajuan", KemajuanHalamanCd)]),
        ("Latihan", [("kenali", "Kenali", KenaliCd), ("baca", "Satuan", BacaCd),
                     ("praktik", "Praktik", PraktikCd), ("komponen", "Komponen", KomponenCd),
                     ("ujian", "Ujian", UjianCd)]),
        ("Rangkaian", [("rangkaian", "Kerusakan", KerusakanCd), ("kasus", "Kasus", KasusCd)]),
        ("Alat", [("bebas", "Coba bebas", BebasCd), ("cek", "Cek alat", CekCd)]),
        ("Alat asli", [("misi", "Misi", MisiCd), ("lembar", "Lembar", LembarCd)]),
    ]
    JUDUL, PDF = "Belajar Multimeter Digital CD800a", "Ringkasan CD800a.pdf"
    PELAJARAN = cd_pelajaran.DAFTAR
    LATIH = {**{k: "praktik" for k in ("DCV", "ACV", "OHM", "CAP", "DCA", "HZ", "fungsi")},
             "komponen": "komponen", "alat": "cek", "rangkaian": "rangkaian", "kasus": "kasus"}
    simpan_pdf = staticmethod(cd_ringkasan.simpan)

    def _buat_alat(self):
        return MejaCd()

    def _buat_kemajuan(self, berkas):
        return KemajuanCd(berkas)
