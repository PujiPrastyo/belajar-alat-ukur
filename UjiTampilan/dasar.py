import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, tempfile, traceback, pathlib, math, random, time
sys.path.insert(0, str(AKAR / "Osiloskop")); sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt, QPoint, QPointF, QEvent
from PyQt5.QtGui import QMouseEvent, QWheelEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
import gambar, sinyal, soal, tugas, satuan, pelajaran, tampilan, suara, kemajuan as km
from bantuan import BAGIAN
from osilo import WAKTU_DIV, VOLT_DIV
suara.winsound = None
errs = []; sys.excepthook = lambda *a: (errs.append(a), traceback.print_exception(*a))
app = QApplication([]); BERKAS = pathlib.Path(tempfile.mkdtemp()) / "osiloskop.json"
w = tampilan.Aplikasi(BERKAS); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1274, 690); w.show(); al, o = w.alat, w.alat.o
hasil = [0, 0]
def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, info)
def P(x, y): return QPointF(x * al._skala + al._geser.x(), y * al._skala + al._geser.y())
def ev(t, pos, tb, tk): app.sendEvent(al, QMouseEvent(t, pos, tb, tk, Qt.NoModifier))
def tekan(x, y): ev(QEvent.MouseButtonPress, P(x, y), Qt.LeftButton, Qt.LeftButton)
def lepas(x, y): ev(QEvent.MouseButtonRelease, P(x, y), Qt.LeftButton, Qt.NoButton)
def geser(x, y): ev(QEvent.MouseMove, P(x, y), Qt.NoButton, Qt.LeftButton)
def klik(x, y): tekan(x, y); lepas(x, y)
def tombol(n): klik(*(gambar.FUNGSI[n] if isinstance(n, int) else gambar.TOMBOL[n][:2]))
def roda(x, y, d): app.sendEvent(al, QWheelEvent(P(x, y), QPointF(al.mapToGlobal(P(x, y).toPoint())), QPoint(), QPoint(0, 120 * d), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
def kenop(n, d=1): roda(*gambar.KENOP[n][:2], d)
def seret_probe(i, x, y, n=14):
    px, py, s = al._pose[i]; a = math.radians(s); gx, gy = px + 60 * math.sin(a), py - 60 * math.cos(a); tekan(gx, gy)
    for k in range(1, n + 1): geser(gx + (x - px) * k / n, gy + (y - py) * k / n)
    lepas(gx + x - px, gy + y - py)
def tunggu(ms=150): QTest.qWait(ms)
def foto(n): w.grab().save(f"{pathlib.Path(__file__).parent}/{n}.png")
from PyQt5.QtWidgets import QMessageBox as _QM; import random as _r; _QM.question = staticmethod(lambda *a, **k: _r.choice((_QM.Yes, _QM.No)))
from PyQt5.QtWidgets import QDialog as _QD, QPushButton as _PB, QCheckBox as _CB; from PyQt5.QtGui import QDesktopServices as _DS
_DS.openUrl = staticmethod(lambda *a: True)
def _acak_dialog(self):
    for _ in range(3):
        q = [z for z in self.findChildren(_PB) + self.findChildren(_CB) if z.isEnabled()]
        if q: _r.choice(q).click()
    return 0
_QD.exec_ = _acak_dialog
