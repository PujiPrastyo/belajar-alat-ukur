"""Uji mesin DE-5000. Jalankan: python uji_de5000.py"""

import unittest
from math import inf, pi

from de5000 import BATAS, FREKUENSI, MODE, De5000, Dut, pilih_batas

ELKO = Dut("C", 1e-4, esr=0.18, bocor=5e5, turun=0.02)
KERING = Dut("C", 4.1e-5, esr=6.5, bocor=5e5, turun=0.12)
FILM = Dut("C", 1e-7, esr=0.3)
KUMPARAN = Dut("L", 1e-3, esr=2.4, liar=2e-11)


def alat(mode="AUTO", frek=1e3, nol=True):
    a = De5000()
    a.tekan("POWER")
    a.nol_buka = a.nol_pendek = nol
    while a.mode != mode:
        a.tekan("LCR")
    if mode != "DCR":
        while a.frek != frek:
            a.tekan("FREQ")
    return a


class UjiOtomatis(unittest.TestCase):
    def test_pilihan(self):
        """Aturannya: |Q| di bawah 0,2 berarti R, positif berarti L, negatif berarti C."""
        for dut, jenis, kedua in ((Dut("R", 4700), "R", "θ"), (FILM, "C", "D"), (KUMPARAN, "L", "Q")):
            b = alat().ukur(dut)
            self.assertEqual((b.jenis, b.kedua, b.otomatis), (jenis, kedua, True))
        # Induktor kecil di 1 kHz masih terbaca sebagai hambatan. Di 100 kHz baru sebagai L.
        kecil = Dut("L", 1e-5, esr=0.8)
        self.assertEqual(alat().ukur(kecil).jenis, "R")
        self.assertEqual(alat(frek=1e5).ukur(kecil).jenis, "L")

    def test_nilai(self):
        self.assertAlmostEqual(alat().ukur(Dut("R", 4700)).nilai, 4700, delta=1)
        self.assertAlmostEqual(alat().ukur(FILM).nilai / 1e-7, 1, delta=0.002)
        self.assertAlmostEqual(alat(frek=1e4).ukur(KUMPARAN).nilai / 1e-3, 1, delta=0.01)
        self.assertEqual(alat().ukur(FILM).angka, "100.00")
        self.assertEqual(alat().ukur(FILM).satuan, "nF")

    def test_terbuka(self):
        b = alat(nol=False).ukur(None)
        self.assertEqual((b.jenis, b.kedua), ("C", "RP"))
        self.assertAlmostEqual(b.nilai * 1e12, 3.2, delta=0.1)
        self.assertLess(alat().ukur(None).nilai, 1e-13)


class UjiMode(unittest.TestCase):
    def test_esr(self):
        """ESR membedakan elektrolit yang sehat dari yang kering."""
        for dut, esr in ((ELKO, 0.18), (KERING, 6.5)):
            a = alat("C", 1e4)
            while a.kedua["C"] != "ESR":
                self.assertTrue(a.tekan("DQ"))
            self.assertAlmostEqual(a.ukur(dut).nilai2, esr, delta=0.03 * esr + 0.003)

    def test_hubungan(self):
        """Q = 1/D, dan ESR = D / (2 pi f C)."""
        a, n = alat("C", 1e3), {}
        for _ in range(4):
            n[a.kedua["C"]] = a.ukur(ELKO)
            a.tekan("DQ")
        self.assertAlmostEqual(n["D"].nilai2 * n["Q"].nilai2, 1, places=6)
        self.assertAlmostEqual(n["ESR"].nilai2, n["D"].nilai2 / (2 * pi * 1e3 * n["D"].nilai),
                               delta=0.01)
        self.assertLess(n["θ"].nilai2, 0)

    def test_dcr(self):
        self.assertEqual(alat("DCR").ukur(KUMPARAN).angka, "2.40")
        self.assertEqual(alat("DCR").ukur(FILM).angka, "OL")
        self.assertFalse(alat("DCR").tekan("FREQ"))

    def test_seri_paralel(self):
        """Keduanya berbeda hanya jika ruginya besar."""
        a = alat("C", 100.0)
        rugi = Dut("C", 1e-6, bocor=2000.0)
        seri = a.ukur(rugi).nilai
        self.assertTrue(a.tekan("SERPAL"))
        self.assertAlmostEqual(a.ukur(rugi).nilai / 1e-6, 1, delta=0.01)
        self.assertGreater(seri / 1e-6, 1.4)
        self.assertFalse(alat("AUTO").tekan("SERPAL"))
        self.assertFalse(alat("AUTO").tekan("DQ"))

    def test_batas(self):
        """Batas yang tidak ada di frekuensi itu dilewati."""
        self.assertEqual(alat("C", 1e5).ukur(ELKO).angka, "OL")
        self.assertIsNone(pilih_batas("C", 5e-5, 1e5))
        self.assertEqual(pilih_batas("C", 5e-11, 1e4).satuan, "pF")
        for jenis, daftar in BATAS.items():
            for f in FREKUENSI:
                penuh = [b.penuh for b in daftar if b.di(f)]
                self.assertEqual(penuh, sorted(penuh), (jenis, f))


