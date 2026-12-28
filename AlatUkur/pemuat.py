"""Memuat beberapa aplikasi yang nama berkasnya sama tanpa saling tertukar.

Multimeter dan osiloskop sama-sama punya gambar.py, halaman.py, dan seterusnya. Di sini setiap
aplikasi mendapat ruang namanya sendiri: "import gambar" di dalam kode osiloskop selalu berarti
gambar.py milik osiloskop.
"""

import builtins
import sys
import types
from pathlib import Path

import terjemah


class Pemuat:
    def __init__(self, folder, awalan, kecuali=()):
        """folder: satu folder, atau beberapa. Yang disebut lebih dulu didahulukan.

        kecuali: modul yang tetap diimpor seperti biasa, supaya hanya ada satu.
        """
        self.awalan = awalan
        daftar = [folder] if isinstance(folder, (str, Path)) else folder
        self.nama = {p.stem: p for f in reversed(daftar) for p in Path(f).glob("*.py")
                     if p.stem not in kecuali}
        self.modul = {}
        self._bawaan = {**vars(builtins), "__import__": self._impor}

    def _impor(self, nama, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and nama in self.nama:
            return self.ambil(nama)
        return builtins.__import__(nama, globals, locals, fromlist, level)

    def ambil(self, nama):
        """Modul milik aplikasi ini, dimuat sekali saja."""
        if nama in self.modul:
            return self.modul[nama]
        berkas = self.nama[nama]
        m = types.ModuleType(f"{self.awalan}.{nama}")
        m.__file__ = str(berkas)
        m.__dict__["__builtins__"] = self._bawaan
        self.modul[nama] = sys.modules[m.__name__] = m   # dataclass mencarinya di sys.modules
        try:
            exec(terjemah.kompilasi(berkas), m.__dict__)
        except BaseException:
            del self.modul[nama], sys.modules[m.__name__]
            raise
        return m
