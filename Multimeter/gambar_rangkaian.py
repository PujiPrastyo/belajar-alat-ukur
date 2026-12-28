"""Gambar rangkaian untuk halaman Cari kerusakan, beserta titik ujinya."""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainterPath, QPen, QRadialGradient

import meter
import tema
from gambar import (WARNA_GELANG, _bayangan, _bulat, _gradasi, _lingkaran, _tekstur, _teks)

TITIK = {
    "SERI": {"A": (698, 84), "B": (826, 84), "C": (882, 262), "D": (692, 300),
             "E": (646, 268)},
    "PARALEL": {"A": (684, 84), "B": (806, 84), "C": (806, 252), "D": (886, 252),
                "E": (646, 268)},
    "PEMBAGI": {"A": (764, 84), "B": (836, 192), "C": (764, 300)},
    "ADAPTOR": {"L": (636, 112), "N": (636, 236), "S1": (746, 112), "S2": (746, 236),
                "P": (884, 112), "M": (884, 236)},
    "RUMAH": {"F": (704, 84), "S": (836, 84), "T": (886, 176), "N": (704, 286),
              "G": (646, 222)},
}

# Sakelar pada tiap gambar, bisa diklik untuk ON/OFF.
SAKELAR = {
    "SERI": QRectF(722, 44, 92, 64), "PARALEL": QRectF(699, 44, 92, 64),
    "PEMBAGI": QRectF(618, 128, 74, 128), "ADAPTOR": QRectF(656, 256, 70, 40),
    "RUMAH": QRectF(732, 48, 76, 72),
}

_BULAT = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)



def _kawat(p, titik, warna="#c4552d", bayang=True):
    jalur = QPainterPath(QPointF(*titik[0]))
    for t in titik[1:]:
        jalur.lineTo(*t)
    if bayang:
        p.strokePath(jalur.translated(4, 7), QPen(QColor(0, 0, 0, 36), 7, *_BULAT))
    p.strokePath(jalur, QPen(QColor(warna).darker(165), 6, *_BULAT))
    p.strokePath(jalur, QPen(QColor(warna), 4, *_BULAT))
    p.strokePath(jalur.translated(-0.7, -0.9), QPen(QColor(255, 255, 255, 90), 1.2, *_BULAT))


def _titik_uji(p, x, y, huruf="", geser=(0, -24)):
    """Bantalan kuningan tempat ujung probe menempel."""
    pusat = QPointF(x, y)
    _bayangan(p, _lingkaran(pusat, 10), 2, 3, 4, 90)
    kilau = QRadialGradient(QPointF(x - 3, y - 4), 14)
    kilau.setColorAt(0, QColor("#fff1c4"))
    kilau.setColorAt(1, QColor("#a87a22"))
    p.fillPath(_lingkaran(pusat, 10), kilau)
    if huruf:
        _teks(p, x + geser[0], y + geser[1], huruf, 17, tema.warna("#1d2529"), tebal=True)


def _baterai_kecil(p, x, y, tegak):
    """Baterai 9 V untuk rangkaian. Kutub + di atas (tegak) atau di kanan."""
    p.save()
    p.translate(x, y)
    if not tegak:
        p.rotate(90)
    badan = _bulat(QRectF(-22, -48, 44, 96), 6)
    _bayangan(p, badan, 5, 8, 11, 100)
    p.fillPath(_bulat(QRectF(-8, -55, 16, 10), 2), QColor("#aab1b6"))
    p.fillPath(badan, _gradasi(-22, 0, 22, 0, "#17324f", "#3f78ad", "#24527c", "#0e2136"))
    kepala = QPainterPath()
    kepala.addRect(QRectF(-22, -36, 44, 24))
    p.fillPath(kepala, _gradasi(-22, 0, 22, 0, "#a75a17", "#ffc069", "#8a4710"))
    p.restore()
    if tegak:
        _teks(p, x, y - 24, "+", 21, "#2c1604", tebal=True)
        _teks(p, x, y + 10, "9 V", 14, "white", tebal=True)
        _teks(p, x, y + 34, "−", 20, "white", tebal=True)
    else:
        _teks(p, x + 24, y, "+", 21, "#2c1604", tebal=True)
        _teks(p, x - 8, y, "9 V", 14, "white", tebal=True)
        _teks(p, x - 37, y, "−", 20, "white", tebal=True)


