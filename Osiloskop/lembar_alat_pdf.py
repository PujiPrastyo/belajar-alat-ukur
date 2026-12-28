"""Lembar kerja satu alat, satu halaman A4: kosong untuk dicetak, atau terisi hasilnya."""

from PyQt5.QtCore import QLineF, QMarginsF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

from lembar_alat import status, tulis
from tulisan_pdf import LEBAR, TEPI, _butir, _tulis

_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
          "Oktober", "November", "Desember")
_WARNA = {"tepat": "#14582a", "hampir": "#6e4700", "salah": "#96201a"}
_ISI = LEBAR - 2 * TEPI


def tanggal(iso):
    tahun, bulan, hari = iso.split("-")
    return f"{int(hari)} {_BULAN[int(bulan) - 1]} {tahun}"


def _garis(p, x1, y1, x2, y2, warna="#8a959d"):
    p.setPen(QPen(QColor(warna), 0.8))
    p.drawLine(QLineF(x1, y1, x2, y2))


def _kode(p, y, isi):
    """Program Arduino dalam kotak berhuruf lebar tetap."""
    huruf = QFont("Consolas")
    huruf.setPixelSize(11)
    baris = isi.strip().split("\n")
    tinggi = 15 * len(baris) + 14
    p.fillRect(QRectF(TEPI, y, _ISI, tinggi), QColor("#f2f5f7"))
    p.setFont(huruf)
    p.setPen(QColor("#1d2529"))
    for i, x in enumerate(baris):
        p.drawText(QRectF(TEPI + 10, y + 7 + 15 * i, _ISI - 20, 15), int(Qt.AlignVCenter), x)
    return tinggi + 10


def _tabel(p, y, lembar, isi, hasil):
    judul = ("Yang diukur", "Cara mengukur", "Hasil Anda") + (("Seharusnya",
                                                               "Penilaian") if hasil else ())
    bagian = (0.2, 0.34, 0.13, 0.13, 0.2) if hasil else (0.26, 0.54, 0.2)
    ada, ukur = {h.ukur.kunci: h for h in hasil or ()}, (isi or {}).get("ukur", {})
    atas = y
    p.fillRect(QRectF(TEPI, y, _ISI, 22), QColor("#0b5cad"))
    x = TEPI + 7
    for teks, b in zip(judul, bagian):
        _tulis(p, x, y + 3, _ISI * b, teks, 11, True, "white")
        x += _ISI * b
    y += 22
    for i, u in enumerate(lembar.ukur):
        h = ada.get(u.kunci)
        sel = [u.nama, u.cara, tulis(ukur[u.kunci], u.satuan) if u.kunci in ukur else ""]
        if hasil:
            sel += [tulis(h.wajar[0], u.satuan) if h and h.wajar else "–",
                    "–" if h is None else h.pesan or "Cocok."]
        p.save()                                         # diukur dulu tingginya, di luar halaman
        p.setClipRect(QRectF(0, 0, 0, 0))
        tinggi = max(38, *(_tulis(p, 0, 0, _ISI * b - 12, t, 11, True) + 10 for t, b in zip(sel,
                                                                                            bagian)))
        p.restore()
        if i % 2:
            p.fillRect(QRectF(TEPI, y, _ISI, tinggi), QColor("#eef3f8"))
        x = TEPI + 7
        for j, (t, b) in enumerate(zip(sel, bagian)):
            _tulis(p, x, y + 5, _ISI * b - 12, t, 11, j in (0, 2),
                   _WARNA.get(h.status, "#1d2529") if h and j > 1 else "#1d2529")
            x += _ISI * b
        y += tinggi
    p.setPen(QPen(QColor("#b9c4cc"), 0.8))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(TEPI, atas, _ISI, y - atas))
    x = TEPI
    for b in bagian[:-1]:
        x += _ISI * b
        _garis(p, x, atas + 22, x, y, "#b9c4cc")
    return y - atas


def gambar_halaman(p, alat, nomor, lembar, isi=None, hasil=None):
    """isi: simpanan kemajuannya. Mengembalikan letak bawah isinya."""
    y = 34
    _tulis(p, TEPI, y, 400, f"Lembar kerja {alat} {nomor}", 12, warna="#5a666e")
    for i, (nama, teks) in enumerate((("Nama", ""), ("Tanggal",
                                                     tanggal(isi["tanggal"]) if isi else ""))):
        _tulis(p, TEPI + 450, y + 9 + 24 * i, 60, nama, 12, warna="#5a666e")
        _tulis(p, TEPI + 512, y + 9 + 24 * i, 190, teks, 12)
        _garis(p, TEPI + 510, y + 27 + 24 * i, TEPI + _ISI, y + 27 + 24 * i)
    y += 17
    y += _tulis(p, TEPI, y, 420, lembar.judul, 22, True) + 6
    y += _tulis(p, TEPI, y, _ISI, lembar.tujuan, 12) + 10
    y += _butir(p, TEPI, y, _ISI, "Siapkan", lembar.bahan)
    if lembar.kode:
        y += _tulis(p, TEPI, y, _ISI, "Program Arduino", 13, True, "#0b5cad") + 4
        y += _kode(p, y, lembar.kode)
    y += _butir(p, TEPI, y, _ISI, "Langkah", [f"{i}. {x}" for i, x in enumerate(lembar.langkah, 1)],
                bulat=False)
    if lembar.isian:
        x = TEPI
        for i in lembar.isian:
            _tulis(p, x, y, 200, i.nama, 12, True)
            nilai = (isi or {}).get("bahan", {}).get(i.kunci)
            _tulis(p, x + 160, y, 120, tulis(nilai, i.satuan) if nilai is not None else "", 12)
            _garis(p, x + 158, y + 18, x + 290, y + 18)
            x += 330
        y += 32
    y += _tabel(p, y, lembar, isi, hasil) + 14
    if hasil is None:
        y += _tulis(p, TEPI, y, _ISI, "Pikirkan", 13, True, "#0b5cad") + 2
        y += _tulis(p, TEPI, y, _ISI, lembar.tanya, 12) + 2
        for _ in range(3):
            y += 26
            _garis(p, TEPI, y, TEPI + _ISI, y)
    elif status(hasil) == "tepat":
        y += _tulis(p, TEPI, y, _ISI, "Kesimpulan", 13, True, "#0b5cad") + 2
        y += _tulis(p, TEPI, y, _ISI, lembar.arti, 12)
    _tulis(p, TEPI, 1081, _ISI, "Ketik hasilnya di aplikasi: Alat asli → Lembar.", 10, warna="#5a666e")
    return y


def simpan(berkas, alat, nomor, lembar, isi=None, hasil=None):
    """Menulis PDF. OSError jika berkasnya tidak bisa ditulis."""
    kertas = QPdfWriter(str(berkas))
    kertas.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF()))
    kertas.setResolution(288)
    kertas.setTitle(f"Lembar kerja: {lembar.judul}")
    p = QPainter()
    if not p.begin(kertas):
        raise OSError(f"Tidak bisa menulis {berkas}")
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(3, 3)
    gambar_halaman(p, alat, nomor, lembar, isi, hasil)
    p.end()
