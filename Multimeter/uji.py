"""Uji logika. Jalankan dengan: python uji.py"""

import random
import sys
import tempfile
import unittest
from datetime import date, timedelta
from math import inf
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "Osiloskop"))   # lembar kerjanya

import benda
import catatan
import harian
import kasus
import meter
import misi
import pelajaran
import soal
from kemajuan import KATEGORI, Kemajuan, kategori_baca
from ukur import Setara, adj_pas, geser_nol, ukur

DCV, ACV, DCA, OHM = meter.DCV, meter.ACV, meter.DCA, meter.OHM


def dcv(nilai):
    return next(b for b in DCV if b.nilai == nilai)


def ohm(pengali):
    return next(b for b in OHM if b.nilai == pengali)


def ukur_benda(batas, b, merah=None, hitam=None):
    """Mengukur dengan 0 ohm yang sudah dikalibrasi."""
    adj = adj_pas(batas) if batas.fungsi in ("OHM", "CAP", "NULL") else 0
    return ukur(batas, b.setara(merah or b.utama[0], hitam or b.utama[1]), adj)


class UjiMeter(unittest.TestCase):
    def test_posisi_volt(self):
        self.assertAlmostEqual(meter.posisi_jarum(dcv(10), 5), 0.5)
        self.assertGreater(meter.posisi_jarum(dcv(10), 12), 1)

    def test_posisi_ac10(self):
        posisi = [meter.posisi_jarum(ACV[0], v / 5) for v in range(51)]
        self.assertAlmostEqual(posisi[0], 0)
        self.assertAlmostEqual(posisi[-1], 1)
        self.assertEqual(posisi, sorted(posisi))

    def test_posisi_ohm_terbalik(self):
        self.assertEqual(meter.posisi_jarum(ohm(1), 0), 1)
        self.assertAlmostEqual(meter.posisi_jarum(ohm(100), meter.OHM_TENGAH * 100), 0.5)
        self.assertLess(meter.posisi_jarum(ohm(1), 1e9), 0.001)

    def test_pengali_sesuai_buku_manual(self):
        manual = {"DCV 0,1": 0.01, "DCV 0,25": 0.001, "DCV 2,5": 0.01, "DCV 10": 1,
                  "DCV 50": 1, "DCV 250": 1, "DCV 1000": 100, "ACV 10": 1, "ACV 50": 1,
                  "ACV 250": 1, "ACV 750": 100, "DCA 50µ": 1, "DCA 2,5m": 0.01,
                  "DCA 25m": 0.1, "DCA 0,25": 1}  # DCA 0,25 dalam mA: 0.001 A = 1 mA
        for b in DCV + ACV + DCA:
            with self.subTest(b.nama):
                self.assertAlmostEqual(b.faktor, manual[b.nama])

    def test_saran_batas(self):
        contoh = [("DCV", 9, DCV[3]), ("DCV", 1.5, DCV[2]), ("DCV", 2000, None),
                  ("ACV", 220, ACV[2]), ("ACV", 12, ACV[1]), ("ACV", 800, None),
                  ("DCA", 15e-3, DCA[2]), ("DCA", 40e-6, DCA[0]), ("DCA", 0.25, DCA[3]),
                  ("DCA", 0.4, None), ("OHM", 2200, OHM[2])]
        for fungsi, nilai, harap in contoh:
            with self.subTest(fungsi=fungsi, nilai=nilai):
                self.assertEqual(meter.saran_batas(fungsi, nilai), harap)

    def test_posisi_sakelar(self):
        for daftar in meter.SEMUA.values():
            for b in daftar:
                self.assertEqual(meter.batas_di(meter.indeks_dari(b), b.fungsi), b)
        self.assertEqual(meter.indeks_dari(meter.DB[1]), meter.indeks_dari(ACV[1]))
        self.assertEqual(meter.indeks_dari(meter.LI[4]), meter.INDEKS_C)

    def test_bentuk_skala(self):
        """Garis tiap skala berurutan, dan semua angka tertulis punya garis."""
        for baris, garis in meter.GARIS.items():
            with self.subTest(baris):
                self.assertLessEqual(set(meter.TERTULIS[baris]), set(garis))
                posisi = [meter.posisi_angka(baris, g) for g in sorted(garis)]
                urut = sorted(posisi, reverse=posisi[0] > posisi[-1])
                self.assertEqual(posisi, urut)
                self.assertEqual(len(set(posisi)), len(garis))

    def test_skala_db_cocok_dengan_gambar(self):
        """dB dihitung lewat AC10V; bandingkan dengan letak yang diukur dari gambar."""
        for db, posisi in ((10, 0.223), (15, 0.417), (20, 0.776), (22, 0.976)):
            self.assertAlmostEqual(meter.posisi_angka("DB", db), posisi, delta=0.012)

    def test_kapasitas_bolak_balik(self):
        for c in (0.05, 0.33, 1, 4.7, 10):
            self.assertAlmostEqual(meter.angka_di("C", meter.posisi_angka("C", c)), c)

    def test_baca_masukan(self):
        contoh = {"7,5": (7.5, None), "7.5": (7.5, None), " 1,5k ": (1500, None),
                  "9 V": (9, "V"), "470 ohm": (470, "Ω"), "1kΩ": (1000, "Ω"),
                  "2k\u2126": (2000, "Ω"), "150 mV": (0.15, "V"), "2M": (2e6, None),
                  ",5": (0.5, None), "20 mA": (0.02, "A"), "40 µA": (40e-6, "A"),
                  "40uA": (40e-6, "A"), "220 VAC": (220, "VAC"), "12 vdc": (12, "V")}
        for teks, (nilai, satuan) in contoh.items():
            with self.subTest(teks):
                hasil = meter.baca_masukan(teks)
                self.assertAlmostEqual(hasil[0], nilai)
                self.assertEqual(hasil[1], satuan)
        for teks in ("", "abc", "-5", "1,2,3", "5 W"):
            with self.subTest(teks), self.assertRaises(ValueError):
                meter.baca_masukan(teks)

    def test_baca_jawaban(self):
        contoh = [("15", DCA[2], 15), ("15 mA", DCA[2], 15), ("15m", DCA[2], 15),
                  ("0,015 A", DCA[2], 15), ("40", DCA[0], 40), ("40 µA", DCA[0], 40),
                  ("1,5k", OHM[2], 1500), ("220 VAC", ACV[2], 220), ("150m", DCV[2], 0.15)]
        for teks, batas, nilai in contoh:
            with self.subTest(teks):
                self.assertAlmostEqual(meter.baca_jawaban(teks, batas), nilai)
        lain = [("-5", meter.NULL[0], -5), ("−2,4 V", meter.NULL[0], -2.4),
                ("+3", meter.NULL[0], 3), ("-10 dB", meter.DB[0], -10), ("0,47", meter.CAP[0], 0.47),
                ("0,47 µF", meter.CAP[0], 0.47), ("470 mA", meter.LI[0], 470), ("200", meter.HFE[0], 200)]
        for teks, batas, nilai in lain:
            with self.subTest(teks):
                self.assertAlmostEqual(meter.baca_jawaban(teks, batas), nilai)
        with self.assertRaises(meter.SatuanSalah):
            meter.baca_jawaban("5 ohm", DCV[3])
        with self.assertRaises(ValueError):
            meter.baca_jawaban("-5", DCV[3])

    def test_tulis_nilai(self):
        contoh = [(1500, "Ω", "1,5 kΩ"), (200000, "Ω", "200 kΩ"), (2e6, "Ω", "2 MΩ"),
                  (0.005, "V", "0,005 V"), (100, "V", "100 V"), (0.015, "A", "15 mA"),
                  (40e-6, "A", "40 µA"), (15, "mA", "15 mA")]
        for nilai, satuan, teks in contoh:
            self.assertEqual(meter.tulis_nilai(nilai, satuan), teks)
        self.assertEqual(meter.tulis_nilai(4.7e-7, "F"), "0,47 µF")
        self.assertEqual(meter.tulis_nilai(-5, "V"), "−5 V")
        self.assertEqual(meter.tulis_nilai(200, ""), "200")

    def test_gelang_resistor(self):
        contoh = {100: "cokelat hitam cokelat emas", 2200: "merah merah merah emas",
                  47000: "kuning ungu jingga emas", 4.7: "kuning ungu emas emas",
                  1e6: "cokelat hitam hijau emas", 0: "hitam", 1e15: "",
                  4750: "kuning ungu hijau cokelat emas"}
        for nilai, warna in contoh.items():
            with self.subTest(nilai):
                self.assertEqual(meter.gelang_resistor(nilai), warna.split())


