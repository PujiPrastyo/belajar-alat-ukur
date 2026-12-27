"""Belajar alat ukur: YX360TRF, GDS-1022, SFG-2110, GPP-4323, dan meja lab dalam satu jendela.

Jalankan: python main.py
Butuh PyQt5 (pip install PyQt5).
"""

import ctypes
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

import bahasa
import versi
from jendela import LEBAR_REL, Jendela


def main():
    # Selama tanda ini ada, installer meminta aplikasinya ditutup dulu sebelum memperbaruinya.
    tanda = ctypes.windll.kernel32.CreateMutexW(None, False, versi.BERJALAN) if (
        sys.platform == "win32") else None
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    bahasa.pasang(app)
    jendela = Jendela()
    jendela.pencatat.pasang()
    app.setWindowIcon(QIcon(jendela.alat["osiloskop"].ikon(64)))
    layar = app.primaryScreen().availableGeometry()
    jendela.resize(min(1274 + LEBAR_REL, layar.width() - 20), min(690, layar.height() - 40))
    jendela.show()
    hasil = app.exec_()
    jendela.pencatat.lepas()
    if tanda:
        ctypes.windll.kernel32.CloseHandle(tanda)
    sys.exit(hasil)


if __name__ == "__main__":
    main()
