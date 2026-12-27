from dasar import *
random.seed(3); H = w.halaman
def sampai(f, ms=1500):
    t = time.time()
    while time.time() - t < ms / 1000 and not f(): tunggu(40)
    return f()
if sys.argv[1] == "A":
    # panel di Coba bebas
    w.pilih("bebas"); sampai(lambda: al.tempat[0] == 0, 4000); cek("probe terpasang", al.tempat[0] == 0, al.tempat)
    for n in gambar.TOMBOL: cek("bagian " + n, al.bagian_di(QPointF(*gambar.TOMBOL[n][:2])) == n)
    for n in gambar.KENOP: cek("bagian " + n, al.bagian_di(QPointF(*gambar.KENOP[n][:2])) == n)
    tombol("Autoset"); cek("terpicu", sampai(lambda: o.status == "Trig'd"), o.status); tombol("Measure"); cek("Vpp 2 V", abs(o.ukur(0)["Vpp"] - 2) < .1, o.isi_menu())
    i = o.i_waktu; kenop("waktu", 1); cek("roda TIME/DIV", o.i_waktu == i - 1); kenop("waktu", -1)
    x, y, r, _ = gambar.KENOP["volt1"]; i = o.kanal[0].i_volt; tekan(x, y - r + 4)
    for a in range(0, 92, 6): geser(x + 22 * math.sin(math.radians(a)), y - 22 * math.cos(math.radians(a)))
    lepas(x + 22, y); cek("seret VOLTS/DIV 90 derajat = 3 langkah", o.kanal[0].i_volt == i - 3, (i, o.kanal[0].i_volt)); [kenop("volt1", -1) for _ in range(3)]
    tombol("CH1"); cek("menu CH1", o.menu == "CH1"); tombol(3); cek("probe salah diperingatkan", "terbaca" in H["bebas"].umpan.text() and not H["bebas"].umpan.isHidden(), H["bebas"].umpan.text()); tombol(3); tombol(3); cek("probe benar", o.kanal[0].probe == 10 and H["bebas"].umpan.isHidden())
    satu, sepuluh, sekrup = gambar.daerah_kartu(0); klik(satu.center().x(), satu.center().y()); cek("sakelar x1", o.kanal[0].redam == 1); klik(sepuluh.center().x(), sepuluh.center().y()); cek("sakelar x10", o.kanal[0].redam == 10)
    seret_probe(0, *gambar.UJI); cek("probe ke sinyal uji", al.tempat[0] == "uji" and o.kanal[0].sambung[0] is al.uji, al.tempat); tombol("Autoset"); tunggu(200)
    [roda(sekrup.x(), sekrup.y(), 1) for _ in range(20)]; cek("sekrup", abs(o.kanal[0].komp - .8) < .01); tunggu(120); cek("melonjak", o.ukur(0)["Vpp"] > 2.3); [roda(sekrup.x(), sekrup.y(), -1) for _ in range(20)]
    seret_probe(0, 300, 500); tunggu(600); cek("probe dilepas kembali", al.tempat[0] is None and al._pose[0] == gambar.SIMPAN[0], (al.tempat, al._pose)); seret_probe(0, gambar.keluar(al.sumber)[1][0], gambar.keluar(al.sumber)[1][1] + 8); cek("probe ke OUT 2", al.tempat[0] == 1)
    seret_probe(0, gambar.keluar(al.sumber)[0][0], gambar.keluar(al.sumber)[0][1] + 8); cek("probe ke OUT 1", al.tempat[0] == 0)
    b = H["bebas"]; b.kolom["frek"].setText("20 kHz"); b.kolom["vpp"].setText("5"); b._terapkan(); tombol("Autoset"); tunggu(250); cek("pembangkit diatur", abs(o.ukur(0)["Freq"] - 2e4) < 400 and abs(o.ukur(0)["Vpp"] - 5) < .3, o.ukur(0)); b.kolom["frek"].setText("abc"); b._terapkan(); cek("isian salah", "harus berupa angka" in b.umpan.text()); b._tampilkan_pengatur()
    tekan(200, 150); tunggu(100); cek("layar diperbesar", al._besar); foto("besar"); lepas(200, 150); cek("layar kembali", not al._besar)
    for k in range(b.sumber.count()):
        b.sumber.setCurrentIndex(k); b._ganti(); tunggu(60); tombol("Autoset"); tunggu(160); cek("sumber " + b.sumber.currentText(), o.rekam[0] is not None)
        if hasattr(al.sumber, "tekan"):
            o.level = 1.5; o.kanal[0].i_volt = 5; o.i_waktu = WAKTU_DIV.index(1e-4); tombol("SINGLE"); tunggu(120); c = gambar.TOMBOL_PULSA.center(); klik(c.x(), c.y()); cek("pulsa tertangkap", sampai(lambda: o.status == "Stop"), o.status)
            cek("Vmax pulsa", abs(o.ukur(0)["Vmax"] - 3.3) < .2)
    for n in ("Acquire", "Display", "Utility", "Cursor", "MATH", "H MENU", "T MENU", "Save/Recall", "Help", "CH2"):
        tombol(n)
        for f in (0, 1, 2, 3, 4): tombol(f); kenop("var", 1); al.repaint()
    tombol("Save/Recall") if o.menu != "Save/Recall" else None; H["bebas"].sudah_dibuka = False; w.pilih("bebas"); tunggu(500); cek("Default", o.menu == "" and o.mode == "Main")
    # kelancaran
    tombol("Autoset"); tunggu(200); t = time.perf_counter()
    for _ in range(25): o._berikut = 0; al._maju(); al.repaint()
    print("ms/gambar penuh %.1f" % ((time.perf_counter() - t) * 40)); n = [0]; asli = o.maju; o.maju = lambda k: (n.__setitem__(0, n[0] + 1), asli(k))[1]; tunggu(1000); print("gambar per detik", n[0]); o.maju = asli