class UjiSoal(unittest.TestCase):
    def test_soal_acak_selalu_sah(self):
        acak = random.Random(1)
        for _ in range(2000):
            for jenis in (*meter.BACA, "CAMPUR", "LAIN", "SEMUA"):
                s = soal.buat_soal(jenis, acak.random() < 0.5, acak)
                self.assertTrue(0.05 < meter.posisi_jarum(s.batas, s.nilai) < 1)
                self.assertLessEqual(s.nilai, inf if s.batas.fungsi == "OHM"
                                     else s.batas.maks)
                self.assertIn(kategori_baca(s.batas.fungsi), KATEGORI)
                self.assertEqual(soal.periksa(s, s.nilai).status, "tepat")
                # Jawaban yang tertulis di penjelasan harus dinilai tepat juga.
                tertulis = soal.jelaskan(s.batas, s.nilai).split(" = ")[-1]
                self.assertEqual(
                    soal.periksa(s, meter.baca_jawaban(tertulis, s.batas)).status, "tepat")

    def test_bobot_campuran(self):
        acak = random.Random(2)
        bobot = {"DCV": 0, "ACV": 0, "DCA": 1, "OHM": 0}
        self.assertEqual({soal.buat_soal("CAMPUR", False, acak, bobot).batas.fungsi
                          for _ in range(50)}, {"DCA"})

    def test_penilaian(self):
        s = soal.Soal(dcv(10), 6)
        self.assertEqual(soal.periksa(s, 6.1).status, "tepat")
        self.assertEqual(soal.periksa(s, 6.2).status, "hampir")
        self.assertEqual(soal.periksa(s, 7).status, "salah")

    def test_mengenali_kesalahan(self):
        contoh = [
            (soal.Soal(dcv(2.5), 1.5), 150, "faktor"), (soal.Soal(dcv(2.5), 1.5), 15, "koma"),
            (soal.Soal(dcv(10), 6), 30, "baris"), (soal.Soal(ohm(100), 1500), 15, "faktor"),
            (soal.Soal(ohm(100), 1500), 1.5, "koma"), (soal.Soal(ohm(1), 30), 100, "skala"),
            (soal.Soal(ACV[0], 2), 1.72, "baris"), (soal.Soal(DCA[2], 15), 150, "faktor"),
            (soal.Soal(meter.DB[1], 26), 12, "faktor"), (soal.Soal(meter.NULL[1], -15), 15, "tanda"),
            (soal.Soal(meter.NULL[0], 3), 15, "baris"), (soal.Soal(meter.LV[0], 1), 2, "baris"),
            (soal.Soal(meter.LI[0], 50), 5, "faktor"), (soal.Soal(meter.LI[1], 5), 2, "baris"),
        ]
        for s, jawaban, harap in contoh:
            with self.subTest(batas=s.batas.nama, jawaban=jawaban):
                self.assertEqual(soal.periksa(s, jawaban).kesalahan, harap)


