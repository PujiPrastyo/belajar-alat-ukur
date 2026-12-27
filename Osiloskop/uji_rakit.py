"""Uji mesin rangkaian, ujian, rekaman CSV, dan pencocokan alat. Jalankan: python uji_rakit.py"""

import json
import math
import random
import tempfile
import unittest
from pathlib import Path

import cocok
import rakitan
import rekaman
import satuan
import ujian
from kemajuan import Kemajuan
from osilo import Osilo
from rangkaian import (JENIS, LUBANG, Bagian, Papan, Rakitan, baca_bagian, baca_papan)
from sinyal import Gelombang


def rakit(bagian, g=None, catu=9.0):
    isi = [Bagian(j, tuple(k.split()), float(n)) for j, k, n in bagian]
    return Rakitan(Papan(isi, g or Gelombang("sinus", 1000.0, 10.0), catu))


def vpp(r, titik):
    v = r.tegangan(titik)
    return max(v) - min(v)


class UjiRangkaian(unittest.TestCase):
    def test_tapis_rc(self):
        """Besar dan beda fase tapis RC sama dengan rumusnya di lima frekuensi."""
        for f in (50, 300, 1000, 4000, 20000):
            r = rakit([("R", "GEN B2", 1950), ("C", "B2 -2", 1e-7)], Gelombang("sinus", f, 10.0))
            wt = 2 * math.pi * f * 2000 * 1e-7
            self.assertAlmostEqual(vpp(r, "B2") / (10 / math.hypot(1, wt)), 1, delta=0.02, msg=f)
            v, w = r.tegangan("B2"), r.hasil.waktu
            saat = w[max(range(len(v)), key=v.__getitem__)] * f
            self.assertAlmostEqual(saat - 0.25, math.atan(wt) / 2 / math.pi, delta=0.006, msg=f)

    def test_kotak_lewat_rc(self):
        g = Gelombang("kotak", 500.0, 6.0, 1.0, duty=0.3)
        r = rakit([("R", "GEN B2", 4950), ("C", "B2 -2", 1e-7)], g)
        for i in range(200):
            t = i / 200 / 500
            self.assertAlmostEqual(r.volt(LUBANG.index("B2"), t), g.lambat(t, 5e-4), delta=0.05)
        self.assertAlmostEqual(r.rata(LUBANG.index("B2")), g.rata(), delta=0.01)

    def test_hukum_kirchhoff(self):
        """Arus yang masuk ke sebuah titik sama dengan yang keluar, juga dengan transistor."""
        c = next(c for c in rakitan.CONTOH if c.kunci == "saklar")
        r = Rakitan(c.papan())
        arus = [r.arus(i)[0] for i in range(4)]        # R basis, Q, LED, R kolektor
        for q, led, rc in zip(arus[1], arus[2], arus[3]):
            self.assertAlmostEqual(q, led, delta=2e-5)
            self.assertAlmostEqual(abs(rc), abs(led), delta=2e-5)

    def test_acak_tidak_macet(self):
        """Susunan sembarang selalu selesai dihitung dan tidak melampaui sumbernya."""
        acak = random.Random(7)
        titik = ["GEN", *LUBANG[:14], *(f"+{i}" for i in (1, 4)), *(f"-{i}" for i in (1, 4, 6))]
        nilai = {"R": (10, 1e3, 4.7e4, 1e6), "C": (1e-9, 1e-7, 1e-5, 1e-3), "Z": (3.3, 5.1, 12)}
        for n in range(120):
            isi = []
            for _ in range(acak.randint(1, 9)):
                j = acak.choice("RRRCCDLZQW")
                kaki = acak.sample(titik, JENIS[j][3])
                isi.append(Bagian(j, tuple(kaki), acak.choice(nilai.get(j, (0,)))))
            g = Gelombang(acak.choice(("sinus", "kotak", "segitiga", "gergaji")),
                          acak.choice((50.0, 1000.0, 20000.0)), acak.choice((0.4, 10.0)))
            r = Rakitan(Papan(isi, g, 9.0))
            r.peringatan()
            for v in r.hasil.volt:
                self.assertTrue(all(map(math.isfinite, v)), (n, isi))
                self.assertLess(max(map(abs, v)), 60, (n, isi))

    def test_peringatan(self):
        self.assertIn("Korslet", rakit([("W", "+1 -1", 0)]).peringatan()[0][1])
        self.assertIn("LED", rakit([("L", "+1 -1", 0)]).peringatan()[0][1])
        self.assertIn("¼ W", rakit([("R", "+1 -1", 100)]).peringatan()[0][1])
        self.assertEqual(rakit([("R", "+1 A1", 470), ("L", "A1 -1", 0)]).peringatan(), [])

    def test_beban_probe(self):
        """Hambatan sumber yang dipakai untuk beban probe mendekati R sejajarnya."""
        r = rakit([("R", "+1 B2", 1e6), ("R", "B2 -2", 1e6)])
        self.assertAlmostEqual(r.hambatan[LUBANG.index("B2")] / 5e5, 1, delta=0.01)

    def test_simpan_baca(self):
        for c in (*rakitan.CONTOH, *rakitan.TANTANGAN):
            p = c.papan()
            lagi = baca_papan(json.loads(json.dumps(p.tulis())))
            self.assertEqual((lagi.bagian, lagi.g, lagi.catu), (p.bagian, p.g, p.catu))
        for rusak in (["X", ["A1", "A2"], 1], ["R", ["A1"], 1], ["R", ["A1", "Z9"], 1], ["R"],
                      ["R", ["A1", "A2"], 0], None, ["C", ["A1", "A2"], "banyak"]):
            with self.assertRaises(ValueError):
                baca_bagian(rusak)
        with self.assertRaises(ValueError):
            baca_papan({"bagian": []})


