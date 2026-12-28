"""Uji kasus di meja lab. Jalankan: python uji_kasus.py

Yang terpenting: setiap kerusakan yang ditanyakan bisa ditemukan dengan alat yang ada di meja.
"""

import sys
import unittest
from functools import lru_cache
from itertools import combinations
from pathlib import Path

_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "Osiloskop")]

import kasus_lab as kl  # noqa: E402
import yx360  # noqa: E402
from gambar_papan import berkedip  # noqa: E402
from setelan import siapkan_psu, siapkan_sfg  # noqa: E402


@lru_cache(None)
def rakitan(kunci, rusak=None):
    return next(k for k in kl.DAFTAR if k.kunci == kunci).rakitan(rusak)


def tempat(k):
    """Pasangan titik yang wajar diukur: setiap titik ke ground, dan kedua kaki tiap komponen."""
    pasangan = [(t, "-1") for t in k.titik()]
    for b in k.papan().bagian:
        if b.jenis != "W":
            pasangan.append(b.kaki[1:3] if b.jenis in "QM" else b.kaki[:2])
    return pasangan


def beda_tegangan(k, a, b):
    """Terlihat jelas di multimeter (DC) atau osiloskop (Vpp dan periodenya)."""
    x, y = rakitan(k.kunci, a), rakitan(k.kunci, b)
    for t in tempat(k):
        (v, vpp), (w, wpp) = kl.ukur(x, *t), kl.ukur(y, *t)
        if abs(v - w) > max(0.25, 0.2 * max(abs(v), abs(w))):
            return True
        if abs(vpp - wpp) > max(0.1, 0.3 * max(vpp, wpp)):
            return True
    if x.hasil.sendiri and y.hasil.sendiri:
        return max(x.frek / y.frek, y.frek / x.frek) > 1.4
    return any(x.psu.kanal[n].cc != y.psu.kanal[n].cc for n in (1, 2))


def jarum_ohm(k, rusak, merah, hitam, batas):
    """Letak jarum YX360TRF saat semua catu daya dan pembangkitnya mati."""
    r, m = k.rakitan(rusak), yx360.Meter()
    siapkan_psu(r.psu)
    siapkan_sfg(r.sfg)
    r.sfg.nyala = False
    m.batas, m.titik = batas, {"merah": merah, "hitam": hitam}
    r.tambahan = m.bagian()
    r.segarkan()
    return m.bacaan(r).jarum


def beda_ohm(k, a, b):
    """(merah, hitam, batas) yang membedakan dua kerusakan, atau None."""
    for x, y in tempat(k):
        for merah, hitam in ((x, y), (y, x)):
            for batas in yx360.BATAS["OHM"][:4]:
                if abs(jarum_ohm(k, a, merah, hitam, batas)
                       - jarum_ohm(k, b, merah, hitam, batas)) > 0.1:
                    return merah, hitam, batas.nama
    return None