class UjiUkur(unittest.TestCase):
    def test_tegangan(self):
        aa = benda.Sumber("AA", 1.5)
        b = ukur_benda(DCV[2], aa)
        self.assertEqual(b.kode, "pas")
        self.assertAlmostEqual(b.posisi, 0.6, places=3)
        self.assertEqual(ukur_benda(DCV[2], aa, "-", "+").kode, "terbalik")
        self.assertEqual(ukur_benda(DCV[1], aa).kode, "lebih")
        self.assertEqual(ukur_benda(ACV[0], aa).kode, "fungsi")

    def test_tegangan_ac(self):
        pln = benda.Sumber("PLN", 220, ac=True)
        for pasangan in (("+", "-"), ("-", "+")):  # AC tidak punya polaritas
            b = ukur_benda(ACV[2], pln, *pasangan)
            self.assertEqual(b.kode, "pas")
            self.assertAlmostEqual(b.nilai, 220, places=1)
        self.assertAlmostEqual(ukur_benda(ACV[3], pln).posisi, 0.22, places=3)
        self.assertEqual(ukur_benda(DCV[5], pln).kode, "fungsi")

    def test_sekring(self):
        contoh = [(DCA[3], benda.Sumber("AA", 1.5), "putus"),
                  (OHM[0], benda.Sumber("AKI", 12), "putus"),
                  (OHM[1], benda.Sumber("PLN", 220, ac=True), "putus"),
                  (OHM[1], benda.Sumber("AA", 1.5), "bahaya"),
                  (DCA[0], benda.Sumber("9V", 9), "bahaya")]
        for batas, b, kode in contoh:
            with self.subTest(batas=batas.nama, benda=b.nama):
                self.assertEqual(ukur_benda(batas, b).kode, kode)
        self.assertEqual(ukur(DCV[3], Setara(dc=5), sekring=False).kode, "sekring")

    def test_arus(self):
        b = benda.Arus(15e-3)
        hasil = ukur_benda(DCA[2], b)
        self.assertEqual(hasil.kode, "pas")
        self.assertAlmostEqual(hasil.nilai, 9 / (600 + 10))
        self.assertEqual(ukur_benda(DCA[2], b, "-", "+").kode, "terbalik")
        self.assertEqual(ukur_benda(DCA[1], b).kode, "lebih")
        self.assertEqual(ukur_benda(OHM[1], b).kode, "bahaya")

    def test_kalibrasi_ohm(self):
        for batas in OHM:
            pas = adj_pas(batas)
            self.assertAlmostEqual(geser_nol(batas, pas), 0)
            self.assertAlmostEqual(ukur(batas, Setara(), pas).posisi, 1)
            self.assertLess(ukur(batas, Setara(), -1).posisi, 0.95)
        tepat = ukur_benda(OHM[2], benda.Resistor(2200))
        self.assertAlmostEqual(tepat.nilai, 2200, places=3)
        meleset = ukur(OHM[2], Setara(r=2200), -1)
        self.assertGreater(meleset.nilai, 2400)

    def test_komponen(self):
        x10, x1k = OHM[1], OHM[3]
        d = benda.Dioda()
        self.assertEqual(ukur_benda(x10, d, "katoda", "anoda").kode, "pas")
        self.assertEqual(ukur_benda(x10, d, "anoda", "katoda").kode, "buka")
        for merah, hitam, kode in (("E", "B", "pas"), ("C", "B", "pas"), ("B", "E", "buka"),
                                   ("C", "E", "buka"), ("E", "C", "buka")):
            self.assertEqual(ukur_benda(x10, benda.Transistor(), merah, hitam).kode, kode)
        self.assertEqual(ukur_benda(x10, benda.Transistor("putus")).kode, "buka")
        self.assertGreater(ukur_benda(x10, benda.Transistor("korslet"), "C", "E").posisi, 0.99)
        ayun = ukur_benda(x1k, benda.Kapasitor())
        self.assertEqual((ayun.kode, round(ayun.tau, 3)), ("ayun", 2.0))
        for jenis in benda.KOMPONEN:
            self.assertEqual(set(jenis.kesimpulan), set(jenis.kondisi_mungkin))

    def test_nol_tengah(self):
        lima, dualima = meter.NULL
        self.assertAlmostEqual(ukur(lima, None, adj_pas(lima)).posisi, 0.5)
        aa, kotak = benda.Sumber("AA", 1.5), benda.Sumber("9V", 9)
        self.assertAlmostEqual(ukur_benda(lima, aa).posisi, 0.65, places=3)
        terbalik = ukur_benda(lima, aa, "-", "+")
        self.assertEqual(terbalik.kode, "pas")
        self.assertAlmostEqual(terbalik.nilai, -1.5, places=3)
        self.assertEqual(ukur_benda(lima, kotak).kode, "lebih")
        self.assertEqual(ukur_benda(lima, kotak, "-", "+").kode, "lebih")
        self.assertAlmostEqual(ukur_benda(dualima, kotak, "-", "+").nilai, -9, places=2)

    def test_kapasitansi(self):
        c = meter.CAP[0]
        for mikro in (0.1, 0.47, 1, 4.7, 10):
            hasil = ukur_benda(c, benda.KapasitorBernilai(mikro * 1e-6))
            self.assertEqual(hasil.kode, "ayun")
            self.assertAlmostEqual(hasil.nilai * 1e6, mikro, places=4)
        self.assertEqual(ukur_benda(c, benda.Kapasitor()).kode, "lebih")
        self.assertAlmostEqual(ukur(c, Setara(), adj_pas(c)).posisi, 1)

    def test_led_dan_skala_lv(self):
        """Skala LV = 3 V x (1 - posisi) menunjukkan tegangan maju dioda."""
        for b, volt in ((benda.Dioda(), 0.67), (benda.Led(), 1.81)):
            hasil = ukur_benda(OHM[1], b, "katoda", "anoda")
            self.assertAlmostEqual(3 * (1 - hasil.posisi), volt, delta=0.02)

    def test_setiap_kondisi_bisa_dibedakan(self):
        """Tiap kondisi komponen harus memberi hasil ukur yang berbeda."""
        for jenis in benda.KOMPONEN:
            pola = set()
            for kondisi in jenis.kondisi_mungkin:
                b = jenis(kondisi)
                pola.add(tuple((h.kode, round(h.posisi, 2)) for m in b.titik for t in b.titik
                               if m != t for h in [ukur_benda(OHM[1], b, m, t)]))
            self.assertEqual(len(pola), len(jenis.kondisi_mungkin), jenis.nama)


