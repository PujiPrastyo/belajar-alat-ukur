"""Membuat BelajarMultimeter.exe dari kode di folder ini.

Butuh PyInstaller (pip install pyinstaller). Jalankan: python buat_exe.py
"""

import struct
import sys
import tempfile
from pathlib import Path

import PyInstaller.__main__
from PyQt5.QtCore import QBuffer
from PyQt5.QtWidgets import QApplication

from gambar import ikon

FOLDER = Path(__file__).parent
NAMA = "BelajarMultimeter"
TIDAK_DIPAKAI = ("tkinter", "numpy", "PIL", "unittest", "PyQt5.QtNetwork", "PyQt5.QtQml",
                 "PyQt5.QtMultimedia", "PyQt5.QtWebEngineWidgets", "PyQt5.QtSql")


def tulis_ikon(berkas):
    """Menyimpan ikon aplikasi sebagai .ico berisi beberapa ukuran."""
    gambar = []
    for ukuran in (16, 32, 48, 64, 256):
        wadah = QBuffer()
        wadah.open(QBuffer.WriteOnly)
        ikon(ukuran).save(wadah, "PNG")
        gambar.append((ukuran, bytes(wadah.data())))
    letak = 6 + 16 * len(gambar)
    kepala, isi = struct.pack("<HHH", 0, 1, len(gambar)), b""
    for ukuran, data in gambar:
        kepala += struct.pack("<BBBBHHII", ukuran % 256, ukuran % 256, 0, 0, 1, 32,
                              len(data), letak + len(isi))
        isi += data
    berkas.write_bytes(kepala + isi)


def main():
    app = QApplication(sys.argv)  # dibutuhkan untuk menggambar ikon
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as sementara:
        berkas_ikon = Path(sementara) / "ikon.ico"
        tulis_ikon(berkas_ikon)
        PyInstaller.__main__.run([
            str(FOLDER / "main.py"), "--name", NAMA, "--onefile", "--windowed", "--noconfirm",
            "--icon", str(berkas_ikon), "--distpath", str(FOLDER),
            "--workpath", str(Path(sementara) / "kerja"), "--specpath", sementara,
            *(x for modul in TIDAK_DIPAKAI for x in ("--exclude-module", modul)),
        ])
    app.quit()


if __name__ == "__main__":
    main()