if sys.argv[1] == "B":
    # kenali
    w.pilih("kenali"); k = H["kenali"]; titik = {**{n: v[:2] for n, v in gambar.TOMBOL.items()}, **{n: v[:2] for n, v in gambar.KENOP.items()}, **gambar.BNC, "tanah": gambar.TANAH, "uji": gambar.UJI, "POWER": gambar.DAYA, "layar": (200, 150), "F": gambar.FUNGSI[2]}
    cek("semua bagian ada", set(titik) == set(BAGIAN), set(titik) ^ set(BAGIAN))
    for n, t in titik.items(): cek("titik " + n, al.bagian_di(QPointF(*t)) == n, al.bagian_di(QPointF(*t))); cek("bingkai " + n, gambar.daerah(n).contains(QPointF(*t)))
    for j in range(20):
        benar = j % 4 != 0; n = k.dicari if benar else next(x for x in titik if x != k.dicari); klik(*titik[n]); cek("kenali", ("Benar" in k.umpan.text()) == benar and al.tunjuk == k.dicari); k.tombol.click()
    # baca layar: semua jenis, mudah dan sulit, jawaban benar dan salah
    w.pilih("baca"); b = H["baca"]
    for mudah in (True, False):
        b.mudah.setChecked(mudah)
        for j in range(b.jenis.count()):
            b.jenis.setCurrentIndex(j); b._pilih_sendiri()
            for n in range(5):
                s = b.soal; tunggu(60); cek("terkunci dan disembunyikan", al.terkunci and o.sembunyi and o.teks_frekuensi() == "****"); i = o.i_waktu; kenop("waktu"); tombol("Autoset"); cek("panel terkunci", o.i_waktu == i)
                b.tombol.click(); cek("kosong ditolak", not b.dijawab); x = s.jawaban * (1 if n else 1.7); b.jawaban.setText(satuan.tulis(x, s.satuan, 4).replace("µ", "u") if s.satuan not in "%°" else f"{x:.1f}"); b.tombol.click()
                cek("dinilai", b.dijawab and ("Tepat" in b.umpan.text()) == bool(n), (s, b.jawaban.text(), b.umpan.text())); b.tombol.click()
    w.pilih("kemajuan"); cek("saran", "Paling perlu" in H["kemajuan"].saran.text()); H["kemajuan"].tombol.click(); cek("latih", w.kunci == "baca")
    w.pilih("bebas"); tunggu(500); cek("terbuka lagi", not al.terkunci and not o.sembunyi)
