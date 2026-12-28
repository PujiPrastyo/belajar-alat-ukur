"""Simulator belajar multimeter analog YX360TRF.

Jalankan: python main.py
Butuh PyQt5 (pip install PyQt5).
"""

import sys
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QApplication

# Halaman lembar kerjanya dipinjam dari osiloskop.
sys.path.append(str(Path(__file__).resolve().parent.parent / "Osiloskop"))

import bahasa  # noqa: E402
from gambar import ikon  # noqa: E402
from tampilan import Aplikasi  # noqa: E402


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