class UjiTombol(unittest.TestCase):
    def test_urutan(self):
        a, mode, frek = alat(), [], []
        for _ in MODE:
            mode.append(a.mode)
            a.tekan("LCR")
        for _ in FREKUENSI:
            frek.append(a.frek)
            a.tekan("FREQ")
        self.assertEqual((tuple(mode), tuple(frek)), (MODE, FREKUENSI))

    def test_cal(self):
        """Kabelnya hilang dari hasil setelah OPEN dan SHORT lulus."""
        a = alat(nol=False)
        kecil = Dut("C", 1e-11)
        self.assertGreater(alat("C", 1e5, False).ukur(kecil).nilai, 1.2e-11)
        a.tekan("CAL_LAMA")
        for tahap, buka, pendek in (("OPEn", True, False), ("Srt", False, True)):
            self.assertEqual(a.ukur(None).angka, tahap)
            a.tekan("CAL")
            self.assertFalse(a.tekan("CAL"))                 # sedang menghitung mundur
            while a.detak_cal(buka, pendek):
                pass
            self.assertEqual(a.cal, "PASS")
            a.tekan("CAL")
        self.assertEqual((a.cal, a.nol_buka, a.nol_pendek), ("", True, True))
        self.assertAlmostEqual(alat("C", 1e5).ukur(kecil).nilai * 1e12, 10, delta=0.05)
        a.tekan("CAL_LAMA")
        a.tekan("CAL")
        while a.detak_cal(False, False):
            pass
        self.assertEqual((a.cal, a.nol_buka), ("FAIL", False))

    def test_rel_dan_sortir(self):
        a = alat("C")
        a.tekan("REL", a.ukur(FILM))
        b = a.ukur(Dut("C", 1.05e-7, esr=0.3))
        self.assertEqual((b.kedua, b.angka2), ("%", "5.0"))
        a.tekan("REL")
        self.assertFalse(alat().tekan("REL", alat().ukur(FILM)))
        self.assertTrue(a.tekan("SORTING", a.ukur(FILM)))
        self.assertTrue(a.lulus_sortir(a.ukur(Dut("C", 1.008e-7))))
        self.assertFalse(a.lulus_sortir(a.ukur(Dut("C", 1.05e-7))))
        self.assertFalse(a.lulus_sortir(a.ukur(None)))
        a.tekan("SETUP")
        a.tekan("ENTER")
        a.tekan("SERPAL")
        a.tekan("SERPAL")                                    # 1% -> 2% -> 5%
        a.tekan("ENTER")
        self.assertTrue(a.lulus_sortir(a.ukur(Dut("C", 1.04e-7))))
        a.tekan("SETUP")
        a.tekan("PC")                                        # angka pertama: 100 -> 200
        self.assertEqual(a.angka_sortir(), "200.00")

    def test_hold_dan_mati(self):
        a = alat("C")
        b = a.ukur(FILM)
        a.tekan("HOLD", b)
        self.assertEqual(a.ukur(None), b)
        self.assertFalse(a.tekan("LCR"))
        a.tekan("HOLD")
        a.tekan("POWER")
        self.assertEqual((a.ukur(FILM).kode, a.tekan("LCR")), ("off", False))
        self.assertEqual(Dut("C", 1e-6).dc, inf)


if __name__ == "__main__":
    unittest.main()