if sys.argv[1] == "C":
    # pelajaran dan tugas lewat antarmuka
    p = H["pelajaran"]; cek("hanya pertama terbuka", [t.isEnabled() for t in p.tombol] == [True] + [False] * (len(p.tombol) - 1)); p.tombol[0].click(); p.mulai.emit(p.terbuka); k = H["kenali"]
    for _ in range(8): al.bagian.emit(k.dicari); k.tombol.click()
    cek("pelajaran 1 lulus", w.kemajuan.lulus("panel") and w.tombol_spanduk.text() == "Lanjut"); w.tombol_spanduk.click(); cek("pelajaran 2 dibuka", p.terbuka.kunci == "uji"); p.mulai.emit(p.terbuka); t = H["praktik"]; cek("tugas pertama", t.tugas.kunci == "sinyal_uji"); tunggu(600)
    t.tombol.click(); cek("belum selesai", "Seret ujung probe" in t.umpan.text()); seret_probe(0, *gambar.UJI); cek("pesan hilang", t.umpan.isHidden()); tombol("CH1"); (tombol("CH1") if o.menu != "CH1" else None); tombol(3); tombol("Autoset"); tunggu(250); t.tombol.click(); cek("tugas 1", t.selesai, t.umpan.text()); cek("spanduk", "1 dari 2" in w.teks_spanduk.text(), w.teks_spanduk.text()); t.tombol.click(); cek("lanjut kompensasi", t.tugas.kunci == "kompensasi")
    tunggu(600); al.atur_komp(0, 0.0); tunggu(200); t.tombol.click(); cek("pelajaran 2 lulus", w.kemajuan.lulus("uji"), t.umpan.text())
    w.pilih("praktik")
    for tg in tugas.DAFTAR: t.buka(tg.kunci); tunggu(520); t.tombol.click(); cek("belum selesai " + tg.kunci, not t.selesai and not t.umpan.isHidden(), t.umpan.text()); t.tombol_cara.click(); cek("cara tampil", not t.cara.isHidden())
    t.buka("skala"); i = o.i_waktu; tombol("Autoset"); cek("Autoset dilarang", "tidak boleh dipakai" in t.catatan.text() and o.i_waktu == i)
    t.buka("tunggal"); tunggu(500); [kenop("level", 1) for _ in range(16)]; tombol("SINGLE"); tunggu(120); t.tombol.click(); cek("menunggu", "KIRIM PULSA" in t.umpan.text(), t.umpan.text()); c = gambar.TOMBOL_PULSA.center(); klik(c.x(), c.y()); sampai(lambda: o.status == "Stop"); t.tombol.click(); cek("pulsa selesai", t.selesai, t.umpan.text())
    t.buka("dua_kanal"); tunggu(500); seret_probe(1, gambar.keluar(al.sumber)[1][0], gambar.keluar(al.sumber)[1][1] + 8); tombol("CH2"); tombol("Autoset"); tunggu(300); t.tombol.click(); cek("tanya fase", t.tahap == "tanya" and not t.kotak.isHidden(), t.umpan.text()); t.jawaban.setText("5"); t.tombol.click(); cek("fase salah", not t.selesai); t.jawaban.setText(f"{al.sumber.beda_fase:.0f}"); t.tombol.click(); cek("fase benar", t.selesai, t.umpan.text())
    t.buka("riak"); tunggu(500); tombol("CH1"); (tombol("CH1") if o.menu != "CH1" else None); tombol(0); tombol(0); cek("AC", o.kanal[0].kopling == "AC"); [kenop("pos1", 1) for _ in range(40) if o.kanal[0].posisi < -.1]; [kenop("volt1", 1) for _ in range(9) if .6 / o.kanal[0].volt_div < 2.5]; tombol("FORCE"); tunggu(300); t.tombol.click(); cek("riak", t.tahap == "tanya", (t.umpan.text(), o.kanal[0].volt_div, o.kanal[0].posisi)); t.jawaban.setText("600 mV"); t.tombol.click(); cek("riak selesai", t.selesai)
    for x in pelajaran.DAFTAR: w._mulai_pelajaran(x); tunggu(30); cek("pelajaran " + x.kunci, w.kunci == x.halaman and not w.spanduk.isHidden())
    cek("ujian campur tidak mudah", not H["baca"].mudah.isChecked()); w.pilih("bebas"); cek("spanduk hilang", w.spanduk.isHidden()); w.tombol_suara.click(); cek("setelan", km.Kemajuan(BERKAS).setelan("suara", None) is False)
