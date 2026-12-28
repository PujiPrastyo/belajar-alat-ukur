"""Gambar tambahan meja lab: ujung kabel multimeter dan ikon."""

import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

import cd_lab
import yx360 as yx
from gambar import METER, bayangan, bulat, gradasi, lingkaran, teks, tekstur
from gambar_lcr import RUAS, bentuk_ruas
from gambar_papan import KOLOM, REL, letak
from rangkaian import LUBANG

# Tempat ujung kabel multimeter saat tidak dipakai: rebah di celah di atas papan.
SIMPAN_METER = {"merah": (596, 451, 90), "hitam": (742, 451, 90)}
TEMPAT = (*LUBANG, "GEN", "+V", "SV", "NV",
          *(f"{r}{k}" for r in REL for k in range(1, KOLOM + 1)))
KOTAK_GEN = QRectF(32, 526, 72, 92)          # kotak pembangkit di papan
KOTAK_CATU = QRectF(28, 466, 68, 22)         # tulisan tegangan catu di papan
KOTAK_S = QRectF(28, 488, 68, 21)            # rel S, bisa diisi CH3 atau CH4
KOTAK_N = QRectF(28, 656, 68, 24)
# Terminal di kotak papan rakit pada tampilan catu daya: (rel, x, warna).
KAKI_PAPAN = (("+", 262, "#c8232b"), ("−", 340, "#1b1f27"), ("N", 418, "#6a3fb0"),
              ("S", 496, "#cf7414"))
_WARNA = {"merah": ("#ff8a80", "#d3262e", "#8f1218"), "hitam": ("#7b848b", "#33393e", "#101315")}
_MIRING = {"merah": 54, "hitam": 68}


def pose_meter(warna, tempat):
    """(x, y, sudut) ujung kabel di sebuah lubang."""
    return (*letak(tempat), _MIRING[warna]) if tempat else SIMPAN_METER[warna]


def di_ujung(pose, x, y):
    """Apakah (x, y) di gagang kabel ini. Ujung logamnya dilewati supaya lubangnya bisa diklik."""
    a = math.radians(pose[2])
    dx, dy = x - pose[0], y - pose[1]
    sepanjang, samping = dx * math.sin(a) - dy * math.cos(a), dx * math.cos(a) + dy * math.sin(a)
    return 18 < sepanjang < 104 and abs(samping) < 11


def ujung_meter(p, warna, pose):
    """Kabel ukur multimeter: ujung logam di (x, y), gagangnya miring ke kanan atas."""
    x, y, sudut = pose
    terang, isi, gelap = _WARNA[warna]
    a = math.radians(sudut)
    ekor = QPointF(x + 104 * math.sin(a), y - 104 * math.cos(a))
    kabel = QPainterPath(ekor)
    arah = QPointF(math.sin(a), -math.cos(a)) * 46
    tinggi = 449 if warna == "merah" else 456      # menyusuri celah di atas papan
    belok = QPointF(min(ekor.x() + 40 + 0.7 * abs(ekor.y() - tinggi), 900), tinggi)
    kabel.cubicTo(ekor + arah, belok - QPointF(50, 0), belok)
    kabel.lineTo(QPointF(max(belok.x(), 940), tinggi))
    garis = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setBrush(Qt.NoBrush)
    p.strokePath(kabel.translated(2, 4), QPen(QColor(0, 0, 0, 45), 4, *garis))
    p.strokePath(kabel, QPen(QColor(isi), 4, *garis))
    p.save()
    p.translate(x, y)
    p.rotate(sudut)
    p.setPen(QPen(QColor("#8c959b"), 3, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -1), QPointF(0, -20))
    p.setPen(QPen(QColor("#eef2f4"), 1))
    p.drawLine(QPointF(-0.6, -2), QPointF(-0.6, -20))
    gagang = QPainterPath(QPointF(-3, -18))
    for qx, qy in ((-6, -26), (-6, -98), (-3, -104), (3, -104), (6, -98), (6, -26), (3, -18)):
        gagang.lineTo(qx, qy)
    gagang.closeSubpath()
    bayangan(p, gagang, 2, 4, 6, 90)
    p.fillPath(gagang, gradasi(-6, 0, 6, 0, terang, isi, gelap))
    p.fillPath(bulat(QRectF(-8, -36, 16, 5), 2), QColor(gelap))
    p.setPen(QPen(QColor(255, 255, 255, 60), 1))
    for k in range(6):
        p.drawLine(QPointF(-4, -52 - 7 * k), QPointF(4, -52 - 7 * k))
    p.restore()


