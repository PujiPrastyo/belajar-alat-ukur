import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, tempfile, pathlib, shutil, traceback; B = AKAR; sys.path.insert(0, str(B / "AlatUkur")); sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt; from PyQt5.QtTest import QTest; from PyQt5.QtWidgets import QApplication
errs = []; sys.excepthook = lambda *a: (errs.append(a), traceback.print_exception(*a))
app = QApplication([]); d = pathlib.Path(tempfile.mkdtemp()); [(d / n).mkdir() for n in ("Multimeter", "Osiloskop", "Lab", "CatuDaya", "Pembangkit")]; (d / "Osiloskop/osiloskop.json").write_text('{"pelajaran": ["panel", "uji"]}')
from jendela import Jendela; w = Jendela(d); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1324, 690); w.show(); w.atur_saklar("peralihan", False); [a.pemuat.ambil("suara") for a in w.alat.values()]
for a in w.alat.values(): a.pemuat.ambil("suara").winsound = None
w.tombol["osiloskop"].click(); w.tombol_tema.click(); QTest.qWait(80); w.pilih("beranda"); QTest.qWait(50); w.grab().save("t_beranda.png")
for k, h in (("multimeter", "belajar"), ("osiloskop", "pelajaran"), ("osiloskop", "praktik"), ("catudaya", "ujian"), ("lab", "lab"), ("lab", "kurva"), ("pembangkit", "setel")):
    w.pilih(k); w.alat[k].jendela.pilih(h); QTest.qWait(150)
    if h == "kurva":
        lab = w.alat["lab"].jendela; kv = lab.alat.pemuat if False else lab.alat.kurva; T = w.alat["lab"].pemuat.ambil("kurva").Titik; kv.titik = []; [kv.tambah(T(f, 5, 5 / (1 + (f / 1e3) ** 2) ** .5)) for f in (100, 200, 500, 1000, 2000, 5000, 10000)]; lab.sekarang._tulis(); lab.sekarang._teori(); QTest.qWait(60)
    w.grab().save(f"t_{k}_{h}.png")
j = w.alat["lab"].jendela; assert w.gelap and (d / "tampilan.json").exists(); j.tombol_tema.click(); print("terang lagi dari panel:", not w.gelap, w.alat["multimeter"].jendela.tombol_tema.text()); w.pilih("beranda"); w.grab().save("t_terang.png"); w2 = Jendela(d); print("tersimpan:", w2.gelap, "galat", len(errs))
