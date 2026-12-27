"""Uji kurva tanggapan, penyimpanan setelan, dan kelengkapan proyek. Jalankan: python uji_kurva_proyek.py"""

import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "Osiloskop")]

import proyek  # noqa: E402
from kurva import Kurva, Titik, batas_teori, tulis_csv  # noqa: E402
from psu import Psu  # noqa: E402
from setelan import potret, pulihkan, siapkan_psu, siapkan_sfg  # noqa: E402
from sfg import Sfg  # noqa: E402


def rendah(f, fc=1000.0):
    return 1 / math.sqrt(1 + (f / fc) ** 2)


class UjiKurva(unittest.TestCase):
    def test_lolos_rendah(self):
        k = Kurva([Titik(f, 5.0, 5 * rendah(f)) for f in (5000, 100, 900, 200, 500, 2000, 1100)])
        self.assertEqual([t.f for t in k.titik], sorted(t.f for t in k.titik))
        (f, sisi), = k.batas()
        self.assertAlmostEqual(f, 1000, delta=25)
        self.assertEqual((sisi, k.jenis, k.jarang), ("atas", "Lolos rendah", []))

    def test_lolos_tinggi_dan_pita(self):
        k = Kurva([Titik(f, 1.0, rendah(1e6 / f)) for f in (50, 200, 500, 1000, 2000, 1e4)])
        self.assertEqual((k.jenis, k.batas()[0][1]), ("Lolos tinggi", "bawah"))
        k = Kurva([Titik(f, 1.0, rendah(1e5 / f) * rendah(f, 1e4)) for f in (
            10, 50, 100, 200, 1000, 5000, 9000, 1.2e4, 5e4)])
        self.assertEqual(k.jenis, "Lolos pita")
        self.assertEqual([s for _, s in k.batas()], ["bawah", "atas"])

    def test_saran_selalu_cukup(self):
        """Mengikuti sarannya terus-menerus selalu berakhir dengan batas yang teliti."""
        for fc in (150, 430, 1000, 2130, 6000):
            k = Kurva()
            for _ in range(20):
                f = k.saran()
                if f is None:
                    break
                k.tambah(Titik(f, 5.0, 5 * rendah(f, fc)))
            else:
                self.fail(fc)
            self.assertAlmostEqual(k.batas()[0][0] / fc, 1, delta=0.04, msg=fc)

    def test_titik_sama_diganti(self):
        k = Kurva([Titik(1000, 5.0, 1.0)])
        k.tambah(Titik(1004, 5.0, 2.0))
        self.assertEqual([t.keluar for t in k.titik], [2.0])
        k.hapus(k.titik[0])
        self.assertEqual((k.titik, k.batas(), k.jenis), ([], [], ""))

    def test_teori(self):
        self.assertAlmostEqual(batas_teori(rendah, 10, 1e5)[0][0], 1000, delta=3)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.csv"
            tulis_csv(f, Kurva([Titik(1000, 5.0, 2.5)]))
            with open(f, encoding="utf-8-sig", newline="") as b:
                isi = list(csv.reader(b, delimiter=";"))
        self.assertEqual(isi[1], ["1000,0", "5,0000", "2,5000", "-6,02"])


class UjiSetelan(unittest.TestCase):
    def test_sfg(self):
        for bentuk, f, vpp, offset in (("sinus", 1000, 10, 0), ("kotak", 100, 5, 2.5),
                                       ("segitiga", 50, 20, 0), ("sinus", 1000, 0.4, 0),
                                       ("sinus", 440, 0.1, 0)):
            s = Sfg()
            siapkan_sfg(s, bentuk, f, vpp, offset)
            g = s.gelombang()[0]
            self.assertEqual((g.bentuk, g.frek), (bentuk, f))
            self.assertAlmostEqual(g.vpp, vpp, places=6)
            self.assertAlmostEqual(g.offset, offset, places=6)

    def test_potret(self):
        s, p = Sfg(), Psu()
        siapkan_sfg(s, "sinus", 20000, 12, modus="am", dalam=0.6)
        siapkan_psu(p, 9, 0.05, True)
        isi, s2, p2 = potret(s, p), Sfg(), Psu()
        pulihkan(isi, s2, p2)
        self.assertEqual(potret(s2, p2), isi)
        self.assertEqual((s2.modus, s2.am_dalam), ("am", 0.6))
        for rusak in ({}, {"sfg": {}, "psu": [1, 2, 3]}, {**isi, "psu": ["x", 1, 1]},
                      {**isi, "sfg": {**isi["sfg"], "bentuk": "aneh"}}):
            with self.assertRaises(ValueError):
                pulihkan(rusak, Sfg(), Psu())


class UjiProyek(unittest.TestCase):
    def test_lengkap(self):
        self.assertEqual(len({p.kunci for p in proyek.DAFTAR}), len(proyek.DAFTAR))
        for p in proyek.DAFTAR:
            p.papan()
            nama = [x.catat for x in p.langkah if x.catat]
            self.assertEqual(len(set(nama)), len(nama), p.kunci)
            for x in p.langkah:
                self.assertIn(x.lihat, ("papan", "sfg", "psu", "kurva"))
                self.assertEqual(bool(x.tanya), bool(x.jawaban), x.judul)
                self.assertEqual(bool(x.tanya), bool(x.catat), x.judul)
            self.assertTrue(p.kesimpulan({n: 1.0 for n in nama}))

    def test_e12(self):
        for x, harap in ((700, 680), (750, 820), (1000, 1000), (95, 100), (512, 470)):
            self.assertAlmostEqual(proyek.e12(x), harap)

    def test_satuan_keliru(self):
        x = proyek.Langkah("a", "b", "c", lambda m: "", tanya="?", satuan="A",
                           jawaban=lambda m: 0.0104, catat="I")
        self.assertEqual(proyek.periksa(x, None, 0.0102)[0], "tepat")
        self.assertIn("satuannya", proyek.periksa(x, None, 10.4)[1])
        self.assertEqual(proyek.periksa(x, None, 0.02)[0], "salah")


if __name__ == "__main__":
    unittest.main()