def _resistor(p, x, y, ohm):
    """Resistor tegak dengan gelang warna sesuai nilainya."""
    badan = _bulat(QRectF(x - 13, y - 34, 26, 68), 11)
    _bayangan(p, badan, 5, 8, 9, 90)
    p.fillPath(badan, _gradasi(x - 13, 0, x + 13, 0, "#cfae72", "#f4e3bd", "#b08a4a"))
    for i, nama in enumerate(meter.gelang_resistor(ohm)):
        p.fillRect(QRectF(x - 13, y - 22 + i * 12 + (4 if i == 3 else 0), 26, 5),
                   QColor(WARNA_GELANG[nama]))


def _sakelar_tuas(p, x, y, menyala):
    """Sakelar tuas mendatar: tersambung saat ON, terangkat saat OFF."""
    alas = _bulat(QRectF(x - 40, y - 14, 80, 28), 7)
    _bayangan(p, alas, 4, 7, 9, 90)
    p.fillPath(alas, _gradasi(0, y - 14, 0, y + 14, "#f2f4f5", "#b4bcc2"))
    warna = "#1d5f38" if menyala else "#8c2019"
    p.setPen(QPen(QColor(warna), 8, *_BULAT))
    p.drawLine(QPointF(x - 26, y - 3), QPointF(x + 28, y - 4) if menyala
               else QPointF(x + 18, y - 34))
    for dx in (-26, 28):
        p.fillPath(_lingkaran(QPointF(x + dx, y), 5), QColor("#59636a"))
    _teks(p, x, y + 28, "ON" if menyala else "OFF", 13,
          tema.warna("#14582a" if menyala else "#96201a"), tebal=True)


def _tombol_daya(p, kotak, menyala):
    """Sakelar geser kecil untuk catu daya dan adaptor."""
    p.fillPath(_bulat(kotak, kotak.height() / 2), QColor("#2d8a50" if menyala else "#7d868d"))
    r = kotak.height() / 2
    x = kotak.right() - r if menyala else kotak.left() + r
    p.fillPath(_lingkaran(QPointF(x, kotak.center().y()), r - 3), QColor("white"))
    _teks(p, kotak.center().x() + (-r / 1.6 if menyala else r / 1.6), kotak.center().y(),
          "ON" if menyala else "OFF", 11, "white", tebal=True)


def _lampu(p, x, y, terang, nama=""):
    """Bohlam. (x, y) adalah tengah dudukannya, tempat kawat lewat."""
    pusat = QPointF(x, y - 8)
    if terang > 0.01:
        cahaya = QRadialGradient(pusat, 80)
        cahaya.setColorAt(0, QColor(255, 214, 92, round(220 * terang)))
        cahaya.setColorAt(1, QColor(255, 214, 92, 0))
        p.fillPath(_lingkaran(pusat, 80), cahaya)
    dudukan = _bulat(QRectF(x - 29, y - 10, 58, 24), 6)
    _bayangan(p, dudukan, 4, 7, 9, 90)
    p.fillPath(dudukan, _gradasi(x - 29, 0, x + 29, 0, "#7d868c", "#dfe4e7", "#6d757b"))
    bola = QRadialGradient(QPointF(x - 8, y - 38), 40)
    nyala = QColor.fromHsvF(0.125, 0.75 * terang, 0.93 + 0.07 * terang)
    bola.setColorAt(0, QColor("white"))
    bola.setColorAt(1, nyala.darker(100 + round(18 * (1 - terang))))
    p.fillPath(_lingkaran(QPointF(x, y - 30), 26), bola)
    p.setPen(QPen(QColor("#8b949a"), 1.3))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(x, y - 30), 26, 26)
    kawat = QPainterPath(QPointF(x - 10, y - 10))
    for dx, dy in ((-7, -32), (-3, -24), (0, -34), (3, -24), (7, -32), (10, -10)):
        kawat.lineTo(x + dx, y + dy)
    p.strokePath(kawat, QPen(QColor("#d9480f" if terang > 0.05 else "#59636a"), 1.6, *_BULAT))
    if nama:
        _teks(p, x, y + 2, nama, 13, "#1d2529", tebal=True)


