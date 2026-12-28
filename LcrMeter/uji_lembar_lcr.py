"""Uji lembar kerja DE-5000: bacaan simulator dinilai wajar, dan yang salah dikenali."""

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
from de5000 import De5000  # noqa: E402
from lcr_komponen import SEMUA  # noqa: E402
from lcr_lembar import DAFTAR  # noqa: E402
from lcr_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])
LEMBAR = {x.kunci: x for x in DAFTAR}


def ukur(kunci, mode, frek=1e3, kedua=None):
    a = De5000()
    a.awal()
    a.setel(mode, frek, kedua)
    b = a.ukur(SEMUA[kunci].dut)
    return b.nilai2 if kedua else b.nilai


def nilai(lembar, isian, **hasil):
    return {h.ukur.kunci: h for h in lembar_alat.bandingkan(LEMBAR[lembar], isian, hasil)}


class UjiLembar(unittest.TestCase):
    def test_sehat(self):
        """Komponen sehat di simulator wajar semua, dengan nilai tertulisnya masing-masing."""
        for kunci, c in (("c104", 1e-7), ("c105", 1e-6), ("c103", 1e-8)):
            h = nilai("film", {"c": c}, c1k=ukur(kunci, "C"), d1k=ukur(kunci, "C", 1e3, "D"),
                      c10k=ukur(kunci, "C", 1e4))
            self.assertEqual({x.status for x in h.values()}, {"tepat"}, kunci)
        h = nilai("elko", {}, c120=ukur("elko", "C", 120.0), d120=ukur("elko", "C", 120.0, "D"),
                  c1k=ukur("elko", "C"), esr=ukur("elko", "C", 1e3, "ESR"))
        self.assertEqual({x.status for x in h.values()}, {"tepat"})
        h = nilai("induktor", {}, l10k=ukur("l1m", "L", 1e4), dcr=ukur("l1m", "DCR"),
                  q10k=ukur("l1m", "L", 1e4, "Q"))
        self.assertEqual([h[k].status for k in ("l10k", "dcr", "q10k")], ["tepat", "", "tepat"])

    def test_rusak(self):
        h = nilai("elko", {}, c120=ukur("kering", "C", 120.0), esr=ukur("kering", "C", 1e3, "ESR"))
        self.assertEqual({x.status for x in h.values()}, {"salah"})
        self.assertIn("diganti", h["esr"].pesan)
        h = nilai("induktor", {}, l10k=ukur("hubung", "L", 1e4), dcr=ukur("hubung", "DCR"),
                  q10k=ukur("hubung", "L", 1e4, "Q"))
        self.assertNotEqual(h["q10k"].status, "tepat")
        self.assertIn("lilitan", h["q10k"].pesan)
        h = nilai("film", {}, c1k=1e-10)
        self.assertEqual((h["c1k"].status, "1000 kali" in h["c1k"].pesan), ("hampir", True))
        self.assertIsNone(nilai("induktor", {}, q10k=20.0)["q10k"].wajar)      # DCR belum diukur

    def test_halaman(self):
        with tempfile.TemporaryDirectory() as d:
            berkas = Path(d) / "lcr.json"
            a = Aplikasi(berkas)
            a.suara.aktif = False
            a.show()
            a.pilih("lembar")
            h = a.sekarang
            for x in DAFTAR:
                h.buka(x)
                a.grab()
                h.simpan_pdf(Path(d) / f"{x.kunci}.pdf")
                self.assertGreater((Path(d) / f"{x.kunci}.pdf").stat().st_size, 8000)
            h.buka(LEMBAR["film"])
            h.bandingkan()
            self.assertIn("sedikitnya satu", h.umpan.text())
            h.kolom["c1k"].setText("halo")
            h.bandingkan()
            self.assertIn("tulis angkanya", h.umpan.text())
            for kunci, teks in (("c1k", "98,6 nF"), ("d1k", "0,002"), ("c10k", "98,1 nF")):
                h.kolom[kunci].setText(teks)
            h.bandingkan()
            self.assertEqual(h.umpan.property("status"), "tepat")
            h.simpan_pdf(Path(d) / "hasil.pdf", True)
            h.tutup()
            self.assertTrue(h.tombol_lembar["film"].text().startswith("✓"))
            a.close()
            b = Aplikasi(berkas)                         # hasilnya masih ada setelah dibuka lagi
            b.suara.aktif = False
            b.pilih("lembar")
            b.sekarang.buka(LEMBAR["film"])
            self.assertEqual(b.sekarang.kolom["d1k"].text(), "0,002")
            b.kemajuan.atur_ulang()                      # hasil alat asli tidak ikut terhapus
            self.assertIn("film", b.kemajuan.data["lembar"])
            self.assertLessEqual(b.minimumSizeHint().width(), 990)
            b.close()


if __name__ == "__main__":
    unittest.main()
