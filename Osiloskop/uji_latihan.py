"""Uji soal dan tugas. Setiap tugas diselesaikan hanya lewat tombol dan kenop panel."""

import math
import random
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import gabungan
import harian
import kasus
import klip
import misi
import pelajaran
import satuan
import sinyal
import soal
import tugas
from bantuan import BAGIAN
from kemajuan import Kemajuan
from osilo import Osilo


class UjiSoal(unittest.TestCase):
    def test_soal_acak(self):
        acak = random.Random(1)
        for _ in range(400):
            for jenis in (*soal.JENIS, "campur"):
                s = soal.buat(jenis, acak.random() < 0.5, acak)
                self.assertEqual(soal.periksa(s, s.jawaban).status, "tepat")
                tertulis = soal.jelaskan(s).split(" = ")[-1]
                self.assertEqual(soal.periksa(s, satuan.baca(tertulis, s.satuan)).status, "tepat",
                                 (s, tertulis))

    def test_layar_sesuai_jawaban(self):
        """Hasil ukur dari gambar di layar harus sama dengan kunci jawabannya."""
        acak = random.Random(2)
        nama = {"vpp": "Vpp", "periode": "Period", "frek": "Freq", "dc": "Vavg", "duty": "Duty"}
        for jenis in nama:
            for i in range(14):
                s, o = soal.buat(jenis, i % 2 == 0, acak), Osilo()
                s.pasang(o)
                o.maju(1.0 + i * 0.137)
                hasil = o.ukur(0)[nama[jenis]]
                self.assertAlmostEqual(hasil / s.jawaban, 1, delta=0.06, msg=s)
                if jenis != "dc":
                    self.assertEqual(o.status, "Trig'd", s)

    def test_mengenali_kesalahan(self):
        s = soal.Soal("vpp", 8, 10, 4.0, 4.0)      # 10 V/kotak
        self.assertEqual(s.jawaban, 40)
        for x, harap in ((4, "skala"), (20, "setengah"), (0.04, "awalan")):
            self.assertEqual(soal.periksa(s, x).kesalahan, harap)
        self.assertEqual(soal.periksa(s, 43).status, "hampir")
        f = soal.Soal("frek", 8, 18, 4.0, 4.0)     # 1 ms/kotak
        self.assertAlmostEqual(f.jawaban, 250)
        self.assertEqual(soal.periksa(f, 0.004).kesalahan, "kebalikan")


