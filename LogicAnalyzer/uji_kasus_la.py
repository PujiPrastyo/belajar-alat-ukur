"""Uji halaman Kasus logic analyzer: buktinya benar-benar terekam. python uji_kasus_la.py"""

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

import la_kasus  # noqa: E402
import pembaca  # noqa: E402
from la_halaman import pasang_semua  # noqa: E402
from la_tampilan import Aplikasi  # noqa: E402
from logika import Sesi, jalur_terpasang  # noqa: E402

app = QApplication.instance() or QApplication([])
KASUS = {k.kunci: k for k in la_kasus.DAFTAR}


def rekam(kunci, rusak, laju=4e6, banyak=500_000, pemicu=None):
    """{nama pin: Kanal} dan sesinya."""
    p = KASUS[kunci].papan(rusak)
    pin = [n for n in p.pin if n != "GND"]
    s = Sesi(random.Random(4))
    s.laju, s.banyak, s.pemicu = laju, banyak, {pin.index(k): v for k, v in (pemicu or {}).items()}
    s.rekam(jalur_terpasang(p, {"GND": "GND", **dict(enumerate(pin))}))
    return s, {n: i for i, n in enumerate(pin)}


def baca(s, jenis, kanal, **pilihan):
    p = pembaca.Pembaca(jenis)
    p.kanal.update(kanal)
    p.pilihan.update(pilihan)
    p.baca(s.rekaman)
    return p


def sempit(s, i):
    t = s.rekaman.kanal[i].tepi
    return min(b - a for a, b in zip(t, t[1:])) / s.rekaman.laju


class UjiBukti(unittest.TestCase):
    def test_suhu(self):
        def tanda(rusak, tukar=False):
            s, i = rekam("suhu", rusak)
            c, d = (i["SDA"], i["SCL"]) if tukar else (i["SCL"], i["SDA"])
            return [t.teks[0] for t in baca(s, "i2c", {"scl": c, "sda": d}).baris[1][1]]
        self.assertIn("Address read: 48", tanda(None))
        self.assertIn("Address write: 4F", tanda("alamat"))
        self.assertIn("NACK", tanda("alamat"))
        self.assertIn("Address write: 48", tanda("mati"))
        self.assertNotIn("ACK", tanda("mati"))
        self.assertNotIn("Address read: 48", tanda("tukar"))
        self.assertIn("Address read: 48", tanda("tukar", True))
        s, i = rekam("suhu", "pullup")
        self.assertEqual((s.rekaman.kanal[i["SDA"]].tepi, bool(s.rekaman.kanal[i["SCL"]].tepi)), ([],
                                                                                                  True))

    def test_terminal(self):
        def teks(rusak, **kw):
            s, i = rekam("terminal", rusak, pemicu={"TX": "f"})
            p = baca(s, "uart", {"rx": i["TX"]}, **{"baud": 9600, "format": "ascii", **kw})
            return "".join(t.teks[0] for t in p.tanda("data")), len(p.tanda("salah")), s
        self.assertTrue(teks(None)[0].startswith("SUHU 27C"))
        self.assertFalse(teks("baud")[0].startswith("SUHU"))
        self.assertTrue(teks("baud", baud=19200)[0].startswith("SUHU 27C"))
        self.assertAlmostEqual(sempit(teks("baud")[2], 0), 52e-6, delta=1e-6)
        self.assertGreater(teks("paritas")[1], 2)
        self.assertEqual(teks("paritas", paritas="even")[1], 0)
        self.assertTrue(teks("paritas", paritas="even")[0].startswith("SUHU 27C"))
        s, i = rekam("terminal", "balik")
        k = s.rekaman.kanal[i["TX"]]
        rendah = sum(b - a for a, b in zip([0, *k.tepi], [*k.tepi, s.rekaman.banyak]) if not k.nilai(a))
        self.assertGreater(rendah / s.rekaman.banyak, 0.7)
        s, i = rekam("terminal", "kosong")
        self.assertEqual((s.rekaman.kanal[i["TX"]].tepi, s.rekaman.kanal[i["TX"]].awal), ([], 1))

    def test_flash(self):
        def isi(rusak, **kw):
            s, i = rekam("flash", rusak, 24e6, 100_000)
            p = baca(s, "spi", {"clk": i["CLK"], "mosi": i["MOSI"], "miso": i["MISO"], "cs": i["CS"]},
                     **kw)
            return p.nilai("MOSI")[:4], p.nilai("MISO")[:4]
        self.assertEqual(isi(None), ([0x9F, 0, 0, 0], [0, 0xEF, 0x40, 0x16]))
        self.assertEqual(isi("cs"), ([], []))
        self.assertEqual(isi("miso"), ([0x9F, 0, 0, 0], [0xFF] * 4))
        self.assertNotEqual(isi("mode")[0][0], 0x9F)
        self.assertEqual(isi("mode", cpha=1), ([0x9F, 0, 0, 0], [0xFF] * 4))
        self.assertEqual(isi("tukar")[1][0], 0x9F)

    def test_servo_dan_tombol(self):
        def pulsa(rusak):
            s, i = rekam("servo", rusak, 1e6)
            k, r = s.rekaman.kanal[i["SIG"]], s.rekaman
            naik = [x for x in k.tepi if k.nilai(x)]
            lebar = [(k.tepi_sesudah(x + 1, 0) - x) / r.laju for x in naik[:-1]]
            return lebar, [(b - a) / r.laju for a, b in zip(naik, naik[1:])]
        for rusak, lebar, periode in ((None, 1.5e-3, 0.02), ("periode", 1.5e-3, 0.005), ("lebar",
                                                                                         4e-4, 0.02)):
            a, b = pulsa(rusak)
            self.assertAlmostEqual(max(a), lebar, delta=5e-6)
            self.assertAlmostEqual(max(b), periode, delta=5e-6)
        self.assertEqual(pulsa("volt"), ([], []))
        a, _ = pulsa("goyang")
        self.assertGreater(max(a) - min(a), 7e-4)
        s, _ = rekam("tombol", "pantul", 1e5)
        t, _ = rekam("tombol", "melayang", 1e5)
        self.assertGreater(len(t.rekaman.kanal[0].tepi), 5 * len(s.rekaman.kanal[0].tepi))
        s, _ = rekam("tombol", "macet", 1e5)
        self.assertEqual((s.rekaman.kanal[0].awal, s.rekaman.kanal[0].tepi), (0, []))

    def test_gps(self):
        for rusak, baud, harap in ((None, 9600, ",A[0D]"), ("antena", 9600, ",V[0D]"), ("baud", 4800,
                                                                                        ",A[0D]")):
            s, i = rekam("gps", rusak, pemicu={"TX": "f"})
            p = baca(s, "uart", {"rx": i["TX"]}, baud=baud, format="ascii")
            self.assertIn(harap, "".join(t.teks[0] for t in p.tanda("data")))
        s, i = rekam("gps", "mati")
        self.assertEqual([s.rekaman.kanal[x].awal for x in i.values()], [0, 0])


