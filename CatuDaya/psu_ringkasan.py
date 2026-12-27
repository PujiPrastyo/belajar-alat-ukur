"""Lembar ringkasan GPP-4323 satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF
from PyQt5.QtGui import QColor, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter

import gambar_psu as gp
from psu import Psu
from ringkasan import LEBAR, TEPI, _butir, _tabel, _tulis

_TOMBOL = (("Ingin...", "Tekan"), [
    ("Pilih kanal", "CH1 sampai CH4"), ("Tegangan 5 V", "F1, 5, F1 (V)"),
    ("Batas 250 mA", "F2, 2 5 0, F2 (mA)"), ("Geser sedikit", "panah, lalu kenop"),
    ("OVP", "F3, F1, angka, F1. F3 menyalakan"), ("OCP", "F3, F2, angka, F1. F4 menyalakan"),
    ("Seri / paralel", "F4 / F5"), ("Mode Load", "F6, lalu F4/F5: CC, CV, CR"),
    ("Kunci panel", "Lock. F6 membuka"), ("Simpan", "Memory, pilih nomor, F3"),
    ("Bertahap", "Advance, F2 (Sequence)"), ("Mati otomatis", "Advance, F4 (Monitor)"),
    ("Merekam", "Advance, F5 (Recorder)"), ("Layar dan bunyi", "System, F3 (Setting)")])
_BATAS = (("Kanal", "Batas"), [
    ("CH1, CH2", "0–32 V, 3 A (setelan sampai 33 V, 3,2 A)"), ("CH3", "0–5 V, 1 A"),
    ("CH4", "0–15 V, 1 A"), ("Seri", "CH1+ ke CH2−: 0–64 V, 3 A"),
    ("Paralel", "CH1+ ke CH1−: 0–32 V, 6 A"), ("Mode Load", "CH1, CH2: 1,5–33 V, 3,2 A, 50 W")])
_WARNA = ["CV hijau: tegangannya yang tetap.", "CC merah: arusnya ditahan, tegangannya turun.",
          "OVP/OCP abu-abu: mati. Putih: siap. Merah: baru saja memutus.",
          "Saat seri dan paralel, CH2 mengikuti CH1."]
_URUT = ["Semua On/Off padam sebelum memasang kabel.",
         "Setel tegangan, batas arus, lalu proteksinya.",
         "Batas arus sedikit di atas kebutuhan rangkaian.",
         "Nyalakan, lihat arusnya. Langsung CC? Matikan dan periksa rangkaiannya."]
_AMAN = ["Sakelar tegangan di panel belakang harus sesuai listrik 220 V.",
         "Di atas 60 V DC (mode seri) berbahaya bila tersentuh.",
         "GND terhubung ke tanah, begitu juga klip osiloskop. Jangan sampai keduanya mengorsletkan "
         "keluaran.",
         "Jangan memparalelkan kanal dengan kabel sendiri tanpa mode Parallel."]


def gambar_alat(p):
    """Alatnya sedang menyala, lengkap dengan layarnya."""
    gp.bodi(p)
    psu = Psu()
    for n, v in ((1, 12.0), (2, 12.0), (3, 5.0), (4, 9.0)):
        psu.setel(n, "v", v)
        psu.kanal[n].keluar = True
    psu.hitung()
    for nama in gp.TOMBOL:
        gp.tombol(p, nama, False, nama[:3] in ("OUT", "ALL") or nama == "POWER")
    gp.kenop(p, 30)
    gp.isi_layar(p, psu)


def _panel():
    ruang = gp.BODI.adjusted(-10, -36, 14, 34)
    citra = QImage(round(ruang.width() * 3), round(ruang.height() * 3), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(3, 3)
    p.translate(-ruang.topLeft())
    gambar_alat(p)
    p.end()
    return ruang, citra


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 34, lebar, "Ringkasan catu daya GPP-4323", 22, True)
    _tulis(p, TEPI, 64, lebar, "Tombol dan batasnya mengikuti buku manual seri GPP.", 11,
           warna="#5a666e")
    ruang, citra = _panel()
    skala = lebar / ruang.width()
    p.drawImage(QRectF(TEPI, 82, lebar, ruang.height() * skala), citra)
    y = 82 + ruang.height() * skala + 10
    kolom = (lebar - 20) / 2
    kanan = TEPI + kolom + 20
    kiri_y = y + _tabel(p, TEPI, y, kolom, 96, _TOMBOL) + 14
    kanan_y = y + _tabel(p, kanan, y, kolom, 78, _BATAS) + 14
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Urutan yang aman", _URUT)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Arti tulisan di layar", _WARNA)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Keselamatan", _AMAN)
    return max(kiri_y, kanan_y)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan GPP-4323")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
