"""Semua alat bisa dipakai dengan papan ketik. Jalankan: python uji_papan_ketik.py"""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import jendela  # noqa: E402

app = QApplication.instance() or QApplication([])
ALAT = ("multimeter", "digital", "lcr", "osiloskop", "pembangkit", "catudaya")


class UjiPapanKetik(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.w = jendela.Jendela(cls.folder.name)
        cls.w.resize(1324, 690)
        cls.w.show()
        cls.w.activateWindow()
        for a in cls.w.alat.values():
            a.pemuat.ambil("suara").winsound = None

    @classmethod
    def tearDownClass(cls):
        cls.w.close()
        cls.folder.cleanup()

    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)

    def tearDown(self):
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])

    def buka(self, kunci, halaman="bebas"):
        self.w.pilih(kunci)
        j = self.w.alat[kunci].jendela
        j.pilih(halaman)
        QTest.qWait(30)
        j.alat.setFocus(Qt.TabFocusReason)
        return j.alat, j.alat.papan_ketik

    def tekan(self, a, pk, nama, tombol=Qt.Key_Return):
        pk.pilih(nama)
        QTest.keyClick(a, tombol)

    def test_semua_terjangkau(self):
        """Dari bagian pertama, setiap bagian bisa dicapai hanya dengan tombol panah."""
        for kunci in ALAT:
            a, pk = self.buka(kunci)
            semua = {b.nama for b in a.bagian_ketik()}
            self.assertEqual(len(semua), len(a.bagian_ketik()), f"{kunci}: ada nama kembar")
            sudah, antre = set(), [a.bagian_ketik()[0].nama]
            while antre:
                nama = antre.pop()
                if nama in sudah:
                    continue
                sudah.add(nama)
                for panah in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
                    pk.pilih(nama)
                    QTest.keyClick(a, panah)
                    antre.append(pk.nama)
            self.assertEqual(semua - sudah, set(), kunci)
            self.assertTrue(pk.bingkai.isVisible())
            self.assertFalse(a.grab().isNull())

    def test_multimeter(self):
        a, pk = self.buka("multimeter")
        awal = a.indeks
        self.tekan(a, pk, "Sakelar pemilih", Qt.Key_Plus)
        self.assertNotEqual(a.indeks, awal)
        self.tekan(a, pk, "Sakelar pemilih", Qt.Key_Minus)
        self.assertEqual(a.indeks, awal)
        adj = a.adj
        self.tekan(a, pk, "Kenop 0Ω ADJ", Qt.Key_Minus)
        self.assertLess(a.adj, adj)

    def test_digital(self):
        a, pk = self.buka("digital")
        a.putar("OFF")
        self.tekan(a, pk, "Sakelar pemilih", Qt.Key_Minus)
        self.assertEqual(a.mesin.posisi, "V")
        self.tekan(a, pk, "SELECT")
        self.assertEqual(a.fungsi, "ACV")

    def test_lcr(self):
        a, pk = self.buka("lcr")
        awal = a.lcr.frek
        self.tekan(a, pk, "FREQ")
        self.assertNotEqual(a.lcr.frek, awal)
        dua = a.rak_tampak[1]
        self.tekan(a, pk, dua.nama)
        self.assertIs(a.komponen, dua)

    def test_osiloskop(self):
        a, pk = self.buka("osiloskop")
        volt, waktu = a.o.kanal[0].i_volt, a.o.i_waktu
        kenop = {b.nama for b in a.bagian_ketik() if b.kenop}
        self.tekan(a, pk, next(n for n in kenop if "VOLTS/DIV CH1" in n), Qt.Key_Plus)
        self.tekan(a, pk, next(n for n in kenop if "TIME/DIV" in n), Qt.Key_Minus)
        self.assertNotEqual((a.o.kanal[0].i_volt, a.o.i_waktu), (volt, waktu))
        a.pasang(0, None, langsung=True)
        self.tekan(a, pk, "Probe CH1", Qt.Key_Plus)
        self.assertEqual(a.tempat[0], "uji")
        self.tekan(a, pk, "Measure")
        self.tekan(a, pk, "F1")

    def test_pembangkit(self):
        a, pk = self.buka("pembangkit")
        for tombol in ("SFG 2", "SFG kHz"):
            self.tekan(a, pk, tombol)
        self.assertEqual(a.sfg.frek, 2000)
        ampl = a.sfg.ampl
        self.tekan(a, pk, "kenop AMPL", Qt.Key_PageDown)
        self.assertLess(a.sfg.ampl, ampl - 0.03)

    def test_catu_daya(self):
        a, pk = self.buka("catudaya")
        a.pasang_kabel("1+", "1-")
        self.tekan(a, pk, "OUT1")
        self.assertTrue(a.psu.kanal[1].keluar)
        self.tekan(a, pk, "Kabel merah", Qt.Key_Plus)
        self.assertNotIn(a.kabel["merah"], ("1+", a.kabel["hitam"]))

    def test_kenali(self):
        """Namanya tidak ditulis di bingkai, karena justru itu yang ditanyakan."""
        a, pk = self.buka("osiloskop", "kenali")
        diklik = []
        a.bagian.connect(diklik.append)
        self.tekan(a, pk, "Autoset")
        self.assertEqual(diklik, ["Autoset"])

    def test_meja_lab(self):
        self.w.pilih("lab")
        self.w.alat["lab"].jendela.pilih("lab")
        a = self.w.alat["lab"].jendela.alat.scope
        a.setFocus(Qt.TabFocusReason)
        waktu = a.o.i_waktu
        self.tekan(a, a.papan_ketik, next(b.nama for b in a.bagian_ketik() if "TIME/DIV" in b.nama),
                   Qt.Key_Plus)
        self.assertNotEqual(a.o.i_waktu, waktu)


if __name__ == "__main__":
    unittest.main()
