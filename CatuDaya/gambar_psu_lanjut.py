"""Isi layar GPP-4323 untuk menu System dan Advance, serta tampilan Type2 sampai Type7."""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QPen, QPolygonF

from psu_lanjut import JENIS_TEMPLET, templet

WARNA = {1: "#ffe44a", 2: "#4fd6f0", 3: "#e58af0", 4: "#5fe06a"}
PUTIH, REDUP, MERAH, GARIS = "#e8edf2", "#8d99a6", "#ff4438", "#8fa9d8"
_KIRI, _KANAN, _TENGAH = Qt.AlignLeft, Qt.AlignRight, Qt.AlignCenter
# Volt, ampere, dan watt per kotak di tampilan gelombang, dari yang paling teliti.
_SKALA = {"v": (0.5, 1, 2, 5, 10), "i": (0.02, 0.05, 0.1, 0.2, 0.5, 1), "p": (0.5, 1, 2, 5, 10, 20)}


def _isi(p, x, y, lebar, tinggi, isi, ukuran=13, warna=PUTIH, rata=_KIRI, tebal=False,
         huruf="Arial"):
    h = QFont(huruf)
    h.setPixelSize(ukuran)
    h.setBold(tebal)
    p.setFont(h)
    p.setPen(QColor(warna))
    p.drawText(QRectF(x, y, lebar, tinggi), int(rata | Qt.AlignVCenter), isi)


def _angka(j, kunci, x, desimal=0, lebar=0):
    """(teks, warna) sebuah angka. Yang sedang diubah berwarna merah."""
    isian = j.isian
    if isian and isian.kunci == kunci:
        if isian.ketik:
            return isian.ketik + "_", MERAH
        return f"{x:0{lebar}.{desimal}f}", MERAH
    return f"{x:0{lebar}.{desimal}f}", PUTIH


def _baris(p, y, nama, teks, warna=PUTIH, x=14):
    _isi(p, x, y, 110, 18, nama, 13, PUTIH, tebal=True)
    _isi(p, x + 96, y, 230, 18, f": {teks}", 13, warna, tebal=True)


def halaman(p, psu):
    """Isi halaman menu di antara baris atas dan tombol fungsi."""
    p.fillRect(QRectF(0, 18, 480, 229), QColor("#020306"))
    j = psu.lanjut
    akar = j.halaman
    while akar in j.INDUK and j.INDUK[akar] not in ("system", "advance"):
        akar = j.INDUK[akar]
    {"versi": _versi, "seq": _urutan, "dly": _urutan, "monitor": _monitor, "recorder": _rekam,
     "display": _display, "advance": _menu}.get(akar, _system)(p, psu, j)


def _system(p, psu, j):
    for i, (nama, isi) in enumerate((
            ("Interface", j.antarmuka), ("USB Baud", "115200"), ("RS232 Baud", "115200  8,N,1,N"),
            ("Language", "English"), ("Beeper", "On" if j.bunyi else "Off"),
            ("Power On", j.saat_nyala), ("Back Light", j.terang))):
        _baris(p, 30 + 22 * i, nama, isi)


def _versi(p, psu, j):
    for i, (nama, isi) in enumerate((("Model", "GPP-4323"), ("Firmware", "SIMULATOR"),
                                     ("Serial No.", "-"))):
        _baris(p, 40 + 24 * i, nama, isi)


def _menu(p, psu, j):
    for i, (nama, isi) in enumerate((
            ("Display", f"Type{j.tampil}"),
            *((n, "On" if k else "Off") for n, k in (
                ("Sequence", any(s.mulai is not None for s in j.seq.values())),
                ("Delay", any(s.mulai is not None for s in j.dly.values())),
                ("Monitor", any(m.jalan for m in j.pantau.values())),
                ("Recorder", j.rekam_mulai is not None))))):
        _baris(p, 40 + 24 * i, nama, isi)


