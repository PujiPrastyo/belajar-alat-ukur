"""Berkas yang dipakai bersama dua kelompok alat harus sama persis. Jalankan: python uji_kembar.py"""

import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
KEMBAR = ("bahasa.py", "pengaturan.py", "peralihan.py", "perbesaran.py", "tautan.py", "tema.py")


class UjiKembar(unittest.TestCase):
    def test_sama(self):
        for n in KEMBAR:
            a, b = ((AKAR / f / n).read_text(encoding="utf-8") for f in ("Osiloskop", "Multimeter"))
            self.assertEqual(a, b, n)


if __name__ == "__main__":
    unittest.main()
