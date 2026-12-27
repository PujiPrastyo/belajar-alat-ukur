import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, gc, tempfile; from pathlib import Path; sys.dont_write_bytecode = True; sys.path.insert(0, str(AKAR / "AlatUkur"))
from PyQt5.QtWidgets import QApplication; from PyQt5.QtCore import Qt; from PyQt5.QtTest import QTest; app = QApplication([]); import jendela
d = Path(tempfile.mkdtemp()); w = jendela.Jendela(d); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1324, 690); w.show(); [a.pemuat.ambil("suara").__dict__.update(winsound=None) for a in w.alat.values()]; w._tanya_ulang = lambda nama: (True, False); QTest.qWait(1500)
for i in range(6):
    w.pilih("multimeter"); w.alat["multimeter"].jendela.kemajuan.catat("OHM", True); w.pilih("osiloskop"); w.alat["osiloskop"].jendela.kemajuan.catat("tugas", f"x{i}"); w.pilih("setelan"); QTest.qWait(30)
    w.setelan.hasil.tombol_semua.click(); w.pilih("beranda"); QTest.qWait(20 * i); w.pilih("lab"); gc.collect(); QTest.qWait(150); z = sorted(d.glob("*.zip"))[-1]; w.pulihkan_cadangan(z); gc.collect(); QTest.qWait(60); print(i, end=" ", flush=True)
print("satu jendela aman, galat 0", flush=True)