def _kotak(p, kotak, r, *warna):
    jalur = _bulat(kotak, r)
    _bayangan(p, jalur, 6, 10, 12, 105)
    p.fillPath(jalur, _gradasi(kotak.left(), kotak.top(), kotak.right(), kotak.bottom(),
                               *warna))
    _tekstur(p, jalur, 0.6)


def _titik_semua(p, b, letak):
    """Bantalan titik uji dengan hurufnya. letak: geseran huruf tiap titik."""
    for huruf, (x, y) in TITIK[b.kunci].items():
        _titik_uji(p, x, y, huruf, letak.get(huruf, (0, -24)))


def rangkaian(p, b, nyala):
    {"SERI": _seri, "PARALEL": _paralel, "PEMBAGI": _pembagi, "ADAPTOR": _adaptor,
     "RUMAH": _rumah}[b.kunci](p, b, nyala)


def _seri(p, b, nyala):
    _kawat(p, [(646, 140), (646, 84), (735, 84)])
    _kawat(p, [(801, 84), (882, 84), (882, 160)])
    _kawat(p, [(882, 226), (882, 300), (804, 300)])
    _kawat(p, [(746, 300), (646, 300), (646, 240)])
    _baterai_kecil(p, 646, 188, tegak=True)
    _resistor(p, 882, 192, 100)
    _sakelar_tuas(p, 768, 84, b.menyala)
    _lampu(p, 775, 300, nyala.get("lampu", 0))
    _titik_semua(p, b, {"C": (24, 0), "E": (-22, 0)})


def _paralel(p, b, nyala):
    _kawat(p, [(646, 140), (646, 84), (712, 84)])
    _kawat(p, [(778, 84), (886, 84), (886, 300), (646, 300), (646, 240)])
    _kawat(p, [(806, 84), (806, 300)])
    _baterai_kecil(p, 646, 188, tegak=True)
    _sakelar_tuas(p, 745, 84, b.menyala)
    _lampu(p, 806, 200, nyala.get("lampu1", 0), "L1")
    _lampu(p, 886, 200, nyala.get("lampu2", 0), "L2")
    _titik_semua(p, b, {"C": (-22, 0), "D": (24, 0), "E": (-22, 0)})


def _pembagi(p, b, nyala):
    _kawat(p, [(655, 130), (655, 84), (836, 84), (836, 106)])
    _kawat(p, [(836, 170), (836, 214)])
    _kawat(p, [(836, 278), (836, 300), (655, 300), (655, 250)])
    _kawat(p, [(836, 192), (892, 192)])
    _teks(p, 893, 170, "keluar", 13, tema.warna("#1d2529"), tebal=True)
    _teks(p, 893, 212, "6 V?" if b.kerusakan else "6 V", 14, tema.warna("#96201a"), tebal=True)
    _resistor(p, 836, 138, b.ohm)
    _resistor(p, 836, 246, b.ohm)
    _teks(p, 804, 138, "R1", 14, tema.warna("#1d2529"), tebal=True)
    _teks(p, 804, 246, "R2", 14, tema.warna("#1d2529"), tebal=True)
    _kotak(p, QRectF(618, 128, 74, 128), 10, "#f3f5f6", "#d5dade", "#a9b1b7")
    _teks(p, 655, 146, "+", 20, "#b3261e", tebal=True)
    _teks(p, 655, 172, "12 V DC", 14, "#22282c", tebal=True)
    _tombol_daya(p, QRectF(630, 192, 50, 24), b.menyala)
    _teks(p, 655, 238, "−", 20, "#22282c", tebal=True)
    _titik_semua(p, b, {"B": (-22, 0)})


