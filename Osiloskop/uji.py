"""Uji logika osiloskop. Jalankan dengan: python uji.py"""

import json
import math
import unittest

import satuan
import sinyal as s
import ukuran
from osilo import LAMA_MULAI, MODE_NORMAL, VOLT_DIV, WAKTU_DIV, Osilo


def siap(sumber, *titik, probe=10):
    """Osiloskop dengan probe terpasang benar."""
    o = Osilo()
    for i, t in enumerate(titik or (0,)):
        k = o.kanal[i]
        k.sambung, k.probe, k.nyala = (sumber, t), probe, True
    return o


def jalankan(o, dari=1.0, kali=3):
    for i in range(kali):
        o._berikut = 0
        o.maju(dari + i * 0.0373)
    return o


class UjiSatuan(unittest.TestCase):
    def test_layar(self):
        for x, u, teks in ((0.00025, "s", "250us"), (0, "s", "0.000s"), (1000, "Hz", "1.00kHz"),
                           (-9.2e-5, "s", "-92.0us"), (0.0025, "s", "2.50ms")):
            self.assertEqual(satuan.layar(x, u), teks)
        self.assertEqual(satuan.layar(2651.3, "Hz", 6), "2.65130kHz")

    def test_skala(self):
        self.assertEqual([satuan.skala(x, "s") for x in (1e-9, 2.5e-6, 1e-4, 0.25, 10)],
                         ["1ns", "2.5us", "100us", "250ms", "10s"])

    def test_baca(self):
        for teks, u, x in (("2,5 kHz", "Hz", 2500), ("1k", "Hz", 1000), ("250us", "s", 2.5e-4),
                           ("0,5 ms", "s", 5e-4), ("-3 V", "V", -3), ("4 Vpp", "V", 4),
                           ("200 mV", "V", 0.2), ("45°", "°", 45), ("30%", "%", 30)):
            self.assertAlmostEqual(satuan.baca(teks, u), x)
        for teks in ("", "abc", "1,2,3"):
            with self.assertRaises(ValueError):
                satuan.baca(teks, "V")
        with self.assertRaises(satuan.SatuanSalah):
            satuan.baca("5 V", "Hz")

    def test_tulis(self):
        self.assertEqual(satuan.tulis(0.00025, "s"), "250 µs")
        self.assertEqual(satuan.tulis(-1.5, "V"), "−1,5 V")
        self.assertEqual(satuan.tulis(2500, "Hz"), "2,5 kHz")


class UjiSinyal(unittest.TestCase):
    def test_rata_dan_ujung(self):
        for bentuk in ("sinus", "kotak", "segitiga", "gergaji"):
            g = s.Gelombang(bentuk, 50, 4, 1, duty=0.3)
            v = [g.nilai(i / 50 / 5000) for i in range(5000)]
            self.assertAlmostEqual(sum(v) / 5000, g.rata(), delta=0.01, msg=bentuk)
            self.assertAlmostEqual(max(v) - min(v), 4, delta=0.01)

    def test_lambat_sama_dengan_hitungan_langsung(self):
        """Rumus penyaring RC dibandingkan dengan simulasi langkah kecil."""
        for g in (s.Gelombang("kotak", 1000, 2, 1, duty=0.3), s.Gelombang("sinus", 1000, 2, 0.5)):
            tau, dt, y = 2e-4, 1e-7, g.rata()
            for i in range(60000):
                y += (g.nilai(i * dt) - y) * dt / tau
            self.assertAlmostEqual(y, g.lambat(60000 * dt, tau), delta=0.003)

    def test_batas_frekuensi(self):
        """Sinus 25 MHz tinggal sekitar 70% pada alat 25 MHz."""
        g = s.Gelombang("sinus", 25e6, 2)
        puncak = max(g.nilai(i * 1e-10, 14e-9) for i in range(800))
        self.assertAlmostEqual(puncak, 0.707, delta=0.01)

    def test_semua_sumber(self):
        for kelas in s.SUMBER:
            x = kelas()
            for k in (0, 1):
                v = [x.volt(k, i * 1.7e-5) for i in range(3000)]
                if not isinstance(x, s.PulsaTunggal):
                    self.assertGreater(max(v) - min(v), 0.01, kelas.__name__)
                a, b = x.rentang(k, 0.001, 0.002)
                self.assertLessEqual(a, b)


