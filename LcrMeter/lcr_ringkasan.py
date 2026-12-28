"""Lembar ringkasan DE-5000 satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF
from PyQt5.QtGui import QColor, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter

import gambar_lcr as gl
from de5000 import De5000
from lcr_komponen import SEMUA
from ringkasan import LEBAR, TEPI, _butir, _tabel, _tulis

_FREK = (("Komponen", "Frekuensi uji"), [
    ("C di bawah 1 nF", "100 kHz atau 10 kHz"), ("C 1 nF – 10 µF", "1 kHz"),
    ("Elektrolit", "100 atau 120 Hz"), ("L di bawah 100 µH", "100 kHz"),
    ("L 100 µH – 10 mH", "10 kHz"), ("L besar, trafo listrik", "100 atau 120 Hz"),
    ("Resistor", "1 kHz, atau DCR")])
_BATAS = (("Mode", "Batas ukur"), [
    ("L", "20 µH – 2000 H"), ("C", "200 pF – 20 mF"), ("R", "20 Ω – 200 MΩ"),
    ("DCR", "200 Ω – 200 MΩ"), ("C di 100 kHz", "paling besar 10 µF"),
    ("C di 10 kHz", "paling besar 100 µF"), ("Paling teliti", "±(0,3% + 2 angka)")])
_TOMBOL = (("Ingin...", "Tekan"), [
    ("Memilih L, C, R, DCR", "LCR AUTO"), ("ESR, D, Q, fase", "D/Q/ESR/θ"),
    ("Cs atau Cp", "SER/PAL"), ("Selisih persen", "REL %"),
    ("Memilah PASS/FAIL", "SORTING, SETUP"), ("Menahan angka", "HOLD")])
_CAL = ["Jepitan terbuka, tahan CAL dua detik: OPEn.", "CAL: hitung mundur sampai PASS.",
        "CAL: Srt. Satukan kedua jepitan.", "CAL: hitung mundur sampai PASS. CAL lagi: selesai."]
_MUTU = ["Kapasitor: D kecil dan ESR kecil itu baik.", "Induktor: Q besar itu baik.",
         "Elektrolit mengering: C turun, ESR naik berlipat-lipat.",
         "Lilitan korslet: Q jatuh, DCR hampir normal.", "Q = 1 ÷ D, dan ESR = D × reaktansi."]
_SUSUN = ["Impedansi di atas 10 kΩ: paralel (Cp, Lp, Rp).", "Di bawah 10 Ω: seri (Cs, Ls, Rs).",
          "Seri dan paralel jauh berbeda berarti ruginya besar."]
_AMAN = ["Kosongkan kapasitor lewat resistor, sampai di bawah 1 V.",
         "Lepas komponennya dari rangkaian, paling sedikit satu kaki.",
         "Jangan pernah menyambungkannya ke rangkaian yang menyala."]


def gambar_alat(p, kabel=True):
    """Alatnya sedang mengukur kapasitor 100 nF. kabel: beserta jepitan dan kapasitornya."""
    a = De5000()
    a.awal()
    a.terang = True                      # lampu layarnya menyala, seperti di foto alat aslinya
    gl.bodi(p)
    for nama in gl.TOMBOL:
        gl.tombol(p, nama)
    k = SEMUA["c104"]
    gl.isi_layar(p, a, a.ukur(k.dut))
    if not kabel:
        return
    gl.tl21(p)
    gl.komponen(p, k.rupa)
    pose = {"merah": gl.KAKI["a"], "hitam": gl.KAKI["b"]}
    for w in ("hitam", "merah"):
        gl.kabel(p, w, pose[w])
    for w in ("hitam", "merah"):
        gl.jepitan(p, w, pose[w])


def _panel():
    ruang = QRectF(gl.BODI.left() - 12, gl.BODI.top() - 10, 790, gl.BODI.height() + 34)
    citra = QImage(round(ruang.width() * 2.4), round(ruang.height() * 2.4), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(2.4, 2.4)
    p.translate(-ruang.topLeft())
    gambar_alat(p)
    p.end()
    return ruang, citra


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 34, lebar, "Ringkasan LCR meter DE-5000", 22, True)
    _tulis(p, TEPI, 64, lebar, "Batas dan ketelitiannya mengikuti buku petunjuk DE-5000.", 11,
           warna="#5a666e")
    ruang, citra = _panel()
    kolom = (lebar - 20) / 2
    kanan = TEPI + kolom + 20
    skala = kolom / ruang.width()
    p.drawImage(QRectF(TEPI, 84, kolom, ruang.height() * skala), citra)
    kiri_y = 84 + ruang.height() * skala + 10
    kanan_y = 88.0
    kanan_y += _tabel(p, kanan, kanan_y, kolom, 128, _FREK) + 12
    kanan_y += _tabel(p, kanan, kanan_y, kolom, 128, _TOMBOL) + 14
    kiri_y += _tabel(p, TEPI, kiri_y, kolom, 104, _BATAS) + 14
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Menolkan kabel (CAL)", _CAL)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Menilai komponen", _MUTU)
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Seri atau paralel", _SUSUN)
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Keselamatan", _AMAN)
    return max(kiri_y, kanan_y)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan DE-5000")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
