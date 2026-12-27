exec(open("dasar_lab.py", encoding="utf-8").read())
h = H["proyek"]
def lanjut(jawab=None, mau="tepat"):
    n = h.nomor; x = h.langkah
    if jawab is not None: h.jawaban.setText(str(jawab))
    h.tombol.click(); st = h.umpan.property("status"); cek(f"{h.proyek.kunci} {n + 1} {mau}", st == mau, (T(h.umpan), jawab))
    if mau == "tepat" and st == "tepat" and n + 1 < len(h.proyek.langkah): h.tombol.click(); cek("pindah", h.nomor == n + 1)
def ukur(i): S.tekan("Autoset"); tunggu(120); return L.o.ukur(i)["Vpp"]
def baca(): tunggu(20); return abs(h.meter.volt)
def mulai(k): w.pilih("proyek"); h.tutup() if h.proyek else None; h.tombol_proyek[k].click(); cek("mulai " + k, h.kerja.isVisible() and h.nomor == 0)
# LED
mulai("led"); lanjut(mau=""); psu("CH1 F1 9 F1 F2 2 0 F2"); lanjut(); cek("lihat papan", L.terlihat == "papan")
lanjut("100", "salah"); lanjut("700"); cek("R dipasang", any(b.jenis == "R" and b.nilai == 680 for b in L.r.papan.bagian), L.r.papan.bagian)
lanjut("10 mA", ""); psu("OUT1"); lanjut(f"{L.psu.kanal[1].arus * 1000:.1f} mA".replace(".", ",")); lanjut("2", "")
meter("merah", "A1"); meter("hitam", "-3"); foto("m1"); v = baca(); lanjut(f"{v:.1f}"); lanjut(f"{(9 - v) * L.psu.kanal[1].arus * 1000:.0f} mW")
cek("selesai led", h.tombol_pdf.isVisible() and "led" in w.kemajuan.data["proyek"], T(h.umpan)); foto("m2"); h.simpan_pdf("lap_led.pdf")
# Adaptor
mulai("adaptor"); sfg("5 0 Hz"); ampl(20); lanjut(); probe(1, "B2"); scope("CH2"); L.o.kanal[1].nyala or scope("CH2"); lanjut()
a = ukur(1); foto("m3"); lanjut(f"{a:.2g}"); lanjut("22 uF", "salah"); lanjut("470 uF"); L.o.kanal[1].kopling = "AC"; lanjut("0.3", "")
while L.o.kanal[1].volt_div > 0.11: S.putar("volt2", 1)
tunggu(120); foto("m4"); lanjut(f"{L.o.ukur(1)['Vpp'] * 1000:.0f} mV"); meter("merah", "B2"); meter("hitam", "-1"); lanjut(f"{baca():.1f}"); cek("selesai adaptor", h.tombol_pdf.isVisible(), T(h.umpan)); h.simpan_pdf("lap_adaptor.pdf")
# Penguat
mulai("penguat"); psu("CH1 F1 9 F1 F2 2 0 F2 OUT1"); lanjut(f"{L.psu.kanal[1].arus * 1000:.1f} mA"); meter("merah", "A4"); meter("hitam", "-4"); lanjut(f"{baca():.1f}")
sfg("1 kHz"); ampl(0.4); lanjut(); probe(1, "A6"); L.o.kanal[1].nyala or scope("CH2"); a = ukur(1) / ukur(0); lanjut(f"{a:.1f}"); w.tombol_lihat["sfg"].click(); lanjut("3", "")
for v in (1, 1.5, 2, 2.5, 3, 3.5): ampl(v); tunggu(20)
b = ukur(1); foto("m5"); lanjut(f"{b:.1f}"); lanjut(mau=""); h.pengeras.dengar(0); lanjut(mau=""); h.pengeras.dengar(1); lanjut(); cek("selesai penguat", h.tombol_pdf.isVisible(), T(h.umpan)); h.simpan_pdf("lap_penguat.pdf")
# Tapis
mulai("tapis"); lanjut("2,1 kHz"); sfg("1 0 0 Hz"); ampl(6); lanjut(); probe(1, "B2"); L.o.kanal[1].nyala or scope("CH2"); lanjut(); lanjut("2 kHz", ""); k = H["kurva"]; cek("ke kurva", w.kunci == "kurva")
for f in ("1 0 0 Hz", "2 0 0 Hz", "5 0 0 Hz", "1 kHz", "2 kHz", "5 kHz", "1 0 kHz", "2 . 1 kHz"):
    sfg(f); S.tekan("Autoset"); tunggu(120); k._rekam(); cek("rekam " + f, not k.umpan.isVisible() and f"{len(k.kurva.titik)}" , T(k.umpan)); foto("m6") if f == "1 0 kHz" else 0
s = k.kurva.saran(); print("saran", s, T(k.arahan)); k.tombol_teori.click(); tunggu(50); foto("m7"); print(T(k.ringkas))
w.pilih("proyek"); lanjut(f"{L.kurva.batas()[0][0]:.0f} Hz"); cek("selesai tapis", h.tombol_pdf.isVisible(), T(h.umpan)); h.simpan_pdf("lap_tapis.pdf")
# Radio
mulai("radio"); sfg("2 0 kHz"); ampl(12); lanjut(); sfg("SHIFT ."); F.tarik_kenop("span"); F.atur_kenop("span", 0.6); L.tuntaskan(); lanjut()
S.tekan("Autoset"); lanjut("400", "")
while L.o.waktu_div < 4.9e-4: S.putar("waktu", -1)
tunggu(150); foto("m8"); lanjut("400 Hz"); probe(1, "B2"); L.o.kanal[1].nyala or scope("CH2"); lh.atur_am(L.o)
while L.o.kanal[1].volt_div > 1.1: S.putar("volt2", 1)
L.o._ubah(); tunggu(150); foto("m9"); lanjut(f"{L.o.ukur(1)['Vpp']:.1f}"); L.o.kanal[1].kopling = "AC"
while L.o.kanal[1].volt_div > 0.06: S.putar("volt2", 1)
tunggu(150); foto("m10"); print("2,2uF", L.o.ukur(1)["Vpp"], proyek._vpp(L, "B2")); lanjut(f"{L.o.ukur(1)['Vpp'] * 1000:.0f} mV"); h.pengeras.dengar(1); lanjut(); cek("selesai radio", h.tombol_pdf.isVisible(), T(h.umpan)); h.simpan_pdf("lap_radio.pdf")
print(hasil, len(errs), sorted(w.kemajuan.data["proyek"]))
