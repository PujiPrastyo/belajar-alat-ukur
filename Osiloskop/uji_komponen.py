"""Uji komponen papan rakit terhadap rumusnya. Jalankan: python uji_komponen.py"""

import json
import math
import random
import unittest
from dataclasses import replace

import gambar_papan
import rakitan
import tata_papan
from rangkaian import (JENIS, LUBANG, Bagian, Papan, Rakitan, baca_bagian, baca_papan)
from sinyal import Gelombang


def buat(*b, g=("sinus", 1000.0, 1.0), catu=9.0, n=9.0, s=5.0):
    return Rakitan(Papan([Bagian(j, tuple(k.split()), float(x), *p) for j, k, x, *p in b],
                         Gelombang(*g), catu, n, s))


def vpp(r, nama):
    v = r.tegangan(nama)
    return max(v) - min(v)


def bagian_tinggi(r, nama):
    v, w = r.tegangan(nama), r.hasil.waktu
    ambang = (max(v) + min(v)) / 2
    return sum(q - p for a, p, q in zip(v[1:], w, w[1:]) if a > ambang) / w[-1]


class UjiOpamp(unittest.TestCase):
    def test_penguatan(self):
        r = buat(("U", "-1 B2 A4 +1 N1", 0), ("R", "GEN B2", 950), ("R", "B2 A4", 1e4))
        self.assertAlmostEqual(vpp(r, "A4"), 10.0, delta=0.05)               # membalik
        r = buat(("U", "GEN B2 A4 +1 N1", 0), ("R", "B2 -2", 1e3), ("R", "B2 A4", 9e3))
        self.assertAlmostEqual(vpp(r, "A4"), 10.0, delta=0.05)
        self.assertTrue(r.hitungan.lurus)

    def test_mentok(self):
        r = buat(("U", "GEN B2 A4 +1 N1", 0), ("R", "B2 -2", 1e3), ("R", "B2 A4", 9e3),
                 g=("sinus", 1000.0, 4.0))
        self.assertAlmostEqual(max(r.tegangan("A4")), 7.5, delta=0.1)
        self.assertAlmostEqual(min(r.tegangan("A4")), -9.0, delta=0.15)
        self.assertFalse(r.hitungan.lurus)

    def test_lebar_pita(self):
        """Penguatan 100 kali turun 3 dB di 1 MHz / 100."""
        r = buat(("U", "GEN B2 A4 +1 N1", 0), ("R", "B2 -2", 1e3), ("R", "B2 A4", 99e3),
                 g=("sinus", 100.0, 0.05))
        h = r.hitungan
        a, g = h.nomor["A4"], h.nomor["GEN"]
        for f, harap in ((100, 100), (1e4, 70.7), (1e5, 9.95)):
            x = h.respon(f)
            self.assertAlmostEqual(abs(x[a] / x[g]) / harap, 1, delta=0.02, msg=f)

    def test_kecepatan(self):
        r = buat(("U", "GEN A3 A3 +1 N1", 0), ("R", "A3 -3", 1e4), g=("kotak", 2e4, 8.0))
        v, w = r.tegangan("A3"), r.hasil.waktu
        naik = max((b - a) / (q - p) for a, b, p, q in zip(v, v[1:], w, w[1:]))
        self.assertAlmostEqual(naik / 5e5, 1, delta=0.05)

    def test_osilator(self):
        r = buat(("U", "A1 B1 A3 +1 N1", 0), ("R", "A3 A1", 1e4), ("R", "A1 -1", 1e4),
                 ("R", "A3 B1", 1e4), ("C", "B1 -2", 1e-7))
        self.assertTrue(r.hasil.sendiri and r.hasil.sampai)
        # Ambangnya setengah keluaran, lalu ditambah waktu berbalik 0,5 V/us.
        a, b, rc = 7.45, 8.92, 1e-3
        lama = rc * (math.log((a + b / 2) / (a / 2)) + math.log((b + a / 2) / (b / 2)))
        lama += 2 * (a + b) / 5e5
        self.assertAlmostEqual(r.frek * lama, 1, delta=0.02)

    def test_tanpa_catu(self):
        r = buat(("U", "GEN B2 A4 +1 N1", 0), ("R", "B2 -2", 1e3), ("R", "B2 A4", 9e3), catu=0, n=0)
        self.assertLess(vpp(r, "A4"), 0.01)
        r = buat(("U", "GEN A4 A4 -1 +1", 0), ("R", "A4 -2", 1e3))
        self.assertIn("terbalik", r.peringatan()[0][1])


