"""Lembar kerja satu halaman A4: kosong untuk dibawa ke meja, atau terisi hasil dan selisihnya."""

from PyQt5.QtCore import QLineF, QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

import gambar_papan
import satuan
import skema
from laporan import tanggal
from rangkaian import Rakitan
from ringkasan import LEBAR, TEPI, _butir, _tulis

_AMAN = ("Semua tegangannya di bawah 13 V. Pasang rangkaian saat catu mati, dan jangan "
         "menghubungkannya ke listrik PLN.")
_WARNA = {"tepat": "#14582a", "hampir": "#6e4700", "salah": "#96201a"}


def _papan(lembar):
    r = Rakitan(lembar.papan())
    if not lembar.bergenerator:
        r.tulisan_gen = ("tidak", "dipakai")
    return potret_papan(r)


def potret_papan(r, kolom=None):
    """Papan rakit sebagai gambar, karena PDF dari Qt tidak mengenal gradasi melingkar.

    kolom: dipotong setelah kolom ini, supaya komponennya lebih besar.
    """
    ruang = gambar_papan.PAPAN.adjusted(-6, -4, 10, 16)
    if kolom:
        ruang.setRight(min(ruang.right(), gambar_papan.letak(f"A{kolom}")[0] + 62))
    citra = QImage(round(ruang.width() * 3), round(ruang.height() * 3), QImage.Format_RGB32)
    citra.fill(QColor("white"))
    p = QPainter(citra)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    p.translate(-ruang.topLeft())
    gambar_papan.papan(p, r)
    for i in gambar_papan.berkedip(r):       # difoto saat arusnya paling besar
        arus = r.arus_ingat(i)
        gambar_papan.led_bergerak(p, r, None, r.hasil.waktu[arus.index(max(arus))])
    gambar_papan.label(p, r)
    p.end()
    return citra, ruang.height() / ruang.width()


def _kepala(p, nomor, lembar, isi):
    y, lebar = 34, LEBAR - 2 * TEPI
    _tulis(p, TEPI, y, 400, f"Lembar kerja {nomor}", 12, warna="#5a666e")
    y += 17
    tinggi = _tulis(p, TEPI, y, 420, lembar.judul, 22, True)
    p.setPen(QPen(QColor("#8a959d"), 0.8))
    for i, (nama, teks) in enumerate((("Nama", ""), ("Tanggal", tanggal(isi["tanggal"])
                                                     if isi else ""))):
        yy = y - 8 + 24 * i
        _tulis(p, TEPI + 450, yy, 60, nama, 12, warna="#5a666e")
        _tulis(p, TEPI + 512, yy, 190, teks, 12)
        p.setPen(QPen(QColor("#8a959d"), 0.8))
        p.drawLine(QLineF(TEPI + 510, yy + 18, TEPI + lebar, yy + 18))
    return y + tinggi + 6


def _baris_tabel(lembar, isi, banding):
    """(judul kolom, lebar kolom, baris). Setelah dibandingkan, simulasinya ikut ditulis."""
    ukur = isi["ukur"] if isi else {}
    if banding is None:
        return (("Yang diukur", "Cara mengukur", "Hasil Anda"), (0.24, 0.56, 0.20),
                [((u.nama, u.cara, satuan.tulis(ukur[u.kunci], u.satuan) if u.kunci in ukur else ""),
                  "") for u in lembar.ukur])
    hasil, baris = {h.ukur.kunci: h for h in banding.hasil}, []
    for u in lembar.ukur:
        h = hasil.get(u.kunci)
        baris.append(((u.nama, u.cara, satuan.tulis(h.nilai, u.satuan) if h else "–",
                       satuan.tulis(h.seharusnya, u.satuan) if h else "–",
                       selisih(h) if h else "–"), h.status if h else ""))
    return (("Yang diukur", "Cara mengukur", "Hasil Anda", "Simulasi", "Selisih"),
            (0.21, 0.42, 0.13, 0.13, 0.11), baris)


def selisih(h):
    if h.selisih is None:
        return "dekat nol"
    return f"{h.selisih:+.0f}%".replace("-", "−")


def _tinggi(p, lebar, teks):
    """Tinggi tulisan tebal ukuran 11 pada lebar ini, tanpa menggambarnya."""
    h = QFont("Segoe UI")
    h.setPixelSize(11)
    h.setBold(True)
    p.setFont(h)
    return p.boundingRect(QRectF(0, 0, lebar, 400), int(Qt.TextWordWrap), teks).height()


def _tabel(p, y, lembar, isi, banding):
    judul, bagian, baris = _baris_tabel(lembar, isi, banding)
    lebar, atas = LEBAR - 2 * TEPI, y
    p.fillRect(QRectF(TEPI, y, lebar, 22), QColor("#0b5cad"))
    x = TEPI + 7
    for teks, b in zip(judul, bagian):
        _tulis(p, x, y + 3, lebar * b, teks, 11, True, "white")
        x += lebar * b
    y += 22
    for i, (sel, status) in enumerate(baris):
        # Lembar kosong diberi baris yang tinggi supaya mudah ditulisi tangan.
        tinggi = max(28 if banding else 40, *(_tinggi(p, lebar * b - 10, teks) + 10
                                              for teks, b in zip(sel, bagian)))
        if i % 2:
            p.fillRect(QRectF(TEPI, y, lebar, tinggi), QColor("#eef3f8"))
        x = TEPI + 7
        for j, (teks, b) in enumerate(zip(sel, bagian)):
            _tulis(p, x, y + 5, lebar * b - 10, teks, 11, j in (0, 2),
                   _WARNA.get(status, "#1d2529") if j > 1 else "#1d2529")
            x += lebar * b
        y += tinggi
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(TEPI, atas, lebar, y - atas))
    x = TEPI
    for b in bagian[:-1]:
        x += lebar * b
        p.drawLine(QLineF(x, atas + 22, x, y))
    return y - atas


