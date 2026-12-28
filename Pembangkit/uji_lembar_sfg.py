"""Uji lembar kerja SFG-2110. Jalankan: python uji_lembar_sfg.py"""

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
from sfg_lembar import DAFTAR  # noqa: E402
from sfg_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


class UjiLembar(unittest.TestCase):
    def nilai(self, lembar, isian, hasil):
        return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}

    def test_wajar(self):
        for lembar, isian, hasil in (
                ("beban", {}, {"tanpa": 5.0, "dengan": 3.33}),
                ("beban", {"r": 47}, {"tanpa": 5.1, "dengan": 2.48}),
                ("redam", {}, {"satu": 0.51, "dua": 0.048}),
                ("ttl", {}, {"ttl": 3.9, "kecil": 4.1, "besar": 14.6})):
            h = self.nilai(lembar, isian, hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))
            self.assertEqual(set(h), set(hasil))

    def test_salah_dikenali(self):
        for lembar, isian, hasil, kata in (
                ("beban", {}, {"tanpa": 5.0, "dengan": 5.0}, "tersambung"),
                ("beban", {}, {"tanpa": 0.5}, "−20 dB"), ("redam", {}, {"satu": 5.0}, "Belum teredam"),
                ("redam", {}, {"dua": 0.5}, "satu peredam")):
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
