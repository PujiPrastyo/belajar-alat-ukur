"""Uji materi logic analyzer: tugas dan soal bisa diselesaikan lewat PulseView dan kabelnya."""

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
from PyQt5.QtGui import QMouseEvent, QWheelEvent  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import gambar_la as gla  # noqa: E402
import la_pelajaran  # noqa: E402
import la_ringkasan  # noqa: E402
import la_soal  # noqa: E402
import la_ujian  # noqa: E402
import pembaca  # noqa: E402
from alat_la import MejaLogika  # noqa: E402
from jalur import PAPAN  # noqa: E402
from la_tampilan import Aplikasi  # noqa: E402
from pulseview import KOLOM, PENGGARIS, teks_beda  # noqa: E402

app = QApplication.instance() or QApplication([])


def pilih(kotak, nilai):
    """Memilih satu nilai di QComboBox seperti dengan mouse."""
    kotak.setCurrentIndex(kotak.findData(nilai))
    kotak.activated.emit(kotak.currentIndex())


def pasang_pembaca(m, jenis, **isi):
    m.pv.tambah_pembaca(jenis)
    for kunci, nilai in isi.items():
        pilih(m.pv.pilih_pembaca[kunci], nilai)
    m.pv.tutup()


def picu(m, **isi):
    for nama, jenis in isi.items():
        m.pv.buka_label("kanal", int(nama[1:]), QPoint(KOLOM, 60))
        m.pv.tombol_picu[jenis].click()
    m.pv.tutup()


def kursor(m, kanal, dari, ke):
    """Kursor di dua tepi: (menuju tingkat, urutan ke berapa)."""
    if m.sesi.kursor is None:
        m.pv.tombol["kursor"].click()
    r, hasil = m.sesi.rekaman, []
    for tingkat, urutan in (dari, ke):
        i = r.picu
        for _ in range(urutan + 1):
            i = r.kanal[kanal].tepi_sesudah(i + 1, tingkat)
        hasil.append(r.waktu(i))
    m.sesi.kursor = tuple(hasil)


def _kenal(m):
    m.pv.alat.click()
    m.pv.driver.setCurrentIndex(1)
    m.pv.pindai.click()
    m.pv.setuju.click()


def _alias(m):
    pilih(m.pv.laju, 24e6)
    m.pv.tombol_rekam.click()
    kursor(m, 0, (1, 0), (1, 1))


def _kabel(**isi):
    return lambda m: (m.pasang_kabel(**isi), m.pv.tombol_rekam.click())


CARA = {
    "kenal": _kenal, "kabel": _kabel(GND="GND", D0="TX"), "alias": _alias,
    "panjang": lambda m: (pilih(m.pv.banyak, 100_000), m.pv.tombol_rekam.click()),
    "picu": lambda m: (picu(m, D0="f"), m.pv.tombol_rekam.click()),
    "picu_dua": lambda m: (picu(m, D0="1", D1="0", D2="0", D3="1"), m.pv.tombol_rekam.click()),
    "pwm": lambda m: kursor(m, 0, (1, 0), (0, 1)) if _naik_dulu(m) else kursor(m, 0, (1, 0), (0, 0)),
    "servo": lambda m: kursor(m, 0, (1, 0), (1, 1)),
    "teks": lambda m: pasang_pembaca(m, "uart", rx=0, baud=9600, format="ascii"),
    "baud": lambda m: pasang_pembaca(m, "uart", rx=0, baud=38400),
    "alamat": lambda m: pasang_pembaca(m, "i2c", scl=0, sda=1),
    "nack": lambda m: pasang_pembaca(m, "i2c", scl=0, sda=1),
    "flash": lambda m: pasang_pembaca(m, "spi", clk=1, miso=3, mosi=2, cs=0),
    "mode": lambda m: pasang_pembaca(m, "spi", clk=1, miso=3, mosi=2, cs=0, cpha=1),
    "suhu1w": lambda m: pasang_pembaca(m, "onewire", owr=0),
    "duty": lambda m: pasang_pembaca(m, "pwm", data=0),
    "tanpa_gnd": _kabel(GND="GND"), "lemah": _kabel(GND="GND", D0="TX"),
    "pantul": lambda m: (picu(m, D0="f"), m.pv.tombol_rekam.click()),
    "rs232": _kabel(GND="GND", D0="TTL"),
}