def _adaptor(p, b, nyala):
    for y in (112, 236):
        _kawat(p, [(616, y), (672, y)], "#8a5a2b" if y == 112 else "#2f62a8")
        _kawat(p, [(712, y), (786, y)])
        _kawat(p, [(812, y), (904, y)], "#c4552d" if y == 112 else "#33383c")
    _teks(p, 640, 174, "220 V~", 13, tema.warna("#96201a"), tebal=True)
    # Trafo: inti besi dengan dua lilitan.
    _kotak(p, QRectF(664, 88, 56, 172), 6, "#79828a", "#4a5259", "#2b3136")
    for x, warna in ((678, "#c9772f"), (706, "#d9974f")):
        for i in range(12):
            p.setPen(QPen(QColor(warna), 6, *_BULAT))
            p.drawLine(QPointF(x - 5, 106 + i * 12), QPointF(x + 5, 109 + i * 12))
    _tombol_daya(p, QRectF(664, 266, 56, 26), b.menyala)
    # Jembatan dioda.
    _kotak(p, QRectF(774, 134, 50, 80), 7, "#565c62", "#2b2f33", "#131517")
    _teks(p, 799, 160, "dioda", 12, "#d7dbde", tebal=True)
    _teks(p, 799, 184, "~  +", 14, "#d7dbde", tebal=True)
    _kawat(p, [(786, 112), (786, 134)])
    _kawat(p, [(786, 214), (786, 236)])
    _kawat(p, [(812, 112), (812, 134)])
    _kawat(p, [(812, 214), (812, 236)], "#33383c")
    # Kapasitor perata.
    _kawat(p, [(852, 112), (852, 236)], "#b3babf")
    _kotak(p, QRectF(835, 140, 34, 66), 7, "#3d5f9a", "#1d3663", "#0f1c33")
    _teks(p, 852, 173, "C", 16, "white", tebal=True)
    # Lampu tanda.
    terang = nyala.get("led", 0)
    if terang > 0.02:
        cahaya = QRadialGradient(QPointF(892, 60), 34)
        cahaya.setColorAt(0, QColor(90, 235, 130, round(210 * terang)))
        cahaya.setColorAt(1, QColor(90, 235, 130, 0))
        p.fillPath(_lingkaran(QPointF(892, 60), 34), cahaya)
    p.fillPath(_lingkaran(QPointF(892, 60), 8),
               QColor("#7dfaa4") if terang > 0.02 else QColor("#5a7a63"))
    _titik_semua(p, b, {"P": (0, -24)})


def _rumah(p, b, nyala):
    _kawat(p, [(670, 84), (740, 84)], "#8a5a2b")
    _kawat(p, [(800, 84), (886, 84), (886, 286), (828, 286)], "#8a5a2b")
    _kawat(p, [(772, 286), (646, 286), (646, 126)], "#2f62a8")
    _kotak(p, QRectF(616, 54, 62, 76), 7, "#ffffff", "#e6e8ea", "#b9bfc4")
    _teks(p, 647, 68, "MCB", 12, "#22282c", tebal=True)
    hidup = b.kerusakan != "mcb"
    p.fillPath(_bulat(QRectF(634, 80, 26, 36), 4), QColor("#2b3136"))
    p.fillPath(_bulat(QRectF(637, 83 if hidup else 99, 20, 14), 3),
               QColor("#2d8a50" if hidup else "#b3261e"))
    # Saklar dinding.
    _kotak(p, QRectF(734, 50, 72, 68), 8, "#ffffff", "#f1efe8", "#cfccc1")
    tuas = QRectF(750, 60, 40, 48)
    p.fillPath(_bulat(tuas, 5), _gradasi(0, 60, 0, 108, *(
        ("#c9c6bb", "#ffffff") if b.menyala else ("#ffffff", "#c9c6bb"))))
    warna = "#1d5f38" if b.menyala else "#8c2019"
    _teks(p, 770, 84, "ON" if b.menyala else "OFF", 13, warna, tebal=True)
    _lampu(p, 800, 286, nyala.get("lampu", 0))
    _titik_semua(p, b, {"T": (24, 0), "G": (-22, 0)})
