exec(open("dasar_tema.py", encoding="utf-8").read().split('w.tombol["osiloskop"].click()')[0])
from PyQt5.QtWidgets import QLabel, QPushButton, QLineEdit, QComboBox, QRadioButton, QCheckBox
def lum(c): f = lambda x: x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4; return .2126 * f(c.redF()) + .7152 * f(c.greenF()) + .0722 * f(c.blueF())
def kontras(a, b): a, b = sorted((lum(a), lum(b))); return (b + .05) / (a + .05)
def ukur(j, q, img):
    """Kontras terbaik di bagian widget yang terlihat, atau None jika terlalu kecil untuk dinilai."""
    from PyQt5.QtGui import QColor
    g, r = q.visibleRegion().boundingRect(), img.devicePixelRatio()
    if g.height() < 8 or g.width() < 8: return None
    a = q.mapTo(j, g.topLeft()); x0, y0 = a.x(), a.y(); warna = {}
    for y in range(y0 + 2, y0 + g.height() - 2):
        for x in range(x0 + 3, x0 + min(g.width(), 150) - 3, 2): c = img.pixel(int(x * r), int(y * r)); warna[c] = warna.get(c, 0) + 1
    if not warna: return None
    latar = QColor(max(warna, key=warna.get)); return max(kontras(QColor(c), latar) for c in warna)
def periksa(nama):
    buruk = []; n = 0
    for k in [*w.alat, "beranda", "setelan"]:
        w.pilih(k); j = w.alat[k].jendela if k in w.alat else getattr(w, k)
        for h in j.halaman if k in w.alat else range(5):
            j.pilih(h) if k in w.alat else w.setelan.hasil.tabel.selectRow(h); QTest.qWait(12); img = j.grab().toImage()
            for q in [z for t in (QLabel, QPushButton, QLineEdit, QComboBox, QCheckBox) for z in j.findChildren(t)]:
                isi = q.currentText() if isinstance(q, QComboBox) else q.text()
                if not isi or not q.isVisible() or not q.isEnabled() or q.visibleRegion().isEmpty(): continue
                nilai = ukur(j, q, img)
                if nilai is None: continue
                n += 1
                if nilai < 4.3:                      # diukur sekali lagi: mungkin letaknya baru berubah
                    QTest.qWait(80); nilai = ukur(j, q, j.grab().toImage())
                    if nilai is not None and nilai < 4.3: buruk.append((k, h, type(q).__name__, isi[:28], round(nilai, 1), str(q.geometry())[21:], str(q.visibleRegion().boundingRect())[21:]))
    print(nama, "diperiksa", n, "kurang kontras", len(buruk), sorted(set(buruk))[:9])
w.atur_tema(True); L_ = w.alat["lab"].buka(); H_ = L_.halaman["lembar"]; M_ = w.alat["lab"].pemuat.ambil("lembar"); H_.buka(M_.DAFTAR[0]); [H_.kolom[k].setText(t) for k, t in (("vs", "9"), ("v1", "6,2"), ("v2", "2,8"))]; H_.bandingkan(); periksa("gelap sejak awal"); w.atur_tema(False); periksa("terang setelah gelap"); w.atur_tema(True); periksa("gelap lagi"); print("galat", len(errs))