def _display(p, psu, j):
    """Contoh kecil setiap jenis tampilan. Yang dipakai dibingkai merah."""
    for n in range(1, 8):
        x, y = 14 + 116 * ((n - 1) % 4), 30 + 104 * ((n - 1) // 4)
        kotak = QRectF(x, y, 104, 74)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(MERAH if n == j.tampil else GARIS), 2 if n == j.tampil else 1))
        p.drawRect(kotak)
        p.setPen(QPen(QColor(REDUP), 1))
        if n in (1, 3):
            p.drawLine(QPointF(x + 52, y), QPointF(x + 52, y + 74))
            p.drawLine(QPointF(x, y + 37), QPointF(x + 104, y + 37))
        elif n == 2:
            for i in (1, 2, 3):
                p.drawLine(QPointF(x, y + 18.5 * i), QPointF(x + 104, y + 18.5 * i))
        elif n >= 6:
            for i in (1, 2, 3):
                p.drawLine(QPointF(x + 22, y + 12 * i), QPointF(x + 98, y + 12 * i))
        if n < 6:
            _isi(p, x, y, 104, 74, {4: "CH + set", 5: "CH"}.get(n, ""), 12, REDUP,
                 _TENGAH)
        _isi(p, x, y + 76, 104, 18, f"Type{n}", 13, MERAH if n == j.tampil else PUTIH, _TENGAH, True)


# --- Sequence dan Delay --------------------------------------------------

def _urutan(p, psu, j):
    n, seq = j.kanal, j.halaman.startswith(("seq", "templet", "jenis"))
    s, warna = (j.seq if seq else j.dly)[n], WARNA[n]
    jalan = s.mulai is not None
    _isi(p, 10, 24, 200, 18, f"CH{n} {'Sequence' if seq else 'Delay'}: {'On' if jalan else 'Off'}", 15,
         warna, tebal=True)
    if j.halaman.startswith(("templet", "jenis")):
        _templet(p, j)
        return
    if j.halaman.endswith("_mem"):
        _berkas(p, psu, j, "SEQ" if seq else "DLY", ("MEM",))
        return
    siklus = ("Infinite", PUTIH) if s.tak_hingga else _angka(j, "siklus", s.siklus, 0, 4)
    kiri = [("Cycles", *siklus), ("Start", *_angka(j, "awal", s.awal, 0, 4)),
            ("Groups", *_angka(j, "grup", s.grup, 0, 4)), ("End State", s.akhir, PUTIH)]
    if not seq:
        besaran, tanda, batas = j.henti_dly[n]
        teks, w = _angka(j, "henti", batas, 3)
        satu = {"v": "V", "i": "A", "p": "W"}.get(besaran, "")
        kiri.append(("Stop", f"{besaran.upper()} {tanda} {teks} {satu}" if besaran else "None", w))
        if j.halaman == "dly_waktu":
            kiri.append(("Time Gen", j.cara_waktu, PUTIH))
            dua = (("On Delay", "lama_nyala"), ("Off Delay", "lama_mati")) if (
                j.cara_waktu == "FixTime") else (("Base Time", "dasar_waktu"), ("Step", "langkah"))
            kiri += [(nama, *_angka(j, k, getattr(j, k), 0, 3)) for nama, k in dua]
    for i, (nama, isi, w) in enumerate(kiri):
        _baris(p, 48 + 21 * i, nama, isi, w, 10)
    _tabel(p, j, s, seq, warna)
    if jalan:
        _isi(p, 10, 226, 190, 18, f"Grup {s.kini if s.kini is not None else '-'} berjalan", 13,
             warna)


def _tabel(p, j, s, seq, warna):
    """Delapan grup sekaligus."""
    judul = ("No.", "Time(s)", "Volt(V)", "Curr(A)") if seq else ("No.", "Time(s)", "State")
    x0, lebar = 226, 250 / len(judul)
    for i, isi in enumerate(judul):
        _isi(p, x0 + lebar * i, 24, lebar, 18, isi, 13, "#9fc0ff", _TENGAH, True)
    awal = s.nomor // 8 * 8
    for i in range(8):
        n, y = awal + i, 45 + 24.5 * i
        if n >= 2048:
            break
        pilih = n == s.nomor
        if n == s.kini:
            p.fillRect(QRectF(x0, y, 250, 23), QColor("#1d5a2a"))
        elif pilih:
            p.fillRect(QRectF(x0, y, 250, 23), QColor("#16284f"))
        isi = s.baris(n)
        kolom = [("nomor", n, 0, 4), ("lama", isi[2 if seq else 1], 0, 4)]
        if seq:
            kolom += [("volt", isi[0], 3, 6), ("arus", isi[1], 4, 6)]
        for k, (kunci, x, desimal, panjang) in enumerate(kolom):
            teks, w = _angka(j, kunci, x, desimal, panjang) if pilih else (
                f"{x:0{panjang}.{desimal}f}", PUTIH)
            dalam = s.awal <= n < s.awal + s.grup
            _isi(p, x0 + lebar * k, y, lebar, 23, teks, 14, w if dalam or w == MERAH else REDUP,
                 _TENGAH, huruf="Consolas")
        if not seq:
            _isi(p, x0 + lebar * 2, y, lebar, 23, "On" if isi[0] else "Off", 14,
                 "#52e052" if isi[0] else REDUP, _TENGAH, huruf="Consolas")
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(GARIS), 1))
    p.drawRect(QRectF(x0, 22, 250, 222))


