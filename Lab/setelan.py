"""Menyetel SFG-2110 dan GPP-4323 dari kode, dan menyimpan setelannya bersama rakitan."""

_SFG = ("bentuk", "f", "duty", "ttl", "redam", "modus", "ext", "ampl", "ampl_tarik", "offset",
        "offset_tarik", "span", "span_tarik", "waktu", "am_dalam", "fm_simpang")


def siapkan_sfg(s, bentuk="sinus", frek=1000.0, vpp=1.0, offset=0.0, modus="", dalam=0.0):
    s.nyala = True
    s.awal()
    s.bentuk, s.f, s.modus = bentuk, round(frek * 10), modus
    s.redam, s.ampl_tarik = vpp < 0.399, False      # paling kecil 0,4 Vpp tanpa -20 dB
    s.atur("ampl", (vpp / (2 if s.redam else 20) - 0.02) / 0.98)
    s.offset_tarik = bool(offset)
    s.atur("offset", offset / 10)
    s.span_tarik = modus == "am"
    if dalam:
        s.atur("span", dalam)


def siapkan_psu(p, volt=0.0, batas=0.1, keluar=False, lain=None):
    """CH1 menurut permintaan. lain: {kanal: volt} yang juga menyala. Kanal lainnya mati."""
    p.nyala, p.rangkai, p.menu, p.pesan = True, "", "utama", ""
    p.lanjut.henti_semua()
    for n, k in p.kanal.items():
        v = volt if n == 1 else (lain or {}).get(n, 0.0)
        k.load = k.ovp_nyala = k.ocp_nyala = False
        p.setel(n, "v", v)
        p.setel(n, "i", batas)
        k.keluar, k.trip = keluar if n == 1 else bool(v), ""


def potret(s, p):
    k = p.kanal[1]
    return {"sfg": {n: getattr(s, n) for n in _SFG}, "psu": [k.v, k.i, k.keluar],
            "rangkai": p.rangkai,
            "kanal_lain": {str(n): [p.kanal[n].v, p.kanal[n].i, p.kanal[n].keluar]
                           for n in (2, 3, 4)}}


def pulihkan(isi, s, p):
    """Memakai setelan dari potret(). ValueError jika isinya tidak masuk akal."""
    try:
        v, i, keluar = isi["psu"]
        baru = {n: type(getattr(s, n))(isi["sfg"][n]) for n in _SFG}
        v, i = float(v), float(i)
        lain = {int(n): (float(a), float(b), bool(c))
                for n, (a, b, c) in isi.get("kanal_lain", {}).items()}
        rangkai = isi.get("rangkai", "")
    except (KeyError, TypeError) as e:
        raise ValueError(isi) from e
    if baru["bentuk"] not in ("sinus", "kotak", "segitiga") or baru["modus"] not in (
            "", "sweep", "am", "fm") or rangkai not in ("", "SER", "PAR") or not (
            set(lain) <= {2, 3, 4}) or not (20 <= baru["duty"] <= 80 and baru["f"] >= 1):
        raise ValueError(isi)
    s.nyala = True
    s.awal()
    for n, x in baru.items():
        setattr(s, n, x)
    s._ubah()
    siapkan_psu(p, v, i, bool(keluar))
    p.rangkai = rangkai
    for n, (v, i, keluar) in lain.items():
        p.setel(n, "v", v)
        p.setel(n, "i", i)
        p.kanal[n].keluar = keluar
