"""Letak kode dan data, juga di dalam .exe dan setelah dipasang."""

import json
import os
import sys
from pathlib import Path

import versi

# Urutannya sama dengan DAFTAR_ALAT di jendela.py: folder data dan kodenya, lalu namanya di dalam .exe.
FOLDER = ("Multimeter", "MultimeterDigital", "LcrMeter", "Osiloskop", "LogicAnalyzer", "Pembangkit",
          "CatuDaya", "Lab")
_FOLDER_KODE = ("multimeter", "digital", "lcr", "osiloskop", "logika", "pembangkit", "catudaya", "lab")


def folder_kode():
    """{kunci: folder kodenya}, dari sumbernya atau dalam .exe."""
    if getattr(sys, "frozen", False):
        return {n: Path(sys._MEIPASS) / n for n in _FOLDER_KODE}
    dasar = Path(__file__).resolve().parent.parent
    return {n: dasar / f for n, f in zip(_FOLDER_KODE, FOLDER)}


def folder_data():
    """Folder yang berisi folder semua alat. Kemajuannya di subfolder masing-masing jika ada.

    Yang dipasang dengan installer menyimpannya di folder pengguna, supaya tidak ikut hilang saat
    aplikasinya diperbarui atau dihapus. Yang lain menyimpannya di sebelah .exe.
    """
    if getattr(sys, "frozen", False):
        program = Path(sys.executable).parent
        dasar = os.environ.get("LOCALAPPDATA")
        if not dasar or not (program / versi.PENANDA).is_file():
            return program
        data = Path(dasar) / versi.FOLDER_DATA
        for nama in FOLDER:
            (data / nama).mkdir(parents=True, exist_ok=True)
        return data
    return Path(__file__).resolve().parent.parent


def bahasa_tersimpan(data):
    """Bahasa yang dipilih di Setelan, atau None."""
    try:
        return json.loads((data / "tampilan.json").read_text("utf-8")).get("bahasa")
    except (OSError, ValueError, AttributeError):
        return None
