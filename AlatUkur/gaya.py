"""Gaya bersama beranda dan halaman setelan. Warnanya disesuaikan tema oleh tema.gaya."""

from PyQt5.QtWidgets import QLabel

GAYA = """
#kartu { background: white; border: 1px solid #dfe5ea; border-radius: 16px; }
QLabel { font-family: "Segoe UI"; font-size: 14px; color: #1d2529; }
#judul { font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; font-size: 27px; }
#nama { font-size: 18px; font-weight: bold; }
#namaalat { font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; font-size: 19px; }
#namaringkas { font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; font-size: 17px; }
#kartu[ringkas="true"] QPushButton { padding-left: 3px; padding-right: 3px; }
#tebal { font-weight: bold; }
#redup { color: #5a666e; }
#besar { font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; font-size: 32px; }
QCheckBox { font-family: "Segoe UI"; font-size: 14px; color: #1d2529; spacing: 8px; }
QProgressBar { background: #e6ebee; border: none; border-radius: 4px; height: 8px; }
QProgressBar::chunk { background: #2f9e55; border-radius: 4px; }
QPushButton { font-family: "Segoe UI"; font-size: 14px; font-weight: bold; color: white;
              background: #0b5cad; border: 1px solid #0b5cad; border-radius: 8px; padding: 7px; }
QPushButton:hover { background: #0d6dcc; }
#kecil { font-weight: normal; color: #1d2529; background: white; border: 1px solid #b9c4cc; }
#kecil:hover { background: #f1f5f8; }
#kecil:disabled { color: #8a959d; }
#pilihan { font-weight: normal; color: #1d2529; background: #e9eef2; border-color: #e9eef2; }
#pilihan:hover { background: #dce4ea; }
#pilihan:checked { font-weight: bold; color: white; background: #0b5cad; border-color: #0b5cad; }
#tabel { font-family: "Segoe UI"; font-size: 14px; color: #1d2529; background: white;
         border: none; outline: none; }
#tabel QHeaderView { border: none; background: white; }
#tabel::item { padding: 0 8px; border-bottom: 1px solid #e9eef2; }
#tabel::item:selected { color: #1d2529; background: #dbe8f5; }
#tabel QHeaderView::section { font-family: "Segoe UI"; font-size: 13px; color: #5a666e;
                              background: white; border: none; border-bottom: 1px solid #b9c4cc;
                              padding: 5px 8px; }
"""


def lembar(ubah, gelap):
    """Lembar gaya lengkap. ubah: tema.gaya, yang mengganti warnanya untuk tema gelap."""
    atas, bawah = ("#1b242a", "#11171b") if gelap else ("#f6fafb", "#e3edf1")
    return ubah(GAYA) + (f"\n#halaman {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                         f"stop:0 {atas}, stop:1 {bawah}); }}")


def label(teks="", nama=""):
    w = QLabel(teks, objectName=nama)
    w.setWordWrap(True)
    return w
