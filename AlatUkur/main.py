"""Belajar alat ukur: tujuh alat dan meja lab dalam satu jendela.

Jalankan: python main.py
Butuh PyQt5 (pip install PyQt5).
"""

import ctypes
import sys
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

import bahasa
import tempat
import terjemah
import versi
from pemuat import Pemuat


def buka(app, halaman, lama=None):
    """Jendela baru dalam bahasa yang tersimpan di Setelan."""
    terjemah.atur(tempat.bahasa_tersimpan(tempat.folder_data()))
    kode = Path(sys._MEIPASS) / "utama" if getattr(sys, "frozen", False) else Path(__file__).parent
    modul = Pemuat(kode, "utama", ("pemuat", "terjemah")).ambil("jendela")
    jendela = modul.Jendela()
    jendela.pencatat.pasang()
    app.setWindowIcon(QIcon(jendela.alat["osiloskop"].ikon(64)))
    layar = app.primaryScreen().availableGeometry()
    if lama:
        jendela.setGeometry(lama.normalGeometry())
    else:
        jendela.resize(min(1274 + modul.LEBAR_REL, layar.width() - 20),
                       min(690, layar.height() - 40))
    jendela.pilih(halaman)
    if lama and lama.isMaximized():
        jendela.showMaximized()
    else:
        jendela.show()
    return jendela, modul.MUAT_ULANG


def main():
    # Selama tanda ini ada, installer meminta aplikasinya ditutup dulu sebelum memperbaruinya.
    tanda = ctypes.windll.kernel32.CreateMutexW(None, False, versi.BERJALAN) if (
        sys.platform == "win32") else None
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    jendela, muat_ulang = buka(app, "beranda")
    while True:
        # Tulisan bawaan Qt sudah berbahasa Inggris, jadi hanya bahasa Indonesia yang dipasang.
        penerjemah = bahasa.pasang(app) if terjemah.aktif == "id" else None
        hasil = app.exec_()
        jendela.pencatat.lepas()
        if penerjemah:
            app.removeTranslator(penerjemah)
        if hasil != muat_ulang:              # selain itu bahasanya baru diganti
            break
        lama = jendela
        jendela, muat_ulang = buka(app, "setelan", lama)
        lama.hide()
        lama.deleteLater()
    if tanda:
        ctypes.windll.kernel32.CloseHandle(tanda)
    sys.exit(hasil)


if __name__ == "__main__":
    main()