def _naik_dulu(m):
    """Tepi turun pertama ada sebelum tepi naik pertama."""
    k, i = m.sesi.rekaman.kanal[0], m.sesi.rekaman.picu + 1
    return k.tepi_sesudah(i, 0) < k.tepi_sesudah(i, 1)


class DasarUji(unittest.TestCase):
    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)

    def tearDown(self):
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])


class UjiTugas(DasarUji):
    def test_semua_tugas(self):
        m = MejaLogika(random.Random(2))
        for _ in range(3):                                   # saat mulai merekamnya acak
            for t in la_pelajaran.TUGAS:
                t.siapkan(m.o)
                self.assertTrue(t.uraian and t.cara and t.setelah, t.kunci)
                self.assertTrue(t.cek(m.o, m), t.kunci)      # belum dikerjakan
                CARA[t.kunci](m)
                self.assertEqual(t.cek(m.o, m), "", t.kunci)
                if t.tanya:
                    self.assertGreater(t.jawaban(m), 0, t.kunci)

    def test_jawaban_byte(self):
        """Jawaban byte di tugasnya sama dengan yang benar-benar terbaca."""
        m = MejaLogika(random.Random(4))
        for kunci, awalan, ke in (("teks", "RX data", 0), ("baud", "RX data", 0), ("alamat",
                                                                                   "Address", 0),
                                  ("nack", "Address", 0), ("flash", "MISO", 1), ("mode", "MISO", 1),
                                  ("suhu1w", "", 2)):
            t = la_pelajaran.ModulTugas.KUNCI[kunci]
            t.siapkan(m.o)
            CARA[kunci](m)
            self.assertEqual(m.sesi.pembaca[-1].nilai(awalan)[ke], t.jawaban(m), kunci)

    def test_tegangan(self):
        """Pin 12 V ditolak dengan peringatan."""
        m, t = MejaLogika(), la_pelajaran.ModulTugas.KUNCI["rs232"]
        t.siapkan(m.o)
        m.pasang_kabel(GND="GND", D0="DB9")
        self.assertIsNone(m.kabel[0])
        self.assertIn("12 V", m.pesan)
        self.assertEqual(t.cek(m.o, m), m.pesan)

    def test_kunci_cocok(self):
        dipakai = [k for p in la_pelajaran.DAFTAR if p.halaman == "praktik" for k in p.pilihan]
        self.assertEqual(sorted(dipakai), sorted(t.kunci for t in la_pelajaran.TUGAS))
        materi = {p.kunci for p in la_pelajaran.DAFTAR}
        self.assertTrue({t[0] for t in la_ujian.TEORI} <= materi)
        self.assertTrue(set(la_soal.JENIS) <= materi)


