"""Uji materi GPP-4323: setiap soal bisa diselesaikan dengan tombolnya."""

import random
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

import psu_pelajaran  # noqa: E402
import psu_soal  # noqa: E402
import psu_ujian  # noqa: E402
from psu import BENDA, Psu  # noqa: E402


def kerjakan(p, s):
    """Menekan tombol seperti di langkah()."""
    def ketik(x):
        return " ".join(f"{x:g}")

    if s.jenis == "volt":
        urutan = f"CH{s.kanal} F1 {ketik(s.v)} F1 F2 {ketik(s.i)} F1 OUT{s.kanal}"
    elif s.jenis == "lindung":
        urutan = (f"CH{s.kanal} F1 {ketik(s.v)} F1 F3 F1 {ketik(s.ovp)} F1 F2 {ketik(s.ocp)} F1 "
                  "F3 F4")
    elif s.jenis == "seri":
        urutan = (f"F4 F1 {ketik(s.v / 2)} F1 F2 {ketik(s.i)} F1 CH2 F2 {ketik(s.i)} F1 OUT1 "
                  "OUT2")
    elif s.jenis == "paralel":
        urutan = f"F5 F1 {ketik(s.v)} F1 F2 {ketik(s.i / 2)} F1 OUT1 OUT2"
    else:
        for n in (f"CH{s.kanal}", "F6"):
            p.tekan(n)
        while p.k.jenis != s.load:
            p.tekan("F4" if p.label_fungsi()[3] == s.load else "F5")
        urutan = f"F1 {ketik(s.i if s.load == 'CC' else s.v)} F1 OUT{s.kanal}"
    for n in urutan.split():
        p.tekan(n)


class UjiSoal(unittest.TestCase):
    def test_semua_bisa_diselesaikan(self):
        acak = random.Random(1)
        for _ in range(1500):
            s, p = psu_soal.buat("campur", acak), Psu()
            m = SimpleNamespace(psu=p)
            self.assertFalse(psu_soal.periksa(s, m)[0], s)       # belum disetel
            kerjakan(p, s)
            self.assertTrue(psu_soal.periksa(s, m)[0], (s, psu_soal.periksa(s, m)))
            self.assertEqual(psu_soal.dari_kunci(psu_soal.kunci(s)), s)
            self.assertTrue(s.tanya and psu_soal.langkah(s))
        for rusak in ("", "volt|9|1|1|1|1|", "aneh|1|1|1|1|1|", "volt|x|1|1|1|1|"):
            self.assertIsNone(psu_soal.dari_kunci(rusak))

    def test_kesalahan_dikenali(self):
        s = psu_soal.Soal("volt", 1, 5.0, 0.5)
        for urutan, harap in (("CH1 F1 5 F2 OUT1", "satuan"), ("CH2 F1 5 F1 OUT2", "kanal"),
                              ("CH1 F1 5 F1 F2 . 5 F1", "mati"), ("CH1 F1 6 F1", "v"),
                              ("F4", "rangkai"), ("CH1 F6", "load"), ("POWER", "mati")):
            p = Psu()
            for n in urutan.split():
                p.tekan(n)
            benar, pesan, kesalahan = psu_soal.periksa(s, SimpleNamespace(psu=p))
            self.assertEqual((benar, kesalahan), (False, harap), (urutan, pesan))
            self.assertIn(kesalahan, psu_soal.KESALAHAN)


class UjiMateri(unittest.TestCase):
    def test_kunci_cocok(self):
        tugas = {t.kunci for t in psu_pelajaran.TUGAS}
        dipakai = [k for p in psu_pelajaran.DAFTAR if p.halaman == "praktik" for k in p.pilihan]
        self.assertEqual(sorted(dipakai), sorted(tugas))         # tiap tugas dipakai sekali
        materi = {p.kunci for p in psu_pelajaran.DAFTAR}
        self.assertTrue({t[0] for t in psu_ujian.TEORI} <= materi)
        self.assertTrue(set(psu_soal.JENIS) <= materi)

    def test_ujian(self):
        for i in range(200):
            daftar = psu_ujian.buat(random.Random(i))
            self.assertEqual(len(daftar), sum(n for _, n in psu_ujian.SUSUNAN))
            for b in daftar:
                self.assertTrue(b.tanya and b.kunci_jawaban and psu_ujian.nama_materi(b.materi))
                if b.jenis == "teori":
                    self.assertEqual(sum(x for _, x in b.pilihan), 1)

    def test_benda(self):
        for kunci, buat in BENDA.items():
            b = buat()
            self.assertTrue(b.nama and b.uraian, kunci)
            self.assertFalse(b.rusak)


if __name__ == "__main__":
    unittest.main()
