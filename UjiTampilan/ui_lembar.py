exec(open("dasar_lab.py", encoding="utf-8").read())
import lembar, time; h = H["lembar"]; w.pilih("lembar"); tunggu(250); foto("m1"); T = lambda q: q.text()
for i, x in enumerate(lembar.DAFTAR):
    t = time.perf_counter(); h.buka(x); t = time.perf_counter() - t; tunggu(60); cek("buka " + x.kunci, h.width() <= h.parentWidget().width() and h.minimumSizeHint().width() <= h.parentWidget().width(), (h.minimumSizeHint().width(), h.parentWidget().width()))
    n = {k: v[0] for k, v in lembar._batas_wajar(x, {}).items()}
    for u in x.ukur: h.kolom[u.kunci].setText(satuan.tulis(n[u.kunci], u.satuan))
    t2 = time.perf_counter(); h.bandingkan(); t2 = time.perf_counter() - t2; cek("cocok " + x.kunci, h.banding.status == "tepat" and "Semuanya cocok" in T(h.umpan), T(h.umpan)); print(x.kunci, "buka %.1f s, banding %.1f s" % (t, t2))
    h.simpan_pdf(f"lk_{i}.pdf"); cek("pdf " + x.kunci, "Tersimpan" in T(h.umpan)); h.simpan_pdf(f"lh_{i}.pdf", True)
    if x.kunci in ("pembagi", "transistor"): tunggu(150); foto("m_" + x.kunci)
h.tutup(); tunggu(150); cek("semua ✓", all(T(t).startswith("✓") for t in h.tombol_lembar.values())); foto("m2")
h.buka(lembar.DAFTAR[0]); cek("isi kembali", T(h.kolom["v2"]) == "6,169 V" or "6,1" in T(h.kolom["v2"]), T(h.kolom["v2"])); h.kolom["v1"].setText("6,2"); h.kolom["v2"].setText("2,8"); h.bandingkan(); cek("tertukar", "tertukar" in T(h.umpan), T(h.umpan)); tunggu(60); foto("m3"); print(T(h.umpan))
for a, b, c in (("vs", "45", "0–50"), ("vs", "-9", "tertukar"), ("vs", "x", "tulis angka")):
    h.kolom[a].setText(b); [h.kolom[k].clear() for k in ("v1", "v2")]; h.bandingkan(); cek(b, c in T(h.umpan) + T(h.umpan_ukur["vs"]), (T(h.umpan), T(h.umpan_ukur["vs"])))
h.kolom["vs"].clear(); h.bandingkan(); cek("kosong", "sedikitnya satu" in T(h.umpan)); print(hasil[:2], len(errs))
