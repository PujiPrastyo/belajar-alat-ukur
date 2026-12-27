"""Uji mesin GPP-4323. Jalankan: python uji_psu.py"""

import random
import unittest

from psu import BENDA, TERMINAL, Korslet, Lampu, Led, Papan5V, Psu, Resistor


def tombol(p, urutan):
    for n in urutan.split():
        p.tekan(n)


class UjiPanel(unittest.TestCase):
    def setUp(self):
        self.p = Psu()

    def test_contoh_manual(self):
        """Halaman 37-40: 6,543 V; 1,543 A; OVP 6,5 V; OCP 2,5 A."""
        p = self.p
        tombol(p, "F1 6 . 5 4 3 F1 F2 1 . 5 4 3 F1")
        self.assertEqual((p.k.v, p.k.i), (6.543, 1.543))
        tombol(p, "F3 F3 F1 6 . 5 F1")
        self.assertEqual((p.k.ovp, p.k.ovp_nyala), (6.5, True))
        tombol(p, "F6 F3 F4 F2 2 . 5 F1 F6")
        self.assertEqual((p.k.ocp, p.k.ocp_nyala, p.menu), (2.5, True, "utama"))
        tombol(p, "F1 8 5 0 F2")
        self.assertEqual(p.k.v, 0.85)

    def test_rentang(self):
        p = self.p
        for kanal, v, i in (("CH1", 33, 3.2), ("CH3", 5.5, 1.1), ("CH4", 16, 1.1)):
            tombol(p, f"{kanal} F1 {' '.join(str(v))} F1 F2 {' '.join(str(i))} F1")
            self.assertEqual((p.k.v, p.k.i), (v, i))
            tombol(p, "F1 9 9 F1")
            self.assertEqual((p.k.v, p.pesan), (v, "Di luar rentang"))

    def test_kenop(self):
        p = self.p
        tombol(p, "F1 5 F1 KIRI KIRI KIRI")
        p.putar(1)
        self.assertEqual(p.k.v, 6.0)
        tombol(p, "KANAN")
        p.putar(-1)
        self.assertEqual(p.k.v, 5.9)
        for _ in range(500):
            p.putar(1)
        self.assertEqual(p.k.v, 33.0)

    def test_keluaran(self):
        """All On/Off: jika tidak seragam, semuanya mati dulu (halaman 40)."""
        p = self.p
        tombol(p, "OUT2 ALL")
        self.assertFalse(any(k.keluar for k in p.kanal.values()))
        tombol(p, "ALL")
        self.assertTrue(all(k.keluar for k in p.kanal.values()))

    def test_kunci(self):
        p = self.p
        tombol(p, "Lock F1 5 F1 OUT1")
        self.assertEqual((p.k.v, p.k.keluar), (0.0, True))
        tombol(p, "F6 F1 5 F1")
        self.assertEqual(p.k.v, 5.0)

    def test_memori(self):
        p = self.p
        tombol(p, "F1 9 F1 OUT1 Memory")
        p.putar(1)
        tombol(p, "F3 F6 F1 2 F1 Memory F4")
        self.assertEqual((p.k.v, p.k.keluar), (9.0, False))

    def test_acak(self):
        acak, p = random.Random(3), self.p
        nama = [*"0123456789.", "Enter", *(f"F{i}" for i in range(1, 7)), "KIRI", "KANAN", "ALL",
                *(f"CH{i}" for i in range(1, 5)), *(f"OUT{i}" for i in range(1, 5)), "Memory",
                "Lock", "F6", "System"]
        benda = [f() for f in BENDA.values()]
        for i in range(20000):
            if i % 50 == 0:
                p.beban = {tuple(acak.sample(TERMINAL, 2)): acak.choice(benda)}
            p.tekan(acak.choice(nama)) if acak.random() < 0.8 else p.putar(acak.choice((-1, 1)))
            self.assertEqual(len(p.label_fungsi()), 6)
            for k in p.kanal.values():
                self.assertLessEqual(k.volt, 35.1)
                self.assertLessEqual(k.arus, 3.2001)
                self.assertGreaterEqual(k.volt, 0.0)