class UjiRangkaian(unittest.TestCase):
    def volt(self, r, merah, hitam="E"):
        return ukur_benda(DCV[3], r, merah, hitam).nilai

    def test_normal(self):
        r = benda.Rangkaian()
        self.assertAlmostEqual(self.volt(r, "A"), 9, delta=0.05)
        self.assertAlmostEqual(self.volt(r, "C"), 3, delta=0.05)
        self.assertAlmostEqual(self.volt(r, "B", "C"), 6, delta=0.05)
        self.assertAlmostEqual(self.volt(r, "D"), 0, delta=0.01)
        self.assertGreater(r.terang_lampu(), 0.99)

    def test_kerusakan(self):
        harap = {"baterai": (2.4, 2.4, 0.8, 0), "sakelar": (9, 0, 0, 0),
                 "resistor": (9, 9, 0, 0), "lampu": (9, 9, 9, 0), "kabel": (9, 9, 9, 9)}
        self.assertEqual(set(harap), set(benda.Rangkaian.KERUSAKAN))
        for rusak, volt in harap.items():
            for titik, v in zip("ABCD", volt):
                with self.subTest(rusak=rusak, titik=titik):
                    self.assertAlmostEqual(self.volt(benda.Rangkaian(rusak), titik), v,
                                           delta=0.1)
            self.assertLess(benda.Rangkaian(rusak).terang_lampu(), 0.4)

    def test_sakelar_mati(self):
        r = benda.Rangkaian(menyala=False)
        self.assertAlmostEqual(r.terang_lampu(), 0)
        self.assertAlmostEqual(ukur_benda(OHM[1], r, "B", "C").nilai, 100, delta=1)
        self.assertEqual(ukur_benda(OHM[1], benda.Rangkaian("lampu", False), "C", "D").kode,
                         "buka")
        self.assertEqual(ukur_benda(OHM[1], benda.Rangkaian(), "B", "C").kode, "bahaya")
        # Probe arus di antara A dan B menggantikan sakelar, jadi lampu ikut menyala.
        self.assertAlmostEqual(ukur_benda(DCA[3], r, "A", "B").nilai, 0.06, delta=0.002)
        self.assertGreater(r.terang_lampu(("A", "B", 1.0)), 0.95)
        self.assertEqual(ukur_benda(DCA[3], benda.Rangkaian(), "A", "E").kode, "putus")


