import sys
exec(open("dasar_sfg.py", encoding="utf-8").read())
def ampl(v):   # memutar kenop AMPL dengan mouse sampai Vpp yang dibaca osiloskop cocok
    for _ in range(400):
        x = g.vpp * m.bagian
        if abs(x - v) <= .055 * v: return
        d = (v / m.bagian / (g.vpp / (.02 + .98 * g.ampl)) - .02) / .98 - g.ampl; putar("ampl", max(-20, min(20, round(d / .005))) or (1 if d > 0 else -1))
def kursor_offset(v):
    putar("offset", round((v / m.bagian / 10 - g.offset) / .01))
def jawab(h, x, satu): h.jawaban.setText(f"{x:.1f}" if satu == "%" else satuan.tulis(x, satu if satu != "×" else "", 4)); h.tombol.click()
def setel(s):
    sfg("SHIFT 2"); [tarik(n) for n in ("ampl", "offset") if getattr(g, n + "_tarik")]
    while g.bentuk != s.bentuk: sfg("WAVE")
    a, u = __import__("sfg").tulis_frekuensi(s.f); sfg(" ".join(a.rstrip("0").rstrip(".")) + " " + u)
    if s.duty != 50: sfg("SHIFT 7 " + " ".join(str(s.duty)) + " Hz")
    k = gs.tombol_beban()[s.beban].center(); klik(k.x(), k.y())
    if s.jenis == "kecil": sfg("SHIFT 8")
    if s.jenis == "kecil" and s.vpp < .15: tarik("ampl")
    ampl(s.vpp)
    if s.offset: tarik("offset"); kursor_offset(s.offset)
