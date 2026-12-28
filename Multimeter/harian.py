"""Latihan harian: soal yang pernah salah diulang dengan jeda yang makin panjang."""

import random
from dataclasses import dataclass
from datetime import date, timedelta

import benda
import meter
import pelajaran
import soal

BANYAK = 5
JEDA = (1, 3, 7, 14)  # hari sebelum soal yang sama muncul lagi


@dataclass
class SoalSesi:
    """Satu soal di ujian atau latihan harian."""
    jenis: str        # "baca", "batas", atau "teori"
    isi: object       # soal.Soal, benda, atau pelajaran.Teori
    jawaban: str = "tidak dijawab"
    benar: bool = False

    @property
    def kunci(self):
        """Penanda soal untuk diulang di hari lain. Kosong jika tidak bisa diulang."""
        if self.jenis == "baca":
            batas = self.isi.batas
            angka = round(meter.angka_pada_skala(batas, self.isi.nilai), 4)
            return f"baca|{batas.fungsi}|{pelajaran.asli(batas.label)}|{angka:g}"
        return f"teori|{pelajaran.asli(self.isi.tanya)}" if self.jenis == "teori" else ""

    @property
    def kategori(self):
        """Kategori kemajuan, atau kosong untuk teori."""
        if self.jenis == "baca":
            return self.isi.batas.fungsi if self.isi.batas.fungsi in meter.DASAR else "lain"
        return "batas" if self.jenis == "batas" else ""


def dari_kunci(kunci):
    """Kebalikan SoalSesi.kunci. None jika soalnya sudah tidak ada."""
    jenis, _, sisa = kunci.partition("|")
    if jenis == "teori":
        return next((SoalSesi("teori", t) for t in pelajaran.TEORI
                     if pelajaran.asli(t.tanya) == sisa), None)
    try:
        fungsi, label, angka = sisa.split("|")
        batas = next(b for b in meter.BACA[fungsi] if pelajaran.asli(b.label) == label)
        return SoalSesi("baca", soal.Soal(batas, meter.dari_angka(batas, float(angka))))
    except (ValueError, KeyError, StopIteration):
        return None


def acak_benda(acak=random):
    """Benda untuk soal memilih batas ukur."""
    while True:
        b = benda.acak_praktik(acak)
        if not b.baca and b.fungsi != "CAP":
            return b


def _soal_baru(kategori, acak):
    if kategori == "teori":
        return SoalSesi("teori", acak.choice(pelajaran.TEORI))
    if kategori == "batas":
        return SoalSesi("batas", acak_benda(acak))
    jenis = "LAIN" if kategori == "lain" else kategori
    return SoalSesi("baca", soal.buat_soal(jenis, acak.random() < 0.4, acak))


def susun(kemajuan, acak=random, hari=None):
    """Lima soal: paling banyak tiga ulangan, sisanya dari jenis yang paling perlu."""
    hari = hari or date.today()
    daftar = [s for s in map(dari_kunci, kemajuan.jatuh_tempo(hari)) if s][:3]
    calon = ["DCV", "ACV", "DCA", "OHM", "lain", "batas", "teori"]
    bobot = [kemajuan.perlu_dilatih(k, hari) for k in calon]
    while len(daftar) < BANYAK:
        s = _soal_baru(acak.choices(calon, bobot)[0], acak)
        if s.jenis == "batas" or all(s.kunci != x.kunci for x in daftar):
            daftar.append(s)
    return daftar


def berikutnya(tahap, hari):
    """Tanggal ulangan berikutnya untuk soal pada tahap tertentu."""
    return (hari + timedelta(days=JEDA[tahap])).isoformat()
