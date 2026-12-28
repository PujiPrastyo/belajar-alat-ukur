MENU = r"""
def tekan_tombol(q):
    '''Tombol bermenu: pilih salah satu isinya, karena menunya sendiri menunggu orang.'''
    if q.menu() is None: q.click(); return q.text()
    q.menu().aboutToShow.emit(); a = [a for a in q.menu().actions() if a.isEnabled() and a.isVisible() and not a.isSeparator()]; a = acak.choice(a); a.trigger(); return "menu " + a.text()
def olah(k):
    '''Menyeret atau memutar komponen, memperbesar, dan menggeser meja.'''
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
"""
exec(open("dasar_lab.py", encoding="utf-8").read())
from PyQt5.QtWidgets import QPushButton
def pas(h): v = h.parentWidget(); return h.width() <= v.width() and h.minimumSizeHint().width() <= v.width()
b = H["lab"]
def pasang(jenis, nilai, kaki):
    w.tombol_lihat["papan"].click(); b.jenis.setCurrentIndex(b.jenis.findData(jenis)); b._ganti_jenis()
    if nilai: b.nilai.setText(nilai)
    import rangkaian
    for k in kaki.split()[:rangkaian.JENIS[jenis][3]]: klik(S, *gb.letak(k))
if sys.argv[1] == "V":
    for k in H: w.pilih(k); tunggu(40); cek("muat " + k, sampai(lambda: pas(H[k])), (H[k].minimumSizeHint().width(), H[k].parentWidget().width()))
    h = H["proyek"]
    for p in proyek.DAFTAR:
        w.pilih("proyek"); h.mulai(p)
        for n in range(len(p.langkah)): h.nomor = n; h._buka_langkah(); h._buka_cara(); tunggu(60); cek(f"lebar {p.kunci} {n}", sampai(lambda: pas(h)), (h.minimumSizeHint().width(), h.parentWidget().width()))
        h.tutup()
    # semua contoh, dari ketiga tampilan
    w.pilih("lab")
    for c in lh.CONTOH:
        b._buka(("contoh", c.kunci)); tunggu(60); cek("contoh " + c.kunci, b.umpan.property("status") in ("", None) or not b.umpan.isVisible(), T(b.umpan)); cek("papan utuh " + c.kunci, pas(b))
        for t in w.tombol_lihat.values(): t.click(); w.grab()
        if L.tempat[1] is not None: cek("terlihat " + c.kunci, L.o.ukur(1) and L.o.ukur(1)["Vpp"] > 0.05, L.o.ukur(1))
    # merakit dari kosong: LED dari catu daya, lalu pembagi untuk SFG
    b._buka(("kosong", "")); cek("kosong", not L.r.papan.bagian); pasang("R", "680", "+1 A1"); pasang("L", "", "A1 -1"); psu("CH1 F1 9 F1 F2 5 0 F2"); 
    if not L.psu.kanal[1].keluar: psu("OUT1")
    cek("LED menyala", 0.008 < L.psu.kanal[1].arus < 0.012, L.psu.kanal[1].arus); foto("v1")
    meter("merah", "A1"); meter("hitam", "-2"); cek("meter LED", 1.6 < b.meter.volt < 2.3, b.meter.volt)
    psu("F2 5 F2"); cek("CC", L.psu.kanal[1].cc and "batas arus" in T(b.umpan), T(b.umpan)); psu("F2 5 0 F2"); cek("CC hilang", not b.umpan.isVisible(), T(b.umpan))
    klik(U, *gp.TOMBOL["OUT1"][:2]); L.tuntaskan(); cek("mati", L.psu.kanal[1].arus == 0 and abs(b.meter.volt) < 0.01, b.meter.volt)
    pasang("R", "1 k", "GEN B4"); pasang("R", "1k", "B4 -4"); sfg("1 kHz"); ampl(10); probe(1, "B4"); L.o.kanal[1].nyala or scope("CH2"); S.tekan("Autoset"); tunggu(120)
    r = L.o.ukur(1)["Vpp"] / L.o.ukur(0)["Vpp"]; cek("pembagi", abs(r - 0.5) < 0.03, r); foto("v2")
    meter("merah", "B4"); klik_ = b.meter; L.meter_lab.mode = "ACV"; L.meter_berubah.emit(); cek("ACV", abs(b.meter.volt - 10 * 1000 / 2050 / 2 / math.sqrt(2)) < 0.1, b.meter.volt)
    n = len(L.r.papan.bagian); b.simpan("Coba"); b._buka(("contoh", "rendah")); b._buka(("saya", "Coba")); cek("muat lagi", len(L.r.papan.bagian) == n and L.sfg.frek == 1000 and L.psu.kanal[1].v == 9 and L.meter_lab.titik["merah"] == "B4" and abs(L.sfg.vpp - 10) < 1e-6, (L.r.papan.bagian, L.sfg.vpp, L.meter_lab.titik)); foto("v3")
    # klik kotak GEN dan tulisan catu di papan membuka alatnya
    w.tombol_lihat["papan"].click(); klik(S, 66, 603); cek("GEN membuka SFG", L.terlihat == "sfg" and w.tombol_lihat["sfg"].isChecked()); w.tombol_lihat["papan"].click(); klik(S, 60, 482); cek("+V membuka GPP", L.terlihat == "psu")
    # pindah halaman: rakitan sendiri dan proyek tidak tercampur
    w.pilih("proyek"); h.tombol_proyek["tapis"].click(); cek("papan proyek", len(L.r.papan.bagian) == 2); w.pilih("lab"); cek("rakitan kembali", len(L.r.papan.bagian) == n and L.r is b.r); w.pilih("proyek"); cek("proyek kembali", len(L.r.papan.bagian) == 2 and h.proyek.kunci == "tapis"); w.pilih("kurva"); cek("kurva memakai proyek", len(L.r.papan.bagian) == 2); h.tutup()
    # kurva: isian sendiri, tolak yang salah
    k = H["kurva"]; k._kosongkan(); 
    for f, a, c in (("100", "5", "5"), ("1 kHz", "5", "4,5"), ("2k", "5", "3,53"), ("5 kHz", "5", "1,9"), ("10 kHz", "5", "1")):
        for q, x in zip(k.kolom, (f, a, c)): q.setText(x)
        k._tambah(); cek("tambah " + f, not k.umpan.isVisible(), T(k.umpan))
    cek("batas isian", any(x in T(k.ringkas) for x in ("1,99", "2 kHz", "2,01")) and "Lolos rendah" in T(k.ringkas), T(k.ringkas)); k.kolom[0].setText("abc"); k._tambah(); cek("isian salah", k.umpan.isVisible()); k.simpan_csv("k.csv"); cek("csv", "Tersimpan" in T(k.umpan)); k.tabel.selectRow(0); k.tombol_hapus.click(); cek("hapus baris", len(k.kurva.titik) == 4); k._kosongkan(); cek("kosong kurva", not k.kurva.titik)
    # peringatan LED dan OCP
    w.pilih("lab"); b._buka(("kosong", "")); pasang("L", "", "+1 -1"); psu("CH1 F1 5 F1 F2 1 F1"); L.psu.kanal[1].keluar or psu("OUT1"); cek("LED kelebihan arus", "30 mA" in T(b.umpan) and b.umpan.property("status") == "salah", T(b.umpan))
    psu("F3 F2 . 1 F1 F4 F6"); cek("OCP", L.psu.kanal[1].trip == "OCP" and "diputus OCP" in T(b.umpan), (T(b.umpan), L.psu.kanal[1].trip)); foto("v4")
