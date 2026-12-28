"""Uji lembar kerja logic analyzer. Jalankan: python uji_lembar_la.py"""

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
from la_lembar import DAFTAR  # noqa: E402
from la_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


def nilai(lembar, isian, **hasil):
    return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}


class UjiLembar(unittest.TestCase):
    def test_wajar(self):
        for lembar, isian, hasil in (
                ("pwm", {}, {"frek": 490, "lebar": 5.12e-4}), ("uart", {}, {"bit": 1.04e-4,
                                                                            "bingkai": 1.04e-3}),
                ("uart", {"baud": 115200}, {"bit": 8.7e-6, "bingkai": 8.67e-5}),
                ("cuplik", {}, {"cepat": 5.12e-4, "lambat": 5.5e-4}), ("cuplik", {}, {"lambat": 5e-4}),
                ("i2c", {}, {"scl": 9.6e4, "byte": 9.4e-5})):
            h = nilai(lembar, isian, **hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))

    def test_salah_dikenali(self):
        for lembar, hasil, kata in (
                ("pwm", {"frek": 980}, "pin 5 dan 6"), ("pwm", {"lebar": 1.528e-3}, "bagian rendahnya"),
                ("pwm", {"lebar": 2.04e-3}, "satu periode"), ("pwm", {"lebar": 0.512}, "1000 kali"),
                ("uart", {"bit": 2.083e-4}, "dua pulsa"), ("uart", {"bingkai": 8.33e-4}, "8 bit"),
                ("i2c", {"byte": 8e-5}, "ACK"), ("i2c", {"scl": 5e4}, "pull-up")):
            h = next(iter(nilai(lembar, {}, **hasil).values()))
            self.assertNotEqual(h.status, "tepat")
            self.assertIn(kata, h.pesan)

    def test_halaman(self):
        with tempfile.TemporaryDirectory() as d:
            a = Aplikasi(Path(d) / "logika.json")
            a.suara.aktif = False
            a.show()
            a.pilih("lembar")
            h = a.sekarang
            for x in DAFTAR:
                h.buka(x)
                self.assertIsNotNone(a.alat.sesi.rekaman, x.kunci)
                a.grab()
                h.simpan_pdf(Path(d) / f"{x.kunci}.pdf")
                self.assertGreater((Path(d) / f"{x.kunci}.pdf").stat().st_size, 8000)
            h.buka(LEMBAR["uart"])
            h._salin()
            self.assertIn("Serial.begin(9600)", QApplication.clipboard().text())
            h.kolom["baud"].setText("0")
            h.kolom["bit"].setText("104 us")
            h.bandingkan()
            self.assertIn("lebih besar dari nol", h.umpan.text())
            h.kolom["baud"].setText("9600")
            h.bandingkan()
            self.assertIn("Masih ada 1", h.umpan.text())
            h.simpan_pdf(Path(d) / "hasil.pdf", True)
            a.pilih("kemajuan")
            a.pilih("lembar")
            self.assertEqual(h.lembar.kunci, "uart")
            a.close()


if __name__ == "__main__":
    unittest.main()