class UjiRangkaianLain(unittest.TestCase):
    BATAS = {"PARALEL": DCV[3], "PEMBAGI": DCV[4], "ADAPTOR": DCV[4], "RUMAH": ACV[2]}

    def volt(self, r, merah, hitam, batas=None):
        return ukur_benda(batas or self.BATAS[r.kunci], r, merah, hitam).nilai

    def test_normal(self):
        p = benda.Paralel()
        self.assertGreater(min(p.nyala().values()), 0.95)
        self.assertAlmostEqual(self.volt(benda.Pembagi(), "B", "C"), 6, delta=0.05)
        a = benda.Adaptor()
        self.assertAlmostEqual(self.volt(a, "P", "M"), 11.3, delta=0.1)
        self.assertAlmostEqual(self.volt(a, "S1", "S2", ACV[1]), 9, delta=0.1)
        self.assertAlmostEqual(self.volt(a, "L", "N", ACV[2]), 220, delta=1)
        self.assertEqual(ukur_benda(DCV[4], a, "S1", "S2").kode, "fungsi")
        self.assertEqual(ukur_benda(ACV[2], a, "L", "M").nilai, 0)  # terpisah oleh trafo
        r = benda.Rumah()
        self.assertAlmostEqual(self.volt(r, "T", "G"), 220, delta=1)
        self.assertGreater(r.nyala()["lampu"], 0.95)
        self.assertAlmostEqual(benda.Rumah(menyala=False).nyala()["lampu"], 0, places=4)

    def test_tiap_kerusakan_punya_ciri_sendiri(self):
        """Pola tegangan di semua titik harus berbeda untuk tiap kerusakan."""
        for jenis in benda.RANGKAIAN:
            pola = {}
            for rusak in (None, *jenis.KERUSAKAN):
                r = jenis(rusak)
                bacaan = [round(x, 1) for x in r.nyala().values()]
                for t in r.titik:
                    for h in r.titik:
                        if t != h:
                            s = r.setara(t, h)
                            dalam = 200000.0
                            bagi = dalam / (dalam + s.r) if s.r != inf else 0
                            bacaan.append((round(s.dc * bagi), round(s.ac * bagi)))
                pola.setdefault(tuple(bacaan), []).append(rusak)
            self.assertEqual(len(pola), len(jenis.KERUSAKAN) + 1, (jenis.nama, pola.values()))

    def test_lampu_sesuai_kerusakan(self):
        self.assertLess(benda.Paralel("lampu1").nyala()["lampu1"], 0.01)
        self.assertGreater(benda.Paralel("lampu1").nyala()["lampu2"], 0.95)
        for rusak in benda.Rumah.KERUSAKAN:
            self.assertLess(benda.Rumah(rusak).nyala()["lampu"], 0.01, rusak)


class UjiHfe(unittest.TestCase):
    def test_hfe(self):
        x10 = OHM[1]
        for jenis, pasangan in (("NPN", ("E", "JACK")), ("PNP", ("JACK", "E"))):
            t = benda.TransistorHfe(200, jenis)
            self.assertEqual(ukur_benda(x10, t, *pasangan).kode, "buka")
            t.pasang_klip()
            hasil = ukur_benda(x10, t, *pasangan)
            self.assertAlmostEqual(meter.nilai_di(meter.HFE[0], hasil.posisi), 200, delta=1)
            self.assertEqual(ukur_benda(x10, t, *reversed(pasangan)).kode, "buka")
            t.klip = {"hitam": "C", "merah": "B"}
            self.assertLess(meter.nilai_di(meter.HFE[0],
                                           ukur_benda(x10, t, *pasangan).posisi), 10)

    def test_iceo(self):
        silikon, germanium = benda.dari_teks("HFE-6T: NPN"), benda.dari_teks("HFE-6T: PNP")
        self.assertEqual(ukur_benda(OHM[2], silikon, "E", "C").kode, "buka")
        bocor = ukur_benda(OHM[2], germanium, "C", "E")  # PNP: merah di C, hitam di E
        self.assertAlmostEqual(meter.nilai_di(meter.LI[2], bocor.posisi), 0.214, delta=0.005)

    def test_db(self):
        for db, batas in ((10, ACV[0]), (20, ACV[0]), (28, ACV[1])):
            s = benda.SinyalAudio(db)
            self.assertTrue(s.cek_batas(batas))
            posisi = ukur_benda(batas, s).posisi
            self.assertAlmostEqual(meter.nilai_di(s.skala_baca(batas), posisi), db, delta=0.6)


