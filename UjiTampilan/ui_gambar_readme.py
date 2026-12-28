"""Pengambil gambar README masih cocok dengan aplikasinya, dan semua gambar di README bisa dibuatnya."""
import os, pathlib, re, subprocess, sys, tempfile
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt5.QtGui import QGuiApplication, QImage
app, hasil = QGuiApplication([]), [0, 0]
def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, str(info)[-600:])
lingkungan = {k: v for k, v in os.environ.items() if k != "QT_QPA_PLATFORM"}
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    h = subprocess.run([sys.executable, str(AKAR / "dokumen" / "ambil_gambar.py"), "--ke", d], env=lingkungan, capture_output=True, text=True, encoding="utf-8", errors="replace")
    cek("berjalan", h.returncode == 0 and "Traceback" not in h.stderr, h.stderr)
    dibuat = {p.stem: QImage(str(p)) for p in pathlib.Path(d).glob("*.webp")}
    dipakai = set(re.findall(r"dokumen/([\w-]+)\.webp", (AKAR / "README.md").read_text(encoding="utf-8")))
    cek("README punya gambar", len(dipakai) >= 8, dipakai); cek("semua gambar README dibuat", dipakai <= set(dibuat), dipakai - set(dibuat))
    for n, g in dibuat.items():
        warna = {g.pixel(x, y) for x in range(5, g.width(), 23) for y in range(5, g.height(), 23)} if not g.isNull() else ()
        cek("isi " + n, g.height() == 690 and g.width() in (930, 1324) and len(warna) > 60, (g.width(), g.height(), len(warna)))
print("gambar", hasil, 0)
