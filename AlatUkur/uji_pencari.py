"""Uji pencarian materi. Jalankan: python uji_pencari.py"""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.dont_write_bytecode = True

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication, QComboBox, QLabel  # noqa: E402

import jendela  # noqa: E402
import pencari  # noqa: E402

app = QApplication.instance() or QApplication([])


class UjiPencari(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.w = jendela.Jendela(cls.folder.name)
        cls.w.resize(1324, 690)
        cls.w.show()
        cls.semua = cls.w._daftar_materi()
        cls.nama = {k: n for k, n, _ in jendela.DAFTAR_ALAT}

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

    def cari(self, teks):
        return pencari.cari(teks, self.semua, self.nama)

    def test_isi(self):
        """Semua alat ikut, dan tidak ada kunci yang kembar."""
        self.assertEqual({t.alat for t in self.semua}, set(self.nama))
        kunci = [(t.alat, t.jenis, t.kunci) for t in self.semua]
        self.assertEqual(len(kunci), len(set(kunci)))
        self.assertGreater(len(self.semua), 300)
        for t in self.semua:
            self.assertTrue(t.judul and t.isi, (t.alat, t.kunci))

    def test_yang_teratas(self):
        for teks, alat, kunci in (
                ("ESR", "lcr", "rugi"), ("mencari baud rate", "logika", "baud"),
                ("i2c", "logika", "i2c"), ("SORTING", "lcr", "sortir"),
                ("paralel arus lebih besar", "catudaya", "paralel"),
                ("menolkan kabel", "lcr", "cal")):
            t = self.cari(teks)[0]
            self.assertEqual((t.alat, t.kunci), (alat, kunci), teks)

    def test_sebutan_dan_imbuhan(self):
        """Sebutan lain, imbuhan, dan nama alat ikut dimengerti."""
        for teks, harap in (("kondensator", "kapasitor"), ("elco", "elektrolit"), ("ripple", "riak")):
            isi = " ".join(f"{t.judul} {t.isi}".lower() for t in self.cari(teks)[:3])
            self.assertIn(harap, isi, teks)
        self.assertEqual({t.alat for t in self.cari("osiloskop riak")[:1]}, {"osiloskop"})
        self.assertLessEqual({"osiloskop", "logika"}, {t.alat for t in self.cari("pemicu")})
        self.assertTrue(self.cari("mengukurnya kapasitor"))
        self.assertGreater(len(self.cari("kapasitor rusak")), 8)       # yang kurang satu kata ikut
        self.assertEqual((self.cari(""), self.cari("  ,"), self.cari("qzxw")), ([], [], []))

    def test_salah_ketik(self):
        self.assertEqual(pencari.saran("kapasitr", self.semua), "kapasitor")
        self.assertEqual(pencari.saran("kapasitor", self.semua), "")
        self.assertEqual(pencari.saran("qzxw", self.semua), "")

    def test_cuplikan(self):
        t = next(t for t in self.semua if t.alat == "lcr" and t.kunci == "rugi")
        self.assertIn("lilitannya", pencari.cuplikan("lilitan", t))
        self.assertLess(len(pencari.cuplikan("esr", t)), 120)

    def test_buka_semua(self):
        """Setiap jenis hasil bisa dibuka di setiap alat, dan halamannya memang memuat isinya."""
        w, sudah = self.w, set()
        w.atur_saklar("peralihan", False)
        for t in self.semua:
            if (t.alat, t.jenis) in sudah:
                continue
            sudah.add((t.alat, t.jenis))
            w.buka_temuan(t)
            j = w.alat[t.alat].jendela
            self.assertEqual(w.terbuka, t.alat)
            if t.jenis == "bagian":
                self.assertEqual((j.kunci, j.alat.tunjuk), ("bebas", t.kunci))
                w.alat[t.alat]._lepas_tunjuk(j, t.kunci)
                self.assertIsNone(j.alat.tunjuk)
            else:
                teks = " ".join([x.text() for x in j.sekarang.findChildren(QLabel)]
                                + [x.currentText() for x in j.sekarang.findChildren(QComboBox)])
                self.assertIn(t.judul, teks.replace("\u00a0", " "), (t.alat, t.kunci))
        self.assertGreaterEqual(len(sudah), 22)

    def test_kasus_dan_lembar(self):
        """Yang punya halaman Kasus atau Lembar juga ditemukan pencarian, tanpa kecuali."""
        ada = {(t.alat, t.jenis) for t in self.semua}
        for kunci, a in self.w.alat.items():
            for halaman in ("kasus", "lembar"):
                if halaman in a.buka().halaman:
                    self.assertIn((kunci, halaman), ada)

    def test_kotak(self):
        """Ctrl+K membuka kotaknya. Panah, Enter, dan Esc bekerja."""
        w = self.w
        w.pilih("beranda")
        w.tombol_cari.click()
        k = w.cari
        self.assertTrue(k.isVisible())
        self.assertIn("Contoh", k.kabar.text())
        QTest.keyClicks(k.kolom, "esr")
        self.assertGreater(k.hasil.count(), 3)
        QTest.keyClick(k.kolom, Qt.Key_Down)
        self.assertEqual(k.hasil.currentRow(), 1)
        w.grab()
        QTest.keyClick(k.kolom, Qt.Key_Up)
        QTest.keyClick(k.kolom, Qt.Key_Return)
        self.assertEqual((k.isVisible(), w.terbuka), (False, "lcr"))
        self.assertIn("D, Q, dan ESR", w.alat["lcr"].jendela.sekarang.judul.text())
        w.tombol_cari.click()
        k.kolom.setText("kapasitr")
        self.assertIn("kapasitor", k.kabar.text())
        k.kabar.linkActivated.emit("kapasitor")
        self.assertGreater(k.hasil.count(), 5)
        QTest.keyClick(k.kolom, Qt.Key_Escape)
        self.assertFalse(k.isVisible())


if __name__ == "__main__":
    unittest.main()
