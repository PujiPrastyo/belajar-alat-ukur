"""Uji DE-5000 dan logic analyzer di meja lab. Jalankan: python uji_alat_lain.py"""

import math
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "LcrMeter", "LogicAnalyzer",
                                           "Osiloskop")]

from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import alat_lain  # noqa: E402
import kasus_lab  # noqa: E402
import suara  # noqa: E402
from lab_halaman import pasang_papan  # noqa: E402
from lab_tampilan import Aplikasi  # noqa: E402
from rangkaian import Bagian, Papan  # noqa: E402
from setelan import siapkan_psu, siapkan_sfg  # noqa: E402

suara.winsound = None
app = QApplication.instance() or QApplication([])
RC = [Bagian("R", ("GEN", "B2"), 1000.0), Bagian("C", ("B2", "-2"), 1e-7),
      Bagian("I", ("B2", "B6"), 1e-2), Bagian("C", ("B6", "-6"), 1e-4), Bagian("L", ("B6", "-7"))]


class UjiHitungan(unittest.TestCase):
    def test_jalur(self):
        """Batasnya 2,0 V saat naik dan 0,8 V saat turun."""
        n = 400
        waktu = [i / n * 1e-3 for i in range(n + 1)]
        j = alat_lain.jalur_titik(waktu,
                                  [2.5 + 2.5 * math.sin(2 * math.pi * i / n) for i in range(n + 1)])
        naik = math.asin(-0.5 / 2.5) / (2 * math.pi) * 1e-3 % 1e-3
        turun = (math.pi - math.asin(-1.7 / 2.5)) / (2 * math.pi) * 1e-3
        self.assertEqual(len(j.tepi), 2)
        self.assertAlmostEqual(min(j.tepi), min(naik, turun), delta=3e-6)
        self.assertAlmostEqual(max(j.tepi), max(naik, turun), delta=3e-6)
        self.assertEqual((j.nilai(0.25e-3), j.nilai(0.75e-3)), (1, 0))
        kecil = alat_lain.jalur_titik(waktu,
                                      [0.9 + 0.6 * math.sin(2 * math.pi * i / n) for i in range(n + 1)])
        self.assertEqual((kecil.tepi, kecil.awal), ([], 0))        # tidak pernah sampai 2,0 V

    def test_dut(self):
        r, c = Bagian("R", ("A1", "A2"), 1000.0), Bagian("C", ("A1", "A2"), 1e-5)
        self.assertEqual(alat_lain.dut(r).nilai, 1000)
        self.assertLess(alat_lain.dut(r, kasus_lab.pengganti(r, "putus")).nilai, 1e-10)
        self.assertEqual(alat_lain.dut(r, kasus_lab.pengganti(r, "naik")).nilai, 10_000)
        self.assertEqual(alat_lain.dut(c, kasus_lab.pengganti(c, "korslet")).jenis, "R")
        self.assertAlmostEqual(alat_lain.dut(c, kasus_lab.pengganti(c, "putus")).nilai,
                               kasus_lab.C_LIAR)


