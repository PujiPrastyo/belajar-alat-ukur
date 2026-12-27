"""Uji mesin SFG-2110. Jalankan: python uji_sfg.py"""

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

from osilo import Osilo  # noqa: E402
from rangkaian import Bagian, Papan  # noqa: E402
from sfg import (KotakPenguat, KotakRangkaian, Meja, Sfg, SinyalLuar, tulis_counter,  # noqa: E402
                 tulis_frekuensi)


def tombol(s, urutan):
    for n in urutan.split():
        s.tekan(n)


def layar(s):
    return s.layar()[0]


def ukur(m, titik=0, redam=1):
    """Vpp, rata-rata, frekuensi, dan duty menurut osiloskop, setelah Autoset."""
    o = Osilo()
    o.kanal[0].sambung, o.kanal[0].redam, o.kanal[0].probe = (m, titik), redam, redam
    o.autoset()
    o.maju(1.0)
    return o.ukur(0)


class UjiPanel(unittest.TestCase):
    def setUp(self):
        self.s = Sfg()
        self.m = Meja(self.s)

    def test_layar_frekuensi(self):
        for f, hasil in ((1, ("0.1", "Hz")), (2500, ("250.0", "Hz")), (100_000, ("10.0000", "kHz")),
                         (12_000_000, ("1.2000000", "MHz")), (10 ** 8, ("10.0000000", "MHz"))):
            self.assertEqual(tulis_frekuensi(f), hasil)

    def test_contoh_manual(self):
        """Contoh-contoh singkat di halaman 22 buku manual."""
        s = self.s
        tombol(s, "2 5 0 Hz SHIFT 8")
        self.assertEqual((s.bentuk, s.frek, s.redam), ("sinus", 250.0, True))
        tombol(s, "SHIFT 2 WAVE 1 MHz SHIFT 7 4 5 Hz")
        self.assertEqual((s.bentuk, s.frek, s.duty), ("kotak", 1e6, 45))
        tombol(s, "WAVE 8 kHz")
        self.assertEqual((s.bentuk, s.frek), ("segitiga", 8000.0))
        tombol(s, "1 . 2")
        self.assertEqual(layar(s), "1.2")
        tombol(s, "SHIFT MHz 5 kHz")          # hapus satu angka
        self.assertEqual(s.frek, 1500.0)
        tombol(s, "SHIFT 9 1 0 kHz")
        self.assertIn("TTL", s.layar()[2])

    def test_awal(self):
        tombol(self.s, "WAVE 3 MHz SHIFT 9 SHIFT 8 SHIFT 2")
        self.assertEqual(layar(self.s), "done")
        self.s.detak(5.0)
        self.assertEqual(self.s.layar(), ("10.0000", None, {"sinus", "k", "Hz"}))

    def test_pesan_salah(self):
        s = self.s
        tombol(s, "1 1 MHz")
        self.assertEqual((layar(s), s.frek), ("FrEq-Err1", 10e6))
        tombol(s, "SHIFT 7")
        self.assertEqual(layar(s), "duty-Err1")
        tombol(s, "WAVE SHIFT 7")
        self.assertEqual(layar(s), "duty-Err2")
        tombol(s, "WAVE")
        self.assertEqual((layar(s), s.frek), ("FrEq-Err2", 1e6))
        tombol(s, "2 MHz")
        self.assertEqual((layar(s), s.frek), ("FrEq-Err2", 1e6))
        tombol(s, "SHIFT 2 WAVE SHIFT 7 9 0 Hz")
        self.assertEqual((layar(s), s.duty), ("duty-Err3", 50))

    def test_duty_kembali(self):
        s = self.s
        tombol(s, "WAVE SHIFT 7")
        self.assertEqual((layar(s), "DUTY" in s.layar()[2], "%" in s.layar()[2]), ("50", True, True))
        s.detak(4.9)
        self.assertEqual(layar(s), "50")
        s.detak(5.1)
        self.assertEqual(layar(s), "10.0000")

    def test_kenop_besar(self):
        """Contoh halaman 27: 100.0, kursor di angka satuan."""
        s = self.s
        tombol(s, "1 0 0 Hz")
        s.putar(-1)
        self.assertEqual(layar(s), "99.0")
        s.putar(1)
        s.putar(1)
        self.assertEqual(layar(s), "101.0")
        tombol(s, "KIRI")
        s.putar(1)
        self.assertEqual(layar(s), "111.0")
        self.assertTrue(any(s.detak(t / 10) or s.layar()[1] == 2 for t in range(20)))
        for _ in range(40):
            s.putar(-1)
        self.assertEqual(s.f, 1)
        tombol(s, "WAVE SHIFT 2 WAVE SHIFT 7 KIRI")
        s.putar(1)
        self.assertEqual(s.duty, 60)
        for _ in range(9):
            s.putar(1)
        self.assertEqual(s.duty, 80)

    def test_memori(self):
        s, panggil = self.s, []
        s.saat_memori = lambda: panggil.append(1)
        tombol(s, "WAVE 3 kHz SHIFT 7 3 0 Hz SHIFT 6")
        self.assertEqual(layar(s), "StorE   0")
        tombol(s, "4 SHIFT 2 SHIFT 3")
        self.assertEqual(layar(s), "rEcALL  0")
        tombol(s, "4")
        self.assertEqual((s.bentuk, s.frek, s.duty, panggil), ("kotak", 3000.0, 30, [1]))
        tombol(s, "SHIFT 3 7")                # kosong: setelan tidak berubah
        self.assertEqual(s.frek, 3000.0)

    def test_mati(self):
        tombol(self.s, "POWER 5 kHz")
        self.assertEqual((self.s.layar()[0], self.s.frek), ("", 10000.0))
        self.assertEqual(self.m.volt(0, 1e-5), 0.0)
        self.assertIsNone(self.m.frekuensi(0))
        tombol(self.s, "POWER")
        self.assertEqual(layar(self.s), "SFG-2110")

    def test_acak(self):
        """Urutan tombol sembarang tidak pernah macet dan selalu dalam batas."""
        acak, s = random.Random(5), self.s
        nama = [*"0123456789.", "MHz", "kHz", "Hz", "SHIFT", "SHIFT", "WAVE", "KIRI", "KANAN"]
        for i in range(30000):
            s.tekan(acak.choice(nama)) if acak.random() < 0.8 else s.putar(acak.choice((-1, 1)))
            s.detak(i * 0.3)
            teks, _, _ = s.layar()
            self.assertLessEqual(len(teks.replace(".", "")), 9, teks)
            self.assertTrue(1 <= s.f <= (10 ** 7 if s.bentuk == "segitiga" else 10 ** 8))
            self.assertTrue(20 <= s.duty <= 80)