class UjiKeluaran(unittest.TestCase):
    def _siap(self, v, i, benda, merah="1+", hitam="1-", kanal=1):
        p = Psu()
        p.setel(kanal, "v", v)
        p.setel(kanal, "i", i)
        p.beban = {(merah, hitam): benda}
        p.tekan(f"OUT{kanal}")
        return p

    def test_cv_cc(self):
        p = self._siap(10.0, 3.0, Resistor(10))
        self.assertAlmostEqual(p.k.arus, 1.0)
        self.assertFalse(p.k.cc)
        p.setel(1, "i", 0.5)
        p.hitung()
        self.assertTrue(p.k.cc)
        self.assertAlmostEqual(p.k.arus, 0.5)
        self.assertAlmostEqual(p.k.volt, 5.0, places=4)

    def test_korslet(self):
        p = self._siap(12.0, 0.2, Korslet())
        self.assertTrue(p.k.cc)
        self.assertLess(p.k.volt, 0.02)

    def test_led(self):
        led = Led(330)
        p = self._siap(9.0, 1.0, led)
        self.assertAlmostEqual(p.k.arus, (9 - 1.95) / 334, delta=0.0006)
        self.assertFalse(led.periksa())
        polos = Led(0)
        p = self._siap(5.0, 1.0, polos)
        self.assertTrue(polos.periksa())
        aman = Led(0)
        p = self._siap(5.0, 0.02, aman)                  # batas arus menyelamatkannya
        self.assertAlmostEqual(p.k.arus, 0.02)
        self.assertFalse(aman.periksa())

    def test_ocp_ovp(self):
        p = self._siap(10.0, 3.0, Resistor(10))
        p.k.ocp, p.k.ocp_nyala = 0.8, True
        p.hitung()
        self.assertEqual((p.k.keluar, p.k.trip, p.k.arus), (False, "OCP", 0.0))
        p.k.ocp = 1.5
        p.tekan("OUT1")
        self.assertEqual((p.k.keluar, p.k.trip), (True, ""))
        p.k.ovp, p.k.ovp_nyala = 9.0, True
        p.hitung()
        self.assertEqual((p.k.keluar, p.k.trip), (False, "OVP"))

    def test_seri(self):
        """CH1+ ke CH2-: tegangannya dua kali, arusnya batas terkecil."""
        p = Psu()
        tombol(p, "F1 1 5 F1 F4")
        self.assertEqual((p.rangkai, p.kanal[2].v), ("SER", 15.0))
        p.beban = {("1+", "2-"): Resistor(30)}
        tombol(p, "ALL")
        beban = p.beban[("1+", "2-")]
        self.assertAlmostEqual(beban.volt, 30.0)
        self.assertAlmostEqual(p.kanal[1].arus, 1.0)
        self.assertAlmostEqual(p.kanal[2].volt, 15.0)
        p.beban = {("1-", "2-"): Resistor(30)}             # COM ke CH2-
        p.hitung()
        self.assertAlmostEqual(p.beban[("1-", "2-")].volt, 15.0)
        tombol(p, "CH2 F1 5 F1")
        self.assertEqual(p.kanal[2].v, 15.0)               # Vset CH2 mengikuti CH1
        p.beban = {("1+", "2-"): Resistor(30)}
        p.kanal[2].i = 0.4
        p.hitung()
        self.assertAlmostEqual(p.beban[("1+", "2-")].arus, 0.4)
        self.assertEqual((p.kanal[1].cc, p.kanal[2].cc), (False, True))
        self.assertAlmostEqual(p.kanal[1].volt + p.kanal[2].volt, 12.0, places=3)

    def test_paralel(self):
        """Batas arusnya dijumlahkan."""
        p = Psu()
        tombol(p, "F1 1 0 F1 F5")
        p.beban = {("1+", "1-"): Resistor(2, 100)}
        tombol(p, "ALL")
        self.assertAlmostEqual(p.beban[("1+", "1-")].arus, 5.0)
        self.assertAlmostEqual(p.kanal[1].arus + p.kanal[2].arus, 5.0)
        self.assertAlmostEqual(p.kanal[1].arus, 2.5)

    def test_terpisah(self):
        """Kanal mandiri tidak saling terhubung."""
        p = Psu()
        for n in (1, 2):
            p.setel(n, "v", 10.0)
        p.beban = {("1+", "2-"): Resistor(10)}
        tombol(p, "ALL")
        self.assertEqual(p.beban[("1+", "2-")].arus, 0.0)

    def test_terbalik(self):
        papan = Papan5V()
        self._siap(5.0, 1.0, papan, "3-", "3+", 3)
        self.assertLess(papan.volt, 0)
        self.assertTrue(papan.periksa())

    def test_papan(self):
        papan = Papan5V()
        p = self._siap(5.0, 0.5, papan, "3+", "3-", 3)
        self.assertAlmostEqual(p.kanal[3].arus, 0.08)
        self.assertFalse(papan.periksa())
        papan = Papan5V()
        self._siap(12.0, 0.5, papan)
        self.assertTrue(papan.periksa())
        p = self._siap(12.0, 1.0, Lampu())
        self.assertAlmostEqual(p.k.arus, 1.0)             # 1,2 A dibatasi 1 A
        self.assertTrue(p.k.cc)

    def test_mode_load(self):
        """Halaman 46-49: CC, CV, CR, dan OPP 50 W."""
        p = Psu()
        p.beban = {("1+", "1-"): BENDA["aki"]()}
        tombol(p, "F6")
        self.assertTrue(p.k.load)
        self.assertAlmostEqual(p.k.volt, 12.6)            # terbaca walau keluarannya mati
        tombol(p, "F1 2 F1 OUT1")
        self.assertAlmostEqual(p.k.arus, 2.0)
        self.assertAlmostEqual(p.k.volt, 12.6 - 0.3)
        tombol(p, "F5")
        self.assertEqual(p.k.jenis, "CR")
        tombol(p, "F1 1 2 F1")
        self.assertAlmostEqual(p.k.arus, 12.6 / 12.15)
        p.beban[("1+", "1-")].emf = 24.0                  # 24 V dan 3 A: lebih dari 50 W
        tombol(p, "F1 5 F1")
        self.assertEqual((p.k.trip, p.k.keluar), ("OPP", False))
        tombol(p, "F4")
        self.assertEqual(p.k.jenis, "CV")
        tombol(p, "F6 F4")
        self.assertEqual(p.rangkai, "SER")
        tombol(p, "F6")
        self.assertFalse(p.k.load)                        # tidak bisa bersama seri


if __name__ == "__main__":
    unittest.main()