class UjiRakitan(unittest.TestCase):
    def test_contoh(self):
        for c in rakitan.CONTOH:
            r = Rakitan(c.papan())
            self.assertTrue(r.hasil.sampai, c.kunci)
            self.assertEqual(r.peringatan(), [], c.kunci)

    def test_tantangan(self):
        """Jawabannya diterima; papan kosong dan jawaban yang kurang satu komponen ditolak."""
        for t in rakitan.TANTANGAN:
            r = Rakitan(t.papan())
            self.assertEqual(t.periksa(r, t.probe[0])[0], "tepat", t.kunci)
            self.assertEqual(r.peringatan(), [], t.kunci)
            self.assertEqual(t.periksa(Rakitan(t.papan(True)), t.probe[0])[0], "salah", t.kunci)
        for kunci in ("bagi", "tapis", "ratakan", "zener", "saklar", "penguat"):
            t = next(t for t in rakitan.TANTANGAN if t.kunci == kunci)
            p = t.papan()
            p.bagian.pop(1)
            self.assertEqual(t.periksa(Rakitan(p), t.probe[0])[0], "salah", kunci)

    def test_terbaca_osiloskop(self):
        """Autoset dan Measure memberi angka yang sama dengan hitungannya."""
        for c in rakitan.CONTOH:
            r, o = Rakitan(c.papan()), Osilo()
            titik = c.probe[1]
            k = o.kanal[0]
            k.sambung, k.redam, k.probe = (r, r.titik.index(titik)), 10, 10
            o.autoset()
            o.maju(1.0)
            if r.frek < 30:                  # Autoset alat aslinya juga tidak mengenalinya
                self.assertIn("30Hz", o.pesan, c.kunci)
            elif vpp(r, titik) > 0.4:
                self.assertEqual(o.pesan, "", c.kunci)
                # Pembulatan 8 bit dan derau: sampai tiga tingkat, 1/25 kotak setiap tingkat.
                self.assertAlmostEqual(o.ukur(0)["Vpp"], vpp(r, titik), msg=c.kunci, delta=max(
                    0.12 * vpp(r, titik), 3.5 * k.volt_div / 25))