class Uji555(unittest.TestCase):
    def test_astabil(self):
        for ra, rb, c in ((1e4, 1e5, 1e-5), (1e3, 1e4, 1e-7), (4700, 4700, 1e-8)):
            r = buat(("T", "+1 -1 A1 A1 A2 A3", 0), ("R", "+2 A2", ra), ("R", "A2 A1", rb),
                     ("C", "A1 -2", c), ("R", "A3 -3", 1e4))
            self.assertAlmostEqual(r.frek * math.log(2) * (ra + 2 * rb) * c, 1, delta=0.025)
            self.assertAlmostEqual(bagian_tinggi(r, "A3"), (ra + rb) / (ra + 2 * rb), delta=0.02)
            self.assertAlmostEqual(max(r.tegangan("A1")), 6.0, delta=0.05)
            self.assertAlmostEqual(min(r.tegangan("A1")), 3.0, delta=0.05)
            self.assertAlmostEqual(r.frekuensi(r.titik.index("A3")), r.frek)

    def test_monostabil(self):
        r = buat(("T", "+1 -1 A1 A2 A2 A3", 0), ("R", "+2 A2", 1e4), ("C", "A2 -2", 1e-7),
                 ("C", "GEN A1", 1e-9), ("R", "A1 +3", 1e4), g=("kotak", 200.0, 9.0))
        self.assertAlmostEqual(bagian_tinggi(r, "A3") / r.frek / 1.1e-3, 1, delta=0.02)
        self.assertAlmostEqual(r.frek, 200.0, delta=0.5)

    def test_diam(self):
        r = buat(("T", "+1 -1 +2 -2 A2 A3", 0), ("R", "A3 -3", 1e4))         # tidak berosilasi
        self.assertLess(vpp(r, "A3"), 1e-6)
        self.assertFalse(r.hasil.sendiri)
        r = buat(("T", "+1 -1 A1 A1 A2 A3", 0), ("R", "+2 A2", 1e4), ("R", "A2 A1", 1e4),
                 ("C", "A1 -2", 1e-7), catu=18.0)
        self.assertIn("batasnya 16 V", r.peringatan()[0][1])


def _acak(acak, banyak):
    lubang = [*LUBANG, "GEN", "+1", "+3", "+6", "-1", "-2", "-6", "N1", "S1"]
    jenis = [acak.choice("RCDLZQWPMVIUT") for _ in range(banyak)]
    return Papan([Bagian(j, tuple(acak.sample(lubang, JENIS[j][3])), JENIS[j][2]) for j in jenis])


class UjiTata(unittest.TestCase):
    """Letak komponen dan jalur kabel di papan."""

    def test_jalur(self):
        """Contohnya tidak bertumpuk, dan tidak ada kabel yang melewati lubang sambungan lain."""
        for c in (*rakitan.CONTOH, *rakitan.TANTANGAN):
            t, kotak = tata_papan.tata(c.papan()), tata_papan.kotak_badan(c.papan())
            badan = [k for k in kotak if k]
            for i, a in enumerate(badan):
                for b in badan[i + 1:]:
                    self.assertGreaterEqual(tata_papan._jarak_antara(a, b), 0, c.kunci)
            for (jenis, kaki), jalur in zip(t.kunci, t.jalur):
                milik = {tata_papan.letak(k) for k in kaki}
                rel = {k[0] for k in kaki}
                for garis in jalur:
                    for (px, py), nama in tata_papan._SEMUA_LUBANG.items():
                        if (px, py) not in milik and nama[0] not in rel:
                            self.assertGreater(tata_papan.ke_garis(garis, px, py), 4,
                                               (c.kunci, jenis, kaki, nama))

    def test_ujung_dan_belok(self):
        for i in range(12):
            p = _acak(random.Random(i), 9)
            t = tata_papan.tata(p)
            for (jenis, kaki), pusat, jalur in zip(t.kunci, t.pusat, t.jalur):
                self.assertEqual(len(jalur), 1 if jenis == "W" else len(kaki))
                for nama, garis in zip(kaki, jalur):
                    self.assertEqual(garis[0], tata_papan.letak(nama))
                    for a, b in zip(garis, garis[1:]):
                        self.assertTrue(a[0] == b[0] or a[1] == b[1], (jenis, garis))

    def test_yang_lama_tidak_bergeser(self):
        p = _acak(random.Random(5), 8)
        lama = list(tata_papan.tata(p).pusat)
        p.bagian.append(Bagian("R", ("A8", "C7"), 1e3))
        self.assertEqual(tata_papan.tata(p).pusat[:8], lama)

    def test_bagian_di(self):
        p = rakitan.CONTOH[4].papan()
        for i in range(len(p.bagian)):
            self.assertEqual(tata_papan.bagian_di(p, *tata_papan.tengah(p, i)), i)


