"""Uji aplikasi gabungan. Jalankan: python uji.py"""

import gc
import json
import math
import os
import shutil
import sys
import tempfile
import time
import unittest
import zipfile
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from PyQt5.QtCore import QEvent, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMenu

import ajakan
import cadangan
import hasil
import jendela
import tempat
import versi
from busur import Busur
from jendela import FOLDER, Jendela, folder_kode
from pekan import berturut, pekan, uraian
from pemuat import Pemuat

app = QApplication.instance() or QApplication(sys.argv)


class UjiPemuat(unittest.TestCase):
    def test_terpisah(self):
        mm, osi = (Pemuat(f, f"uji_{i}") for i, f in enumerate(
            (folder_kode()["multimeter"], folder_kode()["osiloskop"])))
        self.assertTrue(hasattr(mm.ambil("gambar"), "bodi"))
        self.assertTrue(hasattr(osi.ambil("gambar"), "BNC"))
        self.assertFalse(hasattr(mm.ambil("gambar"), "BNC"))
        self.assertIs(osi.ambil("halaman").satuan, osi.ambil("satuan"))
        self.assertNotIn("gambar", sys.modules)

    def test_dua_folder(self):
        """Pembangkit memakai modul osiloskop, dan modulnya sendiri didahulukan."""
        osi, sfg = (folder_kode()[k] for k in ("osiloskop", "pembangkit"))
        p = Pemuat((sfg, osi), "uji_sfg")
        self.assertIs(p.ambil("alat_sfg").Osiloskop, p.ambil("alat").Osiloskop)
        self.assertEqual(p.nama["sfg"].parent, sfg)
        self.assertEqual(p.nama["osilo"].parent, osi)

    def test_gagal_tidak_tersimpan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "rusak.py").write_text("x = 1 / 0", encoding="utf-8")
            p = Pemuat(d, "uji_rusak")
            with self.assertRaises(ZeroDivisionError):
                p.ambil("rusak")
            self.assertEqual(p.modul, {})


class UjiPekan(unittest.TestCase):
    HARI = date(2027, 1, 3)             # hari Minggu, minggunya melewati tahun baru

    def test_pekan(self):
        daftar = pekan({"Multimeter": {"2026-12-28": 4, "2027-01-03": 2, "2026-12-27": 9},
                        "Osiloskop": {"2027-01-03": 5, "2027-01-01": 0}}, self.HARI)
        self.assertEqual([h.day for h, _ in daftar], [28, 29, 30, 31, 1, 2, 3])
        self.assertEqual([sum(r.values()) for _, r in daftar], [4, 0, 0, 0, 0, 0, 7])
        self.assertEqual(uraian(*daftar[6]),
                         "Minggu, 3 Januari: 7 kegiatan (multimeter 2, osiloskop 5)")
        self.assertEqual(uraian(*daftar[4]), "Jumat, 1 Januari: tidak ada latihan")

    def test_berturut(self):
        a, b = {"2027-01-02": 1, "2026-12-31": 3}, {"2027-01-01": 2}
        self.assertEqual(berturut({"a": a, "b": b}, self.HARI), 3)       # hari ini belum latihan
        self.assertEqual(berturut({"a": {**a, "2027-01-03": 1}, "b": b}, self.HARI), 4)
        self.assertEqual(berturut({"a": a, "b": b}, date(2027, 1, 4)), 0)
        self.assertEqual(berturut({}, self.HARI), 0)


class UjiTerpasang(unittest.TestCase):
    def test_folder_data(self):
        """Yang dipasang menyimpan di folder pengguna, exe tunggal di sebelahnya sendiri."""
        with tempfile.TemporaryDirectory() as d:
            program, pengguna = Path(d) / "Program", Path(d) / "Pengguna"
            program.mkdir()
            with mock.patch.multiple(sys, frozen=True, executable=str(program / "a.exe"),
                                     create=True), \
                    mock.patch.dict(os.environ, LOCALAPPDATA=str(pengguna)):
                self.assertEqual(jendela.folder_data(), program)
                (program / versi.PENANDA).write_text("x")
                data = jendela.folder_data()
                self.assertEqual(data, pengguna / versi.FOLDER_DATA)
                self.assertEqual({p.name for p in data.iterdir()}, set(FOLDER))
        self.assertEqual(jendela.folder_data(), Path(jendela.__file__).resolve().parents[1])

    def test_naskah(self):
        """Nama di naskah installer sama dengan yang dipakai aplikasinya."""
        folder = Path(jendela.__file__).resolve().parent / "pemasang"
        naskah = (folder / "pemasang.iss").read_text(encoding="utf-8")
        for isi in (f"AppMutex={versi.BERJALAN}\n", f"{{localappdata}}\\{versi.FOLDER_DATA}\"",
                    f'#define Nama "{versi.NAMA}"', f'Source: "{versi.PENANDA}"'):
            self.assertIn(isi, naskah)
        for f, a in Jendela(tempfile.gettempdir()).berkas.items():
            self.assertIn(a.name, naskah, f)
        self.assertRegex(versi.VERSI, r"^\d+\.\d+\.\d+$")
        terjemahan = (folder / "Indonesia.isl").read_text(encoding="utf-8")
        kunci = [x.split("=")[0] for x in terjemahan.splitlines() if "=" in x]
        self.assertEqual(len(kunci), len(set(kunci)))


class UjiBusur(unittest.TestCase):
    UKURAN = ((1274, 491), (1316, 548), (1870, 750), (2510, 1040))

    def test_garis(self):
        """Setiap garis dikenali kembali dari letaknya, dan sisanya bukan garis."""
        for lebar, tinggi in self.UKURAN:
            for banyak in (9, 13, 15):
                b = Busur(lebar, tinggi, banyak)
                for i in range(banyak):
                    self.assertEqual(b.di(*b.titik(i, 40)), i)
                    x, y = b.titik(i, 62)
                    self.assertTrue(0 < x < lebar and 0 < y < tinggi, (lebar, tinggi, i))
                self.assertIsNone(b.di(b.x, b.y - b.jari / 2))
                self.assertGreater(b.kiri, 380)          # ruang untuk ajakan dan dua tombolnya

    def test_alat(self):
        """Alat setinggi atau selebar apa pun berdiri di tepi bawah, di dalam busurnya."""
        for lebar, tinggi in self.UKURAN:
            b = Busur(lebar, tinggi, 13)
            for rasio in (0.28, 0.41, 0.6, 0.86, 1.1, 1.45, 1.9):
                x, y, l, t = b.kotak_alat(rasio)
                self.assertAlmostEqual(t / l, rasio)
                self.assertGreater(y + t, tinggi)
                self.assertLess(math.hypot(x - b.x, b.y - y), b.jari)
                self.assertGreater(max(l / lebar, t / tinggi), 0.3)      # tetap besar


