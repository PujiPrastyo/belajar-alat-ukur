"""Uji halaman Kasus DE-5000: setiap kerusakan terlihat jelas di alatnya. python uji_kasus_lcr.py"""

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtWidgets import QApplication  # noqa: E402

import lcr_kasus  # noqa: E402
from de5000 import De5000  # noqa: E402
from lcr_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])


def ukur(dut, mode, frek, kedua=None):
    a = De5000()
    a.awal()
    a.setel(mode, frek, kedua)
    return a.ukur(dut)


def mencurigakan(b, k):
    """Kesimpulan orang yang membandingkan bacaan dengan tulisannya."""
    if b.jenis == "R":
        x = ukur(k.dut, "R", 1e3)
        return x.kode == "ol" or abs(x.nilai / b.nilai - 1) > 0.3
    if b.jenis == "C":
        x, e = ukur(k.dut, "C", b.frek), ukur(k.dut, "C", 1e3, "ESR")
        return (ukur(k.dut, "DCR", b.frek).kode != "ol" and ukur(k.dut, "DCR", b.frek).nilai < 1e3
                or x.kode == "ol" or abs(x.nilai / b.nilai - 1) > 0.25 or e.nilai2 > 10 * b.esr + 0.5)
    x, dcr = ukur(k.dut, "L", b.frek), ukur(k.dut, "DCR", b.frek)
    return dcr.kode == "ol" or x.kode == "ol" or abs(x.nilai / b.nilai - 1) > 0.25


class UjiKasus(unittest.TestCase):
    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)

    def tearDown(self):
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])

    def test_hanya_satu_yang_rusak(self):
        """Di setiap kerusakan hanya bagian itu yang mencurigakan, berapa pun nilai acaknya."""
        for k in lcr_kasus.DAFTAR:
            self.assertGreaterEqual(len(k.tindakan), 3, k.kunci)
            for rusak in (None, *k.tindakan):
                for benih in range(25):
                    daftar = k.komponen(rusak, random.Random(benih))
                    curiga = [b.nama for b, x in zip(k.bagian, daftar) if mencurigakan(b, x)]
                    self.assertEqual(curiga, [rusak.partition("|")[0]] if rusak else [],
                                     (k.kunci, rusak, benih))

    def test_cara_rusak_berbeda(self):
        """Dua kerusakan pada komponen yang sama bisa dibedakan dari Q-nya."""
        k = next(x for x in lcr_kasus.DAFTAR if x.kunci == "radio")
        for benih in range(25):
            q = {c: ukur(k.komponen(f"L1|{c}", random.Random(benih))[0].dut, "L", 1e5, "Q").nilai2
                 for c in ("retak", "hubung")}
            self.assertGreater(q["retak"], 5 * q["hubung"])

    def test_bukti(self):
        for k in lcr_kasus.DAFTAR:
            for rusak in k.tindakan:
                isi = lcr_kasus.bukti(k, rusak, k.komponen(rusak, random.Random(1)))
                self.assertTrue(isi.startswith(rusak.partition("|")[0]) and isi.endswith("."), isi)
                self.assertNotIn("None", isi)

    def test_halaman(self):
        """Menebak ditolak, jawaban benar dicatat, dan kapasitor berisi harus dikosongkan dulu."""
        with tempfile.TemporaryDirectory() as d:
            a = Aplikasi(Path(d) / "lcr.json")
            a.suara.aktif = False
            a.show()
            a.pilih("kasus")
            h = a.sekarang
            for k in lcr_kasus.DAFTAR:
                for rusak in k.tindakan:
                    h.mulai(k, rusak)
                    h._tombol_ditekan()
                    self.assertFalse(h.selesai)              # belum memilih
                    h.pilihan.setCurrentIndex(h.pilihan.findData(rusak))
                    h._tombol_ditekan()
                    self.assertIn("jangan menebak", h.umpan.text())
                    ke = [x.kunci for x in a.alat.rak].index(rusak.partition("|")[0])
                    a.alat.ambil(ke)
                    if a.alat.muatan:
                        a.alat.jepitan("pasang")
                        self.assertIn("masih berisi", h.umpan.text())
                        a.alat.kosongkan()
                        a.alat.jepitan("pasang")
                    a.grab()
                    h._tombol_ditekan()
                    self.assertEqual((h.selesai, h.umpan.property("status")), (True, "tepat"))
            self.assertEqual(sum(t.startswith("✓") for t in (
                h.pilih.itemText(i) for i in range(h.pilih.count()))), len(lcr_kasus.DAFTAR))
            h.pilih.setCurrentIndex(0)
            for _ in range(20):
                h.kasus_baru()
            h.mulai(lcr_kasus.DAFTAR[0], "R1|putus")
            a.alat.ambil(3)
            h.pilihan.setCurrentIndex(h.pilihan.findData("R1|putus"))
            a.pilih("bebas")                                 # pindah halaman, lalu kembali
            a.pilih("kasus")
            self.assertEqual(h.rusak, "R1|putus")
            self.assertLessEqual(a.minimumSizeHint().height(), 688)
            a.pilih("kemajuan")
            self.assertIn("Kasus dipecahkan: 6 dari 6",
                          " ".join(x.text() for x in a.sekarang.findChildren(type(h.judul))).replace("\u00a0", " "))
            a.close()


if __name__ == "__main__":
    unittest.main()
