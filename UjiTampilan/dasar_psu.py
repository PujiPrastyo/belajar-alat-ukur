import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, tempfile, traceback, pathlib, math, random, time
B = str(AKAR); sys.path[:0] = [B + r"\CatuDaya", B + r"\Osiloskop"]; sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt, QPoint, QPointF, QEvent
from PyQt5.QtGui import QMouseEvent, QWheelEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
import gambar, gambar_psu as gp, satuan, psu_soal as q, psu_pelajaran as sp, psu_ujian as su, psu_tampilan, suara, kemajuan as km
from osilo import WAKTU_DIV, VOLT_DIV
suara.winsound = None
errs = []; sys.excepthook = lambda *a: (errs.append(a), traceback.print_exception(*a))
app = QApplication([]); BERKAS = pathlib.Path(tempfile.mkdtemp()) / "catudaya.json"
w = psu_tampilan.Aplikasi(BERKAS); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1274, 690); w.show(); al, g, H = w.alat, w.alat.psu, w.halaman
hasil = [0, 0]
def T(x): return x.text().replace("\u00a0", " ")
def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, str(info)[:230])
def P(x, y): return QPointF(x * al._skala + al._geser.x(), y * al._skala + al._geser.y())
def ev(t, pos, tb, tk): app.sendEvent(al, QMouseEvent(t, pos, tb, tk, Qt.NoModifier))
def tekan(x, y): ev(QEvent.MouseButtonPress, P(x, y), Qt.LeftButton, Qt.LeftButton)
def lepas(x, y): ev(QEvent.MouseButtonRelease, P(x, y), Qt.LeftButton, Qt.NoButton)
def geser(x, y): ev(QEvent.MouseMove, P(x, y), Qt.NoButton, Qt.LeftButton)
def klik(x, y): tekan(x, y); lepas(x, y)
def roda(x, y, d): app.sendEvent(al, QWheelEvent(P(x, y), QPointF(al.mapToGlobal(P(x, y).toPoint())), QPoint(), QPoint(0, 120 * d), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
def tunggu(ms=100): QTest.qWait(ms)
def foto(n): w.grab().save(f"{pathlib.Path(__file__).parent}/{n}.png")
def sampai(syarat, ms=3000):
    while ms > 0 and not syarat(): QTest.qWait(20); ms -= 20
def psu(urutan):
    for n in urutan.split(): klik(*gp.TOMBOL[n][:2])
def putar(d):
    for _ in range(abs(d)): roda(*gp.KENOP[:2], 1 if d > 0 else -1)
def seret(warna, tujuan):
    px, py = al._pose[warna]; x, y = gp.TITIK[tujuan] if isinstance(tujuan, str) else tujuan; tekan(px, py)
    for k in range(1, 11): geser(px + (x - px) * k / 10, py + (y - py) * k / 10 + (40 if 1 < k < 9 else 0))
    geser(x, y); lepas(x, y)
from PyQt5.QtWidgets import QMessageBox as _QM; import random as _r; _QM.question = staticmethod(lambda *a, **k: _r.choice((_QM.Yes, _QM.No)))
from PyQt5.QtWidgets import QDialog as _QD, QPushButton as _PB, QCheckBox as _CB; from PyQt5.QtGui import QDesktopServices as _DS
_DS.openUrl = staticmethod(lambda *a: True)
def _acak_dialog(self):
    for _ in range(3):
        q = [z for z in self.findChildren(_PB) + self.findChildren(_CB) if z.isEnabled()]
        if q: _r.choice(q).click()
    return 0
_QD.exec_ = _acak_dialog