class UjiUjian(unittest.TestCase):
    def test_susunan(self):
        acak = random.Random(3)
        for _ in range(150):
            d = ujian.buat(acak)
            self.assertEqual(len(d), sum(n for _, n in ujian.SUSUNAN))
            for b in d:
                self.assertTrue(b.tanya and b.kunci_jawaban and ujian.nama_materi(b.materi))
                if b.satuan:
                    b.jawab_angka(satuan.baca(b.kunci_jawaban, b.satuan))
                else:
                    self.assertEqual(sum(x for _, x in b.pilihan), 1, b.tanya)
                    b.jawab_pilihan([x for _, x in b.pilihan].index(True))
                self.assertTrue(b.benar, (b.tanya, b.kunci_jawaban))
            self.assertEqual(ujian.nilai(d), 100)

    def test_teori(self):
        kunci = {p.kunci for p in ujian.pelajaran.DAFTAR}
        for t in ujian.TEORI:
            self.assertIn(t[0], kunci)
            self.assertEqual(len(set(t[2:])), 3)

    def test_perlu_diulang(self):
        riwayat = [{"salah": ["dc"]}, {"salah": ["fase"]}, {"salah": ["fase", "klip"]},
                   {"salah": ["fase"]}]
        self.assertEqual(ujian.perlu_diulang(riwayat), ["fase", "klip"])


_SINUS = [round(50 * math.sin(2 * math.pi * i / 50)) for i in range(4000)]


class UjiRekaman(unittest.TestCase):
    def _periksa(self, teks, volt_div=None, waktu_div=None, vpp=2.0, frek=2000.0):
        kanal = rekaman.baca(teks)
        self.assertEqual("volt" in rekaman.kurang(kanal), volt_div is not None)
        self.assertEqual("waktu" in rekaman.kurang(kanal), waktu_div is not None)
        rekaman.isi_kurang(kanal, volt_div, waktu_div)
        r = rekaman.Rekaman("uji", kanal)
        self.assertAlmostEqual(max(kanal[0].volt) - min(kanal[0].volt), vpp, delta=0.01)
        self.assertAlmostEqual(r.frekuensi(0) / frek, 1, delta=0.005)
        o = Osilo()
        o.kanal[0].sambung, o.kanal[0].redam, o.kanal[0].probe = (r, 0), 10, 10
        o.autoset()
        for i in range(5):
            o.maju(1.0 + i / 10)
        self.assertEqual((o.pesan, o.status), ("", "Trig'd"))
        self.assertAlmostEqual(o.ukur(0)["Vpp"] / vpp, 1, delta=0.08)
        self.assertAlmostEqual(o.ukur(0)["Freq"] / frek, 1, delta=0.03)
        return kanal

    def test_kepala(self):
        kepala = ("Memory Length,4000,\nTrigger Level,0,\nSource,CH1,\nVertical Units,V,\n"
                  "Vertical Scale,5.000E-01,\nVertical Position,0.0E+00,\nHorizontal Units,S,\n"
                  "Horizontal Scale,2.500E-04,\n")
        isi = "Waveform Data,\n" + "".join(f"{x},\n" for x in _SINUS)
        self._periksa(kepala + isi)                              # 25 titik per kotak
        self._periksa(kepala + "Sampling Period,1.000E-05,\n" + isi)
        self._periksa((kepala + isi).replace("\n", "\r\n"))

    def test_dua_kanal(self):
        teks = ("Source,CH1,Source,CH2\nVertical Scale,5E-01,Vertical Scale,2E+00\n"
                "Vertical Position,0,Vertical Position,1.0\nSampling Period,1E-05,Sampling Period,"
                "1E-05\nWaveform Data,,Waveform Data,\n"
                + "".join(f"{x},,{x},\n" for x in _SINUS))
        kanal = self._periksa(teks)
        self.assertEqual([k.nama for k in kanal], ["CH1", "CH2"])
        self.assertAlmostEqual(max(kanal[1].volt), 50 / 25 * 2 - 1.0)

    def test_tabel(self):
        volt = [x / 50 for x in _SINUS[:250]]
        self._periksa("Time(s),CH1(V)\n" + "".join(
            f"{i * 1e-5:.6e},{v:.4g}\n" for i, v in enumerate(volt)))
        self._periksa("Waktu;CH1\n" + "".join(          # disimpan ulang dari Excel Indonesia
            f"{i * 1e-5:.6f};{v:.3f}\n".replace(".", ",") for i, v in enumerate(volt)))
        self._periksa("\n".join(map(str, _SINUS[:250])), 0.5, 2.5e-4)
        kotak = "Time(s),CH1(V)\n" + "".join(f"{i * 1e-5:.6e},{5 * (i % 50 < 25)}\n"
                                             for i in range(250))
        self._periksa(kotak, vpp=5.0)                   # bilangan bulat, tetapi sudah volt

    def test_dari_simulator(self):
        o = Osilo()
        k = o.kanal[0]
        k.sambung, k.redam, k.probe = (rakit([]), LUBANG.index("C8") + 1), 10, 10
        o.autoset()
        o.maju(1.0)
        self._periksa(o.data_csv(), vpp=o.ukur(0)["Vpp"], frek=1000.0)

    def test_ditolak(self):
        for teks in ("", "halo\ndunia", "a,b\n1,2\n3,4", "Waveform Data,\n", "\x00\x01" * 50):
            with self.assertRaises(rekaman.CsvSalah):
                rekaman.baca(teks)

    def test_rata(self):
        """Rekaman tegangan DC tidak berulang, tetapi tetap bisa diputar."""
        r = rekaman.Rekaman("dc", rekaman.baca("Time(s),CH1(V)\n" + "".join(
            f"{i * 1e-4:.4e},3.3\n" for i in range(100))))
        self.assertIsNone(r.frekuensi(0))
        self.assertAlmostEqual(r.rata(0), 3.3)
        self.assertIn("tidak berulang", r.ringkas(0))