class UjiAlat(unittest.TestCase):
    def test_baterai_lemah(self):
        for batas in OHM:
            self.assertLess(ukur(batas, Setara(), 1.0, daya=0.8).posisi, 0.95)
        self.assertAlmostEqual(ukur(DCV[3], Setara(dc=5), daya=0.8).posisi, 0.5, places=3)

    def test_angka_di_kebalikan_posisi(self):
        for baris, garis in meter.GARIS.items():
            for a in garis:
                if baris == "DB" and a < 0:
                    continue
                self.assertAlmostEqual(meter.angka_di(baris, meter.posisi_angka(baris, a)), a,
                                       places=5, msg=f"{baris} {a}")


class UjiCatatan(unittest.TestCase):
    def test_toleransi(self):
        self.assertTrue(catatan.periksa(DCV[3], 9, 9.29))
        self.assertFalse(catatan.periksa(DCV[3], 9, 9.31))
        self.assertTrue(catatan.periksa(DCV[0], 0.05, 0.0549))  # DCV 0,1: 5%
        self.assertFalse(catatan.periksa(ACV[2], 220, 231))
        self.assertTrue(catatan.periksa(meter.NULL[0], -3, -3.2))
        bawah, atas = catatan.rentang(OHM[2], 2000)
        self.assertAlmostEqual(meter.posisi_jarum(OHM[2], bawah), 0.53)
        self.assertAlmostEqual(meter.posisi_jarum(OHM[2], atas), 0.47)
        self.assertFalse(catatan.periksa(OHM[2], 2000, 2400))
        self.assertTrue(catatan.periksa(OHM[2], 2000, 2400, toleransi=0.1))
        self.assertEqual(catatan.rentang(OHM[0], 5000)[1], inf)


class UjiPapan(unittest.TestCase):
    def volt(self, p, merah, hitam, batas=DCV[3]):
        return ukur_benda(batas, p, merah, hitam).nilai

    def test_contoh(self):
        lampu = benda.Papan(benda.CONTOH_RAKITAN["Lampu dan sakelar"])
        self.assertAlmostEqual(self.volt(lampu, "C2", "C3"), 9, delta=0.15)
        self.assertGreater(lampu.nyala()["C2", "C3"], 0.95)
        lampu.balik_sakelar(("A1", "B1"))
        self.assertAlmostEqual(lampu.nyala()["C2", "C3"], 0, places=4)
        self.assertAlmostEqual(self.volt(lampu, "A1", "B1"), 9, delta=0.05)
        paralel = benda.Papan(benda.CONTOH_RAKITAN["Dua lampu paralel"])
        self.assertEqual([x > 0.9 for x in paralel.nyala().values()], [True, True])
        bagi = benda.Papan(benda.CONTOH_RAKITAN["Pembagi tegangan"])
        self.assertAlmostEqual(self.volt(bagi, "C2", "C3"), 4.5, delta=0.05)
        for data in benda.CONTOH_RAKITAN.values():
            p = benda.Papan(data)
            self.assertFalse(p.korslet())
            self.assertEqual(p.ke_data(), data)

    def test_menyusun(self):
        p = benda.Papan()
        self.assertFalse(p.bertegangan)
        self.assertEqual(ukur_benda(OHM[0], p, "A1", "B1").kode, "buka")
        p.pasang(("A1", "B1"), "B9")
        self.assertAlmostEqual(self.volt(p, "B1", "A1"), 9, delta=0.01)
        p.pasang(("A1", "B1"), "B9")  # diklik lagi: berbalik arah
        self.assertEqual(ukur_benda(DCV[3], p, "B1", "A1").kode, "terbalik")
        for ruas in (("A1", "A2"), ("B1", "B2"), ("A2", "B2")):
            p.pasang(ruas, "KABEL")
        self.assertTrue(p.korslet())
        p.pasang(("A2", "B2"), "R100")
        self.assertFalse(p.korslet())
        p.pasang(("A1", "B1"), None)
        self.assertAlmostEqual(ukur_benda(OHM[0], p, "A1", "B1").nilai, 100, delta=0.5)
        # Dua baterai AA seri = 3 V
        seri = benda.Papan([["A1", "B1", "B15", 0, 1], ["B1", "C1", "B15", 0, 1]])
        self.assertAlmostEqual(self.volt(seri, "C1", "A1"), 3, delta=0.01)

    def test_data_rusak_diabaikan(self):
        self.assertEqual(benda.Papan([["A1", "D4", "KABEL", 0, 1], ["A1", "B1", "XX", 0, 1]]).isi, {})


class UjiPengaruhAlat(unittest.TestCase):
    def test_beban(self):
        """Alat 20 kohm/V menurunkan tegangan pada rangkaian berhambatan besar."""
        for ohm, batas, volt in ((1000, DCV[3], 5.985), (100000, DCV[3], 4.8),
                                 (1000000, DCV[3], 1.714), (1000000, DCV[4], 4.0)):
            hasil = ukur_benda(batas, benda.PembagiUji(ohm))
            self.assertAlmostEqual(hasil.nilai, volt, delta=0.01)


class UjiDigital(unittest.TestCase):
    def test_angka(self):
        contoh = {9.0412: "9.04", 0.5: "0.500", -1.563: "-1.563", 19.99: "19.99", 220.4: "220",
                  1999: "1999", 2500: "OL", 0: "0.000", 1.9999: "2.00"}
        for nilai, teks in contoh.items():
            self.assertEqual(benda.angka_digital(nilai), teks)


