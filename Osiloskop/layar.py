"""Isi layar osiloskop, digambar pada bidang 320 x 234 seperti LCD aslinya."""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPen, QPolygonF

import satuan
from bantuan import BAGIAN
from osilo import KOLOM, WAKTU_DIV

LEBAR, TINGGI = 320, 234
KIRI, ATAS, KOTAK = 10, 14, 25          # sudut kisi dan ukuran satu kotak
KISI = QRectF(KIRI, ATAS, 10 * KOTAK, 8 * KOTAK)
PUSAT = KISI.center()
_LANGKAH = 250 / KOLOM
SEL_MENU = [QRectF(264, 14 + 40 * i, 56, 40) for i in range(5)]

WARNA = (QColor("#f1ee7d"), QColor("#6cb9ee"))
WARNA_MATH = QColor("#ff6a5c")
WARNA_ACUAN = {"A": QColor("#d9d9d9"), "B": QColor("#c58bff")}
TERANG, REDUP = QColor("#e8eef2"), QColor("#7f8c95")


def _teks(p, kotak, isi, ukuran=9, warna=TERANG, rata=Qt.AlignCenter, tebal=False):
    h = QFont("Consolas")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    h.setHintingPreference(QFont.PreferNoHinting)
    p.setFont(h)
    p.setPen(warna)
    p.drawText(kotak, int(rata | Qt.AlignVCenter), isi)


def _x(div):
    return PUSAT.x() + div * KOTAK


def _y(div):
    return PUSAT.y() - div * KOTAK


def gambar(p, o):
    if not o.siap:
        _belum_siap(p, o.memuat)
        return
    p.fillRect(QRectF(0, 0, LEBAR, TINGGI), QColor("#060407"))
    _kisi(p, o.kisi)
    p.save()
    p.setClipRect(KISI.adjusted(-0.5, -0.5, 0.5, 0.5), Qt.IntersectClip)
    _gelombang(p, o)
    if o.mode == "Window":
        _daerah_zoom(p, o)
    if o.kursor:
        _kursor(p, o)
    p.restore()
    _penanda(p, o)
    _atas(p, o)
    _bawah(p, o)
    _menu(p, o)
    if o.pesan:
        kotak = QRectF(KIRI + 4, ATAS + 180, 242, 15)
        p.fillRect(kotak, QColor(20, 40, 60, 230))
        _teks(p, kotak, o.pesan, 10, QColor("#ffffff"))
    if o.bantuan:
        _bantuan(p, o)


def _belum_siap(p, memuat):
    """Layar mati, atau tulisan pembuka sesaat setelah POWER ditekan."""
    p.fillRect(QRectF(0, 0, LEBAR, TINGGI), QColor("#060407" if memuat else "#17181c"))
    if memuat:
        _teks(p, QRectF(0, TINGGI / 2 - 26, LEBAR, 26), "GW INSTEK", 20, tebal=True)
        _teks(p, QRectF(0, TINGGI / 2 + 4, LEBAR, 16), "GDS-1022", 11)


def _kisi(p, jenis):
    p.setPen(QPen(QColor("#8b8d92"), 0.8, Qt.DotLine))
    p.setBrush(Qt.NoBrush)
    p.drawRect(KISI)
    if jenis == 2:
        return
    p.setPen(QPen(QColor("#6a6c72"), 0.9))
    titik = QPolygonF()
    if jenis == 0:
        for i in range(1, 10):
            for j in range(41):
                titik.append(QPointF(KIRI + i * KOTAK, ATAS + j * 5))
        for j in range(1, 8):
            for i in range(51):
                titik.append(QPointF(KIRI + i * 5, ATAS + j * KOTAK))
    p.drawPoints(titik)
    p.setPen(QPen(QColor("#8b8d92"), 0.6))
    p.drawLine(QPointF(PUSAT.x(), ATAS), QPointF(PUSAT.x(), ATAS + 200))
    p.drawLine(QPointF(KIRI, PUSAT.y()), QPointF(KIRI + 250, PUSAT.y()))
    for i in range(51):
        p.drawLine(QPointF(KIRI + i * 5, PUSAT.y() - 1.5), QPointF(KIRI + i * 5, PUSAT.y() + 1.5))
    for j in range(41):
        p.drawLine(QPointF(PUSAT.x() - 1.5, ATAS + j * 5), QPointF(PUSAT.x() + 1.5, ATAS + j * 5))