class UjiTugas(unittest.TestCase):
    def mulai(self, kunci):
        t, o = tugas.KUNCI[kunci], Osilo()
        o.uji = sinyal.Kompensasi()
        self.t, self.o = t, o
        self.s, satu, dua = t.siapkan(o)
        self.tempel(0, satu)
        self.tempel(1, dua)
        self.saat = 1.0
        self.jalan()
        self.assertNotEqual(self.cek(), "", f"{kunci} sudah selesai sejak awal")
        return o

    def tempel(self, i, tempat):
        self.o.kanal[i].sambung = (None if tempat is None else (self.o.uji, 0)
                                   if tempat == "uji" else (self.s, tempat))

    def jalan(self, n=3):
        for _ in range(n):
            self.saat += 0.0371
            self.o._berikut = 0
            self.o.maju(self.saat)

    def cek(self):
        return self.t.cek(self.o, self.s)

    def beres(self):
        self.jalan()
        self.assertEqual(self.cek(), "")

    def putar_sampai(self, nama, syarat, arah=1, batas=300):
        for _ in range(batas):
            if syarat():
                return
            self.o.putar(nama, arah)
            self.jalan(1)
        self.fail(f"{nama} tidak pernah sampai")

    def test_sinyal_uji(self):
        o = self.mulai("sinyal_uji")
        self.tempel(0, "uji")
        o.tekan("CH1") if o.menu != "CH1" else None
        o.tekan_f(3)
        o.tekan("Autoset")
        self.beres()

    def test_kompensasi(self):
        self.mulai("kompensasi").kanal[0].komp = 0.02
        self.beres()

    def test_skala(self):
        for _ in range(25):
            o = self.mulai("skala")
            f, k = self.s.frekuensi(0), o.kanal[0]
            n = 10 * f
            self.putar_sampai("waktu", lambda: n * o.waktu_div <= 5, 1)
            self.putar_sampai("waktu", lambda: n * o.waktu_div >= 1.5, -1)
            self.putar_sampai("volt1", lambda: self.s.g[0].vpp / k.volt_div <= 7.5, -1)
            self.putar_sampai("volt1", lambda: self.s.g[0].vpp / k.volt_div >= 3, 1)
            self.beres()

    def test_probe10(self):
        o = self.mulai("probe10")
        o.tekan("CH1")
        o.tekan_f(3)
        self.beres()

    def test_stabil(self):
        o = self.mulai("stabil")
        self.putar_sampai("level", lambda: abs(o.level) < 0.2 * self.s.g[0].vpp,
                          -1 if o.level > 0 else 1)
        self.beres()

    def test_lereng(self):
        o = self.mulai("lereng")
        o.tekan("T MENU")
        o.tekan_f(3)
        o.tekan_f(0)
        self.beres()

    def test_tunggal(self):
        o = self.mulai("tunggal")
        self.putar_sampai("level", lambda: o.level > 1.4)
        o.tekan("SINGLE")
        self.jalan()
        self.assertIn("KIRIM PULSA", self.cek())
        self.s.tekan(self.saat + 0.01)
        self.beres()

    def test_riak(self):
        o = self.mulai("riak")
        o.tekan("CH1")
        while o.kanal[0].kopling != "AC":
            o.tekan_f(0)
        o.kanal[0].posisi = 0.0
        self.putar_sampai("volt1", lambda: 0.6 / o.kanal[0].volt_div >= 2.5)
        o.tekan("FORCE")
        self.beres()
        self.assertEqual(self.t.jawaban(self.s), 0.6)

    def test_cursor(self):
        o = self.mulai("cursor")
        o.tekan("Cursor")
        periode = 1 / self.s.frekuensi(0) / o.waktu_div
        o.tekan_f(2)
        self.putar_sampai("var", lambda: abs(o.x[1] - o.x[0] - periode) < 0.04,
                          1 if o.x[1] - o.x[0] < periode else -1)
        self.beres()

    def test_measure(self):
        o = self.mulai("measure")
        o.tekan("Measure")
        o.tekan_f(4)
        self.putar_sampai("var", lambda: o.slot[4][1] == "+Width")
        o.tekan_f(4)
        self.beres()

    def test_derau_dan_glitch(self):
        o = self.mulai("derau")
        o.tekan("Acquire")
        for _ in range(3):
            o.tekan_f(1)
        self.beres()
        o = self.mulai("glitch")
        o.tekan("Acquire")
        o.tekan_f(2)
        self.beres()

    def test_dua_kanal(self):
        for _ in range(6):
            o = self.mulai("dua_kanal")
            self.tempel(1, 1)
            o.tekan("CH2")
            o.tekan("Autoset")
            self.beres()
            self.assertIn(round(self.t.jawaban(self.s)), (30, 45, 60))

    def test_xy(self):
        o = self.mulai("xy")
        o.tekan("H MENU")
        o.tekan_f(4)
        for nama, k in (("pos1", o.kanal[0]), ("pos2", o.kanal[1])):
            self.putar_sampai(nama, lambda k=k: abs(k.posisi) < 0.3, -1 if k.posisi > 0 else 1)
        o.putar("volt1", 1)
        o.putar("volt2", 1)
        self.beres()

    def test_fft(self):
        o = self.mulai("fft")
        o.tekan("MATH")
        o.tekan_f(0)
        o.tekan_f(0)
        self.assertEqual(o.op, "FFT")
        self.putar_sampai("waktu", lambda: o.fft_div <= 1000, -1)
        self.beres()
        # Puncak kedua dari kiri ada di 3 kotak = 3 kHz.
        d = o.spektrum
        puncak = [i for i in range(5, 200) if d[i] > -20 and d[i] == max(d[i - 5:i + 6])]
        self.assertAlmostEqual(puncak[1] / 25 * o.fft_div, 3000, delta=60)

    def test_serial(self):
        o = self.mulai("serial")
        self.putar_sampai("waktu", lambda: o.waktu_div <= 1e-4)
        self.beres()

    def test_alias(self):
        for _ in range(6):
            o = self.mulai("alias")
            self.assertLess(o.ukur(0)["Freq"], 1000)  # yang tampil jauh lebih lambat
            self.putar_sampai("waktu", lambda: 10 * o.waktu_div * self.s.frekuensi(0) <= 6)
            self.beres()

    def test_beban(self):
        o = self.mulai("beban")
        o.kanal[0].redam = 10
        o.tekan("CH1")
        o.tekan_f(3)
        self.putar_sampai("volt1", lambda: 3.8 / o.kanal[0].volt_div >= 3)
        o.tekan("FORCE")
        self.beres()
        self.assertAlmostEqual(o.ukur(0)["Vpp"], self.t.jawaban(self.s), delta=0.2)

    def test_pita(self):
        t, o = tugas.KUNCI["pita"], Osilo()
        self.t, self.o, self.saat = t, o, 1.0
        self.s, satu, _ = t.siapkan(o)
        self.tempel(0, satu)
        self.beres()
        self.assertAlmostEqual(o.ukur(0)["Vpp"], t.jawaban(self.s), delta=0.2)

    def test_ext(self):
        o = self.mulai("ext")
        o.tekan("T MENU")
        o.tekan_f(1)
        o.tekan_f(1)
        self.putar_sampai("level", lambda: o.level_ext > 1.5)
        self.beres()

    def test_klip_baterai(self):
        o = self.mulai("klip_baterai")
        self.tempel(0, 0)
        self.jalan()
        self.assertIn("titik acuan", self.cek())
        self.s.klip[0] = 1
        self.beres()
        self.assertAlmostEqual(o.ukur(0)["Vpp"], 5, delta=0.3)

    def test_klip_selisih(self):
        o = self.mulai("klip_selisih")
        self.tempel(0, 0)
        self.tempel(1, 1)
        self.s.klip = [1, None]
        self.assertIn("R2", self.cek())
        self.s.klip = [2, 2]
        o.tekan("CH2")
        o.tekan("MATH")
        o.tekan_f(1)
        self.beres()
        g = o.gelombang_math()
        self.assertAlmostEqual(max(g) - min(g), 5, delta=0.4)

    def test_semua_punya_uji(self):
        self.assertEqual(len(tugas.KUNCI), len(tugas.DAFTAR))
        for p in pelajaran.DAFTAR:
            if p.halaman == "praktik":
                self.assertLessEqual(set(p.pilihan), set(tugas.KUNCI))
            elif p.halaman == "baca":
                self.assertLessEqual(set(p.pilihan), {*soal.JENIS, "campur"})
        dipakai = {k for p in pelajaran.DAFTAR if p.halaman == "praktik" for k in p.pilihan}
        self.assertEqual(dipakai, set(tugas.KUNCI))
        self.assertGreater(len(BAGIAN), 30)


