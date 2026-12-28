"""Uji materi DE-5000: setiap tugas dan soal bisa diselesaikan dengan tombol dan jepitannya."""

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtCore import QEvent, QPoint, QPointF, Qt  # noqa: E402
from PyQt5.QtGui import QMouseEvent  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import gambar_lcr as gl  # noqa: E402
import lcr_pelajaran  # noqa: E402
import lcr_ringkasan  # noqa: E402
import lcr_soal  # noqa: E402
import lcr_ujian  # noqa: E402
from alat_lcr import MejaLcr  # noqa: E402
from lcr_komponen import KELOMPOK, SEMUA, kode_tiga, kotak_sortir  # noqa: E402
from lcr_tampilan import Aplikasi  # noqa: E402

app = QApplication.instance() or QApplication([])


def sampai(syarat, lama=4000):
    for _ in range(lama // 10):
        if syarat():
            return True
        QTest.qWait(10)
    return False


def tekan(m, urutan):
    for nama in urutan.split():
        nama, _, kali = nama.partition("*")
        for _ in range(int(kali or 1)):
            assert m.tekan(nama), (nama, m.lcr.mode)


def nolkan(m):
    """CAL lengkap lewat tombolnya."""
    m.jepitan("lepas")
    m._mulai_cal()
    for cara in ("lepas", "satukan"):
        m.jepitan(cara)
        m.tekan("CAL")
        while m.lcr.cal.isdigit():
            m._detak_cal()
        assert m.lcr.cal == "PASS"
        m.tekan("CAL")


def _sortir(m):
    tekan(m, "LCR*2 SORTING SETUP")
    s = m.lcr.sortir
    while m.lcr.angka_sortir() != "10.000":      # panah sampai setiap angkanya cocok
        teks = m.lcr.angka_sortir().rjust(6, "0")
        i = next(i for i in range(6) if teks[i] != "10.000"[i])
        if len(m.lcr.angka_sortir()) < 6:        # 9.xxx: naikkan angka pertamanya dulu
            s["acuan"] = 1.0001e-8
            continue
        while s["angka"] != i:
            m.tekan("SERPAL")
        m.tekan("PC")
    tekan(m, "ENTER SERPAL*2 ENTER")


CARA = {
    "resistor": "POWER", "film": "", "kumparan": "", "kecil": "FREQ*2", "pico": "FREQ*2",
    "elko": "FREQ*3", "cal": nolkan, "shunt": lambda m: (nolkan(m), m.jepitan("pasang")),
    "esr_baik": "LCR*2 DQ*2", "esr_kering": "LCR*2 DQ*2",
    "q_korslet": lambda m: (tekan(m, "LCR FREQ"), m.ambil(1)),
    "paralel": "LCR*2 FREQ*4 SERPAL", "beda": "LCR FREQ SERPAL", "speaker": "LCR*4",
    "trafo": "LCR*4", "rel": lambda m: (tekan(m, "LCR*2 REL"), m.ambil(1)), "sortir": _sortir,
    "muatan": lambda m: (m.kosongkan(), m.jepitan("pasang"), tekan(m, "FREQ*3")),
}


class DasarUji(unittest.TestCase):
    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)

    def tearDown(self):
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])


class UjiTugas(DasarUji):
    def test_semua_tugas(self):
        m = MejaLcr()
        for t in lcr_pelajaran.TUGAS:
            t.siapkan(m.o)
            self.assertTrue(t.uraian and t.cara and t.setelah, t.kunci)
            if CARA[t.kunci] != "":
                self.assertTrue(t.cek(m.o, m), t.kunci)      # belum dikerjakan
            cara = CARA[t.kunci]
            cara(m) if callable(cara) else tekan(m, cara)
            m.hitung()
            self.assertEqual(t.cek(m.o, m), "", t.kunci)
            if t.tanya:
                self.assertGreater(t.jawaban(m), 0, t.kunci)

    def test_muatan(self):
        """Kapasitor berisi yang langsung dijepit dilepas lagi, dengan peringatan."""
        m, t = MejaLcr(), lcr_pelajaran.ModulTugas.KUNCI["muatan"]
        t.siapkan(m.o)
        m.jepitan("pasang")
        self.assertIsNone(m.terpasang)
        self.assertIn("24 V", m.pesan)
        self.assertEqual(t.cek(m.o, m), m.pesan)

    def test_kunci_cocok(self):
        dipakai = [k for p in lcr_pelajaran.DAFTAR if p.halaman == "praktik" for k in p.pilihan]
        self.assertEqual(sorted(dipakai), sorted(t.kunci for t in lcr_pelajaran.TUGAS))
        materi = {p.kunci for p in lcr_pelajaran.DAFTAR}
        self.assertTrue({t[0] for t in lcr_ujian.TEORI} <= materi)
        self.assertTrue(set(lcr_soal.JENIS) <= materi)
        self.assertEqual(set(lcr_pelajaran.BAGIAN) - {"layar", "layar2", "SLOT"},
                         set(gl.TOMBOL) | {f"JACK{n}" for n in gl.JACK})


