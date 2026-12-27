"""Lembar ringkasan SFG-2110 satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF
from PyQt5.QtGui import QColor, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter

import gambar_sfg as gs
from ringkasan import LEBAR, TEPI, _butir, _tabel, _tulis
from sfg import Sfg

_TOMBOL = (("Ingin...", "Tekan"), [
    ("Mulai bersih", "SHIFT 2 → sinus 10 kHz"), ("Bentuk", "WAVE"),
    ("1,5 kHz", "1 . 5 kHz"), ("Hapus 1 angka", "SHIFT MHz"),
    ("Geser sedikit", "tombol kursor, lalu kenop besar"),
    ("Duty 25%", "SHIFT 7, 2 5 Hz/% (hanya kotak)"), ("−20 dB", "SHIFT 8, atau tarik AMPL"),
    ("TTL/CMOS", "SHIFT 9. Kenop ditekan TTL, ditarik CMOS"), ("Offset", "tarik OFFSET, lalu putar"),
    ("Simpan ke 5", "SHIFT 6, 5"), ("Panggil 5", "SHIFT 3, 5"),
    ("Sweep", "SHIFT 5. SWEEP TIME ditarik: LOG"), ("AM", "SHIFT titik, tarik SWEEP SPAN"),
    ("FM", "SHIFT 4, SWEEP SPAN ditekan"), ("Pemodulasi luar", "SHIFT 0, sinyal di panel belakang"),
    ("Counter", "SHIFT 1. Kenop besar: gate time")])
_BATAS = (("Batas", "SFG-2110"), [
    ("Sinus, kotak", "0,1 Hz – 10 MHz"), ("Segitiga", "0,1 Hz – 1 MHz"),
    ("Tegangan", "20 Vpp tanpa beban, 10 Vpp di 50 Ω"),
    ("Dengan offset", "±10 V tanpa beban, ±5 V di 50 Ω"), ("Duty", "20–80%, 2 Hz – 1 MHz"),
    ("TTL", "sedikitnya 3 Vpp, tetap"), ("CMOS", "4–15 Vpp, bisa diatur"),
    ("Hambatan keluaran", "50 Ω"), ("Sweep", "1–100 kali, 1–30 detik"),
    ("AM", "0–100%, 400 Hz dari dalam"), ("FM", "±50 kHz, tengahnya 300 kHz – 9,7 MHz"),
    ("Counter", "5 Hz – 150 MHz, maks 30 V rms")])
_PESAN = ["FrEq-Err1: sinus atau kotak di atas 10 MHz.", "FrEq-Err2: segitiga di atas 1 MHz.",
          "FrEq-Err3: frekuensi tengah FM di luar batas.",
          "duty-Err1: gelombangnya bukan kotak.", "duty-Err2: frekuensinya di luar 2 Hz – 1 MHz.",
          "duty-Err3: duty di luar 20–80%."]
_BEDA = ["SFG-2010 tidak punya sweep, AM, FM, dan counter. Kenop kecilnya tiga, bukan lima.",
         "Sweep, AM, dan FM tidak bisa menyala bersamaan. Saat sweep atau FM, duty selalu 50%."]
_PAKAI = ["Tegangan tidak tertulis di layar SFG. Ukur dengan osiloskop.",
          "Kabel BNC langsung: menu Probe osiloskop di x1.",
          "Urutan aman: bentuk, frekuensi, duty, tegangan, lalu offset.",
          "Tegangan turun setengah? Ada beban 50 Ω.",
          "Mencari frekuensi potong: ubah frekuensi sampai keluaran 0,7 kali masukan."]
_AMAN = ["Sakelar panel belakang harus 230V untuk listrik 220 V.",
         "Jangan menyambungkan OUTPUT ke titik yang sudah bertegangan.",
         "Periksa tegangan TTL/CMOS di osiloskop sebelum memberi sinyal ke rangkaian.",
         "Ground SFG dan ground osiloskop di titik yang sama."]


def gambar_alat(p):
    """Alatnya sedang menyala, lengkap dengan layarnya."""
    gs.bodi(p)
    for nama in gs.TOMBOL:
        gs.tombol(p, nama, False)
    gs.wave(p, False)
    gs.power(p, True)
    gs.kenop(p, "edit", 40)
    for nama, sudut in (("cmos", -135), ("offset", 0), ("ampl", -60), ("span", -60),
                        ("waktu", 0)):
        gs.kenop(p, nama, sudut)
    gs.isi_layar(p, Sfg())


def _panel():
    ruang = gs.RUANG.adjusted(-2, -6, 2, 6)
    citra = QImage(round(ruang.width() * 4), round(ruang.height() * 4), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(4, 4)
    p.translate(-ruang.topLeft())
    gambar_alat(p)
    p.end()
    return ruang, citra


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 36, lebar, "Ringkasan pembangkit fungsi SFG-2110", 22, True)
    _tulis(p, TEPI, 66, lebar, "Tombol dan batasnya mengikuti buku manual seri SFG-2000/2100.", 11,
           warna="#5a666e")
    ruang, citra = _panel()
    skala = lebar / ruang.width()
    p.drawImage(QRectF(TEPI, 86, ruang.width() * skala,
                       ruang.height() * skala), citra)
    y = 86 + ruang.height() * skala + 14
    kolom = (lebar - 20) / 2
    kanan = TEPI + kolom + 20
    kiri_y = y + _tabel(p, TEPI, y, kolom, 96, _TOMBOL) + 18
    kanan_y = y + _tabel(p, kanan, y, kolom, 118, _BATAS) + 18
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Pesan di layar", _PESAN)
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Perlu diingat", _BEDA)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Cara pakai", _PAKAI)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Keselamatan", _AMAN)
    return max(kiri_y, kanan_y)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan SFG-2110")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
