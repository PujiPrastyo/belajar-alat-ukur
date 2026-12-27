"""Simulator belajar osiloskop digital GDS-1022.

Jalankan: python main.py
Butuh PyQt5 (pip install PyQt5).
"""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

import bahasa
from gambar import ikon
from tampilan import Aplikasi


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    bahasa.pasang(app)
    app.setWindowIcon(QIcon(ikon(64)))
    jendela = Aplikasi()
    layar = app.primaryScreen().availableGeometry()
    jendela.resize(min(1274, layar.width() - 20), min(690, layar.height() - 40))
    jendela.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