class UjiAjakan(unittest.TestCase):
    def ringkas(self, nama, lulus, semua, hari=(), harian=False, berikut="Lanjut"):
        return {"nama": nama, "lulus": lulus, "semua": semua, "harian": harian,
                "berikut": berikut if lulus < semua else "", "per_hari": dict.fromkeys(hari, 3)}

    def test_utama(self):
        r = self.ringkas
        lab = r("Meja lab", 1, 9, harian=None, berikut="Adaptor")
        baru = {"m": r("Multimeter", 0, 13), "o": r("Osiloskop", 0, 15), "lab": lab}
        a = ajakan.utama(baru)
        self.assertEqual((a.alat, a.tombol, a.uraian),
                         ("m", "Mulai belajar", "Pelajaran 1 dari 13"))
        # Yang terakhir dipelajari didahulukan, walaupun yang lain lebih jauh.
        a = ajakan.utama({"m": r("Multimeter", 9, 13, ["2027-01-01"]),
                          "o": r("Osiloskop", 2, 15, ["2027-01-03"]), "lab": lab})
        self.assertEqual((a.alat, a.tombol), ("o", "Lanjutkan belajar"))
        habis = {"m": r("Multimeter", 13, 13), "lab": lab}
        self.assertEqual((ajakan.utama(habis).alat, ajakan.utama(habis).judul), ("lab", "Adaptor"))
        habis["lab"] = {**r("Meja lab", 9, 9, harian=None), "kasus": "penguat suara"}
        a = ajakan.utama(habis)
        self.assertEqual((a.alat, a.halaman, a.tombol), ("lab", "kasus", "Buka kasus"))
        self.assertIn("penguat suara", a.judul)
        habis["lab"] = r("Meja lab", 9, 9, harian=None)
        self.assertEqual(ajakan.utama(habis).halaman, "lembar")

    def test_untuk(self):
        """Setiap alat punya langkah berikutnya, juga yang bukan ajakan utamanya."""
        r = self.ringkas
        a = ajakan.untuk("lab", r("Meja lab", 1, 9, harian=None, berikut="Adaptor"))
        self.assertEqual((a.judul, a.uraian, a.tombol), ("Adaptor", "Proyek 2 dari 9", "Buka proyek"))
        a = ajakan.untuk("m", r("Multimeter", 13, 13))
        self.assertEqual((a.judul, a.halaman), ("Semua pelajaran lulus", ""))

    def test_salam(self):
        for jam, isi in ((3, "malam"), (5, "pagi"), (11, "siang"), (16, "sore"), (20, "malam")):
            self.assertEqual(ajakan.salam(datetime(2027, 1, 3, jam)),
                             f"Selamat {isi}. Minggu, 3 Januari")


class UjiHasil(unittest.TestCase):
    def test_kalimat(self):
        hari = date(2027, 3, 1)
        for tanggal, isi in (("2027-03-01", "Hari ini"), ("2027-02-28", "Kemarin"),
                             ("2027-02-20", "9 hari lalu"), ("2026-12-05", "05-12-2026")):
            self.assertEqual(hasil.kapan(tanggal, hari_ini=hari), isi)
        self.assertEqual((hasil.kapan(""), hasil.kapan("", True)),
                         ("Belum pernah", "Tidak tercatat"))
        h = {"lulus": 9, "semua": 13, "tugas": (2, 22), "soal": (54, 65), "ujian": [70, 90, 80],
             "terakhir": "2027-03-01", "ada": True, "terlemah": "Baca skala DCA",
             "kesalahan": [("OVP keliru", 2), ("Salah letak koma", 1)]}
        self.assertEqual(hasil.baris(h, hari), ("9 dari 13", "2 dari 22", "83%  (54 dari 65)",
                                                "80  (terbaik 90)", "Hari ini"))
        self.assertEqual(hasil.catatan(h), "Paling perlu dilatih: baca skala DCA. Kesalahan "
                                           "tersering: OVP keliru (2×), salah letak koma (1×).")
        nol = {**h, "lulus": 0, "soal": (0, 0), "ujian": [], "tugas": None}
        self.assertEqual(hasil.baris(nol, hari)[1:4], ("–", "–", "–"))
        self.assertIn("belum ada soal", hasil.total([nol]))
        self.assertIn("18 dari 26 pelajaran dan proyek selesai, 130 soal", hasil.total([h, h]))