class UjiKeluaran(unittest.TestCase):
    def setUp(self):
        self.s = Sfg()
        self.m = Meja(self.s)

    def test_amplitudo(self):
        """Paling besar 20 Vpp tanpa beban dan 10 Vpp dengan 50 ohm; -20 dB dua kali."""
        s, m = self.s, self.m
        s.atur("ampl", 1.0)
        self.assertAlmostEqual(ukur(m)["Vpp"], 20, delta=0.9)
        m.beban = True
        self.assertAlmostEqual(ukur(m)["Vpp"], 10, delta=0.5)
        tombol(s, "SHIFT 8")
        self.assertAlmostEqual(ukur(m)["Vpp"], 1, delta=0.06)
        s.tarik("ampl")
        self.assertAlmostEqual(ukur(m)["Vpp"], 0.1, delta=0.012)
        s.atur("ampl", 0.0)
        self.assertAlmostEqual(s.vpp * m.bagian, 0.002)

    def test_offset_dan_potong(self):
        s, m = self.s, self.m
        s.atur("offset", 0.4)
        self.assertAlmostEqual(m.rata(0), 0.0)            # belum ditarik
        s.tarik("offset")
        self.assertAlmostEqual(m.rata(0), 4.0)
        self.assertFalse(s.terpotong)
        s.atur("ampl", 0.9)
        self.assertTrue(s.terpotong)
        v = [m.volt(0, i / 1000 / s.frek) for i in range(1000)]
        self.assertEqual(max(v), 10.0)
        self.assertAlmostEqual(m.rata(0), sum(v) / 1000, delta=0.02)
        m.beban = True
        self.assertEqual(max(m.volt(0, i / 1000 / s.frek) for i in range(1000)), 5.0)

    def test_kotak_dan_ttl(self):
        s, m = self.s, self.m
        self.assertIsNone(m.frekuensi(1))
        tombol(s, "WAVE 1 kHz SHIFT 7 2 5 Hz")
        self.assertAlmostEqual(ukur(m)["Duty"], 25, delta=1.5)
        h = ukur(m, 1)                                    # TTL hidup sendiri saat kotak
        self.assertAlmostEqual(h["Vpp"], 3.5, delta=0.25)
        self.assertAlmostEqual(h["Duty"], 25, delta=1.5)
        s.tarik("cmos")
        s.atur("cmos", 1.0)
        self.assertAlmostEqual(ukur(m, 1)["Vpp"], 15, delta=0.7)
        tombol(s, "WAVE")
        self.assertIsNone(m.frekuensi(1))
        tombol(s, "SHIFT 9")
        self.assertIsNotNone(m.frekuensi(1))

    def test_frekuensi_terbaca(self):
        for urutan, f in (("5 0 Hz", 50), ("3 . 7 kHz", 3700), ("1 0 MHz", 10e6)):
            tombol(self.s, urutan)
            self.assertAlmostEqual(ukur(self.m)["Freq"] / f, 1, delta=0.03)

    def test_kotak_uji(self):
        s, m = self.s, self.m
        m.kotak = KotakRangkaian(Papan([Bagian("R", ("GEN", "B2"), 1541.0),
                                        Bagian("C", ("B2", "-2"), 1e-7)]))
        tombol(s, "1 kHz")
        self.assertAlmostEqual(ukur(m, 2)["Vpp"] / s.vpp, 0.707, delta=0.05)
        tombol(s, "1 0 kHz")
        self.assertAlmostEqual(ukur(m, 2)["Vpp"] / s.vpp, 0.1, delta=0.02)
        m.kotak = KotakPenguat(5, 12)
        self.assertAlmostEqual(ukur(m, 2)["Vpp"] / s.vpp, 5, delta=0.3)
        s.atur("ampl", 1.0)
        self.assertAlmostEqual(ukur(m, 2)["Vpp"], 24, delta=1.2)