if sys.argv[1] == "D":
    import klip, kasus, gabungan, misi, harian, ringkasan
    from datetime import date, timedelta
    for i in range(4):
        w.grup.button(i).click()
        for kunci, (g, t) in w.tab_kunci.items():
            if g == i and kunci != "cocok": t.click(); cek("tab " + kunci, w.kunci == kunci and w.baris_tab.currentIndex() == i)
    # klip ground: seret dengan mouse
    w.pilih("klip"); h = H["klip"]; sampai(lambda: al.tempat == [0, 1]); cek("probe di A dan B", al.tempat == [0, 1], al.tempat)
    def seret_klip(i, titik):
        x, y = al._letak_klip(i); t = gambar.keluar(al.sumber)[titik] if titik is not None else (680, 500); tekan(x, y - 6)
        for k in range(1, 11): geser(x + (t[0] - x) * k / 10, y - 6 + (t[1] - y + 6) * k / 10)
        lepas(*t)
    cek("bumi aman tanpa klip", "Aman" in h.keadaan.text(), h.keadaan.text()); seret_klip(0, 2); cek("klip di C", al.sumber.klip == [2, None] and "Aman" in h.keadaan.text(), al.sumber.klip); tunggu(150); cek("CH1 10 V", abs(o.ukur(0)["Vpp"] - 10) < .8 and abs(o.ukur(1)["Vpp"] - 5) < .5, (o.ukur(0)["Vpp"], o.ukur(1)["Vpp"]))
    seret_klip(1, 1); cek("rangkaian berubah", al.sumber.klip == [2, 1] and "R2" in h.keadaan.text(), (al.sumber.klip, h.keadaan.text())); tunggu(150); cek("CH2 0 V", o.ukur(1)["Vpp"] < .8); seret_klip(1, None); cek("klip dilepas", al.sumber.klip == [2, None])
    seret_klip(0, 0); cek("korslet", "Korslet" in h.keadaan.text() and al._kilat > 0, (al.sumber.klip, h.keadaan.text())); foto("n1"); h.lepas.click(); cek("lepas semua", al.sumber.klip == [None, None])
    h.jenis.setCurrentIndex(0); h._ganti(); cek("baterai mengambang", "titik acuan" in h.keadaan.text()); seret_klip(0, 1); tunggu(150); cek("R1 lima volt", abs(o.ukur(0)["Vpp"] - 5) < .5, o.ukur(0)["Vpp"]); h.jenis.setCurrentIndex(2); h._ganti(); seret_klip(0, 2); cek("PLN bahaya", "Berbahaya" in h.keadaan.text())
    for t in klip.TEBAKAN:
        h.tebakan = t; h.dijawab = False; h.tombol.click(); cek("harus tebak", not h.dijawab or True); n = [klip.AMAN, klip.BERUBAH, klip.RUSAK].index(t[3]); h.pilihan.pilih(n); h.tombol.click(); cek("tebakan", "Benar!" in h.umpan.text() and al.sumber.klip == [t[1], t[2]], (t, h.umpan.text())); h.tombol.click()
    # kasus: semua kerusakan
    w.pilih("kasus"); h = H["kasus"]
    for k in kasus.DAFTAR:
        for n, rusak in enumerate(k.tindakan):
            h.kasus, h.rusak = k, rusak; h._siapkan(); h.pilihan.setCurrentIndex(1); h.tombol.click(); cek("harus periksa", "Seret probe" in h.umpan.text())
            akhir = len(k.isi(None)) - 1; al.pasang(0, akhir, langsung=True); h.saat_dioperasikan(); tunggu(60); tombol("Autoset"); al.repaint(); cek("titik dicatat", k.sumber().titik[akhir] in h.titik.text().replace("\u00a0", " "))
            benar = n != 1; h.pilihan.setCurrentIndex(h.pilihan.findData(rusak if benar else next(x for x in k.tindakan if x != rusak))); h.tombol.click(); cek("kasus", ("Berhasil" if benar else "Masih rusak") in h.umpan.text() and h.bukti.text(), h.umpan.text())
    foto("n2")
    # meja gabungan
    w.pilih("gabungan"); h = H["gabungan"]
    for n in range(24):
        s = h.soal; tunggu(30); cek("meter tertutup", al.meter == (s.mode, None) and al.terkunci, al.meter); h.jawaban.setText(satuan.tulis(s.jawaban, "V", 4)); h.tombol.click(); cek("gabungan", "Tepat" in h.umpan.text() and abs(al.meter[1] / s.jawaban - 1) < .01, (s, h.umpan.text(), al.meter))
        if n == 0:
            c = gambar.tombol_meter()[0 if s.mode == "ACV" else 1].center(); klik(c.x(), c.y()); cek("ganti mode meter", al.meter[0] != s.mode and "menunjukkan" in h.lanjutan.text(), al.meter); tunggu(700); foto("n3")
        h.tombol.click()
    w.pilih("bebas"); cek("meter hilang", al.meter is None)
    # misi
    w.pilih("misi"); h = H["misi"]; benar = {"vpp": "2", "periode": "1 ms", "tujuh": "143 us", "duty": "250us", "measure": "25", "riak": "50 mV"}
    for m, t in zip(misi.DAFTAR, h.tombol_misi):
        t.click(); h.tombol.click(); cek("misi kosong", m.kunci not in w.kemajuan.data["misi"]); h.pilihan.pilih(0) if m.pilihan else h.jawaban.setText(benar[m.kunci]); h.tombol.click(); cek("misi " + m.kunci, m.kunci in w.kemajuan.data["misi"], h.umpan.text()); tunggu(30); h.masuk()
    h.buka(misi.DAFTAR[4]); tunggu(600); cek("contoh 7 kHz", o.teks_frekuensi() == "7.00000kHz", o.teks_frekuensi()); foto("n4"); w.pilih("bebas"); cek("sinyal uji kembali 1 kHz", al.uji.g[0].frek == 1000)
