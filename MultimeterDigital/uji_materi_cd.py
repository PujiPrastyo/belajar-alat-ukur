"""Uji pelajaran, soal, dan halaman CD800a. Jalankan: python uji_materi_cd.py"""

import random
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Multimeter"))
sys.path.append(str(Path(__file__).resolve().parent.parent / "Osiloskop"))   # lembar kerjanya

from PyQt5.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import benda as bnd  # noqa: E402
import cd_halaman  # noqa: E402
import cd_pelajaran  # noqa: E402
import cd_ringkasan  # noqa: E402
import cd_soal  # noqa: E402
import cd_tampilan  # noqa: E402
import gambar_cd as gc  # noqa: E402
import suara  # noqa: E402
from cd800a import FUNGSI  # noqa: E402

suara.winsound = None
app = QApplication.instance() or QApplication(sys.argv)
galat = []
sys.excepthook = lambda *a: (galat.append(a), sys.__excepthook__(*a))    # galat di dalam slot Qt


class UjiMateri(unittest.TestCase):
    def test_pelajaran(self):
        d = cd_pelajaran.DAFTAR
        self.assertEqual(len({p.kunci for p in d}), len(d))
        halaman = {k for _, isi in cd_tampilan.Aplikasi.KELOMPOK for k, _, _ in isi} | {"kenali"}
        self.assertLessEqual({p.halaman for p in d}, halaman)
        for p in d:
            if p.halaman == "praktik":
                self.assertEqual(cd_soal.kategori(cd_soal.acak_benda(hanya=p.pilihan)), p.pilihan)
        for t in cd_pelajaran.TEORI:
            self.assertEqual(len(set(t.pilihan)), 3, t.tanya)
        for m in cd_pelajaran.MISI:
            self.assertEqual(len(set(m.pilihan)), 3, m.judul)

    def test_soal(self):
        acak = random.Random(5)
        for _ in range(400):
            s = cd_soal.buat(acak.choice(("satuan", "teliti", "teori", "fungsi")), acak)
            if s.kunci:
                self.assertEqual(cd_soal.dari_kunci(s.kunci).kunci, s.kunci)
            if s.jenis in ("satuan", "teliti"):
                self.assertTrue(s.periksa(s.hasil)[0], s.tanya)
                self.assertFalse(s.periksa(s.hasil * 1000)[0])
                self.assertLess(s.isi.nilai, s.isi.batas.penuh)
                self.assertNotIn("OL", s.isi.teks)
        for _ in range(60):
            u = cd_soal.buat_ujian(acak)
            self.assertEqual(len(u), 10)
            kunci = [s.kunci for s in u if s.kunci]
            self.assertEqual(len(set(kunci)), len(kunci))

    def test_harian(self):
        k = cd_soal.KemajuanCd(Path(tempfile.mkdtemp()) / "digital.json")
        s = cd_soal.buat("teliti", random.Random(1))
        k.catat_ulang(s.kunci, False)
        besok = date.today() + timedelta(days=1)
        self.assertIn(s.kunci, [x.kunci for x in cd_soal.susun(k, random.Random(2), besok)])
        self.assertEqual(len(cd_soal.susun(k, random.Random(3))), 5)

    def test_baca_angka(self):
        for teks, satuan, hasil in (("4,7 kΩ", "kΩ", 4700), ("4700", "Ω", 4700), ("4.70", "kΩ", 4700),
                                    ("150mV", "mV", 0.15), ("0,15 V", "mV", 0.15), ("30 %", "%", 30),
                                    ("-1,56 V", "V", -1.56), ("2,2 MΩ", "MΩ", 2.2e6),
                                    ("100 nF", "nF", 1e-7), ("1 kHz", "kHz", 1000)):
            self.assertAlmostEqual(cd_halaman.baca_angka(teks, satuan) / hasil, 1, places=6, msg=teks)
        for teks, satuan in (("", "V"), ("abc", "V"), ("5 V", "kΩ"), ("5 xV", "V"), ("1,2,3", "V")):
            self.assertIsNone(cd_halaman.baca_angka(teks, satuan), teks)