if sys.argv[1] == "P":
    w.pilih("praktik"); h = H["praktik"]
    def beres(k, *angka):
        t = sp.ModulTugas.KUNCI[k]; h.tombol.click()
        if t.tanya: cek("tanya " + k, h.tahap == "tanya", T(h.umpan)); jawab(h, t.jawaban(m), t.satuan)
        cek("tugas " + k, h.selesai and k in w.kemajuan.data["tugas"], T(h.umpan))
    def buka(k): h.buka(k); tunggu(40); h.tombol.click(); cek("belum selesai " + k, not h.selesai and h.umpan.property("status") == "hampir", T(h.umpan))
    buka("awal"); sfg("SHIFT 2"); beres("awal"); buka("ketik"); sfg("2 . 5 kHz"); beres("ketik")
    buka("kenop"); sfg("KIRI KIRI"); putar("edit", 3); beres("kenop"); buka("ampl"); ampl(6); beres("ampl"); buka("redam"); sfg("SHIFT 8"); beres("redam"); buka("redam2"); sfg("SHIFT 8"); tarik("ampl"); ampl(.05); beres("redam2")
    buka("kotak"); sfg("WAVE 1 kHz"); beres("kotak"); buka("duty"); sfg("SHIFT 7 2 5 Hz"); beres("duty"); buka("segitiga"); sfg("WAVE WAVE 3 MHz"); cek("pesan segitiga", g.layar()[0] == "FrEq-Err2"); beres("segitiga")
    buka("offset"); tarik("offset"); kursor_offset(3); beres("offset"); buka("potong"); tarik("offset"); kursor_offset(8); o.pesan = ""; osi("Autoset"); tunggu(80); foto("z1"); beres("potong"); buka("beban"); k = gs.tombol_beban()[1].center(); klik(k.x(), k.y()); tunggu(80); cek("terbaca 4 Vpp", abs(o.ukur(0)["Vpp"] - 4) < .3, o.ukur(0)["Vpp"]); beres("beban")
    buka("ttl"); sfg("SHIFT 9"); seret_kabel(1, *gs.KELUAR[1]); cek("CH2 di TTL", al.tempat == [0, 1], al.tempat); osi("CH2"); tunggu(80); beres("ttl"); buka("cmos"); tarik("cmos"); putar("cmos", 73); tunggu(80); foto("z2"); beres("cmos")
    buka("memori"); sfg("WAVE 7 5 0 Hz SHIFT 7 4 0 Hz SHIFT 6 5"); h.tombol.click(); sfg("SHIFT 2"); h.tombol.click(); cek("minta panggil", "SHIFT 3" in T(h.umpan), T(h.umpan)); sfg("SHIFT 3 5"); beres("memori"); cek("memori tersimpan", "5" in km.Kemajuan(BERKAS).data["memori"]); pass
    # tugas seri 2100
    def luar(tujuan): k = next(k for k, t, _ in gs.tombol_luar() if t == tujuan).center(); klik(k.x(), k.y())
    def ke(n, v): putar(n, round((v - getattr(g, n)) / .01))
    buka("sweep_lin"); sfg("SHIFT 5"); h.tombol.click(); cek("minta rentang", "SWEEP SPAN" in T(h.umpan), T(h.umpan)); ke("span", .5); tunggu(250); foto("n1"); beres("sweep_lin")
    buka("sweep_log"); sfg("SHIFT 5"); tarik("waktu"); ke("waktu", .2); ke("span", 1.0); beres("sweep_log")
    buka("sweep_tapis"); sampai(lambda: al.tempat == [0, 2]); cek("tapis terpasang", al.tempat == [0, 2] and m.kotak is not None, al.tempat); sfg("SHIFT 5"); ke("span", 1.0); ke("waktu", 1.0); besar = []
    for _ in range(14): tunggu(80); besar.append((o.ukur(1)["Vpp"], m.frekuensi(0)))
    foto("n2"); cek("CH2 mengecil saat frekuensi naik", min(b for b, _ in besar) < .35 * max(b for b, _ in besar), besar); beres("sweep_tapis")
    buka("am"); sfg("SHIFT ."); h.tombol.click(); cek("minta tarik", "Tarik kenop SWEEP SPAN" in T(h.umpan), T(h.umpan)); tarik("span"); ke("span", .5); [roda(*gambar.KENOP["level"][:2], 1) for _ in range(12)]; tunggu(300); foto("n3"); beres("am")
    buka("fm"); sfg("SHIFT 4"); cek("Err3", g.layar()[0] == "FrEq-Err3" and g.modus == "", g.layar()); h.tombol.click(); cek("petunjuk FM", "300 kHz" in T(h.umpan)); sfg("1 MHz SHIFT 4"); ke("span", 1.0); tunggu(200); foto("n4"); beres("fm")
    buka("counter"); cek("frekuensi dirahasiakan", m.luar.rahasia); luar("counter"); sfg("SHIFT 1"); tunggu(500); a, _, lampu = g.layar(); x = float(a) * (1e6 if "M" in lampu else 1e3 if "k" in lampu else 1); cek("terbaca di layar", abs(x / m.luar.frek - 1) < 1e-4, (a, m.luar.frek)); foto("n5"); beres("counter")
    buka("gerbang"); putar("edit", 2); cek("gate 1 detik", "1 detik" in al.pemberitahuan and g.gerbang == 2, al.pemberitahuan); beres("gerbang"); cek("semua tugas", len(w.kemajuan.data["tugas"]) == len(sp.TUGAS), set(t.kunci for t in sp.TUGAS) - set(w.kemajuan.data["tugas"]))
    w.pilih("bebas"); tunggu(500); cek("bersih setelah pindah", not g.modus and not g.hitung and m.luar is None and m.kotak is None)
    b = H["bebas"]; b.pilih.setCurrentIndex(b.pilih.findText("Sinyal luar 1 kHz")); b._ganti(); b.lihat.setChecked(True); sfg("SHIFT 2 2 0 kHz SHIFT . SHIFT 0"); cek("EXT menyala", {"AM", "EXT"} <= g.layar()[2]); luar("mod"); tarik("span") if not g.span_tarik else None; ke("span", .8); cek("keterangan AM", "AM 80%" in T(b.nilai), T(b.nilai)); cek("pemodulasi luar", max(g.di(i * 1e-5)[2] for i in range(100)) > .85); tunggu(150); foto("n6"); cek("panel tidak melebar", b.width() <= 296, b.width()); luar(None); cek("dilepas", g.masuk_mod is None); sfg("SHIFT 0 SHIFT 5"); cek("keterangan sweep", "Sweep LIN" in T(b.nilai), T(b.nilai)); sfg("SHIFT 7"); cek("duty terkunci", "50%" in al.pemberitahuan and g.mode == "frek"); w.pilih("praktik")
    # seret kenop dan kabel dengan mouse
    sfg("SHIFT 2"); x, y, r = gs.KENOP["ampl"]; lama = g.ampl; tekan(x, y - 12); [geser(x + 12 * math.sin(a / 10), y - 12 * math.cos(a / 10)) for a in range(1, 12)]; lepas(x + 12, y); cek("AMPL diseret", g.ampl > lama + .15 and not g.ampl_tarik, (lama, g.ampl)); tarik("ampl"); cek("AMPL ditarik", g.ampl_tarik); tarik("ampl"); cek("AMPL ditekan", not g.ampl_tarik)
    x, y, r = gs.KENOP["edit"]; f = g.f; tekan(x, y - 25); [geser(x + 25 * math.sin(a / 8), y - 25 * math.cos(a / 8)) for a in range(1, 13)]; lepas(x, y + 25); cek("kenop besar diseret", g.f > f, (f, g.f)); seret_kabel(0, *gs.KELUAR[1]); cek("CH1 ke TTL", al.tempat[0] == 1); seret_kabel(0, 800, 500); sampai(lambda: al._pose[0][:2] == gs.SIMPAN[0]); cek("CH1 dilepas", al.tempat[0] is None and al._pose[0][:2] == gs.SIMPAN[0], (al.tempat, al._pose)); sfg("POWER"); tunggu(80); cek("mati", g.layar()[0] == ""); foto("z3"); sfg("POWER")
    for x in range(0, 930, 22):
        for y in range(450, 690, 14): geser(x, y)
    cek("tanpa galat", not errs)
    seret_kabel(1, *gs.COUNTER); tunggu(500); cek("COUNTER bukan titik ukur", al.tempat[1] is None, al.tempat)
    # setiap tombol tepat di tengahnya, dan tidak ada yang bertumpuk
    from PyQt5.QtCore import QPointF as Q
    for n, (x, y, *_) in gs.TOMBOL.items(): cek("letak " + n, al.tombol_sfg_di(Q(x, y)) == n and al.kenop_sfg_di(Q(x, y)) is None and all(al.tombol_sfg_di(Q(x + a, y + b)) == n for a in (-11, 11) for b in (-7, 7)))