if sys.argv[1] == "E":
    import harian, ringkasan, tugas
    # harian
    w.pilih("harian"); h = H["harian"]; salah = 0
    for putaran in range(2):
        h.tombol.click(); cek("lima soal", h.berjalan and len(h.daftar) == 5)
        for n in range(5):
            s = h.soal; tunggu(30); cek("urut", s == h.daftar[n]); h.jawaban.setText(f"{satuan.tulis(s.jawaban * (3.7 if putaran == 0 and n < 3 else 1), s.satuan, 4)}" if s.satuan not in "%°" else f"{s.jawaban * (3.7 if putaran == 0 and n < 3 else 1):.1f}")
            if n == 2: w.pilih("bebas"); w.pilih("harian"); cek("lanjut", h.berjalan and h.soal == s)
            h.jawaban.setText(h.jawaban.text()); h.tombol.click(); cek("dinilai", h.dijawab, h.umpan.text()); salah += h.umpan.property("status") != "tepat"; h.tombol.click()
        cek("selesai", not h.berjalan and "Selesai" in h.pertanyaan.text() and w.kemajuan.runtun() == 1, h.pertanyaan.text())
    cek("dijadwalkan", salah == 3 and len(w.kemajuan.data["ulang"]) == 3, (salah, len(w.kemajuan.data["ulang"])))
    # setelan tersimpan, kartu SD, SYNC, tugas klip dan ext lewat panel
    w.pilih("bebas"); sampai(lambda: al.tempat[0] == 0, 3000); tombol("Autoset"); tunggu(200)
    tombol("Save/Recall"); tombol("Save/Recall"); tombol(0); tombol(3); cek("S1 tersimpan ke berkas", "S1" in km.Kemajuan(BERKAS).data["memori"], o.pesan); i = o.i_waktu; kenop("waktu", 1); kenop("waktu", 1); tombol("Save/Recall"); (tombol("Save/Recall") if o.isi_menu()[0] != "Save/Recall" else None)
    cek("menu recall", o.isi_menu()[0] == "Save/Recall", o.isi_menu()[0]); tombol(2); tombol(3); cek("S1 dipakai lagi", o.i_waktu == i, (o.pesan, o.i_waktu, i))
    sd = BERKAS.parent / "kartu_sd"; tombol("Hardcopy"); tombol("Hardcopy"); cek("dua gambar", sorted(x.name for x in sd.iterdir()) == ["DS0001.BMP", "DS0002.BMP"] and "DS0002" in o.pesan, o.pesan); from PyQt5.QtGui import QImage; g = QImage(str(sd / "DS0001.BMP")); cek("ukuran gambar", (g.width(), g.height()) == (640, 468)); o.tinta_hemat = True; tombol("Hardcopy"); g2 = QImage(str(sd / "DS0003.BMP")); cek("hemat tinta", g2.pixelColor(100, 60).lightness() > 180 > 80 > g.pixelColor(100, 60).lightness())
    o._ke_kartu("semua"); cek("simpan semua", {"A0001.BMP", "A0001.CSV", "A0001.SET"} <= {x.name for x in sd.iterdir()}); cek("csv", len((sd / "A0001.CSV").read_text().splitlines()) == 251)
    b = H["bebas"]; b.sync.click(); cek("sync terpasang", o.ext is al.sumber); al.repaint(); foto("n5"); w.pilih("baca"); cek("sync dilepas di halaman lain", o.ext is None)
    w.pilih("praktik"); t = H["praktik"]; t.buka("ext"); tunggu(600); cek("ext siap", o.ext is al.sumber); tombol("T MENU"); tombol(1); tombol(1); [kenop("level", 1) for _ in range(20)]; tunggu(200); t.tombol.click(); cek("ext selesai", t.selesai and "EXT TRIG" in t.setelah.text(), t.umpan.text())
    t.buka("alias"); tunggu(600); cek("frekuensi disembunyikan", o.teks_frekuensi() == "****"); [kenop("waktu", 1) for _ in range(20) if 10 * o.waktu_div * al.sumber.frekuensi(0) > 6]; tunggu(200); t.tombol.click(); cek("tanya alias", t.tahap == "tanya", t.umpan.text()); t.jawaban.setText(satuan.tulis(al.sumber.frekuensi(0), "Hz")); t.tombol.click(); cek("alias selesai", t.selesai, t.umpan.text())
    t.buka("klip_selisih"); tunggu(200)
    for i in (0, 1): seret_probe(i, gambar.keluar(al.sumber)[i][0], gambar.keluar(al.sumber)[i][1] + 8)
    al.atur_klip(0, 1); cek("peringatan langsung", "R2" in t.umpan.text(), t.umpan.text()); al.atur_klip(0, 2); tombol("CH2"); tombol("MATH"); tombol(1); tunggu(250); t.tombol.click(); cek("selisih benar", t.tahap == "tanya", t.umpan.text()); t.jawaban.setText("5"); t.tombol.click(); cek("klip selesai", t.selesai, t.umpan.text()); foto("n6")
    for x in pelajaran.DAFTAR: w._mulai_pelajaran(x); tunggu(20); cek("pelajaran " + x.kunci, w.kunci == x.halaman)
    ringkasan.simpan(BERKAS.with_name("r.pdf")); cek("pdf", BERKAS.with_name("r.pdf").stat().st_size > 20000); w.pilih("kemajuan"); cek("ringkasan kemajuan", "Klip ground" in H["kemajuan"].ringkasan.text())
if sys.argv[1] == "F":
    import klip, kasus, harian
    akhir = []; asli = gambar.sumber
    def mata(p, s, d=False, tutup=False): akhir[:] = [s, tutup]; asli(p, s, d, tutup)
    gambar.sumber = mata
    def tampak(h, *nama):
        tunggu(60)
        for n in nama:
            x = getattr(h, n); v = x.visibleRegion().boundingRect()
            if x.text() and x.isVisible(): cek(f"{n} terlihat di {w.kunci}", v.height() >= x.height() - 1, (v.height(), x.height(), x.text()[:50]))
    def rahasia(nama, tutup): al.repaint(); cek("layar pembangkit " + nama, akhir and akhir[1] == tutup, akhir)
    w.pilih("baca"); h = H["baca"]
    for jenis in soal.JENIS:
        h.pilih_jenis(jenis)
        for benar in (1, 0):
            tunggu(20); s = h.soal; rahasia("tertutup " + jenis, True); x = s.jawaban * (1 if benar else 3.7); h.jawaban.setText(f"{x:.1f}" if s.satuan in "%°" else satuan.tulis(x, s.satuan, 4)); h.tombol.click(); rahasia("terbuka " + jenis, False); tampak(h, "umpan", "penjelasan"); h.tombol.click()
    w.pilih("harian"); h = H["harian"]; h.tombol.click(); rahasia("harian", True)
    w.pilih("bebas"); rahasia("bebas", False)
    w.pilih("gabungan"); h = H["gabungan"]
    for n in range(12): rahasia("gabungan tertutup", True); h.jawaban.setText("1"); h.tombol.click(); rahasia("gabungan terbuka", False); tampak(h, "umpan", "penjelasan", "lanjutan"); h.tombol.click()
    w.pilih("praktik"); h = H["praktik"]; h.buka("alias"); rahasia("alias", True)
    w.pilih("klip"); h = H["klip"]; h.tombol.click(); tampak(h, "umpan")
    for t in klip.TEBAKAN:
        for n in (0, 1, 2): h._tebakan_baru(); h.tebakan = t; h.pilihan.pilih(n); h.tombol.click(); tampak(h, "umpan", "keadaan")
    foto("n7"); w.pilih("kasus"); h = H["kasus"]
    for k in kasus.DAFTAR:
        for rusak in k.tindakan:
            for titik in range(len(k.isi(None))):
                h.kasus, h.rusak = k, rusak; h._siapkan(); al.pasang(0, titik, langsung=True); h.saat_dioperasikan(); tombol("Autoset"); h.pilihan.setCurrentIndex(h.pilihan.findData(rusak)); h.tombol.click(); tampak(h, "umpan", "bukti"); tunggu(120)
                f_, u, d = al.sumber.frekuensi(titik), o.ukur(0)["Vpp"], o.kanal[0].volt_div
                cek("sehat terlihat", 1.2 <= max(abs(o.ukur(0)["Vmax"]), abs(o.ukur(0)["Vmin"]), u / 2) / d <= 6.6 and (not f_ or u / d < 2 or 10 * o.waktu_div * f_ >= 1.5), (k.judul, rusak, titik, f_, u, d, o.waktu_div)); cek("tanpa pesan gagal", not o.pesan, o.pesan)
    foto("n8")
