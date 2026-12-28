"""Uji lembar kerja CD800a. Jalankan: python uji_lembar_cd.py"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
for nama in ("Osiloskop", "Multimeter"):                     # yang kedua didahulukan
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent / nama))

from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import lembar_alat  # noqa: E402
from cd_lembar import DAFTAR  # noqa: E402
from cd_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


class UjiLembar(unittest.TestCase):
    def nilai(self, lembar, isian, hasil):
        return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}

    def test_wajar(self):
        for lembar, isian, hasil in (
                ("rel", {}, {"satu": 1.602, "beda": -0.215, "dua": 1.387}),
                ("dioda", {}, {"ohm": 985, "maju": 0.612}),
                ("dioda", {"r": 4700, "tol": 1}, {"ohm": 4720, "maju": 0.55}),
                ("kapasitor", {}, {"cap": 104e-9}),
                ("pembagi", {}, {"baterai": 9.12, "tengah": 4.53})):
            h = self.nilai(lembar, isian, hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))
            self.assertEqual(set(h), set(hasil))

    def test_salah_dikenali(self):
        for lembar, isian, hasil, kata in (
                ("rel", {}, {"satu": 1.6, "beda": -0.2, "dua": 1.6}, "masih menyala"),
                ("dioda", {}, {"ohm": 1.0}, "1000 kali"), ("dioda", {}, {"ohm": 700}, "komponen lain"),
                ("dioda", {}, {"maju": 0.2}, "Schottky"), ("dioda", {}, {"maju": 612}, "1000 kali"),
                ("kapasitor", {}, {"cap": 60e-9}, "rusak"),
                ("pembagi", {}, {"baterai": 9.0, "tengah": 3.6}, "Terlalu kecil")):
            h = list(self.nilai(lembar, isian, hasil).values())[-1]
            self.assertNotEqual(h.status, "tepat", (lembar, hasil))
            self.assertIn(kata, h.pesan)

    def test_halaman(self):
        """Setiap lembar bisa dibuka, dicetak, diisi, dan tersimpan. Contohnya memang terukur."""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            a = Aplikasi(Path(d) / "kemajuan.json")
            a.suara.aktif = False
            a.pilih("lembar")
            h = a.sekarang
            for x in DAFTAR:
                h.buka(x)
                batas = 50                                   # sampai probenya menempel dan tenang
                while batas and not all(a.alat.kontak.values()):
                    QTest.qWait(100)
                    batas -= 1
                QTest.qWait(300)
                self.assertTrue(all(a.alat.kontak.values()), x.kunci)
                self.assertTrue(a.alat.bacaan.kode == "pas", (x.kunci, a.alat.bacaan))
                a.grab()
                h.simpan_pdf(Path(d) / f"{x.kunci}.pdf")
                self.assertGreater((Path(d) / f"{x.kunci}.pdf").stat().st_size, 8000)
            for kunci, teks in (("baterai", "9"), ("tengah", "4,48")):
                h.kolom[kunci].setText(teks)
            h.bandingkan()
            self.assertTrue(a.kemajuan.data["lembar"][x.kunci]["lengkap"])
            h.tutup()
            self.assertIn("✓", h.tombol_lembar[x.kunci].text())
            a.deleteLater()


if __name__ == "__main__":
    unittest.main()