class UjiJendela(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        cls.w = cd_tampilan.Aplikasi(cls.d / "digital.json")
        cls.w.setAttribute(Qt.WA_DontShowOnScreen)
        cls.w.resize(1274, 690)
        cls.w.show()
        cls.w.alat.goyang = False
        import peralihan
        peralihan.aktif = False

    def tearDown(self):
        self.assertEqual(galat, [])

    def tunggu(self, syarat, lama=4000):
        while lama > 0 and not syarat():
            QTest.qWait(20)
            lama -= 20
        self.assertTrue(syarat())

    def tempel(self, *titik):
        a = self.w.alat
        a.tempel(*titik)
        self.tunggu(lambda: all(a.kontak.values()))

    def klik(self, titik, lama=0):
        a = self.w.alat
        t = (QPointF(titik) * a._skala + a._geser).toPoint()
        QTest.mousePress(a, Qt.LeftButton, pos=QPoint(t))
        QTest.qWait(lama)
        QTest.mouseRelease(a, Qt.LeftButton, pos=QPoint(t))

    def test_mouse(self):
        """Sakelar dan kelima tombolnya, termasuk RANGE yang ditahan."""
        w, a = self.w, self.w.alat
        w.pilih("bebas")
        import math
        for posisi, sudut in gc.SUDUT.items():
            r, x = 60, math.radians(sudut)
            self.klik(QPointF(gc.KENOP.x() + r * math.sin(x), gc.KENOP.y() - r * math.cos(x)))
            self.assertEqual(a.mesin.posisi, posisi)
        a.putar("OHM")
        for fungsi in ("DIODA", "BUNYI", "CAP", "OHM"):
            self.klik(gc.TOMBOL["SELECT"])
            self.assertEqual(a.fungsi, fungsi)
        a.putar("V")
        self.klik(gc.TOMBOL["RANGE"])
        self.assertIsNotNone(a.mesin.manual)
        self.klik(gc.TOMBOL["RANGE"], 1100)
        self.assertIsNone(a.mesin.manual)
        self.klik(gc.TOMBOL["HOLD"])
        self.assertIsNotNone(a.mesin.tahan)
        self.klik(gc.TOMBOL["HOLD"])
        self.klik(gc.TOMBOL["HZ"])
        self.assertEqual(a.fungsi, "HZ")

    def test_praktik(self):
        """Setiap jenis benda bisa diselesaikan dengan menyalin isi layarnya."""
        w, a, h = self.w, self.w.alat, self.w.halaman["praktik"]
        w.pilih("praktik")
        for hanya in ("DCV", "ACV", "OHM", "CAP", "DCA", "HZ"):
            h.hanya, h.benda = hanya, None
            h.benda_baru()
            h.tombol.click()
            self.assertIn("mati", h.umpan.text())
            a.ke_fungsi(h.benda.fungsi)
            h.tombol.click()
            self.assertEqual(h.umpan.property("status"), "tepat", hanya)
            if hanya == "CAP":
                self.tunggu(lambda: a._di_laci("merah"))
                a.tekan("REL")
                h.tombol.click()
            self.tempel()
            h.tombol.click()
            self.assertEqual(h.sekarang, "baca", (hanya, h.umpan.text()))
            h.jawaban.setText(f"{a.bacaan.angka} {a.bacaan.satuan}")
            h.tombol.click()
            self.assertEqual((h.selesai, h.umpan.property("status")), (True, "tepat"), hanya)
            self.assertEqual(w.kemajuan.jumlah(hanya)[0], 1)

    def test_komponen(self):
        """Hasil ukurnya cocok dengan kesimpulan setiap komponen dan kondisinya."""
        w, a, h = self.w, self.w.alat, self.w.halaman["komponen"]
        w.pilih("komponen")
        layar = {}
        for kelas, (_, isi) in h.ISI.items():
            fungsi = {bnd.Kabel: "BUNYI", cd_soal.KapasitorFilm: "CAP"}.get(kelas, "DIODA")
            for kondisi in isi:
                h.benda = kelas(kondisi)
                h._siapkan()
                a.ke_fungsi(fungsi)
                titik = {bnd.Dioda: ("anoda", "katoda"), bnd.Transistor: ("B", "E")}.get(kelas, ())
                if kelas is bnd.Transistor and kondisi == "korslet":
                    titik = ("C", "E")
                self.tempel(*titik)
                layar[kelas.__name__, kondisi] = a.bacaan.angka
                h.pilihan.setCurrentIndex(h.pilihan.findData(kondisi))
                h.tombol.click()
                self.assertEqual(h.umpan.property("status"), "tepat", (kelas, kondisi))
        self.assertAlmostEqual(float(layar["Dioda", "baik"]), 0.65, delta=0.02)
        self.assertEqual({v for (_, k), v in layar.items() if k == "putus"} - {"0.12"}, {"OL"})
        self.assertAlmostEqual(float(layar["KapasitorFilm", "baik"]), 1.0, delta=0.01)
        self.assertEqual((layar["KapasitorFilm", "korslet"], layar["KapasitorFilm", "putus"]),
                         ("OL", "0.12"))

    def test_cek(self):
        """Setiap gangguan terlihat dari langkah pemeriksaannya."""
        w, a, h = self.w, self.w.alat, self.w.halaman["cek"]
        w.pilih("cek")
        for jenis in h.PILIHAN:
            h.benda = cd_halaman.Gangguan(jenis)
            h._siapkan()
            self.assertEqual(a.bacaan.kode == "off", jenis == "tidur", jenis)
            h.tombol.click()
            if jenis != "baterai":
                self.assertIn("Uji dulu", h.umpan.text(), jenis)
            a.tekan("SELECT") if jenis == "tidur" else None
            a.ke_fungsi("BUNYI")
            a.satukan()
            self.tunggu(lambda: a.menyatu)
            self.assertEqual(a.bacaan.bunyi, jenis != "kabel", jenis)
            a.ke_fungsi("DCA")
            self.tempel()
            self.assertEqual(a.bacaan.kode, {"sekring": "sekring", "kabel": "lepas"}.get(jenis, "pas"))
            h.pilihan.setCurrentIndex(h.pilihan.findData(jenis))
            h.tombol.click()
            self.assertEqual(h.umpan.property("status"), "tepat", jenis)

    def test_rangkaian_dan_kasus(self):
        w, a, h = self.w, self.w.alat, self.w.halaman["rangkaian"]
        w.pilih("rangkaian")
        h.benda = bnd.Rangkaian(next(iter(bnd.Rangkaian.KERUSAKAN)))
        h._siapkan()
        self.assertNotIn("DCV", h.petunjuk.text())
        a.ke_fungsi("DCV")
        self.tempel("A", "E")
        self.assertTrue(h.sudah_ukur)
        self.assertEqual(set(h.PETUNJUK), {k.kunci for k in bnd.RANGKAIAN})
        w.pilih("kasus")
        h = w.halaman["kasus"]
        a.ke_fungsi("ACV" if h.benda.kunci in ("ADAPTOR", "RUMAH") else "DCV")
        self.tempel()
        self.tunggu(lambda: h.ukuran)
        kunci, isi = next(iter(h.ukuran.items()))
        self.assertRegex(kunci, "–")
        self.assertRegex(isi, r"[\d.]+ m?V")

    def test_ujian_dan_harian(self):
        """Menjawab semuanya dengan benar memberi nilai penuh."""
        w = self.w
        for nama in ("ujian", "harian"):
            w.pilih(nama)
            h = w.halaman[nama]
            h.tombol.click()
            for _ in range(len(h.soal)):
                s = h.soal[h.ke]
                if s.jenis == "fungsi":
                    w.alat.ke_fungsi(s.isi.fungsi)
                elif s.jenis == "teori":
                    benar = s.isi.pilihan[0]
                    for i in range(3):
                        h.pilihan._grup.button(i).setChecked(True)
                        if h.pilihan.terpilih().replace("\u00a0", " ") == benar:
                            break
                else:
                    h.jawaban.setText(cd_soal.koma(s.hasil))
                h.tombol.click()
                self.assertTrue(s.benar, (s.jenis, s.jawaban))
                if nama == "harian":
                    h.tombol.click()
        self.assertEqual(w.kemajuan.nilai_ujian()[0], 100)
        self.assertTrue(w.kemajuan.harian_sudah())

    def test_semua_halaman(self):
        w = self.w
        for k, h in w.halaman.items():
            w.pilih(k)
            QTest.qWait(30)
            self.assertLessEqual(h.minimumSizeHint().width(), 294, k)
        w.pilih("bebas")
        h = w.halaman["bebas"]
        for i in range(len(h.BENDA)):
            h.pilih.setCurrentIndex(i)
            h.ganti_benda()
            for posisi, isi in FUNGSI.items():
                for f in isi:
                    w.alat.ke_fungsi(f)
                    w.alat.grab()
        cd_ringkasan.simpan(self.d / "r.pdf")
        self.assertGreater((self.d / "r.pdf").stat().st_size, 20000)


if __name__ == "__main__":
    unittest.main()