# --- YX360TRF kecil -------------------------------------------------------

KOTAK_BATAS = QRectF(METER.right() - 142, METER.bottom() - 49, 130, 35)
_OHM = ((0, "0"), (2, ""), (5, "5"), (10, "10"), (15, ""), (20, "20"), (30, "30"), (40, ""),
        (50, "50"), (70, ""), (100, "100"), (200, ""), (500, ""))


def _tanda_skala(meter, bacaan):
    """[(letak 0 sampai 1, panjang garis, tulisan)] dan satuannya."""
    if meter.mode == "OHM":
        return ([(20 / (20 + x), 11 if isi else 6, isi) for x, isi in _OHM]
                + [(0.0, 11, "∞")]), meter.nama
    if meter.batas is None:
        penuh, isi = yx.otomatis(bacaan.nilai or 0.0), meter.nama
    else:
        b = meter.batas
        penuh, isi = b.nilai, meter.nama
        if meter.mode == "DCA":
            kali, satu = (1e6, "µA") if b.nilai < 1e-4 else (1e3, "mA")
            penuh, isi = b.nilai * kali, f"DCA, {satu}"
    return [(i / 50, 6 if i % 10 else 11,
             "" if i % 10 else f"{penuh * i / 50:.4g}".replace(".", ",")) for i in range(51)], isi


_ANGKA = bentuk_ruas(35, 68, 7.4)


def _angka_layar(p, kanan, atas, isi):
    """Angka tujuh ruas, rata kanan."""
    x, titik = kanan, False
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#15181b"))
    for huruf in reversed(isi):
        if huruf == ".":
            titik = True
            continue
        x -= 35
        p.save()
        p.translate(x, atas)
        p.shear(-0.07, 0)
        for r in RUAS[huruf]:
            p.drawPolygon(_ANGKA[r])
        if titik:                            # titiknya di kanan bawah angka ini
            p.drawEllipse(QPointF(40.5, 65), 3.4, 3.4)
            titik = False
        p.restore()
        x -= 11


def cd800a(p, meter, bacaan):
    """Multimeter digital yang menggantikan yx360(), dengan tempat dan tombol pilihan yang sama."""
    jalur = bulat(METER, 14)                 # pelindung abu-abunya, lalu badan yang bertekstur
    bayangan(p, jalur, 5, 9, 14, 110)
    p.fillPath(jalur, gradasi(METER.left(), METER.top(), METER.right(), METER.bottom(), "#b3b6b7",
                              "#7f8386", "#5b5f62"))
    badan = bulat(METER.adjusted(5, 4, -5, -4), 11)
    p.fillPath(badan, gradasi(METER.left(), METER.top(), METER.right(), METER.bottom(), "#59616c",
                              "#454c56", "#30353d"))
    tekstur(p, badan, 0.8)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#c8953c"), 2.5))
    p.drawRoundedRect(METER.adjusted(11, 11, -11, -60), 8, 8)
    teks(p, METER.left() + 50, METER.top() + 25, "CD800a", 14, "#e6e9ec")
    teks(p, METER.right() - 55, METER.top() + 26, "4000  Count", 11, "#e6e9ec")
    layar = METER.adjusted(20, 38, -20, -68)
    p.fillPath(bulat(layar.adjusted(-3, -3, 3, 5), 7), gradasi(0, layar.top(), 0, layar.bottom() + 5,
                                                              "#2f353d", "#4b525d", "#969fae"))
    p.fillPath(bulat(layar, 5), gradasi(layar.left(), layar.top(), layar.right(), layar.bottom(),
                                        "#8f9786", "#9aa291", "#8b9382"))
    if meter.titik["merah"] or meter.titik["hitam"] or bacaan.kode != "lepas":
        angka, satuan = cd_lab.tulis_layar(meter.mode, bacaan)
        _angka_layar(p, layar.right() - 54, layar.top() + 27, angka)
        teks(p, layar.right() - 28, layar.bottom() - 18, satuan, 20, "#14181a", tebal=True)
    teks(p, layar.left() + 34, layar.top() + 14, {"DCV": "AUTO  DC", "ACV": "AUTO  AC", "DCA": "AUTO  DC",
         "OHM": "AUTO", "DIODA": "DIODA", "BUNYI": "•)))"}[meter.mode], 12, "#14181a", tebal=True)
    if meter.digital and meter.berbunyi(bacaan):
        teks(p, layar.right() - 28, layar.top() + 22, "•)))", 17, "#14181a", tebal=True)
    _bawah(p, meter, bacaan)