class UjiSoal(DasarUji):
    def test_jawaban(self):
        acak = random.Random(3)
        for _ in range(1500):
            s = lcr_soal.buat("campur", acak)
            x = lcr_soal.jawaban(s)
            self.assertIsNotNone(x, s)
            self.assertEqual(lcr_soal.periksa(s, x)[0], "tepat", s)
            self.assertEqual(lcr_soal.dari_kunci(lcr_soal.kunci(s)), s)
            self.assertTrue(s.tanya and lcr_soal.langkah(s))
            if s.apa == "%":
                self.assertGreater(abs(x), 2, s)
            # Yang terbaca di layar, sampai angka terakhirnya, juga diterima.
            if s.apa in lcr_soal.NAMA:
                b = lcr_soal.baca(s)
                self.assertEqual(lcr_soal.periksa(s, float(b.angka) / b.batas.kali)[0], "tepat", s)
                self.assertEqual(lcr_soal.baca(s, "AUTO").jenis, s.komponen, s)
            elif s.apa in ("D", "Q"):
                b = lcr_soal.baca(s, kedua=s.apa)
                self.assertEqual(lcr_soal.periksa(s, float(b.angka2))[0], "tepat", s)
        for rusak in ("", "nilai|R|R|1|1|0|7", "aneh|R|R|1|1|0|1000", "nilai|R|R|x|1|0|1000"):
            self.assertIsNone(lcr_soal.dari_kunci(rusak))

    def test_kesalahan_dikenali(self):
        c = lcr_soal.Soal("nilai", "C", "C", 4.7e-5, 4.6e-5, 0.9, 120.0)
        esr = lcr_soal.Soal("rugi", "ESR", "C", 4.7e-5, 4.6e-5, 0.9, 1e3)
        dcr = lcr_soal.Soal("dcr", "DCR", "L", 1e-3, 1e-3, 2.0, 1e4)
        beda = lcr_soal.Soal("selisih", "%", "C", 1e-7, 9.5e-8, 0.4, 1e3)
        for s, x, harap in ((c, 4.6e-8, "satuan"), (c, 3e-5, "baca"),
                            (esr, lcr_soal.baca(esr, kedua="D").nilai2, "kedua"),
                            (beda, 5.0, "tanda"), (beda, 20.0, "baca"), (dcr, 5.0, "baca")):
            status, pesan, salah = lcr_soal.periksa(s, x)
            self.assertNotEqual(status, "tepat")
            self.assertEqual(salah, harap, pesan)
            self.assertIn(salah, lcr_soal.KESALAHAN)

    def test_ujian(self):
        for i in range(200):
            daftar = lcr_ujian.buat(random.Random(i))
            self.assertEqual(len(daftar), sum(n for _, n in lcr_ujian.SUSUNAN))
            for b in daftar:
                self.assertTrue(b.tanya and b.kunci_jawaban and lcr_ujian.nama_materi(b.materi))
                if b.jenis == "teori":
                    self.assertEqual(sum(x for _, x in b.pilihan), 1)
                else:
                    b.jawab_angka(lcr_soal.jawaban(b.isi))
                    self.assertTrue(b.benar and b.dijawab)

    def test_komponen(self):
        self.assertEqual([kode_tiga(x, 1e-12) for x in (2.2e-11, 1e-10, 4.7e-9, 1e-7, 2.2e-6)],
                         ["22", "101", "472", "104", "225"])
        self.assertEqual(sorted(k for d in KELOMPOK.values() for k in d), sorted(SEMUA))
        for i in range(50):
            lulus = sum(abs(k.dut.nilai / 1e-8 - 1) <= 0.05 for k in kotak_sortir(random.Random(i)))
            self.assertIn(lulus, (2, 3, 4))