def _templet(p, j):
    volt = j.objek == "Volt"
    satu, desimal = ("V", 3) if volt else ("A", 4)
    kiri = [("Object", "Voltage" if volt else "Current", PUTIH), ("Type", j.jenis, PUTIH)]
    for nama, kunci in (("Max Value", "atas"), ("Min Value", "bawah")):
        teks, w = _angka(j, kunci, getattr(j, kunci), desimal, 6)
        kiri.append((nama, f"{teks} {satu}", w))
    for nama, kunci in (("Start", "mulai"), ("Points", "titik"), ("Interval", "jeda")):
        kiri.append((nama, *_angka(j, kunci, getattr(j, kunci), 0, 4)))
    kiri.append(("Inverted", "On" if j.balik else "Off", PUTIH))
    for i, (nama, isi, w) in enumerate(kiri):
        _baris(p, 48 + 21 * i, nama, isi, w, 10)
    kotak = QRectF(250, 48, 214, 150)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(GARIS), 1))
    p.drawRect(kotak)
    nilai = templet(j.jenis if j.jenis in JENIS_TEMPLET else "Sine", 1.0, 0.0, j.titik, j.balik)
    langkah = (kotak.width() - 16) / len(nilai)
    titik = []
    for i, y in enumerate(nilai):            # setiap titik ditahan selama satu interval
        yy = kotak.bottom() - 10 - y * (kotak.height() - 20)
        titik += [QPointF(kotak.x() + 8 + i * langkah, yy),
                  QPointF(kotak.x() + 8 + (i + 1) * langkah, yy)]
    p.setPen(QPen(QColor(WARNA[j.kanal]), 1.8))
    p.drawPolyline(QPolygonF(titik))
    _isi(p, 250, 202, 214, 18, f"{j.titik * j.jeda} detik satu siklus", 13, REDUP, _TENGAH)


# --- Monitor dan Recorder ------------------------------------------------

def _monitor(p, psu, j):
    m, n = j.m, psu.aktif
    _isi(p, 10, 24, 220, 18, f"CH{n} Monitor: {'On' if m.jalan else 'Off'}", 15, WARNA[n], tebal=True)
    for i, (nama, k, satu) in enumerate((("Voltage", "v", "V"), ("Current", "i", "A"),
                                         ("Power", "p", "W"))):
        teks, w = _angka(j, k, m.nilai[k], 3)
        dipilih = bool(m.tanda[k])
        _baris(p, 54 + 24 * i, nama, f"{m.tanda[k] or 'Off':>3}  {teks} {satu}",
               w if w == MERAH else PUTIH if dipilih else REDUP, 14)
    _baris(p, 134, "Logic", m.logika, x=14)
    _isi(p, 14, 164, 90, 18, "Stop Type", 13, PUTIH, tebal=True)
    for i, nama in enumerate(("Outoff", "Alarm", "Beeper")):
        _isi(p, 112 + 74 * i, 164, 70, 18, nama, 13, PUTIH if nama in m.henti else "#4f5a66",
             tebal=True)
    k = psu.kanal[n]
    _isi(p, 14, 200, 330, 20, f"{k.volt:.4f} V   {k.arus:.4f} A   {k.volt * k.arus:.3f} W", 15,
         WARNA[n], huruf="Consolas")


def _rekam(p, psu, j):
    if j.halaman == "rekam_mem":
        _berkas(p, psu, j, "REC", ("MEM", "USB"))
        return
    baris = len({x[0] for x in j.data_rekam})
    _baris(p, 34, "Recorder", "On" if j.rekam_mulai is not None else "Off")
    _isi(p, 14, 56, 110, 18, "REC Channels", 13, PUTIH, tebal=True)
    for i, n in enumerate(sorted(j.rekam_kanal)):
        _isi(p, 120 + 48 * i, 56, 46, 18, f"CH{n}", 13, WARNA[n], tebal=True)
    teks, w = _angka(j, "rekam_jeda", j.rekam_jeda, 0, 3)
    _baris(p, 78, "REC Period", f"{teks} s", w)
    _baris(p, 100, "REC Groups", *_angka(j, "rekam_grup", j.rekam_grup, 0, 6))
    _baris(p, 122, "REC Path", f"{j.tempat}:\\RECORD0{j.berkas}")
    _baris(p, 144, "Terekam", f"{baris} dari {j.rekam_grup}")