class UjiLainnya(unittest.TestCase):
    def test_langkah_cocok(self):
        """Setiap langkah membuka menu yang dimaksud."""
        for x in cocok.DAFTAR:
            o = Osilo()
            o.menu = ""
            for t in x.tombol:
                o.tekan_f(t) if isinstance(t, int) else o.tekan(t)
            self.assertEqual(bool(o.menu), bool(x.tombol), x.kunci)

    def test_laporan(self):
        teks = cocok.laporan({"ch1": {"sama": False, "catatan": "F5 bernama Expand"},
                              "math": {"sama": True, "catatan": ""}})
        self.assertIn("Menu CH 1: BERBEDA\n  F5 bernama Expand", teks)
        self.assertIn("Menu MATH: sama", teks)
        self.assertIn("belum diperiksa", teks)

    def test_kemajuan(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "o.json"
            f.write_text('{"tugas": ["skala"], "pelajaran": ["panel"]}', encoding="utf-8")
            k = Kemajuan(f)
            k.catat("tantangan", "bagi")
            k.simpan_rakitan("Saya", rakitan.CONTOH[0].papan().tulis())
            k.catat_ujian(80, 300, ["dc"])
            k.tambah_catatan({"nama": "a"})
            k.catat_cocok("ch1", False, "beda")
            lagi = Kemajuan(f).data
            self.assertEqual((lagi["tugas"], lagi["pelajaran"]), (["skala"], ["panel"]))
            self.assertEqual(lagi, k.data)
            k.hapus_catatan({"nama": "a"})
            self.assertEqual(Kemajuan(f).data["catatan"], [])


if __name__ == "__main__":
    unittest.main()
