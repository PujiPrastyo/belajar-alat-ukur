"""Uji menu System dan Advance GPP-4323. Jalankan: python uji_lanjut.py"""

import unittest

from psu import Psu, Resistor
from psu_lanjut import JENIS_TEMPLET, templet


def tekan(p, urutan):
    for n in urutan.split():
        p.tekan(n)


class Dasar(unittest.TestCase):
    def setUp(self):
        self.p = Psu()
        self.j = self.p.lanjut


class UjiSystem(Dasar):
    def test_menu(self):
        tekan(self.p, "System")
        self.assertEqual(self.p.label_fungsi(),
                         ["Interface", "Power On", "Setting", "Version", "Preset", "Return"])
        tekan(self.p, "F3 F2 F1")
        self.assertEqual(self.j.terang, "Low")
        tekan(self.p, "F6 F3 F2")
        self.assertFalse(self.j.bunyi)
        tekan(self.p, "System")              # ditekan lagi: kembali ke tampilan utama
        self.assertEqual(self.p.menu, "utama")

    def test_power_on(self):
        tekan(self.p, "CH1 F1 7 F1 POWER POWER")
        self.assertEqual(self.p.kanal[1].v, 0.0)                 # bawaannya Default
        tekan(self.p, "System F2 F1 F6 F6 CH1 F1 7 F1 OUT1 POWER POWER")
        self.assertEqual((self.p.kanal[1].v, self.p.kanal[1].keluar), (7.0, False))

    def test_preset(self):
        tekan(self.p, "CH1 F1 7 F1 F4 System F5")
        self.assertEqual((self.p.kanal[1].v, self.p.rangkai, self.p.menu), (0.0, "", "utama"))

    def test_hardcopy(self):
        tekan(self.p, "System F3 F5")
        self.assertIn("tidak terpasang", self.p.pesan)
        berkas = []
        self.j.tulis_usb = lambda nama, isi: berkas.append(nama) or True
        tekan(self.p, "F5")
        self.assertEqual(len(berkas), 1)


class UjiSequence(Dasar):
    def test_berjalan(self):
        p, s = self.p, self.j.seq[1]
        p.beban = {("1+", "1-"): Resistor(100)}
        tekan(p, "Advance F2 F1 F3 3 F1 F6 F2")
        for n, v in enumerate((3, 6, 9)):
            tekan(p, f"F3 {v} F1 F4 . 5 F1 F2 {n + 1} F1")
            p.putar(1)
        self.assertEqual([s.baris(n) for n in range(3)], [[3, .5, 1], [6, .5, 2], [9, .5, 3]])
        p.detak(10.0)
        tekan(p, "F6 F5")
        for t, v in ((10.5, 3), (11.5, 6), (12.9, 6), (13.1, 9), (15.9, 9)):
            p.detak(t)
            self.assertAlmostEqual(p.kanal[1].volt, v, msg=t)
        p.detak(16.1)
        self.assertFalse(p.kanal[1].keluar or s.mulai is not None)
        self.assertTrue(s.tuntas)

    def test_last_dan_siklus(self):
        s, p = self.j.seq[1], self.p
        s.isi, s.akhir, s.siklus = {0: [1.0, .1, 1], 1: [2.0, .1, 1]}, "Last", 2
        self.assertEqual([s.posisi(t) for t in (0, 1.5, 2.5, 3.5, 4.0)], [0, 1, 0, 1, None])
        tekan(p, "Advance F2 F5")
        for t in (0.0, 1.5, 3.5, 4.5):
            p.detak(t)
        self.assertEqual((p.kanal[1].keluar, p.kanal[1].v), (True, 2.0))
        s.tak_hingga = True
        self.assertEqual(s.posisi(1001.5), 1)

    def test_dihentikan(self):
        for cara in ("F5", "F6 F6 OUT1", "POWER"):
            p = Psu()
            p.lanjut.seq[1].isi = {0: [5.0, 1.0, 9]}
            tekan(p, "Advance F2 F5")
            self.assertTrue(p.kanal[1].keluar)
            tekan(p, cara)
            p.detak(0.2)
            self.assertIsNone(p.lanjut.seq[1].mulai, cara)
            self.assertFalse(p.kanal[1].keluar, cara)

    def test_templet(self):
        for jenis in JENIS_TEMPLET:
            x = templet(jenis, 9.0, 1.0, 16)
            self.assertAlmostEqual(max(x), 9.0, delta=0.4, msg=jenis)
            self.assertAlmostEqual(min(x), 1.0, delta=0.4, msg=jenis)
            for a, b in zip(x, templet(jenis, 9.0, 1.0, 16, True)):
                self.assertAlmostEqual(a + b, 10.0)
        tekan(self.p, "Advance F2 F3 F2 F5 F3 F3 1 2 F1 F5 F2 1 0 F1 F3 2 F1 F5")   # Exp Rise
        s = self.j.seq[1]
        self.assertEqual((s.grup, s.baris(0)[0], s.baris(9)[0], s.baris(3)[2]), (10, 0.0, 12.0, 2))

    def test_memori(self):
        s = self.j.seq[1]
        s.isi, s.grup = {0: [5.0, 1.0, 2]}, 7
        tekan(self.p, "Advance F2 F4 F3")
        s.isi, s.grup = {}, 1
        tekan(self.p, "F4")
        self.assertEqual((s.grup, s.baris(0)), (7, [5.0, 1.0, 2]))

    def test_di_luar_rentang(self):
        tekan(self.p, "Advance F2 F2 F3 3 4 F1")
        self.assertEqual(self.p.pesan, "Di luar rentang")
        self.assertEqual(self.j.seq[1].baris(0)[0], 0.0)


