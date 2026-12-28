"""Pelajaran yang menunjuk ke alatnya, halaman Kenali, pelajaran terbuka, ukuran tulisan, dan tulisan di atas meja."""
import os, pathlib, re, sys, tempfile, traceback
AKAR = pathlib.Path(os.environ.get("BELAJAR") or pathlib.Path(__file__).resolve().parent.parent)
os.environ.pop("QT_QPA_PLATFORM", None)            # tanpa huruf aslinya, lebarnya tidak bisa diukur
sys.path.insert(0, str(AKAR / "AlatUkur")); sys.dont_write_bytecode = True
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QImage, QPainter
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QScrollArea
import terjemah
from pemuat import Pemuat

app, hasil, galat = QApplication([]), [0, 0], []
def catat(*g): galat.append(repr(g[1])); traceback.print_exception(*g)
sys.excepthook = catat
def cek(nama, ok, info=""):
    hasil[not ok] += 1
    if not ok: print("GAGAL", nama, str(info)[:300])
def tunggu(): QTest.qWait(30)

KELOMPOK = ["Belajar", "Latihan", "Rangkaian", "Alat", "Alat asli"]
bahasa = sys.argv[1] if len(sys.argv) > 1 else "id"
terjemah.atur(bahasa)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    m = Pemuat(AKAR / "AlatUkur", "utama", ("pemuat", "terjemah")).ambil("jendela")
    for n in m.FOLDER: (pathlib.Path(d) / n).mkdir()
    w = m.Jendela(pathlib.Path(d)); w.setAttribute(Qt.WA_DontShowOnScreen); w.resize(1324, 690); w.show(); w.atur_saklar("peralihan", False)
    for a in w.alat.values(): a.pemuat.ambil("suara").winsound = None
    for k, a in w.alat.items():
        if k == "lab": continue
        w.pilih(k); j = a.jendela
        if bahasa == "id": cek(f"kelompok {k}", [n for n, _ in j.KELOMPOK] == [x for x in KELOMPOK if x in dict(j.KELOMPOK)] and len(j.KELOMPOK) == 5, [n for n, _ in j.KELOMPOK])
        for g, h in ((1, "ujian"), (1, "kenali"), (4, "misi")): cek(f"{k} {h}", h in [x[0] for x in j.KELOMPOK[g][1]])
        # Tautan di materi: setiap pelajaran alatnya punya, dan setiap tautannya membingkai bagian yang ada.
        h = j.halaman.get("pelajaran") or j.halaman["belajar"]; j.pilih("pelajaran" if "pelajaran" in j.halaman else "belajar")
        punya, bagian = 0, j.halaman["kenali"].BAGIAN
        for p in a.pelajaran:
            h.buka(p); kunci = re.findall(r'<a href="([^"]+)"', h.materi.text()); punya += bool(kunci)
            cek(f"tautan {k} {p.kunci}", set(kunci) <= set(bagian) and h.petunjuk.isHidden() == (not kunci), kunci)
        cek(f"tautan {k}", punya >= len(a.pelajaran) * 0.45, f"{punya} dari {len(a.pelajaran)}")
        h.buka(a.pelajaran[0]); kunci = re.findall(r'<a href="([^"]+)"', h.materi.text())
        if kunci:
            h.materi.linkHovered.emit(kunci[0]); cek(f"arahkan {k}", j.alat.tunjuk == kunci[0]); w.grab()
            h.materi.linkHovered.emit(""); cek(f"lepas {k}", j.alat.tunjuk is None)
            h.materi.linkActivated.emit(kunci[0]); h.materi.linkHovered.emit(""); cek(f"klik {k}", j.alat.tunjuk == kunci[0])
            w.atur_tema(True); cek(f"warna tautan {k}", "#6db4f7" in h.materi.text() and "#0b5cad" not in h.materi.text()); w.atur_tema(False)
        # Kenali: melihat letaknya tidak dihitung, menjawab dihitung.
        j.pilih("kenali"); cek(f"tunjuk hilang {k}", j.alat.tunjuk is None); x = j.sekarang; dihitung = []; x.hasil.connect(lambda *q: dihitung.append(q[0]))
        x.tombol_tunjuk.click(); cek(f"kenali tunjuk {k}", j.alat.tunjuk == x.dicari and not dihitung and x.hitungan.text() == "" and not x.tombol.isHidden() and x.tombol_tunjuk.isHidden())
        x.soal_baru(); x._diklik(x.dicari); x.soal_baru(); x._diklik(next(b for b in bagian if b != x.dicari))
        cek(f"kenali hitung {k}", dihitung == [True, False] and re.findall(r"\d+", x.hitungan.text()) == ["1", "2"], (dihitung, x.hitungan.text()))
    # Semua pelajaran terbuka.
    j = w.alat["osiloskop"].jendela; w.pilih("osiloskop"); j.pilih("pelajaran"); h = j.sekarang
    cek("terkunci", [t.isEnabled() for t in h.tombol].count(True) == 1)
    w.atur_saklar("terbuka", True); cek("terbuka", all(t.isEnabled() for t in h.tombol) and w._nyala("terbuka"))
    cek("terbuka multimeter", w.alat["multimeter"].jendela.halaman["belajar"].boleh(9))
    w.atur_saklar("terbuka", False); cek("terkunci lagi", not h.tombol[-1].isEnabled())
    # Ukuran tulisan: panelnya melebar, dan tidak ada yang terpotong.
    lebar = j.kartu.width(); w.atur_ukuran("terbesar"); tunggu()
    cek("ukuran", j.kartu.width() == round(lebar * 1.3) and "font-size: 18px" in j.styleSheet() and w.setelan.tombol_ukuran["terbesar"].isChecked())
    for k, a in w.alat.items():
        w.pilih(k); j = a.jendela
        for h in j.halaman:
            j.pilih(h); tunggu()
            for s in j.findChildren(QScrollArea):
                if s.isVisible() and s.widget() and s.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff:
                    cek(f"lebar terbesar {k} {h}", s.widget().minimumSizeHint().width() <= s.viewport().width(), (s.widget().minimumSizeHint().width(), s.viewport().width()))
    cek("ukuran tersimpan", '"ukuran": "terbesar"' in (pathlib.Path(d) / "tampilan.json").read_text())
    w.atur_ukuran("biasa")
    # Tulisan di gambar benda terbaca di kedua tema: warnanya dibandingkan dengan yang ada di bawahnya.
    if bahasa == "id":
        q = w.alat["multimeter"].pemuat; tema, benda, gambar = q.ambil("tema"), q.ambil("benda"), q.ambil("gambar")
        def terang(c): return sum(b * (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4) for b, x in zip((0.2126, 0.7152, 0.0722), c.getRgbF()))
        for modul in (q.ambil("gambar_benda"), q.ambil("gambar_rangkaian")):
            asli = modul._teks
            def teks(p, x, y, isi, ukuran, warna, *a, _asli=asli, **b):
                t = p.transform().map(x, y); dasar = kanvas.pixelColor(round(t[0]), round(t[1])); u, v = sorted((terang(QColor(warna)), terang(dasar)), reverse=True)
                cek(f"terbaca {nama} {isi!r} gelap={tema.aktif}", (u + 0.05) / (v + 0.05) > 2.4, (QColor(warna).name(), dasar.name()))
                _asli(p, x, y, isi, ukuran, warna, *a, **b)
            modul._teks = teks
        for tema.aktif in (False, True):
            for kelas in (*benda.RANGKAIAN, benda.Transistor, benda.Dioda, benda.Led, benda.Kabel, benda.Kapasitor):
                nama, b = kelas.__name__, kelas(); kanvas = QImage(960, 720, QImage.Format_RGB32); kanvas.fill(QColor(tema.alas()[0]))
                p = QPainter(kanvas); q.ambil("gambar_benda").benda(p, b, b.nyala() if hasattr(b, "nyala") else None); p.end()
        tema.aktif = False
cek("tanpa galat", not galat, galat[:3])
print("panduan", bahasa, hasil, len(galat))
