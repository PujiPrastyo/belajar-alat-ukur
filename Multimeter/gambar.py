"""Gambar multimeter bergaya 3D memakai QPainter.

Semua fungsi menggambar pada bidang berukuran LEBAR x TINGGI. Pembesaran ke
ukuran jendela diurus oleh alat.py, jadi gambarnya tetap tajam di ukuran apa pun.
Cahaya selalu datang dari kiri atas.
"""

import math
import random

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap, QPolygonF, QRadialGradient, QTransform)

import meter
import tema

LEBAR, TINGGI = 930, 690

BODI = QRectF(22, 14, 570, 640)
JENDELA = QRectF(40, 34, 450, 302)
PANEL = QRectF(40, 358, 450, 282)
LACI = QRectF(505, 118, 72, 522)

# Bentuk papan skala diukur dari gambar di buku manual. Busurnya berpusat di PUSAT,
# sedangkan jarum berputar di POROS yang letaknya lebih tinggi.
SKALA_PAPAN = 0.64             # satuan gambar manual -> satuan di sini
PUSAT = QPointF(266.6, 381)
POROS = QPointF(265, 320.2)
SUDUT_KIRI, SUDUT_KANAN = -44.34, 45.03  # arah jarum, derajat dari tegak
LENGKUNG = 0.055               # gerak jarum sedikit lebih jauh di paruh kiri

KENOP = QPointF(222, 502)      # pusat sakelar putar
R_KENOP = 74
ADJ = QPointF(436, 356)        # kenop 0 ohm

TINTA = QColor("#1d2124")
SOROT = QColor("#0b5cad")
MERAH_CETAK = QColor("#c8323c")
UNGU_CETAK = QColor("#c0268c")
PUTIH = QColor("#f2f4f3")
JINGGA = QColor("#f0a53a")
MERAH_MUDA = QColor("#ff6b78")

WARNA_GELANG = {
    "hitam": "#1b1b1b", "cokelat": "#7a4a22", "merah": "#c9252b", "jingga": "#ee7d1a",
    "kuning": "#f3cf1d", "hijau": "#2c8a3e", "biru": "#2456b8", "ungu": "#7b3fa0",
    "abu-abu": "#8b8f94", "putih": "#f4f4f4", "emas": "#c79a35", "perak": "#c3c8cc",
}

# Pose probe saat disimpan di laci: (x ujung, y ujung, kemiringan).
SIMPAN = {"hitam": (523, 160, 0), "merah": (559, 160, 0)}
PANJANG_PROBE = 325


# --- Alat bantu ----------------------------------------------------------

def _gradasi(x1, y1, x2, y2, *warna):
    g = QLinearGradient(x1, y1, x2, y2)
    for i, w in enumerate(warna):
        g.setColorAt(i / (len(warna) - 1), QColor(w))
    return g


def _bulat(kotak, r):
    jalur = QPainterPath()
    jalur.addRoundedRect(kotak, r, r)
    return jalur


def _lingkaran(pusat, r):
    jalur = QPainterPath()
    jalur.addEllipse(pusat, r, r)
    return jalur


def _alfa(warna, alfa):
    w = QColor(warna)
    w.setAlpha(alfa)
    return w


def _teks(p, x, y, isi, ukuran, warna, sudut=0, tebal=False):
    p.save()
    p.translate(x, y)
    p.rotate(sudut)
    huruf = QFont("Segoe UI")
    huruf.setPixelSize(ukuran)
    huruf.setBold(tebal)
    huruf.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(huruf)
    p.setPen(QColor(warna))
    p.drawText(QRectF(-150, -30, 300, 60), Qt.AlignCenter, isi)
    p.restore()


_simpanan_bayangan = {}


def _bayangan(p, jalur, dx, dy, sebar, gelap):
    """Bayangan lembut. Hasilnya disimpan karena bentuk yang sama sering dipakai."""
    kotak = jalur.boundingRect().adjusted(-sebar - 2, -sebar - 2, sebar + 2, sebar + 2)
    kunci = (kotak.x(), kotak.y(), kotak.width(), kotak.height(),
             jalur.elementCount(), sebar, gelap)
    peta = _simpanan_bayangan.get(kunci)
    if peta is None:
        peta = QPixmap(math.ceil(kotak.width()), math.ceil(kotak.height()))
        peta.fill(Qt.transparent)
        q = QPainter(peta)
        q.setRenderHint(QPainter.Antialiasing)
        q.translate(-kotak.topLeft())
        # Mode Source: tiap lapisan mengganti yang di bawahnya, bukan menumpuk,
        # sehingga gelapnya naik mulus dari tepi luar ke dalam.
        q.setCompositionMode(QPainter.CompositionMode_Source)
        lapis = max(8, round(sebar * 1.5))
        for i in range(lapis, -1, -1):
            jauh = i / lapis
            warna = QColor(0, 0, 0, round(gelap * (1 - jauh) ** 2))
            q.setPen(QPen(warna, max(0.1, 2 * sebar * jauh), Qt.SolidLine,
                          Qt.RoundCap, Qt.RoundJoin))
            q.setBrush(warna)
            q.drawPath(jalur)
        q.end()
        _simpanan_bayangan[kunci] = peta
    p.drawPixmap(kotak.topLeft() + QPointF(dx, dy), peta)