def yx360(p, meter, bacaan, jarum):
    """Multimeter lengkap: skala mengikuti batas ukurnya. jarum: 0 di kiri sampai 1 di kanan."""
    jalur = bulat(METER, 14)
    bayangan(p, jalur, 5, 9, 14, 110)
    p.fillPath(jalur, gradasi(METER.left(), METER.top(), METER.right(), METER.bottom(), "#66716f",
                              "#434c4b", "#2d3433"))
    tekstur(p, jalur, 0.6)
    kaca = METER.adjusted(12, 12, -12, -60)
    p.fillPath(bulat(kaca, 7), gradasi(0, kaca.top(), 0, kaca.bottom(), "#fbfaf5", "#ebe8de"))
    pusat, r = QPointF(kaca.center().x(), kaca.bottom() + 46), 150

    def titik(x, jari):
        a = math.radians(-46 + 92 * x)
        return QPointF(pusat.x() + jari * math.sin(a), pusat.y() - jari * math.cos(a))

    p.save()
    p.setClipPath(bulat(kaca, 7))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#1d2124"), 1.3))
    p.drawArc(QRectF(pusat.x() - r, pusat.y() - r, 2 * r, 2 * r), 44 * 16, 92 * 16)
    tanda, nama = _tanda_skala(meter, bacaan)
    for x, panjang, isi in tanda:
        p.setPen(QPen(QColor("#1d2124"), 1.7 if panjang > 6 else 0.8))
        p.drawLine(titik(x, r), titik(x, r - panjang))
        if isi:
            t = titik(x, r - 22)
            teks(p, t.x(), t.y(), isi, 11, "#1d2124", -46 + 92 * x)
    teks(p, pusat.x(), kaca.bottom() - 44, nama, 15, "#0b5cad", tebal=True)
    ujung = titik(jarum, r + 4)
    p.setPen(QPen(QColor(0, 0, 0, 40), 3))
    p.drawLine(pusat + QPointF(3, 3), ujung + QPointF(3, 3))
    p.setPen(QPen(QColor("#c0201a"), 1.8))
    p.drawLine(pusat, ujung)
    p.restore()
    _bawah(p, meter, bacaan)