class UjiArusKaki(unittest.TestCase):
    def test_kirchhoff(self):
        """Arus yang masuk ke sebuah komponen sama dengan yang keluar, juga di setiap lubang."""
        for c in rakitan.CONTOH:
            r = Rakitan(c.papan())
            lubang = {}
            for i, b in enumerate(r.papan.bagian):
                kaki = r.arus_kaki_saat(i, 0.37 * r.hasil.waktu[-1])
                self.assertEqual(len(kaki), len(b.kaki))
                self.assertAlmostEqual(sum(kaki), 0.0, delta=1e-6, msg=(c.kunci, b.jenis))
                for nama, x in zip(b.kaki, kaki):
                    lubang[nama] = lubang.get(nama, 0.0) + x
            for nama, x in lubang.items():   # selain rel dan GEN, jumlahnya nol
                if nama[0] in "ABC":
                    self.assertAlmostEqual(x, 0.0, delta=4e-5, msg=(c.kunci, nama))

    def test_kabel(self):
        r = buat(("W", "+1 A1", 0), ("R", "A1 A2", 900), ("W", "A2 B2", 0), ("W", "B2 -2", 0))
        for i, tanda in ((0, 1), (2, 1), (3, 1)):
            a, b = r.arus_kaki_saat(i, 0.0)
            self.assertAlmostEqual(a, 0.01 * tanda, delta=1e-5, msg=i)
            self.assertAlmostEqual(a, -b)


