"""Membuat BelajarAlatUkur.exe: semua alat dan meja lab dalam satu aplikasi.

Butuh PyInstaller (pip install pyinstaller). Jalankan: python buat_exe.py [folder tujuan]
Kode semua aplikasi disertakan sebagai berkas biasa, lalu dimuat oleh pemuat.py.
"""

import ast
import os
import sys
import tempfile
from pathlib import Path

import PyInstaller.__main__
from PyQt5.QtWidgets import QApplication

import potret
import terjemah
import versi
from jendela import FOLDER_LAB, folder_kode
from pemuat import Pemuat

FOLDER = Path(__file__).resolve().parent
NAMA = "BelajarAlatUkur"
BUKAN_APLIKASI = {"uji", "buat_exe", "buat_installer", "main"}      # juga semua uji_*
TIDAK_DIPAKAI = ("tkinter", "numpy", "PIL", "unittest", "PyQt5.QtNetwork", "PyQt5.QtQml",
                 "PyQt5.QtMultimedia", "PyQt5.QtWebEngineWidgets", "PyQt5.QtSql")


def berkas_kode(folder):
    return sorted(p for p in folder.glob("*.py")
                  if p.stem not in BUKAN_APLIKASI and not p.stem.startswith("uji_"))


def pustaka(berkas, sendiri):
    """Modul luar yang diimpor, karena PyInstaller tidak membaca berkas data."""
    hasil = set()
    for p in berkas:
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                hasil |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not n.level:
                hasil.add(n.module)
    return {m for m in hasil if m.split(".")[0] not in sendiri}


def tulis_versi(berkas):
    """Keterangan yang tampil di Properties > Details pada .exe-nya."""
    angka = tuple(int(x) for x in versi.VERSI.split(".")) + (0,)
    isi = {"FileDescription": versi.NAMA, "ProductName": versi.NAMA, "FileVersion": versi.VERSI,
           "ProductVersion": versi.VERSI, "OriginalFilename": f"{NAMA}.exe"}
    berkas.write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={angka}, prodvers={angka}), kids=["
        "StringFileInfo([StringTable('042104B0', ["
        + ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in isi.items())
        + "])]), VarFileInfo([VarStruct('Translation', [1057, 1200])])])", encoding="utf-8")


def bangun(tujuan, satu_berkas=True):
    """satu_berkas: .exe tunggal. Selain itu berupa folder, yang terbuka lebih cepat."""
    pilihan = []
    sendiri = {p.stem for folder in folder_kode().values() for p in folder.glob("*.py")}
    for nama, folder in folder_kode().items():
        berkas = berkas_kode(folder)
        for p in berkas:
            pilihan += ["--add-data", f"{p}{os.pathsep}{nama}"]
        for m in sorted(pustaka(berkas, sendiri)):
            pilihan += ["--hidden-import", m]
    # Jendela gabungannya juga dimuat sebagai berkas biasa, supaya bisa diterjemahkan.
    for p in berkas_kode(FOLDER):
        pilihan += ["--add-data", f"{p}{os.pathsep}utama"]
    for m in sorted(pustaka(berkas_kode(FOLDER), {p.stem for p in FOLDER.glob("*.py")})):
        pilihan += ["--hidden-import", m]
    for p in terjemah.FOLDER.glob("*/*.json"):
        pilihan += ["--add-data", f"{p}{os.pathsep}terjemahan/{p.parent.name}"]
    pembuat = Pemuat(folder_kode()["osiloskop"], "osiloskop").ambil("buat_exe")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as sementara:
        ikon = Path(sementara) / "ikon.ico"
        pembuat.tulis_ikon(ikon)
        keterangan = Path(sementara) / "versi.txt"
        tulis_versi(keterangan)
        # Gambar alat di beranda dibuat sekarang, supaya jendelanya langsung lengkap.
        gambar = Path(sementara) / "potret"
        gambar.mkdir()
        dengan = {"digital": ("digital", "multimeter"), "lcr": ("lcr", "osiloskop"),
                  "logika": ("logika", "osiloskop"), "pembangkit": ("pembangkit", "osiloskop"),
                  "catudaya": ("catudaya", "osiloskop"),
                  "lab": FOLDER_LAB}
        potret.simpan(gambar, {k: Pemuat(tuple(folder_kode()[n] for n in dengan.get(k, (k,))),
                                         f"potret_{k}").ambil for k in potret.KUNCI})
        pilihan += ["--add-data", f"{gambar}{os.pathsep}potret"]
        PyInstaller.__main__.run([
            str(FOLDER / "main.py"), "--name", NAMA, "--windowed", "--noconfirm",
            "--onefile" if satu_berkas else "--onedir", "--icon", str(ikon),
            "--version-file", str(keterangan), "--distpath", str(tujuan),
            "--workpath", str(Path(sementara) / "kerja"), "--specpath", sementara, *pilihan,
            *(x for m in TIDAK_DIPAKAI for x in ("--exclude-module", m)),
        ])


if __name__ == "__main__":
    app = QApplication(sys.argv)
    bangun(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else FOLDER.parent)