class UjiMeja(unittest.TestCase):
    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)
        self.folder = tempfile.TemporaryDirectory()
        self.w = Aplikasi(Path(self.folder.name) / "lab.json")
        self.w.suara.aktif = False
        self.w.resize(1274, 690)
        self.w.show()
        self.m = self.w.alat

    def tearDown(self):
        self.w.close()
        self.folder.cleanup()
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])

    def rakit(self, bagian, catu=0.0, **g):
        siapkan_sfg(self.m.sfg, **g)
        siapkan_psu(self.m.psu, catu, 0.1, catu > 0)
        return pasang_papan(self.m, Papan(list(bagian), catu=0.0), (None, None), autoset=False)

    def test_lcr(self):
        """Komponennya sama dengan di papan, dan ikut berganti saat papannya berganti."""
        self.rakit(RC)
        self.w.tombol_lihat["lcr"].click()
        lcr = self.m.tampilan["lcr"]
        self.assertEqual([k.dut.jenis for k in lcr.rak], ["R", "C", "L", "C"])
        self.assertIn("GEN ke B2", lcr.rak[0].nama)
        lcr.ambil(0)
        self.assertAlmostEqual(lcr.bacaan.nilai, 1000, delta=2)
        lcr.ambil(1)
        self.assertEqual((lcr.bacaan.jenis, lcr.bacaan.angka), ("C", "100.00"))
        self.w.grab()
        self.rakit(RC[:2])
        self.m.hitung()
        self.assertEqual((len(lcr.rak), lcr.komponen), (2, None))
        self.rakit(())
        self.assertEqual(lcr.rak, [])
        self.w.grab()

    def test_lcr_menyala(self):
        """Papan yang bertegangan menolak, dan komponennya kembali saat catunya dinyalakan."""
        self.rakit([Bagian("R", ("+1", "B2"), 1000.0), Bagian("R", ("B2", "-2"), 2200.0)], 5.0)
        self.m.lihat("lcr")
        lcr = self.m.tampilan["lcr"]
        lcr.ambil(0)
        self.assertIsNone(lcr.komponen)
        self.assertFalse(self.m.kabar.isHidden())
        self.assertIn("Matikan", self.m.kabar.text())
        siapkan_psu(self.m.psu)
        self.m.hitung()
        lcr.ambil(0)
        self.assertIsNotNone(lcr.terpasang)
        siapkan_psu(self.m.psu, 5.0, 0.1, True)
        self.m.hitung()
        self.assertIsNone(lcr.komponen)

    def test_rak_panjang(self):
        """Lebih dari enam komponen dibagi beberapa halaman."""
        self.rakit([Bagian("R", (f"A{i}", f"B{i}"), 1000.0 * i) for i in range(1, 9)])
        self.m.lihat("lcr")
        lcr = self.m.tampilan["lcr"]
        self.assertEqual((len(lcr.rak), len(lcr.rak_tampak)), (8, 5))
        lcr.geser_rak()
        self.assertEqual([k.dut.nilai for k in lcr.rak_tampak], [6000, 7000, 8000])
        self.w.grab()
        lcr.geser_rak()
        self.assertEqual(lcr.ke_rak, 0)

    def test_kasus(self):
        """Komponen yang rusak di kasus terlihat rusak juga di DE-5000, dan itu dihitung mengukur."""
        k = next(k for k in kasus_lab.DAFTAR if any(
            k.papan().bagian[i].jenis == "C" and j == "putus" for i, j in k.rusak))
        nomor = next(i for i, j in k.rusak if k.papan().bagian[i].jenis == "C" and j == "putus")
        self.w.pilih("kasus")
        h = self.w.sekarang
        h.mulai(k, (nomor, "putus"))
        siapkan_psu(self.m.psu)
        self.m.hitung()
        self.m.lihat("lcr")
        lcr = self.m.tampilan["lcr"]
        ke = next(i for i, x in enumerate(lcr.rak) if x.kunci == str(nomor))
        lcr.ambil(ke)
        self.assertLess(lcr.bacaan.nilai, 1e-10)
        self.assertIn("DE-5000", h.diukur)
        h.komponen.setCurrentIndex(h.komponen.findData(nomor))
        h.jenis.setCurrentIndex(h.jenis.findData("putus"))
        h._tekan_utama()
        self.assertEqual(h.umpan.property("status"), "tepat")
        lcr.ambil(ke)                                    # sudah diganti dengan yang sehat
        self.assertAlmostEqual(lcr.bacaan.nilai / k.papan().bagian[nomor].nilai, 1, delta=0.05)

    def test_logika(self):
        """Gelombang kotak 0 sampai 5 V terekam dengan frekuensi dan duty yang benar."""
        self.rakit(RC[:2], bentuk="kotak", frek=1000.0, vpp=5.0, offset=2.5)
        self.w.tombol_lihat["logika"].click()
        la = self.m.tampilan["logika"]
        self.assertLessEqual({"GND", "GEN", "B2"}, set(la.papan.pin))
        la.pasang_kabel(GND="GND", D0="GEN", D1="B2")
        la.sesi.acak = random.Random(2)
        la.pv.tombol_rekam.click()
        r = la.sesi.rekaman
        naik = [i for i in r.kanal[0].tepi if r.kanal[0].nilai(i)]
        self.assertAlmostEqual((naik[1] - naik[0]) / r.laju, 1e-3, delta=2e-6)
        i = naik[1]                                      # RC-nya menunda sampai 2,0 V: 0,51 RC
        self.assertAlmostEqual((r.kanal[1].tepi_sesudah(i, 1) - i) / r.laju, 5.1e-5, delta=5e-6)
        self.w.grab()
        self.assertEqual(la.kabel[1], "B2")
        self.rakit(RC[:1], bentuk="kotak", frek=1000.0, vpp=5.0, offset=2.5)
        self.m.hitung()
        self.assertEqual(la.kabel.get(0), "GEN")         # titik yang masih ada tetap tersambung

    def test_logika_bahaya(self):
        """Catu 9 V dan tegangan minus ditolak, juga saat catunya baru dinaikkan."""
        self.rakit([Bagian("R", ("+1", "B2"), 1000.0), Bagian("R", ("B2", "-2"), 2200.0)], 5.0)
        self.m.lihat("logika")
        la = self.m.tampilan["logika"]
        la.pasang_kabel(GND="GND", D0="+V", D1="B2")
        self.assertEqual((la.kabel[0], la.kabel[1]), ("+V", "B2"))
        siapkan_psu(self.m.psu, 9.0, 0.1, True)
        self.m.hitung()
        self.assertEqual((la.kabel.get(0), la.kabel.get(1)), (None, None))
        self.assertIn("5,25 V", self.m.kabar.text())
        self.rakit(RC[:2], bentuk="sinus", frek=1000.0, vpp=8.0, offset=0.0)
        self.m.hitung()
        la.pasang_kabel(D0="GEN")
        self.assertIsNone(la.kabel[0])
        self.assertIn("−3,9", la.pesan)

    def test_semua_kasus(self):
        """Kedua tampilan bisa dibuka di semua rangkaian kasus, dan jendelanya tetap muat."""
        for k in kasus_lab.DAFTAR:
            self.w.pilih("kasus")
            self.w.sekarang.mulai(k)
            for nama in ("lcr", "logika", "papan"):
                self.m.lihat(nama)
                self.w.grab()
        QTest.qWait(20)
        self.assertLessEqual(self.w.minimumSizeHint().height(), 688)


if __name__ == "__main__":
    unittest.main()
