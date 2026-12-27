"""Lembar ringkasan satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

import catatan
import gambar
import meter

LEBAR, TINGGI = 794, 1123  # A4 pada 96 titik per inci
TEPI = 44

_CARA = [
    ("Sebelum mengukur", [
        "Sakelar OFF: jarum harus di nol. Jika tidak, putar sekrup di bawah kaca.",
        "Nilai tidak diketahui: mulai dari batas terbesar.",
        "Lepaskan probe setiap kali memindahkan sakelar.",
    ]),
    ("Mengukur hambatan (Ω)", [
        "Matikan sumber listriknya dulu.",
        "Satukan ujung probe, putar 0Ω ADJ sampai 0 Ω.",
        "Nilai dibagi pengali sebaiknya dekat 20.",
        "Di Ω, probe hitam justru positif.",
    ]),
    ("Mengukur arus (DCA)", [
        "Putus rangkaian, pasang alat di celahnya (seri).",
        "Jangan pernah langsung ke kutub baterai.",
    ]),
]
_AMAN = [
    "Tegangan di atas AC 33 V atau DC 70 V berbahaya. Pegang probe di belakang pelindung jari.",
    "Jangan mengukur dengan tangan basah atau sendirian.",
    "Batas alat: DC 1000 V, AC 750 V.",
    "Sekring pengganti: 0,5 A / 250 V, 5,2 × 20 mm. Jangan diganti kawat.",
    "Jarum tidak sampai 0 Ω: ganti dua baterai AA di dalam alat.",
]
_BARIS = {"V250": "0–250", "V50": "0–50", "V10": "0–10", "AC10": "AC10V (merah muda)",
          "OHM": "Ω (paling atas)", "N25": "±DCV, angka atas", "N5": "±DCV, angka bawah",
          "C": "C(µF)"}


def _huruf(p, ukuran, tebal=False):
    h = QFont("Segoe UI")
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)


def _tulis(p, x, y, lebar, isi, ukuran=11, tebal=False, warna="#1d2529", rata=Qt.AlignLeft):
    """Menulis teks dan mengembalikan tinggi yang terpakai."""
    _huruf(p, ukuran, tebal)
    p.setPen(QColor(warna))
    kotak = QRectF(x, y, lebar, 400)
    pakai = p.boundingRect(kotak, int(rata | Qt.TextWordWrap), isi)
    p.drawText(kotak, int(rata | Qt.TextWordWrap), isi)
    return pakai.height()


def _tabel(p, y):
    """Tabel semua batas ukur dalam dua kolom."""
    daftar = [b for f in ("DCV", "NULL", "ACV", "DCA", "OHM", "CAP") for b in meter.SEMUA[f]]
    setengah = (len(daftar) + 1) // 2
    kolom = (LEBAR - 2 * TEPI - 18) / 2
    letak = ((0, 74), (74, 136), (206, 70), (274, 70))
    tinggi = 22
    for sisi, bagian in enumerate((daftar[:setengah], daftar[setengah:])):
        x = TEPI + sisi * (kolom + 18)
        p.fillRect(QRectF(x, y, kolom, tinggi), QColor("#0b5cad"))
        for (dx, lebar), isi in zip(letak, ("Sakelar", "Baca baris", "Pengali", "Akurasi")):
            _tulis(p, x + dx + 6, y + 3, lebar, isi, 11, True, "white")
        for i, b in enumerate(bagian, 1):
            yy = y + i * tinggi
            if i % 2 == 0:
                p.fillRect(QRectF(x, yy, kolom, tinggi), QColor("#eef3f8"))
            satuan = f" {b.satuan}" if b.satuan in ("mA", "µA") else ""
            akurasi = ("kira-kira" if b.fungsi == "CAP"
                       else f"±{round(catatan.akurasi(b) * 100)}%"
                            f"{' busur' if b.fungsi == 'OHM' else ''}")
            isi = (b.nama, _BARIS[b.baris], f"× {meter.tulis_angka(b.faktor)}{satuan}", akurasi)
            for (dx, lebar), teks in zip(letak, isi):
                _tulis(p, x + dx + 6, yy + 3, lebar, teks, 11, dx == 0)
        p.setPen(QPen(QColor("#b9c4cc"), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(x, y, kolom, tinggi * (len(bagian) + 1)))
    return tinggi * (setengah + 1)


def _judul_bagian(p, x, y, lebar, isi):
    _tulis(p, x, y, lebar, isi, 13, True, "#0b5cad")
    return 21


def _butir(p, x, y, lebar, daftar, ukuran=11):
    awal = y
    for isi in daftar:
        _tulis(p, x, y, 10, "•", ukuran)
        y += _tulis(p, x + 11, y, lebar - 11, isi, ukuran) + (3 if ukuran == 11 else 6)
    return y - awal


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 36, lebar, "Ringkasan multimeter analog YX360TRF", 22, True)
    _tulis(p, TEPI, 66, lebar, "Baris skala, pengali, dan akurasi mengikuti buku manual Sanwa.",
           11, warna="#5a666e")

    p.save()
    skala = 400 / gambar.JENDELA.width()
    p.translate(TEPI, 90)
    p.scale(skala, skala)
    p.translate(-gambar.JENDELA.topLeft())
    p.setClipRect(gambar.JENDELA)
    gambar.pelat(p)
    p.restore()
    p.setPen(QPen(QColor("#59636a"), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(TEPI, 90, 400, gambar.JENDELA.height() * skala), 6, 6)

    x, y = TEPI + 420, 88
    lebar_kanan = LEBAR - TEPI - x
    y += _judul_bagian(p, x, y, lebar_kanan, "Cara membaca")
    y += _butir(p, x, y, lebar_kanan, [
        "Lihat posisi sakelar, lalu cari barisnya di tabel.",
        "Baca angka yang ditunjuk jarum, kalikan dengan pengalinya.",
        "Contoh: DCV 2,5, jarum di 150 pada baris 0–250. 150 × 0,01 = 1,5 V.",
        "Skala Ω terbalik: 0 di kanan, ∞ di kiri.",
        "±DCV: atur jarum ke 0 tengah dengan 0Ω ADJ dulu.",
        "C(µF): baca titik terjauh ayunan jarum.",
    ])
    y += 6
    y += _judul_bagian(p, x, y, lebar_kanan, "Skala tambahan")
    _butir(p, x, y, lebar_kanan, [
        "LI dan LV: arus dan tegangan komponen di posisi Ω.",
        "hFE: di Ω ×10 dengan probe HFE-6T.",
        "dB: di ACV. Tambah 14 dB di ACV 50, 28 dB di 250, 40 dB di 750.",
    ])

    y = 90 + gambar.JENDELA.height() * skala + 18
    y += _tabel(p, y) + 20
    kolom = (lebar - 24) / 2
    kiri = y
    for judul, daftar in _CARA:
        kiri += _judul_bagian(p, TEPI, kiri, kolom, judul)
        kiri += _butir(p, TEPI, kiri, kolom, daftar, 12) + 10
    x, kanan = TEPI + kolom + 24, y
    kanan += _judul_bagian(p, x, kanan, kolom, "Keselamatan")
    kanan += _butir(p, x, kanan, kolom, _AMAN, 12) + 10
    kanan += _judul_bagian(p, x, kanan, kolom, "Menguji komponen di Ω")
    kanan += _butir(p, x, kanan, kolom, [
        "Dioda baik: bergerak hanya saat hitam di anoda.",
        "Kabel baik: hampir 0 Ω.",
        "Kapasitor baik: berayun, lalu kembali ke ∞.",
        "Transistor NPN baik: hitam di B, bergerak ke E dan ke C.",
    ], 12)
    return max(kiri, kanan)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan multimeter analog YX360TRF")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