class UjiLain(unittest.TestCase):
    def test_induktor(self):
        r = buat(("I", "GEN A1", 1e-2), ("R", "A1 -1", 100), g=("sinus", 1000.0, 2.0))
        z = abs(complex(150 + 3 * math.sqrt(10), 2 * math.pi * 1000 * 1e-2))
        self.assertAlmostEqual(vpp(r, "A1"), 2 * 100 / z, delta=0.01)
        self.assertAlmostEqual(r.ringkas(0)[0], 1 / z, delta=2e-4)
        r = buat(("I", "GEN A1", 1e-2), ("C", "A1 -1", 1e-7), ("R", "A1 -2", 1e4),
                 g=("sinus", 5033.0, 1.0))
        teori = abs(r.hitungan.respon(5033.0)[r.hitungan.nomor["A1"]])
        self.assertAlmostEqual(vpp(r, "A1") / teori, 1, delta=0.04)           # resonansi

    def test_transistor_dan_mosfet(self):
        r = buat(("P", "B2 A2 +2", 0), ("R", "GEN B2", 1e4), ("R", "A2 -2", 1e3),
                 g=("kotak", 100.0, 9.0, 4.5))
        self.assertGreater(max(r.tegangan("A2")), 8.8)
        self.assertLess(min(r.tegangan("A2")), 0.01)
        r = buat(("M", "GEN A2 -2", 0), ("R", "+2 A2", 100), g=("kotak", 100.0, 5.0, 2.5))
        self.assertLess(min(r.tegangan("A2")), 0.6)
        self.assertAlmostEqual(max(r.tegangan("A2")), 9.0, delta=0.01)
        r = buat(("M", "-1 -2 A2", 0), ("R", "GEN A2", 100), g=("sinus", 100.0, 9.0))
        self.assertLess(max(r.tegangan("A2")), 4.6)
        r = buat(("M", "-1 A2 -2", 0), ("R", "GEN A2", 1000), g=("sinus", 100.0, 9.0))
        self.assertAlmostEqual(min(r.tegangan("A2")), -0.7, delta=0.15)       # dioda badannya

    def test_potensiometer(self):
        for x in (0.0, 0.25, 0.5, 1.0):
            r = buat(("V", "+1 A1 -1", 1e4, x), ("R", "A1 -2", 1e7))
            self.assertAlmostEqual(r.tegangan("A1")[0], 9 * (1 - x), delta=0.02)

    def test_rel(self):
        r = buat(("R", "N1 A1", 1e3), ("R", "A1 S1", 1e3))
        self.assertAlmostEqual(r.tegangan("A1")[0], -2.0, delta=0.01)
        r = buat(("R", "+1 -1", 1e3))        # rel yang tidak dipakai tetap bertegangan
        self.assertEqual((r.volt(r.titik.index("NV"), 0.0), r.tegangan("S4")[0]), (-9.0, 5.0))
        self.assertTrue(buat(("W", "+1 S1", 0)).korslet and buat(("W", "N1 -1", 0)).korslet)

    def test_simpan(self):
        b = Bagian("V", ("A1", "A2", "A3"), 1e4, 0.3)
        self.assertEqual(baca_bagian(b.tulis()), b)
        p = Papan([b], catu_n=12.0, catu_s=3.3)
        self.assertEqual(baca_papan(p.tulis()), p)
        lama = {"bagian": [["R", ["+1", "A1"], 100.0]], "catu": 9.0,
                "g": ["sinus", 1000.0, 1.0, 0.0, 0.5]}
        self.assertEqual(baca_papan(lama).catu_n, 9.0)           # rakitan dari versi sebelumnya
        for rusak in (["U", ["A1", "A2"], 0.0], ["V", ["A1", "A2", "A3"], 5.0], ["I", ["A1", "X9"], 1]):
            with self.assertRaises(ValueError):
                baca_bagian(rusak)

    def test_letak(self):
        """Letak yang diatur sendiri tersimpan, dipakai, dan tidak mengubah rangkaiannya."""
        p = rakitan.CONTOH[0].papan()
        awal = list(tata_papan.tata(p).pusat)
        i = next(k for k, b in enumerate(p.bagian) if b.jenis != "W")
        p.bagian = [replace(b, letak=x) for b, x in zip(p.bagian, awal)]
        self.assertEqual(tata_papan.tata(p).pusat, awal)
        x, y, arah = awal[i]
        baru = tata_papan.di_kisi(p.bagian[i].jenis, x + 300, y, arah)
        p.bagian[i] = replace(p.bagian[i], letak=baru)
        t = tata_papan.tata(p)
        self.assertEqual((t.pusat[i], t.pusat[:i]), (baru, awal[:i]))
        self.assertEqual(baca_papan(json.loads(json.dumps(p.tulis()))), p)
        self.assertEqual([b.listrik for b in p.bagian],
                         [b.listrik for b in rakitan.CONTOH[0].papan().bagian])
        for rusak in ([1, 2], [1, 2, 9], ["a", 1, 0]):
            with self.assertRaises(ValueError):
                baca_bagian(["R", ["A1", "A2"], 100.0, 0.5, rusak])

    def test_label_ikut(self):
        """Tulisan nilai selalu di dekat komponennya, juga setelah diseret."""
        for c in rakitan.CONTOH:
            r = Rakitan(c.papan())
            gambar_papan._letak_label(r)                 # letak lamanya sudah tersimpan
            for i, (b, pusat) in enumerate(zip(r.papan.bagian, tata_papan.tata(r.papan).pusat)):
                if b.jenis != "R":
                    continue
                for x in (250, 500, 750):
                    baru = tata_papan.di_kisi("R", x, 560, pusat[2])
                    r.papan.bagian[i] = replace(b, letak=baru)
                    jauh = min(math.hypot(q[1] - baru[0], q[2] - baru[1])
                               for q in gambar_papan._letak_label(r)
                               if q[0] == gambar_papan.nilai_teks(b))
                    self.assertLess(jauh, 70, (c.kunci, i, x))

    def test_di_kisi(self):
        """Badan komponen tidak pernah keluar dari papan, ke mana pun diseret."""
        acak = random.Random(4)
        for _ in range(400):
            jenis = acak.choice([j for j in JENIS if j != "W"])
            x, y, arah = tata_papan.di_kisi(jenis, acak.uniform(-500, 1500),
                                            acak.uniform(-500, 1500), acak.choice((-1, 0, 1, 2, 3)))
            a, b, c, d = tata_papan._kotak(jenis, x, y, arah)
            self.assertTrue(110 <= a and c <= 890, (jenis, x, arah))
            self.assertEqual(tata_papan.di_kisi(jenis, x, y, arah), (x, y, arah))
            n = tata_papan.putar(jenis, arah)
            self.assertEqual(tata_papan.di_kisi(jenis, x, y, n)[2], n)

    def test_tantangan(self):
        """Setiap tugas bisa dibuka, dan jawabannya masih dinilai benar."""
        for t in rakitan.TANTANGAN:
            self.assertEqual(Rakitan(t.papan(kosong=True)).peringatan(), [], t.kunci)
            self.assertEqual(t.periksa(Rakitan(t.papan()), t.probe[0])[0], "tepat", t.kunci)

    def test_sulit(self):
        """Susunan yang tidak masuk akal tetap selesai dalam waktu terbatas."""
        r = buat(("R", "GEN B2", 1590), ("C", "B2 -2", 1e-7), ("T", "GEN B2 +2 C3 N1 A6", 0),
                 ("T", "A6 C6 A3 B1 C8 A4", 0), ("V", "N2 A3 B3", 1e4), ("V", "N2 B7 S1", 1e4),
                 g=("sinus", 1000.0, 10.0), catu=0, n=0, s=0)
        self.assertLessEqual(r.hitungan.jumlah, 25100)
        self.assertEqual(bool(r.catatan), not r.hasil.sampai)

    def test_contoh(self):
        for c in rakitan.CONTOH:
            r = Rakitan(c.papan())
            self.assertTrue(r.hasil.sampai, c.kunci)
            self.assertEqual(r.peringatan(), [], c.kunci)
            for i in range(len(r.papan.bagian)):
                r.ringkas(i)


if __name__ == "__main__":
    unittest.main()
