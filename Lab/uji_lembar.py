"""Uji lembar kerja alat asli. Jalankan: python uji_lembar.py"""

import re
import sys
import tempfile
import unittest
from pathlib import Path

for _nama in ("CatuDaya", "Pembangkit", "Osiloskop"):
    sys.path.append(str(Path(__file__).resolve().parent.parent / _nama))

from PyQt5.QtGui import QImage, QPainter  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import lembar  # noqa: E402
import lembar_pdf  # noqa: E402
from kemajuan_lab import KemajuanLab  # noqa: E402
from lembar import DAFTAR, Simulasi, bandingkan  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)
MENURUT = {x.kunci: x for x in DAFTAR}


def seharusnya(x, **pilihan):
    s = Simulasi(x, **pilihan)
    return {u.kunci: u.hitung(s) for u in x.ukur}


class UjiLembar(unittest.TestCase):
    def test_isi(self):
        """Titik yang disebut di langkah ukurnya ada di skema, dan nilainya sama dengan bahannya."""
        self.assertEqual(len({x.kunci for x in DAFTAR}), len(DAFTAR))
        for x in DAFTAR:
            titik = {a[2].strip("<") for jenis, *a in x.skema if jenis == "titik"}
            for u in x.ukur:
                self.assertLessEqual(set(re.findall(r"\b[ABC]\d\b|\bGEN\b", u.cara)), titik, u.kunci)
            tulisan = " ".join(str(a[-1]) for _, *a in x.skema)
            for k in x.komponen:
                self.assertIn(k.nama, tulisan, x.kunci)
                self.assertIn(k.nama, " ".join(x.bahan), x.kunci)
            self.assertLess(max(x.catu, x.g[2] / 2 + abs(x.g[3])), 13)

    def test_cocok(self):
        """Hasil di dalam rentang wajar selalu diterima, yang jauh di luarnya tidak."""
        for x in DAFTAR:
            wajar = lembar._batas_wajar(x, {})
            for geser, status in ((0, "tepat"), (0.9, "tepat"), (-0.9, "tepat"), (1.6, "")):
                nilai = {k: benar + geser * lebar for k, (benar, lebar) in wajar.items()}
                semua = {h.status for h in bandingkan(x, nilai).hasil}
                self.assertEqual(semua == {"tepat"}, bool(status), (x.kunci, geser, semua))

    def test_angka(self):
        """Beberapa hasil yang bisa dihitung dengan tangan."""
        a = seharusnya(MENURUT["pembagi"])
        self.assertAlmostEqual(a["v1"] + a["v2"], a["vs"], delta=0.05)
        self.assertAlmostEqual(seharusnya(MENURUT["beban"])["meter"], 3.6, delta=0.01)
        a = seharusnya(MENURUT["tapis"])
        self.assertAlmostEqual(a["fc"], 1061 / (1 + 50 / 1500) * (1 + 50 / 1500), delta=15)
        a = seharusnya(MENURUT["waktu"])
        self.assertAlmostEqual(a["tau"], 1e-3, delta=3e-5)
        self.assertAlmostEqual(a["naik"], 2.2e-3, delta=6e-5)
        a = seharusnya(MENURUT["zener"])
        self.assertTrue(a["v4"] < 4.05 and abs(a["v12"] - 5.1) < 0.1)

    def test_salah_pasang(self):
        """Angka dari rangkaian yang salah pasang dikenali penyebabnya."""
        # Yang ini tidak mengubah tegangan yang diukur, jadi memang tidak bisa diketahui.
        tersamar = {("transistor", "R"), ("zener", "R1 10"), ("waktu", "Amplitudo")}
        for x in DAFTAR:
            for sebab, pilihan in lembar.kesalahan(x):
                h = bandingkan(x, seharusnya(x, **pilihan))
                if h.status == "tepat":
                    self.assertTrue(any(k == x.kunci and sebab.startswith(awal)
                                        for k, awal in tersamar), (x.kunci, sebab))
                else:
                    self.assertTrue(h.dugaan, (x.kunci, sebab))

    def test_tertukar(self):
        x = MENURUT["pembagi"]
        self.assertEqual(bandingkan(x, {"vs": 9.0, "v1": 6.2, "v2": 2.8}).dugaan[0],
                         "R1 dan R2 tertukar.")

    def test_salah_baca(self):
        for x in DAFTAR:
            wajar = lembar._batas_wajar(x, {})
            for u in x.ukur:
                benar, lebar = wajar[u.kunci]
                for kali, pesan in u.kali:
                    if abs(benar) <= lebar or abs(benar * kali - benar) <= lebar:
                        continue
                    h, = bandingkan(x, {u.kunci: benar * kali}).hasil
                    self.assertEqual((h.status, h.pesan), ("salah", pesan), (x.kunci, u.kunci, kali))

    def test_bahan_terukur(self):
        """Nilai komponen yang diukur menggeser hasilnya dan mempersempit rentangnya."""
        x = MENURUT["pembagi"]
        biasa, terukur = lembar._batas_wajar(x, {}), lembar._batas_wajar(
            x, {"R1": 1200.0, "R2": 2200.0})
        self.assertGreater(terukur["v1"][0], biasa["v1"][0] + 0.3)
        self.assertLess(terukur["v1"][1], biasa["v1"][1])

    def test_pdf(self):
        """Lembar kosong dan terisi sama-sama muat di satu halaman."""
        for i, x in enumerate(DAFTAR, 1):
            nilai = {k: v * 0.4 for k, v in seharusnya(x).items()}
            isi = {"tanggal": "2027-01-02", "ukur": nilai, "bahan": {}}
            for data in ((), (isi, bandingkan(x, nilai))):
                citra = QImage(794, 1123, QImage.Format_RGB32)
                p = QPainter(citra)
                bawah = lembar_pdf.gambar_halaman(p, i, x, *data)
                p.end()
                self.assertLess(bawah, 1056, x.kunci)

    def test_kemajuan(self):
        """Hasil ukur alat asli tidak ikut hilang saat pembelajarannya diatur ulang."""
        with tempfile.TemporaryDirectory() as d:
            k = KemajuanLab(Path(d) / "lab.json")
            k.data["lembar"]["led"] = {"ukur": {"v1": 7.0}}
            k.data["proyek"]["led"] = {"tanggal": "2027-01-02"}
            k.atur_ulang()
            k = KemajuanLab(k.berkas)
            self.assertEqual((k.data["proyek"], list(k.data["lembar"])), ({}, ["led"]))
            k.atur_ulang(semua=True)
            self.assertEqual(k.data["lembar"], {})


if __name__ == "__main__":
    unittest.main()
