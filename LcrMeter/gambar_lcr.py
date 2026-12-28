"""Menggambar DE-5000, kabel jepit TL-21, komponen, dan kotak komponennya.

Letak panel dan isi layarnya diukur dari gambar di buku petunjuk DE-5000.
"""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap,
                         QPolygonF, QRadialGradient)

import tema
from de5000 import TOLERANSI
from kuas import bayangan, bulat, gradasi, lingkaran, tekstur, tulis

LEBAR, TINGGI = 930, 690


def _x(x):
    """Dari piksel gambar buku petunjuk ke satuan meja."""
    return 36 + (x - 87) * 1.154


def _y(y):
    return 12 + (y - 107) * 1.149


BODI = QRectF(36, 12, 330, 664)
MUKA = QRectF(_x(118), _y(130), _x(343) - _x(118), _y(662) - _y(130))
LAYAR = QRectF(_x(139), _y(158), _x(324) - _x(139), _y(286) - _y(158))
_BATAS_KUNING = _y(300)
_KOLOM = (_x(170), _x(231), _x(293))
# Tombol: nama -> (x, y, tulisan di atasnya).
TOMBOL = {"POWER": (_KOLOM[0], _y(334), "POWER")}
for _baris, _isi in ((377, (("LCR", "LCR AUTO"), ("FREQ", "FREQ"), ("LAMPU", ""))),
                     (420, (("SORTING", "SORTING"), ("PC", "PC ▲"), ("CAL", "CAL"))),
                     (463, (("DQ", "D/Q/ESR/θ"), ("SETUP", "SETUP"), ("SERPAL", "SER/PAL"))),
                     (507, (("ENTER", "ENTER"), ("REL", "REL %"), ("HOLD", "HOLD")))):
    for _kx, (_nama, _tulis) in zip(_KOLOM, _isi):
        TOMBOL[_nama] = (_kx, _y(_baris), _tulis)
UKURAN_TOMBOL = (48, 25)
SLOT = QRectF(_x(146), _y(553), _x(317) - _x(146), 11)
JACK = {"GUARD": (_x(173), _y(620)), "-": (_x(231), _y(620)), "+": (_x(290), _y(620))}
TL21 = QRectF(_x(200), SLOT.center().y() - 19, 138, 38)

PUSAT, SKALA = QPointF(652, 262), 1.3                    # komponen yang sedang diukur
_UJUNG = 82, 66                                          # ujung kakinya dari pusat komponen
KAKI = {"a": (PUSAT.x() - _UJUNG[0] * SKALA, PUSAT.y() + _UJUNG[1] * SKALA),
        "b": (PUSAT.x() + _UJUNG[0] * SKALA, PUSAT.y() + _UJUNG[1] * SKALA)}
BUKA = {"merah": (478, 440), "hitam": (838, 440)}        # jepitan yang tidak dipasang
SATU = {"merah": (640, 440), "hitam": (664, 440)}        # kedua jepitan disatukan
PIL = {"lepas": QRectF(596, 636, 100, 34), "satukan": QRectF(702, 636, 100, 34),
       "pasang": QRectF(808, 636, 100, 34)}
TULISAN_PIL = {"lepas": "Lepas", "satukan": "Satukan", "pasang": "Pasang"}
KOSONGKAN = QRectF(702, 592, 206, 34)
RAK = QRectF(398, 20, 510, 112)
TINTA = QColor("#1a211d")

BAGIAN = {
    "layar": LAYAR.adjusted(74, LAYAR.height() * 0.4, 0, -14),
    "layar2": LAYAR.adjusted(88, 0, 0, -LAYAR.height() * 0.61),
    "SLOT": SLOT.adjusted(-6, -8, 6, 8),
}


def letak_bagian(nama):
    if nama in BAGIAN:
        return BAGIAN[nama]
    if nama[:4] == "JACK":
        x, y = JACK[nama[4:]]
        return QRectF(x - 22, y - 22, 44, 44)
    x, y, _ = TOMBOL[nama]
    lebar, tinggi = UKURAN_TOMBOL
    return QRectF(x - lebar / 2, y - tinggi / 2, lebar, tinggi)


def rak_di(i):
    """Kotak ke-i di kotak komponen (enam sekat)."""
    return QRectF(RAK.x() + 7 + i * 83, RAK.y() + 8, 81, RAK.height() - 16)


def _ket(p, x, y, isi, ukuran, warna, rata="kiri", tebal=False):
    """Tulisan dengan garis dasar di y."""
    huruf = QFont("Arial")
    huruf.setPixelSize(max(1, round(ukuran * 4)))
    huruf.setBold(tebal)
    lebar = QFontMetricsF(huruf).horizontalAdvance(isi) / 4
    x -= {"kiri": 0, "tengah": lebar / 2, "kanan": lebar}[rata]
    jalur = QPainterPath()
    jalur.addText(0, 0, huruf, isi)
    p.save()
    p.translate(x, y)
    p.scale(0.25, 0.25)
    p.fillPath(jalur, QColor(warna))
    p.restore()
    return lebar


