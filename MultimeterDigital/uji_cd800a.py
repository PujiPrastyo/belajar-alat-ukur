"""Uji mesin CD800a. Jalankan: python uji_cd800a.py"""

import sys
import unittest
from math import inf
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Multimeter"))

import benda  # noqa: E402
from cd800a import BATAS, FUNGSI, Cd800a  # noqa: E402
from ukur import Setara  # noqa: E402


def alat(posisi, pilihan=0):
    a = Cd800a()
    a.putar(posisi)
    for _ in range(pilihan):
        a.tekan("SELECT")
    return a


def layar(a, s, **lain):
    b = a.ukur(s, **lain)
    return b.kode, b.angka, b.satuan


class UjiVolt(unittest.TestCase):
    def test_otomatis(self):
        a = alat("V")
        for volt, angka, satuan in ((0.15, "150.0", "mV"), (1.56, "1.560", "V"), (9.0, "9.00", "V"),
                                    (12.345, "12.34", "V"), (220.0, "220.0", "V"),
                                    (450.0, "450", "V"), (-1.5, "-1.500", "V")):
            self.assertEqual(layar(a, Setara(dc=volt)), ("pas", angka, satuan))
        self.assertEqual(layar(a, None)[0], "lepas")

    def test_ac(self):
        a = alat("V", 1)
        self.assertEqual(layar(a, Setara(ac=220.0, r=0.3)), ("pas", "220.0", "V"))
        self.assertEqual(layar(a, None), ("lepas", "0.006", "V"))     # sisa angka di AC 4 V
        self.assertEqual(a.ukur(Setara(dc=9.0)).kode, "fungsi")
        self.assertEqual(alat("V").ukur(Setara(ac=220.0)).jenis, "ACV")

    def test_beban(self):
        """Hambatan dalamnya sekitar 10 MΩ, jadi hampir tidak membebani."""
        a = alat("V")
        self.assertAlmostEqual(a.ukur(Setara(dc=5.0, r=1e6)).nilai, 5 * 10 / 11, delta=0.01)
        self.assertAlmostEqual(a.ukur(Setara(dc=5.0, r=1e3)).nilai, 5.0, delta=0.005)

    def test_manual(self):
        a = alat("V")
        a.tekan("RANGE", a.ukur(Setara(dc=9.0)))
        self.assertEqual(layar(a, Setara(dc=9.0)), ("pas", "9.00", "V"))
        urut = []
        for _ in range(4):
            a.tekan("RANGE")
            urut.append(layar(a, Setara(dc=9.0))[1])
        self.assertEqual(urut, ["9.0", "9", "OL", "OL"])              # 400 V, 600 V, 400 mV, 4 V
        a.tekan("RANGE_LAMA")
        self.assertEqual(layar(a, Setara(dc=9.0))[1], "9.00")
        a = alat("V")
        a.manual = 4
        self.assertEqual(layar(a, Setara(dc=650.0))[1], "650")        # batas 600 V tanpa OL


class UjiHambatan(unittest.TestCase):
    def test_ohm(self):
        a = alat("OHM")
        for ohm, angka, satuan in ((47, "47.0", "Ω"), (1000, "1.000", "kΩ"), (4700, "4.70", "kΩ"),
                                   (1e5, "100.0", "kΩ"), (2.2e6, "2.200", "MΩ"), (1e7, "10.00", "MΩ")):
            self.assertEqual(layar(a, Setara(r=ohm)), ("pas", angka, satuan))
        for s in (Setara(r=inf), Setara(r=5e7), Setara(r=2, jatuh=0.65)):
            self.assertEqual(layar(a, s)[1], "OL")
        self.assertEqual(a.ukur(Setara(dc=9.0, r=1)).kode, "bahaya")

    def test_bunyi_dan_dioda(self):
        a = alat("OHM", 2)
        self.assertEqual([a.ukur(Setara(r=r)).bunyi for r in (0.2, 9, 121, 5000)],
                         [True, True, False, False])
        a = alat("OHM", 1)
        self.assertAlmostEqual(a.ukur(Setara(r=2, jatuh=0.65)).nilai, 0.65, delta=0.01)
        self.assertEqual(a.ukur(Setara(r=2, jatuh=1.8)).angka, "OL")  # LED butuh lebih dari 1,5 V
        self.assertEqual(a.ukur(Setara(r=0.2)).angka, "0.000")

    def test_kapasitor(self):
        a = alat("OHM", 3)
        self.assertEqual(layar(a, None), ("lepas", "0.12", "nF"))
        self.assertEqual(layar(a, Setara(kapasitas=1e-9)), ("pas", "1.12", "nF"))
        a.tekan("REL", a.ukur(None))
        self.assertEqual(layar(a, None)[1], "0.00")
        self.assertEqual(layar(a, Setara(kapasitas=1e-9)), ("pas", "1.00", "nF"))
        self.assertEqual(layar(a, Setara(kapasitas=1e-5)), ("pas", "10.00", "µF"))
        self.assertEqual(layar(a, Setara(kapasitas=4.7e-4))[1], "OL")
        self.assertFalse(a.tekan("RANGE"))                            # otomatis saja


