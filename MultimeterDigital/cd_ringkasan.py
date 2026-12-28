"""Lembar ringkasan CD800a satu halaman A4 dalam bentuk PDF."""

from PyQt5.QtCore import QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

import gambar as g
import gambar_cd as gc
from cd800a import BATAS, Cd800a
from cd_soal import koma
from ringkasan import LEBAR, TEPI, _butir, _judul_bagian, _tulis
from ukur import Setara

_CARA = (("Tegangan DC", "V", "merah ke +, hitam ke −"), ("Tegangan AC", "V, SELECT", "bebas terbalik"),
         ("Hambatan", "Ω", "rangkaian mati"), ("Dioda", "Ω, SELECT 1×", "merah ke anoda"),
         ("Bunyi", "Ω, SELECT 2×", "berbunyi di bawah 10–120 Ω"),
         ("Kapasitor", "Ω, SELECT 3×", "ΔREL dulu, lalu tempelkan"),
         ("Frekuensi, duty", "Hz %, tombol Hz/%", "sedikitnya 4 Vrms"),
         ("Arus", "mA", "seri dengan beban, maksimal 400 mA"))
_NAMA = {"DCV": "V DC", "ACV": "V AC", "OHM": "Ω", "CAP": "Kapasitor", "HZ": "Hz", "DUTY": "Duty",
         "DCA": "mA DC", "ACA": "mA AC"}
_LAYAR = ["AUTO: batas ukurnya dipilihkan. Hilang setelah RANGE ditekan.",
          "DH: angkanya dibekukan. Tekan HOLD lagi untuk melepasnya.",
          "Δ: angkanya sudah dikurangi nilai saat ΔREL ditekan.",
          "OL: melebihi batas ukur, atau tidak tersambung di Ω.",
          "Tanda baterai: di bawah sekitar 2,4 V, ganti dua baterai R6.",
          "Kosong padahal menyala: tidur setelah 30 menit. Tekan tombol apa saja."]
_AMAN = ["Paling besar 600 V dan 400 mA. Lepaskan probe sebelum memutar sakelar.",
         "Tidak boleh ada tegangan di posisi Ω, dioda, bunyi, dan kapasitor.",
         "Di posisi mA, jangan menempelkan probe ke baterai atau stopkontak.",
         "Angka nol belum tentu aman: pastikan DC atau AC-nya sesuai.",
         "Jari selalu di belakang pelindung probe."]


def _tabel(p, x, y, lebar, kolom, judul, baris):
    """kolom: letak tiap kolom terhadap x. Mengembalikan tingginya."""
    tinggi = 21
    p.fillRect(QRectF(x, y, lebar, tinggi), QColor("#0b5cad"))
    for i, isi in enumerate((judul, *baris)):
        yy = y + i * tinggi
        if i and i % 2 == 0:
            p.fillRect(QRectF(x, yy, lebar, tinggi), QColor("#eef3f8"))
        for n, teks in enumerate(isi):
            _tulis(p, x + kolom[n] + 7, yy + 3, lebar - kolom[n] - 8, teks, 11, not i or not n,
                   "#1d2529" if i else "white")
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(x, y, lebar, tinggi * (len(baris) + 1)))
    return tinggi * (len(baris) + 1)


def _ketelitian():
    """Batas dengan ketelitian yang sama ditulis sebaris."""
    hasil = []
    for fungsi, nama in _NAMA.items():
        if fungsi in ("HZ", "DUTY"):
            b = BATAS[fungsi][0]
            hasil.append([nama, ["5 Hz sampai 100 kHz" if fungsi == "HZ" else "20% sampai 80%"],
                          f"±({koma(b.persen)}% + {b.angka})"])
            continue
        for b in BATAS[fungsi]:
            teliti = f"±({koma(b.persen)}% + {b.angka})"
            tulis = f"{b.penuh * b.kali:g} {b.satuan}"
            if hasil and hasil[-1][0] == nama and hasil[-1][2] == teliti:
                hasil[-1][1].append(tulis)
            else:
                hasil.append([nama, [tulis], teliti])
    return [(a if i == 0 or hasil[i - 1][0] != a else "", ", ".join(b), c)
            for i, (a, b, c) in enumerate(hasil)]


def gambar_alat(p):
    """Sedang mengukur baterai AA, dengan probe di tempatnya."""
    mesin = Cd800a()
    mesin.putar("V")
    gc.bodi(p)
    gc.layar(p, mesin, mesin.ukur(Setara(dc=1.56)))
    for nama in gc.TOMBOL:
        gc.tombol(p, nama)
    gc.kenop(p, gc.SUDUT["V"])
    for warna in ("hitam", "merah"):
        g.probe(p, warna, *gc.SIMPAN[warna])


def _alat():
    """Alatnya sebagai gambar, karena PDF dari Qt tidak mengenal gradasi melingkar."""
    ruang = gc.BODI.adjusted(-8, -8, 14, 22)
    citra = QImage(round(ruang.width() * 2), round(ruang.height() * 2), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(2, 2)
    p.translate(-ruang.topLeft())
    gambar_alat(p)
    p.end()
    return citra, ruang.height() / ruang.width()


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    _tulis(p, TEPI, 34, lebar, "Ringkasan multimeter digital CD800a", 22, True)
    _tulis(p, TEPI, 64, lebar, "Batas dan ketelitiannya mengikuti buku petunjuk alat ini.", 11,
           warna="#5a666e")
    citra, rasio = _alat()
    besar = 214
    p.drawImage(QRectF(TEPI, 88, besar, besar * rasio), citra)
    x, sisa = TEPI + besar + 20, lebar - besar - 20
    y = 90 + _tabel(p, x, 90, sisa, (0, 108, 232), ("Yang diukur", "Pilih", "Caranya"), _CARA) + 16
    _judul_bagian(p, x, y, sisa, "Contoh menghitung ketelitian")
    _tulis(p, x, y + 24, sisa, "Layar 100.0 mV di batas 400 mV, ±(0,7% + 3): 0,7 mV + 3 × 0,1 mV = "
           "±1,0 mV. Nilai sebenarnya di antara 99,0 dan 101,0 mV.", 12)
    y = max(88 + besar * rasio, y + 66) + 16
    kolom = (lebar - 20) / 2
    y1 = y + _tabel(p, TEPI, y, kolom + 40, (0, 72, 268), ("Fungsi", "Batas ukur", "Ketelitian"),
                    _ketelitian())
    kanan, sempit = TEPI + kolom + 60, kolom - 40
    _judul_bagian(p, kanan, y, sempit, "Arti isi layar")
    y2 = y + 24 + _butir(p, kanan, y + 24, sempit, _LAYAR, 12)
    _judul_bagian(p, kanan, y2 + 8, sempit, "Keselamatan")
    y2 += 32 + _butir(p, kanan, y2 + 32, sempit, _AMAN, 12)
    return max(y1, y2)


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan CD800a")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
