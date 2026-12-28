"""Menggambar papan rakit: lubang, komponen, kabel, rel, pembangkit, dan arusnya."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainterPath, QPen, QPolygonF, QRadialGradient

import satuan
from kuas import bayangan, bulat, gradasi, lingkaran, teks, tekstur
from rangkaian import JENIS, KAKI, LUBANG, _rel
from tata_papan import (GEN, NOMOR_KAKI, REL, UKURAN, bagian_di, di_garis,  # noqa: F401
                        di_kisi, ke_garis, kotak_badan, letak, panjang, putar, tata, tengah)
from tata_papan import KAKI as LETAK_KAKI
from tata_papan import KOLOM, X as _X, Y as _Y  # noqa: F401

PAPAN = QRectF(24, 460, 882, 222)
LAMBAT = 25.0                    # LED di bawah frekuensi ini digambar berkedip, Hz
WARNA_CINCIN = ("#1b1b1b", "#7a4a21", "#c8281e", "#e2761b", "#e6c51d", "#2f8f3c", "#2a5fc4",
                "#7c3fa6", "#8a8f94", "#f2f2f2")
_KABEL = ("#2f7fd0", "#2f9e55", "#d98a1c", "#8a55c4", "#c2459a", "#1f9a9a")
_KAWAT = "#7f888e"               # sambungan yang bukan rel
_BULAT = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
_TULISAN = {"Q": "NPN", "P": "PNP", "M": "MOS", "U": "LM358", "T": "NE555"}
_tengah = tengah


def titik_probe():
    """Letak ujung probe untuk tiap titik di Rakitan.titik."""
    return tuple((x, y - 8) for x, y in (
        letak(n) for n in (*LUBANG, "GEN", "+V", "SV", "NV")))


def lubang_di(x, y):
    """Nama lubang di bawah mouse, atau None."""
    semua = [*LUBANG, "GEN", *(f"{r}{k}" for r in REL for k in _X)]
    dekat = min(semua, key=lambda n: math.dist(letak(n), (x, y)))
    return dekat if math.dist(letak(dekat), (x, y)) < 15 else None


# --- Sambungan -----------------------------------------------------------

def _akar(r, nama):
    return r.hitungan.akar(_rel(nama))


def jaring_di(r, x, y):
    """Sambungan (kumpulan titik yang terhubung) di bawah mouse, atau None."""
    nama = lubang_di(x, y)
    if nama:
        return _akar(r, nama)
    t = tata(r.papan)
    dekat = [(ke_garis(g, x, y), k) for (_, kaki), d in zip(t.kunci, t.jalur)
             for k, g in zip(kaki, d)]
    jarak, nama = min(dekat, default=(99, None))
    return _akar(r, nama) if jarak < 6 else None


def kaki_di(r, x, y):
    """(nomor komponen, nomor kaki) yang ujungnya di bawah mouse, atau None."""
    t = tata(r.papan)
    for i, (jenis, kaki) in enumerate(t.kunci):
        if t.pusat[i] and jenis in KAKI:
            for n, g in enumerate(t.jalur[i]):
                if math.dist(g[-1], (x, y)) < 6:
                    return i, n
    return None


def nama_kaki(r, i, n):
    """'LM358 kaki 3: masukan +'"""
    b = r.papan.bagian[i]
    nomor = f" kaki {NOMOR_KAKI[b.jenis][n]}" if b.jenis in NOMOR_KAKI else ""
    kaki = KAKI[b.jenis][n].split(" (")[0]
    return f"{_TULISAN.get(b.jenis, JENIS[b.jenis][0])}{nomor}: {kaki}"


def _halus(garis, jari=8.0):
    """Garis patah dengan belokan yang membulat."""
    jalur = QPainterPath(QPointF(*garis[0]))
    for a, b, c in zip(garis, garis[1:], garis[2:]):
        r = min(jari, math.dist(a, b) / 2, math.dist(b, c) / 2)
        p, q = _dari(b, a, r), _dari(b, c, r)
        jalur.lineTo(QPointF(*p))
        jalur.quadTo(QPointF(*b), QPointF(*q))
    jalur.lineTo(QPointF(*garis[-1]))
    return jalur


def _dari(a, b, jarak):
    d = math.dist(a, b) or 1
    return a[0] + (b[0] - a[0]) * jarak / d, a[1] + (b[1] - a[1]) * jarak / d


def _warna_jaring(r):
    """Akar sambungan -> warna relnya."""
    return {_akar(r, nama): REL[rel] for rel, nama in (
        ("N", "NV"), ("S", "SV"), ("+", "+V"), ("-", "GND"))}


# --- LED berkedip --------------------------------------------------------

def berkedip(r):
    """Nomor LED yang nyala-matinya cukup lambat untuk terlihat."""
    if r.frek >= LAMBAT:
        return ()
    return tuple(i for i, b in enumerate(r.papan.bagian)
                 if b.jenis == "L" and i not in r.rusak and max(r.arus_ingat(i)) > 1e-3
                 and min(r.arus_ingat(i)) < 0.6 * max(r.arus_ingat(i)))


def led_bergerak(p, r, terpilih, t):
    """Menggambar LED yang berkedip pada waktu t. LED lain sudah ada di lapisan papannya."""
    for i in berkedip(r):
        _badan(p, r, i, i == terpilih, t)


def daerah_led(r):
    """Kotak-kotak yang perlu digambar ulang setiap saat."""
    return [QRectF(x - 44, y - 44, 88, 88) for x, y in (tengah(r.papan, i) for i in berkedip(r))]


# --- Papan ---------------------------------------------------------------

def papan(p, r, pilih=(), terpilih=None):
    """pilih: lubang yang sudah diklik. terpilih: nomor komponen yang ditandai."""
    jalur = bulat(PAPAN, 12)
    bayangan(p, jalur, 5, 9, 14, 110)
    p.fillPath(jalur, gradasi(0, PAPAN.top(), 0, PAPAN.bottom(), "#fbfaf6", "#f1eee6", "#dfdbcf"))
    tekstur(p, jalur, 0.5)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 190), 1.2))
    p.drawPath(bulat(PAPAN.adjusted(1.5, 1.5, -1.5, -1.5), 11))
    for a, b in ((465, 509), (635, 679)):    # alur rel, sedikit lebih dalam dari papannya
        p.fillPath(bulat(QRectF(102, a, 790, b - a), 6), QColor(120, 112, 92, 20))
    for rel, warna in REL.items():
        y = _Y[rel]
        p.setPen(QPen(QColor(warna), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(108, y), QPointF(888, y))
    for k, x in _X.items():
        for baris in _Y:
            _lubang(p, x, _Y[baris])
        teks(p, x, 514, f"{k}", 9, "#a19d90")
    for baris in _Y:
        teks(p, 896, _Y[baris], baris.replace("-", "−"), 12, "#a19d90", tebal=True)
    for rel, volt, tanda in (("+", r.papan.catu, "+"), ("S", r.papan.catu_s, "+"), ("-", 0, ""),
                             ("N", r.papan.catu_n, "−")):
        isi = ("GND" if rel == "-" else "0 V" if volt < 5e-4 else
               tanda + satuan.tulis(volt, "V"))
        teks(p, 64, _Y[rel], isi, 13, REL[rel], tebal=True)
        if rel != "-":
            _lubang(p, *letak(rel + "V"))
    g = r.papan.g
    _pembangkit(p, getattr(r, "tulisan_gen", None) or (
        satuan.tulis(g.frek, "Hz"), f"{satuan.tulis(g.vpp, 'V')}pp"))
    _semua_kabel(p, r, terpilih)
    bergerak = berkedip(r)
    for i in range(len(r.papan.bagian)):
        if i not in bergerak and r.papan.bagian[i].jenis != "W":
            _badan(p, r, i, i == terpilih)
    p.setBrush(Qt.NoBrush)
    for nama in pilih:
        p.setPen(QPen(QColor("#e07a12"), 3))
        p.drawEllipse(QPointF(*letak(nama)), 11, 11)


def _lubang(p, x, y):
    p.fillPath(lingkaran(QPointF(x, y), 5.6), gradasi(x - 5, y - 5, x + 5, y + 5, "#b4b0a4",
                                                      "#f7f5ee"))
    p.fillPath(lingkaran(QPointF(x, y), 3.4), QColor("#2c2a25"))


def _pembangkit(p, isi):
    kotak = QRectF(32, 526, 72, 92)
    jalur = bulat(kotak, 8)
    bayangan(p, jalur, 2, 3, 6, 90)
    p.fillPath(jalur, gradasi(0, 526, 0, 618, "#46545f", "#303a42", "#222a30"))
    p.setPen(QPen(QColor(255, 255, 255, 40), 1))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(kotak.adjusted(1, 1, -1, -1), 7))
    x, y = GEN
    p.fillPath(lingkaran(QPointF(x, y), 11), gradasi(x - 8, y - 8, x + 8, y + 8, "#fff1c4",
                                                     "#c9973a", "#8a6018"))
    p.fillPath(lingkaran(QPointF(x, y), 7), gradasi(x - 5, y - 5, x + 5, y + 5, "#8a6018",
                                                    "#e9c56d"))
    p.fillPath(lingkaran(QPointF(x, y), 4), QColor("#2b2310"))
    teks(p, x, 544, "GEN", 13, "white", tebal=True)
    for y, baris in zip((594, 608), isi):
        teks(p, x, y, baris, 11, "#7ff0b8")


# --- Kabel ---------------------------------------------------------------

def _semua_kabel(p, r, terpilih):
    t, warna_rel = tata(r.papan), _warna_jaring(r)
    garis = []
    for i, (jenis, kaki) in enumerate(t.kunci):
        for nama, g in zip(kaki, t.jalur[i]):
            warna = warna_rel.get(_akar(r, nama))
            tebal = 2.8
            if jenis == "W":
                warna = warna or _KABEL[sum(map(ord, "".join(kaki))) % len(_KABEL)]
                tebal = 4.4
            if jenis not in KAKI or jenis in "DLZ":      # masuk sampai ke dalam badannya
                x, y = t.pusat[i][:2] if t.pusat[i] else g[-1]
                g = [*g, (g[-1][0] + (x - g[-1][0]) * 0.6, g[-1][1] + (y - g[-1][1]) * 0.6)]
            garis.append((_halus(g), warna or _KAWAT, tebal, i == terpilih, g))
    for jalur, _, tebal, _, _ in garis:
        p.strokePath(jalur.translated(1.4, 2.6), QPen(QColor(0, 0, 0, 38), tebal + 1.2, *_BULAT))
    for jalur, warna, tebal, dipilih, g in garis:
        if dipilih:
            p.strokePath(jalur, QPen(QColor("#ffb347"), tebal + 6, *_BULAT))
        p.strokePath(jalur, QPen(QColor(warna).darker(135), tebal, *_BULAT))
        p.strokePath(jalur, QPen(QColor(warna), tebal - 1.1, *_BULAT))
        p.strokePath(jalur.translated(-0.5, -0.6), QPen(QColor(255, 255, 255, 105), tebal * 0.24,
                                                        *_BULAT))
        ujung = (g[0], g[-1]) if tebal > 4 else (g[0],)
        for x, y in ujung:                   # kawatnya masuk ke lubang
            p.fillPath(lingkaran(QPointF(x, y), 4.2), gradasi(x - 3, y - 3, x + 3, y + 3, "#f2f4f5",
                                                              "#8a9298"))
            p.fillPath(lingkaran(QPointF(x, y), 1.7), QColor(warna).darker(150))


def sorot(p, r, jaring):
    """Menyalakan semua lubang dan kabel yang terhubung."""
    if jaring is None:
        return
    t = tata(r.papan)
    jalur = [_halus(g) for (_, kaki), d in zip(t.kunci, t.jalur) for nama, g in zip(kaki, d)
             if _akar(r, nama) == jaring]
    rel = [k for k, nama in (("+", "+V"), ("S", "SV"), ("N", "NV"), ("-", "GND"))
           if _akar(r, nama) == jaring]
    for k in rel:
        garis = QPainterPath(QPointF(108, _Y[k]))
        garis.lineTo(888, _Y[k])
        jalur.append(garis)
    p.setBrush(Qt.NoBrush)
    for lebar, a in ((11, 60), (6.5, 120)):
        for x in jalur:
            p.strokePath(x, QPen(QColor(255, 176, 32, a), lebar, *_BULAT))
    for x in jalur:
        p.strokePath(x, QPen(QColor("#fff0c2"), 1.8, *_BULAT))
    p.setPen(QPen(QColor(255, 160, 20, 230), 2))
    for nama in (*LUBANG, "GEN"):
        if _akar(r, nama) == jaring:
            p.drawEllipse(QPointF(*letak(nama)), 8.5, 8.5)


# --- Arus ----------------------------------------------------------------

JARAK_TITIK = 24.0
ARUS_TERKECIL = 2e-6
_LAMA_LAMBAT = 3.0                           # satu periode yang cepat ditampilkan selama ini, detik


def laju(ampere):
    """Kecepatan titik, piksel per detik. Berskala log supaya uA dan A sama-sama terlihat."""
    a = abs(ampere)
    if a < ARUS_TERKECIL:
        return 0.0
    return math.copysign(min(20 * math.log10(1 + a / 1.2e-5), 95.0), ampere)


def waktu_lambat(r, kini):
    """Saat dalam gelombangnya. Yang lebih cepat dari satu detik diperlambat."""
    lama = r.hasil.waktu[-1]
    return kini if lama >= 1 else kini % _LAMA_LAMBAT / _LAMA_LAMBAT * lama


class GerakArus:
    """Letak titik-titik arus di setiap kabel."""

    def __init__(self):
        self.r, self.fase, self.lalu = None, {}, None

    def maju(self, r, kini):
        """True jika ada titik yang bergerak. Tidak ada saat rusak, supaya kerusakannya dicari."""
        if r.rusak:
            ada, self.r, self.fase = bool(self.fase), r.hasil, {}
            return ada
        if r.hasil is not self.r:
            self.r, self.fase = r.hasil, {}
        dt = 0.0 if self.lalu is None else min(kini - self.lalu, 0.1)
        self.lalu = kini
        t, ada = waktu_lambat(r, kini), False
        for i, b in enumerate(r.papan.bagian):
            for n, ampere in enumerate(r.arus_kaki_saat(i, t)):
                v = laju(ampere)
                if v or (i, n) in self.fase:
                    self.fase[i, n] = (self.fase.get((i, n), 0.0) + v * dt) % JARAK_TITIK
                    ada = True
        return ada

    def gambar(self, p, r):
        if r.hasil is not self.r or not self.fase:
            return
        t, titik = tata(r.papan), []
        for (i, n), fase in self.fase.items():
            if i >= len(t.jalur) or n >= len(t.jalur[i]):
                continue
            garis = t.jalur[i][n]
            s, ujung = fase, panjang(garis)
            while s < ujung:
                titik.append(QPointF(*di_garis(garis, s)))
                s += JARAK_TITIK
        bentuk = QPolygonF(titik)
        for lebar, warna in ((6.6, QColor(70, 35, 0, 150)), (4.8, QColor("#ffb300")),
                             (2.0, QColor("#fff6d8"))):
            p.setPen(QPen(warna, lebar, Qt.SolidLine, Qt.RoundCap))
            p.drawPoints(bentuk)


# --- Tulisan -------------------------------------------------------------

def nilai_teks(b):
    """Tulisan nilai sebuah komponen, kosong jika tidak punya nilai."""
    satu = JENIS[b.jenis][1]
    return satuan.tulis(b.nilai, satu) if satu else ""


_simpanan_label = {}


def _letak_label(r):
    """[(tulisan, x, y)] di dekat komponennya, tanpa menutupi badan atau tulisan lain."""
    t = tata(r.papan)
    isi = tuple(nilai_teks(b) + (f" {b.posisi * 100:.0f}%" if b.jenis == "V" else "")
                for b in r.papan.bagian)
    kunci = t.kunci, t.letak, isi
    if kunci in _simpanan_label:
        return _simpanan_label[kunci]
    kotak = kotak_badan(r.papan)
    terisi, hasil = [k for k in kotak if k], []
    for teks_, k in zip(isi, kotak):
        if not teks_ or not k:
            continue
        lebar, (a, b, c, d) = 6.3 * len(teks_) + 8, k
        cx, cy = (a + c) / 2, (b + d) / 2
        calon = [(cx, b - 10), (cx, d + 10), (c + 4 + lebar / 2, cy), (a - 4 - lebar / 2, cy)]
        calon += [(cx + s * (c - a) / 2, y) for s in (-1, 1) for y in (b - 10, d + 10)]
        x, y = min(calon, key=lambda q: _biaya_label(q, lebar, terisi, t) + calon.index(q))
        terisi.append((x - lebar / 2, y - 8, x + lebar / 2, y + 8))
        hasil.append((teks_, x, y))
    if len(_simpanan_label) > 40:
        _simpanan_label.clear()
    _simpanan_label[kunci] = hasil
    return hasil


def _biaya_label(q, lebar, terisi, t):
    a, b, c, d = q[0] - lebar / 2, q[1] - 8, q[0] + lebar / 2, q[1] + 8
    biaya = 0.0 if a > 108 and c < 890 and b > 464 and d < 680 else 500.0
    for k in terisi:
        if a < k[2] + 1 and c > k[0] - 1 and b < k[3] + 1 and d > k[1] - 1:
            biaya += 120
    biaya += 5 * sum(a < x < c and b < y < d for x, y in t._titik)
    biaya += 14 * sum(a - 4 < x < c + 4 and b - 4 < y < d + 4 for x, y in (
        letak(n) for n in LUBANG))
    return biaya


def label(p, r):
    """Nilai semua komponen. Digambar paling atas, di atas probe."""
    for isi, x, y in _letak_label(r):
        lebar = 6.3 * len(isi) + 8
        kotak = bulat(QRectF(x - lebar / 2, y - 7.5, lebar, 15), 5)
        p.fillPath(kotak, QColor(255, 255, 255, 225))
        p.setPen(QPen(QColor(90, 84, 70, 60), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawPath(kotak)
        teks(p, x, y, isi, 11, "#23282c", tebal=True)


def petunjuk(p, x, y, isi):
    """Tulisan kecil di dekat mouse."""
    lebar = 6.5 * len(isi) + 18
    x = min(max(x, 30 + lebar / 2), 900 - lebar / 2)
    y = y - 24 if y > 500 else y + 26
    kotak = bulat(QRectF(x - lebar / 2, y - 11, lebar, 22), 6)
    p.fillPath(kotak.translated(1, 2), QColor(0, 0, 0, 60))
    p.fillPath(kotak, QColor("#22282d"))
    teks(p, x, y, isi, 12, "white")


# --- Badan komponen ------------------------------------------------------

def cincin(ohm):
    """Warna dua angka dan pengali, seperti gelang resistor."""
    pangkat = max(math.floor(math.log10(ohm)) - 1, -1)
    angka = round(ohm / 10 ** pangkat)
    if angka >= 100:
        angka, pangkat = 10, pangkat + 1
    emas = "#c9a227"
    return (WARNA_CINCIN[angka // 10], WARNA_CINCIN[angka % 10],
            WARNA_CINCIN[pangkat] if 0 <= pangkat <= 9 else emas)


def _badan(p, r, i, terpilih, t=None):
    b, (x, y, arah) = r.papan.bagian[i], tata(r.papan).pusat[i]
    p.save()
    p.translate(x, y)
    if b.jenis in LETAK_KAKI:
        {"U": _ic, "T": _ic, "V": _potensio}.get(b.jenis, _to92)(p, b, arah, terpilih)
    else:
        if arah % 2:
            p.rotate(90)
        if arah > 1:                         # dicerminkan, supaya cahayanya tetap dari atas
            p.scale(-1, 1)
        if b.jenis == "L":
            _led(p, arah, terpilih, r.arus_led(i, t))
        else:
            _BADAN[b.jenis](p, b, arah, terpilih)
    p.restore()


def _tandai(p, jalur, terpilih):
    if terpilih:
        p.strokePath(jalur, QPen(QColor("#ffb347"), 7, *_BULAT))


def _pudar(p, arah, jalur):
    """Bayangan yang selalu jatuh ke kanan bawah, juga untuk komponen yang tegak."""
    dx, dy = (3.5, -2) if arah % 2 else (2, 3.5)
    bayangan(p, jalur, -dx if arah > 1 else dx, dy, 6, 95)


def _kilap(p, x, y, lebar, tinggi, a=120):
    p.fillPath(bulat(QRectF(x, y, lebar, tinggi), tinggi / 2), QColor(255, 255, 255, a))


def _resistor(p, b, arah, terpilih):
    badan = QPainterPath()
    badan.moveTo(-17, -7.5)                  # menggembung di kedua ujungnya
    badan.cubicTo(-13, -7.5, -12, -5.6, -9, -5.6)
    badan.lineTo(9, -5.6)
    badan.cubicTo(12, -5.6, 13, -7.5, 17, -7.5)
    badan.cubicTo(23, -7.5, 23, 7.5, 17, 7.5)
    badan.cubicTo(13, 7.5, 12, 5.6, 9, 5.6)
    badan.lineTo(-9, 5.6)
    badan.cubicTo(-12, 5.6, -13, 7.5, -17, 7.5)
    badan.cubicTo(-23, 7.5, -23, -7.5, -17, -7.5)
    _tandai(p, badan, terpilih)
    _pudar(p, arah, badan)
    p.fillPath(badan, gradasi(0, -7.5, 0, 7.5, "#f6e7c4", "#e2c78f", "#a88a50"))
    p.save()
    p.setClipPath(badan, Qt.IntersectClip)
    for x, warna in zip((-17.5, -8, -1.5), cincin(b.nilai)):
        p.fillRect(QRectF(x, -8, 3.6, 16), QColor(warna))
    p.fillRect(QRectF(13, -8, 3.6, 16), QColor("#c9a227"))
    p.fillRect(QRectF(-23, 3.4, 46, 5), QColor(0, 0, 0, 34))
    p.restore()
    _kilap(p, -15, -5, 30, 2.2)


def _kapasitor(p, b, arah, terpilih):
    if b.nilai >= 1e-6:                      # elektrolit, kaki pertama positif
        badan = bulat(QRectF(-20, -10, 40, 20), 4)
        _tandai(p, badan, terpilih)
        _pudar(p, arah, badan)
        p.fillPath(badan, gradasi(0, -10, 0, 10, "#5d8dcf", "#2c5698", "#132c52"))
        p.fillPath(bulat(QRectF(-20, -10, 5, 20), 2.5), gradasi(0, -10, 0, 10, "#eef2f5", "#a9b3bb",
                                                               "#6d777f"))
        p.fillRect(QRectF(7, -10, 8, 20), gradasi(0, -10, 0, 10, "#eef3f8", "#c4cfda", "#8291a1"))
        p.setPen(QPen(QColor("#1d3f73"), 1.6, Qt.SolidLine, Qt.RoundCap))
        for y in (-4.5, 0.5, 5.5):
            p.drawLine(QPointF(9.3, y), QPointF(12.7, y))
        _kilap(p, -13, -7.6, 18, 2.4, 95)
        teks(p, -6, 1, "+", 12, "white", tebal=True)
        return
    badan = lingkaran(QPointF(0, 0), 11.5)
    _tandai(p, badan, terpilih)
    _pudar(p, arah, badan)
    p.fillPath(badan, gradasi(-9, -9, 9, 9, "#f7c77d", "#d18a2f", "#8f5913"))
    p.fillPath(lingkaran(QPointF(-3.6, -3.8), 3.6), QColor(255, 255, 255, 85))
    p.setPen(QPen(QColor(90, 50, 5, 120), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawPath(badan)


def _dioda(p, b, arah, terpilih):
    badan = bulat(QRectF(-17, -6.5, 34, 13), 4)
    _tandai(p, badan, terpilih)
    _pudar(p, arah, badan)
    warna = (("#f0a266", "#c4622a", "#74310c") if b.jenis == "Z" else
             ("#6a6e72", "#2b2e31", "#0f1112"))
    p.fillPath(badan, gradasi(0, -6.5, 0, 6.5, *warna))
    p.fillRect(QRectF(8, -6.5, 4.4, 13), gradasi(0, -6.5, 0, 6.5, "#ffffff", "#d9dee1", "#9ea6ab"))
    _kilap(p, -14, -4.6, 20, 1.9, 110)


def _induktor(p, b, arah, terpilih):
    badan = bulat(QRectF(-21, -8, 42, 16), 8)
    _tandai(p, badan, terpilih)
    _pudar(p, arah, badan)
    p.fillPath(badan, gradasi(0, -8, 0, 8, "#6a6058", "#39322c", "#1c1815"))
    for k in range(9):
        x = -14.4 + 3.6 * k
        p.setPen(QPen(QColor("#6b3a0c"), 3.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x - 0.6, -7.4), QPointF(x + 0.6, 7.4))
        p.setPen(QPen(QColor("#e39a4c"), 2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x - 0.6, -6.8), QPointF(x + 0.6, 6))
    _kilap(p, -14, -5.6, 28, 2, 120)


def _led(p, arah, terpilih, arus):
    terang = min(max(arus, 0.0) / 0.012, 1.0) ** 0.5
    if terang > 0.05:
        cahaya = QRadialGradient(QPointF(0, 0), 42)
        cahaya.setColorAt(0, QColor(255, 80, 50, round(215 * terang)))
        cahaya.setColorAt(0.45, QColor(255, 60, 30, round(90 * terang)))
        cahaya.setColorAt(1, QColor(255, 60, 30, 0))
        p.fillRect(QRectF(-42, -42, 84, 84), cahaya)
    badan = QPainterPath()                   # sisi katodanya datar
    badan.moveTo(9.5, -8)
    badan.arcTo(QRectF(-12.5, -12.5, 25, 25), 40, 280)
    badan.closeSubpath()
    _tandai(p, badan, terpilih)
    _pudar(p, arah, badan)
    padam, nyala = QColor("#a3231d"), QColor("#ff6a48")
    warna = QColor(*(round(x + (y - x) * terang) for x, y in zip(padam.getRgb()[:3],
                                                                 nyala.getRgb()[:3])))
    p.fillPath(badan, gradasi(-9, -9, 9, 9, warna.lighter(135).name(), warna.darker(120).name()))
    kubah = QRadialGradient(QPointF(-2.5, -3), 10)
    kubah.setColorAt(0, QColor(255, 235, 220, round(120 + 135 * terang)))
    kubah.setColorAt(1, QColor(255, 120, 90, 0))
    p.fillPath(lingkaran(QPointF(0, 0), 8.6), kubah)
    p.setPen(QPen(QColor(60, 0, 0, 90), 1))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(0, 0), 8.6, 8.6)


def _kaki_logam(p, x, y1, y2):
    p.fillRect(QRectF(x - 2.4, min(y1, y2), 4.8, abs(y2 - y1)), gradasi(
        x - 2.4, 0, x + 2.4, 0, "#f1f4f5", "#b3bbc0", "#777f85"))


def _to92(p, b, arah, terpilih):
    """Transistor kecil dilihat dari depan, dengan nama kakinya."""
    for dx, _ in LETAK_KAKI[b.jenis]:
        _kaki_logam(p, dx, 13 * arah, 21 * arah)
    badan = QPainterPath()
    badan.moveTo(-16, 14)
    badan.lineTo(-16, -7)
    badan.quadTo(-16, -15, -8, -15)
    badan.lineTo(8, -15)
    badan.quadTo(16, -15, 16, -7)
    badan.lineTo(16, 14)
    badan.closeSubpath()
    if arah < 0:
        badan = QPainterPath()
        badan.addRoundedRect(QRectF(-16, -14, 32, 29), 5, 5)
    _tandai(p, badan, terpilih)
    bayangan(p, badan, 2, 4, 6, 105)
    p.fillPath(badan, gradasi(-14, -14, 14, 14, "#5d6165", "#33363a", "#17191b"))
    p.setPen(QPen(QColor(255, 255, 255, 46), 1.2))
    p.drawLine(QPointF(-12, -13.4), QPointF(12, -13.4))
    teks(p, 0, -4 * arah, _TULISAN[b.jenis], 11, "white", tebal=True)
    for (dx, _), huruf in zip(LETAK_KAKI[b.jenis], "GDS" if b.jenis == "M" else "BCE"):
        teks(p, dx, 8 * arah, huruf, 10, "#ffcf7a", tebal=True)


def _ic(p, b, arah, terpilih):
    """IC delapan kaki. Titik di kiri bawah menandai kaki 1."""
    for k, dx in enumerate((-30, -10, 10, 30)):
        for tanda in (1, -1):
            _kaki_logam(p, dx, 13 * tanda, 21 * tanda)
    a, c = UKURAN[b.jenis]
    badan = bulat(QRectF(-a, -c, 2 * a, 2 * c), 3)
    _tandai(p, badan, terpilih)
    bayangan(p, badan, 2, 5, 7, 115)
    p.fillPath(badan, gradasi(0, -c, 0, c, "#53585d", "#2b2e32", "#141618"))
    p.setPen(QPen(QColor(255, 255, 255, 50), 1))
    p.drawLine(QPointF(-a + 3, -c + 1), QPointF(a - 3, -c + 1))
    takik = QPainterPath(QPointF(-a, -5))
    takik.arcTo(QRectF(-a - 5, -5, 10, 10), 90, -180)
    p.fillPath(takik, QColor("#0a0b0c"))
    p.fillPath(lingkaran(QPointF(-a + 9, 8.5), 2), QColor("#8d959b"))
    teks(p, 3, 0, _TULISAN[b.jenis], 11, "#eef1f3", tebal=True)
    for nomor, dx in zip((1, 2, 3, 4), (-30, -10, 10, 30)):
        teks(p, dx + (5 if nomor == 1 else 0), 9.5, str(nomor), 8, "#a9b1b7")
        teks(p, dx, -9, str(9 - nomor), 8, "#a9b1b7")


def _potensio(p, b, arah, terpilih):
    for dx in (-10, 0, 10):
        _kaki_logam(p, dx, 14 * arah, 21 * arah)
    badan = bulat(QRectF(-17, -17, 34, 34), 5)
    _tandai(p, badan, terpilih)
    bayangan(p, badan, 2, 4, 6, 100)
    p.fillPath(badan, gradasi(-14, -16, 14, 16, "#6f9fe0", "#2f62b0", "#1c4180"))
    p.setPen(QPen(QColor(255, 255, 255, 150), 1.2, Qt.SolidLine, Qt.RoundCap))
    for k in range(11):
        a = math.radians(-140 + 28 * k)
        p.drawLine(QPointF(13.4 * math.sin(a), -13.4 * math.cos(a)),
                   QPointF(15.4 * math.sin(a), -15.4 * math.cos(a)))
    p.fillPath(lingkaran(QPointF(0.6, 1.2), 12), QColor(0, 0, 0, 70))
    p.fillPath(lingkaran(QPointF(0, 0), 11.4), gradasi(-9, -9, 9, 9, "#ffffff", "#d5dbdf",
                                                       "#9aa3a9"))
    p.fillPath(lingkaran(QPointF(0, 0), 8.2), gradasi(8, 8, -8, -8, "#f7f9fa", "#c3cacf"))
    a = math.radians(-140 + 280 * b.posisi)
    p.setPen(QPen(QColor("#1c1e20"), 2.4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(2 * math.sin(a), -2 * math.cos(a)), QPointF(9.4 * math.sin(a),
                                                                   -9.4 * math.cos(a)))


_BADAN = {"R": _resistor, "C": _kapasitor, "D": _dioda, "Z": _dioda, "I": _induktor}
