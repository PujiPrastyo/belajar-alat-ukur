"""Uji lembar kerja GPP-4323. Jalankan: python uji_lembar_psu.py"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtWidgets import QApplication  # noqa: E402

import lembar_alat  # noqa: E402
from psu_lembar import DAFTAR  # noqa: E402
from psu_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


class UjiLembar(unittest.TestCase):
    def nilai(self, lembar, isian, hasil):
        return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}

    def test_wajar(self):
        for lembar, isian, hasil in (
                ("batas", {}, {"arus": 0.05, "volt": 2.0}),
                ("batas", {"r": 47}, {"arus": 0.106, "volt": 0.95}),
                ("teliti", {}, {"v3": 3.31, "v5": 4.98, "v12": 12.05}),
                ("dalam", {}, {"tanpa": 12.3, "beban": 12.1, "hambatan": 0.4})):
            h = self.nilai(lembar, isian, hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))
            self.assertEqual(set(h), set(hasil))

    def test_salah_dikenali(self):
        for lembar, isian, hasil, kata in (
                ("batas", {}, {"volt": 5.0}, "CC"), ("batas", {}, {"arus": 50.0}, "1000 kali"),
                ("dalam", {}, {"beban": 6.0}, "tidak sanggup"),
                ("dalam", {}, {"tanpa": 12.8, "beban": 12.0, "hambatan": 0.4}, "bukan dikali")):
            h = list(self.nilai(lembar, isian, hasil).values())[-1]
            self.assertNotEqual(h.status, "tepat", (lembar, hasil))
            self.assertIn(kata, h.pesan)

    def test_halaman(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            a = Aplikasi(Path(d) / "kemajuan.json")
            a.suara.aktif = False
            a.pilih("lembar")
            h = a.sekarang
            for x in DAFTAR:
                h.buka(x)
                a.grab()
                h.simpan_pdf(Path(d) / f"{x.kunci}.pdf")
                self.assertGreater((Path(d) / f"{x.kunci}.pdf").stat().st_size, 8000)
            h.tutup()
            a.grab()
            a.deleteLater()


if __name__ == "__main__":
    unittest.main()
