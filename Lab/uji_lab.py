"""Uji mesin meja lab. Jalankan: python uji_lab.py"""

import math
import sys
import tempfile
import time
import unittest
import wave
from pathlib import Path

_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "Osiloskop")]

from lab import RakitanLab, tulis_wav  # noqa: E402
from osilo import Osilo  # noqa: E402
from psu import Psu  # noqa: E402
from rangkaian import LUBANG, Bagian, Papan  # noqa: E402
from sfg import Sfg  # noqa: E402


def siap(*bagian, volt=0.0, batas=1.0, sfg="", ampl=0.2):
    s, p = Sfg(), Psu()
    for n in sfg.split():
        s.tekan(n)
    s.atur("ampl", ampl)
    p.setel(1, "v", volt)
    p.setel(1, "i", batas)
    if volt:
        p.tekan("OUT1")
    r = RakitanLab(Papan([Bagian(j, tuple(k.split()), float(n)) for j, k, n in bagian]), s, p)
    r.segarkan()
    return r


class UjiCatu(unittest.TestCase):
    def test_pembagi(self):
        r = siap(("R", "+1 A1", 1000), ("R", "A1 -1", 1000), volt=12)
        self.assertAlmostEqual(r.meter("A1", "-1", "DCV"), 6.0, delta=0.01)
        self.assertAlmostEqual(r.meter("-1", "A1", "DCV"), -6.0, delta=0.01)
        self.assertAlmostEqual(r.psu.kanal[1].arus, 0.006, delta=1e-5)
        self.assertFalse(r.psu.kanal[1].cc)

    def test_batas_arus(self):
        """Resistor 100 ohm di 12 V ingin 120 mA, dibatasi 50 mA: tegangannya jatuh ke 5 V."""
        r = siap(("R", "+1 -1", 100), volt=12, batas=0.05)
        k = r.psu.kanal[1]
        self.assertTrue(k.cc)
        self.assertAlmostEqual(k.volt, 5.0, delta=0.02)
        self.assertAlmostEqual(r.meter("+1", "-1", "DCV"), k.volt, delta=0.01)

    def test_led(self):
        r = siap(("R", "+1 A1", 470), ("L", "A1 -1", 0), volt=9)
        self.assertAlmostEqual(r.psu.kanal[1].arus, 0.0149, delta=0.0008)
        self.assertEqual(r.peringatan(), [])
        r = siap(("L", "+1 -1", 0), volt=5, batas=0.01)      # batas arus melindungi LED
        self.assertAlmostEqual(r.psu.kanal[1].arus, 0.01, delta=0.002)
        self.assertEqual(r.peringatan(), [])

    def test_mati(self):
        r = siap(("R", "+1 A1", 1000), ("R", "A1 -1", 1000))
        self.assertAlmostEqual(r.meter("A1", "-1", "DCV"), 0.0, delta=1e-6)

    def test_ocp(self):
        r = siap(("R", "+1 -1", 100), volt=12, batas=1.0)
        k = r.psu.kanal[1]
        k.ocp, k.ocp_nyala = 0.1, True
        r.segarkan()
        self.assertEqual((k.trip, k.keluar), ("OCP", False))
        self.assertAlmostEqual(r.meter("+1", "-1", "DCV"), 0.0, delta=1e-3)