if sys.argv[1] == "Q":
    # setel: semua jenis, dengan tombol sungguhan
    w.pilih("setel"); h = H["setel"]
    for j in q.JENIS:
        for n in range(4):
            h.pilih_jenis(j); s = h.soal; setel(s); h.tombol.click(); cek("setel " + j, "Tepat" in T(h.umpan), (s, T(h.umpan), g.vpp, g.offset_volt))
            if n == 0: osi("Autoset"); tunggu(80); u = o.ukur(0); cek("osiloskop cocok", j == "frek" or abs(u["Vpp"] / s.vpp - 1) < .15, (s, u["Vpp"]))
    h.pilih_jenis("offset"); s = h.soal; setel(s); sfg("WAVE"); h.tombol.click(); cek("salah dinilai", "Gelombangnya" in T(h.umpan) and "1. WAVE" in T(h.penjelasan), T(h.umpan)); tunggu(150); foto("z4"); cek("langkah terlihat", h.penjelasan.visibleRegion().boundingRect().height() >= h.penjelasan.height() - 1 and h.penjelasan.height() > 60, h.penjelasan.height()); sfg("WAVE WAVE"); cek("perbaikan dikenali", "Sekarang sudah tepat" in T(h.penjelasan), T(h.penjelasan)); cek("kesalahan dicatat", w.kemajuan.data["kesalahan"].get("bentuk") == 1); w.pilih("bebas"); cek("beban dilepas", not m.beban)
    # harian
    w.pilih("harian"); h = H["harian"]; tunggu(60); foto("z5"); h.tombol.click()
    for n in range(5):
        s = h.soal; cek("nomor", h.nomor.text() == f"Soal {n + 1} dari 5" and s == h.daftar[n], h.nomor.text())
        if n != 2: setel(s)
        else: sfg("SHIFT 2"); g.f = 777
        if n == 1: w.pilih("bebas"); w.pilih("harian"); cek("lanjut", h.berjalan and h.soal == s); setel(s)
        h.tombol.click(); cek("dinilai", h.dijawab and ("Tepat" in T(h.umpan)) == (n != 2), T(h.umpan)); h.tombol.click()
    cek("harian selesai", "4 dari 5" in T(h.pertanyaan) and w.kemajuan.runtun() == 1, T(h.pertanyaan))
    # kotak misteri
    w.pilih("misteri"); h = H["misteri"]; ada = set()
    for n in range(14):
        s = h.soal; ada.add(s.jenis); cek("kabel", al.tempat == [0, 2] and o.kanal[1].nyala, al.tempat); h.jawaban.setText("abc"); h.tombol.click(); cek("minta angka", not h.dijawab); tunggu(30); cek("sinyal keluar", s.jenis in ("rendah", "tinggi") or o.ukur(1)["Vpp"] > .1); jawab(h, s.nilai if n % 4 else s.nilai * 3, s.satuan); cek("misteri", ("Tepat" in T(h.umpan)) == bool(n % 4), (s, T(h.umpan))); cek("penjelasan", T(h.penjelasan)); foto("z6") if n == 1 else None; h.tombol.click()
    print("jenis kotak", ada); w.pilih("setel"); cek("kotak diambil", m.kotak is None and not o.kanal[1].nyala)
