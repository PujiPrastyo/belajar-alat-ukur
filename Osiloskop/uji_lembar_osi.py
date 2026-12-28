"""Uji lembar kerja GDS-1022. Jalankan: python uji_lembar_osi.py"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PyQt5.QtWidgets import QApplication  # noqa: E402

import lembar_alat  # noqa: E402
from osi_lembar import DAFTAR  # noqa: E402
from tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


class UjiLembar(unittest.TestCase):
    def nilai(self, lembar, isian, hasil):
        return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}

    def test_wajar(self):
        for lembar, isian, hasil in (
                ("uji", {}, {"vpp": 2.04, "periode": 1e-3, "duty": 50.4}),
                ("riak", {"volt": 5}, {"dc": 5.1, "riak": 0.06}),
                ("riak", {}, {"dc": 15.2, "riak": 0.3}), ("dengung", {}, {"frek": 50.2})):
            h = self.nilai(lembar, isian, hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))
            self.assertEqual(set(h), set(hasil))

    def test_salah_dikenali(self):
        for lembar, isian, hasil, kata in (
                ("uji", {}, {"vpp": 20}, "menunya x10"), ("uji", {}, {"vpp": 0.2}, "menunya x1"),
                ("uji", {}, {"vpp": 1.0}, "Vp"), ("uji", {}, {"periode": 5e-4}, "setengah gelombang"),
                ("riak", {}, {"dc": 9}, "lemah"), ("riak", {}, {"riak": 1.4}, "kering"),
                ("dengung", {}, {"frek": 100}, "100 Hz")):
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