class UjiKasus(unittest.TestCase):
    def test_tindakan_lengkap(self):
        for k in kasus.DAFTAR:
            self.assertLessEqual(set(k.tindakan), set(k.kelas.KERUSAKAN))
            self.assertEqual(len(set(k.tindakan.values())), len(k.tindakan))


class UjiMisi(unittest.TestCase):
    def test_contoh_masuk_akal(self):
        kunci = [m.kunci for m in misi.DAFTAR]
        self.assertEqual(len(kunci), len(set(kunci)))
        for m in misi.DAFTAR:
            with self.subTest(m.kunci):
                self.assertTrue(bool(m.rentang) + bool(m.pilihan) + bool(m.acuan) == 1)
                self.assertNotIn(getattr(m.contoh, "kunci", ""), ("PLN", "TRAFO"))
                if m.rentang:
                    self.assertEqual(misi.periksa_angka(m, m.nilai)[0], "tepat")
                    self.assertEqual(misi.periksa_angka(m, 1e6)[0], "salah")
        r = next(m for m in misi.DAFTAR if m.acuan)
        self.assertEqual(misi.periksa_angka(r, 2300, 2200, OHM[2])[0], "tepat")
        self.assertEqual(misi.periksa_angka(r, 4000, 2200, OHM[2])[0], "hampir")


class UjiPelajaran(unittest.TestCase):
    def test_isi(self):
        kunci = [p.kunci for p in pelajaran.DAFTAR]
        self.assertEqual(len(kunci), len(set(kunci)))
        for t in pelajaran.TEORI + pelajaran.DIGITAL:
            self.assertEqual(len(set(t.pilihan)), 3)
        for p in pelajaran.DAFTAR:
            if p.halaman == "praktik":
                self.assertIn(p.pilihan, meter.SEMUA)
                self.assertEqual(benda.acak_praktik(random.Random(1), p.pilihan).fungsi, p.pilihan)


class UjiBenda(unittest.TestCase):
    def test_dari_teks(self):
        contoh = {"Baterai AA: 1,5 V": "AA", "9 V": "9V", "Aki mobil: 12 V": "AKI",
                  "5 V": "CATU", "220 VAC": "PLN", "Trafo: 12 VAC": "TRAFO",
                  "330 ohm": "RESISTOR", "15 mA": "ARUS", "Dioda": "DIODA",
                  "10 dB": "AUDIO", "HFE-6T: PNP": "HFE",
                  "transistor npn": "TRANSISTOR", "LED": "LED", "0,47 µF": "KAPASITOR"}
        for teks, kunci in contoh.items():
            self.assertEqual(benda.dari_teks(teks).kunci, kunci)
        for teks in ("", "5", "halo", "0 mA"):
            with self.assertRaises(ValueError):
                benda.dari_teks(teks)

    def test_praktik_selalu_bisa_diselesaikan(self):
        acak = random.Random(3)
        for _ in range(3000):
            b = benda.acak_praktik(acak)
            batas = next(x for x in meter.SEMUA[b.fungsi] if b.cek_batas(x))
            if b.kunci == "HFE":
                self.assertEqual(ukur_benda(batas, b).kode, "buka")  # klip belum dipasang
                b.pasang_klip()
            hasil = ukur_benda(batas, b)
            self.assertEqual(hasil.kode, "ayun" if b.fungsi == "CAP" else "pas",
                             (b.kunci, b.nilai, batas.nama))
            self.assertGreater(hasil.posisi, 0.1)
            skala = b.skala_baca(batas)
            s = soal.Soal(skala, meter.nilai_di(skala, hasil.posisi))
            tertulis = soal.jelaskan(skala, s.nilai).split(" = ")[-1]
            self.assertEqual(
                soal.periksa(s, meter.baca_jawaban(tertulis, skala)).status, "tepat")
            if skala == batas and b.fungsi != "CAP":
                self.assertAlmostEqual(s.nilai, hasil.nilai / batas.basis,
                                       delta=1e-6 * max(1, abs(s.nilai)))


