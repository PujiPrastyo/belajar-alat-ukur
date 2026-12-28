"""Mencari label dan tombol yang tulisannya terpotong di setiap halaman, pelajaran, dan lembar.

    python ui_potong.py id            atau en, dan boleh ditambah ukuran tulisannya: besar, terbesar
    python ui_potong.py id kecil      jendela sebesar layar 1366 x 768 dengan skala Windows 125%
"""
import os
import pathlib
import sys
import tempfile
import traceback

AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
os.environ.pop("QT_QPA_PLATFORM", None)          # tanpa huruf aslinya, lebarnya tidak bisa diukur
sys.path.insert(0, str(AKAR / "AlatUkur"))
sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import (QApplication, QLabel, QPushButton, QStyle,  # noqa: E402
                             QStyleOptionButton)

import terjemah  # noqa: E402
from pemuat import Pemuat  # noqa: E402

app, galat, diperiksa, terpotong = QApplication([]), [], 0, {}


def catat(*g):
    galat.append(repr(g[1]))
    traceback.print_exception(*g)


sys.excepthook = catat


def cari(w):
    """{(jenis, tulisan, yang dibutuhkan, yang tersedia)} yang terpotong sekarang."""
    ada = set()
    for x in w.findChildren(QLabel):
        if x.isVisible() and x.text() and x.wordWrap():
            butuh = x.heightForWidth(x.width())
            if x.height() < butuh - 1:
                ada.add(("label", x.text()[:60], butuh, x.height()))
    for x in w.findChildren(QPushButton):
        if x.isVisible() and x.text():
            o = QStyleOptionButton()
            x.initStyleOption(o)
            r, m = x.style().subElementRect(QStyle.SE_PushButtonContents, o, x), x.fontMetrics()
            lebar = max(m.horizontalAdvance(b) for b in x.text().split("\n"))
            if lebar > r.width() or m.height() > r.height() + 3:
                ada.add(("tombol", x.text()[:60], (lebar, m.height()), (r.width(), r.height())))
    return ada


def periksa(w, tempat):
    """Tata letak halaman yang panjang baru tenang setelah beberapa saat, jadi dicoba lagi."""
    global diperiksa
    diperiksa += 1
    for _ in range(12):
        QTest.qWait(30)
        ada = cari(w)
        if not ada:
            return
    for x in ada:
        terpotong.setdefault(x, []).append(tempat)


bahasa = sys.argv[1] if len(sys.argv) > 1 else "id"
terjemah.atur(bahasa)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    d = pathlib.Path(d)
    m = Pemuat(AKAR / "AlatUkur", "utama", ("pemuat", "terjemah")).ambil("jendela")
    for n in m.FOLDER:
        (d / n).mkdir()
    w = m.Jendela(d)
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.resize(1324, 688)
    w.show()
    w.atur_saklar("peralihan", False)
    w.atur_saklar("terbuka", True)
    if "kecil" in sys.argv[2:]:
        w.resize(1073, 534)
    elif len(sys.argv) > 2:
        w.atur_ukuran(sys.argv[2])
    for a in w.alat.values():
        a.pemuat.ambil("suara").winsound = None
    for k in ("beranda", "setelan"):
        w.tombol[k].click()
        periksa(w, k)
    w.pilih("beranda")
    for k in w.beranda.ubin:                     # setiap alat bergantian di panggung
        w.beranda.pilih(k)
        periksa(w, f"beranda {k}")
    for k, a in w.alat.items():
        w.pilih(k)
        j = a.jendela
        for h in j.halaman:
            j.pilih(h)
            periksa(j, f"{k} {h}")
            s = j.sekarang
            if h in ("pelajaran", "belajar"):
                isi = a.pelajaran
            else:
                isi = getattr(s, "DAFTAR", ()) if h == "lembar" else ()
            for x in isi:
                s.buka(x)
                periksa(j, f"{k} {h} {x.kunci}")
for x, tempat in sorted(terpotong.items(), key=str):
    print("GAGAL", *x, f"di {len(tempat)} halaman, misalnya {tempat[0]}")
print("terpotong", bahasa, [diperiksa, len(terpotong)], len(galat))
