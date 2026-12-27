"""Uji soal, ujian, pelajaran, dan misi SFG-2110. Jalankan: python uji_materi.py"""

import random
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "Osiloskop"))

import satuan  # noqa: E402
import sfg_pelajaran as materi  # noqa: E402
import sfg_soal  # noqa: E402
import sfg_ujian  # noqa: E402
from kemajuan import Kemajuan  # noqa: E402
from osilo import Osilo  # noqa: E402
from sfg import Meja, Sfg  # noqa: E402


class UjiSetel(unittest.TestCase):
    def setUp(self):
        self.m = Meja(Sfg())

    def test_jawaban_diterima(self):
        acak = random.Random(1)
        for _ in range(2000):
            s = sfg_soal.buat("campur", acak)
            sfg_soal.kerjakan(s, self.m)
            self.assertTrue(sfg_soal.periksa(s, self.m)[0], s)
            self.assertFalse(self.m.sfg.terpotong, s)
            self.assertEqual(sfg_soal.dari_kunci(sfg_soal.kunci(s)), s)

    def test_kesalahan_dikenali(self):
        s = sfg_soal.Soal("offset", "sinus", 22000, 3.0, 2.0)
        g = self.m.sfg

        def ubah(kunci, tindakan):
            sfg_soal.kerjakan(s, self.m)
            tindakan()
            benar, pesan, kesalahan = sfg_soal.periksa(s, self.m)
            self.assertEqual((benar, kesalahan), (False, kunci), pesan)
            self.assertIn(kunci, sfg_soal.KESALAHAN)

        ubah("bentuk", lambda: g.tekan("WAVE"))
        ubah("frek", lambda: setattr(g, "f", 23000))
        ubah("satuan", lambda: setattr(g, "f", 22_000_000))
        ubah("beban", lambda: setattr(self.m, "beban", True))
        ubah("tegangan", lambda: g.atur("ampl", 0.5))
        ubah("tarik", lambda: g.tarik("offset"))
        ubah("offset", lambda: g.atur("offset", -0.2))
        kecil = sfg_soal.Soal("kecil", "sinus", 10000, 0.1)
        sfg_soal.kerjakan(kecil, self.m)
        g.redam = False
        self.assertEqual(sfg_soal.periksa(kecil, self.m)[2], "redam")

    def test_kunci_rusak(self):
        for x in ("", "a|b", "duty|kotak|x|1|0|50", "duty|kotak|0|1|0|50", "aneh|sinus|1|1|0|50"):
            self.assertIsNone(sfg_soal.dari_kunci(x))

    def test_misteri(self):
        """Angka di soal sama dengan yang terukur di osiloskop."""
        acak = random.Random(4)
        g = self.m.sfg
        for _ in range(60):
            s = sfg_soal.misteri(acak)
            self.m.kotak = s.kotak()
            g.awal()
            g.atur("ampl", 0.03)
            if s.satuan == "Hz":
                g.f = round(s.nilai * 10)
            o = Osilo()
            for i, k in enumerate(o.kanal):
                k.sambung, k.redam, k.probe, k.nyala = (self.m, 2 * i), 1, 1, True
            o.autoset()
            o.maju(1.0)
            x = o.ukur(1)["Vpp"] / o.ukur(0)["Vpp"]
            if s.satuan == "Hz":
                self.assertAlmostEqual(x, 0.7, delta=0.07, msg=s)
            else:
                self.assertAlmostEqual(x / s.nilai, 1, delta=0.1, msg=s)
            self.assertEqual(sfg_soal.periksa_misteri(s, s.nilai)[0], "tepat")
            self.assertEqual(sfg_soal.periksa_misteri(s, s.nilai * 2)[0], "salah")

    def test_harian(self):
        with tempfile.TemporaryDirectory() as d:
            k = Kemajuan(Path(d) / "p.json")
            s = sfg_soal.buat("duty")
            k.catat_ulang(sfg_soal.kunci(s), False, date.today() - timedelta(days=5))
            k.catat_ulang("rusak", False, date.today() - timedelta(days=5))
            daftar = sfg_soal.susun(k)
            self.assertEqual((len(daftar), daftar[0]), (5, s))


class UjiMateri(unittest.TestCase):
    def test_pelajaran(self):
        kunci = {t.kunci for t in materi.TUGAS}
        dipakai = [t for p in materi.DAFTAR if p.halaman == "praktik" for t in p.pilihan]
        self.assertEqual(sorted(dipakai), sorted(kunci))
        self.assertEqual({p.halaman for p in materi.DAFTAR},
                         {"kenali", "praktik", "setel", "misteri"})

    def test_tugas_belum_selesai_di_awal(self):
        for t in materi.TUGAS:
            o = Osilo()
            o.meja, o.meja_kembali = Meja(Sfg()), False
            m, satu, dua = t.siapkan(o)
            for k, titik in zip(o.kanal, (satu, dua)):
                k.sambung = None if titik is None else (m, titik)
            self.assertTrue(t.cek(o, m), t.kunci)

    def test_misi(self):
        for x in materi.MISI:
            o = Osilo()
            o.meja = Meja(Sfg())
            m, titik = x.contoh(o)
            self.assertIs(m, o.meja)
            self.assertNotEqual(bool(x.pilihan), bool(x.rentang), x.kunci)
            if x.rentang:
                tepat = next(r for r in x.rentang if r[2] == "tepat")
                self.assertEqual(materi.periksa_angka(x, (tepat[0] + tepat[1]) / 2)[0], "tepat")

    def test_ujian(self):
        acak = random.Random(6)
        for _ in range(300):
            d = sfg_ujian.buat(acak)
            self.assertEqual(len(d), 10)
            for b in d:
                self.assertTrue(b.tanya and b.kunci_jawaban and sfg_ujian.nama_materi(b.materi))
                if b.jenis == "misteri":
                    b.jawab_angka(satuan.baca(b.kunci_jawaban.replace("×", ""), b.satuan))
                    self.assertTrue(b.benar, b)
        for t in sfg_ujian.TEORI:
            self.assertEqual(len(set(t[2:])), 3)


if __name__ == "__main__":
    unittest.main()
