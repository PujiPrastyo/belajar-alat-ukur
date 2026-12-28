"""Uji berkas .sr PulseView: membuka, menyimpan, dan menebak protokolnya. python uji_berkas_sr.py"""

import os
import random
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from PyQt5.QtWidgets import QApplication  # noqa: E402

import berkas_sr  # noqa: E402
from jalur import PAPAN  # noqa: E402
from la_tampilan import Aplikasi  # noqa: E402
from logika import Sesi, jalur_terpasang  # noqa: E402

app = QApplication.instance() or QApplication([])


def rekam(papan, kabel, laju=4e6, banyak=100_000, pemicu=None):
    s = Sesi(random.Random(3))
    s.laju, s.banyak, s.pemicu = laju, banyak, pemicu or {}
    s.rekam(jalur_terpasang(PAPAN[papan], {"GND": "GND", **kabel}))
    return s


class UjiBerkas(unittest.TestCase):
    def setUp(self):
        self.tempat = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempat.cleanup)
        self.d = Path(self.tempat.name)

    def buat(self, meta, data=(b"\x00\x01\x03\x02",), versi="2", nama="logic-1-{}"):
        b = self.d / "x.sr"
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("version", versi)
            z.writestr("metadata", meta)
            for i, x in enumerate(data, 1):
                z.writestr(nama.format(i), x)
        return b

    META = ("[global]\nsigrok version=0.5.2\n\n[device 1]\ncapturefile=logic-1\ntotal probes=8\n"
            "samplerate=1 MHz\ntotal analog=0\nprobe1=SCL\nprobe2=SDA\nunitsize=1\n")

    def test_bolak_balik(self):
        """Yang disimpan lalu dibuka lagi sama persis."""
        for papan, kabel in (("i2c", {0: "SCL", 1: "SDA"}), ("spi", {0: "CS", 3: "CLK", 7: "MOSI"})):
            s = rekam(papan, kabel, 24e6)
            berkas_sr.tulis(self.d / "a.sr", s.rekaman, s.nama)
            r = berkas_sr.baca(self.d / "a.sr").rekaman
            self.assertEqual((r.laju, r.banyak), (s.rekaman.laju, s.rekaman.banyak))
            for i in range(8):
                self.assertEqual((r.kanal[i].awal, r.kanal[i].tepi),
                                 (s.rekaman.kanal[i].awal, list(s.rekaman.kanal[i].tepi)), (papan, i))

    def test_susunan_sigrok(self):
        """Potongan yang disambung, kanal yang dimatikan, 16 kanal, dan berkas bentuk lama."""
        isi = berkas_sr.baca(self.buat(self.META, (b"\x00\x01", b"\x03\x02\x02")))
        self.assertEqual((isi.nama, isi.rekaman.banyak, isi.rekaman.laju), ({0: "SCL", 1: "SDA"}, 5,
                                                                            1e6))
        self.assertEqual([isi.rekaman.kanal[i].tepi for i in (0, 1)], [[1, 3], [2]])
        lompat = self.META.replace("probe2=SDA", "probe6=CS")
        isi = berkas_sr.baca(self.buat(lompat, (b"\x20\x00\x21",)))
        self.assertEqual((isi.nama, isi.rekaman.kanal[1].tepi, isi.rekaman.kanal[1].awal), (
            {0: "SCL", 1: "CS"}, [1, 2], 1))
        lebar = self.META.replace("total probes=8", "total probes=16").replace("unitsize=1",
                                                                               "unitsize=2")
        lebar = lebar.replace("probe2=SDA", "probe10=X")
        isi = berkas_sr.baca(self.buat(lebar, (b"\x00\x00\x01\x02\x00\x02",)))
        self.assertEqual([isi.rekaman.kanal[i].tepi for i in (0, 1)], [[1, 2], [1]])
        self.assertEqual(berkas_sr.baca(self.buat(self.META, nama="logic-1")).rekaman.banyak, 4)
        tanpa = self.META.replace("unitsize=1\n", "").replace("1 MHz", "200000")
        self.assertEqual(berkas_sr.baca(self.buat(tanpa)).rekaman.laju, 2e5)

    def test_salah(self):
        (self.d / "bukan.sr").write_bytes(b"halo")
        for berkas, kata in (
                (self.d / "bukan.sr", "bukan rekaman"), (self.buat(self.META, versi="3"), "Versi"),):
            with self.assertRaisesRegex(berkas_sr.SrSalah, kata):
                berkas_sr.baca(berkas)
        for meta, data, kata in (
                (self.META.replace("1 MHz", "cepat"), (b"\x00",), "Laju"),
                (self.META.replace("1 MHz", "0 Hz"), (b"\x00",), "nol"),
                (self.META.replace("capturefile=logic-1\n", ""), (b"\x00",), "analog"),
                (self.META, (), "kosong"), ("", (b"\x00",), "tidak berisi"),
                (self.META.replace("probe1=SCL\nprobe2=SDA\n", ""), (b"\x00",), "kanal"),
                (self.META.replace("unitsize=1", "unitsize=99"), (b"\x00",), "tidak didukung"),
                (self.META.replace("total probes=8", "total probes=x"), (b"\x00",), "tidak bisa")):
            with self.assertRaisesRegex(berkas_sr.SrSalah, kata):
                berkas_sr.baca(self.buat(meta, data))

    def test_besar(self):
        """Dua juta cuplikan dengan sinyal rapat tetap cepat, dan dipotong dengan catatan."""
        b, mulai = self.buat(self.META, (b"\x00\x01" * 1_000_000,)), time.time()
        isi = berkas_sr.baca(b)
        self.assertLess(time.time() - mulai, 5)
        self.assertTrue(isi.catatan)
        self.assertEqual(len(isi.rekaman.kanal[0].tepi), berkas_sr.PALING_TEPI - 1)
        self.assertLess(isi.rekaman.banyak, 2_000_000)

    def test_tebak(self):
        for papan, kabel, harap in (
                ("uart", {2: "TX"}, ("uart", {"rx": 2}, 9600)), ("gps", {0: "TX"}, ("uart", {"rx": 0},
                                                                                    38400)),
                ("i2c", {4: "SDA", 5: "SCL"}, ("i2c", {"scl": 5, "sda": 4}, None))):
            hasil = berkas_sr.tebak(rekam(papan, kabel, 4e6, 500_000).rekaman)
            self.assertEqual([(j, k, p.get("baud")) for j, k, p, _ in hasil], [harap], papan)
        self.assertEqual(berkas_sr.tebak(rekam("pwm", {0: "SERVO"}, 1e6).rekaman), [])