class UjiUkuran(unittest.TestCase):
    def test_kotak(self):
        g = s.Gelombang("kotak", 1000, 4, 1, duty=0.25)
        dt = 1e-5
        h = ukuran.semua([g.nilai(i * dt + 1e-4) for i in range(500)], dt)
        for nama, harap in (("Vpp", 4), ("Vmax", 3), ("Vmin", -1), ("Vavg", 0), ("Freq", 1000),
                            ("Duty", 25), ("+Width", 2.5e-4), ("-Width", 7.5e-4)):
            self.assertAlmostEqual(h[nama], harap, delta=max(abs(harap) * 0.05, 0.05), msg=nama)
        self.assertAlmostEqual(h["Vrms"], math.sqrt((9 + 3 * 1) / 4), delta=0.04)

    def test_sinus(self):
        g = s.Gelombang("sinus", 50, 10)
        h = ukuran.semua([g.nilai(i * 1e-4) for i in range(700)], 1e-4)
        self.assertAlmostEqual(h["Vrms"], 5 / math.sqrt(2), delta=0.03)
        self.assertAlmostEqual(h["Period"], 0.02, delta=1e-4)
        self.assertAlmostEqual(h["Vamp"], 10, delta=0.4)

    def test_data_kurang(self):
        h = ukuran.semua([1.0] * 100, 1e-3)
        self.assertEqual((h["Vpp"], h["Freq"], h["Risetime"]), (0, None, None))

    def test_fft(self):
        x = s.Campuran()
        v = [x.volt(0, i * 0.025 / 1024) for i in range(1024)]
        for jendela in ukuran.JENDELA:
            d = ukuran.spektrum(v, jendela)
            for f, a in x.NADA:
                puncak = max(d[round(f * 0.025) - 3:round(f * 0.025) + 4])
                self.assertAlmostEqual(puncak, 20 * math.log10(a / math.sqrt(2)), delta=0.2)
            self.assertLess(d[50], -40)


