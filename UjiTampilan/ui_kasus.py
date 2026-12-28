"""Halaman kasus di meja lab: dari keluhan, mengukur, menjawab, sampai komponennya diganti."""
exec(open("dasar_lab.py", encoding="utf-8").read())
import kasus_lab as kl, yx360; h = H["kasus"]; w.pilih("kasus"); random.seed(7)
def pilih(kunci):
    h.komponen.setCurrentIndex(h.komponen.findData(kunci[0])); h.jenis.setCurrentIndex(h.jenis.findData(kunci[1]))
def status(): return h.umpan.property("status")
def pas(x): return x.minimumSizeHint().width() <= x.parentWidget().width()
cek("daftar", h.daftar.isVisible() and len(h.tombol_kasus) == 6 and not w.meter.isVisible()); foto("ks0")
for k in kl.DAFTAR:
    for x in random.sample(list(k.rusak), 3):
        n0 = h.kemajuan.jumlah_latihan(k.kunci); h.mulai(k, x); asli = list(L.r.papan.bagian); n = f"{k.kunci} {x}"
        cek("mulai " + n, h.kerja.isVisible() and L.terlihat == "papan" and w.meter.isVisible() and L.terpilih is None and h.komponen.currentIndex() == 0, (L.terpilih, h.komponen.currentIndex()))
        cek("keluhan " + n, T(h.keluhan) == k.keluhan[k.rusak[x].keluhan]); cek("lebar " + n, sampai(lambda: pas(h)), h.minimumSizeHint().width())
        S.gerak_arus.maju(L.r, S.kini); cek("arus tersembunyi " + n, not S.gerak_arus.fase)
        semua = " ".join([T(h.judul), T(h.uraian), T(h.umpan), T(h.bukti)] + [h.komponen.itemText(i) for i in range(h.komponen.count())]); cek("tidak bocor " + n, k.rusak[x].sebab not in semua and not h.bukti.isVisible() and not h.tombol_jawaban.isVisible())
        pilih(x); h.tombol.click(); cek("harus mengukur " + n, "Ukur dulu" in T(h.umpan) and not h.dijawab, T(h.umpan))
        titik = k.titik(); L.pasang_meter(titik[0], "-1"); tunggu(20); cek("tercatat " + n, titik[0] in h.diukur, h.diukur)
        lain = next((x[0], j) for j in kl.KERUSAKAN[asli[x[0]].jenis] if j != x[1]) if len(kl.KERUSAKAN[asli[x[0]].jenis]) > 1 else None
        beda = next(i for i, _ in k.komponen() if i != x[0]); pilih((beda, next(iter(kl.KERUSAKAN[asli[beda].jenis])))); h.tombol.click(); cek("salah " + n, status() == "salah" and h.tombol_jawaban.isVisible() and not h.selesai, T(h.umpan))
        if lain: pilih(lain); h.tombol.click(); cek("hampir " + n, status() == "hampir" and not h.selesai, T(h.umpan))
        cek("masih rusak " + n, L.r.rusak and L.r.papan.bagian == asli); pilih(x); h.tombol.click()
        cek("tepat " + n, status() == "tepat" and h.selesai and not L.r.rusak and h.bukti.isVisible() and not h.komponen.isVisible() and not w.meter.isVisible(), T(h.umpan))
        cek("dinilai sekali " + n, h.kemajuan.jumlah_latihan(k.kunci) == (n0[0], n0[1] + 1), h.kemajuan.jumlah_latihan(k.kunci)); cek("sehat lagi " + n, abs(L.r.meter(titik[0], "-1", "DCV") - kl.ukur(k.rakitan(), titik[0])[0]) < 0.05)
    foto("ks_" + k.kunci)