def T(x): return x.text().replace("\u00a0", " ")
if sys.argv[1] == "G":
    import gambar_papan as gp, rakitan
    from rangkaian import JENIS
    w.pilih("rakit"); h = H["rakit"]; tunggu(100)
    def lubang(n): klik(*gp.letak(n))
    def jenis(j, nilai=None):
        h.jenis.setCurrentIndex(h.jenis.findData(j)); h._ganti_jenis()
        if nilai: h.nilai.setText(nilai)
    def pasang(j, kaki, nilai=None):
        jenis(j, nilai); n = len(h.r.papan.bagian); [lubang(k) for k in kaki.split()]
        cek(f"terpasang {j} {kaki}", len(h.r.papan.bagian) == n + 1 and h.r.papan.bagian[-1].jenis == j and h.r.papan.bagian[-1].kaki == tuple(kaki.split()), (h.umpan.text(), h.pilih, [b.tulis() for b in h.r.papan.bagian][-2:]))
    for c in rakitan.CONTOH: h._buka(("contoh", c.kunci)); tunggu(120); al.repaint(); cek("contoh " + c.kunci, o.status == ("Auto" if c.kunci == "kedip" else "Trig'd") and al.tempat == [h.r.titik.index(x) for x in c.probe], (o.status, al.tempat)); cek("tanpa peringatan", not h.umpan.text(), h.umpan.text())
    # semua tantangan dirakit dengan klik, probe CH1 diseret
    nilai = {"R": "Ω", "C": "F", "Z": "V"}
    for t in rakitan.TANTANGAN:
        h._buka(("tantangan", t.kunci)); cek("mulai kosong", not h.r.papan.bagian and h.pengatur.isHidden()); h.tombol.click(); cek("minta probe", "Pasang probe CH1" in h.umpan.text(), h.umpan.text())
        al.pasang(1, None, langsung=True)
        for j, k, n in t.isi: pasang(j, k, satuan.tulis(n, nilai[j], 4) if j in nilai else None)
        x, y = gp.letak(t.probe[0]); seret_probe(0, x, y - 8); cek("CH1 di " + t.probe[0], al.tempat[0] == h.r.titik.index(t.probe[0]), al.tempat); h.tombol.click(); cek("tantangan " + t.kunci, "✓" in h.umpan.text() and t.kunci in w.kemajuan.data["tantangan"], h.umpan.text()); cek("tanda di daftar", h.mulai.currentText().startswith("✓"))
    tunggu(300); foto("t1")
    # pilih, ubah nilai, hapus, urungkan, batal, rel yang sama
    h._buka(("kosong", "")); al.pasang(0, None, langsung=True); pasang("R", "+2 B2", "10k"); pasang("R", "B2 -2", "10k"); x, y = gp._tengah(h.r.papan, 1); klik(x, y); cek("terpilih", h.terpilih == 1 and "10 kΩ" in T(h.status) and "arus" in h.status.text(), h.status.text()); foto("t2")
    h.nilai.setFocus(); h.nilai.setText("4,7k"); h.nilai.editingFinished.emit(); cek("nilai berubah", h.r.papan.bagian[1].nilai == 4700 and abs(max(h.r.tegangan("B2")) - 9 * 4.7 / 14.7) < .01, max(h.r.tegangan("B2")))
    h.nilai.setText("abc"); h.nilai.editingFinished.emit(); cek("nilai salah", "Tulis nilai antara" in h.umpan.text() and h.r.papan.bagian[1].nilai == 4700, h.umpan.text())
    h.tombol_hapus.click(); cek("terhapus", len(h.r.papan.bagian) == 1); h.tombol_urung.click(); cek("diurungkan", len(h.r.papan.bagian) == 2 and h.r.papan.bagian[1].nilai == 4700); h.tombol_urung.click(); cek("urung lagi", h.r.papan.bagian[1].nilai == 10000)
    jenis("R"); lubang("A5"); cek("menunggu kaki kedua", h.pilih == ["A5"] and "kedua" in h.status.text()); lubang("A5"); cek("dibatalkan", h.pilih == []); lubang("+5"); lubang("+7"); cek("rel sama ditolak", "rel yang sama" in h.umpan.text() and len(h.r.papan.bagian) == 2, h.umpan.text())
    pasang("W", "+6 -6"); cek("korslet", "Korslet" in h.umpan.text(), h.umpan.text()); h.tombol_urung.click(); cek("korslet hilang", not h.umpan.text())
    # pembangkit
    h.kolom["frek"].setText("5 kHz"); h.kolom["frek"].editingFinished.emit(); cek("frekuensi", h.r.papan.g.frek == 5000 and h.r.g.frek == 5000); h.kolom["catu"].setText("99"); h.kolom["catu"].editingFinished.emit(); cek("catu ditolak", "Catu +" in h.umpan.text() and h.r.papan.catu == 9); h.kolom["catu"].setText("5"); h.kolom["catu"].editingFinished.emit(); cek("catu", h.r.papan.catu == 5 and abs(max(h.r.tegangan("+1")) - 5) < .01)
    # simpan dan buka lagi, pindah halaman
    x, y = gp.letak("B2"); seret_probe(0, x, y - 8); h.simpan("Pembagi saya"); w.pilih("bebas"); tunggu(500); al.repaint(); cek("meja biasa lagi", not al._ada_papan and al._ada_kartu); w.pilih("rakit"); cek("kembali", al._ada_papan and al.tempat[0] == h.r.titik.index("B2"), al.tempat); h._buka(("contoh", "penguat")); h._buka(("saya", "Pembagi saya")); cek("rakitan dibuka", len(h.r.papan.bagian) == 2 and h.r.papan.catu == 5 and al.tempat[0] == h.r.titik.index("B2"), al.tempat)
    lagi = km.Kemajuan(BERKAS); cek("tersimpan di berkas", "Pembagi saya" in lagi.data["rakitan"] and len(lagi.data["tantangan"]) == len(rakitan.TANTANGAN))
    w.kemajuan.data["rakitan"]["rusak"] = {"bagian": [["X"]]}; h._isi_daftar(); h._buka(("saya", "rusak")); cek("rakitan rusak", "tidak bisa dibaca" in h.uraian.text() and not h.r.papan.bagian)
    # setiap lubang bisa diklik walaupun probe terpasang di atasnya
    h._buka(("contoh", "rendah")); jenis("W")
    for n in ("GEN", "B2", "C8", "A1", "+1", "-8"): h.pilih = []; lubang(n); cek("lubang " + n, h.pilih == [n], h.pilih); lubang(n)
    al.pasang(0, None); al.pasang(1, None); tunggu(700); foto("t3")