class UjiOsilo(unittest.TestCase):
    def test_sinyal_uji(self):
        """2 Vpp 1 kHz di 500 mV/div dan 500 us/div: 4 kotak tinggi, 2 kotak per gelombang."""
        o = siap(s.Kompensasi())
        o.tekan("Autoset")
        jalankan(o)
        self.assertEqual(o.status, "Trig'd")
        h = o.ukur(0)
        self.assertAlmostEqual(h["Vpp"], 2, delta=0.1)
        self.assertAlmostEqual(h["Freq"], 1000, delta=10)
        self.assertEqual(o.teks_frekuensi(), "1.00000kHz")

    def test_salah_atur_probe(self):
        o = siap(s.Kompensasi(), probe=1)
        o.autoset()
        self.assertAlmostEqual(jalankan(o).ukur(0)["Vpp"], 0.2, delta=0.02)

    def test_kompensasi(self):
        o = siap(s.Kompensasi())
        o.autoset()
        lebar = {}
        for komp in (-1, 0, 1):
            o.kanal[0].komp = komp
            lebar[komp] = jalankan(o).ukur(0)["Vpp"]
        self.assertGreater(lebar[1], 2.4)
        self.assertLess(lebar[-1], 2.05)

    def test_autoset_semua_bentuk(self):
        for f in (50, 1000, 33333, 1e6, 1e7):
            for vpp in (0.05, 1, 12, 60):
                o = siap(s.Pembangkit(s.Gelombang("sinus", f, vpp)), probe=10)
                if vpp / 10 < 0.03:
                    for k in o.kanal:
                        k.redam = k.probe = 1
                o.autoset()
                if vpp == 0.05 and f == 1e7:  # probe x1 hanya 6 MHz: sinyalnya terlalu kecil
                    self.assertIn("gagal", o.pesan)
                    continue
                h = jalankan(o).ukur(0)
                self.assertEqual(o.status, "Trig'd", (f, vpp))
                self.assertGreater(h["Vpp"] / o.kanal[0].volt_div, 2, (f, vpp))
                self.assertLess(h["Vpp"] / o.kanal[0].volt_div, 7.6, (f, vpp))
                self.assertAlmostEqual(h["Freq"] / f, 1, delta=0.03, msg=(f, vpp))

    def test_autoset_menolak_sinyal_kecil(self):
        o = siap(s.Pembangkit(s.Gelombang("sinus", 1000, 0.02)), probe=1)
        o.kanal[0].redam = 1
        o.autoset()
        self.assertIn("gagal", o.pesan)
        o = Osilo()  # probe tidak terhubung
        o.autoset()
        self.assertIn("gagal", o.pesan)

    def test_gambar_diam_jika_terpicu(self):
        """Titik di tengah layar harus sama di setiap tangkapan."""
        o = siap(s.Pembangkit(s.Gelombang("sinus", 1234, 4)))
        o.autoset()
        for naik in (True, False):
            o.naik = naik
            tengah = []
            for i in range(8):
                jalankan(o, 1 + i * 0.0777, 1)
                v = o.rekam[0].v
                tengah.append(v[125])
                self.assertEqual(v[135] > v[115], naik)
            self.assertLess(max(tengah) - min(tengah), 0.35 * o.kanal[0].volt_div)
        o.level = 9.0  # di luar sinyal: tidak terpicu, gambar berjalan
        geser = [jalankan(o, 1 + i * 0.0777, 1).rekam[0].v[125] for i in range(12)]
        self.assertEqual(o.status, "Auto")
        self.assertGreater(max(geser) - min(geser), 1.5)

    def test_mode_normal_dan_tunggal(self):
        x = s.PulsaTunggal()
        o = siap(x)
        o.kanal[0].i_volt, o.level = 7, 1.5
        o.i_waktu = WAKTU_DIV.index(1e-4)
        o.mode_picu = MODE_NORMAL
        jalankan(o)
        self.assertEqual((o.status, o.rekam[0]), ("Trig?", None))
        o.tekan("SINGLE")
        o.maju(2.0)
        self.assertEqual((o.status, o.jalan), ("Trig?", True))
        x.tekan(2.01)
        o.maju(2.04)
        self.assertEqual((o.status, o.jalan), ("Stop", False))
        self.assertAlmostEqual(o.ukur(0)["Vmax"], 3.3, delta=0.15)
        self.assertAlmostEqual(o.ukur(0)["+Width"], 2.05e-4, delta=1e-5)
        lama = list(o.rekam[0].v)
        self.assertFalse(o.maju(3.0))
        self.assertEqual(o.rekam[0].v, lama)
        o.putar("waktu", -1)  # saat Stop, gambar tetap bisa diperbesar
        self.assertAlmostEqual(o.ukur(0)["+Width"], 2.05e-4, delta=2e-5)

    def test_kopling(self):
        o = siap(s.Adaptor())
        o.i_waktu = WAKTU_DIV.index(5e-3)
        o.kanal[0].i_volt = VOLT_DIV.index(0.5)
        self.assertAlmostEqual(jalankan(o).ukur(0)["Vavg"], 12, delta=0.2)
        o.kanal[0].kopling = "AC"
        o.kanal[0].i_volt = VOLT_DIV.index(0.02)
        h = jalankan(o).ukur(0)
        self.assertAlmostEqual(h["Vpp"], 0.6, delta=0.06)
        self.assertLess(abs(h["Vavg"]), 0.06)
        o.kanal[0].kopling = "GND"
        self.assertLess(abs(jalankan(o).ukur(0)["Vavg"]), 0.02)

    def test_rata_rata_mengurangi_derau(self):
        o = siap(s.Berderau(), probe=1)
        o.kanal[0].redam = 1
        o.kanal[0].i_volt = VOLT_DIV.index(0.02)
        o.i_waktu = WAKTU_DIV.index(1e-4)

        def galat():
            r = o.rekam[0].v
            return math.sqrt(sum((v - 0.03 * math.sin(2 * math.pi * 2000 * (i - 125) * o.dt)) ** 2
                                 for i, v in enumerate(r)) / 250)
        jalankan(o)
        biasa = galat()
        o.tekan("Acquire")
        o.tekan_f(1)
        jalankan(o, kali=40)
        self.assertLess(galat(), biasa / 3)

    def test_peak_detect(self):
        o = siap(s.Glitch())
        o.autoset()
        terlihat = {}
        for peak in (False, True):
            o.peak = peak
            n = 0
            for i in range(30):
                v = jalankan(o, 1 + i * 0.0531, 1).rekam[0]
                tengah = [(a, b) for a, b in zip(v.lo, v.hi) if 3 < b < 4.6 and a < 1]
                n += bool(tengah)
            terlihat[peak] = n
        self.assertLess(terlihat[False], 10)
        self.assertGreater(terlihat[True], 15)

    def test_pulse_trigger(self):
        o = siap(s.Pwm(0.3))
        o.autoset()
        o.tipe, o.mode_picu = "Pulse", MODE_NORMAL
        for syarat, lebar, terpicu in (("<", 1e-4, False), (">", 1e-4, True), ("=", 3e-4, True),
                                       ("≠", 3e-4, False), ("<", 4e-4, True)):
            o.syarat, o.lebar = syarat, lebar
            jalankan(o, kali=1)
            self.assertEqual(o.terpicu, terpicu, (syarat, lebar))

    def test_dua_kanal_dan_fase(self):
        x = s.PenyaringRc(1000, 1000)
        self.assertAlmostEqual(x.beda_fase, 45)
        o = siap(x, 0, 1)
        o.autoset()
        jalankan(o)
        naik = []
        for r in o.rekam:
            naik.append(next(t for t, n in ukuran.lintasan(r.v, o.dt, 0, 0.3) if n and t > 2e-4))
        self.assertAlmostEqual((naik[1] - naik[0]) * 1000 * 360 % 360, 45, delta=4)
        self.assertAlmostEqual(o.ukur(1)["Vpp"] / o.ukur(0)["Vpp"], 0.707, delta=0.05)

    def test_math(self):
        o = siap(s.Pembangkit(s.Gelombang("sinus", 1000, 2), s.Gelombang("sinus", 1000, 2, fase=180)),
                 0, 1)
        o.autoset()
        o.tekan("MATH")
        jalankan(o)
        self.assertLess(max(map(abs, o.gelombang_math())), 0.3)
        o.tekan_f(1)
        self.assertEqual(o.op, "-")
        self.assertAlmostEqual(max(o.gelombang_math()), 2, delta=0.3)

    def test_kursor(self):
        o = siap(s.Kompensasi())
        o.autoset()
        o.i_waktu = WAKTU_DIV.index(5e-4)
        o.tekan("Cursor")
        o.x = [0.0, 2.0]
        a, b = o.waktu_kursor()
        self.assertAlmostEqual(b - a, 1e-3)
        self.assertIn("f:1.00kHz", o.isi_menu()[1][3][1])
        o.tekan_f(4)
        o.y = [2.0, -2.0]
        a, b = o.volt_kursor()
        self.assertAlmostEqual(a - b, 4 * o.kanal[0].volt_div)

    def test_roll_dan_xy(self):
        o = siap(s.Pembangkit(), 0, 1)
        o.i_waktu = WAKTU_DIV.index(0.25)
        self.assertTrue(o.roll)
        jalankan(o)
        self.assertEqual(o.status, "Auto")
        o.i_waktu = WAKTU_DIV.index(1e-3)
        o.tekan("H MENU")
        o.tekan_f(4)
        self.assertEqual(o.mode, "XY")
        jalankan(o)
        self.assertTrue(all(o.rekam))

    def test_zoom(self):
        o = siap(s.Kompensasi())
        o.autoset()
        o.tekan("H MENU")
        o.tekan_f(1)
        for _ in range(9):
            o.putar("waktu", 1)
        o.tekan_f(2)
        self.assertLess(o.waktu_div, WAKTU_DIV[o.i_waktu])
        jalankan(o)
        self.assertEqual(o.status, "Trig'd")

    def test_semua_tombol_aman(self):
        """Setiap tombol, setiap F1-F5, setiap kenop: tidak boleh ada yang macet."""
        o = siap(s.Pembangkit(), 0, 1)
        o.uji = s.Kompensasi()
        tombol = ("Acquire", "Display", "Utility", "Help", "Autoset", "Cursor", "Measure",
                  "Save/Recall", "Hardcopy", "Run/Stop", "CH1", "CH2", "MATH", "H MENU", "T MENU",
                  "SINGLE", "FORCE")
        kenop = ("volt1", "volt2", "pos1", "pos2", "waktu", "posh", "level", "var")
        t = 1.0
        for putaran in range(2):
            for n, nama in enumerate(tombol):
                o.tekan(nama)
                for i in (0, 1, 2, 3, 4, 2, 1, 0, 4):
                    o.tekan_f(i)
                    judul, isi = o.isi_menu()
                    self.assertEqual(len(isi), 5, judul)
                    o.putar(kenop[(n + i + 3 * putaran) % 8], 1 if i % 2 else -1)
                    o.putar("var", 1)
                    t += 0.05
                    o._berikut = 0
                    o.maju(t)
                    for k in (0, 1):
                        o.teks_ukur(k, "Vpp")
                    o.teks_frekuensi()
        o.awal()
        self.assertEqual((o.menu, o.kanal[0].nyala, o.kanal[1].nyala), ("", True, False))

    def test_acuan(self):
        o = siap(s.Kompensasi())
        o.autoset()
        jalankan(o)
        o.tekan("Save/Recall")
        o.tekan("Save/Recall")
        self.assertEqual(o.isi_menu()[0], "Save")
        o.tekan_f(1)
        o.tekan_f(3)
        self.assertTrue(o.acuan_nyala["A"] and len(o.acuan["A"]) == 250)

    def test_simpan_setelan(self):
        o = siap(s.Kompensasi())
        o.autoset()
        o.kanal[0].kopling, o.akuisisi = "AC", "Average"
        dipanggil = []
        o.saat_memori = lambda: dipanggil.append(1)
        o.tekan("Save/Recall")
        o.tekan("Save/Recall")
        o.tekan_f(0)
        o.putar("var", 1)
        o.tekan_f(3)
        self.assertEqual((list(o.memori), dipanggil), (["S2"], [1]))
        lama = json.loads(json.dumps(o.memori["S2"]))  # harus bisa disimpan sebagai JSON
        o.awal()
        self.assertEqual(o.kanal[0].kopling, "DC")
        o.tekan("Save/Recall")
        o.tekan_f(2)
        o.tekan_f(3)
        self.assertIn("kosong", o.pesan)
        o.putar("var", 1)
        o.tekan_f(3)
        self.assertEqual(o.potret(), lama)

    def test_csv_dan_kartu(self):
        o = jalankan(siap(s.PenyaringRc(), 0, 1))
        baris = o.data_csv().splitlines()
        self.assertEqual((baris[0], len(baris)), ("Time(s),CH1(V),CH2(V)", 251))
        self.assertEqual(len(baris[7].split(",")), 3)
        o.tekan("Hardcopy")
        self.assertIn("tidak terpasang", o.pesan)
        diminta = []
        o.tulis_kartu = lambda jenis: diminta.append(jenis) or "ok"
        o.tekan("Hardcopy")
        o.salin_semua = True
        o.tekan("Hardcopy")
        self.assertEqual(diminta, ["gambar", "semua"])

    def test_gelombang_palsu(self):
        """Sinyal terlalu cepat untuk laju ambil 25 titik/kotak tampil lambat."""
        o = siap(s.Pembangkit(s.Gelombang("sinus", 25200, 4)))
        o.i_waktu, o.kanal[0].i_volt = WAKTU_DIV.index(1e-3), VOLT_DIV.index(0.1)
        self.assertAlmostEqual(jalankan(o).ukur(0)["Freq"], 200, delta=8)
        self.assertEqual(o.teks_frekuensi(), "25.2000kHz")  # penghitungnya tetap benar
        o.i_waktu = WAKTU_DIV.index(2.5e-5)
        self.assertAlmostEqual(jalankan(o).ukur(0)["Freq"], 25200, delta=400)

    def test_probe_membebani(self):
        hasil = {}
        for redam in (1, 10):
            o = siap(s.HambatanBesar(), probe=redam)
            o.kanal[0].redam = redam
            o.i_waktu = WAKTU_DIV.index(2.5e-4)
            o.kanal[0].i_volt = VOLT_DIV.index(1.0 / redam)
            hasil[redam] = jalankan(o).ukur(0)
        self.assertLess(hasil[1]["Vpp"], 3.0)
        self.assertGreater(hasil[10]["Vpp"], 3.7)
        self.assertGreater(hasil[1]["Risetime"], 3 * hasil[10]["Risetime"])

    def test_ext_trigger(self):
        o = siap(s.Berderau(), probe=1)
        o.kanal[0].redam, o.picu, o.mode_picu = 1, "Ext", MODE_NORMAL
        self.assertEqual(jalankan(o).status, "Trig?")
        o.ext = o.kanal[0].sambung[0]
        o.level_ext = 1.0
        self.assertEqual(jalankan(o).status, "Trig'd")
        o.level_ext = 6.0
        self.assertEqual(jalankan(o).status, "Trig?")

    def test_trigger_video(self):
        o = siap(s.SinyalTv())
        o.i_waktu, o.kanal[0].i_volt = WAKTU_DIV.index(1e-5), VOLT_DIV.index(0.02)
        o.tekan("T MENU")
        o.tekan_f(0)
        o.tekan_f(0)
        self.assertEqual(o.tipe, "Video")
        self.assertEqual(jalankan(o).status, "Auto")  # standarnya masih NTSC
        while o.standar != "PAL":
            o.tekan_f(2)
        for baris in (1, 20, 312):
            o.baris_tv = baris
            self.assertEqual(jalankan(o).status, "Trig'd")
            mulai = o.saat / s.SinyalTv.BARIS % s.SinyalTv.BARIS_MEDAN
            self.assertAlmostEqual(mulai, baris - 1, delta=0.01)

    def test_skala_tersedia(self):
        self.assertEqual((WAKTU_DIV[0], WAKTU_DIV[-1], len(WAKTU_DIV)), (1e-9, 10.0, 31))
        self.assertEqual((VOLT_DIV[0], VOLT_DIV[-1]), (0.002, 5.0))


