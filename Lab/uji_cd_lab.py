"""Uji CD800a di meja lab. Jalankan: python uji_cd_lab.py"""

import sys
import unittest
from pathlib import Path

_DASAR = Path(__file__).resolve().parent.parent
sys.path[1:1] = [str(_DASAR / n) for n in ("Pembangkit", "CatuDaya", "Osiloskop")]

import cd_lab  # noqa: E402
import kasus_lab as kl  # noqa: E402
from lab import RakitanLab  # noqa: E402
from psu import Psu  # noqa: E402
from rakitan import _isi  # noqa: E402
from rangkaian import Papan  # noqa: E402
from setelan import siapkan_psu, siapkan_sfg  # noqa: E402
from sfg import Sfg  # noqa: E402


def ukur(isi, mode, merah, hitam, volt=0.0, arus=0.5, vpp=0.01, rusak=None):
    """(meter, bacaan, isi layar) setelah alatnya ikut dihitung."""
    s, p, m = Sfg(), Psu(), cd_lab.MeterCd()
    siapkan_sfg(s, vpp=vpp)
    siapkan_psu(p, volt, arus, keluar=volt > 0)
    r = RakitanLab(Papan(_isi(*isi)), s, p)
    r.rusak = rusak or {}
    m.mode, m.titik = mode, {"merah": merah, "hitam": hitam}
    r.tambahan = m.bagian()
    r.segarkan()
    if m.periksa(r):
        r.tambahan = []
        r.segarkan()
    b = m.bacaan(r)
    return m, b, cd_lab.tulis_layar(mode, b)


class UjiCdLab(unittest.TestCase):
    def test_volt(self):
        """10 MΩ: membebani pembagi 1 MΩ sedikit saja, dan minus jika terbalik."""
        bagi = (("R", "+2 B2", 1e6), ("R", "B2 -2", 1e6))
        self.assertAlmostEqual(ukur(bagi, "DCV", "B2", "-2", 9.0)[1].nilai, 4.286, delta=0.01)
        angka, satuan = ukur(bagi, "DCV", "-2", "B2", 9.0)[2]
        self.assertAlmostEqual(float(angka), -4.285, delta=0.01)
        self.assertEqual(satuan, "V")
        self.assertEqual(ukur((("R", "GEN B2", 100),), "ACV", "GEN", "-2", vpp=2.0)[2], ("0.707", "V"))

    def test_ohm_bunyi_dioda(self):
        r, d = (("R", "A1 A3", 4700),), (("D", "A1 A3", 0),)
        self.assertEqual(ukur(r, "OHM", "A1", "A3")[2], ("4.70", "kΩ"))
        self.assertEqual(ukur(r, "OHM", "A1", "B5")[1].kode, "buka")
        self.assertEqual(ukur(r, "OHM", "A1", "A3", volt=5.0)[1].kode, "tegangan")
        self.assertAlmostEqual(ukur(d, "DIODA", "A1", "A3")[1].nilai, 0.6, delta=0.1)
        self.assertEqual(ukur(d, "DIODA", "A3", "A1")[2], ("OL", "V"))
        self.assertEqual(ukur((("L", "A1 A3", 0),), "DIODA", "A1", "A3")[1].kode, "buka")
        for ohm, bunyi in ((1, True), (330, False)):
            m, b, _ = ukur((("R", "A1 A3", ohm),), "BUNYI", "A1", "A3")
            self.assertEqual(m.berbunyi(b), bunyi, ohm)

    def test_arus(self):
        seri = (("R", "+2 A2", 899), ("W", "B2 -2", 0))
        self.assertEqual(ukur(seri, "DCA", "A2", "B2", 9.0)[2], ("10.00", "mA"))
        m, b, _ = ukur((("R", "+2 A2", 1), ("W", "B2 -2", 0)), "DCA", "A2", "B2", 9.0, 3.0)
        self.assertEqual((m.sekring, b.kode), (False, "sekring"))

    def test_kasus(self):
        """Ketiga pasangan kerusakan yang mirip juga bisa dibedakan dengan alat ini."""
        for k, a, b, titik in ((kl.PENGUAT, (0, "korslet"), (1, "putus"), "B2"),
                               (kl.REGULATOR, (0, "putus"), (1, "korslet"), "B2"),
                               (kl.KEDIP, (4, "putus"), (5, "korslet"), "C5")):
            layar = [ukur(k.isi, "DIODA" if k is not kl.PENGUAT else "OHM", titik, "-1",
                          rusak=k.pengganti(x))[2] for x in (a, b)]
            self.assertNotEqual(*layar, k.kunci)


if __name__ == "__main__":
    unittest.main()