if sys.argv[1] == "W":
    acak = random.Random(int(sys.argv[2])); t0 = time.time(); n = 0; lama = []
    from PyQt5.QtWidgets import QInputDialog, QFileDialog
    QInputDialog.getText = staticmethod(lambda *a, **k: (acak.choice(("a", "b")), True)); QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
    exec(MENU)
    while time.time() - t0 < 45:
        n += 1; x = acak.random(); t = time.time(); v = L.currentWidget(); apa = ""
        if x < 0.03: k = acak.choice(list(H)); w.pilih(k); apa = "pilih " + k
        elif x < 0.08: acak.choice(list(w.tombol_lihat.values())).click(); apa = "lihat"
        elif x < 0.40 and v is U: nm = acak.choice(list(gp.TOMBOL)); klik(U, *gp.TOMBOL[nm][:2]); apa = nm
        elif x < 0.40 and v is F: nm = acak.choice(list(gs.TOMBOL)); klik(F, *gs.TOMBOL[nm][:2]); apa = "sfg " + nm
        elif x < 0.40: nm = acak.choice(list(gambar.TOMBOL)); S.tekan(nm); apa = nm
        elif x < 0.46 and v is F: F.atur_kenop(acak.choice(("ampl", "offset", "span")), acak.random()); apa = "kenop"
        elif x < 0.48 and v is F: F.tarik_kenop(acak.choice(("ampl", "offset", "span"))); apa = "tarik"
        elif x < 0.60 and w.kunci == "lab": pasang(acak.choice("RCDLZQWPMVIUT"), None, " ".join(acak.sample([*gb.LUBANG, "GEN", "+1", "+2", "-1", "-2", "N1", "N2", "S1", "S2"], 6))); apa = "pasang"
        elif x < 0.62: q = [gb._tengah(L.r.papan, i) for i, z in enumerate(L.r.papan.bagian) if z.jenis == "V"]; apa = "roda"; [roda(S, *q[0], acak.choice((-1, 1))) for _ in range(3)] if q and w.kunci == "lab" else None
        elif x < 0.625: L.ganti_rel_s(); apa = "rel S"
        elif x < 0.645: apa = olah(v if v in (S, F, U) else S)
        elif x < 0.66: meter(acak.choice(("merah", "hitam")), acak.choice(gl.TEMPAT)); apa = "meter"; _b = acak.choice([None] * 6 + [z for y in __import__("yx360").BATAS.values() for z in y]); L.pilih_batas(_b, acak.choice(("DCV", "ACV"))) if acak.random() < .6 else None; L.meter_lab.sekring or acak.random() < .5 and L.ganti_sekring()
        elif x < 0.72: probe(acak.choice((0, 1)), acak.choice(L.r.titik)); apa = "probe"
        elif x < 0.76: S.putar(acak.choice(list(gambar.KENOP)), acak.choice((-1, 1))); apa = "putar"
        elif x < 0.92:
            q = [q for q in w.sekarang.findChildren(QPushButton) if q.isVisible() and q.isEnabled()]
            if q: q = acak.choice(q); apa = tekan_tombol(q)
        elif hasattr(v, "_skala"): klik(v, acak.uniform(0, 930), acak.uniform(0, 690)); apa = "klik"
        else:                                # logic analyzer: terdiri dari widget biasa
            from PyQt5.QtCore import QPoint; from PyQt5.QtTest import QTest
            q = QPoint(acak.randrange(v.width()), acak.randrange(v.height())); c = v.childAt(q) or v; apa = "klik logika"
            QTest.mouseClick(c, Qt.LeftButton, pos=c.mapFrom(v, q))
        if acak.random() < 0.4: tunggu(130)
        if n % 10 == 0: w.grab()
        lama.append((time.time() - t, apa, L.sfg.modus, round(L.sfg.frek)))
        if errs: print("galat pada langkah", n, apa); break
    lama.sort(key=lambda z: -z[0]); print("langkah acak", n, "terlama", [(round(z[0], 1), *z[1:]) for z in lama[:4]], "gagal hitung" if L.gagal else "")
