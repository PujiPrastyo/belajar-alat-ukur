"""Membuat installer Windows: Pasang-BelajarAlatUkur-<versi>.exe di folder utama.

Butuh PyInstaller dan Inno Setup 6 (https://jrsoftware.org/isinfo.php). Naikkan dulu nomor di
versi.py. Jalankan: python buat_installer.py [letak ISCC.exe]
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)
from PyQt5.QtWidgets import QApplication

import buat_exe
import potret
import versi
from jendela import folder_kode
from pemuat import Pemuat

NASKAH = Path(__file__).resolve().parent / "pemasang" / "pemasang.iss"
# Pustaka yang ikut terbawa, tetapi tidak pernah dipakai: OpenGL, Qt Quick, jaringan, dan
# terjemahan bawaan Qt.
TIDAK_PERLU = (
    "bin/opengl32sw.dll", "bin/d3dcompiler_47.dll", "bin/libGLESv2.dll", "bin/libEGL.dll",
    "bin/Qt5Quick.dll", "bin/Qt5Qml.dll", "bin/Qt5QmlModels.dll", "bin/Qt5WebSockets.dll",
    "bin/Qt5Network.dll", "bin/Qt5DBus.dll", "plugins/platforms/qwebgl.dll",
    "plugins/platforms/qminimal.dll", "plugins/platforms/qoffscreen.dll",
    "plugins/platformthemes/qxdgdesktopportal.dll", "translations")


def cari_iscc():
    """Penyusun Inno Setup, dari baris perintah atau tempat pemasangannya yang biasa."""
    calon = [Path(sys.argv[1])] if len(sys.argv) > 1 else [
        Path(os.environ[n]) / tengah / "Inno Setup 6" / "ISCC.exe"
        for n, tengah in (("ProgramFiles(x86)", ""), ("ProgramFiles", ""),
                          ("LOCALAPPDATA", "Programs")) if n in os.environ]
    for p in calon:
        if p.is_file():
            return p
    raise SystemExit("ISCC.exe tidak ditemukan. Pasang Inno Setup 6 dari "
                     "https://jrsoftware.org/isinfo.php, atau sebutkan letaknya.")


def ringankan(folder):
    """Membuang pustaka yang tidak perlu. Mengembalikan jumlah byte yang dihemat."""
    qt, hemat = folder / "_internal" / "PyQt5" / "Qt5", 0
    for nama in TIDAK_PERLU:
        p = qt / nama
        if p.is_dir():
            hemat += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
            shutil.rmtree(p)
        elif p.is_file():
            hemat += p.stat().st_size
            p.unlink()
    return hemat


def _latar(p, lebar, tinggi, langkah):
    """Layar osiloskop yang sama dengan di beranda."""
    dasar = QLinearGradient(0, 0, lebar, tinggi)
    for letak, warna in ((0, "#0c2f3a"), (0.5, "#12505e"), (1, "#0b2a35")):
        dasar.setColorAt(letak, QColor(warna))
    p.fillRect(QRectF(0, 0, lebar, tinggi), dasar)
    cahaya = QRadialGradient(QPointF(lebar * 0.6, tinggi * 0.35), lebar)
    cahaya.setColorAt(0, QColor(70, 190, 205, 80))
    cahaya.setColorAt(1, QColor(70, 190, 205, 0))
    p.fillRect(QRectF(0, 0, lebar, tinggi), cahaya)
    p.setPen(QPen(QColor(190, 235, 240, 34), 1))
    for i in range(1, int(max(lebar, tinggi) / langkah) + 1):
        p.drawLine(QPointF(i * langkah, 0), QPointF(i * langkah, tinggi))
        p.drawLine(QPointF(0, i * langkah), QPointF(lebar, i * langkah))


def _gelombang(p, lebar, y, tinggi, putaran):
    jalur = QPainterPath(QPointF(0, y))
    for i in range(1, 121):
        x = i / 120
        jalur.quadTo(jalur.currentPosition(), QPointF(
            x * lebar, y - tinggi * math.sin(2 * math.pi * x * putaran)))
    for tebal, warna in ((7, QColor(255, 212, 92, 50)), (2.2, QColor("#ffd45c"))):
        p.strokePath(jalur, QPen(warna, tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))


def _kanvas(lebar, tinggi, kali):
    citra = QImage(lebar * kali, tinggi * kali, QImage.Format_RGB32)
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(kali, kali)
    return citra, p


def tulis_gambar(folder):
    """Ikon, gambar tinggi di halaman pertama, dan gambar kecil di pojok halaman lain."""
    osiloskop = Pemuat(folder_kode()["osiloskop"], "osiloskop")
    osiloskop.ambil("buat_exe").tulis_ikon(folder / "ikon.ico")
    alat = potret.ambil("multimeter", Pemuat(folder_kode()["multimeter"], "potret_mm").ambil)
    ikon = osiloskop.ambil("gambar").ikon(256)
    for kali in (1, 2):
        citra, p = _kanvas(164, 314, kali)
        _latar(p, 164, 314, 27)
        _gelombang(p, 164, 74, 30, 1.6)
        lebar = 132
        p.drawImage(QRectF(20, 150, lebar, lebar * alat.height() / alat.width()), alat)
        p.end()
        citra.save(str(folder / f"besar-{kali}.bmp"))
        citra, p = _kanvas(55, 55, kali)
        citra.fill(QColor("#0f4552"))
        p.drawPixmap(QRectF(5, 5, 45, 45), ikon, QRectF(ikon.rect()))
        p.end()
        citra.save(str(folder / f"kecil-{kali}.bmp"))


def main():
    iscc, hasil = cari_iscc(), NASKAH.parent.parent.parent
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as sementara:
        sementara = Path(sementara)
        gambar = sementara / "gambar"
        gambar.mkdir()
        tulis_gambar(gambar)
        buat_exe.bangun(sementara / "program", satu_berkas=False)
        sumber = sementara / "program" / buat_exe.NAMA
        print(f"Dibuang {ringankan(sumber) / 1e6:.0f} MB pustaka yang tidak dipakai.")
        subprocess.run([str(iscc), "/Qp", f"/DVersi={versi.VERSI}", f"/DSumber={sumber}",
                        f"/DGambar={gambar}", f"/DHasil={hasil}", str(NASKAH)], check=True)
    berkas = hasil / f"Pasang-BelajarAlatUkur-{versi.VERSI}.exe"
    print(f"Selesai: {berkas} ({berkas.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    main()