def _garis(warna, tebal):
    return QPen(QColor(warna), tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


# --- Badan alat ----------------------------------------------------------

def bodi(p):
    luar = bulat(BODI, 40)
    bayangan(p, luar, 5, 12, 20, 130)
    p.fillPath(luar, gradasi(BODI.left(), 0, BODI.right(), 0, "#4b5057", "#2f3338", "#33373d",
                             "#1f2226"))
    tekstur(p, luar, 0.5)
    p.setPen(QPen(QColor(255, 255, 255, 34), 2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(BODI.adjusted(5, 4, -5, -6), 36))
    for s in (0, 1):                                     # lekukan pegangan di kedua sisinya
        x = BODI.left() + 8 if s == 0 else BODI.right() - 15
        for i in range(9):
            p.fillPath(bulat(QRectF(x, 250 + i * 22, 7, 13), 3.5), QColor(0, 0, 0, 70))
    muka = bulat(MUKA, 17)
    p.fillPath(bulat(MUKA.adjusted(-4, -4, 4, 4), 20), QColor("#17191c"))
    p.fillPath(muka, gradasi(0, MUKA.top(), 0, MUKA.bottom(), "#ffd22b", "#f7bf0c", "#efb200"))
    atas = QPainterPath()
    atas.addRect(QRectF(MUKA.left() - 5, MUKA.top() - 5, MUKA.width() + 10,
                        _BATAS_KUNING - MUKA.top() + 5))
    gelap = bulat(MUKA.adjusted(-1, -1, 1, 1), 18).intersected(atas)
    p.fillPath(gelap, gradasi(0, MUKA.top(), 0, _BATAS_KUNING, "#3a3f45", "#23262a"))
    _ket(p, MUKA.left() + 15, MUKA.top() + 21, "DER EE", 14, "#f2f4f5", tebal=True)
    _ket(p, MUKA.right() - 14, MUKA.top() + 21, "LCR METER DE-5000", 11, "#f2f4f5", "kanan", True)
    p.fillPath(bulat(LAYAR.adjusted(-7, -6, 7, 6), 8), QColor("#0f1113"))
    for nama, (x, y, isi) in TOMBOL.items():
        if isi:
            tulis(p, x, y - 21, isi, 11.5, "#1c1d1f", True, 62 if nama == "DQ" else None)
    x, y, _ = TOMBOL["LAMPU"]
    p.setPen(_garis("#1c1d1f", 1.6))
    for i in range(8):
        a = i * math.pi / 4
        p.drawLine(QPointF(x + 4.2 * math.cos(a), y - 21 + 4.2 * math.sin(a)),
                   QPointF(x + 7 * math.cos(a), y - 21 + 7 * math.sin(a)))
    p.fillPath(lingkaran(QPointF(x, y - 21), 2.6), QColor("#1c1d1f"))
    lebar, _ = UKURAN_TOMBOL
    for nama, arah in (("DQ", (-1, 0)), ("SERPAL", (1, 0)), ("REL", (0, 1))):
        x, y, _ = TOMBOL[nama]
        cx, cy = x + arah[0] * (lebar / 2 + 9), y + arah[1] * 21
        dx, dy = arah
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1c1d1f"))
        p.drawPolygon(QPolygonF([QPointF(cx + 5 * dx, cy + 5 * dy),
                                 QPointF(cx - 3 * dx + 5 * dy, cy - 3 * dy + 5 * dx),
                                 QPointF(cx - 3 * dx - 5 * dy, cy - 3 * dy - 5 * dx)]))
    for x, isi in ((JACK["GUARD"][0], "GUARD"), (JACK["-"][0], "−"), (JACK["+"][0], "+")):
        tulis(p, x, _y(545), isi, 11.5 if isi == "GUARD" else 17, "#1c1d1f", True)
        tulis(p, x, _y(646), isi, 11.5 if isi == "GUARD" else 17, "#1c1d1f", True)
    p.fillPath(bulat(SLOT, 3), QColor("#15171a"))
    for i in range(3):
        kotak = QRectF(SLOT.left() + 5 + i * (SLOT.width() - 4) / 3, SLOT.top() + 3.5,
                       (SLOT.width() - 34) / 3, 4)
        p.fillPath(bulat(kotak, 2), gradasi(0, kotak.top(), 0, kotak.bottom(), "#6d747b", "#3c4147"))
    x = _x(149)
    p.setPen(_garis("#1c1d1f", 1.5))
    p.setBrush(Qt.NoBrush)
    p.drawPolygon(QPolygonF([QPointF(x - 8, _y(587)), QPointF(x + 8, _y(587)), QPointF(x, _y(574))]))
    tulis(p, x, _y(583), "!", 10, "#1c1d1f", True)
    _ket(p, x + 13, _y(585), "Discharge Capacitor Before Test", 10.5, "#1c1d1f", tebal=True)
    for nama, (x, y) in JACK.items():
        c = QPointF(x, y)
        bayangan(p, lingkaran(c, 19), 1, 2, 4, 110)
        p.fillPath(lingkaran(c, 19), QColor("#1b1d20"))
        p.fillPath(lingkaran(c, 14.5), gradasi(x - 12, y - 12, x + 12, y + 12,
                                               *(("#ef5350", "#a51f1f") if nama == "+" else
                                                 ("#4a5058", "#17191c"))))
        p.fillPath(lingkaran(c, 7.5), QColor("#0a0b0c"))
        p.setPen(QPen(QColor("#b9a24a"), 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, 6, 6)


def tombol(p, nama, ditekan=False):
    kotak = letak_bagian(nama)
    if ditekan:
        kotak = kotak.adjusted(1, 1.5, -1, 0.5)
    jalur = bulat(kotak, 6)
    p.fillPath(bulat(kotak.adjusted(-2.5, -2.5, 2.5, 3), 8), QColor(30, 26, 8, 120))
    warna = (("#ff8a50", "#ee5a24", "#c8410f") if nama == "POWER" else
             ("#a9aeb3", "#8c9298", "#6c7278"))
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(),
                              *(warna[::-1] if ditekan else warna)))
    p.setPen(QPen(QColor(255, 255, 255, 90), 1.2))
    p.drawLine(QPointF(kotak.left() + 6, kotak.top() + 1.6),
               QPointF(kotak.right() - 6, kotak.top() + 1.6))


def penunjuk(p, nama):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#e53935"), 4))
    p.drawPath(bulat(letak_bagian(nama).adjusted(-4, -4, 4, 4), 9))


# --- Layar ---------------------------------------------------------------

_RUAS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
         "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd", "O": "abcdef", "L": "fed",
         "-": "g", "P": "abefg", "E": "adefg", "n": "ceg", "S": "afgcd", "r": "eg", "t": "defg",
         "A": "abcefg", "F": "aefg", "I": "ef", " ": ""}