def _tinta(warna, kontras, alfa=1.0):
    w = QColor(warna)
    w.setAlphaF(min(1.0, (0.35 + 0.065 * kontras) * alfa))
    return w


def _garis(p, titik, warna, vektor, tebal=1.1):
    p.setPen(QPen(warna, tebal if vektor else 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if vektor:
        p.drawPolyline(titik)
    else:
        p.drawPoints(titik)


def _titik_rekam(r, k):
    """Titik-titik satu kanal. Kolom yang sinyalnya rapat menjadi garis tegak."""
    hasil = QPolygonF()
    skala, dasar = KOTAK / k.volt_div, PUSAT.y() - k.posisi * KOTAK
    for i, (v, lo, hi) in enumerate(zip(r.v, r.lo, r.hi)):
        x = KIRI + i * _LANGKAH
        if (hi - lo) * skala > 1.2:
            hasil.append(QPointF(x, dasar - lo * skala))
            hasil.append(QPointF(x, dasar - hi * skala))
        else:
            hasil.append(QPointF(x, dasar - v * skala))
    return hasil


def _gelombang(p, o):
    if o.mode == "XY":
        _xy(p, o)
        return
    for nama, data in o.acuan.items():
        if data and o.acuan_nyala[nama]:
            _garis(p, QPolygonF([QPointF(KIRI + i * _LANGKAH, _y(y)) for i, y in enumerate(data)]),
                   _tinta(WARNA_ACUAN[nama], o.kontras), True, 0.9)
    if o.kumpul:
        for lama in o.jejak[:-1]:
            for i in (1, 0):
                if lama[i] and o.kanal[i].nyala:
                    _garis(p, _titik_rekam(lama[i], o.kanal[i]),
                           _tinta(WARNA[i], o.kontras, 0.3), o.vektor)
    fft = o.math and o.op == "FFT"
    for i in (1, 0):
        k = o.kanal[i]
        if k.nyala and o.rekam[i]:
            _garis(p, _titik_rekam(o.rekam[i], k), _tinta(WARNA[i], o.kontras, 0.35 if fft else 1),
                   o.vektor)
    if fft and o.spektrum:
        db = (20, 10, 5, 2, 1)[o.i_db]
        _garis(p, QPolygonF([QPointF(KIRI + i, _y(max(x / db + o.math_posisi, -4.2)))
                             for i, x in enumerate(o.spektrum[:251])]),
               _tinta(WARNA_MATH, o.kontras), True)
    hasil = o.gelombang_math()
    if hasil:
        _garis(p, QPolygonF([QPointF(KIRI + i * _LANGKAH, _y(v / o.math_div + o.math_posisi))
                             for i, v in enumerate(hasil)]),
               _tinta(WARNA_MATH, o.kontras), o.vektor)


def _xy(p, o):
    a, b = o.rekam
    if a and b:
        k1, k2 = o.kanal
        titik = QPolygonF([QPointF(_x(x / k1.volt_div + k1.posisi), _y(y / k2.volt_div + k2.posisi))
                           for x, y in zip(a.v, b.v)])
        _garis(p, titik, _tinta(WARNA[0], o.kontras), o.vektor)


def _daerah_zoom(p, o):
    lebar = 5 * WAKTU_DIV[o.i_jendela] / o.waktu_div
    tengah = o.geser_jendela / o.waktu_div
    p.setPen(QPen(QColor("#9fb4c2"), 1))
    p.fillRect(QRectF(_x(tengah - lebar), ATAS, 2 * lebar * KOTAK, 200), QColor(160, 190, 210, 26))
    for x in (tengah - lebar, tengah + lebar):
        p.drawLine(QPointF(_x(x), ATAS), QPointF(_x(x), ATAS + 200))


def _kursor(p, o):
    warna = (*WARNA, WARNA_MATH)[o.kursor_sumber]
    for i in (0, 1):
        aktif = o.kursor_pilih in (i, 2)
        p.setPen(QPen(warna if aktif else REDUP, 1.1, Qt.DashLine))
        if o.sumbu == "X":
            p.drawLine(QPointF(_x(o.x[i]), ATAS), QPointF(_x(o.x[i]), ATAS + 200))
        else:
            p.drawLine(QPointF(KIRI, _y(o.y[i])), QPointF(KIRI + 250, _y(o.y[i])))


def _segitiga(p, x, y, arah, warna):
    """Panah kecil. arah: 'kanan', 'kiri', atau 'bawah'."""
    bentuk = {"kanan": ((-6, -4), (-6, 4), (0, 0)), "kiri": ((6, -4), (6, 4), (0, 0)),
              "bawah": ((-4, -6), (4, -6), (0, 0))}[arah]
    p.setPen(Qt.NoPen)
    p.setBrush(warna)
    p.drawPolygon(QPolygonF([QPointF(x + a, y + b) for a, b in bentuk]))


def _penanda(p, o):
    for i, k in enumerate(o.kanal):
        if k.nyala and o.mode != "XY":
            y = _y(min(max(k.posisi, -4), 4))
            _segitiga(p, KIRI, y, "kanan", WARNA[i])
            _teks(p, QRectF(-3, y - 11, 12, 10), str(i + 1), 9, WARNA[i], tebal=True)
    if o.math and o.mode != "XY":
        y = _y(min(max(o.math_posisi, -4), 4))
        _segitiga(p, KIRI, y, "kanan", WARNA_MATH)
        _teks(p, QRectF(-3, y + 1, 12, 10), "M", 9, WARNA_MATH, tebal=True)
    if o.level_div is not None and o.mode != "XY" and not o.roll:
        _segitiga(p, KIRI + 250, _y(min(max(o.level_div, -4), 4)), "kiri",
                  WARNA[o.picu == "CH2"])
    if o.mode != "XY" and not o.roll:
        x = min(max(-o.tengah / o.waktu_div, -5), 5)
        _segitiga(p, _x(x), ATAS + 1, "bawah", TERANG)


def _lambang(p, x, y, isi, warna):
    """Kotak kecil berisi satu huruf di depan sebuah keterangan."""
    p.fillRect(QRectF(x, y + 1, 8, 8), warna)
    _teks(p, QRectF(x - 1, y + 0.6, 10, 9), isi, 8, QColor("#060407"), tebal=True)


def _atas(p, o):
    if abs(o.tengah) > 1e-12:                # letak mendatar hanya ditulis jika digeser
        _teks(p, QRectF(70, 0, 130, 12), satuan.layar(o.tengah, "s"), 10)
    status = o.status if o.jalan else "Stop"
    warna = {"Stop": QColor("#ff6b5e"), "Trig?": QColor("#e8b23a")}.get(status, QColor("#79b27c"))
    _teks(p, QRectF(168, 0, 46, 13), status, 10, rata=Qt.AlignRight)
    p.setPen(Qt.NoPen)
    p.setBrush(warna)
    p.drawEllipse(QPointF(221, 7), 3.4, 3.4)
    p.setPen(QPen(TERANG, 1.1))
    p.setBrush(Qt.NoBrush)
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in ((238, 11), (242, 11), (242, 4), (250, 4),
                                                        (250, 11), (254, 11))]))