def _berkas(p, psu, j, awalan, tempat):
    """Daftar berkas: kolom kiri tempatnya, kolom kanan sepuluh nomor."""
    p.setPen(QPen(QColor(GARIS), 1))
    p.drawLine(QPointF(118, 44), QPointF(118, 244))
    for i, nama in enumerate(tempat):
        dipakai = nama == (j.tempat if len(tempat) > 1 else "MEM")
        if dipakai:
            p.fillRect(QRectF(12, 48 + 22 * i, 96, 19), QColor("#e8edf2"))
        _isi(p, 18, 48 + 22 * i, 90, 19, nama, 13, "#10141a" if dipakai else PUTIH, tebal=True)
    for n in range(10):
        y = 46 + 19.6 * n
        nama = f"RECORD0{n}" if awalan == "REC" else f"{awalan}0{n}"
        ada = f"{awalan}{n}" in psu.memori
        if n == j.berkas:
            p.fillRect(QRectF(126, y, 340, 18.6), QColor("#16284f"))
        _isi(p, 134, y, 150, 18.6, nama, 13, PUTIH if ada else REDUP)
        _isi(p, 300, y, 160, 18.6, "terisi" if ada else "kosong", 13, "#52e052" if ada else REDUP)


# --- Tampilan utama Type2 sampai Type7 -----------------------------------

def tampilan(p, psu, baris_nilai):
    """Menggambar tampilan utama selain Type1. baris_nilai: fungsi penulis Vset, Iset, dan lain."""
    t = psu.lanjut.tampil
    if t == 2:
        for i, n in enumerate((1, 2, 3, 4)):
            _kanal(p, psu, n, QRectF(0, 20 + 57 * i, 479, 56), 34)
    elif t == 3:
        for n, x, y in ((1, 0, 20), (2, 241, 20), (4, 0, 134), (3, 241, 134)):
            _kanal(p, psu, n, QRectF(x, y, 238, 112), 40)
    elif t in (4, 5):
        _besar(p, psu, psu.aktif, t == 4, baris_nilai)
    else:
        _gelombang(p, psu, t == 7, baris_nilai)


def _keadaan(k):
    if k.trip:
        return k.trip, MERAH
    if k.load:
        return k.jenis, "#ff9a2e"
    if not k.keluar:
        return "OFF", "#7c8794"
    return ("CC", MERAH) if k.cc else ("CV", "#52e052")


def _kanal(p, psu, n, kotak, besar):
    k = psu.kanal[n]
    warna = "#ff9a2e" if k.load else WARNA[1 if n == 2 and psu.rangkai else n]
    redup = warna if k.keluar else QColor(warna).darker(210).name()
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(GARIS), 1))
    p.drawRect(kotak)
    x, y = kotak.x(), kotak.y()
    _isi(p, x + 8, y + 4, 40, 22, f"CH{n}", 15, warna, tebal=True)
    mendatar = kotak.width() > 300
    _isi(p, x + (50 if mendatar else 8), y + (4 if mendatar else 26), 40, 22, _keadaan(k)[0], 15,
         _keadaan(k)[1])
    nilai = ((k.volt, "07.4f", "V"), (k.arus, ".4f", "A"), (k.volt * k.arus, "06.2f", "W"))
    if mendatar:
        for i, (z, bentuk, satu) in enumerate(nilai):
            _isi(p, x + 88 + 130 * i, y + 8, 112, 40, f"{z:{bentuk}}", 30, redup, _KANAN)
            _isi(p, x + 202 + 130 * i, y + 26, 18, 18, satu, 13, redup)
        return
    _isi(p, x + 70, y + 6, 142, 50, f"{k.volt:07.4f}", besar, redup, _KANAN)
    _isi(p, x + 216, y + 32, 18, 18, "V", 13, redup)
    for i, (z, bentuk, satu) in enumerate(nilai[1:][::-1]):
        _isi(p, x + 4 + 112 * i, y + 64, 96, 34, f"{z:{bentuk}}", 27, redup, _KANAN)
        _isi(p, x + 101 + 112 * i, y + 76, 18, 18, satu, 12, redup)


