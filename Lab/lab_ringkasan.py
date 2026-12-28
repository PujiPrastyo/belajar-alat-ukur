"""Ringkasan meja lab satu halaman A4: cara mencari kerusakan dan nilai sehat rangkaiannya."""

from PyQt5.QtCore import QMarginsF, QRectF
from PyQt5.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter

import kasus_lab
from lembar_pdf import potret_papan
from ringkasan import LEBAR, TEPI, _butir, _tulis

TINGGI_PAPAN = 146
_URUT = ["Dengarkan keluhannya: mati, lemah, cacat, atau salah waktunya?",
         "Periksa catu dayanya dulu, lalu masukan, lalu keluarannya.",
         "Ukur di tengah. Kalau di sana masih benar, yang rusak ada di belakangnya.",
         "Bandingkan setiap titik dengan nilai sehatnya. Cari yang pertama kali berbeda.",
         "Ganti satu komponen, lalu ukur lagi."]
_ARTI = ["Kedua kaki sama tegangannya: korslet, atau tidak ada arus yang lewat.",
         "Satu kaki penuh, kaki lainnya nol: komponennya putus.",
         "DC benar tetapi sinyalnya hilang: curigai kapasitor di jalur sinyal.",
         "Tegangannya sama untuk dua dugaan? Matikan catu, buang muatan kapasitor, lalu ukur "
         "hambatannya.",
         "Dioda, LED, dan transistor hanya menghantar ke satu arah. Hampir 0 Ω ke dua arah "
         "berarti korslet."]


def _rangkaian(p, x, y, lebar, k):
    """Satu rangkaian: papannya dan tegangan setiap titiknya. Mengembalikan tingginya."""
    awal = y
    y += _tulis(p, x, y, lebar, k.judul, 13, True, "#0b5cad") + 3
    r = kasus_lab.acuan(k.kunci)
    kolom = max(int(kaki[1:]) for b in r.papan.bagian for kaki in b.kaki if kaki[1:].isdigit())
    citra, rasio = potret_papan(r, kolom)
    besar = min(lebar, TINGGI_PAPAN / rasio)
    p.drawImage(QRectF(x, y, besar, besar * rasio), citra)
    y += besar * rasio + 4
    for i, (titik, isi) in enumerate(k.sehat()):         # tiga nilai sebaris
        satu = x + i % 3 * lebar / 3
        lewat = 30 if len(titik) < 3 else 58
        _tulis(p, satu, y + i // 3 * 16, lewat, titik, 11, True)
        _tulis(p, satu + lewat - 8, y + i // 3 * 16, lebar / 3 - lewat + 12, isi, 11)
    return y + -(-len(k.sehat()) // 3) * 16 - awal


def gambar_halaman(p):
    lebar = LEBAR - 2 * TEPI
    kolom = (lebar - 24) / 2
    kanan = TEPI + kolom + 24
    _tulis(p, TEPI, 34, lebar, "Ringkasan mencari kerusakan", 22, True)
    _tulis(p, TEPI, 64, lebar, "Nilainya dihitung dari simulasi. Alat sungguhan bisa berbeda "
           "beberapa persen karena toleransi komponen.", 11, warna="#5a666e")
    y = 90 + max(_butir(p, TEPI, 90, kolom, "Urutannya", _URUT),
                 _butir(p, kanan, 90, kolom, "Arti hasil ukur", _ARTI))
    y += _tulis(p, TEPI, y, lebar, "Tegangan saat sehat, diukur ke ground", 15, True) + 6
    daftar = kasus_lab.DAFTAR
    for kiri, kedua in zip(daftar[::2], daftar[1::2]):
        y += max(_rangkaian(p, TEPI, y, kolom, kiri), _rangkaian(p, kanan, y, kolom, kedua)) + 16
    return y


def simpan(berkas):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle("Ringkasan mencari kerusakan")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p)
    p.end()
