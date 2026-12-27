"""Laporan proyek satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

import grafik
import satuan
from kurva import Kurva, Titik
from ringkasan import LEBAR, TEPI, _butir, _tulis

_KOLOM = (0.46, 0.27, 0.27)
_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
          "Oktober", "November", "Desember")


def tanggal(iso):
    """'2026-12-27' menjadi '27 Desember 2026'."""
    tahun, bulan, hari = iso.split("-")
    return f"{int(hari)} {_BULAN[int(bulan) - 1]} {tahun}"


def angka(x, satu):
    if not satu:
        return f"{x:.1f} kali".replace(".", ",")
    return satuan.tulis(x, satu)


def _tabel(p, y, nilai):
    lebar, x = LEBAR - 2 * TEPI, TEPI
    judul = ("Besaran", "Hasil Anda", "Nilai sebenarnya")
    baris = [(n["nama"], angka(n["jawab"], n["satuan"]), angka(n["benar"], n["satuan"]))
             for n in nilai]
    p.fillRect(QRectF(x, y, lebar, 24), QColor("#0b5cad"))
    for i, isi in enumerate((judul, *baris)):
        yy = y + 24 * i
        if i and i % 2 == 0:
            p.fillRect(QRectF(x, yy, lebar, 24), QColor("#eef3f8"))
        kiri = x + 8
        for bagian, teks in zip(_KOLOM, isi):
            _tulis(p, kiri, yy + 4, lebar * bagian - 10, teks, 12, not i,
                   "white" if not i else "#1d2529")
            kiri += lebar * bagian
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(x, y, lebar, 24 * (len(baris) + 1)))
    return 24 * (len(baris) + 1)


def gambar_halaman(p, proyek, isi):
    """isi: {"tanggal", "nilai", "kurva"} seperti yang tersimpan di lab.json."""
    lebar, y = LEBAR - 2 * TEPI, 40
    y += _tulis(p, TEPI, y, lebar, proyek.judul, 22, True) + 4
    y += _tulis(p, TEPI, y, lebar, f"Laporan meja lab, {tanggal(isi['tanggal'])}", 12,
                warna="#5a666e") + 20
    for judul, teks in (("Tujuan", proyek.tujuan), ("Alat", proyek.alat + ".")):
        y += _tulis(p, TEPI, y, lebar, judul, 13, True, "#0b5cad") + 3
        y += _tulis(p, TEPI, y, lebar, teks, 12) + 14
    y += _butir(p, TEPI, y, lebar, "Langkah", [x.judul for x in proyek.langkah]) + 6
    y += _tulis(p, TEPI, y, lebar, "Hasil ukur", 13, True, "#0b5cad") + 6
    y += _tabel(p, y, isi["nilai"]) + 20
    if isi.get("kurva"):
        k = Kurva([Titik(*t) for t in isi["kurva"]])
        y += _tulis(p, TEPI, y, lebar, "Tanggapan frekuensi", 13, True, "#0b5cad") + 6
        grafik.gambar(p, QRectF(TEPI, y, 430, 250), k)
        for i, t in enumerate(k.titik[:13]):
            _tulis(p, TEPI + 470, y + 24 + 17 * i, 90, satuan.tulis(t.f, "Hz"), 11)
            _tulis(p, TEPI + 570, y + 24 + 17 * i, 90, grafik._db(t.db) + " dB", 11)
        _tulis(p, TEPI + 470, y + 4, 100, "Frekuensi", 11, True)
        _tulis(p, TEPI + 570, y + 4, 100, "Penguatan", 11, True)
        y += 262
    nilai = {n["nama"]: n["jawab"] for n in isi["nilai"]}
    y += _butir(p, TEPI, y, lebar, "Kesimpulan", proyek.kesimpulan(nilai))
    _tulis(p, TEPI, 1078, lebar, "Dibuat dari simulator Belajar Alat Ukur, bukan pengukuran alat "
                                 "sungguhan.", 10, warna="#5a666e")
    return y


def simpan(berkas, proyek, isi):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle(f"Laporan: {proyek.judul}")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(3, 3)
    gambar_halaman(p, proyek, isi)
    p.end()
