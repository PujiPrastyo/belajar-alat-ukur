"""Uji YX360TRF di meja lab dan proyek lanjutan. Jalankan: python uji_yx360.py"""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "Osiloskop")]

import proyek  # noqa: E402
import yx360  # noqa: E402
from lab import RakitanLab  # noqa: E402
from psu import Psu  # noqa: E402
from rakitan import _isi  # noqa: E402
from rangkaian import Papan  # noqa: E402
from setelan import siapkan_psu, siapkan_sfg  # noqa: E402
from sfg import Sfg  # noqa: E402

BAGI = (("R", "+2 B2", 1e5), ("R", "B2 -2", 1e5))
LED = (("R", "+2 A2", 470), ("L", "B2 -2", 0))


def ukur(isi, batas, merah, hitam, volt=0.0, arus=0.1, vpp=0.01):
    """(meter, rakitan, putus atau tidak) setelah alatnya ikut dihitung."""
    s, p, m = Sfg(), Psu(), yx360.Meter()
    siapkan_sfg(s, vpp=vpp)
    siapkan_psu(p, volt, arus, keluar=volt > 0)
    r = RakitanLab(Papan(_isi(*isi)), s, p)
    m.titik = {"merah": merah, "hitam": hitam}
    if batas in ("DCV", "ACV"):
        m.mode = batas
    else:
        m.batas = yx360.cari(batas)
    r.tambahan = m.bagian()
    r.segarkan()
    return m, r, m.periksa(r)


class UjiYx360(unittest.TestCase):
    def nilai(self, harap, *a, persen=2, **k):
        m, r, putus = ukur(*a, **k)
        self.assertFalse(putus)
        b = m.bacaan(r)
        self.assertEqual(b.kode, "pas", a)
        self.assertAlmostEqual(b.nilai, harap, delta=persen / 100 * abs(harap) + 1e-9)
        return b

    def test_beban(self):
        """Makin kecil batas voltnya, makin besar pengaruhnya pada resistor 100 kΩ."""
        self.nilai(4.5, BAGI, "DCV", "B2", "-2", volt=9.0)
        self.nilai(3.6, BAGI, "DCV 10", "B2", "-2", volt=9.0)
        self.nilai(2.25, BAGI, "DCV 2,5", "B2", "-2", volt=9.0)
        self.nilai(4.286, BAGI, "DCV 50", "B2", "-2", volt=9.0)
        self.nilai(3.54, (("R", "GEN -2", 1e4),), "ACV 10", "GEN", "-2", vpp=10.0)

    def test_mentok_dan_terbalik(self):
        m, r, _ = ukur(BAGI, "DCV 2,5", "+2", "-2", volt=9.0)
        self.assertEqual((m.bacaan(r).kode, m.bacaan(r).jarum), ("lebih", yx360.MENTOK))
        m, r, _ = ukur(BAGI, "DCV 10", "-2", "B2", volt=9.0)
        self.assertEqual((m.bacaan(r).kode, m.bacaan(r).jarum), ("terbalik", yx360.KIRI))

    def test_arus(self):
        """Seri dengan LED: arusnya lewat alat ini, dan tanpa alat ini LED-nya mati."""
        self.nilai(0.0147, LED, "DCA 25m", "A2", "B2", volt=9.0)
        _, r, _ = ukur(LED, "DCV", "A2", "B2", volt=9.0)
        self.assertLess(max(map(abs, r.arus(1)[0])), 1e-6)

    def test_sekring(self):
        """DCA langsung ke catu: putus, kecuali batas arus catunya melindungi."""
        self.assertFalse(ukur(BAGI, "DCA 0,25", "+2", "-2", volt=9.0, arus=0.1)[2])
        m, r, putus = ukur(BAGI, "DCA 0,25", "+2", "-2", volt=9.0, arus=3.0)
        self.assertTrue(putus)
        self.assertEqual((m.bagian(), m.bacaan(r).kode), ([], "sekring"))
        m.mode = "DCV"
        self.assertEqual(m.bacaan(r).kode, "sekring")            # alatnya mati di semua batas
        self.assertTrue(ukur(BAGI, "Ω ×1", "+2", "-2", volt=12.0, arus=3.0)[2])

    def test_ohm(self):
        for x, batas in ((470, "Ω ×10"), (4700, "Ω ×100"), (1e5, "Ω ×1k"), (1e6, "Ω ×100k")):
            self.nilai(x, (("R", "B2 B4", x),), batas, "B2", "B4")
        dua = (("R", "B2 B4", 1000), ("R", "B2 B4", 1000))
        self.nilai(500, dua, "Ω ×10", "B2", "B4")                # yang paralel ikut terukur
        self.assertEqual(self.nilai(0, (), "Ω ×1", "B2", "B2").jarum, 1.0)
        dioda = (("D", "B2 B4", 0),)
        m, r, _ = ukur(dioda, "Ω ×10", "B4", "B2")               # hitam di anoda: baterainya plus
        self.assertGreater(m.bacaan(r).jarum, 0.6)
        m, r, _ = ukur(dioda, "Ω ×10", "B2", "B4")
        self.assertEqual(m.bacaan(r).kode, "buka")
        m, r, _ = ukur(BAGI, "Ω ×1k", "B2", "-2", volt=9.0)
        self.assertEqual(m.bacaan(r).kode, "tegangan")

    def test_batas(self):
        m = yx360.Meter()
        self.assertFalse(m.geser(1))                             # otomatis tidak punya urutan
        m.batas = yx360.cari("DCV 0,1")
        self.assertFalse(m.geser(-1))
        self.assertTrue(m.geser(1))
        self.assertEqual((m.nama, m.mode, m.batas.ohm), ("DCV 0,25", "DCV", 5000))
        m.mode = "ACV"
        self.assertEqual((m.batas, m.nama, m.bagian()), (None, "ACV oto", []))
        nama = [b.nama for daftar in yx360.BATAS.values() for b in daftar]
        self.assertEqual((len(nama), len(set(nama))), (20, 20))


