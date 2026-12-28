"""Lembar ringkasan logic analyzer satu halaman A4 dalam bentuk PDF."""

import random

from PyQt5.QtCore import QMarginsF, QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen, QPolygonF

import gambar_la as gla
from alat_la import MejaLogika
from kuas import bulat, tulis
from ringkasan import LEBAR, TEPI, _butir, _tabel, _tulis

_URUT = ["GND alat ke GND rangkaian lebih dulu.", "Kanal ke jalur sinyalnya, paling tinggi 5,25 V.",
         "PulseView: driver fx2lafw, USB, Scan, OK.", "Pilih jumlah cuplikan dan laju cuplik.",
         "Klik nama kanal untuk memilih pemicunya.", "Run, lalu tambahkan pembaca protokolnya."]
_LAJU = (("Sinyal", "Laju yang cukup"), [
    ("PWM, servo, tombol", "1 MHz"), ("UART 9600", "100 kHz – 1 MHz"), ("UART 115200", "1 – 4 MHz"),
    ("I²C 100 kHz", "1 – 4 MHz"), ("I²C 400 kHz", "4 – 8 MHz"), ("SPI 1 – 4 MHz", "12 – 24 MHz")])
_PROTOKOL = (("Protokol", "Yang perlu disetel"), [
    ("UART", "RX, baud rate, 8 bit, tanpa paritas"), ("I²C", "SCL dan SDA"),
    ("SPI", "CLK, MOSI, MISO, CS#, CPOL, CPHA"), ("1-Wire", "OWR = jalur DQ"),
    ("PWM", "jalur pulsanya")])
_TANDA = (("Tanda", "Artinya"), [
    ("S, Sr, P (I²C)", "Start, Start ulang, Stop"), ("A / N", "ACK dijawab / NACK tidak dijawab"),
    ("S, T (UART)", "bit start, bit stop"), ("Frame error", "baud rate atau GND keliru")])
_RUMUS = ["Panjang rekaman = jumlah cuplikan ÷ laju cuplik.", "Baud rate = 1 ÷ lebar pulsa tersempit.",
          "Alamat 7 bit = alamat 8 bit ÷ 2.", "Mode SPI: 0 = CPOL 0 CPHA 0, 1 = 0 1, 2 = 1 0, 3 = 1 1."]
_RUSAK = ["Semua kanal kacau: GND.", "Selalu rendah: di bawah 2,0 V, atau salah pin.",
          "Terlihat terlalu pelan: laju cupliknya kurang.", "Byte bergeser: mode SPI keliru.",
          "RS-232 (DB9) sampai ±12 V: ukur sisi TTL-nya."]


def contoh(lebar=994, tinggi=688):
    """Gambar mejanya saat membaca I²C."""
    m = MejaLogika(random.Random(3))
    m.resize(lebar, tinggi)
    m.awal("i2c", {"GND": "GND", 0: "SCL", 1: "SDA"}, laju=4e6, banyak=10_000, pemicu={1: "f"},
           tampil={0, 1, 2, 3}, nama={**{i: f"D{i}" for i in range(8)}, 0: "SCL", 1: "SDA"})
    m.rekam_diam()
    p = m.sesi.tambah_pembaca("i2c")
    p.kanal.update(scl=0, sda=1)
    p.baca(m.sesi.rekaman)
    m.ensurePolished()
    m.grab()                                             # sekali untuk menata ukurannya
    m.pv.jejak.ke(-1.5e-5, 4.0e-4)
    m.segarkan()
    peta = m.grab()
    m.deleteLater()
    return peta


RUANG = QRectF(4, -196, 460, 392)             # gambar kecil di beranda: layar di atas alatnya


def gambar_alat(p):
    """Alatnya, dan beberapa jejak di layar komputer di atasnya."""
    layar = QRectF(20, -186, 430, 196)
    p.fillPath(bulat(layar, 12), QColor("#1d2226"))
    isi = layar.adjusted(9, 9, -9, -9)
    p.fillRect(isi, QColor("#ffffff"))
    p.fillRect(QRectF(isi.left(), isi.top(), isi.width(), 24), QColor("#dfe3ee"))
    tulis(p, isi.center().x(), isi.top() + 12, "PulseView", 15, "#1b1f22", True)
    for i, tepi in enumerate(((1, 3, 4, 7, 8, 9, 12, 14), tuple(range(1, 16)), (2, 5, 6, 10, 13, 15))):
        y = isi.top() + 40 + i * 48
        p.fillPath(bulat(QRectF(isi.left() + 6, y + 2, 40, 24), 5), QColor(gla.WARNA[i + 2]))
        tulis(p, isi.left() + 26, y + 14, f"D{i}", 15, "#ffffff", True)
        titik, atas = [QPointF(isi.left() + 54, y + 28)], False
        for x in (*tepi, 16.4):
            x = isi.left() + 54 + x * 21
            titik.append(QPointF(x, y if atas else y + 28))
            atas = not atas
            titik.append(QPointF(x, y if atas else y + 28))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(gla.WARNA[i + 2]), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(QPolygonF(titik[:-1]))
    p.translate(0, 26)
    gla.alat(p)
    for k in gla.KABEL:
        gla.kabel(p, k, gla.PARKIR[k])
    for k in gla.KABEL:
        gla.penjepit(p, k, gla.PARKIR[k])


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 34, lebar, "Ringkasan logic analyzer 24 MHz", 22, True)
    _tulis(p, TEPI, 64, lebar, "8 kanal, driver fx2lafw, dengan program PulseView.", 11,
           warna="#5a666e")
    peta = contoh()
    tinggi = lebar * peta.height() / peta.width()
    p.drawPixmap(QRectF(TEPI, 84, lebar, tinggi), peta, QRectF(peta.rect()))
    kolom = (lebar - 20) / 2
    kanan = TEPI + kolom + 20
    kiri_y = kanan_y = 84 + tinggi + 12
    kiri_y += _tabel(p, TEPI, kiri_y, kolom, 112, _LAJU) + 12
    kanan_y += _tabel(p, kanan, kanan_y, kolom, 60, _PROTOKOL) + 10
    kanan_y += _tabel(p, kanan, kanan_y, kolom, 92, _TANDA) + 12
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Urutan kerja", _URUT)
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Rumus", _RUMUS)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Mencari kesalahan", _RUSAK)
    return max(kiri_y, kanan_y)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan logic analyzer")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