def _bentuk_ruas(l, t, tebal):
    """{ruas: bentuknya} untuk satu angka dengan sudut kiri atas di (0, 0)."""
    k, s = tebal / 2, 0.8

    def datar(y):
        return QPolygonF([QPointF(k + s, y), QPointF(tebal + s, y - k), QPointF(l - tebal - s, y - k),
                          QPointF(l - k - s, y), QPointF(l - tebal - s, y + k),
                          QPointF(tebal + s, y + k)])

    def tegak(x, a, b):
        return QPolygonF([QPointF(x, a + s), QPointF(x + k, a + k + s), QPointF(x + k, b - k - s),
                          QPointF(x, b - s), QPointF(x - k, b - k - s), QPointF(x - k, a + k + s)])

    m = t / 2
    return {"a": datar(k), "g": datar(m), "d": datar(t - k), "f": tegak(k, k, m),
            "e": tegak(k, m, t - k), "b": tegak(l - k, k, m), "c": tegak(l - k, m, t - k)}


# Layar digambar dalam ukuran gambar di buku petunjuk: 272 x 184.
LCD = (272.0, 184.0)
_BESAR = (_bentuk_ruas(28, 72, 7.6), 28, 72, 36.4)       # bentuk, lebar, tinggi, jarak
_KECIL = (_bentuk_ruas(22, 51, 5.8), 22, 51, 28.4)


def _angka(p, isi, ukuran, kanan, y):
    """Angka tujuh ruas rata kanan. Titiknya di antara dua angka."""
    bentuk, lebar, tinggi, jarak = ukuran
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(TINTA)
    x, titik = kanan, False
    for huruf in reversed(isi):
        if huruf == ".":
            titik = True
            continue
        x -= lebar
        p.save()
        p.translate(x, y)
        p.shear(-0.05, 0)
        if titik:
            p.drawEllipse(QPointF(lebar + (jarak - lebar) / 2, tinggi - 2.6), 2.9, 2.9)
            titik = False
        for r in _RUAS[huruf]:
            p.drawPolygon(bentuk[r])
        p.restore()
        x -= jarak - lebar
    p.restore()


def isi_layar(p, alat, bacaan, lulus=None, semua=False):
    """Layarnya. lulus: hasil sortir. semua: semua tanda menyala, saat baru dinyalakan."""
    mati = bacaan.kode == "off" and not semua
    terang = alat.terang and not mati
    p.save()
    jalur = bulat(LAYAR, 4)
    p.fillPath(jalur, gradasi(0, LAYAR.top(), 0, LAYAR.bottom(),
                              *(("#bfeccf", "#93d7ae") if terang else ("#c3cab9", "#a9b19f"))))
    p.setClipPath(jalur, Qt.IntersectClip)
    p.translate(LAYAR.topLeft())
    p.scale(LAYAR.width() / LCD[0], LAYAR.height() / LCD[1])
    if not mati:
        _tanda(p, alat, bacaan, lulus, semua)
    p.restore()
    p.setPen(Qt.NoPen)                                   # kilau kacanya
    p.setBrush(gradasi(LAYAR.left(), LAYAR.top(), LAYAR.right(), LAYAR.bottom(),
                       QColor(255, 255, 255, 54), QColor(255, 255, 255, 0), QColor(255, 255, 255, 14)))
    p.drawRect(LAYAR)


