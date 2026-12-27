"""Gambar benda yang diukur, beserta letak titik sentuhnya."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainterPath, QPen, QPolygonF, QRadialGradient

import gambar_papan
import gambar_rangkaian
import tema
from gambar import (_KULIT, WARNA_GELANG, _bayangan, _bulat, _gradasi, _lingkaran, _tekstur,
                    _teks)
from gambar_rangkaian import _BULAT, _baterai_kecil, _kawat, _titik_uji

# Letak titik sentuh setiap benda pada bidang gambar.
TITIK = {
    "AA": {"-": (671, 232), "+": (873, 232)},
    "9V": {"-": (729, 286), "+": (801, 286)},
    "AKI": {"-": (692, 246), "+": (838, 246)},
    "CATU": {"-": (712, 238), "+": (818, 238)},
    "MISTERI": {"-": (715, 246), "+": (815, 246)},
    "TRAFO": {"-": (712, 246), "+": (818, 246)},
    "PLN": {"-": (737, 180), "+": (793, 180)},
    "RESISTOR": {"kiri": (660, 222), "kanan": (870, 222)},
    "ARUS": {"-": (715, 268), "+": (815, 268)},
    "DIODA": {"anoda": (660, 222), "katoda": (870, 222)},
    "LED": {"anoda": (729, 270), "katoda": (801, 270)},
    "KABEL": {"kiri": (668, 262), "kanan": (862, 262)},
    "KAPASITOR": {"-": (735, 270), "+": (795, 270)},
    "TRANSISTOR": {"E": (709, 268), "B": (765, 268), "C": (821, 268)},
    "AUDIO": {"-": (712, 246), "+": (818, 246)},
    "HFE": {"E": (709, 268), "B": (765, 268), "C": (821, 268), "JACK": (673, 135)},
    "RAKIT": gambar_papan.TITIK_PAPAN,
    "DIGITAL": {"-": (765, 420), "+": (820, 420)},
    **gambar_rangkaian.TITIK,
}


def benda(p, b, nyala=None, sorot=None):
    """Menggambar sebuah benda. nyala: {nama lampu: terang 0 sampai 1}."""
    if b.kunci == "RAKIT":
        gambar_papan.papan(p, b, nyala or {}, sorot)
        return
    if b.kunci == "DIGITAL":
        gambar_papan.digital(p, b)
        return
    if b.kunci in gambar_rangkaian.TITIK:
        gambar_rangkaian.rangkaian(p, b, nyala or {})
    elif b.kunci == "HFE":
        _transistor_hfe(p, b)
    elif b.kunci == "RESISTOR":
        _resistor(p, b.gelang)
    elif b.kunci in _BERTEKS:
        _BERTEKS[b.kunci](p, b.teks)
    else:
        _TANPA_TEKS[b.kunci](p)


def _baterai_aa(p, teks):
    badan = _bulat(QRectF(676, 204, 184, 56), 8)
    _bayangan(p, badan, 8, 13, 18, 120)
    logam = _gradasi(0, 218, 0, 246, "#f5f7f8", "#aeb5ba", "#6f767b")
    p.fillPath(_bulat(QRectF(858, 220, 14, 24), 3), logam)
    p.fillPath(_bulat(QRectF(671, 210, 12, 44), 3), logam)
    p.fillPath(badan, _gradasi(0, 204, 0, 260, "#4b5157", "#7d858c", "#2b2f33", "#131517"))
    kepala = QPainterPath()
    kepala.addRect(QRectF(806, 204, 44, 56))
    p.fillPath(kepala, _gradasi(0, 204, 0, 260, "#d68b3c", "#ffd08c", "#c4711f", "#7a4210"))
    _teks(p, 742, 226, "AA", 19, "white", tebal=True)
    _teks(p, 742, 246, teks, 13, "#e3e7ea")
    _teks(p, 828, 231, "+", 26, "#3a1f06", tebal=True)
    _teks(p, 692, 231, "−", 22, "white", tebal=True)


def _baterai_kotak(p, teks):
    badan = _bulat(QRectF(688, 74, 154, 198), 10)
    _bayangan(p, badan, 10, 16, 22, 130)
    for x, r in ((729, 15), (801, 11)):
        p.fillPath(_bulat(QRectF(x - r, 266, 2 * r, 20), 4),
                   _gradasi(x - r, 0, x + r, 0, "#8d9499", "#ffffff", "#9aa1a6", "#5d6469"))
    p.fillPath(badan, _gradasi(688, 0, 842, 0, "#17324f", "#3f78ad", "#24527c", "#0e2136"))
    pita = QPainterPath()
    pita.addRect(QRectF(688, 206, 154, 50))
    p.fillPath(pita, _gradasi(688, 0, 842, 0, "#8f979d", "#f4f6f7", "#b9c0c5", "#6b7277"))
    _teks(p, 765, 128, teks, 40, "white", tebal=True)
    _teks(p, 765, 164, "BATERAI", 13, "#cfe0ef", tebal=True)
    _teks(p, 729, 230, "−", 30, "#1c2226", tebal=True)
    _teks(p, 801, 230, "+", 30, "#b3261e", tebal=True)


def _aki(p, teks):
    badan = _bulat(QRectF(648, 84, 234, 188), 12)
    _bayangan(p, badan, 10, 18, 24, 140)
    for i in range(9, 0, -1):
        p.fillPath(badan.translated(i * 0.4, i), QColor("#0f1113"))
    p.fillPath(badan, _gradasi(648, 84, 882, 272, "#565c62", "#33383d", "#1d2023"))
    _tekstur(p, badan)
    p.fillPath(_bulat(QRectF(664, 98, 202, 72), 8),
               _gradasi(0, 98, 0, 170, "#2f7d4a", "#1d5a33"))
    _teks(p, 765, 124, "AKI MOBIL", 15, "#d9f2e1", tebal=True)
    _teks(p, 765, 150, teks, 22, "white", tebal=True)
    for i in range(6):
        pusat = QPointF(690 + i * 30, 192)
        p.fillPath(_lingkaran(pusat, 10), _gradasi(0, 182, 0, 202, "#6a7177", "#24282b"))
        p.fillPath(_lingkaran(pusat, 7), QColor("#3a4045"))
    for x, tanda, warna in ((692, "−", "#dfe4e8"), (838, "+", "#ff6b70")):
        pusat = QPointF(x, 240)
        _bayangan(p, _lingkaran(pusat, 17), 3, 4, 5, 90)
        kilau = QRadialGradient(QPointF(x - 5, 234), 24)
        kilau.setColorAt(0, QColor("#ffffff"))
        kilau.setColorAt(1, QColor("#7f868b"))
        p.fillPath(_lingkaran(pusat, 17), kilau)
        _teks(p, x + (32 if tanda == "−" else -32), 236, tanda, 26, warna, tebal=True)


def _resistor(p, gelang):
    kaki = QPainterPath(QPointF(630, 222))
    kaki.lineTo(900, 222)
    p.strokePath(kaki.translated(6, 12), QPen(QColor(0, 0, 0, 40), 6))
    p.strokePath(kaki, QPen(_gradasi(0, 219, 0, 225, "#ffffff", "#a9b0b5", "#697075"), 5))
    badan = QPainterPath()
    badan.addRoundedRect(QRectF(700, 201, 130, 42), 14, 14)
    for x in (692, 798):
        ujung = QPainterPath()
        ujung.addRoundedRect(QRectF(x, 195, 40, 54), 17, 17)
        badan = badan.united(ujung)
    _bayangan(p, badan, 8, 13, 16, 110)
    p.fillPath(badan, _gradasi(0, 195, 0, 249, "#f4e3bd", "#e3c891", "#c09c5c", "#8a6a34"))
    p.save()
    p.setClipPath(badan)
    letak = {1: (765,), 4: (711, 741, 763, 812), 5: (711, 737, 755, 773, 812)}
    for x, nama in zip(letak.get(len(gelang), ()), gelang):
        p.fillRect(QRectF(x - 5.5, 190, 11, 64), QColor(WARNA_GELANG[nama]))
    p.fillRect(QRectF(690, 190, 160, 64), _gradasi(0, 195, 0, 249, QColor(255, 255, 255, 40),
               QColor(255, 255, 255, 90), QColor(0, 0, 0, 0), QColor(0, 0, 0, 90)))
    p.restore()


def _kotak_alat(p, atas, tengah, bawah):
    badan = _bulat(QRectF(660, 84, 210, 186), 14)
    _bayangan(p, badan, 10, 17, 22, 140)
    for i in range(8, 0, -1):
        p.fillPath(badan.translated(i * 0.4, i), QColor(bawah).darker(170))
    p.fillPath(badan, _gradasi(660, 84, 870, 270, atas, tengah, bawah))
    _tekstur(p, badan, 0.7)


def _terminal(p, x, y, warna):
    pusat = QPointF(x, y)
    _bayangan(p, _lingkaran(pusat, 14), 2, 3, 5, 80)
    p.fillPath(_lingkaran(pusat, 14), _gradasi(x - 9, y - 9, x + 9, y + 9, *_KULIT[warna][1:3]))
    p.fillPath(_lingkaran(pusat, 6), QColor("#0d0f10"))


def _catu_daya(p, teks):
    _kotak_alat(p, "#f3f5f6", "#d5dade", "#a9b1b7")
    layar = QRectF(682, 104, 166, 66)
    p.fillPath(_bulat(layar, 7), _gradasi(0, 104, 0, 170, "#0d1512", "#16241d"))
    _teks(p, 765, 137, teks, 32, "#59f0a0", tebal=True)
    _teks(p, 765, 190, "CATU DAYA DC", 12, "#3d464c", tebal=True)
    _teks(p, 740, 236, "−", 20, "#22282c", tebal=True)
    _teks(p, 790, 236, "+", 20, "#b3261e", tebal=True)
    _terminal(p, 712, 236, "hitam")
    _terminal(p, 818, 236, "merah")


def _misteri(p, teks):
    _kotak_alat(p, "#5b7fa6", "#3a5c82", "#24405f")
    if teks:
        _teks(p, 765, 142, teks, 38, "white", tebal=True)
        _teks(p, 765, 184, "nilai sebenarnya", 13, "#cddcec")
    else:
        _teks(p, 765, 146, "?", 78, "white", tebal=True)
        _teks(p, 765, 206, "berapa nilainya", 13, "#cddcec")
    _terminal(p, 715, 244, "hitam")
    _terminal(p, 815, 244, "merah")


def _trafo(p, teks):
    _kotak_alat(p, "#d9b25f", "#a87a2a", "#6b4a14")
    inti = QRectF(700, 104, 130, 66)
    p.fillPath(_bulat(inti, 6), _gradasi(0, 104, 0, 170, "#5d656b", "#2d3236"))
    for i in range(9):
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        p.drawLine(QPointF(706, 111 + i * 6.5), QPointF(824, 111 + i * 6.5))
    _teks(p, 765, 137, teks, 25, "white", tebal=True)
    _teks(p, 765, 192, "TRAFO · AC", 13, "#fff4dc", tebal=True)
    _terminal(p, 712, 244, "hitam")
    _terminal(p, 818, 244, "hitam")


def _stopkontak(p, teks):
    badan = _bulat(QRectF(670, 84, 190, 190), 22)
    _bayangan(p, badan, 9, 16, 20, 120)
    for i in range(6, 0, -1):
        p.fillPath(badan.translated(i * 0.4, i), QColor("#b9b6ac"))
    p.fillPath(badan, _gradasi(670, 84, 860, 274, "#ffffff", "#f1efe8", "#d6d3c8"))
    pusat = QPointF(765, 180)
    p.fillPath(_lingkaran(pusat, 66), _gradasi(700, 116, 830, 246, "#aaa79c", "#f8f6f0"))
    p.fillPath(_lingkaran(pusat, 62), _gradasi(700, 116, 830, 246, "#d3d0c5", "#f3f1ea"))
    for x in (737, 793):
        p.fillPath(_lingkaran(QPointF(x, 180), 10), QColor("#97948a"))
        p.fillPath(_lingkaran(QPointF(x, 180), 8), QColor("#17191a"))
    _teks(p, 765, 101, teks, 15, "#96201a", tebal=True)
    _teks(p, 765, 62, "AWAS TEGANGAN TINGGI", 13, tema.warna("#96201a"), tebal=True)


def _arus(p):
    _kawat(p, [(715, 268), (662, 268), (662, 100), (868, 100), (868, 268), (815, 268)])
    _baterai_kecil(p, 765, 100, tegak=False)
    beban = _bulat(QRectF(836, 152, 64, 62), 9)
    _bayangan(p, beban, 6, 9, 12, 100)
    p.fillPath(beban, _gradasi(836, 152, 900, 214, "#6a7f92", "#3c5064", "#23323f"))
    _teks(p, 868, 183, "beban", 13, "white", tebal=True)
    p.setPen(QPen(QColor("#96201a"), 2, Qt.DashLine))
    p.drawLine(QPointF(729, 268), QPointF(801, 268))
    _teks(p, 765, 226, "kabel dipotong", 13, tema.warna("#96201a"), tebal=True)
    _titik_uji(p, 715, 268, "−", (-2, -22))
    _titik_uji(p, 815, 268, "+", (2, -22))


def _dioda(p):
    _kawat(p, [(630, 222), (900, 222)], "#b3babf")
    badan = _bulat(QRectF(704, 197, 122, 50), 7)
    _bayangan(p, badan, 7, 12, 14, 110)
    p.fillPath(badan, _gradasi(0, 197, 0, 247, "#5f6569", "#2b2e31", "#141618", "#060707"))
    pita = QPainterPath()
    pita.addRect(QRectF(792, 197, 14, 50))
    p.fillPath(pita, _gradasi(0, 197, 0, 247, "#ffffff", "#cfd4d8", "#8b9196"))
    _teks(p, 748, 222, "1N4007", 13, "#c9ced2")
    _teks(p, 660, 196, "A", 18, tema.warna("#1d2529"), tebal=True)
    _teks(p, 870, 196, "K", 18, tema.warna("#1d2529"), tebal=True)
    # Lambang dioda sebagai pengingat arah arus.
    p.setPen(QPen(QColor(tema.warna("#46525a")), 2, *_BULAT))
    p.setBrush(QColor(tema.warna("#46525a")))
    lambang = QPainterPath(QPointF(754, 140))
    lambang.lineTo(754, 166)
    lambang.lineTo(776, 153)
    lambang.closeSubpath()
    p.drawPath(lambang)
    p.drawLine(QPointF(730, 153), QPointF(754, 153))
    p.drawLine(QPointF(777, 140), QPointF(777, 166))
    p.drawLine(QPointF(777, 153), QPointF(801, 153))


def _led(p):
    # Kaki anoda lebih panjang daripada katoda.
    _kawat(p, [(747, 190), (747, 214), (729, 232), (729, 282)], "#b3babf")
    _kawat(p, [(783, 190), (783, 214), (801, 232), (801, 270)], "#b3babf")
    badan = QPainterPath(QPointF(727, 184))
    badan.lineTo(727, 116)
    badan.arcTo(QRectF(727, 78, 76, 76), 180, -180)
    badan.lineTo(803, 184)
    badan.closeSubpath()
    _bayangan(p, badan, 9, 14, 16, 100)
    p.fillPath(badan, _gradasi(727, 0, 803, 0, "#b3161d", "#ff7d78", "#e02a2e", "#8f0f15"))
    p.fillPath(_bulat(QRectF(757, 112, 8, 74), 2), QColor(70, 8, 10, 130))
    p.fillPath(_bulat(QRectF(769, 104, 16, 82), 3), QColor(70, 8, 10, 130))
    p.fillPath(_bulat(QRectF(738, 100, 9, 66), 4), QColor(255, 255, 255, 120))
    alas = _bulat(QRectF(720, 180, 90, 14), 5)
    p.fillPath(alas, _gradasi(720, 0, 810, 0, "#a3121a", "#f25a58", "#850d13"))
    _teks(p, 705, 252, "A", 18, tema.warna("#1d2529"), tebal=True)
    _teks(p, 825, 252, "K", 18, tema.warna("#1d2529"), tebal=True)


def _kabel_uji(p):
    jalur = QPainterPath(QPointF(684, 250))
    jalur.cubicTo(QPointF(700, 60), QPointF(880, 60), QPointF(822, 160))
    jalur.cubicTo(QPointF(780, 220), QPointF(700, 170), QPointF(760, 120))
    jalur.cubicTo(QPointF(800, 90), QPointF(850, 160), QPointF(846, 250))
    p.strokePath(jalur.translated(6, 11), QPen(QColor(0, 0, 0, 40), 13, *_BULAT))
    p.strokePath(jalur, QPen(QColor("#14532d"), 13, *_BULAT))
    p.strokePath(jalur, QPen(QColor("#2a9d57"), 10, *_BULAT))
    p.strokePath(jalur.translated(-1.5, -2), QPen(QColor(255, 255, 255, 110), 2.4, *_BULAT))
    for x, dx in ((684, -16), (846, 16)):
        _kawat(p, [(x, 246), (x + dx, 262)], "#d98a45", bayang=False)
        _titik_uji(p, x + dx, 262)


def _kapasitor(p, teks):
    for x in (735, 795):
        _kawat(p, [(x, 196), (x, 274)], "#b3babf")
    badan = _bulat(QRectF(708, 62, 114, 142), 12)
    _bayangan(p, badan, 9, 14, 18, 120)
    p.fillPath(badan, _gradasi(708, 0, 822, 0, "#0f1c33", "#3d5f9a", "#1d3663", "#091223"))
    pita = QPainterPath()
    pita.addRect(QRectF(720, 74, 24, 118))
    p.fillPath(pita, _gradasi(720, 0, 744, 0, "#c5cbd0", "#eef1f3"))
    for y in (92, 122, 152, 180):
        _teks(p, 732, y, "−", 18, "#1d2529", tebal=True)
    _teks(p, 784, 118, teks, 16, "white", tebal=True)
    _teks(p, 784, 142, "25 V", 14, "#cddcec")
    _teks(p, 712, 262, "−", 20, tema.warna("#1d2529"), tebal=True)
    _teks(p, 820, 262, "+", 20, tema.warna("#96201a"), tebal=True)


def _transistor(p):
    _badan_transistor(p, "2N3904", "NPN")


def _badan_transistor(p, nama, jenis):
    for x, atas in ((709, 742), (765, 765), (821, 788)):
        _kawat(p, [(atas, 180), (atas, 206), (x, 234), (x, 272)], "#b3babf")
    badan = QPainterPath(QPointF(706, 192))
    badan.lineTo(706, 112)
    badan.arcTo(QRectF(706, 62, 118, 100), 180, -180)
    badan.lineTo(824, 192)
    badan.closeSubpath()
    _bayangan(p, badan, 9, 14, 18, 120)
    p.fillPath(badan, _gradasi(706, 62, 824, 192, "#5c6266", "#2a2d30", "#101213"))
    _teks(p, 765, 122, nama, 18, "#d7dbde", tebal=True)
    _teks(p, 765, 148, jenis, 14, "#aeb5ba")
    for x, huruf in ((709, "E"), (765, "B"), (821, "C")):
        _teks(p, x + (-20 if huruf == "E" else 20), 246, huruf, 18, tema.warna("#1d2529"), tebal=True)


def _audio(p, teks):
    _kotak_alat(p, "#4d5560", "#2b3139", "#171b20")
    layar = QRectF(682, 102, 166, 62)
    p.fillPath(_bulat(layar, 7), _gradasi(0, 102, 0, 164, "#101a12", "#1c2c1f"))
    gelombang = QPainterPath(QPointF(690, 133))
    for i in range(1, 76):
        gelombang.lineTo(690 + i * 2, 133 - 20 * math.sin(i * 0.33) * math.sin(i * 0.042))
    p.strokePath(gelombang, QPen(QColor("#4fe08d"), 2, *_BULAT))
    _teks(p, 765, 186, "KELUARAN AUDIO", 12, "#c4ccd3", tebal=True)
    _teks(p, 765, 206, teks, 16, "white", tebal=True)
    _terminal(p, 712, 244, "hitam")
    _terminal(p, 818, 244, "hitam")


# Probe tambahan HFE-6T: kotak dengan jack, dan dua klip yang bisa diseret.
TITIK_KLIP = {"E": (709, 236), "B": (765, 226), "C": (821, 236)}
KLIP_LEPAS = {"hitam": (634, 208), "merah": (634, 238)}


def _transistor_hfe(p, b):
    _badan_transistor(p, "AC128" if b.jenis == "PNP" else "2N3904", b.jenis)
    kotak = _bulat(QRectF(616, 66, 78, 88), 9)
    _bayangan(p, kotak, 7, 11, 13, 110)
    p.fillPath(kotak, _gradasi(616, 66, 694, 154, "#6d7680", "#434b54", "#252b31"))
    _tekstur(p, kotak, 0.7)
    _teks(p, 655, 86, "HFE-6T", 14, "white", tebal=True)
    _teks(p, 655, 104, "PROBE", 10, "#c4ccd3", tebal=True)
    pusat = QPointF(*TITIK["HFE"]["JACK"])
    p.fillPath(_lingkaran(pusat, 13), _gradasi(660, 122, 686, 148, "#e8ecef", "#8b949b"))
    p.fillPath(_lingkaran(pusat, 6), QColor("#0d0f10"))
    _teks(p, 640, 135, "JACK", 10, "#f0a53a", tebal=True)


def klip(p, warna, x, y):
    """Klip buaya kecil HFE-6T beserta kabelnya. (x, y) adalah ujung capitnya."""
    awal = QPointF(630 if warna == "hitam" else 642, 154)
    gelap, terang, inti, _ = _KULIT[warna]
    jalur = QPainterPath(awal)
    if x < 660:  # masih tergantung di bawah kotak
        jalur.cubicTo(QPointF(awal.x() - 6, 180), QPointF(616, y - 20), QPointF(x - 16, y))
    else:
        turun = 300 if warna == "hitam" else 322
        jalur.cubicTo(QPointF(awal.x() - 10, turun), QPointF(x - 60, turun),
                      QPointF(x - 14, y + 10))
    p.strokePath(jalur.translated(3, 5), QPen(QColor(0, 0, 0, 40), 4, *_BULAT))
    p.strokePath(jalur, QPen(QColor(gelap), 4, *_BULAT))
    p.strokePath(jalur, QPen(QColor(inti), 2.6, *_BULAT))
    p.save()
    p.translate(x, y)
    p.rotate(0 if x < 660 else -36)
    p.setPen(Qt.NoPen)
    p.setBrush(_gradasi(0, -4, 0, 4, "#ffffff", "#8d9397"))
    p.drawPolygon(QPolygonF([QPointF(3, -1.5), QPointF(3, 1.5), QPointF(-9, 4.5),
                             QPointF(-9, -4.5)]))
    p.setBrush(_gradasi(0, -7, 0, 7, terang, inti, gelap))
    p.drawRoundedRect(QRectF(-26, -6.5, 19, 13), 4, 4)
    p.restore()


_BERTEKS = {"AA": _baterai_aa, "9V": _baterai_kotak, "AKI": _aki, "CATU": _catu_daya,
            "MISTERI": _misteri, "TRAFO": _trafo, "PLN": _stopkontak, "KAPASITOR": _kapasitor,
            "AUDIO": _audio}
_TANPA_TEKS = {"ARUS": _arus, "DIODA": _dioda, "LED": _led, "KABEL": _kabel_uji,
               "TRANSISTOR": _transistor}
