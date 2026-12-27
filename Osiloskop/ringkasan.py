"""Lembar ringkasan osiloskop satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

import gambar
from osilo import Osilo
from sinyal import Kompensasi

LEBAR, TINGGI = 794, 1123  # A4 pada 96 titik per inci
TEPI = 44

_BACA = (("Yang dicari", "Cara menghitung"), [
    ("Vpp", "kotak dari bawah ke atas × VOLTS/DIV"),
    ("Tegangan DC", "kotak dari tanda 1▸ ke garis × VOLTS/DIV"),
    ("Periode", "kotak satu gelombang × TIME/DIV"),
    ("Frekuensi", "1 ÷ periode"),
    ("Duty cycle", "bagian atas ÷ satu periode × 100%"),
    ("Beda fase", "geseran ÷ satu periode × 360°"),
    ("Rms sinus", "Vpp ÷ 2,83 (sama dengan ACV multimeter)"),
])
_TOMBOL = (("Ingin...", "Tekan"), [
    ("Gambar cepat", "Autoset (sinyal ≥ 30 mV dan ≥ 30 Hz)"),
    ("Gambar diam", "putar trigger LEVEL, atau FORCE"),
    ("Satu kejadian", "SINGLE, lalu tunggu"),
    ("Riak di atas DC", "CH 1 → F1 Coupling ~"),
    ("Kurangi derau", "Acquire → F2 Average"),
    ("Paku sempit", "Acquire → F3 Peak-Detect"),
    ("Selisih CH1−CH2", "MATH → F2"),
    ("Isi frekuensi", "MATH → F1 sampai FFT"),
    ("X-Y", "MENU mendatar → F5"),
    ("Sinyal uji", "Utility → F2 ProbeComp"),
    ("Kembali ke awal", "Save/Recall → F1 Default Setup"),
])
_SIAP = ["Probe ×10 → menu Probe x10. Jika berbeda, tegangan salah 10 kali.",
         "Kompensasi: gelombang kotak sinyal uji harus rata di atas.",
         "Tinggi 3–7 kotak dan 2–5 gelombang memberi hasil paling teliti.",
         "Satu garis kecil = 0,2 kotak."]
_RAGU = ["Bandingkan dengan penghitung frekuensi di bawah layar. Jika berbeda jauh, itu gelombang "
         "palsu: putar TIME/DIV ke kanan.",
         "Di atas 5 MHz tegangan mulai terbaca lebih kecil. Di 25 MHz tinggal 70%.",
         "Sinyal mengecil di ×1? Probe membebani rangkaian. Pakai ×10."]
_AMAN = ["Klip hitam terhubung ke tanah. Jangan pernah menjepitkannya ke fasa atau netral PLN.",
         "Klip CH1 dan CH2 saling terhubung: pasang di titik yang sama.",
         "Rangkaian yang sudah punya ground: klip hanya di ground itu. Untuk titik lain pakai "
         "CH1−CH2.",
         "Batas masukan osiloskop 300 V puncak. Batas probe tertulis di probenya, dan di ×1 "
         "biasanya lebih rendah."]


def _tulis(p, x, y, lebar, isi, ukuran=11, tebal=False, warna="#1d2529"):
    h = QFont("Segoe UI")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)
    p.setPen(QColor(warna))
    kotak, cara = QRectF(x, y, lebar, 400), int(Qt.AlignLeft | Qt.TextWordWrap)
    p.drawText(kotak, cara, isi)
    return p.boundingRect(kotak, cara, isi).height()


def _tabel(p, x, y, lebar, kiri, tabel):
    judul, baris = tabel
    tinggi = 22
    p.fillRect(QRectF(x, y, lebar, tinggi), QColor("#0b5cad"))
    _tulis(p, x + 7, y + 3, kiri, judul[0], 11, True, "white")
    _tulis(p, x + kiri + 7, y + 3, lebar - kiri, judul[1], 11, True, "white")
    for i, (a, b) in enumerate(baris, 1):
        yy = y + i * tinggi
        if i % 2 == 0:
            p.fillRect(QRectF(x, yy, lebar, tinggi), QColor("#eef3f8"))
        _tulis(p, x + 7, yy + 3, kiri, a, 11, True)
        _tulis(p, x + kiri + 7, yy + 3, lebar - kiri - 8, b)
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(x, y, lebar, tinggi * (len(baris) + 1)))
    return tinggi * (len(baris) + 1)


def _butir(p, x, y, lebar, judul, daftar, bulat=True):
    awal = y
    _tulis(p, x, y, lebar, judul, 13, True, "#0b5cad")
    y += 21
    for isi in daftar:
        if bulat:
            _tulis(p, x, y, 10, "•", 12)
        geser = 11 * bulat
        y += _tulis(p, x + geser, y, lebar - geser, isi, 12) + 5
    return y - awal + 10


def _panel(ruang):
    """Panel sebagai gambar, karena PDF dari Qt tidak mengenal gradasi melingkar pada kenop."""
    citra = QImage(round(ruang.width() * 3), round(ruang.height() * 3), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                     | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    p.translate(-ruang.topLeft())
    gambar.bodi(p)
    gambar.daya(p, True)
    for nama in gambar.TOMBOL:
        gambar.tombol(p, nama, False, False)
    for i in range(5):
        gambar.tombol_fungsi(p, i, False)
    for nama in gambar.KENOP:
        gambar.kenop(p, nama, 0)
    o = Osilo()
    o.kanal[0].sambung, o.kanal[0].probe = (Kompensasi(), 0), 10
    o.autoset()
    o.maju(1.0)
    if o.menu != "CH1":
        o.tekan("CH1")
    gambar.isi_layar(p, o)
    p.end()
    return citra


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 36, lebar, "Ringkasan osiloskop GDS-1022", 22, True)
    _tulis(p, TEPI, 66, lebar, "Tombol dan batasnya mengikuti buku manual seri GDS-1000.", 11,
           warna="#5a666e")
    skala = lebar / gambar.BODI.width()
    ruang = gambar.BODI.adjusted(-20, -10, 20, 40)  # termasuk bayangannya
    p.drawImage(QRectF(TEPI - 20 * skala, 92 - 10 * skala, ruang.width() * skala,
                       ruang.height() * skala), _panel(ruang))
    y = 92 + gambar.BODI.height() * skala + 34
    kolom = (lebar - 20) / 2
    kanan = TEPI + kolom + 20
    kiri_y = y + _tabel(p, TEPI, y, kolom, 92, _BACA) + 18
    kanan_y = y + _tabel(p, kanan, y, kolom, 112, _TOMBOL) + 18
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Sebelum mengukur", _SIAP)
    kiri_y += _butir(p, TEPI, kiri_y, kolom, "Jika hasilnya meragukan", _RAGU)
    kanan_y += _butir(p, kanan, kanan_y, kolom, "Keselamatan", _AMAN)
    return max(kiri_y, kanan_y)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan osiloskop GDS-1022")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