class UjiMeja(DasarUji):
    def setUp(self):
        super().setUp()
        self.m = MejaLcr()
        self.m.resize(gl.LEBAR, gl.TINGGI)
        self.m.show()
        self.m.awal(komponen=SEMUA["c104"])
        self.addCleanup(self.m.close)

    def _titik(self, x, y):
        m = self.m
        t = QPointF(x, y) * m._skala + m._geser
        return QPoint(round(t.x()), round(t.y()))

    def seret(self, dari, ke):
        QTest.mousePress(self.m, Qt.LeftButton, pos=self._titik(*dari))
        for i in range(1, 9):
            pos = self._titik(*(a + (b - a) * i / 8 for a, b in zip(dari, ke)))
            QApplication.sendEvent(self.m, QMouseEvent(QEvent.MouseMove, pos, Qt.NoButton,
                                                       Qt.LeftButton, Qt.NoModifier))
        QTest.mouseRelease(self.m, Qt.LeftButton, pos=pos)

    def test_seret(self):
        m, (x, y) = self.m, gl.KAKI["a"]
        self.assertIs(m.terpasang, SEMUA["c104"])
        self.seret((x, y + 50), (x - 60, y + 160))
        self.assertIsNone(m.terpasang)
        self.assertLess(m.bacaan.nilai, 1e-13)
        x2, y2 = m._pose["merah"]
        self.seret((x2, y2 + 50), (x, y + 24))
        self.assertIs(m.terpasang, SEMUA["c104"])

    def test_tahan_cal(self):
        """Sebentar tidak cukup. Dua detik membuka menu CAL."""
        x, y, _ = gl.TOMBOL["CAL"]
        catatan = []
        self.m.catatan.connect(catatan.append)
        QTest.mouseClick(self.m, Qt.LeftButton, pos=self._titik(x, y))
        self.assertEqual((self.m.lcr.cal, len(catatan)), ("", 1))
        QTest.mousePress(self.m, Qt.LeftButton, pos=self._titik(x, y))
        self.assertTrue(sampai(lambda: self.m.lcr.cal == "OPEn"))
        QTest.mouseRelease(self.m, Qt.LeftButton, pos=self._titik(x, y))
        self.m.jepitan("lepas")
        self.m.tekan("CAL")
        self.assertTrue(sampai(lambda: self.m.lcr.cal == "PASS", 8000))

    def test_menggambar(self):
        """Setiap komponen dan setiap keadaan layar bisa digambar."""
        m = self.m
        for k in SEMUA.values():
            m.ganti_komponen(k, jepit=not k.muatan)
            m.grab()
        m.awal(komponen=SEMUA["c104"], rak=kotak_sortir(random.Random(1)))
        for urutan in ("LAMPU", "LCR*2 REL", "REL SORTING", "SETUP", "ENTER", "ENTER", "SORTING HOLD",
                       "HOLD LCR LCR"):
            tekan(m, urutan)
            m.grab()
        m._uji_layar = True
        m.grab()
        m.awal(nyala=False)
        m.grab()


class UjiAplikasi(DasarUji):
    def setUp(self):
        super().setUp()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.a = Aplikasi(Path(self.folder.name) / "lcr.json")
        self.a.suara.aktif = False
        self.addCleanup(self.a.close)

    def test_semua_halaman(self):
        self.a.show()
        for kunci in self.a.halaman:
            self.a.pilih(kunci)
            self.a.grab()
        self.assertLessEqual(self.a.minimumSizeHint().height(), 688)

    def test_ukur_dan_harian(self):
        a = self.a
        a.pilih("ukur")
        h = a.sekarang
        for i in range(12):
            s, x = h.soal, lcr_soal.jawaban(h.soal)
            h.jawaban.setText(f"{x * (1 if i % 3 else 5):.15f}")
            h._tombol_ditekan()
            self.assertTrue(h.dijawab)
            self.assertEqual(h.umpan.property("status") == "tepat", bool(i % 3), s)
            h._tombol_ditekan()
        a.pilih("harian")
        h = a.sekarang
        h._tombol_ditekan()
        for _ in range(5):
            h.jawaban.setText(f"{lcr_soal.jawaban(h.soal):.15f}")
            h._tombol_ditekan()
            h._tombol_ditekan()
        self.assertEqual(h.pertanyaan.text(), "Selesai: 5 dari 5 benar")
        self.assertTrue(a.kemajuan.harian_sudah())

    def test_praktik_dan_ujian(self):
        a = self.a
        a.pilih("praktik")
        h = a.sekarang
        h.buka("esr_kering")
        tekan(a.alat, CARA["esr_kering"])
        h._tombol_ditekan()
        h.jawaban.setText(a.alat.bacaan.angka2)
        h._tombol_ditekan()
        self.assertTrue(h.selesai)
        h.buka("muatan")
        a.alat.jepitan("pasang")
        self.assertIn("masih berisi", h.umpan.text())
        a.pilih("ujian")
        h = a.sekarang
        h._tombol_ditekan()
        while h.berjalan:
            b = h.daftar[h.ke]
            if b.jenis == "teori":
                h.pilihan.pilih(next(i for i, (_, x) in enumerate(b.pilihan) if x))
            else:
                h.jawaban.setText(f"{lcr_soal.jawaban(b.isi):.15f}")
            h._tombol_ditekan()
        self.assertEqual(a.kemajuan.data["ujian"][-1]["nilai"], 100)

    def test_pdf(self):
        berkas = Path(self.folder.name) / "r.pdf"
        lcr_ringkasan.simpan(berkas)
        self.assertGreater(berkas.stat().st_size, 20000)


if __name__ == "__main__":
    unittest.main()
