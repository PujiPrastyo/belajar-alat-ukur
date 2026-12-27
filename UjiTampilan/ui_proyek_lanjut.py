exec(open("dasar_lab.py", encoding="utf-8").read())
import yx360; h = H["proyek"]; m = L.layar_meter; M = L.meter_lab
def lanjut(jawab=None, mau="tepat"):
    n = h.nomor; x = h.langkah
    if jawab is not None: h.jawaban.setText(str(jawab).replace(".", ","))
    h.tombol.click(); st = h.umpan.property("status"); cek(f"{h.proyek.kunci} {n + 1} {mau or 'kurang'}", st == mau, (T(h.umpan), jawab)); pas = h.width() <= h.parentWidget().width() and h.minimumSizeHint().width() <= h.parentWidget().width(); cek(f"lebar {h.proyek.kunci} {n + 1}", pas or tunggu(80) or h.width() <= h.parentWidget().width())
    if mau == "tepat" and st == "tepat" and n + 1 < len(h.proyek.langkah): h.tombol.click(); cek("pindah", h.nomor == n + 1)
def mulai(k): w.pilih("proyek"); h.tutup() if h.proyek else None; h.tombol_proyek[k].click(); cek("mulai " + k, h.kerja.isVisible() and h.nomor == 0)
def batas(nama):
    menu = m.buat_menu(); semua = [a for a in menu.actions()] + [a for z in menu.actions() if z.menu() for a in z.menu().actions()]; next(a for a in semua if a.text().replace("● ", "") == nama).trigger(); L.tuntaskan(); tunggu(30)
def ukur(i, apa="Vpp"): S.tekan("Autoset"); tunggu(150); return L.o.ukur(i)[apa]
def pot(arah, n):
    i, b = next((i, b) for i, b in enumerate(L.r.papan.bagian) if b.jenis == "V"); x, y = gb.tengah(L.r.papan, i)
    for _ in range(n): roda(S, x, y, arah)
    L.tuntaskan(); tunggu(30)
q = sys.argv[1] if len(sys.argv) > 1 else "semua"
if q in ("opamp", "semua"):
    mulai("opamp"); lanjut(mau=""); psu("CH1 F1 1 2 F1 F2 5 0 F2"); psu("OUT1"); lanjut(mau=""); cek("minta CH2", "CH2" in T(h.umpan), T(h.umpan)); psu("CH2 F1 1 2 F1 F2 5 0 F2"); psu("OUT2"); L.tuntaskan(); lanjut()
    siapkan = __import__("setelan").siapkan_sfg; siapkan(L.sfg, vpp=1.0); L.hitung(); lanjut(); lanjut("9", "salah"); lanjut("10 kali"); probe(0, "GEN"); probe(1, "B4"); S.tekan("CH2"); foto("z1"); lanjut(f"{ukur(1):.1f}")
    lanjut("9k", "salah"); lanjut("3,9k"); lanjut("5", ""); cek("masih utuh", "utuh" in T(h.umpan), T(h.umpan)); siapkan(L.sfg, vpp=8.0); L.hitung(); foto("z2"); lanjut("5", "salah"); lanjut(f"{max(L.r.tegangan('B4')):.1f}"); cek("selesai opamp", "opamp" in w.kemajuan.data["proyek"], T(h.umpan)); h.simpan_pdf("lap_opamp.pdf"); print(T(h.umpan))
if q in ("kedip", "semua"):
    mulai("kedip"); psu("CH1 F1 9 F1 F2 5 0 F2"); psu("OUT1"); L.tuntaskan(); lanjut(); lanjut("2", "salah"); lanjut("1,01"); lanjut("1", ""); probe(0, "C4"); probe(1, "C2"); S.tekan("CH2"); foto("z3"); lanjut("1,02 s"); lanjut("9", "salah"); lanjut("6"); lanjut("100n", "salah"); lanjut("1u"); lanjut("9,8"); cek("selesai kedip", "kedip" in w.kemajuan.data["proyek"], T(h.umpan)); print(T(h.umpan))
if q in ("pwm", "semua"):
    mulai("pwm"); psu("CH1 F1 9 F1 F2 5 0 F2"); psu("OUT1"); L.tuntaskan(); lanjut(); probe(0, "C4"); lanjut(f"{1 / L.r.hasil.waktu[-1]:.0f}"); lanjut(mau=""); cek("minta putar", "Duty cycle" in T(h.umpan), T(h.umpan)); pot(-1, 7); foto("z4"); lanjut()
    lanjut("2 mA", ""); cek("minta kabel", "merah ke B7" in T(h.umpan), T(h.umpan)); meter("merah", "B7"); meter("hitam", "A7"); L.tuntaskan(); lanjut("2 mA", ""); cek("minta DCA", "DCA" in T(h.umpan), T(h.umpan)); batas("DCA 2,5m"); lanjut("2 mA", "" if m.bacaan.kode == "lebih" else "salah"); print("di 2,5m", m.bacaan); batas("DCA 25m"); tunggu(400); foto("z5"); a = m.bacaan.nilai; lanjut(f"{a * 1000:.1f} mA")
    pot(1, 16); tunggu(300); foto("z6"); lanjut(f"{m.bacaan.nilai * 1000:.0f} mA"); cek("selesai pwm", "pwm" in w.kemajuan.data["proyek"], T(h.umpan)); print(T(h.umpan))
if q in ("regulator", "semua"):
    mulai("regulator"); psu("CH1 F1 1 2 F1 F2 2 0 0 F2"); psu("OUT1"); L.tuntaskan(); lanjut(); meter("merah", "B2"); meter("hitam", "-2"); batas("DCV 2,5"); lanjut("5", ""); cek("mentok", "mentok" in T(h.umpan), T(h.umpan)); batas("DCV 10"); tunggu(300); lanjut(f"{m.bacaan.nilai:.1f}"); meter("merah", "B4"); L.tuntaskan(); tunggu(30); lanjut(f"{m.bacaan.nilai:.2f}")
    lanjut("4,9", ""); w.tombol_lihat["psu"].click(); psu("CH1 F1 1 5 F1"); L.tuntaskan(); w.tombol_lihat["papan"].click(); tunggu(30); lanjut(f"{m.bacaan.nilai:.2f}"); meter("hitam", "B5"); batas("DCA 0,25"); tunggu(400); foto("z7"); lanjut(f"{m.bacaan.nilai * 1000:.0f} mA"); lanjut("0,1", "salah"); lanjut("0,49"); cek("selesai regulator", "regulator" in w.kemajuan.data["proyek"], T(h.umpan)); print(T(h.umpan))
h.tutup(); tunggu(80); foto("z8"); print(q, hasil[:2], len(errs))