_bintik = None


def _tekstur(p, jalur, kuat=0.5):
    """Bintik halus supaya plastik tidak terlihat rata."""
    global _bintik
    if _bintik is None:
        acak = random.Random(7)
        citra = QImage(160, 160, QImage.Format_ARGB32)
        for y in range(160):
            for x in range(160):
                nada = 255 if acak.random() < 0.5 else 0
                citra.setPixelColor(x, y, QColor(nada, nada, nada, acak.randint(0, 20)))
        _bintik = QPixmap.fromImage(citra)
    p.save()
    p.setClipPath(jalur)
    p.setOpacity(p.opacity() * kuat)
    p.drawTiledPixmap(jalur.boundingRect(), _bintik)
    p.restore()


def _cekung(p, kotak, r, dasar):
    """Lubang yang masuk ke dalam bodi: gelap di kiri atas, terang di kanan bawah."""
    p.fillPath(_bulat(kotak.adjusted(-2, -2, 2, 2), r + 2),
               _gradasi(kotak.left(), kotak.top(), kotak.right(), kotak.bottom(),
                        "#161a19", "#2c3331", "#7d8886"))
    jalur = _bulat(kotak, r)
    p.fillPath(jalur, dasar)
    p.save()
    p.setClipPath(jalur)
    for i in range(1, 9):
        p.strokePath(jalur.translated(3, 4), QPen(QColor(0, 0, 0, 16), i * 2.4))
    p.restore()


# --- Meja dan bodi -------------------------------------------------------