def _bawah(p, o):
    for i, k in enumerate(o.kanal):
        lambang = {"DC": "⎓", "AC": "~", "GND": "⏚"}[k.kopling]
        teks = f"{lambang} {satuan.skala(k.volt_div, 'V')}{' ↓' if k.balik else ''}"
        warna = WARNA[i] if k.nyala else REDUP
        _lambang(p, 14, 215 + 10 * i, str(i + 1), warna)
        _teks(p, QRectF(25, 215 + 10 * i, 66, 10), teks, 9, warna, Qt.AlignLeft)
    mendatar = ("XY MODE" if o.mode == "XY" else
                f"{satuan.skala(o.waktu_div, 's')}{' ROLL' if o.roll else ''}")
    if o.math and o.op == "FFT":
        mendatar = f"FFT {satuan.skala(o.fft_div, 'Hz')}"
    _lambang(p, 95, 215, "M", QColor("#e9dfe6"))
    _teks(p, QRectF(106, 215, 66, 10), mendatar, 9, rata=Qt.AlignLeft)
    warna = WARNA[o.picu == "CH2"] if o.picu in ("CH1", "CH2") else TERANG
    syarat = (f"{'P' if o.sinkron_naik else 'N'} {o.standar}" if o.tipe == "Video"
              else ("ʃ" if o.naik else "ʅ") + o.kopling_picu)
    hijau = QColor("#8db88b")
    _lambang(p, 174, 215, "T", hijau)
    _teks(p, QRectF(185, 215, 134, 10), f"{o.picu}  {o.tipe.upper()}  {syarat}", 9, warna,
          Qt.AlignLeft)
    _lambang(p, 174, 225, "F", hijau)
    _teks(p, QRectF(185, 225, 134, 10), o.teks_frekuensi(), 9, rata=Qt.AlignLeft)