class UjiHalaman(unittest.TestCase):
    def setUp(self):
        self.salah, self.pengait = [], sys.excepthook
        sys.excepthook = lambda *a: self.salah.append(a)

    def tearDown(self):
        sys.excepthook = self.pengait
        self.assertEqual(self.salah, [])

    def test_semua(self):
        """Menebak ditolak, jawaban benar dicatat, dan papannya lalu sehat."""
        with tempfile.TemporaryDirectory() as d:
            a = Aplikasi(Path(d) / "logika.json")
            a.suara.aktif = False
            a.show()
            a.pilih("kasus")
            h, m = a.sekarang, a.alat
            for k in la_kasus.DAFTAR:
                self.assertEqual(set(k.tindakan), set(k.bukti))
                for rusak in k.tindakan:
                    h.mulai(k, rusak)
                    h.pilihan.setCurrentIndex(h.pilihan.findData(rusak))
                    h._tombol_ditekan()
                    self.assertIn("Jangan menebak", h.umpan.text())
                    pasang_semua(m)
                    h._tombol_ditekan()
                    self.assertIn("jangan menebak", h.umpan.text())
                    m.pv.tombol_rekam.click()
                    self.assertNotIn("belum ada", h.keadaan.text())
                    a.grab()
                    h._tombol_ditekan()
                    self.assertEqual((h.selesai, h.umpan.property("status")), (True, "tepat"),
                                     (k.kunci, rusak))
                    self.assertEqual(set(m.papan.pin), set(k.papan().pin))
                    m.pv.tombol_rekam.click()
            h.mulai(la_kasus.DAFTAR[0], "alamat")
            pasang_semua(m)
            m.pv.tombol_rekam.click()
            h.pilihan.setCurrentIndex(h.pilihan.findData("pullup"))
            h._tombol_ditekan()
            self.assertEqual(h.umpan.property("status"), "salah")
            self.assertIn("4F", h.bukti.text())
            self.assertLessEqual(a.minimumSizeHint().height(), 688)
            a.pilih("kemajuan")
            self.assertIn("Kasus dipecahkan: 6 dari 6", " ".join(
                x.text() for x in a.sekarang.findChildren(type(h.judul))).replace("\u00a0", " "))
            a.close()


if __name__ == "__main__":
    unittest.main()
