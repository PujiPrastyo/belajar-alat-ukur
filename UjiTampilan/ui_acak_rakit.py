exec(open("dasar.py", encoding="utf-8").read())
from PyQt5.QtGui import QWheelEvent; from PyQt5.QtCore import QPoint
import gambar_papan as gb, rangkaian, faulthandler
from PyQt5.QtWidgets import QPushButton, QInputDialog
QInputDialog.getText = staticmethod(lambda *a, **k: (acak.choice("abc"), True))
H = w.halaman; al = w.alat; h = H["rakit"]; w.pilih("rakit"); acak = random.Random(int(sys.argv[1])); t0 = time.time(); n = 0; lama = []
def pas(h): v = h.parentWidget(); return h.width() <= v.width() and h.minimumSizeHint().width() <= v.width()
cek("lebar", pas(h), (h.minimumSizeHint().width(), h.parentWidget().width())); h._buka(("contoh", "pwm")); tunggu(200); foto("rk")
def kl(x, y):
    p = QPointF(x * al._skala + al._geser.x(), y * al._skala + al._geser.y())
    for t, b in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)): app.sendEvent(al, QMouseEvent(t, p, Qt.LeftButton, b, Qt.NoModifier))

def tekan_tombol(q):
    """Tombol bermenu: pilih salah satu isinya, karena menunya sendiri menunggu orang."""
    if q.menu() is None: q.click(); return q.text()
    q.menu().aboutToShow.emit(); a = [a for a in q.menu().actions() if a.isEnabled() and a.isVisible() and not a.isSeparator()]; a = acak.choice(a); a.trigger(); return "menu " + a.text()
def olah(k):
    """Menyeret atau memutar komponen, memperbesar, dan menggeser meja."""
    x = acak.random(); ke = lambda: QPointF(acak.uniform(0, k.width()), acak.uniform(0, k.height()))
    def ev(t, p, tb, tbs): app.sendEvent(k, QMouseEvent(t, p, tb, tbs, Qt.NoModifier))
    if x < 0.3:
        p = ke(); app.sendEvent(k, QWheelEvent(p, p, QPoint(), QPoint(0, 120 * acak.choice((-3, -1, 2, 4))), Qt.NoButton, Qt.ControlModifier, Qt.NoScrollPhase, False)); return "perbesar"
    tb = Qt.RightButton if x < 0.6 else Qt.LeftButton; p = ke()
    papan = getattr(getattr(k, "sumber", None), "papan", None)
    if papan is not None and papan.bagian and x > 0.45:
        q = gb.tengah(papan, acak.randrange(len(papan.bagian))); p = QPointF(q[0] * k._skala + k._geser.x(), q[1] * k._skala + k._geser.y())
    ev(QEvent.MouseButtonPress, p, tb, tb)
    if x > 0.5: [ev(QEvent.MouseMove, ke(), Qt.NoButton, tb) for _ in range(4)]
    ev(QEvent.MouseButtonRelease, ke() if x > 0.5 else p, tb, Qt.NoButton); return "seret" if x > 0.6 else "kanan"
while time.time() - t0 < 42 and not errs:
    faulthandler.dump_traceback_later(12, exit=True, file=open("macet3.txt", "w")); n += 1; x = acak.random(); t = time.time(); apa = ""
    if x < 0.05 and h.mulai.count(): h.mulai.setCurrentIndex(acak.randrange(h.mulai.count())); h._buka(h.mulai.currentData()); apa = "buka"
    elif x < 0.55:
        j = acak.choice("RCDLZQWPMVIUT"); h.jenis.setCurrentIndex(h.jenis.findData(j)); h._ganti_jenis(); apa = "pasang " + j
        for k in acak.sample([*gb.LUBANG, "GEN", "+1", "+2", "-1", "-2", "N1", "S1"], rangkaian.JENIS[j][3]): kl(*gb.letak(k))
    elif x < 0.60: apa = olah(al)
    elif x < 0.63: kl(acak.uniform(100, 900), acak.uniform(470, 680)); apa = "klik"
    elif x < 0.70 and h.geser.isVisible(): h.geser.setValue(acak.randrange(101)); tunggu(200); apa = "geser"
    elif x < 0.78 and h.pengatur.isVisible(): k = acak.choice(list(h.kolom)); h.kolom[k].setText(acak.choice(("1k", "50", "5", "0", "12", "20", "x"))); h._atur_sumber(); apa = "sumber " + k
    elif x < 0.90:
        q = [q for q in h.findChildren(QPushButton) if q.isVisible() and q.isEnabled()]; q = acak.choice(q); apa = tekan_tombol(q)
    else: al.pasang(acak.choice((0, 1)), acak.randrange(len(h.r.titik)), langsung=True); al.tekan("Autoset"); apa = "probe"
    if n % 5 == 0: tunggu(45); w.grab()
    lama.append((round(time.time() - t, 1), apa))
faulthandler.cancel_dump_traceback_later(); lama.sort(reverse=True); print(n, lama[:4], hasil, len(errs))