class UjiProyekLanjut(unittest.TestCase):
    """Setiap proyek dijalani dengan setelan yang diminta, lalu dijawab dengan angka yang benar."""

    def meja(self, kunci):
        self.p = next(p for p in proyek.DAFTAR if p.kunci == kunci)
        s, p = Sfg(), Psu()
        siapkan_sfg(s, vpp=1.0)
        siapkan_psu(p)
        r = RakitanLab(self.p.papan(), s, p)
        layar = SimpleNamespace(siap=True, kanal=[SimpleNamespace(nyala=True) for _ in "12"])
        m = SimpleNamespace(sfg=s, psu=p, r=r, meter_lab=yx360.Meter(), o=layar, tempat=[None] * 2)
        self.nomor = 0
        self.hitung(m)
        return m

    def hitung(self, m):
        m.r.tambahan = m.meter_lab.bagian()
        m.r.segarkan()

    def psu(self, m, volt, arus, lain=None):
        siapkan_psu(m.psu, volt, arus, True, lain)
        self.hitung(m)

    def probe(self, m, *titik):
        m.tempat = [m.r.titik.index(t) if t else None for t in titik]

    def meter(self, m, batas, merah, hitam):
        m.meter_lab.batas = yx360.cari(batas)
        m.meter_lab.titik = {"merah": merah, "hitam": hitam}
        self.hitung(m)

    def lanjut(self, m, jawab=None):
        x = self.p.langkah[self.nomor]
        if x.tanya and jawab is None:
            jawab = x.jawaban(m)
        status, pesan, _ = proyek.periksa(x, m, jawab)
        self.assertEqual(status, "tepat", (self.p.kunci, self.nomor + 1, pesan))
        if x.ubah:
            x.ubah(m, jawab)
            self.hitung(m)
        self.nomor += 1
        return jawab

    def kurang(self, m, isi, jawab=1.0):
        """Belum bisa lanjut, dan pesannya menyebut yang kurang."""
        status, pesan, _ = proyek.periksa(self.p.langkah[self.nomor], m, jawab)
        self.assertNotEqual(status, "tepat")
        self.assertIn(isi, pesan)

    def test_opamp(self):
        m = self.meja("opamp")
        self.psu(m, 12.0, 0.05)
        self.kurang(m, "CH2")
        self.psu(m, 12.0, 0.05, {2: 12.0})
        for _ in range(3):
            self.lanjut(m)
        self.probe(m, "GEN", "B4")
        self.assertAlmostEqual(self.lanjut(m), 10.0, delta=0.1)
        self.kurang(m, "10,0 kali", 9000.0)
        self.lanjut(m)
        self.kurang(m, "masih utuh")
        siapkan_sfg(m.sfg, vpp=8.0)
        self.hitung(m)
        self.assertAlmostEqual(self.lanjut(m), 10.4, delta=0.4)

    def test_kedip(self):
        m = self.meja("kedip")
        self.psu(m, 9.0, 0.05)
        self.lanjut(m)
        dihitung = self.lanjut(m)
        self.probe(m, "C4", "C2")
        self.assertAlmostEqual(self.lanjut(m), dihitung, delta=0.03)
        self.assertAlmostEqual(self.lanjut(m), 6.0, delta=0.05)
        self.kurang(m, "kali per detik", 1e-7)
        self.lanjut(m)
        self.assertAlmostEqual(self.lanjut(m), 9.8, delta=0.3)

    def _putar(self, m, posisi):
        for b in m.r.papan.bagian:
            if b.jenis == "V":
                b.posisi = posisi
        self.hitung(m)

    def test_pwm(self):
        m = self.meja("pwm")
        self.psu(m, 9.0, 0.05)
        self.lanjut(m)
        self.probe(m, "C4", None)
        self.lanjut(m)
        self.kurang(m, "Duty cycle")
        self._putar(m, 0.15)
        self.lanjut(m)
        self.kurang(m, "merah ke B7")
        self.meter(m, "DCA 50µ", "B7", "A7")
        self.kurang(m, "mentok")
        self.meter(m, "DCA 25m", "B7", "A7")
        redup = self.lanjut(m)
        self._putar(m, 0.9)
        self.assertGreater(self.lanjut(m), 5 * redup)

    def test_regulator(self):
        m = self.meja("regulator")
        self.psu(m, 12.0, 0.2)
        self.lanjut(m)
        self.meter(m, "DCV 10", "B2", "-2")
        zener = self.lanjut(m)
        self.meter(m, "DCV 10", "B4", "-2")
        keluar = self.lanjut(m)
        self.assertAlmostEqual(zener - keluar, 0.7, delta=0.05)
        self.kurang(m, "15 V")
        self.psu(m, 15.0, 0.2)
        self.assertAlmostEqual(self.lanjut(m), keluar, delta=0.05)
        self.meter(m, "DCA 25m", "B4", "B5")
        self.kurang(m, "mentok")
        self.meter(m, "DCA 0,25", "B4", "B5")
        arus = self.lanjut(m)
        self.assertAlmostEqual(self.lanjut(m), (15 - keluar) * arus, delta=0.03)


if __name__ == "__main__":
    unittest.main()