def ikon(ukuran):
    """Gambar ikon aplikasi: papan skala kecil dengan jarumnya."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.fillPath(_bulat(QRectF(3, 3, 58, 58), 12), _gradasi(3, 3, 61, 61, "#66716f", "#2f3837"))
    p.fillPath(_bulat(QRectF(9, 9, 46, 32), 5), QColor("#fbfaf5"))
    p.setPen(QPen(QColor("#dc4a4a"), 4))
    p.drawArc(QRectF(12, 16, 40, 40), 40 * 16, 100 * 16)
    p.setPen(QPen(QColor("#1d2124"), 3, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(32, 39), QPointF(41, 19))
    p.setPen(QPen(QColor("white"), 4, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(24, 51), QPointF(40, 51))
    p.end()
    return peta


def meja(p, kotak):
    """Alas kerja antistatik di atas meja, digambar di seluruh kotak ini."""
    p.fillRect(kotak, _gradasi(0, kotak.top(), 0, kotak.bottom(), tema.warna("#eef2f5"),
                               tema.warna("#c6d0d7")))
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    atas, bawah, tepi = tema.alas()
    jalur = _bulat(kotak.adjusted(6, 6, -8, -6), 14)
    _bayangan(p, jalur, 0, 2, 6, 70)
    p.fillPath(jalur, _gradasi(0, kotak.top(), 0, kotak.bottom(), atas, bawah))
    _tekstur(p, jalur, 0.8)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(tepi), 1.2))
    p.drawPath(_bulat(kotak.adjusted(12, 12, -14, -12), 10))
    p.setPen(QPen(QColor(255, 255, 255, 26 if tema.aktif else 120), 1))
    p.drawPath(jalur)
    p.restore()


def bodi(p):
    jalur = _bulat(BODI, 24)
    _bayangan(p, jalur, 10, 20, 30, 150)
    # Ketebalan bodi di sisi bawah dan kanan.
    for i in range(12, 0, -1):
        p.fillPath(jalur.translated(i * 0.35, i), QColor("#1f2524" if i > 2 else "#2b3231"))
    p.fillPath(jalur, _gradasi(BODI.left(), BODI.top(), BODI.right(), BODI.bottom(),
                               "#98a3a1", "#5d6866", "#2d3433"))
    dalam = _bulat(BODI.adjusted(3, 3, -3, -3), 21)
    p.fillPath(dalam, _gradasi(BODI.left(), BODI.top(), BODI.right(), BODI.bottom(),
                               "#66716f", "#525d5b", "#434c4b"))
    _tekstur(p, dalam)
    # Lekukan pegangan di atas laci probe.
    for i in range(5):
        y = 44 + i * 13
        p.setPen(QPen(QColor(0, 0, 0, 90), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(515, y), QPointF(567, y))
        p.setPen(QPen(QColor(255, 255, 255, 46), 1.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(515, y + 3), QPointF(567, y + 3))
    _cekung(p, LACI, 12, _gradasi(LACI.left(), 0, LACI.right(), 0,
                                  "#141817", "#262c2b", "#1b201f"))


# --- Papan skala ---------------------------------------------------------

def arah_jarum(posisi):
    """Sudut jarum dalam derajat, 0 = tegak lurus ke atas."""
    bagian = posisi + LENGKUNG * posisi * (1 - posisi)
    return SUDUT_KIRI + (SUDUT_KANAN - SUDUT_KIRI) * bagian


def titik_jarum(posisi, jarak):
    """Titik di sepanjang jarum, diukur dari porosnya."""
    a = math.radians(arah_jarum(posisi))
    return QPointF(POROS.x() + jarak * math.sin(a), POROS.y() - jarak * math.cos(a))


def titik_skala(posisi, r):
    """Perpotongan jarum dengan busur berjari-jari r (satuan gambar manual)."""
    a = math.radians(arah_jarum(posisi))
    ax, ay = math.sin(a), -math.cos(a)
    mx, my = POROS.x() - PUSAT.x(), POROS.y() - PUSAT.y()
    r *= SKALA_PAPAN
    b = mx * ax + my * ay
    t = -b + math.sqrt(b * b - mx * mx - my * my + r * r)
    return QPointF(POROS.x() + t * ax, POROS.y() + t * ay)


def _dari_manual(x, y):
    """Koordinat piksel di gambar manual menjadi koordinat di sini."""
    return QPointF(PUSAT.x() + (x - 397.4) * SKALA_PAPAN, PUSAT.y() + (y - 592.8) * SKALA_PAPAN)


def _derajat_busur(titik):
    return math.degrees(math.atan2(titik.x() - PUSAT.x(), PUSAT.y() - titik.y()))


def _busur(p, r, dari, ke, warna, tebal):
    """Busur di antara dua titik (hanya sudutnya yang dipakai)."""
    r *= SKALA_PAPAN
    a, b = _derajat_busur(dari), _derajat_busur(ke)
    p.setPen(QPen(warna, tebal, Qt.SolidLine, Qt.FlatCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(PUSAT.x() - r, PUSAT.y() - r, 2 * r, 2 * r),
              round((90 - b) * 16), round((b - a) * 16))


def _garis(p, posisi, r, panjang, warna, tebal):
    p.setPen(QPen(warna, tebal))
    p.drawLine(titik_skala(posisi, r), titik_skala(posisi, r + panjang))


def _angka(p, posisi, r, isi, ukuran, warna, tebal=False):
    t = titik_skala(posisi, r)
    _teks(p, t.x(), t.y(), isi, ukuran, warna, _derajat_busur(t), tebal)


# Setiap skala: jari-jari busur, arah garis (1 = ke luar, -1 = ke dalam), panjang
# garis (kecil, sedang, tertulis), jari-jari angka, ukuran huruf, dan warna.
_BENTUK = {
    "OHM": (497.5, 1, (7, 10, 14), 522, 11, TINTA),
    "V": (476, -1, (8, 11, 14), None, 10, TINTA),
    "AC10": (398, 1, (6, 9, 12), None, 0, UNGU_CETAK),
    "C": (391.8, -1, (6, 6, 11), 373, 9, TINTA),
    "LI": (295, 1, (5, 7, 11), 313.5, 8, TINTA),
    "LV": (290.5, -1, (6, 9, 11), 270.5, 8, TINTA),
    "HFE": (263, -1, (6, 9, 11), 243.5, 8, MERAH_CETAK),
    "DB": (236, -1, (6, 6, 11), 216, 8, UNGU_CETAK),
}
_ANGKA_VOLT = {"V250": 454, "V50": 436.5, "V10": 419}
# Garis yang sedikit lebih panjang walaupun angkanya tidak ditulis.
_SEDANG = {
    "OHM": {3, 4, 6, 7, 8, 9, 15, 25, 40, 60, 70, 80, 90, 300, 400},
    "V": set(range(25, 250, 50)), "AC10": {1, 3, 5, 7, 9}, "LI": set(range(15)),
    "LV": {0.5, 1.5, 2.5}, "HFE": {300, 400}, "C": set(), "DB": set(),
}

# Nama skala di tepi papan, dengan garis penghubung ke busurnya (koordinat gambar
# manual): ujung busur, sudut, ujung garis, lalu tulisan dan letaknya.
_NAMA_SKALA = {
    "OHM": (((85, 205.8), (67.5, 205.8), (67.5, 192), "Ω", (78, 196)),
            ((712.5, 207), (730, 207), (730, 193), "Ω", (720, 197))),
    "V": (((86.3, 232), (67.5, 232), (67.5, 253), "V·A", (87, 246)),
          ((705.5, 232), (728.8, 232), (728.8, 253), "V·A", (709, 246))),
    "AC10": (((134.5, 293.3), (58, 293.3), (58, 272), "AC10V", (94, 280)),
             ((661, 295), (737, 295), (737, 273), "AC10V", (701, 282))),
    "C": (((135, 301.5), (58, 301.5), (58, 323), "C(µF)", (92, 315)),
          ((661, 302.5), (736, 302.5), (736, 324), "C(µF)", (704, 316))),
    "LI": (((203.8, 368), (149.5, 368), (149.5, 347), "ICEO", (171, 355)),
           ((588.8, 368.8), (688, 368.8), (688, 347), "LI(µA·mA)", (640, 355))),
    "LV": (((204.5, 373), (149.5, 373), (149.5, 394), "LV", (166, 386)),
           ((588.8, 374.5), (643.8, 374.5), (643.8, 395), "LV(V)", (620, 387))),
    "HFE": (((221, 394.5), (187, 394.5), (187, 416), "hFE", (206, 408)), None),
    "DB": (None, ((533.8, 400.8), (575, 400.8), (575, 416), "dB", (560, 412))),
}
_NAMA_NULL = (((185.8, 316.8), (125.5, 316.8), (125.5, 338), "NULL", (149, 330)),
              ((607.5, 318), (668, 318), (668, 339), "±DCV", (640, 331)))


def _nama_skala(p, sisi, warna):
    ujung, sudut, akhir, isi, letak = sisi
    p.setPen(QPen(warna, 1))
    p.drawPolyline(QPolygonF([_dari_manual(*ujung), _dari_manual(*sudut),
                              _dari_manual(*akhir)]))
    t = _dari_manual(*letak)
    _teks(p, t.x(), t.y(), isi, 10, warna)


def _tulis_angka_skala(kunci, angka):
    if kunci == "C" and 0 < angka < 1:
        return f"{angka:g}"[1:]  # .05 seperti di papan asli
    tanda = "+" if kunci == "DB" and angka > 0 else ""
    return tanda + f"{angka:g}".replace("-", "−")


def _skala(p, kunci, warna=None):
    """Satu busur lengkap dengan garis dan angkanya. warna diisi untuk sorotan."""
    r, arah, panjang, r_angka, ukuran, asli = _BENTUK[kunci]
    tebal = warna is not None
    warna = warna or asli
    baris = "V250" if kunci == "V" else kunci
    garis, tertulis = meter.GARIS[baris], meter.TERTULIS[baris]

    kiri, kanan = _NAMA_SKALA[kunci]
    posisi = [meter.posisi_angka(baris, a) for a in garis]
    dari = _dari_manual(*kiri[0]) if kiri else titik_skala(min(posisi) - 0.02, r)
    ke = _dari_manual(*kanan[0]) if kanan else titik_skala(max(posisi) + 0.004, r)
    _busur(p, r, dari, ke, warna, 1.5 if tebal else 1.1)
    for sisi in (kiri, kanan):
        if sisi:
            _nama_skala(p, sisi, warna)

    for a, x in zip(garis, posisi):
        jenis = 2 if a in tertulis else 1 if a in _SEDANG[kunci] else 0
        _garis(p, x, r, arah * panjang[jenis], warna, (0.75, 0.9, 1.5)[jenis])
    if kunci == "OHM":
        _garis(p, 0, r, panjang[2], warna, 1.5)
        # Angka di ujung kiri terlalu rapat, jadi letaknya ditiru persis dari aslinya.
        p.setPen(QPen(warna, 0.8))
        for titik in (((81, 152), (101, 191)), ((89.5, 147), (100, 175), (107, 187))):
            p.drawPolyline(QPolygonF([_dari_manual(*t) for t in titik]))
        for isi, x, y, besar, miring in (("∞", 79, 174, 13, -33), ("2k", 72, 143, 9, -38),
                                         ("1k", 98, 137, 9, -36)):
            t = _dari_manual(x, y)
            _teks(p, t.x(), t.y(), isi, besar, warna, miring, tebal)
        tertulis = [a for a in tertulis if a < 1000]
    if r_angka:
        for a in tertulis:
            geser = {("OHM", 500): 0.006, ("OHM", 200): 0.012, ("C", 10): 0.018,
                     ("C", 5): -0.008, ("DB", 0): 0.022, ("DB", -10): -0.04,
                     ("HFE", 1000): 0.03}.get((kunci, a), 0)
            _angka(p, meter.posisi_angka(baris, a) + geser, r_angka,
                   _tulis_angka_skala(kunci, a), ukuran, warna, tebal)


def _baris_volt(p, baris, warna, tebal):
    for a in meter.TERTULIS[baris]:
        _angka(p, meter.posisi_angka(baris, a), _ANGKA_VOLT[baris], f"{a:g}", 10, warna, tebal)


def _balok_null(p, warna):
    """Deretan balok merah ±DCV. Celahnya adalah garis baca, 1 V atau 0,2 V."""
    p.setPen(Qt.NoPen)
    p.setBrush(warna)
    for i in range(-27, 27):
        awal = i + (0.17 if i % 5 == 0 else 0.10)
        akhir = i + 1 - (0.17 if (i + 1) % 5 == 0 else 0.10)
        a, b = (meter.posisi_angka("N25", x) for x in (awal, akhir))
        p.drawPolygon(QPolygonF([titik_skala(a, 344.5), titik_skala(b, 344.5),
                                 titik_skala(b, 334.5), titik_skala(a, 334.5)]))


def _angka_null(p, baris, warna, tebal):
    r = 357 if baris == "N25" else 325.5
    for a in meter.TERTULIS[baris]:
        isi = f"{a:+g}".replace("-", "−") if a else "0"
        _angka(p, meter.posisi_angka(baris, a), r, isi, 8, warna, tebal)


def pelat(p):
    """Kertas skala di balik kaca."""
    p.fillPath(_bulat(JENDELA, 8), _gradasi(0, JENDELA.top(), 0, JENDELA.bottom(),
                                            "#fbfaf5", "#f6f4ec", "#e9e6dc"))
    _busur(p, 488.5, titik_skala(-0.012, 488), titik_skala(1.012, 488),
           QColor("#dc4a4a"), 11 * SKALA_PAPAN)
    for kunci in _BENTUK:
        _skala(p, kunci)
    for baris in _ANGKA_VOLT:
        _baris_volt(p, baris, TINTA, False)
    _balok_null(p, MERAH_CETAK)
    for sisi in _NAMA_NULL:
        _nama_skala(p, sisi, MERAH_CETAK)
    for baris in ("N25", "N5"):
        _angka_null(p, baris, MERAH_CETAK, False)
    _teks(p, 92, 279, "MULTITESTER", 9, TINTA)
    _teks(p, 92, 293, "YX360TRF", 14, TINTA, tebal=True)
    _teks(p, 104, 308, "20 kΩ/V DC   9 kΩ/V AC", 9, TINTA)
    _teks(p, 92, 320, "SIMULATOR", 9, MERAH_CETAK, tebal=True)
    p.fillPath(_bulat(QRectF(394, 278, 80, 28), 4), MERAH_CETAK)
    _teks(p, 434, 286, "FUSE & DIODE", 8, "white", tebal=True)
    _teks(p, 434, 298, "PROTECTION", 8, "white", tebal=True)


def sorotan(p, batas):
    """Skala yang harus dibaca, digambar ulang tebal berwarna biru."""
    if batas.baris in ("N25", "N5"):
        _balok_null(p, SOROT)
        for sisi in _NAMA_NULL:
            _nama_skala(p, sisi, SOROT)
        _angka_null(p, batas.baris, SOROT, True)
    elif batas.baris in _ANGKA_VOLT:
        _skala(p, "V", SOROT)
        _baris_volt(p, batas.baris, SOROT, True)
    else:
        _skala(p, batas.baris, SOROT)
        if batas.baris == "AC10":
            _baris_volt(p, "V10", SOROT, True)


def jarum(p, posisi):
    sudut = math.radians(arah_jarum(posisi))
    nx, ny = math.cos(sudut), math.sin(sudut)  # arah tegak lurus jarum
    pangkal, ujung = titik_jarum(posisi, 30), titik_skala(posisi, 508)
    bentuk = QPolygonF([QPointF(pangkal.x() + nx * 1.7, pangkal.y() + ny * 1.7),
                        QPointF(ujung.x() + nx * 0.55, ujung.y() + ny * 0.55),
                        QPointF(ujung.x() - nx * 0.55, ujung.y() - ny * 0.55),
                        QPointF(pangkal.x() - nx * 1.7, pangkal.y() - ny * 1.7)])
    p.setPen(Qt.NoPen)
    for geser, alfa in ((3, 26), (4, 26), (5, 20)):
        p.setBrush(QColor(0, 0, 0, alfa))
        p.drawPolygon(bentuk.translated(geser, geser * 0.8))
    p.setBrush(QColor("#c0201a"))
    p.drawPolygon(bentuk)


def kaca(p):
    """Semua yang berada di atas jarum: rumah kumparan, kaca, dan bingkai."""
    jalur = _bulat(JENDELA, 8)
    p.save()
    p.setClipPath(jalur)
    # Rumah kumparan di poros jarum.
    kubah = _lingkaran(POROS, 44)
    _bayangan(p, kubah, 3, 3, 8, 70)
    p.fillPath(kubah, _gradasi(220, 0, 310, 0, "#3a4240", "#8d9896", "#4d5654", "#252b2a"))
    p.save()
    p.setClipPath(kubah, Qt.IntersectClip)
    p.setPen(QPen(QColor(0, 0, 0, 70), 1.4))
    for x in range(224, 310, 7):
        p.drawLine(QPointF(x, 270), QPointF(x, 340))
    p.restore()
    p.setPen(QPen(QColor(255, 255, 255, 70), 1))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(POROS, 43, 43)
    # Pantulan cahaya, dibuat tipis agar angka tetap mudah dibaca.
    for x, lebar, alfa in ((70, 120, 60), (215, 34, 46)):
        pita = QPolygonF([QPointF(x + 130, 34), QPointF(x + 130 + lebar, 34),
                          QPointF(x + lebar - 60, 336), QPointF(x - 60, 336)])
        p.setPen(Qt.NoPen)
        p.setBrush(_gradasi(0, 34, 0, 336, QColor(255, 255, 255, alfa),
                            QColor(255, 255, 255, 8), QColor(255, 255, 255, 26)))
        p.drawPolygon(pita)
    # Bayangan bingkai pada kertas.
    for i in range(1, 8):
        p.strokePath(jalur.translated(2, 3), QPen(QColor(0, 0, 0, 13), i * 2.6))
    p.restore()
    # Bingkai plastik bening.
    p.strokePath(_bulat(JENDELA.adjusted(-3, -3, 3, 3), 11),
                 QPen(QColor(18, 22, 21, 200), 8))
    p.strokePath(_bulat(JENDELA.adjusted(-3, -3, 3, 3), 11),
                 QPen(_gradasi(40, 34, 490, 336, QColor(255, 255, 255, 220),
                               QColor(190, 202, 200, 90), QColor(255, 255, 255, 130)), 5))
    p.strokePath(_bulat(JENDELA.adjusted(-6, -6, 6, 6), 14),
                 QPen(QColor(255, 255, 255, 60), 1))


SEKRUP = QPointF(265, 341)


def sekrup(p, sudut):
    """Pengatur nol jarum. sudut: putaran celahnya."""
    pusat, x, y = SEKRUP, SEKRUP.x(), SEKRUP.y()
    _bayangan(p, _lingkaran(pusat, 13), 2, 3, 5, 80)
    p.fillPath(_lingkaran(pusat, 13), _gradasi(x - 9, y - 9, x + 9, y + 9,
                                               "#6d7876", "#343c3a", "#1c2120"))
    p.fillPath(_lingkaran(pusat, 10), _gradasi(x - 7, y - 7, x + 7, y + 7,
                                               "#2a302f", "#454e4c"))
    a = math.radians(sudut)
    dx, dy = 6.5 * math.cos(a), 6.5 * math.sin(a)
    p.setPen(QPen(QColor("#0f1211"), 3, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x - dx, y - dy), QPointF(x + dx, y + dy))


R_ADJ = 35
DAERAH_ADJ = QRectF(ADJ.x() - 46, ADJ.y() - 44, 100, 104)


def _gerigi():
    titik = QPolygonF()
    for i in range(144):
        a = math.radians(i * 2.5)
        jari = R_ADJ + (1.8 if i % 4 < 2 else -0.6)
        titik.append(QPointF(jari * math.cos(a), jari * math.sin(a)))
    jalur = QPainterPath()
    jalur.addPolygon(titik)
    jalur.closeSubpath()
    return jalur


GERIGI = _gerigi()


def kenop_adj(p, sudut, sorot=False):
    """Kenop 0 ohm. sorot=True memberi cincin kuning sebagai petunjuk."""
    x, y, r = ADJ.x(), ADJ.y(), R_ADJ
    _bayangan(p, _lingkaran(ADJ, r), 5, 9, 14, 160)
    putar = QTransform().translate(x, y).rotate(sudut)
    jalur = putar.map(GERIGI)
    for i in range(6, 0, -2):
        p.fillPath(jalur.translated(i * 0.4, i), QColor("#151918"))
    p.fillPath(jalur, _gradasi(x - r, y - r, x + r, y + r, "#7a8583", "#3b4442", "#1d2221"))
    p.fillPath(_lingkaran(ADJ, r - 6), _gradasi(x - 22, y - 22, x + 22, y + 22,
                                                "#38403e", "#4d5755", "#606b69"))
    kilau = QRadialGradient(QPointF(x - 10, y - 12), 26)
    kilau.setColorAt(0, QColor(255, 255, 255, 50))
    kilau.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillPath(_lingkaran(ADJ, r - 6), kilau)
    p.setPen(QPen(QColor("#f2f4f3"), 3, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(putar.map(QPointF(0, -r + 10)), putar.map(QPointF(0, -r + 18)))
    if sorot:
        p.setPen(QPen(JINGGA, 3))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(ADJ, r + 5, r + 5)


# --- Sakelar putar -------------------------------------------------------

def sudut_sakelar(indeks):
    """Derajat searah jarum jam dari atas."""
    return -5 + indeks * 360 / len(meter.POSISI_SAKELAR)


def _titik_sakelar(sudut, r):
    a = math.radians(sudut)
    return QPointF(KENOP.x() + r * math.sin(a), KENOP.y() - r * math.cos(a))


# Bagian alat untuk latihan mengenal: (nama, letak cincin penunjuknya).
BAGIAN = {
    "papan": ("papan skala", JENDELA),
    "sekrup": ("sekrup pengatur nol jarum", QRectF(247, 323, 36, 36)),
    "adj": ("kenop 0Ω ADJ", QRectF(396, 316, 80, 80)),
    "sakelar": ("sakelar pemilih", QRectF(144, 424, 156, 156)),
    "merah": ("probe merah", QRectF(541, 154, 36, 340)),
    "hitam": ("probe hitam", QRectF(505, 154, 36, 340)),
    "DCV": ("kelompok DCV", QRectF(88, 380, 92, 190)),
    "ACV": ("kelompok ACV", QRectF(256, 388, 92, 106)),
    "OHM": ("kelompok Ω", QRectF(210, 552, 124, 76)),
    "DCA": ("kelompok DCA", QRectF(118, 566, 98, 62)),
    "OFF": ("posisi OFF", QRectF(304, 526, 46, 28)),
}

# Tulisan di materi pelajaran yang menunjuk ke bagiannya.
ISTILAH = {
    "sakelar pemilih": "sakelar", "papan skala": "papan", "0Ω ADJ": "adj", "sekrup kecil": "sekrup",
    "sekrup pengatur nol": "sekrup", "probe merah": "merah", "probe hitam": "hitam", "DCV": "DCV",
    "ACV": "ACV", "DCA": "DCA", "OFF": "OFF", "posisi Ω": "OHM", "batas Ω": "OHM", "skala Ω": "papan",
    "angka di sakelar": "sakelar", "kaca pembesar": "papan",
}


def penunjuk(p, bagian):
    """Bingkai kuning di sekeliling sebuah bagian alat."""
    kotak = BAGIAN[bagian][1]
    p.setBrush(Qt.NoBrush)
    for lebar, alfa in ((9, 70), (4, 255)):
        p.setPen(QPen(QColor(255, 190, 40, alfa), lebar))
        p.drawRoundedRect(kotak, 14, 14)


def panel(p):
    _cekung(p, PANEL, 12, _gradasi(0, PANEL.top(), 0, PANEL.bottom(), "#2b3231", "#353d3c"))
    # (indeks awal, indeks akhir, warna, tulisan, x, y)
    kelompok = ((15, 21, PUTIH, "DCV", 76, 386), (0, 1, JINGGA, "", 0, 0),
                (2, 5, MERAH_MUDA, "ACV", 362, 404), (8, 11, JINGGA, "Ω", 352, 616),
                (12, 14, PUTIH, "DCA", 78, 622))
    for awal, akhir, warna, isi, x, y in kelompok:
        r = 131
        a, b = sudut_sakelar(awal) - 6, sudut_sakelar(akhir) + 6
        p.setPen(QPen(_alfa(warna, 120), 1.4, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(KENOP.x() - r, KENOP.y() - r, 2 * r, 2 * r),
                  round((90 - b) * 16), round((b - a) * 16))
        if isi:
            _teks(p, x, y, isi, 17, warna, tebal=True)
    _teks(p, 436, 412, "0Ω ADJ", 13, JINGGA, tebal=True)
    segitiga = QPainterPath()
    segitiga.addPolygon(QPolygonF([QPointF(436, 536), QPointF(454, 566), QPointF(418, 566)]))
    segitiga.closeSubpath()
    p.setPen(QPen(JINGGA, 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(JINGGA)
    p.drawPath(segitiga)
    _teks(p, 436, 556, "!", 20, "#22282a", tebal=True)
    _teks(p, 436, 588, "MAKS", 11, PUTIH, tebal=True)
    _teks(p, 436, 604, "DC 1000 V", 11, PUTIH)
    _teks(p, 436, 619, "AC 750 V", 11, PUTIH)
    for i, (isi, _) in enumerate(meter.POSISI_SAKELAR):
        warna = (JINGGA if i < 2 or 8 <= i <= 11 else MERAH_MUDA if i < 6 else PUTIH)
        p.setPen(QPen(warna, 3, Qt.SolidLine, Qt.RoundCap))
        a = sudut_sakelar(i)
        p.drawLine(_titik_sakelar(a, 85), _titik_sakelar(a, 92))
        t = _titik_sakelar(a, 111)
        if i == meter.INDEKS_50U:
            isi = "0,1/50µ"
            t.setX(t.x() - 8)
        elif i == meter.INDEKS_C:
            _teks(p, t.x() + 30, t.y() + 13, "×100k", 11, JINGGA, tebal=True)
        _teks(p, t.x(), t.y(), isi, 13, warna, tebal=True)


def label_terpilih(p, indeks):
    """Cahaya lembut di belakang posisi sakelar yang sedang dipilih."""
    t = _titik_sakelar(sudut_sakelar(indeks), 111)
    isi = meter.POSISI_SAKELAR[indeks][0]
    lebar = max(34, 18 + 8 * len(isi))
    if indeks == meter.INDEKS_50U:
        isi, lebar = "0,1/50µ", 62
        t.setX(t.x() - 8)
    kotak = QRectF(t.x() - lebar / 2, t.y() - 11, lebar, 22)
    p.fillPath(_bulat(kotak, 11), QColor("#f2f4f3"))
    _teks(p, t.x(), t.y(), isi, 13, "#1d2321", tebal=True)


def kenop(p, sudut):
    x, y, r = KENOP.x(), KENOP.y(), R_KENOP
    piringan = _lingkaran(KENOP, r)
    _bayangan(p, piringan, 6, 11, 14, 170)
    for i in range(8, 0, -2):
        p.fillPath(piringan.translated(i * 0.35, i), QColor("#121615"))
    p.fillPath(piringan, _gradasi(x - r * .7, y - r * .7, x + r * .7, y + r * .7,
                                  "#88938f", "#4a5452", "#232928"))
    p.fillPath(_lingkaran(KENOP, r - 4), _gradasi(x - r * .7, y - r * .7, x + r * .7,
                                                  y + r * .7, "#3d4644", "#4d5755", "#5b6664"))
    # Sirip pegangan. Sisi yang menghadap cahaya dibuat lebih terang.
    a = math.radians(sudut)
    terang = 0.6 * math.cos(a) + 0.8 * math.sin(a)

    def nada(n):
        n = max(20, min(200, round(n)))
        return QColor(n, min(255, n + 9), min(255, n + 7))

    sirip = _bulat(QRectF(-20, -r + 5, 40, 2 * r - 10), 15)
    p.save()
    p.setClipPath(_lingkaran(KENOP, r - 3))
    p.translate(KENOP)
    p.save()
    p.translate(4, 7)
    p.rotate(sudut)
    for lebar in (9, 6, 3):
        p.strokePath(sirip, QPen(QColor(0, 0, 0, 34), lebar))
    p.fillPath(sirip, QColor(0, 0, 0, 90))
    p.restore()
    p.rotate(sudut)
    g = QLinearGradient(-20, 0, 20, 0)
    g.setColorAt(0, nada(86 + 82 * terang))
    g.setColorAt(0.2, nada(92 + 26 * terang))
    g.setColorAt(0.8, nada(84 - 18 * terang))
    g.setColorAt(1, nada(74 - 62 * terang))
    p.fillPath(sirip, g)
    p.setPen(QPen(QColor(0, 0, 0, 120), 7, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -r + 15), QPointF(0, -r + 38))
    p.setPen(QPen(QColor("white"), 4.6, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(0, -r + 15), QPointF(0, -r + 38))
    p.restore()


# --- Probe dan kabel -----------------------------------------------------

_KULIT = {"hitam": ("#0b0c0d", "#6a6e72", "#2a2c2f", "#08090a"),
          "merah": ("#7a0d14", "#ff7277", "#dc222d", "#6a0a10")}


def _badan_probe():
    jalur = QPainterPath(QPointF(-3.5, 24))
    for x, y in ((-7.5, 46), (-12, 47), (-12, 55), (-9.5, 57), (-10, 150), (-8, 300),
                 (-4.5, 306), (-4, PANJANG_PROBE), (4, PANJANG_PROBE), (4.5, 306), (8, 300),
                 (10, 150), (9.5, 57), (12, 55), (12, 47), (7.5, 46), (3.5, 24)):
        jalur.lineTo(x, y)
    jalur.closeSubpath()
    return jalur


BADAN_PROBE = _badan_probe()


def probe(p, warna, x, y, sudut):
    p.save()
    p.translate(x + 7, y + 10)
    p.rotate(sudut)
    _bayangan(p, BADAN_PROBE, 0, 0, 9, 95)
    p.restore()

    p.save()
    p.translate(x, y)
    p.rotate(sudut)
    p.setPen(Qt.NoPen)
    p.setBrush(_gradasi(-2.4, 0, 2.4, 0, "#83898d", "#ffffff", "#8d9397", "#565b5f"))
    p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(2.2, 8), QPointF(2.2, 26),
                             QPointF(-2.2, 26), QPointF(-2.2, 8)]))
    p.setBrush(_gradasi(-11, 0, 11, 0, *_KULIT[warna]))
    p.drawPath(BADAN_PROBE)
    for i in range(12):
        yy = 66 + i * 7
        p.setPen(QPen(QColor(0, 0, 0, 95), 1.8))
        p.drawLine(QPointF(-9.3, yy), QPointF(9.3, yy))
        p.setPen(QPen(QColor(255, 255, 255, 50), 0.9))
        p.drawLine(QPointF(-8.5, yy + 1.7), QPointF(6, yy + 1.7))
    p.restore()


def ekor_probe(x, y, sudut, panjang=PANJANG_PROBE):
    a = math.radians(sudut)
    return QPointF(x - panjang * math.sin(a), y + panjang * math.cos(a))


def kabel(p, warna, pose, simpan, dasar=630, panjang=PANJANG_PROBE):
    """Kabel lentur dari dasar laci ke ekor probe."""
    x, y, sudut = pose
    keluar = max(0.0, min(1.0, (x - simpan[0]) / 90))  # 0 = probe masih di laci
    pangkal = QPointF(simpan[0], dasar)
    ekor = ekor_probe(x, y, sudut, panjang)
    a = math.radians(sudut)
    jalur = QPainterPath(pangkal)
    jalur.cubicTo(QPointF(pangkal.x() + 14 + 40 * keluar, pangkal.y() - 45 + 88 * keluar),
                  QPointF(ekor.x() - 14 - 60 * math.sin(a), ekor.y() + 45 + 60 * keluar), ekor)
    gelap, terang, inti, _ = _KULIT[warna]
    bulat = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.strokePath(jalur.translated(4, 6), QPen(QColor(0, 0, 0, 45), 8, *bulat))
    p.strokePath(jalur, QPen(QColor(gelap), 7, *bulat))
    p.strokePath(jalur, QPen(QColor(inti), 5, *bulat))
    p.strokePath(jalur.translated(-0.9, -1.2), QPen(_alfa(terang, 170), 1.4, *bulat))