class UjiSeri2100(unittest.TestCase):
    """Sweep, AM, FM, dan counter, menurut halaman 35 sampai 41 buku manual."""

    def setUp(self):
        self.s = Sfg()
        self.m = Meja(self.s)

    def _frekuensi(self, titik, awal, lama=0.002):
        """Frekuensi sesungguhnya dari titik naik gelombang di sekitar sebuah waktu."""
        n, naik = 40000, []
        v = self.m.volt(titik, awal)
        for i in range(1, n + 1):
            t = awal + lama * i / n
            w = self.m.volt(titik, t)
            if v < 0 <= w:
                naik.append(t - lama / n * w / (w - v))
            v = w
        return (len(naik) - 1) / (naik[-1] - naik[0])

    def test_sweep(self):
        """Frekuensi sesaatnya benar di awal, tengah, dan akhir sapuan, LIN maupun LOG."""
        s = self.s
        tombol(s, "1 0 kHz SHIFT 5")
        self.assertIn("SWEEP", s.layar()[2])
        self.assertEqual(layar(s), "10.0000")           # layar tetap menunjukkan frekuensi awal
        s.atur("span", 0.5)                             # 10 kali
        s.atur("waktu", 0.5)
        lama = s.lama_sweep
        self.assertAlmostEqual(s.rasio, 10)
        self.assertAlmostEqual(lama, 30 ** 0.5)
        for tarik, tengah in ((False, 55e3), (True, 10e3 * 10 ** 0.5)):
            if tarik:
                s.tarik("waktu")
            for u, f in ((0.0, 10e3), (0.5, tengah), (0.999, 100e3)):
                self.assertAlmostEqual(s.di(lama * u)[1] / f, 1, delta=0.01)
                self.assertAlmostEqual(self._frekuensi(0, lama * u) / f, 1, delta=0.01)
            s.detak(lama * 3.5)                         # sapuannya berulang
            self.assertAlmostEqual(self.m.frekuensi(0) / tengah, 1, delta=0.01)

    def test_batas_kenop_sweep(self):
        s = self.s
        for waktu, detik in ((0.0, 30), (1.0, 1)):
            s.atur("waktu", waktu)
            self.assertAlmostEqual(s.lama_sweep, detik)
        for span, kali in ((0.0, 1), (1.0, 100)):
            s.atur("span", span)
            self.assertAlmostEqual(s.rasio, kali)

    def test_sweep_berhenti_di_batas(self):
        """Mulai 1 MHz dengan rentang 100 kali: naik sampai 10 MHz, lalu tetap di sana."""
        s = self.s
        tombol(s, "1 MHz SHIFT 5")
        s.atur("span", 1.0)
        for tarik in (False, True):
            if tarik:
                s.tarik("waktu")
            self.assertEqual(s.f_akhir, 10e6)
            fase = [s.di(s.lama_sweep * i / 1000) for i in range(1000)]
            self.assertEqual(max(f for _, f, _ in fase), 10e6)
            self.assertEqual(fase[-1][1], 10e6)
            self.assertTrue(all(b[0] > a[0] for a, b in zip(fase, fase[1:])))

    def test_duty_terkunci(self):
        s = self.s
        tombol(s, "WAVE 1 kHz SHIFT 7 3 0 Hz SHIFT 5")
        self.assertEqual(s.duty_dipakai, 0.5)
        tombol(s, "SHIFT 7")
        self.assertEqual(s.mode, "frek")
        tombol(s, "SHIFT 5")
        self.assertEqual(s.duty_dipakai, 0.3)

    def test_tidak_bersamaan(self):
        s = self.s
        tombol(s, "1 MHz SHIFT 5 SHIFT .")
        self.assertEqual(s.modus, "am")
        tombol(s, "SHIFT 4")
        self.assertEqual(s.modus, "fm")
        tombol(s, "SHIFT 2")
        self.assertEqual((s.modus, s.ext, s.hitung), ("", False, False))

    def test_am(self):
        """Kedalaman hanya berubah saat SWEEP SPAN ditarik; pembungkusnya 400 Hz."""
        s = self.s
        tombol(s, "4 0 kHz SHIFT .")
        s.atur("span", 0.8)
        self.assertEqual(s.am_dalam, 0.0)
        s.tarik("span")
        for dalam in (0.5, 1.0):
            s.atur("span", dalam)
            puncak = [max(self.m.volt(0, i * 25e-6 + j * 1e-6) for j in range(25))
                      for i in range(100)]                                # satu periode 400 Hz
            hi, lo = max(puncak), min(puncak)
            self.assertAlmostEqual((hi - lo) / (hi + lo), dalam, delta=0.03)
            self.assertAlmostEqual(hi, s.vpp / 2 * (1 + dalam) / 2, delta=0.02 * hi)
            letak = puncak.index(hi) / 100
            self.assertAlmostEqual(letak, 0.25, delta=0.03)

    def test_fm(self):
        s = self.s
        tombol(s, "1 MHz SHIFT 4")
        s.atur("span", 1.0)
        self.assertAlmostEqual(s.di(1 / 1600)[1], 1.05e6)
        self.assertAlmostEqual(s.di(3 / 1600)[1], 0.95e6)
        # Fasenya integral dari frekuensinya.
        for t in (0.0003, 0.0011, 0.0024):
            turunan = (s.di(t + 1e-8)[0] - s.di(t - 1e-8)[0]) / 2e-8
            self.assertAlmostEqual(turunan / s.di(t)[1], 1, delta=1e-3)

    def test_batas_fm(self):
        s = self.s
        for urutan, jadi in (("1 0 0 kHz", False), ("3 0 0 kHz", True), ("9 . 7 MHz", True),
                             ("9 . 8 MHz", False)):
            tombol(s, "SHIFT 2 " + urutan + " SHIFT 4")
            self.assertEqual((s.modus == "fm", layar(s) == "FrEq-Err3"), (jadi, not jadi), urutan)
        tombol(s, "SHIFT 2 1 MHz SHIFT 4 5 0 kHz")      # diubah setelah FM menyala
        self.assertEqual((s.modus, layar(s), s.frek), ("", "FrEq-Err3", 50e3))

    def test_ext_mod(self):
        s, m = self.s, self.m
        tombol(s, "2 0 kHz SHIFT . SHIFT 0")
        self.assertTrue({"AM", "EXT"} <= s.layar()[2])
        s.tarik("span")
        s.atur("span", 1.0)
        self.assertEqual({s.di(i * 1e-4)[2] for i in range(50)}, {0.5})   # belum disambung
        m.ganti_luar(SinyalLuar(1000.0))
        m.sambung_luar("mod")
        x = [s.di(i * 1e-5)[2] for i in range(100)]
        self.assertAlmostEqual(max(x), 1.0, delta=0.01)
        self.assertAlmostEqual(min(x), 0.0, delta=0.01)

    def test_counter(self):
        """Jumlah angka mengikuti tabel gate time di halaman 41."""
        for f, hasil in ((1.0, ("1.0000", "1.00000", "1.000000", "1.0000000")),
                         (10.0, ("10.0000", "10.00000", "10.000000", "10.0000000")),
                         (100.0, ("100.000", "100.0000", "100.00000", "100.000000")),
                         (1e3, ("1.00000", "1.000000", "1.0000000", "1.00000000")),
                         (1e6, ("1.00000", "1.000000", "1.0000000", "1.00000000")),
                         (1e7, ("10.0000", "10.00000", "10.000000", "10.0000000"))):
            self.assertEqual(tuple(tulis_counter(f, g)[0] for g in range(4)), hasil)
        s, m = self.s, self.m
        tombol(s, "SHIFT 1")
        s.detak(1.0)
        self.assertEqual((layar(s), {"EXT", "COUNT"} <= s.layar()[2]), ("0", True))
        m.ganti_luar(SinyalLuar(31738.6))
        m.sambung_luar("counter")
        s.detak(2.0)
        teks, _, lampu = s.layar()
        self.assertTrue({"k", "Hz"} <= lampu)
        self.assertAlmostEqual(float(teks), 31.7386, delta=0.00011)
        s.putar(1)
        s.detak(3.0)
        self.assertEqual(len(layar(s)), len(teks) + 1)
        tombol(s, "5 kHz")                              # tombol angka tidak mengubah apa pun
        self.assertEqual(s.frek, 10000.0)
        tombol(s, "SHIFT 1")
        self.assertEqual(layar(s), "10.0000")

    def test_memori(self):
        s = self.s
        tombol(s, "2 kHz SHIFT 5 SHIFT 6 1 SHIFT 2 SHIFT 3 1")
        self.assertEqual((s.modus, s.frek), ("sweep", 2000.0))
        s.memori["2"] = ["kotak", 5000, 40, False, False]          # dari versi sebelumnya
        tombol(s, "SHIFT 3 2")
        self.assertEqual((s.modus, s.bentuk, s.frek, s.duty), ("", "kotak", 500.0, 40))

    def test_tapis_saat_sweep(self):
        """Keluaran tapis saat sweep sama dengan saat frekuensinya diam."""
        import sfg_soal
        s, m = self.s, self.m
        for soal in (sfg_soal.Misteri("rendah", 1500.0, (1000.0, 1e-7)),
                     sfg_soal.Misteri("tinggi", 1500.0, (1e-7, 1000.0)),
                     sfg_soal.Misteri("pembagi", 0.25, (3000.0, 1000.0))):
            m.kotak = soal.kotak()
            for bentuk in ("sinus", "segitiga"):
                tombol(s, "SHIFT 2")
                while s.bentuk != bentuk:
                    tombol(s, "WAVE")
                for f in (300, 1500, 9000):
                    s.f, s.modus = f * 10, ""
                    s._ubah()
                    diam = [m.volt(2, i / 200 / f) for i in range(200)]
                    s.modus = "sweep"
                    s.atur("span", 0.0)
                    gerak = [m.volt(2, i / 200 / f) for i in range(200)]
                    self.assertAlmostEqual((max(gerak) - min(gerak)) / (max(diam) - min(diam)), 1,
                                           delta=0.05, msg=(soal.jenis, bentuk, f))

    def test_osiloskop_mengikuti(self):
        s, o = self.s, Osilo()
        o.kanal[0].sambung, o.kanal[0].redam = (self.m, 0), 1
        tombol(s, "1 0 kHz SHIFT 5")
        s.atur("span", 0.5)
        o.autoset()
        for u in (0.1, 0.4, 0.8):
            t = s.lama_sweep * u
            s.detak(t)
            o._berikut = 0
            o.maju(t)
            self.assertEqual(o.status, "Trig'd")
            self.assertAlmostEqual(o.ukur(0)["Freq"] / s.di(t)[1], 1, delta=0.06, msg=u)


if __name__ == "__main__":
    unittest.main()