class UjiKemajuan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.berkas = Path(self.folder.name) / "kemajuan.json"

    def test_per_hari(self):
        k, kini = Kemajuan(self.berkas), date.today().isoformat()
        k.catat("OHM", True)
        k.data["harian"]["2026-01-05"] = {"benar": 1, "jumlah": 7}       # riwayat versi lama
        k.catat_lulus("baterai")
        k.catat_lulus("baterai")
        self.assertEqual(Kemajuan(self.berkas).per_hari(), {"2026-01-05": 7, kini: 2})

    def test_simpan_dan_muat(self):
        k = Kemajuan(self.berkas)
        self.assertIsNone(k.terlemah())
        for benar in (True, False, False):
            k.catat("OHM", benar, "" if benar else "faktor")
            k.catat("DCV", True)
        lagi = Kemajuan(self.berkas)
        self.assertEqual(lagi.jumlah("OHM"), (1, 3))
        self.assertEqual(lagi.terlemah(), "OHM")
        self.assertEqual(lagi.kesalahan_tersering(), [("faktor", 2)])
        self.assertEqual(lagi.hari_ini(), (4, 6))
        self.assertGreater(lagi.bobot()["OHM"], lagi.bobot()["DCV"])

    def test_berkas_versi_lama(self):
        """kemajuan.json dari versi sebelumnya tidak boleh dianggap rusak."""
        self.berkas.write_text('{"kategori": {"DCV": {"benar": 3, "jumlah": 4, "akhir": '
                               '[true, false]}}, "kesalahan": {"koma": 1}, "harian": {}}',
                               encoding="utf-8")
        k = Kemajuan(self.berkas)
        self.assertEqual(k.jumlah("DCV"), (3, 4))
        self.assertFalse(self.berkas.with_suffix(".rusak.json").exists())
        k.catat_lulus("bagian")
        k.catat_ujian(70, 300)
        k.catat_ujian(60, 200)
        k.tambah_catatan({"batas": "DCV 10"})
        k.ubah_setelan("suara", False)
        lagi = Kemajuan(self.berkas)
        self.assertTrue(lagi.lulus("bagian"))
        self.assertEqual(lagi.nilai_ujian(), (60, 70))
        self.assertEqual(lagi.data["catatan"][0]["batas"], "DCV 10")
        self.assertFalse(lagi.setelan("suara", True))
        self.assertEqual(lagi.jumlah("DCV"), (3, 4))

    def test_ulangan_berjeda(self):
        k, hari = Kemajuan(self.berkas), date(2027, 1, 1)
        s = harian.SoalSesi("baca", soal.Soal(DCV[2], 1.5))
        self.assertEqual(s.kunci, "baca|DCV|2,5|150")
        self.assertEqual(harian.dari_kunci(s.kunci).isi, s.isi)
        k.catat_ulang(s.kunci, True, hari)
        self.assertEqual(k.data["ulang"], {})  # yang belum pernah salah tidak dijadwalkan
        k.catat_ulang(s.kunci, False, hari)
        self.assertEqual(k.jatuh_tempo(hari), [])
        for jeda in harian.JEDA:
            self.assertEqual(k.jatuh_tempo(hari + timedelta(days=jeda - 1)), [])
            hari += timedelta(days=jeda)
            self.assertEqual(k.jatuh_tempo(hari), [s.kunci])
            self.assertIn(s.kunci, [x.kunci for x in harian.susun(k, random.Random(1), hari)])
            k.catat_ulang(s.kunci, True, hari)
        self.assertEqual(k.data["ulang"], {})
        for rusak in ("", "baca|XX|1|2", "baca|DCV", "teori|tidak ada", "baca|DCV|2,5|abc"):
            self.assertIsNone(harian.dari_kunci(rusak))

    def test_semua_soal_bisa_diulang(self):
        acak = random.Random(5)
        for _ in range(500):
            s = harian.SoalSesi("baca", soal.buat_soal("SEMUA", False, acak))
            lagi = harian.dari_kunci(s.kunci)
            self.assertEqual(lagi.isi.batas, s.isi.batas)
            self.assertEqual(soal.periksa(lagi.isi, s.isi.nilai).status, "tepat", s.kunci)

    def test_runtun(self):
        k, hari = Kemajuan(self.berkas), date(2027, 1, 1)
        self.assertEqual(k.runtun(hari), 0)
        for i in range(3):
            k.catat_harian(hari + timedelta(days=i))
            k.catat_harian(hari + timedelta(days=i))  # dua kali sehari tetap satu
        self.assertEqual(k.runtun(hari + timedelta(days=3)), 3)
        self.assertEqual(k.runtun(hari + timedelta(days=4)), 0)
        k.catat_harian(hari + timedelta(days=6))
        self.assertEqual(k.runtun(hari + timedelta(days=6)), 1)

    def test_susunan_harian(self):
        k = Kemajuan(self.berkas)
        for _ in range(12):
            k.catat("DCV", True)
            k.catat("OHM", False)
        self.assertGreater(k.perlu_dilatih("OHM"), k.perlu_dilatih("DCV"))
        for i in range(60):
            daftar = harian.susun(k, random.Random(i))
            self.assertEqual(len(daftar), 5)
            kunci = [s.kunci for s in daftar if s.kunci]
            self.assertEqual(len(kunci), len(set(kunci)))

    def test_berkas_rusak_disisihkan(self):
        for isi in ("{rusak", "[]", '{"kategori": {"OHM": 5}, "kesalahan": {}, "harian": {}}'):
            self.berkas.write_text(isi, encoding="utf-8")
            k = Kemajuan(self.berkas)
            self.assertEqual(k.jumlah("OHM"), (0, 0))
            self.assertEqual(self.berkas.with_suffix(".rusak.json").read_text("utf-8"), isi)
            k.catat("OHM", True)
            self.assertEqual(Kemajuan(self.berkas).jumlah("OHM"), (1, 1))


if __name__ == "__main__":
    unittest.main()
