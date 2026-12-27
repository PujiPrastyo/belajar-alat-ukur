exec(open("dasar_psu.py", encoding="utf-8").read())
from PyQt5.QtWidgets import QPushButton
import psu_halaman
h = H["praktik"]
def buka(k): w.pilih("praktik"); h.buka(k)
def periksa(mau, jawab=None):
    h._periksa()
    if jawab is not None: cek("tahap baca " + h.tugas.kunci, h.tahap == "tanya", T(h.umpan)); h.jawaban.setText("99"); h._periksa(); cek("jawaban salah", h.umpan.property("status") == "salah"); h.jawaban.setText(jawab); h._periksa()
    st = h.umpan.property("status"); cek(f"{h.tugas.kunci} -> {mau}", st == (mau or "hampir") and h.selesai == (mau == "tepat"), (T(h.umpan), jawab))
def baca(t): return al.benda.volt * al.benda.arus if t == "W" else al.benda.volt if t == "V" else al.benda.arus
LANGKAH = {
 "lampu": ("CH1 F1 1 2 F1 F2 1 . 5 F1 OUT1", "W"), "halus": ("F1", None), "cc": ("F2 0 . 5 F1 OUT1", "V"), "korslet": ("F1 5 F1 F2 0 . 1 F1 OUT1", "V"),
 "led": ("F2 1 5 F2 F1 5 F1 OUT1", None), "ovp": ("F3 F1 1 3 F1 F3 F6 OUT1 F1 1 4 F1", None), "ocp": ("F3 F2 0 . 8 F1 F4 F6 OUT1", None), "seri": ("F4 CH1 F1 2 4 F1 OUT1 OUT2", "V"),
 "simetris": ("F4 CH1 F1 1 5 F1 OUT1 OUT2", None), "paralel": ("F5 CH1 F1 3 2 F1 F2 3 F1 OUT1 OUT2", "A"), "aki": ("F6 F1 2 F1 OUT1", "V"), "aki_lemah": ("F6 F1 2 F1 OUT1", "R"),
 "kunci": ("Lock OUT1", None), "papan": ("CH3 F1 5 F1 F2 0 . 2 F1 OUT3", None)}
if sys.argv[1] == "S":
    for k, (urut, tanya) in LANGKAH.items():
        buka(k); periksa(""); 
        if k == "papan": seret("merah", "3+"); seret("hitam", "3-")
        if k == "seri": seret("hitam", "2-")
        if k == "simetris": seret("hitam", (500, 600)); seret("merah", "2-"); seret("hitam", "1-")
        psu(urut)
        if k == "halus":
            for _ in range(9):
                if al.psu.label_fungsi() and True: pass
            psu("KIRI KIRI"); kursor = al.psu.kursor; putar(1); d = al.psu.kanal[1].v - 12
            while d and abs(d - 0.1) > 1e-9 and kursor < 9: putar(-1); psu("KIRI" if d < 0.1 else "KANAN"); kursor += 1; putar(1); d = round(al.psu.kanal[1].v - 12, 4)
            putar(17)
        if tanya == "R": periksa("tepat", "2")
        elif tanya: x = baca(tanya); periksa("tepat", f"{x:.3f}".replace(".", ","))
        else: periksa("tepat")
        cek("tersimpan " + k, w.kemajuan.selesai(k))
    buka("memori"); psu("F1 9 F1 F2 0 . 2 5 F1 Memory"); putar(3); psu("F3 F6"); periksa(""); psu("F1 5 F1"); periksa(""); psu("Memory F4"); periksa("tepat")
    buka("sequence"); periksa(""); psu("Advance F2 F1 F3 3 F1 F6 F2 F3 3 F1 F2 2 F1"); putar(1); psu("F3 6 F1 F2 2 F1"); putar(1); psu("F3 9 F1 F2 2 F1"); periksa(""); psu("F6 F5"); tunggu(300); periksa(""); tunggu(4100); periksa("tepat")
    buka("pantau"); periksa(""); psu("Advance F4 F2 F4 F1 0 . 5 F1 F6 F5"); periksa(""); psu("OUT1"); tunggu(300); periksa("tepat")
    buka("rekam"); periksa(""); psu("Advance F5 F1 1 F1 F2 5 F1 F5"); periksa(""); tunggu(4400); periksa("tepat"); psu("F4 KANAN F3"); cek("csv ada", (BERKAS.parent / "usb" / "RECORD00.CSV").exists())
    cek("semua tugas", len(w.kemajuan.data["tugas"]) == len(sp.TUGAS), w.kemajuan.data["tugas"])
    # merusak benda, lalu mengulang
    buka("papan"); psu("CH1 F1 1 2 F1 OUT1"); cek("rusak", al.benda.rusak and "Ulangi" in T(h.umpan), T(h.umpan)); periksa(""); [b for b in h.findChildren(QPushButton) if "Ulangi" in b.text()][0].click(); cek("utuh lagi", not al.benda.rusak)