class UjiArus(unittest.TestCase):
    def test_arus(self):
        a = alat("MA")
        self.assertEqual(layar(a, Setara(dc=9.0, r=899.0)), ("pas", "10.00", "mA"))
        self.assertEqual(layar(a, Setara(dc=9.0, r=59.0)), ("pas", "150.0", "mA"))
        self.assertEqual(a.ukur(Setara(dc=9.0, r=19.5)).angka, "OL")
        self.assertTrue(a.sekring)

    def test_sekring(self):
        a = alat("MA")
        self.assertEqual(a.ukur(Setara(dc=9.0, r=1.5)).kode, "putus")
        self.assertEqual(a.ukur(Setara(dc=9.0, r=899.0)).kode, "sekring")
        a.putar("V")
        self.assertEqual(layar(a, Setara(dc=9.0))[1], "9.00")         # fungsi lain tetap jalan


class UjiTombol(unittest.TestCase):
    def test_select(self):
        for posisi in ("V", "OHM", "MA"):
            a = alat(posisi)
            urut = []
            for _ in range(len(FUNGSI[posisi]) + 1):
                urut.append(a.fungsi)
                a.tekan("SELECT")
            self.assertEqual(urut, [*FUNGSI[posisi], FUNGSI[posisi][0]])

    def test_hz(self):
        a = alat("HZ")
        s = Setara(ac=220.0)
        self.assertEqual(layar(a, s, frek=50), ("pas", "50.0", "Hz"))
        a.tekan("HZ")
        self.assertEqual(layar(a, s, duty=30), ("pas", "30.0", "%"))
        self.assertEqual(alat("HZ").ukur(Setara(ac=0.775)).kode, "kecil")
        self.assertEqual(layar(alat("HZ"), Setara(ac=5.0), frek=1000), ("pas", "1.000", "kHz"))
        a = alat("V", 1)
        for angka in ("50.0", "50.0", "220.0"):                       # Hz, duty, kembali ke volt
            a.tekan("HZ")
            self.assertEqual(layar(a, s)[1], angka)

    def test_hold_dan_rel(self):
        a = alat("V")
        b = a.ukur(Setara(dc=5.0))
        a.tekan("HOLD", b)
        self.assertEqual(a.ukur(Setara(dc=9.0)), b)
        self.assertFalse(a.tekan("RANGE", b))
        a.tekan("HOLD")
        a.tekan("REL", b)
        self.assertEqual(layar(a, Setara(dc=5.25))[1], "0.25")
        self.assertTrue(a.ukur(Setara(dc=5.25)).relatif)
        a.tekan("REL")
        self.assertEqual(layar(a, Setara(dc=5.25))[1], "5.25")
        a.tekan("REL", b)
        a.putar("OHM")
        self.assertIsNone(a.acuan)

    def test_off_dan_tidur(self):
        a = Cd800a()
        self.assertEqual(a.ukur(Setara(dc=9.0)).kode, "off")
        self.assertFalse(a.tekan("SELECT"))
        a.putar("V")
        a.tidur = True
        self.assertEqual(a.ukur(Setara(dc=9.0)).kode, "off")
        a.tekan("SELECT")                                             # hanya membangunkan
        self.assertEqual(a.fungsi, "DCV")

    def test_ketelitian(self):
        b = BATAS["DCV"][0]
        self.assertAlmostEqual(b.galat(0.1), 0.1 * 0.007 + 0.0003)
        self.assertEqual(b.nama, "400 mV")
        self.assertEqual(BATAS["OHM"][2].nama, "40 kΩ")

    def test_benda_bersama(self):
        """Benda dari multimeter analog dibaca dengan polaritas alat digital: merah positif."""
        d, a = benda.Dioda(), alat("OHM", 1)
        self.assertEqual(a.ukur(d.setara("katoda", "anoda")).kode, "pas")     # sudah ditukar
        self.assertEqual(a.ukur(d.setara("anoda", "katoda")).angka, "OL")


if __name__ == "__main__":
    unittest.main()
