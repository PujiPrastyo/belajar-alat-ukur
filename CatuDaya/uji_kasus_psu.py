"""Tes kasus catu daya: setiap kerusakan terlihat dan tidak ada dua yang sama.

    python uji_kasus_psu.py
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.append(str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtWidgets import QApplication  # noqa: E402

app = QApplication.instance() or QApplication([])

from psu_kasus import DAFTAR  # noqa: E402
from psu_tampilan import Aplikasi  # noqa: E402


class UjiKasus(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.j = Aplikasi(Path(d.name) / "catudaya.json")
        self.addCleanup(self.j.deleteLater)
        self.j.suara.aktif = False
        self.j.pilih("kasus")
        self.h, self.m = self.j.halaman["kasus"], self.j.alat

    def nyalakan(self, k):
        for n in k.setelan:
            if not self.m.psu.kanal[n].keluar and not self.m.psu.kanal[n].trip:
                self.m.psu.tekan(f"OUT{n}")
        for _ in range(3):
            self.m.sambung()
        self.h.saat_dioperasikan()

    def terlihat(self, k):
        """Yang bisa dibaca pengguna: angka di layar, trip, setelan, dan letak kabelnya."""
        n = min(k.setelan)
        x = self.m.psu.kanal[n]
        return (round(x.volt, 1), round(x.arus, 2), x.trip, round(x.v, 2), round(x.i, 2),
                x.ovp if x.ovp_nyala else 0, x.ocp if x.ocp_nyala else 0,
                tuple(self.m.kabel.values()))

    def test_bisa_dibedakan(self):
        for k in DAFTAR:
            self.assertEqual(set(k.tindakan), set(k.bukti))
            self.assertEqual(set(k.tindakan), set(k.ubah))
            hasil = {}
            for rusak in (None, *k.tindakan):
                self.h.kasus = k
                self.h._pasang(rusak)
                self.nyalakan(k)
                hasil[rusak] = self.terlihat(k)
            with self.subTest(kasus=k.kunci):
                self.assertEqual(len(set(hasil.values())), len(hasil), hasil)

    def test_yang_sehat_bekerja(self):
        for k in DAFTAR:
            self.h.kasus = k
            self.h._pasang(None)
            self.nyalakan(k)
            b, x = self.m.benda, self.m.psu.kanal[min(k.setelan)]
            with self.subTest(kasus=k.kunci):
                self.assertFalse(b.rusak or x.trip)
                self.assertGreater(abs(b.arus), 0.005)

    def test_angka_di_bukti(self):
        """Angka yang disebut di penjelasannya sama dengan yang terbaca."""
        harap = {("lampu", "batas"): (None, 0.5), ("papan", "volt"): (3.3, None),
                 ("papan", "batas"): (None, 0.03), ("seri", "batas"): (None, 0.12),
                 ("aki", "lemah"): (13.8, 0.6), ("aki", "kabel"): (13.8, 0.0),
                 ("led", "volt"): (1.5, None), ("putus", "ocp"): (0.0, 0.0)}
        for k in DAFTAR:
            for rusak in k.tindakan:
                if (k.kunci, rusak) not in harap:
                    continue
                self.h.kasus = k
                self.h._pasang(rusak)
                self.nyalakan(k)
                b = self.m.benda
                for angka, sasaran, beda in zip((b.volt, b.arus), harap[k.kunci, rusak], (0.06, 0.02)):
                    if sasaran is not None:
                        with self.subTest(kasus=k.kunci, rusak=rusak):
                            self.assertAlmostEqual(abs(angka), sasaran, delta=beda)

    def test_trip(self):
        k = next(k for k in DAFTAR if k.kunci == "putus")
        for rusak, trip in (("ocp", "OCP"), ("ovp", "OVP"), ("hubung", "OCP")):
            self.h.kasus = k
            self.h._pasang(rusak)
            self.nyalakan(k)
            self.assertEqual(self.m.psu.kanal[1].trip.upper(), trip, rusak)

    def test_halaman(self):
        k = DAFTAR[0]
        self.h.mulai(k, "batas")
        self.h.pilihan.setCurrentIndex(self.h.pilihan.findData("batas"))
        self.h.tombol.click()
        self.assertFalse(self.h.selesai)
        self.assertIn("jangan menebak", self.h.umpan.text())
        self.nyalakan(k)
        self.h.tombol.click()
        self.assertTrue(self.h.selesai)
        self.assertEqual(self.h.umpan.property("status"), "tepat")
        self.assertIn("CC", self.h.bukti.text())
        self.assertAlmostEqual(self.m.benda.volt, 12, delta=0.1)      # sudah diperbaiki
        self.assertEqual(self.h.kemajuan.jumlah_latihan("kasus_lampu"), (1, 1))
        self.h.mulai(k, "volt")
        self.nyalakan(k)
        self.h.pilihan.setCurrentIndex(self.h.pilihan.findData("kabel"))
        self.h.tombol.click()
        self.assertIn("12\u00a0V", self.h.umpan.text())
        self.j.grab()


if __name__ == "__main__":
    unittest.main()