class UjiSoal(DasarUji):
    def _terbaca(self, m, s):
        """Jawaban yang diperoleh dari rekamannya, bukan dari soalnya."""
        r = m.sesi.rekaman
        if s.jenis == "kursor":
            k, i = r.kanal[0], r.picu
            turun, naik = k.tepi_sesudah(i, 0), k.tepi_sesudah(i + 1, 1)
            lebar, periode = (turun - i) / r.laju, (naik - i) / r.laju
            return {"lebar": lebar, "frek": 1 / periode, "duty": 100 * lebar / periode}[s.apa]
        if s.apa == "baud":
            t = r.kanal[0].tepi
            return r.laju / min(b - a for a, b in zip(t, t[1:]))
        kanal = {"uart": {"rx": 0}, "i2c": {"scl": 0, "sda": 1},
                 "spi": {"cs": 0, "clk": 1, "mosi": 2, "miso": 3}}[s.jenis]
        p = pembaca.Pembaca(s.jenis)
        p.kanal.update(kanal)
        if s.jenis == "uart":
            p.pilihan["baud"] = s.frek
        p.baca(r)
        ke, awalan = {"byte": (0, "RX data"), "alamat": (0, "Address"), "data": (1, "Address"),
                      "mosi": (0, "MOSI"), "miso": (1, "MISO")}[s.apa]
        return p.nilai(awalan)[ke]

    def test_jawaban(self):
        from la_halaman import siapkan_soal
        m, acak = MejaLogika(random.Random(1)), random.Random(3)
        for _ in range(250):
            s = la_soal.buat("campur", acak)
            siapkan_soal(m, s)
            self.assertIsNotNone(m.sesi.rekaman, s)
            x = self._terbaca(m, s)
            self.assertEqual(la_soal.periksa(s, x)[0], "tepat", (s, x))
            self.assertEqual(la_soal.periksa(s, s.jawaban)[0], "tepat", s)
            self.assertEqual(la_soal.dari_kunci(la_soal.kunci(s)), s)
            self.assertTrue(s.tanya and la_soal.langkah(s))
        for rusak in ("", "uart|byte|9600|900|1", "aneh|byte|9600|1|1", "uart|apa|9600|1|1",
                      "uart|byte|x|1|1"):
            self.assertIsNone(la_soal.dari_kunci(rusak), rusak)

    def test_kesalahan_dikenali(self):
        k = la_soal.Soal("kursor", "lebar", 1000.0, 25)
        f = la_soal.Soal("kursor", "frek", 1000.0, 25)
        u = la_soal.Soal("uart", "byte", 9600.0, 0x48, 0x41)
        i = la_soal.Soal("i2c", "alamat", 1e5, 0x68, 0x10)
        b = la_soal.Soal("uart", "baud", 9600.0, 0x55, 0x41)
        for s, x, harap in ((k, 2.5e-7, "satuan"), (k, 1e-3, "tukar"), (k, 3e-4, "baca"), (f, 4000,
                                                                                           "tukar"),
                            (u, 0x12, "urut"), (u, 0x41, "urut"), (u, 0x99, "baud"), (i, 0xD0, "rw"),
                            (b, 4800, "baud")):
            status, pesan, salah = la_soal.periksa(s, x)
            self.assertNotEqual(status, "tepat")
            self.assertEqual(salah, harap, pesan)
            self.assertIn(salah, la_soal.KESALAHAN)
        self.assertEqual([la_soal.baca_heks(t) for t in ("0x9F", "9f", " 9Fh ")], [0x9F] * 3)
        with self.assertRaises(ValueError):
            la_soal.baca_heks("xyz")

    def test_ujian(self):
        for i in range(200):
            daftar = la_ujian.buat(random.Random(i))
            self.assertEqual(len(daftar), sum(n for _, n in la_ujian.SUSUNAN))
            for b in daftar:
                self.assertTrue(b.tanya and b.kunci_jawaban and la_ujian.nama_materi(b.materi))
                if b.jenis == "teori":
                    self.assertEqual(sum(x for _, x in b.pilihan), 1)
                else:
                    b.jawab_angka(b.isi.jawaban)
                    self.assertTrue(b.benar and b.dijawab)