class UjiDaya(unittest.TestCase):
    """Tombol POWER: mati, menunggu layar aktif, dan setelannya tetap."""

    def setUp(self):
        self.o = o = Osilo()
        o.kanal[0].sambung = (s.Kompensasi(), 0)
        o.autoset()
        o.maju(1.0)

    def test_mati(self):
        o = self.o
        self.assertIsNotNone(o.ukur(0))
        lama = o.i_waktu, o.kanal[0].i_volt, o.level
        o.tekan("POWER")
        self.assertFalse(o.siap)
        self.assertFalse(o.maju(2.0))
        self.assertIsNone(o.ukur(0))
        for nama in ("CH2", "MATH", "Autoset", "Help", "Run/Stop", "SINGLE"):
            o.tekan(nama)
        o.tekan_f(0)
        for nama in ("waktu", "volt1", "level"):
            o.putar(nama, 1)
        self.assertEqual((o.i_waktu, o.kanal[0].i_volt, o.level), lama)
        self.assertFalse(o.kanal[1].nyala or o.math or o.bantuan)

    def test_menyala_lagi(self):
        o = self.o
        o.tekan("CH2")
        lama = o.i_waktu, o.kanal[0].i_volt
        o.tekan("POWER")
        o.tekan("POWER")
        self.assertTrue(o.hidup and o.memuat and not o.siap)
        self.assertFalse(o.maju(10.0))
        o.tekan("MATH")                      # belum siap: diabaikan
        self.assertFalse(o.maju(10.0 + 0.9 * LAMA_MULAI))
        self.assertTrue(o.maju(10.0 + 1.01 * LAMA_MULAI))
        self.assertTrue(o.siap and o.kanal[1].nyala and not o.math)
        self.assertEqual((o.i_waktu, o.kanal[0].i_volt, o.menu), (*lama, ""))
        o.maju(14.0)
        self.assertIsNotNone(o.ukur(0))

    def test_mati_saat_memuat(self):
        o = self.o
        for _ in range(3):
            o.tekan("POWER")
        self.assertFalse(o.hidup or o.memuat or o.maju(99.0))
        o.awal()                             # soal baru selalu dimulai dengan alat menyala
        self.assertTrue(o.siap)