def _besar(p, psu, n, dengan_setelan, baris_nilai):
    k = psu.kanal[n]
    warna = "#ff9a2e" if k.load else WARNA[n]
    redup = warna if k.keluar else QColor(warna).darker(210).name()
    geser = 0 if dengan_setelan else 26
    keadaan, w = _keadaan(k)
    _isi(p, 14, 26, 90, 36, f"CH{n}", 28, warna, tebal=True)
    _isi(p, 14, 64, 90, 34, keadaan, 26, w, huruf="Consolas")
    _isi(p, 90, 22 + geser, 340, 88, f"{k.volt:07.4f}", 84, redup, _KANAN)
    _isi(p, 436, 72 + geser, 40, 30, "V", 26, redup)
    _isi(p, 0, 112 + geser, 200, 60, f"{k.volt * k.arus:06.2f}", 48, redup, _KANAN)
    _isi(p, 204, 136 + geser, 40, 26, "W", 20, redup)
    _isi(p, 240, 112 + geser, 190, 60, f"{k.arus:.4f}", 48, redup, _KANAN)
    _isi(p, 436, 136 + geser, 40, 26, "A", 20, redup)
    if dengan_setelan:
        p.setPen(QPen(QColor("#8fa0ae"), 1))
        p.drawLine(QPointF(14, 184), QPointF(466, 184))
        baris_nilai(p, psu, k, 60, 194, 290)


def _gelombang(p, psu, dengan_setelan, baris_nilai):
    """Type6 dan Type7: tegangan, arus, dan daya kanal yang aktif selama 30 detik terakhir."""
    j, n = psu.lanjut, psu.aktif
    warna = QColor(WARNA[n])
    bawah = 176 if dengan_setelan else 244
    kotak = QRectF(76, 24, 398, bawah - 24)
    p.setPen(QPen(QColor("#2b3542"), 1))
    for i in range(11):
        x = kotak.x() + kotak.width() * i / 10
        p.drawLine(QPointF(x, kotak.top()), QPointF(x, kotak.bottom()))
    for i in range(9):
        y = kotak.y() + kotak.height() * i / 8
        p.drawLine(QPointF(kotak.left(), y), QPointF(kotak.right(), y))
    _isi(p, 6, 20, 60, 18, f"CH{n}", 13, WARNA[n], tebal=True)
    data = [(t, (v, i, v * i)) for t, isi in j.riwayat for v, i in (isi[n - 1],)]
    for a, (kunci, nama, satu) in enumerate((("v", "Voltage", "V"), ("i", "Current", "A"),
                                             ("p", "Power", "W"))):
        terang = warna.darker((100, 140, 190)[a])
        puncak = max((abs(x[a]) for _, x in data), default=0.0)
        skala = next((s for s in _SKALA[kunci] if puncak <= 6 * s), _SKALA[kunci][-1])
        pilih = kunci == j.acuan_pilih
        _isi(p, 4, 40 + 15 * a, 70, 15, ("▸" if pilih else "  ") + nama, 11,
             MERAH if pilih else terang.name())
        _isi(p, 6, 90 + 15 * a, 68, 15, f"{skala:g}{satu}/D", 11, terang.name())
        dasar = kotak.bottom() - kotak.height() / 8 * (1 + a * 0.35 + j.acuan[kunci] * 0.5)
        satu_kotak = kotak.height() / 8
        p.setPen(QPen(terang, 1.8))
        titik = [QPointF(kotak.right() - (psu.kini - t) / 30 * kotak.width(), max(
            kotak.top(), min(kotak.bottom(), dasar - x[a] / skala * satu_kotak))) for t, x in data
            if psu.kini - t <= 30]
        if len(titik) > 1:
            p.drawPolyline(QPolygonF(titik))
        _isi(p, kotak.right() - 10, dasar - 8, 14, 16, "◂", 11, terang.name(), _KANAN)
    _isi(p, 6, 140, 68, 15, "3.0s/D", 11, PUTIH)
    k = psu.kanal[n]
    if dengan_setelan:
        keadaan, w = _keadaan(k)
        redup = WARNA[n] if k.keluar else warna.darker(210).name()
        _isi(p, 60, 178, 50, 30, keadaan, 20, w, huruf="Consolas")
        _isi(p, 110, 176, 160, 36, f"{k.volt:07.4f}", 32, redup, _KANAN)
        _isi(p, 273, 190, 20, 18, "V", 13, redup)
        _isi(p, 40, 212, 110, 32, f"{k.volt * k.arus:06.2f}", 26, redup, _KANAN)
        _isi(p, 152, 222, 20, 18, "W", 12, redup)
        _isi(p, 170, 212, 100, 32, f"{k.arus:.4f}", 26, redup, _KANAN)
        _isi(p, 273, 222, 20, 18, "A", 12, redup)
        baris_nilai(p, psu, k, 300, 182, 90)