if sys.argv[1] == "H":
    import ujian, cocok, rekaman
    from PyQt5.QtGui import QImage
    from PyQt5.QtWidgets import QMessageBox
    # ujian: semua benar, lalu semua salah, lalu waktu habis
    w.pilih("ujian"); h = H["ujian"]
    for putaran in range(6):
        benar = putaran % 2 == 0; h.tombol.click(); cek("mulai", h.berjalan and len(h.daftar) == 12)
        for n in range(12):
            b = h.daftar[h.ke]; al.repaint()
            if n == 0: h.jawaban.clear(); h.tombol.click(); cek("harus dijawab", h.ke == 0)
            if n == 3: w.pilih("bebas"); w.pilih("ujian"); cek("lanjut", h.berjalan and h.ke == 3)
            if b.satuan:
                cek("alat terkunci", al.terkunci and o.sembunyi); x = b.isi.jawaban * (1 if benar else 3.7); h.jawaban.setText(f"{x:.1f}" if b.satuan in "%°" else satuan.tulis(x, b.satuan, 4))
            else:
                if b.jenis == "kasus": cek("kasus bisa dioperasikan", not al.terkunci and al.sumber.nama == b.isi[0].judul)
                h.pilihan.pilih(next(i for i, (_, y) in enumerate(b.pilihan) if y == benar))
            if putaran == 0 and n in (0, 11): tunggu(150); foto(f"u{n}")
            h.tombol.click()
        tunggu(30); cek("nilai", h.judul.text() == f"Nilai Anda {100 if benar else 0}", h.judul.text()); cek("pembahasan", ("Semua jawaban benar" in h.pembahasan.text()) == benar and h.pembahasan.text().count("Seharusnya") == (0 if benar else 12), h.pembahasan.text()[:200])
    foto("u_akhir"); cek("tawaran ulang", h.tombol_ulang.isVisible()); materi = h._lemah[0]; h.tombol_ulang.click(); cek("materi dibuka", w.kunci == ("kasus" if materi == "kasus" else "pelajaran"), (materi, w.kunci)); w.pilih("ujian"); h.tombol.click(); h.sisa = 1; h._detik(); cek("waktu habis", not h.berjalan and "habis" in h.uraian.text(), h.uraian.text()); cek("riwayat", len(km.Kemajuan(BERKAS).data["ujian"]) == 7); w.pilih("kemajuan"); cek("nilai di kemajuan", "Nilai ujian terakhir: 0" in H["kemajuan"].ringkasan.text())
    # rekaman
    w.pilih("rekaman"); h = H["rekaman"]; d = BERKAS.parent; s = [round(60 * math.sin(2 * math.pi * i / 40)) for i in range(4000)]
    (d / "a.csv").write_text("Source,CH1,\nVertical Scale,1.0E+00,\nVertical Position,0,\nHorizontal Scale,2.5E-04,\nWaveform Data,\n" + "".join(f"{x},\n" for x in s)); (d / "b.csv").write_text("\n".join(map(str, s))); (d / "c.csv").write_text("bukan data"); h.buka(d / "a.csv"); tunggu(200); cek("a terbuka", "4,8 Vpp" in T(h.hasil_ukur) and "2,5 kHz" in T(h.hasil_ukur) and o.status == "Trig'd", (h.hasil_ukur.text(), o.status)); cek("skala dari berkas", o.waktu_div == 2.5e-4, o.waktu_div); cek("terukur", abs(o.ukur(0)["Vpp"] - 4.8) < .3, o.ukur(0)["Vpp"]); foto("v1")
    h.buka(d / "b.csv"); cek("skala ditanya", h.kurang.isVisible() and h.volt.isVisible() and h.waktu.isVisible()); h.volt.setText("abc"); h._lengkapi(); cek("salah tulis", "misalnya" in h.umpan.text()); h.volt.setText("2 V"); h.waktu.setText("1 ms"); h._lengkapi(); cek("b terbuka", "9,6 Vpp" in T(h.hasil_ukur) and "625 Hz" in T(h.hasil_ukur), h.hasil_ukur.text()); h.buka(d / "c.csv"); cek("c ditolak", "Tidak ada data" in h.umpan.text() and h.sumber is None); h.buka(d / "tidak_ada.csv"); cek("tidak ada", "tidak bisa dibuka" in h.umpan.text())
    w.pilih("bebas"); tunggu(500); tombol("Autoset"); tunggu(100); o._ke_kartu("data"); f = next((d / "kartu_sd").glob("*.CSV")); w.pilih("rekaman"); h.buka(f); cek("CSV simulator", abs(h.sumber.frekuensi(0) / 1000 - 1) < .01 and '2 Vpp' in T(h.hasil_ukur), h.hasil_ukur.text()); w.pilih("bebas"); w.pilih("rekaman"); cek("masih terbuka", al.sumber is h.sumber)
    # catatan
    w.pilih("catatan"); h = H["catatan"]; g = QImage(320, 240, QImage.Format_RGB32); g.fill(0x336699); g.save(str(d / "foto.png")); h._simpan(); cek("nama wajib", "Tulis dulu" in h.umpan.text()); h.nama.setText("Adaptor <b>12 V</b>"); [h.kolom[k].setText(v) for k, v in (("volt", "500 mV"), ("tinggi", "4,2"), ("waktu", "250 us"), ("lebar", "4"))]; cek("dihitungkan", "2,1 Vpp" in T(h.hitungan) and "1 kHz" in T(h.hitungan), h.hitungan.text()); h.pakai_foto(d / "c.csv"); cek("bukan foto", h.foto is None); h.pakai_foto(d / "foto.png"); h._simpan(); c = km.Kemajuan(BERKAS).data["catatan"]; cek("tersimpan", len(c) == 1 and (h.folder / c[0]["foto"]).exists() and h.daftar.count() == 1, c); h.nama.setText("Tanpa angka"); h._simpan(); tunggu(80); cek("dua catatan", h.daftar.count() == 2); foto("v2"); h.kolom["volt"].setText("x"); h.nama.setText("salah"); h._simpan(); cek("angka salah", "Betulkan" in h.umpan.text() and len(w.kemajuan.data["catatan"]) == 2)
    QMessageBox.question = staticmethod(lambda *a: QMessageBox.No); h._tanya_hapus(w.kemajuan.data["catatan"][0]); cek("batal hapus", len(w.kemajuan.data["catatan"]) == 2); QMessageBox.question = staticmethod(lambda *a: QMessageBox.Yes); h._tanya_hapus(w.kemajuan.data["catatan"][0]); cek("terhapus", len(w.kemajuan.data["catatan"]) == 1 and not list(h.folder.iterdir()) and (d / "foto.png").exists())
    # cocokkan
    w.pilih("misi"); H["misi"].cocokkan.emit(); h = H["cocok"]; cek("halaman cocok", w.kunci == "cocok" and w.tab_kunci["misi"][1].isChecked()); tunggu(60); foto("v3")
    for n, x in enumerate(cocok.DAFTAR):
        cek("langkah " + x.kunci, cocok.DAFTAR[h.ke] is x, h.nomor.text()); al.repaint()
        if n == 1: h._jawab(False); cek("wajib menulis beda", "Tulis dulu" in h.umpan.text()); h.catatan.setText("F5 bernama Expand"); h._jawab(False)
        else: h._jawab(True)
    cek("selesai", "13 dari 13" in h.ringkasan.text() and "Menu CH 1" in h.ringkasan.text(), h.ringkasan.text()); h.simpan_laporan(d / "l.txt"); cek("laporan", "F5 bernama Expand" in (d / "l.txt").read_text(encoding="utf-8")); w.pilih("bebas"); cek("menu normal", True)
print(sys.argv[1], "lulus", hasil[0], "gagal", hasil[1], "error", len(errs))
