"""CD800a di atas meja: layar, tombol, sakelar, dan kedua probenya.

Meja, benda, dan cara menggerakkan probenya sama dengan multimeter analog, jadi diwarisi dari
alat.py. Yang berbeda hanya alatnya sendiri.
"""

import math
import random

from PyQt5.QtCore import QEasingCurve, QPointF, Qt, QTimer
from PyQt5.QtGui import QPainter

import gambar_cd as gc
from alat import Alat
from cd800a import FUNGSI, POSISI, R_MA, Bacaan, Cd800a
from papan_ketik import Bagian

LAMA_TAHAN = 900              # milidetik: RANGE ditahan untuk kembali ke otomatis
SATU_BACAAN = 330             # layarnya diperbarui sekitar tiga kali per detik
BALIK = ("OHM", "BUNYI", "DIODA", "CAP")     # di sini probe merah yang positif, tidak seperti analog


class MejaCd(Alat):
    SIMPAN = gc.SIMPAN

    def __init__(self):
        self.mesin = Cd800a()
        self.peragaan = None                 # Bacaan yang dipajang untuk soal, lihat tampilkan()
        super().__init__()
        self.bacaan = Bacaan("off")
        self.goyang = True                   # angka terakhirnya berubah-ubah seperti alat asli
        self._sudut = gc.SUDUT["OFF"]
        self._tertekan, self._lama = None, False
        self._tahan = QTimer(self, interval=LAMA_TAHAN, singleShot=True)
        self._tahan.timeout.connect(self._ditahan)
        self._perbarui_layar = QTimer(self, interval=SATU_BACAAN)
        self._perbarui_layar.timeout.connect(self._goyang)

    def showEvent(self, kejadian):
        super().showEvent(kejadian)
        self._perbarui_layar.start()

    def hideEvent(self, kejadian):
        super().hideEvent(kejadian)
        self._perbarui_layar.stop()

    # --- Keadaan alat ----------------------------------------------------

    @property
    def batas(self):
        return self.bacaan.batas

    @property
    def fungsi(self):
        return self.mesin.fungsi

    @property
    def sekring(self):
        return self.mesin.sekring

    @sekring.setter
    def sekring(self, utuh):
        self.mesin.sekring = utuh

    def putar(self, posisi):
        """posisi: nama di POSISI. Angka dari halaman multimeter analog berarti OFF."""
        posisi = posisi if posisi in POSISI else "OFF"
        if posisi == self.mesin.posisi:
            return
        self.mesin.putar(posisi)
        self.bunyi.emit("klik")
        awal, akhir = self._sudut, gc.SUDUT[posisi]

        def langkah(t):
            self._sudut = awal + (akhir - awal) * t
            self.update()

        self._jalankan("kenop", 220, QEasingCurve.OutBack, langkah)
        self._ukur()

    def ke_fungsi(self, fungsi):
        """Memutar sakelar dan menekan SELECT sampai fungsinya sesuai. Dipakai halaman."""
        posisi = next(p for p, isi in FUNGSI.items() if fungsi in isi)
        self.putar(posisi)
        while self.mesin.fungsi != fungsi:
            self.mesin.tekan("HZ" if posisi == "HZ" else "SELECT")
        self._ukur()

    def tampilkan(self, batas, nilai):
        """Memajang satu isi layar untuk ditanyakan. Alatnya tidak bisa disentuh."""
        self.putar("OFF")
        self.pasang(None)
        self.ke_fungsi(batas.fungsi)
        self.terkunci, self.probe_bebas = True, False
        self.peragaan = Bacaan("pas", batas.tulis(nilai), batas.satuan, nilai, batas)
        self._ukur()

    def pasang(self, benda, gangguan=None):
        self.peragaan = None
        super().pasang(benda, gangguan)

    def pajang(self, benda):
        """Menampilkan benda saja: sakelar dan tombolnya tetap bisa dipakai."""
        self.pasang(benda)
        self.probe_bebas = False

    def tekan(self, nama):
        """nama: SELECT, RANGE, RANGE_LAMA, REL, HOLD, atau HZ."""
        if self.terkunci:
            return
        self.bunyi.emit("klik")
        if self.mesin.tekan(nama, self.bacaan):
            self.catatan.emit("")
            self._ukur()
        elif self.mesin.posisi != "OFF":
            self.catatan.emit(self._alasan(nama))

    def _alasan(self, nama):
        """Mengapa tombolnya tidak berpengaruh."""
        if self.mesin.tahan:
            return "Layarnya sedang ditahan (DH). Tekan HOLD lagi untuk melepasnya."
        return {"RANGE": "Fungsi ini hanya memilih batasnya sendiri.",
                "HOLD": "HOLD tidak berlaku saat mengukur frekuensi.",
                "REL": "ΔREL perlu angka yang bisa dijadikan nol.",
                "HZ": "Hz/% hanya berlaku di posisi V, mA, dan Hz %.",
                "SELECT": "Di posisi ini, pakai tombol Hz/%."}.get(nama, "")

    # --- Mengukur --------------------------------------------------------

    def _setara(self):
        a, b = self.kontak["merah"], self.kontak["hitam"]
        if self.fungsi in BALIK and a and b and a != b and not self.menyatu:
            return self.benda.setara(b, a)
        return super()._setara()

    def _hitung(self, geser=0):
        if self.peragaan:
            return self.peragaan
        b = self.benda
        self.mesin.kabel_putus = self.gangguan == "kabel"
        return self.mesin.ukur(self._setara(), getattr(b, "frek", 50.0), getattr(b, "duty", 50.0),
                               geser)

    def _ukur(self):
        if not hasattr(self, "_perbarui_layar"):
            return
        self.bacaan = b = self._hitung()
        if b.kode == "putus":
            self.bunyi.emit("putus")
            self._nyalakan_kilat()
        if b.bunyi:
            self.bunyi.emit("bip")
        self.update()
        self.terukur.emit(b)

    def _goyang(self):
        """Satu bacaan lagi: angka terakhirnya bisa bergeser satu, dan bunyinya diteruskan."""
        if self.bacaan.bunyi:
            self.bunyi.emit("bip")
        if self.goyang and self.bacaan.kode == "pas" and not (self.mesin.tahan or self.peragaan):
            self.bacaan = self._hitung(random.choice((-1, 0, 0, 0, 1)))
            self._perbarui(gc.LAYAR)

    def _nyala(self):
        if not hasattr(self.benda, "nyala"):
            return None
        a, b = self.kontak["merah"], self.kontak["hitam"]
        if a and b and a != b and self.sekring and self.mesin.posisi == "MA":
            return self.benda.nyala((a, b, R_MA))
        return self.benda.nyala()

    def _panjang_probe(self, warna):
        return gc.panjang_probe(warna, self._pose[warna][0])

    def _gambar_probe(self, p, warna):
        gc.probe(p, warna, *self._pose[warna])

    def _gambar_kabel(self, p, warna):
        gc.kabel(p, warna, self._pose[warna])

    def _arahkan(self, _):
        """Tidak ada jarumnya."""

    # --- Menggambar ------------------------------------------------------

    def paintEvent(self, kejadian):
        if self._belakang is None:
            self._belakang = self._lapisan(gc.bodi, meja=True)
        p = QPainter(self)
        p.setClipRegion(kejadian.region())
        p.drawPixmap(0, 0, self._belakang)
        self._siapkan(p)
        gc.layar(p, self.mesin, self.bacaan)
        for nama in gc.TOMBOL:
            gc.tombol(p, nama, nama == self._tertekan)
        gc.kenop(p, self._sudut)
        self._gambar_benda(p)
        if self._kilat:
            self._gambar_kilat(p)
        if self.tunjuk:
            gc.penunjuk(p, self.tunjuk)

    # --- Mouse -----------------------------------------------------------

    @staticmethod
    def _tombol_di(titik):
        return next((n for n, t in gc.TOMBOL.items()
                     if math.hypot(titik.x() - t.x(), titik.y() - t.y()) < gc.R_TOMBOL + 5), None)

    def _posisi_di(self, titik):
        """Posisi sakelar terdekat, atau None jika di luar sakelar dan tulisannya."""
        d = titik - gc.KENOP
        jauh = math.hypot(d.x(), d.y())
        sudut = math.degrees(math.atan2(d.x(), -d.y()))
        if jauh < 16 or jauh > gc.R_KENOP + 30 and not any(
                gc.BAGIAN[n][1].contains(titik) for n in ("V", "OHM", "MA")):
            return None
        if jauh > gc.R_KENOP and not -40 < sudut < 125:
            return None
        return min(POSISI, key=lambda n: abs((sudut - gc.SUDUT[n] + 180) % 360 - 180))

    def bagian_ketik(self):
        nama = {"REL": "ΔREL", "HZ": "Hz / %"}
        return [Bagian(nama.get(n, n), gc.BAGIAN[n][1]) for n in gc.TOMBOL] + [
            Bagian("Sakelar pemilih", gc.BAGIAN["sakelar"][1], True, gc.KENOP + QPointF(0, -40))]

    def bagian_di(self, titik):
        nama = self._tombol_di(titik) or self._probe_di(titik)
        if nama:
            return nama
        if math.hypot(titik.x() - gc.KENOP.x(), titik.y() - gc.KENOP.y()) < gc.R_KENOP + 4:
            return "sakelar"
        return next((n for n in ("layar", "V", "OHM", "MA") if gc.BAGIAN[n][1].contains(titik)), "")

    def _pilih(self, posisi):
        if posisi == self.mesin.posisi:
            return
        gawat = self.benda is not None and self.benda.bertegangan and all(self.kontak.values())
        self.catatan.emit("Di alat asli, lepaskan probe dulu sebelum memutar sakelar." if gawat
                          else "")
        self.putar(posisi)

    def _ditahan(self):
        self._lama = True
        self.tekan("RANGE_LAMA")

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        titik = self._ke_gambar(kejadian)
        if self.mode_kenali:
            nama = self.bagian_di(titik)
            if nama:
                self.bagian.emit(nama)
            return
        if self.probe_bebas and self._tekan_benda(titik):
            return
        nama = self._tombol_di(titik)
        if nama:
            self._tertekan, self._lama = nama, False
            if nama == "RANGE":              # menunggu: ditekan sebentar atau ditahan
                self._tahan.start()
            else:
                self.tekan(nama)
            self.update()
            return
        posisi = self._posisi_di(titik)
        if posisi and not self.terkunci:
            self._memutar = True
            self._pilih(posisi)

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret:
            (self._seret_klip if self._seret[0].startswith("klip_") else self._seret_probe)(titik)
            return
        posisi = self._posisi_di(titik)
        if self._memutar and posisi:
            self._pilih(posisi)
        if self.mode_kenali:
            self.setCursor(Qt.PointingHandCursor if self.bagian_di(titik) else Qt.ArrowCursor)
        elif self.probe_bebas and (self._klip_di(titik) or self._probe_di(titik)):
            self.setCursor(Qt.OpenHandCursor)
        elif self._tombol_di(titik) or posisi and not self.terkunci or self.probe_bebas and (
                self._di_sakelar_rangkaian(titik) or self._saklar_papan_di(titik)):
            self.setCursor(Qt.PointingHandCursor)
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, kejadian):
        if self._tertekan == "RANGE":
            self._tahan.stop()
            if not self._lama:
                self.tekan("RANGE")
        self._tertekan = None
        super().mouseReleaseEvent(kejadian)
        self.update()

    def wheelEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self.terkunci or self._posisi_di(titik) is None:
            return
        i = POSISI.index(self.mesin.posisi) + (1 if kejadian.angleDelta().y() < 0 else -1)
        if 0 <= i < len(POSISI):
            self._pilih(POSISI[i])