print(sys.argv[1], hasil, len(errs))

if sys.argv[1] == "X":
    w.pilih("lab"); b._buka(("kosong", ""))
    pasang("T", "", "+4 -3 C2 C2 A3 C4"); cek("555 terpasang", len(L.r.papan.bagian) == 1 and L.r.papan.bagian[0].kaki == ("+4", "-3", "C2", "C2", "A3", "C4"), L.r.papan.bagian)
    pasang("R", "10k", "+3 A3"); pasang("R", "68k", "A3 C2"); pasang("C", "1u", "C2 -1"); pasang("R", "470", "C4 C5"); pasang("L", "", "C5 -6"); psu("CH1 F1 9 F1 F2 1 0 0 F2 OUT1")
    cek("berosilasi", L.r.hasil.sendiri and abs(L.r.frek - 9.8) < 0.3, L.r.frek); w.tombol_lihat["papan"].click(); cek("LED berkedip", len(gb.berkedip(L.r)) == 1); tunggu(300); foto("x1"); cek("status", not b.umpan.isVisible(), T(b.umpan))
    # kaki yang salah klik bisa dibatalkan satu per satu
    b.jenis.setCurrentIndex(b.jenis.findData("U")); b._ganti_jenis(); klik(S, *gb.letak("A6")); klik(S, *gb.letak("B6")); cek("petunjuk kaki", "keluaran" in T(b.status), T(b.status)); b.tombol_urung.click(); cek("batal satu kaki", b.pilih == ["A6"] and "masukan −" in T(b.status), (b.pilih, T(b.status))); b.tombol_urung.click(); b.tombol_urung.click(); cek("lalu urungkan LED", len(L.r.papan.bagian) == 5)
    # op-amp dengan catu +-12 V
    b._buka(("kosong", "")); pasang("W", "", "GEN C2"); pasang("U", "", "C2 A2 B4 +3 N3"); pasang("R", "1k", "A2 A1"); pasang("W", "", "A1 -1"); pasang("R", "9k", "A2 A4"); pasang("W", "", "A4 B4")
    psu("F1 1 2 F1 OUT1 CH2 F1 1 2 F1 F2 5 0 F2 OUT2"); cek("dua kanal", L.psu.kanal[1].keluar and L.psu.kanal[2].keluar and L.r.rel["NV"] == 12, L.r.rel); sfg("1 kHz"); ampl(1.0); probe(1, "B4"); L.o.kanal[1].nyala or scope("CH2"); S.tekan("Autoset"); tunggu(150); a = L.o.ukur(1)["Vpp"] / L.o.ukur(0)["Vpp"]; cek("penguatan 10", abs(a - 10) < 0.6, a); foto("x2")
    ampl(4); S.tekan("Autoset"); tunggu(150); cek("mentok", 19 < L.o.ukur(1)["Vpp"] < 24, L.o.ukur(1)["Vpp"])
    psu("CH2 OUT2"); cek("tanpa catu negatif", L.r.rel["NV"] == 0, L.r.rel)
    # potensiometer: roda, penggeser, dan simpan
    b._buka(("contoh", "pwm")); i = next(n for n, z in enumerate(L.r.papan.bagian) if z.jenis == "V"); x, y = gb._tengah(L.r.papan, i); v0 = b.meter.volt
    for _ in range(6): roda(S, x, y, 1)
    cek("penggeser muncul", b.geser.isVisible() and b.geser.value() == 80, b.geser.value()); tunggu(500); cek("terang berubah", abs(b.meter.volt - v0) > 1, (v0, b.meter.volt)); foto("x3"); b.geser.setValue(10); tunggu(500); v1 = b.meter.volt; cek("penggeser bekerja", L.r.papan.bagian[i].posisi == 0.1 and abs(v1 - v0) > 1, (v0, v1)); b.tombol_urung.click(); cek("urungkan putaran", L.r.papan.bagian[i].posisi == 0.8); b.simpan("pot"); b._buka(("kosong", "")); b._buka(("saya", "pot")); cek("posisi tersimpan", L.r.papan.bagian[i].posisi == 0.8 and L.psu.kanal[1].keluar)
    # rel S: CH3 lalu CH4
    b._buka(("kosong", "")); pasang("R", "1k", "S2 A2"); pasang("R", "1k", "A2 -2"); psu("CH3 F1 5 F1 OUT3 CH4 F1 9 F1 OUT4"); cek("CH3", abs(L.r.rel["SV"] - 5) < 1e-6, L.r.rel); w.tombol_lihat["papan"].click(); klik(S, 62, 498); L.tuntaskan(); cek("CH4", L.r.kanal_s == 4 and abs(L.r.rel["SV"] - 9) < 1e-6, (L.r.kanal_s, L.r.rel)); cek("arus CH4", abs(L.psu.kanal[4].arus - 0.0045) < 1e-4); w.tombol_lihat["psu"].click(); tunggu(80); foto("x4"); b.simpan("rel"); b._buka(("kosong", "")); cek("kembali CH3", L.r.kanal_s == 3); b._buka(("saya", "rel")); cek("CH4 tersimpan", L.r.kanal_s == 4 and abs(L.r.rel["SV"] - 9) < 1e-6, L.r.rel)
    klik(S, 62, 667); w.tombol_lihat["papan"].click(); klik(S, 62, 667); cek("label N membuka GPP", L.terlihat == "psu")
    psu("Advance F2 F2 CH1 F3 5 F1 F2 1 F1"); 
    # Sequence menggerakkan rangkaian
    b._buka(("kosong", "")); pasang("R", "1k", "+2 A2"); pasang("R", "1k", "A2 -2"); meter("merah", "A2"); meter("hitam", "-2"); L.psu.lanjut.seq[1].isi = {0: [4.0, .1, 1], 1: [8.0, .1, 1]}; L.psu.aktif = 1; psu("Advance F2 F5"); cek("sequence ke papan", all(sampai(lambda: abs(b.meter.volt - v) < 0.05) for v in (2, 4)), b.meter.volt)
    print(sys.argv[1], hasil, len(errs))