def _menu(p, o):
    judul, isi = o.isi_menu()
    if not judul:
        return
    p.fillRect(QRectF(263, 0, 57, 214.6), QColor("#060407"))
    _teks(p, QRectF(263, 0, 57, 13), judul, 10 if len(judul) < 10 else 8)
    p.setPen(QPen(QColor("#dfe3e4"), 0.9))
    for kotak in SEL_MENU:
        p.drawLine(kotak.topLeft(), kotak.topRight())
    p.drawLine(SEL_MENU[-1].bottomLeft(), SEL_MENU[-1].bottomRight())
    for kotak, sel in zip(SEL_MENU, isi):
        if sel is None:
            continue
        atas, bawah = sel
        if not bawah:
            _teks(p, kotak, atas, 9)
            continue
        _teks(p, QRectF(kotak.x(), kotak.y() + 2, 56, 16), atas, 9 if len(atas) < 12 else 8)
        p.setPen(QPen(QColor("#7c8084"), 0.7, Qt.DotLine))
        p.drawLine(QPointF(kotak.x() + 5, kotak.y() + 19.5), QPointF(kotak.right() - 5,
                                                                    kotak.y() + 19.5))
        warna = TERANG
        if o.menu == "Measure" and bawah[1:2] == ":":
            warna = WARNA[int(bawah[0]) - 1]
        panjang = max(map(len, bawah.split("\n")))
        _teks(p, QRectF(kotak.x(), kotak.y() + 20, 56, 19), bawah,
              9 if panjang <= 11 else 8 if panjang <= 13 else 7, warna)


def _bantuan(p, o):
    nama, isi = BAGIAN.get(o.tombol_terakhir, ("", "Tekan sebuah tombol, lalu baca "
                                                   "penjelasannya di sini. Tekan Help lagi untuk "
                                                   "menutup."))
    kotak = QRectF(KIRI + 14, ATAS + 24, 222, 96)
    p.fillRect(kotak, QColor(14, 34, 52, 240))
    p.setPen(QPen(QColor("#5b8bb0"), 1))
    p.setBrush(Qt.NoBrush)
    p.drawRect(kotak)
    _teks(p, QRectF(kotak.x() + 8, kotak.y() + 5, 206, 14), (nama or "Help").capitalize(), 11,
          QColor("#a9d3f2"), Qt.AlignLeft, True)
    h = QFont("Segoe UI")
    h.setPixelSize(11)
    p.setFont(h)
    p.setPen(TERANG)
    p.drawText(kotak.adjusted(8, 24, -8, -4), int(Qt.AlignLeft | Qt.TextWordWrap), isi)