class UjiKlip(unittest.TestCase):
    def test_tebakan(self):
        for jenis, satu, dua, jawaban in klip.TEBAKAN:
            self.assertEqual(klip.jawaban_tebakan(jenis, satu, dua), jawaban, (jenis, satu, dua))

    def test_tegangan(self):
        r = klip.RangkaianKlip("bumi")
        t = 1.25e-4  # saat gelombang di atas: sumbernya 10 V
        for pasangan, harap in (([None, None], (10, 5, 0)), ([2, 2], (10, 5, 0)),
                                ([1, None], (10, 0, 0)), ([0, None], (0, 0, 0))):
            r.klip = pasangan
            for k in range(3):
                self.assertAlmostEqual(r.volt(k, t), harap[k])
        b = klip.RangkaianKlip("baterai")
        self.assertEqual(b.keadaan, klip.MENGAMBANG)
        b.klip = [1, None]
        self.assertEqual([round(b.volt(k, t), 6) for k in range(3)], [5, 0, -5])
        p = klip.RangkaianKlip("pln")
        self.assertEqual(p.penjelasan()[0], "")
        for titik in (0, 1, 2):
            p.klip = [titik, None]
            self.assertEqual(p.penjelasan()[0], "salah")


class UjiKasus(unittest.TestCase):
    def test_tiap_kerusakan_berbeda(self):
        for k in kasus.DAFTAR:
            self.assertEqual(set(k.tindakan), set(k.bukti))
            pola = set()
            for rusak in (None, *k.tindakan):
                s = k.sumber(rusak)
                ciri = []
                for i in range(len(s.titik)):
                    v = [s.volt(i, 0.0123 + j * 3.3367e-5) for j in range(3000)]
                    rata = sum(v) / len(v)
                    self.assertAlmostEqual(rata, s.rata(i), delta=0.35, msg=(k.kunci, rusak, i))
                    ciri.append((round(max(v), 1), round(min(v), 1), s.frekuensi(i),
                                 round(sum(abs(a - b) for a, b in zip(v, v[1:])) / 300, 1)))
                pola.add(tuple(ciri))
            self.assertEqual(len(pola), len(k.tindakan) + 1, k.kunci)


class UjiGabungan(unittest.TestCase):
    def test_soal(self):
        acak = random.Random(4)
        for _ in range(300):
            s = gabungan.buat(acak)
            self.assertEqual(gabungan.periksa(s, s.jawaban)[0], "tepat")
            tertulis = s.jelaskan().split(" = ")[-1]
            self.assertEqual(gabungan.periksa(s, satuan.baca(tertulis, "V"))[0], "tepat", tertulis)
            meter = gabungan.multimeter(s.sumber(), 0, s.mode)
            self.assertAlmostEqual(meter / s.jawaban, 1, delta=0.01, msg=s)
            o = Osilo()
            s.pasang(o)
            o.maju(1.0)
            self.assertEqual(o.status, "Trig'd", s)

    def test_acv(self):
        g = sinyal.Pembangkit(sinyal.Gelombang("sinus", 50, 20))
        self.assertAlmostEqual(gabungan.multimeter(g, 0, "ACV"), 20 / 2 / math.sqrt(2), delta=0.02)


