"""Uji lembar kerja YX360TRF. Jalankan: python uji_lembar_mm.py"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.append(str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import lembar_alat  # noqa: E402
from mm_lembar import DAFTAR  # noqa: E402
from tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


class UjiLembar(unittest.TestCase):
    def nilai(self, lembar, isian, hasil):
        return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}

    def test_wajar(self):
        for lembar, isian, hasil in (
                ("baterai", {}, {"baris": 156, "volt": 1.56}), ("baterai", {}, {"volt": 1.48}),
                ("baterai", {"cetak": 1.2}, {"baris": 128, "volt": 1.28}),
                ("resistor", {}, {"satu": 980, "dua": 1100}),
                ("arus", {}, {"arus": 7.1e-3}), ("arus", {"r": 470}, {"arus": 14.2e-3}),
                ("beban", {}, {"baterai": 9.1, "tengah": 3.62}),
                ("beban", {"r": 1000}, {"baterai": 9.0, "tengah": 4.48})):
            h = self.nilai(lembar, isian, hasil)
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, (lembar, hasil))
            self.assertEqual(set(h), set(hasil))

    def test_salah_dikenali(self):
        for lembar, isian, hasil, kata in (
                ("baterai", {}, {"baris": 31}, "baris 0–50"), ("baterai", {}, {"baris": 110}, "habis"),
                ("baterai", {}, {"baris": 156, "volt": 15.6}, "Sepuluh kali"),
                ("resistor", {}, {"satu": 10}, "Seratus kali terlalu kecil"),
                ("resistor", {}, {"satu": 1e4}, "terlalu tinggi"),
                ("arus", {}, {"arus": 7.1}, "1000 kali"), ("arus", {}, {"arus": 3e-3}, "terbalik"),
                ("beban", {}, {"baterai": 9.0, "tengah": 4.5}, "setengahnya")):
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
            for kunci, teks in (("baterai", "9"), ("tengah", "3,6")):
                h.kolom[kunci].setText(teks)
            h.bandingkan()
            self.assertTrue(a.kemajuan.data["lembar"][x.kunci]["lengkap"])
            h.tutup()
            self.assertIn("✓", h.tombol_lembar[x.kunci].text())
            a.deleteLater()


if __name__ == "__main__":
    unittest.main()