class UjiRel(unittest.TestCase):
    """CH2 mengisi rel N, dan CH3 atau CH4 mengisi rel S."""

    def test_semua_kanal(self):
        r = siap(("R", "+1 -1", 1000), ("R", "N1 -1", 500), ("R", "S1 -1", 100), volt=12)
        p = r.psu
        for n, v in ((2, 9.0), (3, 5.0), (4, 3.3)):
            p.setel(n, "v", v)
            p.tekan(f"OUT{n}")
        r.segarkan()
        self.assertAlmostEqual(r.meter("N3", "-1", "DCV"), -9.0, delta=0.01)
        for n, i in ((1, 0.012), (2, 0.018), (3, 0.05), (4, 0.0)):
            self.assertAlmostEqual(p.kanal[n].arus, i, delta=1e-4, msg=n)
        r.kanal_s = 4
        r.segarkan()
        self.assertAlmostEqual(r.meter("S3", "-1", "DCV"), 3.3, delta=0.01)
        self.assertAlmostEqual(p.kanal[4].arus, 0.033, delta=1e-4)

    def test_batas_arus_rel_n(self):
        r = siap(("R", "N1 -1", 100), ("R", "+1 -1", 1000), volt=12)
        r.psu.setel(2, "v", 12.0)
        r.psu.setel(2, "i", 0.05)
        r.psu.tekan("OUT2")
        r.segarkan()
        self.assertTrue(r.psu.kanal[2].cc and not r.psu.kanal[1].cc)
        self.assertAlmostEqual(r.meter("N1", "-1", "DCV"), -5.0, delta=0.02)

    def test_seri_dan_paralel(self):
        r = siap(("R", "+1 N1", 1000), volt=12)
        p = r.psu
        for urutan in ("F4", "OUT1", "OUT2"):
            p.tekan(urutan)
        r.segarkan()
        self.assertAlmostEqual(r.meter("+1", "N1", "DCV"), 24.0, delta=0.02)
        self.assertAlmostEqual(p.kanal[2].arus, 0.024, delta=1e-4)
        for urutan in ("F5", "OUT1", "OUT2"):
            p.tekan(urutan)
        r.segarkan()
        self.assertAlmostEqual(r.meter("N1", "+1", "DCV"), 0.0, delta=0.2)


class UjiSinyal(unittest.TestCase):
    def test_mengikuti_sfg(self):
        r = siap(("R", "GEN B2", 1550), ("C", "B2 -2", 1e-7), sfg="1 kHz", ampl=0.4)
        g, k = r.titik.index("GEN"), LUBANG.index("B2")
        v = r.tegangan("B2")
        self.assertAlmostEqual((max(v) - min(v)) / r.sfg.vpp, 0.705, delta=0.01)
        self.assertAlmostEqual(r.meter("B2", "-1", "ACV"), r.sfg.vpp * 0.705 / 2 / math.sqrt(2),
                               delta=0.02 * r.sfg.vpp)
        for n in "1 0 kHz".split():
            r.sfg.tekan(n)
        r.segarkan()
        v = r.tegangan("B2")
        self.assertAlmostEqual((max(v) - min(v)) / r.sfg.vpp, 0.1, delta=0.01)
        self.assertEqual((r.frekuensi(k), r.frekuensi(g)), (1e4, 1e4))

    def test_respon(self):
        """Respon teoretis sama dengan rumus, dan sama dengan hitungan waktunya."""
        r = siap(("R", "GEN B2", 1000), ("C", "B2 -2", 1e-7), ("R", "B2 -3", 1e4))
        for f in (100, 1000, 5000):
            z = 1 / (1 / 1e4 + 2j * math.pi * f * 1e-7)
            self.assertAlmostEqual(r.respon("B2", f), abs(z / (z + 1000)), places=5)
        self.assertIsNone(siap(("D", "GEN B2", 0), ("R", "B2 -2", 1000)).respon("B2", 100))

    def test_sweep(self):
        r = siap(("R", "GEN B2", 1000), ("C", "B2 -2", 1e-7), sfg="1 0 0 Hz SHIFT 5")
        r.sfg.atur("span", 1.0)
        r.segarkan()
        k = LUBANG.index("B2")
        lama = r.sfg.lama_sweep
        for u in (0.05, 0.5, 0.95):
            f = r.sfg.di(lama * u)[1]
            v = [r.volt(k, lama * u + i / 200 / f) for i in range(200)]
            harap = r.sfg.vpp / abs(1 + 2j * math.pi * f * 1e-7 * 1050)
            self.assertAlmostEqual((max(v) - min(v)) / harap, 1, delta=0.03, msg=u)
        r = siap(("D", "GEN B2", 0), ("R", "B2 -2", 1000), sfg="SHIFT 5")
        self.assertIn("hanya dihitung untuk rangkaian R, C, L", r.pesan)

    def test_terpotong(self):
        r = siap(("R", "GEN B2", 1000), ("R", "B2 -2", 1e6), ampl=1.0)
        r.sfg.tarik("offset")
        r.sfg.atur("offset", 0.5)
        r.segarkan()
        self.assertAlmostEqual(max(r.tegangan("GEN")), 10.0, delta=0.02)