class UjiHalaman(unittest.TestCase):
    def test_halaman(self):
        with tempfile.TemporaryDirectory() as d:
            a = Aplikasi(Path(d) / "logika.json")
            a.suara.aktif = False
            a.show()
            a.pilih("rekaman")
            h, pv = a.sekarang, a.alat.pv
            self.assertTrue(pv.tombol["buka"].isEnabled())
            a.alat.awal("i2c", {"GND": "GND", 0: "SCL", 1: "SDA"}, laju=4e6, banyak=100_000)
            a.alat.sesi.nama.update({0: "SCL", 1: "SDA"})
            a.alat.rekam_diam()
            h.tulis(Path(d) / "jam.sr")
            self.assertIn("Tersimpan", h.umpan.text())
            h.buka(Path(d) / "jam.sr")
            self.assertEqual((pv.alat.text(), a.alat.sesi.nama[1]), ("jam.sr", "SDA"))
            self.assertFalse(pv.tombol_rekam.isEnabled() or pv.laju.isVisible())
            self.assertIn("SCL, SDA", h.rinci.text())
            h._tebak()
            self.assertIn("I²C: SCL = SCL, SDA = SDA", h.temuan.text())
            self.assertIn(0x68, a.alat.sesi.pembaca[0].nilai("Address"))
            a.grab()
            h.buka(Path(d) / "tidak ada.sr")
            self.assertIn("tidak bisa dibuka", h.umpan.text())
            a.pilih("bebas")                                 # kembali ke alat simulatornya
            self.assertEqual((a.alat.sesi.berkas, pv.laju.isVisible()), ("", True))
            self.assertFalse(pv.tombol["buka"].isEnabled())
            a.pilih("rekaman")
            self.assertEqual(pv.alat.text(), "jam.sr")
            a.pilih("praktik")
            self.assertEqual(a.alat.sesi.berkas, "")
            a.close()


if __name__ == "__main__":
    unittest.main()
