"""Membuka semua halaman dalam bahasa Inggris, lalu mencari yang masih berbahasa Indonesia atau terpotong.

Tambahkan nama alat untuk sebagian saja: python ui_inggris.py lcr osiloskop
"""
import json, os, pathlib, re, sys, tempfile, traceback
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
os.environ.pop("QT_QPA_PLATFORM", None)            # tanpa huruf aslinya, lebarnya tidak bisa diukur
sys.path.insert(0, str(AKAR / "AlatUkur")); sys.dont_write_bytecode = True
from PyQt5 import QtGui, QtWidgets
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
import terjemah
from pemuat import Pemuat

digambar, hasil, tampak = set(), [0, 0], {}
class Pelukis(QtGui.QPainter):
    def drawText(self, *a):
        digambar.update(x for x in a if isinstance(x, str)); return super().drawText(*a)
class Jalur(QtGui.QPainterPath):
    def addText(self, *a):
        digambar.update(x for x in a if isinstance(x, str)); return super().addText(*a)
QtGui.QPainter, QtGui.QPainterPath = Pelukis, Jalur
app = QtWidgets.QApplication([])
galat = []
def catat(*g): galat.append(repr(g[1])); traceback.print_exception(*g)
sys.excepthook = catat

def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, str(info)[:300])

def kata(t): return set(re.findall(r"[a-z]{3,}", re.sub(r"<[^>]+>", " ", t).lower()))
# Kata yang hanya ada di teks Indonesia, bukan di terjemahannya.
isi = {}
for p in (AKAR / "AlatUkur" / "terjemahan" / "en").glob("*.json"): isi |= json.loads(p.read_text("utf-8"))
KHAS = set().union(*map(kata, isi)) - set().union(*map(kata, filter(None, isi.values()))) - {"indonesia", "mcb"}

def teks(w):
    for x in w.findChildren(QtWidgets.QWidget):
        for f in ("text", "placeholderText", "toolTip", "windowTitle", "title"):
            try: yield getattr(x, f)()
            except (AttributeError, TypeError): pass
        if isinstance(x, QtWidgets.QComboBox): yield from (x.itemText(i) for i in range(x.count()))
        if isinstance(x, QtWidgets.QTableWidget):
            yield from (x.item(i, j).text() for i in range(x.rowCount()) for j in range(x.columnCount()) if x.item(i, j))

def periksa(nama, w):
    QTest.qWait(60); w.grab()
    for t in [*teks(w), *digambar]:
        if t and kata(t) & KHAS: tampak.setdefault(t, (nama, sorted(kata(t) & KHAS)[:4]))
    digambar.clear()
    for s in w.findChildren(QtWidgets.QScrollArea):
        if s.isVisible() and s.widget() and s.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff:
            perlu, ada = s.widget().minimumSizeHint().width(), s.viewport().width()
            cek(f"lebar {nama}", perlu <= ada, f"perlu {perlu}, ada {ada}")

terjemah.atur("en")
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    m = Pemuat(AKAR / "AlatUkur", "utama", ("pemuat", "terjemah")).ambil("jendela")
    for n in m.FOLDER: (pathlib.Path(d) / n).mkdir()
    w = m.Jendela(pathlib.Path(d)); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1324, 690); w.show(); w.atur_saklar("peralihan", False)
    for a in w.alat.values(): a.pemuat.ambil("suara").winsound = None
    pilihan = sys.argv[1:] or ["beranda", *w.alat]
    cek("bahasa", w.bahasa == "en" and w.setelan.tombol_bahasa["en"].isChecked())
    if "beranda" in pilihan:
        for h in ("beranda", "setelan"): w.pilih(h); periksa(h, w)
    for k in pilihan:
        if k == "beranda": continue
        w.pilih(k); j = w.alat[k].jendela
        for h in j.halaman: j.pilih(h); periksa(f"{k} {h}", j)
        h = j.halaman.get("pelajaran") or j.halaman.get("belajar")
        if h is not None:
            j.pilih("pelajaran" if "pelajaran" in j.halaman else "belajar")
            for p in w.alat[k].pelajaran: h.buka(p); periksa(f"{k} {p.kunci}", j)
for t, (n, x) in tampak.items(): cek(f"bahasa di {n}", False, f"{t!r} {x}")
cek("tanpa galat", not galat, galat[:3])
print("inggris", hasil, len(galat))