class UjiKasus(unittest.TestCase):
    def test_sehat(self):
        """Rangkaian yang sehat bekerja seperti uraiannya, tanpa peringatan apa pun."""
        for k in kl.DAFTAR:
            r = rakitan(k.kunci)
            self.assertEqual((r.peringatan(), r.catatan, r.pesan), ([], "", ""), k.kunci)
            self.assertFalse(any(r.psu.kanal[n].cc for n in (1, 2)), k.kunci)
        volt = {k: kl.ukur(rakitan(k), t) for k, t in (
            ("adaptor", "B2"), ("penguat", "A6"), ("opamp", "B4"), ("regulator", "B4"))}
        self.assertTrue(volt["adaptor"][0] > 6 and volt["adaptor"][1] < 0.5, volt)
        self.assertGreater(volt["penguat"][1], 1.5)
        self.assertAlmostEqual(volt["opamp"][1], 10, delta=0.3)
        self.assertAlmostEqual(volt["regulator"][0], 5, delta=0.3)
        self.assertAlmostEqual(1 / rakitan("kedip").frek, 1.0, delta=0.1)
        self.assertEqual(berkedip(rakitan("kedip")), (5,))

    def test_bisa_ditemukan(self):
        """Setiap kerusakan mengubah sesuatu yang bisa diukur saat rangkaiannya menyala."""
        for k in kl.DAFTAR:
            for x in k.rusak:
                self.assertTrue(beda_tegangan(k, x, None), (k.kunci, x))

    def test_tidak_tertukar(self):
        """Tidak ada dua kerusakan yang hasil ukurnya sama. Yang mirip dibedakan dengan ohm."""
        for k in kl.DAFTAR:
            mirip = {frozenset(p) for p in combinations(k.rusak, 2) if not beda_tegangan(k, *p)}
            for a, b in map(tuple, mirip):
                cara = beda_ohm(k, a, b)
                self.assertIsNotNone(cara, (k.kunci, a, b))
                if "-v" in sys.argv:
                    print(k.kunci, a, b, cara)

    def test_keluhan(self):
        """Keluhannya sesuai dengan yang terjadi di keluaran rangkaiannya."""
        def led(k, x, i):
            r = rakitan(k, x)
            return r.arus_led(i), berkedip(r)

        for x, y in kl.ADAPTOR.rusak.items():
            dc, vpp = kl.ukur(rakitan("adaptor", x), "B2")
            self.assertEqual(y.keluhan, "normal" if dc > 6 else "dengung" if dc > 1 else
                             "hangat" if vpp > 1 else "mati", x)
        sehat = kl.ukur(rakitan("penguat"), "A6")[1]
        for x, y in kl.PENGUAT.rusak.items():
            dc, vpp = kl.ukur(rakitan("penguat", x), "A6")
            self.assertEqual(y.keluhan, "duk" if dc > 1 else "hilang" if vpp < 0.05 * sehat else
                             "pelan" if vpp < 0.5 * sehat else "pecah", x)
        for x, y in kl.OPAMP.rusak.items():
            vpp = kl.ukur(rakitan("opamp", x), "B4")[1]
            self.assertEqual(y.keluhan, "mati" if vpp < 0.1 else "kecil" if vpp < 3 else "pecah", x)
        for x, y in kl.KEDIP.rusak.items():
            arus, kedip = led("kedip", x, 5)
            t = 1 / rakitan("kedip", x).frek
            self.assertEqual(y.keluhan, "mati" if arus < 1e-3 else "terus" if not kedip else
                             "lambat" if t > 5 else "lama", x)
        for x, y in kl.PWM.rusak.items():
            arus, _ = led("pwm", x, 8)
            self.assertEqual(y.keluhan, "mati" if arus < 1e-3 else "terang", x)
            if y.keluhan == "terang":
                self.assertGreater(arus, 1.6 * led("pwm", None, 8)[0])
        for x, y in kl.REGULATOR.rusak.items():
            r = rakitan("regulator", x)
            dc = kl.ukur(r, "B4")[0]
            self.assertEqual(y.keluhan, "tinggi" if dc > 8 else
                             "cc" if r.psu.kanal[1].cc else "mati", x)

    def test_tulisan(self):
        """Setiap keluhan terpakai, dan semua kalimatnya bisa disusun."""
        for k in kl.DAFTAR:
            self.assertEqual({x.keluhan for x in k.rusak.values()}, set(k.keluhan), k.kunci)
            nama = [n for _, n in k.komponen()]
            self.assertEqual(len(set(nama)), len(nama))
            self.assertEqual(dict(k.sehat()).keys() - set(k.titik()) - {"Periode"}, set())
            for x, y in k.rusak.items():
                sakit, sehat = k.bukti(x).split("eharusnya ")
                self.assertNotIn(sehat.strip(" ."), sakit, (k.kunci, x))
                self.assertIn(": ", k.sebut(x))
                self.assertTrue(y.sebab.endswith("."))

    def test_petunjuk(self):
        """Makin lama makin jelas, dan kerusakannya sendiri tidak pernah disebut."""
        for k in kl.DAFTAR:
            nama = dict(k.komponen())
            for x, y in k.rusak.items():
                isi = k.petunjuk(x)
                self.assertEqual(len(isi), 4 if y.ohm else 3, (k.kunci, x))
                self.assertFalse(any(n in isi[0] for n in nama.values()), isi[0])
                self.assertGreaterEqual(sum(n in isi[1] for n in nama.values()), 2, isi[1])
                self.assertIn(nama[x[0]], isi[1])
                akhir = isi[-1].split(": ")[1].rstrip(".").split("; atau ")
                self.assertEqual(len(set(akhir)), 2, isi[-1])
                self.assertIn(nama[x[0]], akhir)
                self.assertFalse(y.sebab in " ".join(isi) or k.sebut(x) in " ".join(isi))

    def test_gambar_tetap(self):
        """Yang rusak tidak terlihat dari gambarnya: komponennya sama, LED-nya hanya gelap."""
        for k in kl.DAFTAR:
            asli = k.papan().bagian
            for x in k.rusak:
                r = rakitan(k.kunci, x)
                self.assertEqual(r.papan.bagian, asli)
                self.assertNotEqual(r.komponen[x[0]], asli[x[0]])
        self.assertEqual(rakitan("kedip", (5, "korslet")).arus_led(5), 0.0)
        self.assertEqual(berkedip(rakitan("kedip", (5, "korslet"))), ())


if __name__ == "__main__":
    unittest.main()