class UjiJendela(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "Osiloskop").mkdir()
        (self.d / "Osiloskop" / "osiloskop.json").write_text(
            '{"pelajaran": ["panel", "uji"]}', encoding="utf-8")
        self.w = Jendela(self.d)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.resize(1324, 690)
        self.w.show()
        for a in self.w.alat.values():
            a.pemuat.ambil("suara").winsound = None

    def tearDown(self):
        self.w.close()
        # Yang dibuang dengan deleteLater dituntaskan sekarang. Tanpa ini, memorinya bisa
        # dibersihkan Python di tengah tes berikutnya, dan Qt masih memakainya.
        del self.w
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        app.processEvents()
        gc.collect()
        shutil.rmtree(self.d, ignore_errors=True)

    def dari_beranda(self, kunci, tombol="utama"):
        """Memilih alat di pita, lalu menekan tombol di panggungnya."""
        self.w.pilih("beranda")
        self.w.beranda.ubin[kunci].click()
        self.assertEqual(self.w.beranda.panggung.kunci, kunci)
        getattr(self.w.beranda.panggung, tombol).click()

    def test_kemajuan_dipakai_bersama(self):
        w = self.w
        self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)
        self.assertIn("0 dari", w.beranda.ubin["multimeter"].angka)
        self.dari_beranda("osiloskop")
        osi = w.alat["osiloskop"].jendela
        self.assertEqual(osi.kunci, "pelajaran")
        self.assertEqual(osi.sekarang.terbuka.kunci, "tegangan")
        osi.kemajuan.catat("pelajaran", "tegangan")
        w.pilih("beranda")
        self.assertIn("3 dari", w.beranda.ubin["osiloskop"].angka)
        self.assertIn("tegangan", (self.d / "Osiloskop" / "osiloskop.json").read_text("utf-8"))

    def test_folder_setiap_alat(self):
        """Kemajuan tiap alat ada di foldernya sendiri, dan di luar jika foldernya tidak ada."""
        d = self.d / "lengkap"
        for nama in FOLDER:
            (d / nama).mkdir(parents=True)
        (d / "Multimeter" / "kemajuan.json").write_text('{"pelajaran": ["mengenal"]}', "utf-8")
        w = Jendela(d)
        self.assertEqual([p.parent.name for p in w.berkas.values()], list(FOLDER))
        self.assertEqual(self.w.berkas["multimeter"].parent, self.d)
        for folder in folder_kode().values():
            self.assertTrue((folder / "tampilan.py").exists() or list(folder.glob("*_tampilan.py")))
        w.close()

    def test_harian_dan_semua_halaman(self):
        w = self.w
        self.dari_beranda("multimeter", "kedua")
        self.assertEqual(w.alat["multimeter"].jendela.kunci, "harian")
        for kunci in w.alat:
            w.tombol[kunci].click()
            alat = w.alat[kunci].jendela
            self.assertIs(w.tumpukan.currentWidget(), alat)
            for halaman in alat.halaman:
                alat.pilih(halaman)
                QTest.qWait(5)
                alat.grab()

    def test_beranda(self):
        """Ajakan, pita, dan garis skalanya bekerja, dan muat di layar 1366 x 768."""
        w = self.w
        b, p = w.beranda, w.beranda.panggung
        self.assertEqual((b.terpilih, p.rinci.text()), ("osiloskop", "Pelajaran 3 dari 15"))
        self.assertLessEqual(w.minimumSizeHint().height(), 680)
        self.dari_beranda("osiloskop", "kedua")
        self.assertEqual((w.terbuka, w.alat["osiloskop"].jendela.kunci), ("osiloskop", "harian"))
        self.dari_beranda("osiloskop")
        self.assertEqual(w.alat["osiloskop"].jendela.sekarang.terbuka.kunci, "tegangan")
        w.pilih("beranda")
        batas = time.monotonic() + 15        # digambar satu per satu, lama jika komputer sibuk
        while any(u.citra is None for u in b.ubin.values()) and time.monotonic() < batas:
            QTest.qWait(20)
        self.assertTrue(all(u.citra is not None for u in b.ubin.values()))
        # Klik di pita hanya menggantinya di panggung. Alatnya dibuka dengan mengklik gambarnya.
        QTest.mouseClick(b.ubin["catudaya"], Qt.LeftButton)
        self.assertEqual((w.terbuka, p.kunci), ("beranda", "catudaya"))
        QTest.mouseClick(p, Qt.LeftButton, pos=p._kotak_alat().center().toPoint())
        self.assertEqual(w.terbuka, "catudaya")
        w.pilih("beranda")
        QTest.mouseDClick(b.ubin["lcr"], Qt.LeftButton)
        self.assertEqual(w.terbuka, "lcr")

    def test_soal_ulangan(self):
        """Yang jatuh tempo terlihat di pita dan di panggung, yang masih besok belum."""
        w = self.w
        b, k = w.beranda, w.alat["osiloskop"].kemajuan
        besok = date.fromordinal(date.today().toordinal() + 1).isoformat()
        k.data["ulang"] = {"a": {"tanggal": "2026-01-01"}, "b": {"tanggal": date.today().isoformat()},
                           "c": {"tanggal": besok}}
        k._simpan()
        w.pilih("beranda")
        self.assertEqual((b.ubin["osiloskop"].ulang, b.ubin["multimeter"].ulang), (2, 0))
        self.assertEqual(b.panggung.rinci.text(), "Pelajaran 3 dari 15. 2 soal ulangan menunggu.")
        self.assertIn("2 soal ulangan", b.ubin["osiloskop"].toolTip())
        self.assertFalse(b.ubin["osiloskop"].grab().isNull())
        b.pilih("multimeter")
        self.assertNotIn("ulangan", b.panggung.rinci.text())

    def test_layar_kecil(self):
        """Layar 1366 x 768 dengan skala Windows 125% menyisakan kira-kira 1073 x 534."""
        w = self.w
        w.resize(1073, 534)
        for kunci in ("beranda", "setelan", *w.alat):
            w.pilih(kunci)
            QTest.qWait(20)
            self.assertEqual((w.width(), w.height()), (1073, 534), kunci)
        terakhir = w.tombol_tema.geometry()
        self.assertLessEqual(terakhir.bottom(), w.height())
        w.pilih("setelan")
        kanan = w.setelan.tombol["Pulihkan"]
        self.assertLess(kanan.mapTo(w.setelan, kanan.rect().topRight()).x(), w.setelan.width())
        w.resize(1324, 690)
        QTest.qWait(20)
        self.assertEqual(w.tombol_tema.height(), 40)

    def test_garis_skala(self):
        """Setiap garis membuka pelajarannya, kecuali yang masih terkunci."""
        w = self.w
        b, p = w.beranda, w.beranda.panggung
        w.resize(1324, 690)
        w.pilih("beranda")
        QTest.qWait(30)
        self.assertEqual([x[1:] for x in p.isi[:4]],
                         [(True, True), (True, True), (False, True), (False, False)])

        def klik(nomor):
            QTest.mouseClick(p, Qt.LeftButton, pos=QPointF(*p.busur.titik(nomor, 40)).toPoint())

        klik(7)
        self.assertEqual(w.terbuka, "beranda")
        klik(1)
        osi = w.alat["osiloskop"]
        self.assertEqual((w.terbuka, osi.jendela.sekarang.terbuka.kunci),
                         ("osiloskop", osi.pelajaran[1].kunci))
        w.atur_saklar("terbuka", True)
        w.pilih("beranda")
        klik(7)
        self.assertEqual(osi.jendela.sekarang.terbuka.kunci, osi.pelajaran[7].kunci)
        w.pilih("beranda")
        b.pilih("lab")
        klik(4)
        self.assertEqual((w.terbuka, w.alat["lab"].jendela.kunci), ("lab", "proyek"))

    def test_jarum(self):
        """Jarumnya berhenti di pelajaran berikutnya, dan langsung di sana jika dimatikan."""
        w, p = self.w, self.w.beranda.panggung
        w.pilih("setelan")
        self.assertNotEqual(p._ayun.state(), p._ayun.Running)    # diam saat tidak terlihat
        w.pilih("beranda")
        self.assertEqual(p._ayun.state(), p._ayun.Running)
        self.assertLess(p.jarum, 2 / 14)
        QTest.qWait(1300)
        self.assertAlmostEqual(p.jarum, 2 / 14)
        w.pilih("setelan")
        w.setelan.kotak["gelombang"].click()
        w.pilih("beranda")
        self.assertNotEqual(p._ayun.state(), p._ayun.Running)
        self.assertAlmostEqual(p.jarum, 2 / 14)
        lain = Jendela(self.d)
        self.assertFalse(lain.gelombang)
        lain.close()

    def test_pekan(self):
        """Kegiatan di alat mana pun langsung terlihat di grafik beranda."""
        w, grafik = self.w, self.w.beranda.pekan.grafik
        self.assertEqual(w.beranda.pekan.lama.text(), "Belum ada latihan pekan ini")
        self.assertFalse(grafik.grab().isNull())                         # minggu yang masih kosong
        w.pilih("multimeter")
        k = w.alat["multimeter"].jendela.kemajuan
        k.catat("OHM", True)
        k.catat_lulus("bagian")
        w.pilih("catudaya")
        w.alat["catudaya"].jendela.kemajuan.catat_baca("volt", False)
        w.pilih("beranda")
        self.assertEqual(grafik.daftar[6][1], {"Multimeter analog": 2, "Catu daya": 1})
        self.assertEqual(w.beranda.pekan.lama.text(), "1 hari berturut-turut")
        self.assertFalse(grafik.grab().isNull())

    def test_peralihan(self):
        """Tampilan lama memudar lalu hilang, dan pilihan mematikannya diingat."""
        w = self.w
        lapisan = lambda: [x for x in w.tumpukan.children() if type(x).__name__ == "Lapisan"]
        w.pilih("osiloskop")
        w.pilih("beranda")
        w.pilih("osiloskop")
        self.assertLessEqual(len([x for x in lapisan() if x.isVisible()]), 1)
        w.pilih("setelan")
        QTest.qWait(500)
        self.assertEqual(lapisan(), [])
        w.setelan.kotak["peralihan"].click()
        w.pilih("beranda")
        self.assertEqual(lapisan(), [])
        lain = Jendela(self.d)
        lain.pilih("setelan")
        self.assertFalse(lain.setelan.kotak["peralihan"].isChecked())
        self.assertFalse(lain.alat["lab"].pemuat.ambil("peralihan").aktif)
        lain.close()

    def test_lebar_halaman(self):
        """Setelah tema diganti, isi setiap halaman tetap muat di panelnya."""
        w = self.w
        w.atur_saklar("peralihan", False)
        w.atur_tema(False)
        for kunci, a in w.alat.items():
            w.pilih(kunci)
            for halaman in a.jendela.halaman:
                a.jendela.pilih(halaman)
        w.atur_tema(True)
        for kunci, a in w.alat.items():
            w.pilih(kunci)
            for halaman, h in a.jendela.halaman.items():
                a.jendela.pilih(halaman)
                QApplication.processEvents()
                ruang = h.parentWidget().width()
                self.assertLessEqual(h.minimumSizeHint().width(), ruang, (kunci, halaman))

    def test_salinan_peralihan(self):
        """Halaman yang memudar berlatar sama dengan aslinya, supaya tidak berkilat."""
        w = self.w
        for gelap in (True, False):
            w.atur_tema(gelap)
            w.atur_saklar("peralihan", False)
            w.pilih("multimeter")
            j = w.alat["multimeter"].jendela
            j.pilih("belajar")
            QTest.qWait(40)
            t = j.tumpukan
            sudut = t.mapTo(w, t.rect().bottomRight()) - t.rect().bottomRight()
            asli = w.grab().toImage().pixelColor(sudut.x() + 2, sudut.y() + t.height() - 3)
            w.atur_saklar("peralihan", True)
            j.pilih("kemajuan")
            salinan = next(x for x in t.children() if type(x).__name__ == "Lapisan").gambar
            self.assertEqual(salinan.toImage().pixelColor(2, t.height() - 3).name(), asli.name())

    def _isi_kemajuan(self):
        """Multimeter dan osiloskop punya hasil belajar dan buatan pengguna sendiri."""
        w = self.w
        w.pilih("multimeter")
        k = w.alat["multimeter"].jendela.kemajuan
        k.catat("OHM", True)
        k.catat("OHM", False, "koma")
        k.catat_lulus("bagian")
        k.tambah_catatan({"tanggal": "2027-01-01", "teks": "baterai 9 V"})
        k = w.alat["osiloskop"].kemajuan                 # belum dibuka, langsung ke berkasnya
        k.catat_baca("vpp", True)
        k.simpan_rakitan("milikku", {"bagian": []})

    def test_hasil_belajar(self):
        self._isi_kemajuan()
        w, h = self.w, self.w.setelan.hasil
        w.pilih("setelan")
        kolom = lambda i: [h.tabel.item(i, k).text() for k in range(6)]
        self.assertEqual(kolom(0), ["Multimeter analog", "1 dari 13", "–", "50%  (1 dari 2)", "–",
                                    "Hari ini"])
        self.assertEqual(kolom(3)[1:4], ["2 dari 15", "0 dari 22", "100%  (1 dari 1)"])
        self.assertEqual(kolom(7)[1:], ["0 dari 9", "0 dari 8", "–", "–", "Belum pernah"])
        self.assertIn("3 soal dijawab, 67% benar", h.total.text())
        for i, (kunci, nama, _) in enumerate(h.alat):
            h.tabel.selectRow(i)
            self.assertIn(nama.lower(), h.judul.text())
            kali = 1 if kunci == "lab" else 3            # proyek hanya tulisan, tanpa batang
            self.assertEqual(len(h.jenis), kali * len(w.alat[kunci].hasil()["jenis"]))
            self.assertLess(w.setelan.minimumSizeHint().height(), 650, nama)
            self.assertEqual(h.tombol_ulang.isEnabled(), i in (0, 3), nama)

    def test_atur_ulang(self):
        """Yang diatur ulang hanya alat yang dipilih, dan cadangannya bisa dipulihkan."""
        self._isi_kemajuan()
        w = self.w
        w.setelan.saklar.emit("suara", False)
        w.pilih("setelan")
        w.setelan.hasil.tabel.selectRow(0)
        w._tanya_ulang = lambda nama: (False, True)
        w.setelan.hasil.tombol_ulang.click()             # dibatalkan
        self.assertEqual(list(self.d.glob("*.zip")), [])
        self.assertEqual(w.alat["multimeter"].hasil()["lulus"], 1)
        w._tanya_ulang = lambda nama: (True, False)
        w.setelan.hasil.tombol_ulang.click()
        k = w.alat["multimeter"].kemajuan
        self.assertFalse(k.ada_hasil())
        self.assertEqual((k.per_hari(), len(k.data["catatan"]), k.setelan("suara", True)),
                         ({}, 1, False))
        self.assertEqual(w.alat["osiloskop"].hasil()["lulus"], 2)
        self.assertFalse(w.setelan.hasil.tombol_ulang.isEnabled())
        self.assertIn("dimulai dari awal", w.kabar.text())
        lama, = self.d.glob("*.zip")
        w.pilih("multimeter")                            # jendelanya dibuka lagi dari awal
        self.assertEqual(w.alat["multimeter"].jendela.kemajuan.jumlah("OHM"), (0, 0))
        w.pulihkan_cadangan(lama)
        self.assertEqual(w.alat["multimeter"].hasil()["soal"], (1, 2))

    def test_atur_ulang_semua(self):
        self._isi_kemajuan()
        w = self.w
        w.pilih("setelan")
        w._tanya_ulang = lambda nama: (True, True)
        w.setelan.hasil.tombol_semua.click()
        self.assertFalse(any(a.kemajuan.ada_hasil() for a in w.alat.values()))
        self.assertEqual((w.alat["multimeter"].kemajuan.data["catatan"],
                          w.alat["osiloskop"].kemajuan.data["rakitan"]), ([], {}))
        self.assertFalse(w.setelan.hasil.tombol_semua.isEnabled())
        # Cadangan yang gagal ditulis membatalkan semuanya.
        self._isi_kemajuan()
        asli, cadangan.simpan = cadangan.simpan, lambda *_: (_ for _ in ()).throw(OSError())
        try:
            w.atur_ulang(["multimeter"], "multimeter")
        finally:
            cadangan.simpan = asli
        self.assertTrue(w.alat["multimeter"].kemajuan.ada_hasil())
        self.assertIn("tidak ada yang diatur ulang", w.kabar.text())

    def test_saklar(self):
        """Suara dan gerak arus berlaku di alat yang sudah dan yang belum dibuka."""
        w = self.w
        w.pilih("osiloskop")
        w.pilih("setelan")
        self.assertEqual([k for k, x in w.setelan.kotak.items() if not x.isChecked()], ["terbuka"])
        for kunci in ("suara", "arus"):
            w.setelan.kotak[kunci].click()
        osi = w.alat["osiloskop"].jendela
        self.assertEqual((osi.suara.aktif, osi.alat.arus_terlihat), (False, False))
        for kunci in ("multimeter", "lab"):
            self.assertFalse(w.alat[kunci].buka().suara.aktif, kunci)
        self.assertFalse(w.alat["lab"].jendela.alat.arus_terlihat)
        osi.tombol_suara.click()                         # satu alat dinyalakan lagi dari panelnya
        w.pilih("setelan")
        self.assertFalse(w.setelan.kotak["suara"].isChecked())
        w.setelan.kotak["suara"].click()
        self.assertTrue(w.alat["multimeter"].jendela.suara.aktif)

    def test_ganti_bahasa(self):
        """Pilihannya tersimpan, lalu main.py diminta membuka jendelanya lagi dari awal."""
        w = self.w
        w.pilih("setelan")
        QTimer.singleShot(0, w.setelan.tombol_bahasa["en"].click)
        batas = QTimer(interval=5000, singleShot=True, timeout=app.quit)
        batas.start()                                    # supaya tidak menggantung jika gagal
        hasil_akhir = app.exec_()
        batas.stop()
        self.assertEqual(hasil_akhir, jendela.MUAT_ULANG)
        self.assertEqual(tempat.bahasa_tersimpan(self.d), "en")
        self.assertEqual(w.terbuka, "setelan")           # halaman yang dibuka lagi nanti

    def test_buka_semua_pelajaran(self):
        """Berlaku saat pertama kali dinyalakan, dan tersimpan di kemajuan semua alat."""
        w = self.w
        w.pilih("setelan")
        for nyala in (True, False):
            w.setelan.kotak["terbuka"].click()
            for a in w.alat.values():
                self.assertEqual(a.kemajuan.setelan("terbuka", False), nyala)
            self.assertEqual(w.alat["osiloskop"].buka().halaman["pelajaran"].boleh(5), nyala)

    def test_warna_tabel(self):
        """Tabelnya ikut gelap, juga jika temanya sudah berganti sebelum halamannya dibuka."""
        for awal, ditukar in ((True, False), (False, False), (True, True), (False, True)):
            (self.d / "tampilan.json").write_text(json.dumps({"gelap": awal, "peralihan": False}))
            lain = Jendela(self.d)
            lain.setAttribute(Qt.WA_DontShowOnScreen)
            lain.resize(1324, 690)
            lain.show()
            if ditukar:
                lain.tombol_tema.click()
            lain.pilih("setelan")
            QTest.qWait(30)
            t = lain.setelan.hasil.tabel
            latar = t.viewport().grab().toImage().pixelColor(t.width() - 40, 5 * 38 - 60)
            self.assertEqual(latar.lightness() < 128, awal != ditukar, (awal, ditukar))
            lain.close()

    def test_pilih_tema(self):
        w, tombol = self.w, self.w.setelan.tombol_tema
        w.pilih("setelan")
        self.assertTrue(tombol["terang"].isChecked())
        tombol["gelap"].click()
        self.assertTrue(w.gelap)
        w.tombol_tema.click()                            # dari rel, tombol di halaman ini mengikuti
        self.assertTrue(tombol["terang"].isChecked())
        asli = jendela.windows_gelap
        try:
            jendela.windows_gelap = lambda: True
            tombol["windows"].click()
            self.assertTrue(w.gelap and w.ikut_windows)
            jendela.windows_gelap = lambda: False        # Windows berganti sebelum dibuka lagi
            lain = Jendela(self.d)
            self.assertFalse(lain.gelap)
            lain.pilih("setelan")
            self.assertTrue(lain.setelan.tombol_tema["windows"].isChecked())
            lain.close()
        finally:
            jendela.windows_gelap = asli

    def test_perbesaran(self):
        """Titik di bawah mouse tidak bergeser, dan mejanya tidak pernah lepas dari kanvas."""
        for kunci in ("osiloskop", "catudaya", "multimeter", "pembangkit"):
            self.w.pilih(kunci)
            a = self.w.alat[kunci].jendela.alat
            z, titik = a.lensa, QPointF(500, 330)
            tetap = (titik - a._geser) / a._skala
            for kali in (1.2, 1.7, 2.6):
                z.atur(kali, titik)
                beda = tetap * a._skala + a._geser - titik
                self.assertLess(beda.manhattanLength(), 3, (kunci, kali))
            for sudut in (QPointF(0, 0), QPointF(a.width(), a.height())):
                z.pusat = sudut * 9 - QPointF(4000, 3000)
                z.terapkan()
                meja = QRectF(a._geser.x(), a._geser.y(), z.lebar * a._skala, z.tinggi * a._skala)
                self.assertTrue(meja.adjusted(-1, -1, 1, 1).contains(QRectF(a.rect())), kunci)
            self.assertTrue(z.tombol.isVisible())
            z.atur(99)
            self.assertLess(z.kali, 4)
            z.tombol.click()
            self.assertEqual((z.kali, z.tombol.isVisible()), (1.0, False))

    def test_meja_lab(self):
        w = self.w
        self.assertEqual(w.beranda.ubin["lab"].angka, "0 dari 9")
        self.assertIn("proyek", w.beranda.ubin["lab"].accessibleName())
        self.dari_beranda("lab")
        lab = w.alat["lab"].jendela
        self.assertEqual((w.terbuka, lab.kunci), ("lab", "proyek"))
        lab.kemajuan.data["proyek"]["led"] = {"tanggal": "2026-12-27", "nilai": [], "kurva": []}
        w.pilih("beranda")
        self.assertEqual(w.beranda.ubin["lab"].angka, "1 dari 9")

    def test_multimeter_digital(self):
        """CD800a punya kemajuan sendiri, dan ikut di beranda, setelan, dan cadangan."""
        w = self.w
        ubin = w.beranda.ubin["digital"]
        self.assertIn("0 dari 13", ubin.angka)
        self.dari_beranda("digital")
        j = w.alat["digital"].jendela
        self.assertEqual((w.terbuka, j.kunci, j.sekarang.terbuka.kunci), ("digital", "belajar",
                                                                          "panel"))
        j.kemajuan.catat_lulus("panel")
        j.kemajuan.catat("satuan", True)
        self.dari_beranda("digital", "kedua")
        self.assertEqual(j.kunci, "harian")
        w.pilih("beranda")
        self.assertIn("1 dari 13", ubin.angka)
        self.assertIn("0 dari 13", w.beranda.ubin["multimeter"].angka)
        h = w.alat["digital"].hasil()
        self.assertEqual((h["lulus"], h["soal"]), (1, (1, 1)))
        self.assertIn("Membaca satuan", [x[0] for x in h["jenis"]])
        w.simpan_cadangan(self.d / "c.zip")
        self.assertIn("digital", cadangan.periksa(self.d / "c.zip", w.berkas)[1])

    def test_lcr_dan_logika(self):
        """Dua alat yang memakai kerangka osiloskop: kemajuan sendiri, harian, setelan, cadangan."""
        w = self.w
        for kunci, jumlah, jenis, nama in (("lcr", 12, "rugi", "D, Q, dan ESR"),
                                           ("logika", 12, "i2c", "I²C")):
            ubin = w.beranda.ubin[kunci]
            self.assertIn(f"0 dari {jumlah}", ubin.angka)
            self.dari_beranda(kunci)
            j = w.alat[kunci].jendela
            self.assertEqual((w.terbuka, j.kunci), (kunci, "pelajaran"))
            j.kemajuan.catat("pelajaran", "panel")
            j.kemajuan.catat_baca(jenis, True, "")
            self.dari_beranda(kunci, "kedua")
            self.assertEqual(j.kunci, "harian")
            w.pilih("beranda")
            self.assertIn(f"1 dari {jumlah}", ubin.angka)
            h = w.alat[kunci].hasil()
            self.assertEqual((h["lulus"], h["soal"]), (1, (1, 1)))
            self.assertIn(nama, [x[0] for x in h["jenis"]])
            self.assertIn("0 dari", w.beranda.ubin["digital"].angka)
        w.simpan_cadangan(self.d / "c.zip")
        self.assertLessEqual({"lcr", "logika"}, set(cadangan.periksa(self.d / "c.zip", w.berkas)[1]))

    def test_kasus_meja_lab(self):
        """Kasus dihitung sebagai soal, dan tidak mengubah hitungan proyeknya."""
        w = self.w
        w.pilih("lab")
        lab = w.alat["lab"].jendela
        lab.pilih("kasus")
        lab.kemajuan.catat_latihan("kedip", False)
        lab.kemajuan.catat_latihan("kedip", True)
        h = w.alat["lab"].hasil()
        self.assertEqual((h["soal"], h["lulus"], h["semua"]), ((1, 2), 0, 9))
        self.assertEqual([x for x in h["jenis"] if x[1]],
                         [("Kasus: lampu kedip IC 555", True, "selesai")])
        w.pilih("setelan")
        self.assertEqual(w.setelan.hasil.tabel.item(7, 3).text(), "50%  (1 dari 2)")
        w.atur_ulang(["lab"], "meja lab")
        self.assertEqual(w.alat["lab"].hasil()["soal"], (0, 0))

    def test_beranda_mengenalkan_kasus(self):
        """Tombol kedua Meja lab, lalu ajakan utama setelah semua pelajaran dan proyek selesai."""
        w, p = self.w, self.w.beranda.panggung
        self.dari_beranda("lab", "kedua")
        lab = w.alat["lab"].jendela
        self.assertEqual((w.terbuka, lab.kunci), ("lab", "kasus"))
        self.assertIn("0 dari 6", p.kedua.toolTip())
        for a in w.alat.values():
            k = a.kemajuan
            if a is w.alat["lab"]:
                k.data["proyek"] = {p.kunci: {} for p in a.pelajaran}
            else:
                k.data["pelajaran"] = [p.kunci for p in a.pelajaran]
            k._simpan()
        lab.pilih("proyek")
        w.pilih("beranda")
        self.assertEqual((p.kunci, p.judul.text()), ("lab", "Cari kerusakannya: adaptor radio"))
        self.assertTrue(p.kedua.isHidden())              # sama dengan tombol utamanya
        p.utama.click()
        self.assertEqual((w.terbuka, lab.kunci), ("lab", "kasus"))
        lab.pilih("proyek")
        w.pilih("beranda")
        w.beranda.pilih("multimeter")
        self.assertEqual(p.judul.text(), "Semua pelajaran lulus")
        for x in w.alat["lab"].pemuat.ambil("kasus_lab").DAFTAR:
            lab.kemajuan.catat_latihan(x.kunci, True)
        w.pilih("beranda")
        self.assertIn("lembar kerja", p.rinci.text())
        self.assertIn("✓", p.kedua.text())
        p.utama.click()
        self.assertEqual((w.terbuka, lab.kunci), ("lab", "lembar"))

    def test_menu_multimeter(self):
        """Menu batas ukur memakai tema yang sama, bekerja dengan klik, dan tidak menumpuk."""
        w = self.w
        w.atur_tema(True)
        w.pilih("lab")
        j = w.alat["lab"].jendela
        j.pilih("lab")
        m = j.alat.layar_meter
        for induk, anak in (("DCA", "DCA 25m"), ("Ω", "Ω ×100")):
            m._buka_menu()
            menu = QApplication.activePopupWidget()
            self.assertLess(menu.grab().toImage().pixelColor(6, menu.height() // 2).lightness(), 100)
            a = next(a for a in menu.actions() if a.text() == induk)
            QTest.mouseClick(menu, Qt.LeftButton, pos=menu.actionGeometry(a).center())
            QTest.qWait(300)
            b = next(b for b in a.menu().actions() if b.text() == anak)
            QTest.mouseClick(a.menu(), Qt.LeftButton, pos=a.menu().actionGeometry(b).center())
            QTest.qWait(60)
            self.assertEqual(j.alat.meter_lab.nama, anak)
        self.assertEqual([x for x in j.children() if isinstance(x, QMenu)], [])

    def test_tema(self):
        """Tema gelap berlaku di semua alat, diingat, dan bisa diganti dari panel mana pun."""
        w = self.w
        w.tombol["multimeter"].click()
        w.tombol_tema.click()
        w.tombol["catudaya"].click()                     # dibuka setelah temanya berganti
        for kunci in ("multimeter", "catudaya"):
            self.assertIn("#262e35", w.alat[kunci].jendela.styleSheet(), kunci)
        self.assertIn("#262e35", w.beranda.styleSheet())
        lain = Jendela(self.d)
        self.assertTrue(lain.gelap)
        lain.close()
        w.alat["catudaya"].jendela.tombol_tema.click()
        self.assertFalse(w.gelap)
        for a in ("multimeter", "catudaya"):
            self.assertNotIn("#262e35", w.alat[a].jendela.styleSheet())
        (self.d / "tampilan.json").write_text("rusak", encoding="utf-8")
        self.assertFalse(w._setelan("gelap", False))

    def test_cadangan(self):
        """Simpan, ubah kemajuannya, lalu pulihkan: kembali seperti semula."""
        w, zip_ = self.w, self.d / "c.zip"
        w.alat["osiloskop"].buka()
        kartu = self.d / "Osiloskop" / "kartu_sd"
        kartu.mkdir(exist_ok=True)
        (kartu / "A0001.CSV").write_text("isi", encoding="utf-8")
        w.simpan_cadangan(zip_)
        self.assertIn("Kemajuan 1 alat", w.kabar.text())
        w.alat["osiloskop"].jendela.kemajuan.catat("pelajaran", "tegangan")
        (kartu / "A0001.CSV").write_text("berubah", encoding="utf-8")
        w.pulihkan_cadangan(zip_)
        self.assertIsNone(w.alat["osiloskop"].jendela)
        self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)
        self.assertEqual((kartu / "A0001.CSV").read_text("utf-8"), "isi")
        lama, = self.d.glob("Sebelum dipulihkan*.zip")
        _, isi = cadangan.periksa(lama, w.berkas)    # yang tertimpa masih bisa diambil lagi
        self.assertIn(b"tegangan", isi["osiloskop"]["osiloskop.json"])

    def test_cadangan_ditolak(self):
        asli = (self.d / "Osiloskop" / "osiloskop.json").read_bytes()
        info = json.dumps({"ciri": cadangan.CIRI, "versi": 1, "waktu": "2026-12-27T10:00:00"})
        for i, isi in enumerate((
                {"a.txt": "x"}, {"isi.json": "{}"},
                {"isi.json": info, "../jahat.py": "x"},
                {"isi.json": info, "osiloskop/../../jahat.py": "x"},
                {"isi.json": info, "osiloskop/main.py": "x"},
                {"isi.json": info, "lain/lain.json": "{}"},
                {"isi.json": info, "osiloskop/osiloskop.json": "bukan json"},
                {"isi.json": info, "osiloskop/osiloskop.json": "[1]"})):
            f = self.d / f"{i}.zip"
            with zipfile.ZipFile(f, "w") as z:
                for nama, teks in isi.items():
                    z.writestr(nama, teks)
            with self.assertRaises(cadangan.CadanganRusak, msg=str(isi)):
                cadangan.pulihkan(f, self.w.berkas, self.d)
        (self.d / "bukan.zip").write_text("x", encoding="utf-8")
        self.w.pulihkan_cadangan(self.d / "bukan.zip")
        self.assertIn("bukan cadangan", self.w.kabar.text())
        self.assertEqual((self.d / "Osiloskop" / "osiloskop.json").read_bytes(), asli)
        self.assertEqual(list(self.d.glob("Sebelum*")), [])

    def _jendela_baru(self, nama="baru"):
        """Jendela kedua seperti pada pemasangan baru: foldernya ada, isinya belum."""
        d = self.d / nama
        for n in FOLDER:
            (d / n).mkdir(parents=True, exist_ok=True)
        w = Jendela(d)
        w.setAttribute(Qt.WA_DontShowOnScreen)
        self.addCleanup(w.deleteLater)
        return w

    def test_tawaran_muncul_sekali(self):
        self.assertTrue(self.w.beranda.tawaran.isHidden())       # sudah ada kemajuannya
        w = self._jendela_baru()
        self.assertFalse(w.beranda.tawaran.isHidden())
        self.assertTrue(w.beranda.pekan.isHidden())
        self.assertFalse(self._jendela_baru().beranda.tawaran.isHidden())    # belum dijawab
        w.beranda.tawaran.tombol["Mulai baru"].click()
        self.assertTrue(w.beranda.tawaran.isHidden())
        self.assertFalse(w.beranda.pekan.isHidden())
        w.tombol_tema.click()                                    # menyimpan pilihan lain
        self.assertTrue(self._jendela_baru().beranda.tawaran.isHidden())

    def test_tawaran_setelah_belajar_atau_atur_ulang(self):
        w = self._jendela_baru()
        w.alat["lab"].kemajuan.ubah_setelan("suara", False)      # setelan bukan kemajuan
        w.pilih("beranda")
        self.assertFalse(w.beranda.tawaran.isHidden())
        w.alat["osiloskop"].kemajuan.catat("pelajaran", "panel")
        w.pilih("beranda")
        self.assertTrue(w.beranda.tawaran.isHidden())
        w.atur_ulang(["osiloskop"], "osiloskop")
        w.pilih("beranda")
        self.assertTrue(w.beranda.tawaran.isHidden())
        # Versi 1.0.0 belum mencatat pilihannya, tetapi meninggalkan cadangan ini.
        lama = self.d / "lama"
        lama.mkdir()
        (lama / "Sebelum diatur ulang 2026-12-27 19.11.30.zip").write_bytes(b"")
        self.assertTrue(self._jendela_baru("lama").beranda.tawaran.isHidden())

    def test_salin_dari_folder(self):
        """Dari subfolder tiap alat, juga dari folder yang semua berkasnya bercampur."""
        kartu = self.d / "Osiloskop" / "kartu_sd"
        kartu.mkdir()
        (kartu / "A0001.CSV").write_text("isi", encoding="utf-8")
        (self.d / "Lab").mkdir()
        (self.d / "Lab" / "lab.json").write_text('{"setelan": {"suara": false}}', "utf-8")
        campur = self.d / "campur"
        campur.mkdir()
        shutil.copy(self.d / "Osiloskop" / "osiloskop.json", campur)
        for i, asal in enumerate((self.d, campur)):
            sebelum = {p: p.read_bytes() for p in asal.rglob("*") if p.is_file()}
            w = self._jendela_baru(f"tujuan{i}")
            w.alat["osiloskop"].buka()                           # memegang kemajuan yang kosong
            w.salin_lama(str(asal))
            self.assertIn("Kemajuan osiloskop sudah disalin", w.kabar.text())
            self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)
            self.assertEqual(w.alat["osiloskop"].buka().kemajuan.data["pelajaran"],
                             ["panel", "uji"])
            self.assertTrue(w.beranda.tawaran.isHidden())
            self.assertEqual({p: p.read_bytes() for p in sebelum}, sebelum)
            self.assertEqual((w.data / "Osiloskop" / "kartu_sd" / "A0001.CSV").is_file(), i == 0)

    def test_salin_ke_folder_bercampur(self):
        """Exe tunggal di folder kosong: tidak ada subfolder tiap alat."""
        d = self.d / "exe"
        d.mkdir()
        w = Jendela(d)
        self.addCleanup(w.deleteLater)
        w.salin_lama(str(self.d))
        self.assertIn("panel", (d / "osiloskop.json").read_text("utf-8"))
        self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)

    def test_salin_dari_cadangan(self):
        self.w.simpan_cadangan(self.d / "c.zip")
        w = self._jendela_baru()
        w.salin_lama(str(self.d / "c.zip"))
        self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)
        self.assertEqual(list(w.data.glob("Sebelum*")), [])      # tidak ada yang tertimpa

    def test_salin_ditolak(self):
        """Yang salah pilih diberi tahu, dan tidak ada yang tertulis."""
        w = self._jendela_baru()
        w.simpan_cadangan(self.d / "kosong.zip")
        (self.d / "bukan.zip").write_text("x", encoding="utf-8")
        (self.d / "tanpa").mkdir()
        for nama in ("belum", "ulang"):
            (self.d / nama).mkdir()
            (self.d / nama / "osiloskop.json").write_text('{"pelajaran": []}', "utf-8")
        (self.d / "ulang" / "Sebelum diatur ulang 2026-12-27 19.11.30.zip").write_bytes(b"")
        rusak = []
        for i, isi in enumerate((b"bukan json", b"[1]", b"\xff\xfe")):
            d = self.d / f"rusak{i}"
            (d / "Multimeter").mkdir(parents=True)
            (d / "Multimeter" / "kemajuan.json").write_bytes(isi)
            shutil.copytree(self.d / "Osiloskop", d / "Osiloskop")     # yang ini utuh
            rusak.append((d, "rusak"))
        semua = list(w.data.rglob("*"))
        for asal, pesan in ((self.d / "tanpa", "Tidak ada kemajuan di folder itu"),
                            (w.data, "Tidak ada kemajuan di folder itu"),
                            (self.d / "belum", "masih kosong"),
                            (self.d / "ulang", "lewat Pilih cadangan"),
                            (self.d / "kosong.zip", "belum berisi kemajuan"),
                            (self.d / "bukan.zip", "bukan cadangan"),
                            (self.d / "hilang.zip", "bukan cadangan"), *rusak):
            w.kabar.setText("")
            w.salin_lama(str(asal))
            self.assertIn(pesan, w.kabar.text(), asal)
            self.assertFalse(w.beranda.tawaran.isHidden())
        with mock.patch.object(cadangan, "BATAS_UKURAN", 5):
            w.salin_lama(str(self.d))
        self.assertIn("rusak", w.kabar.text())
        with mock.patch.object(cadangan.os, "replace", side_effect=OSError()):
            w.salin_lama(str(self.d))
        self.assertIn("tidak bisa ditulis", w.kabar.text())
        self.assertEqual(list(w.data.rglob("*")), semua)

    def test_tombol_tawaran(self):
        """Tombolnya membuka dialog. Dialog yang dibatalkan tidak mengubah apa pun."""
        self.w.simpan_cadangan(self.d / "c.zip")
        for tombol, fungsi, batal, hasil_ in (
                ("Pilih folder lama", "getExistingDirectory", "", str(self.d)),
                ("Pilih cadangan", "getOpenFileName", ("", ""), (str(self.d / "c.zip"), ""))):
            w = self._jendela_baru(tombol)
            for isi, tersisa in ((batal, True), (hasil_, False)):
                with mock.patch.object(jendela.QFileDialog, fungsi, return_value=isi):
                    w.beranda.tawaran.tombol[tombol].click()
                self.assertEqual(not w.beranda.tawaran.isHidden(), tersisa, tombol)
            self.assertIn("2 dari", w.beranda.ubin["osiloskop"].angka)

    def test_tinggi_beranda(self):
        """Tawarannya tidak boleh membuat jendela lebih tinggi dari layar 1366 x 768."""
        w = self._jendela_baru()
        self.assertLessEqual(w.minimumSizeHint().height(), 688)

    def test_sebutan(self):
        self.assertEqual([jendela._sebut(x) for x in (["a"], ["a", "b"], ["a", "b", "c"])],
                         ["a", "a dan b", "a, b, dan c"])

    def test_pencatat(self):
        w = self.w
        w.pencatat.pantau(w)
        w.tombol["osiloskop"].click()
        # Jendela uji tersembunyi, jadi Qt tidak meneruskan klik ini ke tombolnya.
        for jenis, tombol in ((QEvent.MouseButtonPress, Qt.LeftButton),
                              (QEvent.MouseButtonRelease, Qt.NoButton)):
            app.sendEvent(w.windowHandle(), QMouseEvent(jenis, QPointF(25, 128), Qt.LeftButton,
                                                        tombol, Qt.NoModifier))
        self.assertTrue(any("tekan kiri (25, 128)" in x for x in w.pencatat.kejadian),
                        w.pencatat.kejadian)
        try:
            raise RuntimeError("uji coba")
        except RuntimeError as e:
            w.pencatat.galat(type(e), e, e.__traceback__)
        self.assertIn("Ada masalah", w.kabar.text())
        teks = (self.d / "catatan_galat.txt").read_text(encoding="utf-8")
        for isi in ("RuntimeError: uji coba", "Dibuka: osiloskop, pelajaran", "tekan kiri (25, 128)",
                    "uji.py"):
            self.assertIn(isi, teks)
        w.tombol["setelan"].click()
        t = w.setelan.tombol["Catatan masalah"]
        self.assertEqual(t.text(), "Catatan masalah (1)")
        self.assertIn("1 masalah tercatat", t.toolTip())
        w.simpan_catatan(self.d / "catatan.txt")
        self.assertIn("uji coba", (self.d / "catatan.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