def _komponen(p, y, lembar, isi):
    """Nilai komponen yang diukur sendiri, dalam satu baris."""
    y += _tulis(p, TEPI, y, 700, "Ukur dulu komponennya (boleh dilewati, tetapi hasilnya jadi lebih "
                                 "cocok):", 11, warna="#5a666e") + 5
    x, asli = TEPI, {k.nama: lembar.isi[k.nomor] for k in lembar.komponen}
    for nama, (jenis, _, nilai) in asli.items():
        satu = {"R": "Ω", "C": "F", "Z": "V"}[jenis]
        ada = (isi or {}).get("bahan", {}).get(nama)
        _tulis(p, x, y, 130, f"{nama}  ({satuan.tulis(nilai, satu)})", 12, True)
        _tulis(p, x + 104, y, 90, satuan.tulis(ada, satu) if ada else "", 12)
        p.setPen(QPen(QColor("#8a959d"), 0.8))
        p.drawLine(QLineF(x + 102, y + 18, x + 200, y + 18))
        x += 232
    return y + 30


def gambar_halaman(p, nomor, lembar, isi=None, banding=None):
    """isi: {"tanggal", "ukur", "bahan"} yang tersimpan. Mengembalikan letak bawah isinya."""
    lebar = LEBAR - 2 * TEPI
    y = _kepala(p, nomor, lembar, isi)
    y += _tulis(p, TEPI, y, lebar, lembar.tujuan, 12) + 10
    kotak = QRectF(TEPI, y, 330, 196)
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(kotak, 6, 6)
    p.save()
    p.translate(kotak.left() + 12, kotak.top() + 3)
    skema.gambar(p, lembar.skema, lembar.sumber)
    p.restore()
    kanan, y_kanan = TEPI + 350, y
    y_kanan += _butir(p, kanan, y_kanan, lebar - 350, "Siapkan", lembar.bahan)
    y_kanan += _butir(p, kanan, y_kanan, lebar - 350, "Setel alatnya", lembar.alat)
    y = max(kotak.bottom() + 10, y_kanan)
    citra, sisi = _papan(lembar)
    lebar_papan = 560
    p.drawImage(QRectF(TEPI, y, lebar_papan, lebar_papan * sisi), citra)
    _tulis(p, TEPI + lebar_papan + 12, y + 14, lebar - lebar_papan - 12, "Susunan yang sama di papan "
           "rakit simulator. Nama titiknya sama dengan di skema.", 11, warna="#5a666e")
    y += lebar_papan * sisi + 6
    y += _butir(p, TEPI, y, lebar, "Langkah",
                [f"{i}. {x}" for i, x in enumerate(lembar.langkah, 1)], bulat=False)
    y = _komponen(p, y, lembar, isi)
    y += _tabel(p, y, lembar, isi, banding) + 12
    if banding is None:
        y += _tulis(p, TEPI, y, lebar, "Pikirkan", 13, True, "#0b5cad") + 2
        y += _tulis(p, TEPI, y, lebar, lembar.tanya, 12) + 2
        for _ in range(3):
            y += 26
            p.setPen(QPen(QColor("#8a959d"), 0.8))
            p.drawLine(QLineF(TEPI, y, TEPI + lebar, y))
    else:
        y += _tulis(p, TEPI, y, lebar, "Kesimpulan", 13, True, "#0b5cad") + 2
        for teks in kesimpulan(lembar, banding):
            y += _tulis(p, TEPI, y, lebar, teks, 12) + 4
    _tulis(p, TEPI, 1066, lebar, _AMAN, 10, warna="#96201a")
    _tulis(p, TEPI, 1081, lebar, "Ketik hasilnya di aplikasi: Meja lab → Lembar. Aplikasi akan "
                                 "membandingkannya dengan simulasi.", 10, warna="#5a666e")
    return y


def kesimpulan(lembar, banding):
    """Kalimat penutup: yang terbukti, atau yang perlu diperiksa."""
    if banding.status == "tepat":
        return [lembar.arti]
    isi = [f"{h.ukur.nama}: {h.pesan}" for h in banding.hasil if h.status != "tepat"]
    if banding.dugaan:
        isi.append("Angkanya cocok jika: " + " Atau: ".join(banding.dugaan))
    return isi


def simpan(berkas, nomor, lembar, isi=None, banding=None):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    tulis = QPdfWriter(str(berkas))
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    tulis.setResolution(288)
    tulis.setTitle(f"Lembar kerja: {lembar.judul}")
    p = QPainter()
    if not p.begin(tulis):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                     | QPainter.SmoothPixmapTransform)
    p.scale(3, 3)
    gambar_halaman(p, nomor, lembar, isi, banding)
    p.end()