class UjiRadio(unittest.TestCase):
    """Detektor dioda mengambil kembali sinyal 400 Hz dari AM 20 kHz."""

    def _radio(self, c):
        r = siap(("D", "GEN B2", 0), ("C", "B2 -2", c), ("R", "B2 -4", 1e4),
                 sfg="2 0 kHz SHIFT .", ampl=0.6)
        r.sfg.tarik("span")
        r.sfg.atur("span", 0.6)
        mulai = time.perf_counter()
        r.segarkan()
        self.assertLess(time.perf_counter() - mulai, 6)
        return r

    def test_detektor(self):
        r = self._radio(2.2e-8)
        v, w = r.tegangan("B2"), r.hasil.waktu
        puncak = r.sfg.vpp / 2
        self.assertTrue(r.hasil.sampai)
        # Keluarannya mengikuti pembungkus: puncak x (1 + 0,6 sin) / 2, dikurangi tegangan dioda.
        for u in (0.25, 0.75):
            i = min(range(len(w)), key=lambda i: abs(w[i] - u / 400))
            sekitar = max(v[max(i - 40, 0):i + 40])
            harap = puncak * (1 + 0.6 * math.sin(2 * math.pi * u)) / 2 - 0.5
            self.assertAlmostEqual(sekitar, harap, delta=0.35)
        self.assertEqual(r.frekuensi(r.titik.index("GEN")), 20000.0)
        self.assertEqual(r.frekuensi(LUBANG.index("B2")), 400.0)

    def test_dengar(self):
        r = self._radio(2.2e-8)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.wav"
            self.assertTrue(tulis_wav(f, r, "B2"))
            with wave.open(str(f)) as w:
                import struct
                n = w.getnframes()
                isi = struct.unpack(f"<{n}h", w.readframes(n))
            isi = isi[4000:18000]
            naik = sum(a < 0 <= b for a, b in zip(isi, isi[1:]))
            self.assertAlmostEqual(naik / (len(isi) / 22050), 400, delta=6)
            self.assertFalse(tulis_wav(f, r, "A8"))          # titik kosong tidak bersuara


class UjiOsiloskop(unittest.TestCase):
    def test_penguat(self):
        """Penguat satu transistor dari catu daya 9 V dan SFG, terbaca di osiloskop."""
        import rakitan
        c = next(c for c in rakitan.CONTOH if c.kunci == "penguat")
        r = siap(*c.isi, volt=9, batas=0.1, sfg="1 kHz", ampl=0.0)
        o = Osilo()
        for k, n in zip(o.kanal, ("GEN", "A6")):
            k.sambung, k.redam, k.probe, k.nyala = (r, r.titik.index(n)), 10, 10, True
        o.autoset()
        o.maju(1.0)
        self.assertAlmostEqual(o.ukur(1)["Vpp"] / o.ukur(0)["Vpp"], 4.3, delta=0.4)
        self.assertTrue(0.0008 < r.psu.kanal[1].arus < 0.0015)
        kolektor = r.meter("A4", "-1", "DCV")
        self.assertTrue(3 < kolektor < 7, kolektor)


if __name__ == "__main__":
    unittest.main()
