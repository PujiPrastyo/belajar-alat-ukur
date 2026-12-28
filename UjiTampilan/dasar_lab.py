import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, tempfile, traceback, pathlib, math, random, time
B = str(AKAR); sys.path[:0] = [B + "\\" + n for n in ("Lab", "Pembangkit", "CatuDaya", "LcrMeter", "LogicAnalyzer", "Osiloskop")]; sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt, QPoint, QPointF, QRectF, QEvent
from PyQt5.QtGui import QMouseEvent, QWheelEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
import gambar, gambar_papan as gb, gambar_psu as gp, gambar_sfg as gs, gambar_lab as gl, satuan, suara
suara.winsound = None
import lab_halaman as lh, lab_tampilan, proyek, kurva, laporan
errs = []; sys.excepthook = lambda *a: (errs.append(a), traceback.print_exception(*a))
app = QApplication([]); BERKAS = pathlib.Path(tempfile.mkdtemp()) / "lab.json"
w = lab_tampilan.Aplikasi(BERKAS); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1274, 690); w.show()
L, H = w.alat, w.halaman; S, F, U = L.scope, L.meja_sfg, L.meja_psu
hasil = [0, 0]
def T(x): return x.text().replace("\u00a0", " ")
def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, str(info)[:230])
def P(a, x, y): return QPointF(x * a._skala + a._geser.x(), y * a._skala + a._geser.y())
def ev(a, t, pos, tb, tk): app.sendEvent(a, QMouseEvent(t, pos, tb, tk, Qt.NoModifier))
def tekan(a, x, y): ev(a, QEvent.MouseButtonPress, P(a, x, y), Qt.LeftButton, Qt.LeftButton)
def lepas(a, x, y): ev(a, QEvent.MouseButtonRelease, P(a, x, y), Qt.LeftButton, Qt.NoButton)
def geser(a, x, y): ev(a, QEvent.MouseMove, P(a, x, y), Qt.NoButton, Qt.LeftButton)
def klik(a, x, y): tekan(a, x, y); lepas(a, x, y)
def roda(a, x, y, d): app.sendEvent(a, QWheelEvent(P(a, x, y), QPointF(a.mapToGlobal(P(a, x, y).toPoint())), QPoint(), QPoint(0, 120 * d), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
def tunggu(ms=100): QTest.qWait(ms)
def sampai(syarat, detik=8):
    """Menunggu sampai syaratnya terpenuhi, supaya hasilnya tidak bergantung pada sibuknya komputer."""
    batas = time.monotonic() + detik
    while not syarat() and time.monotonic() < batas: QTest.qWait(20)
    return syarat()
def foto(n): w.grab().save(f"{pathlib.Path(__file__).parent}/{n}.png")
def tarik(a, dari, ke):
    tekan(a, *dari)
    for k in range(1, 9): geser(a, dari[0] + (ke[0] - dari[0]) * k / 8, dari[1] + (ke[1] - dari[1]) * k / 8)
    lepas(a, *ke)
def psu(urutan):
    w.tombol_lihat["psu"].click()
    for n in urutan.split(): klik(U, *gp.TOMBOL[n][:2])
    L.tuntaskan()
def sfg(urutan):
    w.tombol_lihat["sfg"].click()
    for n in urutan.split(): klik(F, *(gs.WAVE if n == "WAVE" else gs.TOMBOL[n][:2]))
    L.tuntaskan()
def ampl(vpp):
    s = L.sfg; F.atur_kenop("ampl", (vpp / (2 if s.redam else 20) - 0.02) / 0.98); L.tuntaskan()
def meter(warna, tujuan):
    w.tombol_lihat["papan"].click(); x, y, a = S._pose_meter[warna]; r = math.radians(a); gx, gy = x + 60 * math.sin(r), y - 60 * math.cos(r)
    tx, ty = gb.letak(tujuan) if isinstance(tujuan, str) else tujuan; tarik(S, (gx, gy), (gx + tx - x, gy + ty - y))
def probe(i, tujuan):
    w.tombol_lihat["papan"].click(); x, y, a = S._pose[i]; r = math.radians(a); gx, gy = x + 60 * math.sin(r), y - 60 * math.cos(r)
    tx, ty = gambar.keluar(L.r)[L.r.titik.index(tujuan)]; tarik(S, (gx, gy), (gx + tx - x, gy + ty - y))
def scope(nama): w.tombol_lihat["papan"].click(); S.tekan(nama)
from PyQt5.QtWidgets import QMessageBox as _QM; import random as _r; _QM.question = staticmethod(lambda *a, **k: _r.choice((_QM.Yes, _QM.No)))
from PyQt5.QtWidgets import QDialog as _QD, QPushButton as _PB, QCheckBox as _CB; from PyQt5.QtGui import QDesktopServices as _DS
_DS.openUrl = staticmethod(lambda *a: True)
def _acak_dialog(self):
    for _ in range(3):
        q = [z for z in self.findChildren(_PB) + self.findChildren(_CB) if z.isEnabled()]
        if q: _r.choice(q).click()
    return 0
_QD.exec_ = _acak_dialog