class UjiMeja(DasarUji):
    def setUp(self):
        super().setUp()
        self.m = MejaLogika(random.Random(6))
        self.m.resize(960, 690)
        self.m.show()
        self.m.awal("uart", laju=1e6, banyak=100_000)
        self.addCleanup(self.m.close)

    def seret(self, w, dari, ke):
        QTest.mousePress(w, Qt.LeftButton, pos=dari)
        for i in range(1, 9):
            pos = dari + (ke - dari) * i / 8
            QApplication.sendEvent(w, QMouseEvent(QEvent.MouseMove, pos, Qt.NoButton, Qt.LeftButton,
                                                  Qt.NoModifier))
        QTest.mouseRelease(w, Qt.LeftButton, pos=ke)

    def test_seret_kabel(self):
        b = self.m.bangku

        def titik(x, y):
            t = QPointF(x, y) * b.skala + b.geser
            return QPoint(round(t.x()), round(t.y()))
        pin = gla.letak_pin(self.m.papan)
        self.seret(b, titik(*gla.PARKIR["GND"]), titik(*pin["GND"]))
        self.seret(b, titik(*gla.PARKIR[0]), titik(*pin["TX"]))
        self.assertEqual({k: v for k, v in self.m.kabel.items() if v}, {"GND": "GND", 0: "TX"})
        self.seret(b, titik(pin["TX"][0], pin["TX"][1] + 8), titik(300, 60))
        self.assertIsNone(self.m.kabel[0])

    def test_kursor_dan_zoom(self):
        m, j = self.m, self.m.pv.jejak
        m.pasang_kabel(GND="GND", D0="TX")
        picu(m, D0="f")
        m.pv.tombol_rekam.click()
        j.ke(-2e-4, 8e-4)
        m.pv.tombol["kursor"].click()
        r = m.sesi.rekaman
        naik = r.waktu(r.kanal[0].tepi_sesudah(r.picu + 1, 1))
        y = PENGGARIS + 60
        for i, t in enumerate((0.0, naik)):          # dilepas 5 piksel di sebelahnya, lalu menempel
            self.seret(j, QPoint(round(j.x(m.sesi.kursor[i])), y), QPoint(round(j.x(t)) + 5, y))
        self.assertAlmostEqual(m.sesi.beda, naik, places=9)
        self.assertEqual(teks_beda(2.5e-4), "250 µs / 4 kHz")
        lama = j.per_piksel
        QApplication.sendEvent(j, QWheelEvent(QPointF(300, 100), QPointF(300, 100), QPoint(),
                                              QPoint(0, 120),
                                              Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        self.assertLess(j.per_piksel, lama)
        m.pv.tombol["muat"].click()
        self.assertAlmostEqual(j.per_piksel * j.lebar, r.lama)

    def test_menunggu(self):
        """Pemicu yang belum terpenuhi menunggu, lalu merekam sendiri begitu kabelnya terpasang."""
        m = self.m
        picu(m, D0="r")
        m.pv.tombol_rekam.click()
        self.assertEqual((m.sesi.menunggu, m.pv.tombol_rekam.text()), (True, "Stop"))
        m.pasang_kabel(GND="GND", D0="TX")
        self.assertEqual((m.sesi.menunggu, m.pv.tombol_rekam.text()), (False, "Run"))
        self.assertTrue(m.sesi.rekaman.dipicu)

    def test_menggambar(self):
        """Semua papan, semua pembaca, dan semua kotak setelan bisa digambar."""
        m = self.m
        for kunci, p in PAPAN.items():
            pin = [n for n, j in p.pin.items() if n != "GND" and j.volt < 5.3]
            for laju in (20e3, 24e6):
                m.awal(kunci, {"GND": "GND", **dict(enumerate(pin))}, laju=laju, banyak=100_000)
                m.rekam()
                for j in pembaca.NAMA:
                    m.pv.tambah_pembaca(j)
                    m.grab()
                m.pv.jejak.ke_bawah()
                m.grab()
        for nama in ("probe", "kunci"):
            m.pv.tombol[nama].click()
            m.grab()
        m.pv.alat.click()
        m.grab()

    def test_bagian(self):
        """Setiap bagian latihan mengenal bisa diklik di tempatnya."""
        m = self.m
        m.mode_kenali = True
        dapat = []
        m.bagian.connect(dapat.append)
        for nama in la_pelajaran.BAGIAN:
            kotak = m.letak_bagian(nama)
            titik = kotak.center().toPoint()
            if nama == "kanal":
                titik = kotak.topLeft().toPoint() + QPoint(14, 15)
            QTest.mouseClick(m.tirai, Qt.LeftButton, pos=titik)
            m.tunjuk = nama
            m.grab()
        self.assertEqual(dapat, list(la_pelajaran.BAGIAN))


class UjiAplikasi(DasarUji):
    def setUp(self):
        super().setUp()
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.a = Aplikasi(Path(self.folder.name) / "logika.json")
        self.a.suara.aktif = False
        self.addCleanup(self.a.close)

    def test_semua_halaman(self):
        self.a.show()
        for kunci in self.a.halaman:
            self.a.pilih(kunci)
            self.a.grab()
        self.assertLessEqual(self.a.minimumSizeHint().height(), 688)
        self.assertLessEqual(self.a.minimumSizeHint().width(), 990)

    def _tulis(self, h, s, benar=True):
        x = s.jawaban
        if s.satuan == "hex":
            h.jawaban.setText(f"0x{x if benar else (x + 37) % 256:02X}")
        else:
            h.jawaban.setText(f"{x * (1 if benar else 1.7):.12f}" if s.satuan != "baud" else
                              f"{x if benar else 300:g}")

    def test_baca_dan_harian(self):
        a = self.a
        a.pilih("baca")
        h = a.sekarang
        for i in range(12):
            self._tulis(h, h.soal, bool(i % 3))
            h._tombol_ditekan()
            self.assertEqual(h.umpan.property("status") == "tepat", bool(i % 3), h.soal)
            h._tombol_ditekan()
        a.pilih("harian")
        h = a.sekarang
        h._tombol_ditekan()
        for _ in range(5):
            self._tulis(h, h.soal)
            h._tombol_ditekan()
            h._tombol_ditekan()
        self.assertEqual(h.pertanyaan.text(), "Selesai: 5 dari 5 benar")
        self.assertTrue(a.kemajuan.harian_sudah())

    def test_praktik_dan_ujian(self):
        a = self.a
        a.pilih("praktik")
        h = a.sekarang
        h.buka("teks")
        CARA["teks"](a.alat)
        h._tombol_ditekan()
        h.jawaban.setText("49")
        h._tombol_ditekan()
        self.assertFalse(h.selesai)
        h.jawaban.setText("0x48")
        h._tombol_ditekan()
        self.assertTrue(h.selesai)
        h.buka("rs232")
        a.alat.pasang_kabel(GND="GND", D0="DB9")
        self.assertIn("DB9", h.umpan.text())
        a.pilih("ujian")
        h = a.sekarang
        h._tombol_ditekan()
        while h.berjalan:
            b = h.daftar[h.ke]
            self.assertEqual(a.alat.terkunci, b.jenis == "teori")
            if b.jenis == "teori":
                h.pilihan.pilih(next(i for i, (_, x) in enumerate(b.pilihan) if x))
            else:
                self._tulis(h, b.isi)
            h._tombol_ditekan()
        self.assertEqual(a.kemajuan.data["ujian"][-1]["nilai"], 100)
        self.assertFalse(a.alat.terkunci)

    def test_bebas(self):
        a = self.a
        a.pilih("bebas")
        h = a.sekarang
        for kunci in PAPAN:
            h.pilih.setCurrentIndex(h.pilih.findData(kunci))
            h._ganti()
            h._pasang()
            a.alat.pv.tombol_rekam.click()
            self.assertIsNotNone(a.alat.sesi.rekaman, kunci)

    def test_pdf(self):
        berkas = Path(self.folder.name) / "r.pdf"
        la_ringkasan.simpan(berkas)
        self.assertGreater(berkas.stat().st_size, 20000)


if __name__ == "__main__":
    unittest.main()