class UjiMisi(unittest.TestCase):
    def test_contoh(self):
        """Contoh di simulator harus menghasilkan jawaban yang dianggap tepat."""
        nama = {"vpp": "Vpp", "periode": "Period", "tujuh": "Period", "duty": "+Width",
                "measure": "Duty", "riak": "Vpp"}
        for m in misi.DAFTAR:
            o = Osilo()
            o.uji = sinyal.Kompensasi()
            m.contoh(o)
            for i in range(3):
                o._berikut = 0
                o.maju(1 + i * 0.037)
            self.assertEqual(bool(m.pilihan) + bool(m.rentang), 1)
            if m.rentang:
                self.assertEqual(misi.periksa_angka(m, o.ukur(0)[nama[m.kunci]])[0],
                                 "hampir" if m.kunci == "riak" and o.ukur(0)["Vpp"] > 0.6
                                 else "tepat", m.kunci)
                self.assertEqual(misi.periksa_angka(m, 1e6)[0], "salah")


class UjiHarian(unittest.TestCase):
    def test_ulangan(self):
        with tempfile.TemporaryDirectory() as folder:
            k, hari = Kemajuan(Path(folder) / "o.json"), date(2027, 1, 1)
            s = soal.buat("fase", False, random.Random(1))
            teks = harian.kunci(s)
            self.assertEqual(harian.dari_kunci(teks), s)
            for rusak in ("", "{}", '{"jenis": "vpp"}', "[1]"):
                self.assertIsNone(harian.dari_kunci(rusak))
            k.catat_ulang(teks, True, hari)
            self.assertEqual(k.data["ulang"], {})
            k.catat_ulang(teks, False, hari)
            for jeda in harian.JEDA:
                self.assertEqual(k.jatuh_tempo(hari + timedelta(days=jeda - 1)), [])
                hari += timedelta(days=jeda)
                self.assertIn(s, harian.susun(k, random.Random(2), hari))
                k.catat_ulang(teks, True, hari)
            self.assertEqual(k.data["ulang"], {})
            k.catat_harian(hari)
            k.catat_harian(hari + timedelta(days=1))
            self.assertEqual((k.runtun(hari + timedelta(days=1)), len(harian.susun(k))), (2, 5))


class UjiKemajuan(unittest.TestCase):
    def test_per_hari(self):
        with tempfile.TemporaryDirectory() as folder:
            k = Kemajuan(Path(folder) / "o.json")
            self.assertEqual(k.per_hari(), {})
            k.catat_baca("frek", True)
            k.catat("tugas", "vpp")
            k.catat("tugas", "vpp")                      # yang diulang tidak dihitung lagi
            k.catat_latihan("klip", False)
            self.assertEqual(Kemajuan(k.berkas).per_hari(), {date.today().isoformat(): 3})

    def test_simpan(self):
        with tempfile.TemporaryDirectory() as folder:
            berkas = Path(folder) / "o.json"
            k = Kemajuan(berkas)
            for benar in (True, False, False):
                k.catat_baca("frek", benar, "" if benar else "awalan")
            k.catat("tugas", "riak")
            k.catat("tugas", "riak")
            k.catat("pelajaran", "panel")
            lagi = Kemajuan(berkas)
            self.assertEqual((lagi.jumlah("frek"), lagi.terlemah()), ((1, 3), "frek"))
            self.assertEqual(lagi.data["tugas"], ["riak"])
            self.assertTrue(lagi.lulus("panel"))
            berkas.write_text("{rusak", encoding="utf-8")
            self.assertEqual(Kemajuan(berkas).jumlah("frek"), (0, 0))
            self.assertEqual(berkas.with_suffix(".rusak.json").read_text("utf-8"), "{rusak")


class UjiTeksKlip(unittest.TestCase):
    def test_sebab_korslet(self):
        """Baterai mengambang korslet lewat kedua klip, catu berground lewat tanah."""
        for jenis, pasangan, kata in (("baterai", [0, 2], "Kedua klip"), ("bumi", [0, None], "tanah"),
                                      ("bumi", [0, 2], "tanah")):
            r = klip.RangkaianKlip(jenis)
            r.klip = pasangan
            self.assertIn(kata, r.penjelasan()[1])
            self.assertIn("Korslet", r.penjelasan()[1])


if __name__ == "__main__":
    unittest.main()
