exec(open("dasar_lab.py", encoding="utf-8").read())
import yx360, time; from rangkaian import Papan, Bagian; from rakitan import _isi; from lab_halaman import pasang_papan; from setelan import siapkan_psu
m = L.layar_meter; M = L.meter_lab; b = H["lab"]; w.pilih("lab"); w.atur_tema(True); q = []
def papan(isi, volt, lim, merah, hitam): siapkan_psu(L.psu, volt, lim, keluar=volt > 0); pasang_papan(L, Papan(_isi(*isi)), (None, None), (merah, hitam), autoset=False); L.tuntaskan(); tunggu(20)
def pilih(nama):
    menu = m.buat_menu(); semua = [a for a in menu.actions()] + [a for z in menu.actions() if z.menu() for a in z.menu().actions()]; a = next(a for a in semua if a.text().replace("● ", "") == nama); a.trigger(); L.tuntaskan(); tunggu(500); m.grab(); q.append(nama); return m.bacaan
LED = (("R", "+2 A2", 470), ("L", "B2 -2", 0)); BAGI = (("R", "+2 B2", 1e5), ("R", "B2 -2", 1e5))
papan(BAGI, 9, 0.1, "B2", "-2"); cek("oto", abs(pilih("DCV otomatis").nilai - 4.5) < 0.02); cek("DCV 10", abs(pilih("DCV 10").nilai - 3.6) < 0.02, m.bacaan); cek("osiloskop ikut turun", abs(L.r.rata(L.r.titik.index("B2")) - 3.6) < 0.02)
cek("beban 50k", abs(pilih("DCV 2,5").nilai - 2.25) < 0.02, m.bacaan); L.pasang_meter("+2", "-2"); L.tuntaskan(); tunggu(300); cek("mentok", m.bacaan.kode == "lebih", m.bacaan); L.pasang_meter("-2", "B2"); L.tuntaskan(); cek("terbalik", pilih("DCV 10").kode == "terbalik")
papan(LED, 9, 0.1, None, None); nyala = lambda: abs(sum(L.r.arus(1)[0]) / len(L.r.arus(1)[0])); cek("LED mati tanpa meter", nyala() < 1e-6, nyala()); L.pasang_meter("A2", "B2"); cek("arus", abs(pilih("DCA 25m").nilai - 0.0147) < 3e-4, m.bacaan); cek("LED menyala lewat meter", nyala() > 0.014); foto("y1")
r = m.wheelEvent; app.sendEvent(m, QWheelEvent(QPointF(80, 60), QPointF(80, 60), QPoint(), QPoint(0, -120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)); L.tuntaskan(); cek("roda", M.batas.nama == "DCA 2,5m" and m.bacaan.kode == "lebih", M.batas)
catat = []; L.catatan.connect(catat.append); papan(BAGI, 9, 3.0, "+2", "-2"); cek("sekring putus", pilih("DCA 0,25").kode == "sekring" and not M.sekring, m.bacaan); cek("pesan", any("Sekring" in x for x in catat), catat); cek("rangkaian pulih", L.r.tambahan == [] and abs(max(L.r.tegangan("+2")) - 9) < 0.1)
cek("mati di semua batas", pilih("DCV otomatis").kode == "sekring"); L.pasang_meter("B2", "-2"); next(a for a in m.buat_menu().actions() if "sekring" in a.text()).trigger(); L.tuntaskan(); cek("sekring baru", M.sekring and abs(m.bacaan.nilai - 4.5) < 0.05, m.bacaan)
papan((("R", "B2 B4", 4700),), 0, 0.1, "B2", "B4"); cek("ohm", abs(pilih("Ω ×100").nilai - 4700) < 60, m.bacaan); pilih("Ω ×1k"); L.pasang_meter("B2", "B6"); L.tuntaskan(); cek("buka", pilih("Ω ×100").kode == "buka"); papan(BAGI, 9, 0.1, "B2", "-2"); cek("bertegangan", m.bacaan.kode == "tegangan", m.bacaan); pilih("Ω ×10"); pilih("ACV 10")
print(hasil[:2], len(errs), len(q))