class UjiDelay(Dasar):
    def test_pola_dan_henti(self):
        p, s = self.p, self.j.dly[1]
        p.setel(1, "v", 5.0)
        p.setel(1, "i", 1.0)
        p.beban = {("1+", "1-"): Resistor(10)}
        tekan(p, "Advance F3 F1 F3 4 F1 F6 F2 F4 F2 F5 F2 2 F1 F3 1 F1 F5")   # pola 10, 2 s dan 1 s
        self.assertEqual([s.baris(n) for n in range(4)], [[True, 2], [False, 1]] * 2)
        p.detak(0.0)
        tekan(p, "F6 F5")
        for t, nyala in ((0.5, True), (2.5, False), (3.5, True), (5.5, False)):
            p.detak(t)
            self.assertEqual(p.kanal[1].keluar, nyala, t)
        p.detak(6.1)
        self.assertIsNone(s.mulai)
        self.j.henti_dly[1][:] = "i", ">", 0.2
        p.detak(7.0)
        tekan(p, "F5")
        p.detak(7.2)
        p.detak(7.3)
        self.assertFalse(p.kanal[1].keluar or s.mulai is not None)


class UjiMonitorRekam(Dasar):
    def test_monitor(self):
        p, m = self.p, self.j.pantau[1]
        p.setel(1, "v", 12.0)
        p.beban = {("1+", "1-"): Resistor(10)}
        tekan(p, "Advance F4 F5")
        self.assertFalse(m.jalan)                                # belum ada syaratnya
        tekan(p, "F2 F4 F1 . 5 F1 F6 F5 OUT1")
        self.assertTrue(m.jalan and p.kanal[1].keluar)
        self.assertTrue(p.detak(0.1)[0])
        self.assertFalse(p.kanal[1].keluar or m.jalan)
        m.tanda.update(v="<")
        m.nilai["v"] = 5.0
        m.logika, m.jalan, p.kanal[1].keluar = "AND", True, True
        p.hitung()
        p.detak(0.2)
        self.assertTrue(m.jalan and p.kanal[1].keluar)           # hanya satu syarat terpenuhi

    def test_rekam(self):
        p, j = self.p, self.j
        p.setel(1, "v", 5.0)
        p.beban = {("1+", "1-"): Resistor(10)}
        tekan(p, "OUT1 Advance F5 F1 2 F1 F2 4 F1 F3 F3 F6 F5")
        for t in range(0, 12):
            p.detak(float(t))
        self.assertEqual([x[:2] for x in j.data_rekam], [(t, n) for t in (0, 2, 4, 6)
                                                         for n in (1, 3)])
        self.assertIsNone(j.rekam_mulai)
        baris = j.csv().split("\r\n")
        self.assertEqual(baris[1], "0;CH1;5,0000;0,5000;2,500")
        tekan(p, "F4 F3")
        self.assertIn("REC0", p.memori)
        isi = []
        j.tulis_usb = lambda nama, teks: isi.append((nama, teks)) or True
        tekan(p, "KANAN F3")
        self.assertEqual(isi[0][0], "RECORD00.CSV")

    def test_tampilan(self):
        for n in range(1, 8):
            tekan(self.p, f"Advance F1 {'F1' if n < 6 else 'F2'} F{n if n < 6 else n - 5}")
            self.assertEqual((self.j.tampil, self.p.menu), (n, "utama"))
        tekan(self.p, "KANAN")
        self.p.putar(1)
        self.assertEqual(self.j.acuan, {"v": 0, "i": 1, "p": 0})


if __name__ == "__main__":
    unittest.main()