# Jawaban pertama yang benar dinilai, kerusakan berikutnya selalu lain, dan kasusnya bisa diulang
h.mulai(kl.ADAPTOR, (0, "putus")); L.pasang_meter("B2", "-1"); pilih((0, "putus")); h.tombol.click(); cek("benar pertama", h.kemajuan.jumlah_latihan("adaptor")[0] == 1)
for _ in range(12): lama = h.rusak; h.tombol.click(); cek("berganti", h.rusak != lama and not h.selesai and h.kasus is kl.ADAPTOR); L.pasang_meter("B2", "-1"); pilih((0, "putus")); h.tombol.click(); h.selesai or h.tombol_jawaban.click(); cek("selesai", h.selesai and not L.r.rusak)
cek("jawaban dibuka", any(z in T(h.umpan) for z in ("Dioda", "Kapasitor", "Resistor")), T(h.umpan))
# Memilih dengan mengklik komponen di papan
h.mulai(kl.PENGUAT, (3, "korslet")); x, y = gb.tengah(L.r.papan, 3); klik(S, x, y); cek("klik transistor", h.komponen.currentData() == 3 and L.terpilih == 3, h.komponen.currentText()); x, y = gb.tengah(L.r.papan, 4); klik(S, x, y); cek("klik resistor", h.komponen.currentData() == 4 and h.jenis.count() == 3, h.komponen.currentText())
klik(S, *gb.letak("C8")); cek("klik kosong", h.komponen.currentData() == 4); h.tombol_sehat.click(); cek("nilai sehat", h.sehat.isVisible() and "A6" in T(h.nilai[0]) + T(h.nilai[1]), T(h.nilai[0])); h.tombol_sehat.click(); cek("tutup", not h.sehat.isVisible())
probe(1, "A4"); tunggu(300); cek("probe tercatat", "A4" in h.diukur, h.diukur)
# Petunjuk bertahap, dan ringkasan PDF-nya
h.mulai(kl.REGULATOR, (0, "putus")); cek("petunjuk tersembunyi", not h.petunjuk.isVisible() and h.tombol_petunjuk.isEnabled()); isi = kl.REGULATOR.petunjuk((0, "putus"))
for i, x in enumerate(isi): h.tombol_petunjuk.click(); cek(f"petunjuk {i}", T(h.petunjuk) == x.replace("\u00a0", " ") and h.petunjuk.isVisible() and pas(h), T(h.petunjuk))
cek("petunjuk habis", not h.tombol_petunjuk.isEnabled() and not h.dijawab); foto("ks_petunjuk"); h._buka_jawaban(); cek("petunjuk hilang", not h.petunjuk.isVisible()); h.tombol.click(); cek("petunjuk baru", h.tombol_petunjuk.isEnabled() and not h.petunjuk.isVisible())
w.simpan_pdf("ringkasan_lab.pdf"); cek("pdf", pathlib.Path("ringkasan_lab.pdf").stat().st_size > 100000); h.mulai(kl.PENGUAT, (3, "korslet")); probe(1, "A4"); h.komponen.setCurrentIndex(h.komponen.findData(4))
# Pindah halaman: kasus, letak alat, dan setelannya tetap; halaman lain tidak ikut rusak
psu("CH1 F1 6 F1"); volt = L.psu.kanal[1].v; w.pilih("lab"); cek("rakit tidak rusak", not L.r.rusak and L.terpilih is None); w.pilih("proyek"); H["proyek"].tombol_proyek["led"].click(); cek("proyek tidak rusak", not L.r.rusak); w.pilih("kasus")
cek("kembali", sampai(lambda: L.r.rusak and L.psu.kanal[1].v == volt and L.terpilih == 4 and L.r.titik[L.tempat[1]] == "A4"), (L.r.rusak, L.psu.kanal[1].v, L.terpilih)); h.tombol_setel.click(); cek("setel ulang", L.psu.kanal[1].v == 9 and L.psu.kanal[1].keluar, L.psu.kanal[1].v)
# Mengukur hambatan: catu daya dimatikan dari panelnya, lalu dinyalakan lagi
h.mulai(kl.REGULATOR, (1, "korslet")); cek("layar 5 V", 0.5 <= L.o.kanal[0].volt_div <= 5, L.o.kanal[0].volt_div); meter("merah", "B2"); meter("hitam", "-2"); L.pilih_batas(yx360.cari("Ω ×1")); L.tuntaskan(); cek("masih bertegangan", w.meter.bacaan.kode == "tegangan", w.meter.bacaan)
psu("OUT1"); L.tuntaskan(); tunggu(60); cek("korslet terbaca", w.meter.bacaan.nilai is not None and w.meter.bacaan.nilai < 2, w.meter.bacaan); h.tombol_setel.click(); cek("menyala lagi", L.psu.kanal[1].keluar)
# Berganti ke CD800a: kabelnya tetap di tempatnya, dan pilihannya diingat
h.mulai(kl.REGULATOR, (1, "korslet")); L.pasang_meter("B2", "-2"); menu = w.meter.buat_menu(); next(a for a in menu.actions() if a.text() == "Ganti ke CD800a").trigger(); L.tuntaskan(); cek("cd800a", L.meter_lab.digital and L.meter_lab is S.meter_lab and L.meter_lab.titik == {"merah": "B2", "hitam": "-2"} and w.kemajuan.setelan("meter_digital", False)); foto("ks_cd")
menu = w.meter.buat_menu(); next(a for a in menu.actions() if a.text() == "Bunyi").trigger(); L.tuntaskan(); cek("masih bertegangan cd", w.meter.bacaan.kode == "tegangan", w.meter.bacaan); psu("OUT1"); L.tuntaskan(); tunggu(60); cek("berbunyi", L.meter_lab.berbunyi(w.meter.bacaan), w.meter.bacaan)
h.mulai(kl.ADAPTOR, (0, "putus")); cek("kembali ke volt", L.meter_lab.mode == "DCV" and L.meter_lab.digital); next(a for a in w.meter.buat_menu().actions() if a.text() == "Ganti ke YX360TRF").trigger(); L.tuntaskan(); cek("yx360 lagi", not L.meter_lab.digital and not w.kemajuan.setelan("meter_digital", True))
h.tutup(); cek("daftar lagi", h.daftar.isVisible() and "✓" in h.tombol_kasus["adaptor"].text() and "dari" in h.tombol_kasus["adaptor"].text() and not w.meter.isVisible(), h.tombol_kasus["adaptor"].text()); foto("ks9")
print("kasus", hasil, len(errs))
