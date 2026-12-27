exec(open("dasar_lab.py", encoding="utf-8").read())
b = H["lab"]; w.pilih("lab"); b._buka(("contoh", "opamp")); tunggu(300)
def arah(x, y, n=8): 
    for _ in range(n): app.sendEvent(S, QMouseEvent(QEvent.MouseMove, P(S, x, y), Qt.NoButton, Qt.NoButton, Qt.NoModifier)); tunggu(45)
arah(452, 572); foto("p1"); cek("sorot keluaran", S._sorot is not None and S._pudar.get(1, 1) < 0.4, (S._sorot, S._pudar))
z = gb.tata(L.r.papan); i = next(n for n, q in enumerate(L.r.papan.bagian) if q.jenis == "U"); g = z.jalur[i][0][-1]; arah(*g); foto("p2"); cek("nama kaki", S._petunjuk and "masukan +" in S._petunjuk[2] and "kaki 3" in S._petunjuk[2], S._petunjuk)
S.leaveEvent(None); tunggu(500); cek("kembali jelas", S._pudar.get(1) == 1.0 and S._sorot is None, S._pudar)
import time as tt
for nama in ("opamp", "pwm", "penguat"):
    b._buka(("contoh", nama)); tunggu(100); a = tt.perf_counter(); n = 30
    for _ in range(n): S.repaint(QRectF(0, 330, 930, 360).toRect())
    print(nama, "satu gambar ulang", round((tt.perf_counter() - a) / n * 1000, 1), "ms; hitung", end=" "); a = tt.perf_counter(); [S.gerak_arus.maju(L.r, k * .04) for k in range(200)]; print(round((tt.perf_counter() - a) / 200 * 1000, 2), "ms")
b._buka(("contoh", "pwm")); tunggu(600); foto("p3"); print(hasil, len(errs))
