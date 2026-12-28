import os, pathlib
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
import sys, os, tempfile, json
from pathlib import Path
R = AKAR; M = sys.argv[1]; sys.path.insert(0, str(R / M)); sys.path.append(str(R / "Osiloskop")); sys.dont_write_bytecode = True; os.chdir(tempfile.mkdtemp())
from PyQt5.QtWidgets import QApplication, QMessageBox, QInputDialog; from PyQt5.QtCore import Qt, QTimer, QEventLoop
app = QApplication([]); errs = []; sys.excepthook = lambda *e: errs.append(e) or sys.__excepthook__(*e)
import bahasa; bahasa.pasang(app)
def tunggu(ms): l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec_()
import tampilan, pelajaran, pengaturan, peralihan, tema
S = "./"
w = tampilan.Aplikasi(Path("k.json")); w.suara.winsound = None; w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1274, 690); w.show(); k = w.kemajuan
for p in pelajaran.DAFTAR[:3]: k.catat_lulus(p.kunci) if M == "Multimeter" else k.catat("pelajaran", p.kunci)
w.pilih("kemajuan"); tunggu(250); lebar = w.tombol_setelan.isVisible(); d = pengaturan.Pengaturan(w); d.setAttribute(Qt.WA_DontShowOnScreen); d.show()
d.kotak["gelap"].click(); d.kotak["suara"].click(); d.kotak["peralihan"].click(); ("arus" in d.kotak) and d.kotak["arus"].click(); tunggu(80); d.grab().save(S + f"o_{M}.png"); w.grab().save(S + f"oo_{M}.png")
print(M, "tombol", lebar, "gelap", tema.aktif, "suara", w.suara.aktif, "peralihan", peralihan.aktif, json.loads(Path("k.json").read_text("utf-8"))["setelan"])
teks = []
def jawab(n):
    def f(): q = app.activeModalWidget(); teks.append([b.text() for b in q.buttons()]); q.button(n).click()
    return f
QTimer.singleShot(200, jawab(QMessageBox.No)); d.tombol_ulang.click(); a = len(k.data["pelajaran"]); QTimer.singleShot(200, jawab(QMessageBox.Yes)); d.tombol_ulang.click(); print("dialog", teks, "pelajaran", a, "->", len(k.data["pelajaran"]), "|", d.pesan.text(), d.tombol_ulang.isEnabled(), w.halaman["kemajuan"].ringkasan.text().split("\n")[0])
i = QInputDialog(); i.show(); from PyQt5.QtWidgets import QPushButton, QLineEdit; print("isian", [b.text() for b in i.findChildren(QPushButton)]); m = i.findChild(QLineEdit).createStandardContextMenu(); print([a.text().split("\t")[0] for a in m.actions() if a.text()])
for x in list(w.halaman): w.pilih(x); tunggu(20)
print("galat", len(errs))