def _bawah(p, meter, bacaan):
    """Letak kedua kabelnya atau pesannya, dan tombol untuk memilih batas ukur."""
    a, b = ((meter.titik[w] or "lepas").replace("-", "−") for w in ("merah", "hitam"))
    x, y = METER.left() + 84, METER.bottom()
    if bacaan.pesan:
        baris = bacaan.pesan.split(": ")
        for i, isi in enumerate(baris):
            teks(p, x, y - 31 + 15 * (i - (len(baris) - 1) / 2), isi, 12, "#ffc46b", tebal=not i)
    else:
        teks(p, x, y - 39, f"Merah {a}", 12, "#f2f4f3")
        teks(p, x, y - 23, f"Hitam {b}", 12, "#f2f4f3")
    k = KOTAK_BATAS
    p.fillPath(bulat(k, 8), QColor("#f2f4f3" if meter.sekring else "#ffc46b"))
    teks(p, k.center().x() - 7, k.center().y(), meter.nama if meter.sekring else "Ganti sekring", 14,
         "#1d2321", tebal=True)
    p.setPen(QPen(QColor("#1d2321"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    panah = QPainterPath(QPointF(k.right() - 17, k.center().y() - 2))
    panah.lineTo(k.right() - 13, k.center().y() + 2)
    panah.lineTo(k.right() - 9, k.center().y() - 2)
    p.drawPath(panah)


def sasaran_meter(p, tempat):
    """Menandai lubang yang sedang ditempeli."""
    if tempat:
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#0b5cad"), 3))
        p.drawEllipse(QPointF(*letak(tempat)), 12, 12)


def kabel_catu(p, awal, akhir, warna):
    """Kabel dari terminal GPP-4323 ke kotak papan rakit."""
    jalur = QPainterPath(QPointF(*awal))
    jalur.cubicTo(QPointF(awal[0], awal[1] + 78), QPointF(akhir[0], akhir[1] - 84), QPointF(*akhir))
    garis = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setBrush(Qt.NoBrush)
    p.strokePath(jalur.translated(3, 5), QPen(QColor(0, 0, 0, 50), 6, *garis))
    p.strokePath(jalur, QPen(QColor(warna), 6, *garis))
    p.strokePath(jalur.translated(-1.2, -1), QPen(QColor(255, 255, 255, 80), 1.4, *garis))
    for x, y in (awal, akhir):
        p.fillPath(lingkaran(QPointF(x, y), 11), QColor(warna))
        p.fillPath(lingkaran(QPointF(x, y), 3.6), QColor("#cfd6da"))


def kotak_papan(p, kanal_s):
    """Papan rakit seperti terlihat dari catu daya."""
    kotak = QRectF(214, 548, 330, 128)
    jalur = bulat(kotak, 12)
    bayangan(p, jalur, 4, 8, 13, 110)
    p.fillPath(jalur, gradasi(0, kotak.top(), 0, kotak.bottom(), "#4c6b78", "#2c434e"))
    for nama, x, _ in KAKI_PAPAN:
        teks(p, x, 588, nama, 14, "white", tebal=True)
    papan_mini(p, QRectF(300, 602, 158, 44))
    teks(p, 379, 661, f"Papan rakit: rel S dari CH{kanal_s}", 13, "white", tebal=True)


def papan_mini(p, kotak):
    """Papan rakit kecil, tanda bahwa kotak ini adalah papan di tampilan lain."""
    p.fillPath(bulat(kotak, 5), gradasi(0, kotak.top(), 0, kotak.bottom(), "#fbfaf6", "#d6d2c5"))
    for y, warna in ((kotak.top() + 7, "#c8281e"), (kotak.bottom() - 7, "#2458b0")):
        p.setPen(QPen(QColor(warna), 1.4))
        p.drawLine(QPointF(kotak.left() + 6, y), QPointF(kotak.right() - 6, y))
    for baris in (-1, 0, 1):
        for k in range(8):
            x = kotak.left() + 10 + k * (kotak.width() - 20) / 7
            p.fillPath(lingkaran(QPointF(x, kotak.center().y() + 7 * baris), 1.6),
                       QColor("#2c2a25"))


def ikon(ukuran=64):
    """Papan rakit dengan gelombang di atasnya."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(bulat(QRectF(4, 6, 56, 26), 5), gradasi(0, 6, 0, 32, "#3d4a55", "#1f272d"))
    gelombang = QPainterPath(QPointF(9, 19))
    for i in range(1, 47):
        gelombang.lineTo(9 + i, 19 - 8 * math.sin(i / 46 * 4 * math.pi))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#ffd45c"), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(gelombang)
    p.fillPath(bulat(QRectF(4, 36, 56, 23), 4), gradasi(0, 36, 0, 59, "#fbfaf6", "#dcd8cc"))
    for baris in range(2):
        for k in range(6):
            p.fillPath(lingkaran(QPointF(11 + 8.4 * k, 43 + 9 * baris), 1.8), QColor("#2c2a25"))
    p.setPen(QPen(QColor("#d8452e"), 2.8, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(19.4, 43), QPointF(44.6, 52))
    p.end()
    return peta