if sys.argv[1] == "T":
    # pelajaran 1: kenali, lalu setel
    w.pilih("pelajaran"); H["pelajaran"].buka(sp.DAFTAR[0]); [b for b in H["pelajaran"].findChildren(QPushButton) if b.objectName() == "utama" and b.isVisible()][0].click(); cek("ke kenali", w.kunci == "kenali", w.kunci); kn = H["kenali"]
    pusat = {"layar": gp.LAYAR.center(), "kenop": QPointF(*gp.KENOP[:2]), "fungsi": QPointF(*gp.TOMBOL["F2"][:2]), "angka": QPointF(*gp.TOMBOL["5"][:2]), "panah": QPointF(*gp.TOMBOL["KIRI"][:2])}
    for i in range(14):
        k = kn.dicari; c = pusat.get(k) or QPointF(*(gp.TITIK[k] if k in gp.TITIK else gp.TOMBOL[k][:2])); klik(c.x(), c.y()); tunggu(5)
        b = [b for b in kn.findChildren(QPushButton) if b.isVisible() and b.objectName() == "utama"]; b[0].click() if b else None; tunggu(5)
    cek("pelajaran panel lulus", w.kemajuan.lulus("panel"), T(w.teks_spanduk))
    klik(*gp.TOMBOL["CH4"][:2]); cek("salah tanpa galat", not errs)
    def kerja(s):
        a = lambda x: " ".join(f"{x:g}")
        if s.jenis == "load":
            psu(f"CH{s.kanal} F6")
            while g.k.jenis != s.load: psu("F4" if g.label_fungsi()[3] == s.load else "F5")
            psu(f"F1 {a(s.i if s.load == 'CC' else s.v)} F1 OUT{s.kanal}")
        else: psu({"volt": f"CH{s.kanal} F1 {a(s.v)} F1 F2 {a(s.i)} F1 OUT{s.kanal}", "lindung": f"CH{s.kanal} F1 {a(s.v)} F1 F3 F1 {a(s.ovp)} F1 F2 {a(s.ocp)} F1 F3 F4",
            "seri": f"F4 F1 {a(s.v / 2)} F1 F2 {a(s.i)} F1 CH2 F2 {a(s.i)} F1 OUT1 OUT2", "paralel": f"F5 F1 {a(s.v)} F1 F2 {a(s.i / 2)} F1 OUT1 OUT2"}[s.jenis])
    w.pilih("setel"); t = H["setel"]
    for i in range(12): kerja(t.soal); t._tombol_ditekan(); cek(f"setel {t.soal.jenis}", t.umpan.property("status") == "tepat", (t.soal.tanya, T(t.umpan))); t.soal_baru()
    t._tombol_ditekan(); cek("belum disetel", t.umpan.property("status") == "salah", T(t.umpan))
    w.pilih("harian"); t = H["harian"]; [b for b in t.findChildren(QPushButton) if b.isVisible() and b.objectName() == "utama"][0].click(); tunggu(10); n = 0
    while not w.kemajuan.harian_sudah() and n < 12: kerja(t.soal); t._tombol_ditekan(); n += 1; [b for b in t.findChildren(QPushButton) if b.isVisible() and b.objectName() == "utama"][0].click(); tunggu(5)
    cek("harian selesai", w.kemajuan.harian_sudah(), n)
    w.pilih("ujian"); u = H["ujian"]; [b for b in u.findChildren(QPushButton) if b.isVisible() and b.objectName() == "utama"][0].click(); tunggu(10); foto("u1")
    for i, b in enumerate(u.daftar):
        if b.jenis == "teori": u.pilihan._grup.button([x for _, x in b.pilihan].index(True)).setChecked(True)
        else: kerja(b.isi)
        [x for x in u.findChildren(QPushButton) if x.isVisible() and x.objectName() == "utama"][0].click(); tunggu(5)
    cek("ujian 100", w.kemajuan.data["ujian"] and w.kemajuan.data["ujian"][-1]["nilai"] == 100, w.kemajuan.data["ujian"]); foto("u2")
    b = H["bebas"]; w.pilih("bebas")
    for i in range(b.pilih.count()):
        b.pilih.setCurrentIndex(i); b._ganti(); psu("CH1 F1 1 2 F1 F2 1 F1"); g.kanal[1].keluar or psu("OUT1"); tunggu(5); w.grab(); psu("OUT1")
    w.pilih("misi"); foto("u3"); w.pilih("kemajuan"); foto("u4")
if sys.argv[1] == "U":
    acak = random.Random(int(sys.argv[2])); semua = list(H); t0 = time.time(); n = 0
    while time.time() - t0 < 40:
        n += 1; x = acak.random()
        if x < 0.02: w.pilih(acak.choice(semua))
        elif x < 0.72: klik(*gp.TOMBOL[acak.choice(list(gp.TOMBOL))][:2])
        elif x < 0.85: putar(acak.choice((-3, -1, 1, 4)))
        elif x < 0.92 and not al.terkunci and not al.mode_kenali: seret(acak.choice(("merah", "hitam")), acak.choice(list(gp.TITIK) + [(500, 600)]))
        elif x < 0.97:
            b = [b for b in w.sekarang.findChildren(QPushButton) if b.isVisible() and b.isEnabled() and "PDF" not in b.text() and "foto" not in b.text().lower()]
            if b: acak.choice(b).click()
        else: klik(acak.uniform(0, 930), acak.uniform(0, 690))
        for k in g.kanal.values(): assert 0 <= k.volt <= 66 and abs(k.arus) <= 6.5, (k.volt, k.arus)
        if n % 25 == 0: w.grab()
        if errs: print("galat pada langkah", n); break
    print("langkah acak", n)
print(sys.argv[1], hasil, len(errs))