if sys.argv[1] == "R":
    w.pilih("kenali"); h = H["kenali"]
    for n in range(60):
        b = h.dicari; r = gs.letak_bagian(b); salah = n % 6 == 0; x, y = (r.center().x(), r.center().y()) if not salah else (gs.WAVE if b != "WAVE" else gs.POWER); x = gs.TOMBOL["KIRI"][0] if b == "kursor" and not salah else x; klik(x, y); cek("kenali " + b, ("Benar" in T(h.umpan)) != salah, T(h.umpan)); al.repaint(); h.tombol.click()
    cek("panel tidak berubah saat kenali", g.f == 100000 and g.bentuk == "sinus")
    # misi
    w.pilih("misi"); h = H["misi"]; angka = {"frek": "3,7 kHz", "maks": "20", "redam": "200 mV", "duty": "30", "ttl": "3,5", "am": "2,5 ms", "counter": "25 kHz"}
    for x, t in zip(sp.MISI, h.tombol_misi):
        t.click(); tunggu(20); h.tombol.click(); cek("misi kosong", x.kunci not in w.kemajuan.data["misi"]); h.pilihan.pilih(0) if x.pilihan else h.jawaban.setText(angka[x.kunci]); h.tombol.click(); cek("misi " + x.kunci, x.kunci in w.kemajuan.data["misi"], T(h.umpan)); h.masuk()
    h.buka(next(x for x in sp.MISI if x.kunci == "redam_offset")); h.pilihan.pilih(1); h.tombol.click(); cek("offset ikut diredam", g.redam_offset and km.Kemajuan(BERKAS).setelan("redam_offset", False)); tarik("offset") if not g.offset_tarik else None; a = g.offset_volt; sfg("SHIFT 8"); cek("offset sepersepuluh", abs(g.offset_volt - a / 10) < 1e-9, (a, g.offset_volt)); foto("z7")
    h.buka(next(x for x in sp.MISI if x.kunci == "counter")); tunggu(500); cek("contoh counter", g.layar()[0].startswith("25.0") or g.layar()[0].startswith("24.9"), g.layar()); foto("n7"); w.pilih("setel"); cek("counter mati di halaman lain", not g.hitung and m.luar is None)
    # ujian
    w.pilih("ujian"); h = H["ujian"]
    for benar in (True, False, True):
        h.tombol.click(); cek("mulai", h.berjalan and len(h.daftar) == 10)
        for n in range(10):
            b = h.daftar[h.ke]; tunggu(15)
            if n == 6: w.pilih("bebas"); w.pilih("ujian"); cek("lanjut", h.ke == 6)
            if b.jenis == "teori": cek("terkunci", al.terkunci); h.pilihan.pilih(next(i for i, (_, y) in enumerate(b.pilihan) if y == benar)); h.tombol.click()
            elif b.jenis == "setel": cek("bebas menyetel", not al.terkunci); setel(b.isi) if benar else None; foto("z8") if benar and n == 5 else None; h.tombol.click()
            else: jawab(h, b.isi.nilai * (1 if benar else 3), b.satuan)
        tunggu(20); cek("nilai", h.judul.text() == f"Nilai Anda {100 if benar else 0}", (h.judul.text(), [(b.jenis, b.dijawab) for b in h.daftar if b.benar != benar]))
        if not benar: foto("z9"); mt = h._lemah[0]; h.tombol_ulang.click(); cek("materi dibuka", w.kunci == "pelajaran"); w.pilih("ujian")
    # pelajaran dari awal sampai akhir terbuka berurutan
    for i, p in enumerate(sp.DAFTAR): cek("pelajaran boleh", H["pelajaran"].boleh(i)); w._mulai_pelajaran(p); tunggu(10); cek("halaman " + p.kunci, w.kunci == p.halaman and w.spanduk.isVisible()); [w._saat_hasil(p.halaman, True, k) for k in (p.pilihan if p.halaman == "praktik" else range(p.target))]; cek("lulus " + p.kunci, w.kemajuan.lulus(p.kunci))
    w.pilih("kemajuan"); tunggu(30); cek("ringkasan", f"{len(sp.DAFTAR)} dari {len(sp.DAFTAR)}" in T(H["kemajuan"].ringkasan) and "Nilai ujian terakhir: 100" in T(H["kemajuan"].ringkasan), T(H["kemajuan"].ringkasan)); w._latih("duty"); cek("latih", w.kunci == "setel" and H["setel"].soal.jenis == "duty"); w2 = sfg_tampilan.Aplikasi(BERKAS); cek("dibuka lagi", w2.alat.sfg.redam_offset and w2.kemajuan.data["pelajaran"] == w.kemajuan.data["pelajaran"])
print(sys.argv[1], "lulus", hasil[0], "gagal", hasil[1], "error", len(errs))