class UjiLonjakan(unittest.TestCase):
    """ROVShoot, FOVShoot, RPREShoot, dan FPREShoot dari manual seri GDS-1000."""

    def gelombang(self, naik_sesudah=0.0, turun_sesudah=0.0, naik_sebelum=0.0, turun_sebelum=0.0):
        """Kotak 0-2 V, 100 titik per periode, dengan lonjakan selebar 5 titik di dekat tepinya."""
        satu = [0.0] * 50 + [2.0] * 50
        for i in range(5):
            satu[50 + i] += naik_sesudah
            satu[i] -= turun_sesudah
            satu[45 + i] -= naik_sebelum
            satu[95 + i] += turun_sebelum
        return satu * 4

    def test_masing_masing(self):
        nama = ("ROVShoot", "FOVShoot", "RPREShoot", "FPREShoot")
        for i, n in enumerate(nama):
            beda = [0.0] * 4
            beda[i] = 0.4
            h = ukuran.semua(self.gelombang(*beda), 1e-5)
            with self.subTest(ukuran=n):
                self.assertAlmostEqual(h[n], 0.4, delta=0.05)
                for lain in nama:
                    if lain != n:
                        self.assertLess(h[lain], 0.05)

    def test_tanpa_lonjakan(self):
        for v in (self.gelombang(), [math.sin(i / 8) for i in range(400)]):
            h = ukuran.semua(v, 1e-5)
            for n in ("ROVShoot", "FOVShoot", "RPREShoot", "FPREShoot"):
                self.assertLess(h[n], 0.05)
        datar = ukuran.semua([1.0] * 100, 1e-5)
        self.assertIsNone(datar["ROVShoot"])

    def test_probe_belum_pas(self):
        """Probe yang kurang kompensasi melonjak, dan alatnya mengukurnya."""
        o = siap(s.Kompensasi())
        o.autoset()
        for komp, lonjakan in ((0.5, True), (0, False)):
            o.kanal[0].komp = komp
            self.assertEqual(jalankan(o).ukur(0)["ROVShoot"] > 0.1, lonjakan)


if __name__ == "__main__":
    unittest.main()