def _tanda(p, alat, b, lulus, semua):
    def t(x, y, isi, ukuran=13, syarat=True, rata="kiri"):
        if syarat or semua:
            _ket(p, x, y, isi, ukuran, TINTA, rata, True)

    sortir, cal = alat.sortir, b.kode == "cal"
    # Kiri atas: sortir, toleransi, frekuensi, dan baterai.
    t(7, 14, "Sorting", 11, bool(sortir))
    if sortir:
        t(7, 26, "Tol " + ("" if TOLERANSI[sortir["tol"]][0] == "-" else "±")
          + TOLERANSI[sortir["tol"]], 11)
    elif semua:
        t(7, 26, "Tol ±.1205%", 10)
    f = alat.frek
    nama = f"{f / 1000:g} kHz" if f >= 1000 else f"{f:g} Hz"
    t(7, 42, "120100kHz" if semua else nama, 11 if semua else 15,
      alat.mode != "DCR" and not cal)
    p.setPen(QPen(TINTA, 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(8, 48, 15, 8))
    p.fillRect(QRectF(23, 50, 2, 4), TINTA)
    for i in range(3):
        p.fillRect(QRectF(10.5 + i * 4, 50, 2.6, 4), TINTA)
    t(34, 56, "PC", 10, False)
    t(7, 71, "Auto", 14, not cal)
    t(40, 71, "Range", 9, False)
    t(7, 87, "LCR", 15, alat.mode == "AUTO" and not cal)
    t(46, 87, "Δ", 15, alat.acuan is not None)
    # Kiri bawah: yang sedang diukur.
    if semua:
        for y, isi in ((103, "Ls Lp"), (116, "Cs Cp"), (129, "Rs Rp"), (144, "DCR")):
            t(10, y, isi, 13)
    elif b.jenis:
        t(10, 122, "DCR" if b.jenis == "DCR" else b.jenis + b.susun, 17)
    # Tengah atas: HOLD, Cal, APO, dan arti layar kedua.
    t(73, 14, "HOLD", 11, alat.tahan is not None)
    t(73, 26, "Cal", 11, cal)
    t(91, 26, "APO", 9, not cal)
    if semua:
        for y, isi in ((40, "ESR"), (51, "RP"), (64, "DQθ")):
            t(80, y, isi, 12)
    else:
        t(84 if b.kedua in ("D", "Q", "θ") else 74, 58, b.kedua, 19 if b.kedua in "DQθ" else 14,
          b.kedua in ("D", "Q", "θ", "ESR", "RP"))
    # Angkanya.
    utama, satuan, kedua, satuan2 = b.angka, b.satuan, b.angka2, b.satuan2
    if semua:
        utama, kedua, satuan, satuan2 = "18888", "8888", "", ""
    elif cal:
        kedua = "OPEn" if alat.tahap == "buka" else "Srt "
        utama = {"OPEn": "----", "Srt": "----"}.get(b.angka, b.angka)
        utama = f"-{int(utama):02d}-" if utama.isdigit() else utama
    elif sortir and sortir["setel"]:
        utama = alat.angka_sortir() if sortir["setel"] == "nilai" else "tOL"
        satuan, kedua = sortir["batas"].satuan if sortir["setel"] == "nilai" else "", ""
    elif lulus is not None:
        utama, satuan = "PASS" if lulus else "FAIL", ""
        kedua, satuan2 = _empat(b.angka), b.satuan
    _angka(p, kedua, _KECIL, 226, 13)
    _angka(p, utama, _BESAR, 230, 78)
    if sortir and sortir["setel"] == "nilai":            # angka yang sedang diubah
        kiri = len(utama) - 1 - sortir["angka"] - ("." in utama[sortir["angka"]:])
        p.fillRect(QRectF(230 - 28 - kiri * 36.4, 153, 28, 3), TINTA)
    if semua:
        for x, y, isi in ((236, 36, "MkΩ"), (236, 49, "pnµF"), (236, 62, "%µH"), (236, 115, "MkΩ"),
                          (236, 128, "µmH"), (236, 141, "pnµF")):
            t(x, y, isi, 11)
    t(234, 60, satuan2, 15)
    t(234, 145, satuan, 17)
    _batang(p, 1.0 if semua else _isi_batang(b))


def _empat(angka):
    """Angka utama dipendekkan untuk layar kedua, yang hanya empat angka."""
    if len(angka.replace(".", "")) <= 4:
        return angka
    utuh, _, pecahan = angka.partition(".")
    desimal = max(0, 4 - len(utuh))
    return f"{float(angka):.{desimal}f}" if pecahan else angka[:4]


def _isi_batang(b):
    if b.kode == "ol":
        return 1.0
    return min(1.0, abs(b.nilai) / b.batas.penuh) if b.batas else 0.0


def _batang(p, isi):
    """Bar-graph 0 sampai 100% dari batas ukurnya."""
    x0, lebar = 20.0, 230.0
    for i in range(51):
        tinggi = 9 if i % 10 == 0 else 7 if i % 5 == 0 else 4.5
        x = x0 + lebar * i / 50
        p.fillRect(QRectF(x, 165 - tinggi, 1.3, tinggi), TINTA)
        if i / 50 <= isi and isi > 0:
            p.fillRect(QRectF(x, 162, 4.6 if i < 50 else 1.3, 3.6), TINTA)
    for i in range(6):
        _ket(p, x0 + lebar * i / 5, 177, f"{20 * i}" + ("%" if i == 5 else ""), 8.5, TINTA, "tengah",
             True)


# --- Kabel jepit ---------------------------------------------------------

def tl21(p):
    """Kotak kabel jepit yang menancap di soketnya."""
    jalur = bulat(TL21, 9)
    bayangan(p, jalur, 3, 6, 9, 150)
    p.fillPath(jalur, gradasi(0, TL21.top(), 0, TL21.bottom(), "#40464d", "#23272b", "#191c1f"))
    tekstur(p, jalur, 0.5)
    p.setPen(QPen(QColor(255, 255, 255, 50), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawPath(bulat(TL21.adjusted(2, 2, -2, -2), 8))
    tulis(p, TL21.center().x(), TL21.center().y(), "TL-21", 15, "#eef1f3", True)


def _awal_kabel(warna):
    return QPointF(TL21.right() - 3, TL21.center().y() + (-8 if warna == "merah" else 8))


def kabel(p, warna, pose):
    """Dari TL-21 ke jepitan. pose: ujung rahangnya."""
    awal, x, y = _awal_kabel(warna), *pose
    akhir = QPointF(x, y + 86)
    jalur = QPainterPath(awal)
    turun = 170 * min(1, max(0.25, (560 - y) / 200))
    jalur.cubicTo(awal + QPointF(90, 60 if warna == "merah" else 90), akhir + QPointF(0, turun),
                  akhir)
    isi = "#cf2a2f" if warna == "merah" else "#22262b"
    p.strokePath(jalur.translated(3, 7), _pena(QColor(0, 0, 0, 46), 8))
    p.strokePath(jalur, _pena(QColor(isi).darker(125), 8))
    p.strokePath(jalur.translated(-1, -0.8), _pena(QColor(isi), 5.4))
    p.strokePath(jalur.translated(-1.8, -1.6), _pena(QColor(255, 255, 255, 80), 1.5))


def _pena(warna, tebal):
    return QPen(warna, tebal, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def jepitan(p, warna, pose):
    """Jepit buaya tegak, rahangnya di atas."""
    p.save()
    p.translate(*pose)
    rahang = QPainterPath(QPointF(-3, -5))
    rahang.cubicTo(QPointF(-11, 6), QPointF(-10, 20), QPointF(-7, 32))
    rahang.lineTo(QPointF(7, 32))
    rahang.cubicTo(QPointF(10, 20), QPointF(11, 6), QPointF(3, -5))
    rahang.closeSubpath()
    p.fillPath(rahang.translated(2, 4), QColor(0, 0, 0, 50))
    p.fillPath(rahang, gradasi(-10, 0, 10, 0, "#8d959c", "#eef1f3", "#a9b1b7", "#6f777e"))
    p.setPen(QPen(QColor("#4e565d"), 1.4))
    p.drawLine(QPointF(0, -4), QPointF(0, 27))
    for i in range(4):
        p.drawLine(QPointF(-2.4, 1 + i * 4), QPointF(2.4, 3 + i * 4))
    badan = QPainterPath(QPointF(-9, 26))
    badan.cubicTo(QPointF(-15, 44), QPointF(-12, 74), QPointF(-6, 90))
    badan.lineTo(QPointF(6, 90))
    badan.cubicTo(QPointF(12, 74), QPointF(15, 44), QPointF(9, 26))
    badan.closeSubpath()
    warna = ("#ff6b63", "#d3262e", "#8f1319") if warna == "merah" else ("#666e76", "#2b3036", "#121518")
    p.fillPath(badan.translated(3, 5), QColor(0, 0, 0, 55))
    p.fillPath(badan, gradasi(-13, 0, 13, 0, *warna))
    p.setPen(QPen(QColor(255, 255, 255, 60), 1.4))
    for i in range(5):
        p.drawLine(QPointF(-7, 46 + i * 7), QPointF(7, 46 + i * 7))
    p.restore()


def titik_tempel(p, xy, pas):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#0b5cad" if pas else "#4f8fce"), 4 if pas else 2))
    p.drawEllipse(QPointF(*xy), 17, 17)


# --- Komponen ------------------------------------------------------------

_CINCIN = ("#1a1a1a", "#7a4a21", "#d22f27", "#ee7d1a", "#f3cf1d", "#2f9e44", "#2764c9", "#8a49b8",
           "#8c9196", "#f5f5f5")
_TOL = {5: "#c9a13a", 1: "#7a4a21", 10: "#c3c9ce"}


def cincin(nilai, tol=5):
    """Warna gelang kode empat gelang. Nilai dalam ohm, atau mikrohenry untuk induktor."""
    pangkat = math.floor(math.log10(nilai) + 1e-9) - 1
    dua = round(nilai / 10 ** pangkat)
    kali = _CINCIN[pangkat] if pangkat >= 0 else {-1: "#c9a13a", -2: "#c3c9ce"}[pangkat]
    return [_CINCIN[dua // 10], _CINCIN[dua % 10], kali, _TOL[tol]]


def _kaki(p, atas):
    """Kedua kakinya: dari badannya di (±atas[0], atas[1]) ke tempat jepitan."""
    for s in (-1, 1):
        jalur = QPainterPath(QPointF(s * atas[0], atas[1]))
        if atas[1] < 12:                                 # badan rebah: kakinya ke samping lalu turun
            jalur.lineTo(QPointF(s * (_UJUNG[0] - 12), atas[1]))
            jalur.quadTo(QPointF(s * _UJUNG[0], atas[1]), QPointF(s * _UJUNG[0], atas[1] + 12))
        else:
            jalur.cubicTo(QPointF(s * atas[0], atas[1] + 20), QPointF(s * _UJUNG[0], atas[1] + 2),
                          QPointF(s * _UJUNG[0], _UJUNG[1] - 14))
        jalur.lineTo(QPointF(s * _UJUNG[0], _UJUNG[1] + 9))
        p.strokePath(jalur.translated(2, 3), _pena(QColor(0, 0, 0, 50), 4))
        p.strokePath(jalur, _pena(QColor("#7f888f"), 4))
        p.strokePath(jalur.translated(-0.8, -0.6), _pena(QColor("#dfe5e9"), 1.8))


def _rebah(p, isi):
    """Resistor atau induktor aksial dengan gelang warna."""
    _kaki(p, (46, 0))
    jalur = QPainterPath()
    for x in (-38, 38):
        jalur.addRoundedRect(QRectF(x - 14, -20, 28, 40), 13, 13)
    badan = QPainterPath()
    badan.addRoundedRect(QRectF(-44, -15, 88, 30), 9, 9)
    jalur = jalur.united(badan)
    bayangan(p, jalur, 3, 7, 8, 130)
    warna = ("#f3e2bd", "#dfc48e", "#a98a55") if isi["rupa"] == "resistor" else ("#8fd0a5", "#4ba56c",
                                                                                "#26663f")
    p.fillPath(jalur, gradasi(0, -20, 0, 20, *warna))
    p.save()
    p.setClipPath(jalur, Qt.IntersectClip)
    for x, w in zip((-38, -15, 3, 37), cincin(isi["kode"], isi.get("tol", 5))):
        p.fillRect(QRectF(x - 4.5, -24, 9, 48), QColor(w))
    p.fillRect(QRectF(-60, -13, 120, 6), QColor(255, 255, 255, 80))
    p.restore()


def _kotak_film(p, isi):
    _kaki(p, (30, 24))
    kotak = QRectF(-44, -46, 88, 72)
    jalur = bulat(kotak, 6)
    bayangan(p, jalur, 3, 7, 8, 130)
    p.fillPath(jalur, gradasi(-44, -46, 44, 26, "#ef6a5a", "#c93a2e", "#94231a"))
    p.fillPath(bulat(kotak.adjusted(3, 3, -3, -46), 5), QColor(255, 255, 255, 40))
    tulis(p, 0, -16, isi["tulisan"], 24, "#fff4ee", True)
    tulis(p, 0, 9, isi.get("bawah", "100V"), 13, "#ffe3da", True)


def _keramik(p, isi):
    _kaki(p, (12, 22))
    c = QPointF(0, -8)
    jalur = lingkaran(c, 34)
    bayangan(p, jalur, 3, 7, 8, 130)
    warna = QRadialGradient(c - QPointF(10, 12), 52)
    for t, w in ((0, "#f1c27a"), (0.7, "#d99a45"), (1, "#a86c22")):
        warna.setColorAt(t, QColor(w))
    p.fillPath(jalur, warna)
    tulis(p, 0, -8, isi["tulisan"], 23, "#3a2408", True)


def _elko(p, isi):
    _kaki(p, (14, 40))
    kotak = QRectF(-31, -68, 62, 108)
    jalur = bulat(kotak, 8)
    bayangan(p, jalur, 4, 8, 9, 140)
    p.fillPath(jalur, gradasi(-31, 0, 31, 0, "#16324f", "#2f6ca6", "#234f7c", "#0f2338"))
    p.save()
    p.setClipPath(jalur, Qt.IntersectClip)
    p.fillRect(QRectF(14, -68, 13, 108), QColor("#cfdae4"))
    for y in (-42, -14, 14):
        p.fillRect(QRectF(17.5, y, 6, 2.6), QColor("#1a2c3f"))
    p.fillRect(QRectF(-31, -68, 62, 9), QColor("#c9d0d6"))
    p.restore()
    p.save()
    p.translate(-9, -12)
    p.rotate(-90)
    tulis(p, 0, -6, isi["tulisan"], 15, "#f3f7fa", True)
    tulis(p, 0, 11, isi.get("bawah", "25V"), 13, "#dfe8ef", True)
    p.restore()


def _drum(p, isi):
    _kaki(p, (14, 26))
    kotak = QRectF(-34, -44, 68, 72)
    jalur = bulat(kotak, 8)
    bayangan(p, jalur, 3, 7, 8, 140)
    p.fillPath(jalur, gradasi(-34, 0, 34, 0, "#2b2f33", "#5a6167", "#383d42", "#17191b"))
    atas = QPainterPath()
    atas.addEllipse(QPointF(0, -42), 34, 12)
    p.fillPath(atas, gradasi(-30, -52, 30, -32, "#7b838a", "#3b4045"))
    tulis(p, 0, -41, isi["tulisan"], 15, "#f4f6f7", True)


def _toroid(p, isi):
    _kaki(p, (24, 28))
    c = QPointF(0, -8)
    cincin_ = lingkaran(c, 44).subtracted(lingkaran(c, 19))
    bayangan(p, cincin_, 3, 7, 8, 140)
    p.fillPath(cincin_, gradasi(-44, -52, 44, 36, "#ffe27a", "#e8bd2a", "#a97f12"))
    for i in range(22):
        a = math.radians(118 + i * 360 / 22 * 0.92)
        d = QPointF(math.cos(a), math.sin(a))
        p.strokePath(_garis_lurus(c + d * 17, c + d * 46), _pena(QColor("#8a3d14"), 6))
        p.strokePath(_garis_lurus(c + d * 18, c + d * 45), _pena(QColor("#d9783a"), 3.4))


def _garis_lurus(a, b):
    jalur = QPainterPath(a)
    jalur.lineTo(b)
    return jalur


def _speaker(p, isi):
    _kaki(p, (30, 34))
    c = QPointF(0, -12)
    luar = lingkaran(c, 54)
    bayangan(p, luar, 4, 8, 9, 140)
    p.fillPath(luar, gradasi(-54, -66, 54, 42, "#9aa2a9", "#59616a", "#333a41"))
    corong = QRadialGradient(c, 47)
    for t, w in ((0, "#22262a"), (0.3, "#3a4046"), (0.32, "#15181b"), (0.9, "#2c3136"), (1, "#0f1214")):
        corong.setColorAt(t, QColor(w))
    p.fillPath(lingkaran(c, 47), corong)
    p.fillPath(lingkaran(c, 15), gradasi(-14, -26, 14, 4, "#5b636b", "#23282c"))
    p.fillPath(bulat(QRectF(-22, 14, 44, 19), 4), QColor("#e9edf0"))
    tulis(p, 0, 23.5, isi["tulisan"], 13, "#23282c", True)


def _trafo(p, isi):
    _kaki(p, (38, 30))
    inti = bulat(QRectF(-56, -58, 112, 88), 4)
    bayangan(p, inti, 4, 8, 9, 140)
    p.fillPath(inti, gradasi(-56, -58, 56, 30, "#a4acb3", "#6d757c", "#444b51"))
    p.setPen(QPen(QColor(0, 0, 0, 40), 1))
    for i in range(1, 11):
        p.drawLine(QPointF(-56, -58 + i * 8), QPointF(56, -58 + i * 8))
    gulung = bulat(QRectF(-34, -66, 68, 104), 7)
    p.fillPath(gulung, gradasi(-34, 0, 34, 0, "#c99c2f", "#f0cc62", "#b18420"))
    tulis(p, 0, -20, isi["tulisan"], 15, "#3d2c05", True)
    tulis(p, 0, 0, isi.get("bawah", ""), 12, "#3d2c05", True)


def _semen(p, isi):
    _kaki(p, (52, 0))
    kotak = QRectF(-54, -20, 108, 40)
    jalur = bulat(kotak, 3)
    bayangan(p, jalur, 3, 7, 8, 130)
    p.fillPath(jalur, gradasi(0, -20, 0, 20, "#fbfbf8", "#e2e2da", "#b9b9ae"))
    tulis(p, 0, 0, isi["tulisan"], 18, "#2a2d2f", True)


_RUPA = {"resistor": _rebah, "choke": _rebah, "film": _kotak_film, "keramik": _keramik, "elko": _elko,
         "drum": _drum, "toroid": _toroid, "speaker": _speaker, "trafo": _trafo, "semen": _semen}


def komponen(p, rupa, pusat=PUSAT, skala=SKALA):
    """rupa: {"rupa": nama, "tulisan": ..., "kode": ...}"""
    p.save()
    p.translate(pusat)
    p.scale(skala, skala)
    _RUPA[rupa["rupa"]](p, rupa)
    p.restore()


def percikan(p, kuat):
    """Kapasitor yang masih berisi dihubungkan ke alatnya."""
    p.save()
    p.setOpacity(min(1.0, kuat))
    for x, y in KAKI.values():
        for i in range(9):
            a = i * 2 * math.pi / 9 + kuat
            r = 14 + 20 * (1 - kuat) + 7 * (i % 3)
            p.strokePath(_garis_lurus(QPointF(x + 6 * math.cos(a), y + 6 * math.sin(a)),
                                      QPointF(x + r * math.cos(a), y + r * math.sin(a))),
                         _pena(QColor("#ffb300" if i % 2 else "#fff3c4"), 3))
    p.restore()


# --- Kotak komponen dan pilihan jepitan ----------------------------------

def nama_komponen(p, isi):
    tulis(p, PUSAT.x(), RAK.bottom() + 22, isi, 15, tema.warna("#25303a"), True)


def rak(p, isi, terpilih, lainnya=False):
    """lainnya: sekat terakhirnya menjadi tombol untuk melihat komponen berikutnya."""
    jalur = bulat(RAK, 10)
    bayangan(p, jalur, 3, 6, 9, 110)
    p.fillPath(jalur, gradasi(0, RAK.top(), 0, RAK.bottom(), "#3c6f9e", "#28527a"))
    for i in range(6):
        kotak = rak_di(i)
        p.fillPath(bulat(kotak, 6), gradasi(0, kotak.top(), 0, kotak.bottom(), "#dfe7ec", "#f7f9fa"))
        if i < len(isi):
            komponen(p, isi[i].rupa, QPointF(kotak.center().x(), kotak.center().y() + 1), 0.42)
            nama = isi[i].rupa.get("label")
            if nama:
                lebar = 11 + 7 * len(nama)
                p.fillPath(bulat(QRectF(kotak.left() + 4, kotak.top() + 4, lebar, 16), 5),
                           QColor("#28527a"))
                tulis(p, kotak.left() + 4 + lebar / 2, kotak.top() + 12, nama, 11.5, "#ffffff", True)
        elif lainnya and i == 5:
            tulis(p, kotak.center().x(), kotak.center().y() - 8, "►", 20, "#28527a", True)
            tulis(p, kotak.center().x(), kotak.center().y() + 18, "Lainnya", 13, "#28527a", True)
        if i == terpilih:
            p.setPen(QPen(QColor("#ff9800"), 3.5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(bulat(kotak.adjusted(-1, -1, 1, 1), 7))


def pil(p, kotak, isi, menyala, bisa=True, awas=False):
    jalur = bulat(kotak, kotak.height() / 2)
    bayangan(p, jalur, 1, 3, 5, 90)
    warna = "#c77700" if awas else "#0b5cad" if menyala else "#f6f8f9"
    p.fillPath(jalur, QColor(warna))
    p.setPen(QPen(QColor("#a5661a" if awas else "#0b5cad" if menyala else "#aeb9c1"), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawPath(jalur)
    tulis(p, kotak.center().x(), kotak.center().y(), isi, 15,
          "#ffffff" if menyala or awas else "#25303a" if bisa else "#9aa5ad", True)


def ikon(ukuran):
    """Badan kuning dengan layar hijau dan tiga jepitan."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    luar = bulat(QRectF(3, 3, 58, 58), 12)
    p.fillPath(luar, gradasi(3, 3, 61, 61, "#ffd63a", "#eeb000"))
    p.save()
    p.setClipPath(luar)
    p.fillRect(QRectF(3, 3, 58, 31), QColor("#2b2f34"))
    p.restore()
    p.fillPath(bulat(QRectF(10, 9, 44, 20), 3), QColor("#c3d2bd"))
    _ket(p, 51, 25.5, "LCR", 17, TINTA, "kanan", True)
    for i, w in enumerate(("#ee5a24", "#7b8187", "#7b8187")):
        p.fillPath(bulat(QRectF(11 + i * 15, 40, 12, 6.5), 2), QColor(w))
    for x, w in ((24, "#1b1d20"), (40, "#c62828")):
        p.fillPath(lingkaran(QPointF(x, 54), 4), QColor(w))
    p.end()
    return peta
