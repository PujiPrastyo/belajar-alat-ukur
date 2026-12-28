"""Meja berisi GPP-4323, satu benda yang diberi daya, dan multimeter kecil."""

import math
from types import SimpleNamespace

from PyQt5.QtCore import (QEasingCurve, QElapsedTimer, QPointF, QRectF, Qt, QTimer,
                          QVariantAnimation, pyqtSignal)
from PyQt5.QtGui import QColor, QImage, QPainter, QPixmap
from PyQt5.QtWidgets import QWidget

import gambar
import gambar_psu as gp
from papan_ketik import Bagian, PapanKetik
from perbesaran import Perbesaran
from psu import BENDA, Psu

JARAK_TEMPEL = 26
_LETAK_METER = (694, 520, 0.74)              # x, y, skala multimeter kecil


class MejaPsu(QWidget):
    dioperasikan = pyqtSignal()
    bagian = pyqtSignal(str)
    catatan = pyqtSignal(str)
    bunyi = pyqtSignal(str)

    def __init__(self, psu=None):
        super().__init__()
        self.setMinimumSize(640, 475)
        self.setMouseTracking(True)
        self.psu = psu or Psu()
        self.o = SimpleNamespace(meja=self, sembunyi=False, ext=None)   # dipakai halaman bersama
        self.terkunci, self.dilarang, self.mode_kenali = False, frozenset(), False
        self.tunjuk, self.meter = None, None
        self.benda = BENDA["r10"]()
        self.kabel = {"merah": "1+", "hitam": "1-"}     # terminal tiap kabel, None jika lepas
        self._pose = {w: gp.TITIK[t] for w, t in self.kabel.items()}
        self._tekan = self._seret = None
        self._besar = False
        self._sudut, self._jarum, self._sinar = 30.0, 0.0, 0.0
        self._animasi = {}
        self._belakang = self._panel = None
        self._skala, self._geser = 1.0, QPointF()
        self.papan_ketik = PapanKetik(self)
        self.lensa = Perbesaran(self, gp.LEBAR, gp.TINGGI)
        self.folder_usb = None               # folder yang berperan sebagai flashdisk
        self.psu.lanjut.tulis_usb = self._tulis_usb
        self.psu.lanjut.saat_bunyi = lambda: self.bunyi.emit("putus")
        self._jam = QElapsedTimer()
        self._jam.start()
        self._detak = QTimer(self, interval=100)
        self._detak.timeout.connect(self._maju)
        self._detak.start()
        self.sambung()

    # --- Waktu -----------------------------------------------------------

    def _maju(self):
        """Sequence, Delay, Monitor, dan Recorder berjalan walaupun tampilannya tidak terlihat."""
        berubah, gambar_lagi = self.psu.detak(self._jam.elapsed() / 1000)
        if berubah:
            self.ubah()
        elif gambar_lagi and self.isVisible():
            self.update()

    def _tulis_usb(self, nama, isi):
        """Menulis berkas ke folder flashdisk. isi None: gambar layarnya."""
        if self.folder_usb is None:
            return False
        try:
            self.folder_usb.mkdir(exist_ok=True)
            if isi is not None:
                (self.folder_usb / nama).write_text(isi, encoding="utf-8-sig", newline="")
                return True
            citra = QImage(960, 548, QImage.Format_RGB32)
            p = QPainter(citra)
            p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            p.scale(960 / gp.LAYAR.width(), 548 / gp.LAYAR.height())
            p.translate(-gp.LAYAR.topLeft())
            gp.isi_layar(p, self.psu)
            p.end()
            return citra.save(str(self.folder_usb / nama))
        except OSError:
            return False

    # --- Meja ------------------------------------------------------------

    def ganti_benda(self, kunci):
        """Memasang benda baru yang masih utuh."""
        self.benda = BENDA[kunci]()
        self.sambung()

    def pasang_kabel(self, merah, hitam):
        for w, t in (("merah", merah), ("hitam", hitam)):
            self.kabel[w] = t
            self._pose[w] = gp.TITIK[t] if t else self._lepas(w)
        self.sambung()

    @staticmethod
    def _lepas(warna):
        """Tempat ujung kabel yang tidak terpasang."""
        return (190, 520) if warna == "merah" else (560, 520)

    def sambung(self):
        """Menghitung ulang, lalu memeriksa apakah bendanya rusak."""
        a, b = self.kabel["merah"], self.kabel["hitam"]
        self.psu.beban = {(a, b): self.benda} if a and b else {}
        if not (a and b):
            self.benda.volt = self.benda.arus = 0.0
        self.psu.hitung()
        if self.benda.periksa():
            self.psu.hitung()
            self.bunyi.emit("putus")
            self._jalankan("sinar", 700, lambda t: setattr(self, "_sinar", 1 - t))
        self._gerakkan_jarum()
        self.segarkan()

    def ubah(self):
        """Setelah panelnya disentuh."""
        self.sambung()
        self.dioperasikan.emit()

    def _gerakkan_jarum(self):
        v = abs(self.benda.volt)
        awal, akhir = self._jarum, v / gambar.batas_meter(v)
        if abs(akhir - awal) > 1e-4:
            self._jalankan("jarum", 380, lambda t: setattr(self, "_jarum",
                                                           awal + (akhir - awal) * t))

    def _jalankan(self, nama, lama, langkah):
        if nama in self._animasi:
            self._animasi[nama].stop()
        anim = QVariantAnimation(self, duration=lama)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda t: (langkah(t), self.update()))
        self._animasi[nama] = anim
        anim.start()

    # Dipakai halaman bersama yang dibuat untuk osiloskop.
    meja = property(lambda self: self)
    sumber = property(lambda self: self)
    tempat = property(lambda self: [None, None])

    def ganti_sumber(self, _):
        self.sambung()

    def pasang(self, *_, **__):
        pass

    # --- Menggambar ------------------------------------------------------

    def segarkan(self):
        self._panel = None
        self.update()

    def ganti_tema(self):
        """Warna mejanya berganti; alatnya tetap."""
        self.lensa.lupa()
        self._belakang = self._panel = None
        self.update()

    def resizeEvent(self, _):
        self.lensa.lupa()
        self.lensa.terapkan()

    def lapisan_baru(self):
        """Ukuran atau letaknya berubah: semua lapisan digambar lagi."""
        self._belakang = self._panel = None
        self.update()

    def _siapkan(self, p):
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                         | QPainter.SmoothPixmapTransform)
        p.translate(self._geser)
        p.scale(self._skala, self._skala)

    def _lapisan(self, isi, meja=False):
        dpr = self.devicePixelRatioF()
        peta = QPixmap(round(self.width() * dpr), round(self.height() * dpr))
        peta.setDevicePixelRatio(dpr)
        peta.fill(Qt.transparent)
        p = QPainter(peta)
        if meja:
            gambar.meja(p, QRectF(self.rect()))
        self._siapkan(p)
        isi(p)
        p.end()
        return peta

    def _isi_panel(self, p):
        for nama in gp.TOMBOL:
            menyala = self.psu.nyala and (
                nama[:3] == "OUT" and self.psu.kanal[int(nama[3])].keluar
                or nama == "ALL" and any(k.keluar for k in self.psu.kanal.values())
                or nama == "POWER")
            gp.tombol(p, nama, self._tekan == nama, menyala)
        gp.kenop(p, self._sudut)

    def paintEvent(self, _):
        if self._belakang is None:
            self._belakang = self._lapisan(gp.bodi, meja=True)
        if self._panel is None:
            self._panel = self._lapisan(self._isi_panel)
        p = QPainter(self)
        p.drawPixmap(0, 0, self._belakang)
        p.drawPixmap(0, 0, self._panel)
        self._siapkan(p)
        if not self._besar:
            gp.isi_layar(p, self.psu)
        self._gambar_bawah(p)
        if self.tunjuk:
            gp.penunjuk(p, self.tunjuk)
        if self._besar:
            self._gambar_besar(p)

    def _gambar_meter(self, p):
        x, y, s = _LETAK_METER
        p.save()
        p.translate(x, y)
        p.scale(s, s)
        p.translate(-gambar.METER.topLeft())
        gambar.multimeter(p, "DCV", self.benda.volt, self._jarum, "Multimeter di benda", False)
        p.restore()

    def _gambar_bawah(self, p):
        self._gambar_meter(p)
        gp.benda(p, self.benda, self._sinar)
        if self._seret and self._seret[0] == "kabel":
            for nama, (x, y) in gp.TITIK.items():
                pas = self.kabel[self._seret[1]] == nama
                pena = p.pen()
                pena.setColor(QColor("#0b5cad" if pas else "#4f8fce"))
                pena.setWidthF(4 if pas else 2)
                p.setPen(pena)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(x, y), 21, 21)
        for w in ("hitam", "merah"):
            gp.kabel(p, w, self._pose[w])

    def _gambar_besar(self, p):
        self.lensa.siapkan_dasar(p)
        p.fillRect(QRectF(0, 0, gp.LEBAR, gp.TINGGI), QColor(10, 16, 20, 150))
        lebar = 860
        kali = lebar / gp.LAYAR.width()
        p.translate((gp.LEBAR - lebar) / 2, (gp.TINGGI - gp.LAYAR.height() * kali) / 2)
        p.fillRect(QRectF(-8, -8, lebar + 16, gp.LAYAR.height() * kali + 16), QColor("#1d2226"))
        p.scale(kali, kali)
        p.translate(-gp.LAYAR.topLeft())
        gp.isi_layar(p, self.psu)

    # --- Mouse -----------------------------------------------------------

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - self._geser) / self._skala

    def tombol_di(self, titik):
        for nama, (x, y, lebar, tinggi, _) in gp.TOMBOL.items():
            if abs(titik.x() - x) <= lebar / 2 + 3 and abs(titik.y() - y) <= tinggi / 2 + 3:
                return nama
        return None

    def _di_kenop(self, titik):
        x, y, r = gp.KENOP
        return math.hypot(titik.x() - x, titik.y() - y) < r + 6

    def _kabel_di(self, titik):
        return next((w for w in ("merah", "hitam")
                     if math.dist(self._pose[w], (titik.x(), titik.y())) < 15), None)

    def bagian_ketik(self):
        """Bagian yang bisa dipilih dengan papan ketik, lihat papan_ketik.py."""
        nama = {"KIRI": "◀", "KANAN": "▶"}
        hasil = [Bagian(nama.get(n, n), gp.letak_bagian(n)) for n in gp.TOMBOL]
        hasil += [Bagian("Kenop putar", gp.letak_bagian("kenop"), True), Bagian("Layar", gp.LAYAR)]
        for warna, isi in (("merah", "Kabel merah"), ("hitam", "Kabel hitam")):
            x, y = self._pose[warna]
            hasil.append(Bagian(isi, QRectF(x - 17, y - 17, 34, 34), True,
                                putar=lambda arah, w=warna: self._geser_kabel(w, arah)))
        return hasil

    def _geser_kabel(self, warna, arah):
        """Memindahkan satu kabel ke terminal berikutnya yang masih kosong."""
        lain = self.kabel["hitam" if warna == "merah" else "merah"]
        semua = [n for n in gp.TITIK if n != lain]
        kini = self.kabel[warna]
        tujuan = semua[(semua.index(kini) + arah) % len(semua) if kini else 0]
        self.pasang_kabel(**{**self.kabel, warna: tujuan})
        self.bunyi.emit("tempel")

    def bagian_di(self, titik):
        """Kunci di BAGIAN untuk latihan mengenal panel."""
        if self._di_kenop(titik):
            return "kenop"
        for nama, xy in gp.TITIK.items():
            if math.dist(xy, (titik.x(), titik.y())) < 19:
                return nama
        nama = self.tombol_di(titik)
        if nama is None:
            return "layar" if gp.LAYAR.contains(titik) else ""
        if nama in ("KIRI", "KANAN"):
            return "panah"
        if nama[0] == "F" and nama[1:].isdigit():
            return "fungsi"
        return "angka" if nama[0].isdigit() or nama in (".", "Enter") else nama

    def tekan(self, nama):
        if self.psu.lanjut.bunyi:
            self.bunyi.emit("klik")
        self.psu.tekan(nama)
        self.ubah()

    def putar(self, arah):
        self._sudut = (self._sudut + 15 * arah) % 360
        self.psu.putar(arah)
        self.ubah()

    def _sudut_ke(self, titik):
        x, y, _ = gp.KENOP
        return math.degrees(math.atan2(titik.x() - x, y - titik.y()))

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        titik = self._ke_gambar(kejadian)
        if self.mode_kenali:
            nama = self.bagian_di(titik)
            if nama:
                self.bagian.emit(nama)
            return
        if gp.LAYAR.contains(titik):
            self._besar = True
            self.update()
            return
        if self.terkunci:
            return
        warna = self._kabel_di(titik)
        if warna:
            self._seret = ("kabel", warna)
            self.setCursor(Qt.ClosedHandCursor)
        elif self._di_kenop(titik):
            self._seret = ("kenop", self._sudut_ke(titik), 0.0)
        else:
            nama = self.tombol_di(titik)
            if nama:
                self._tekan = nama
                self.tekan(nama)

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret and self._seret[0] == "kabel":
            self._seret_kabel(titik)
            return
        if self._seret:
            baru = self._sudut_ke(titik)
            sisa = self._seret[2] + (baru - self._seret[1] + 180) % 360 - 180
            while abs(sisa) >= 15:
                arah = 1 if sisa > 0 else -1
                sisa -= 15 * arah
                self.putar(arah)
            self._seret = ("kenop", baru, sisa)
            return
        if self._besar:
            return
        if self.mode_kenali:
            bisa = bool(self.bagian_di(titik))
        else:
            bisa = not self.terkunci and (self.tombol_di(titik) or self._di_kenop(titik)
                                          or self._kabel_di(titik))
        self.setCursor(Qt.CrossCursor if gp.LAYAR.contains(titik) and not self.mode_kenali
                       else Qt.PointingHandCursor if bisa else Qt.ArrowCursor)

    def _seret_kabel(self, titik):
        warna = self._seret[1]
        xy = (titik.x(), titik.y())
        dekat = min(gp.TITIK, key=lambda n: math.dist(gp.TITIK[n], xy))
        tempat = dekat if math.dist(gp.TITIK[dekat], xy) < JARAK_TEMPEL else None
        lain = self.kabel["hitam" if warna == "merah" else "merah"]
        if tempat == lain:                   # satu terminal satu kabel
            tempat = None
        self._pose[warna] = gp.TITIK[tempat] if tempat else xy
        if tempat != self.kabel[warna]:
            self.kabel[warna] = tempat
            if tempat:
                self.bunyi.emit("tempel")
            self.ubah()
        self.update()

    def mouseReleaseEvent(self, _):
        if self._seret and self._seret[0] == "kabel" and self.kabel[self._seret[1]] is None:
            self._pose[self._seret[1]] = self._lepas(self._seret[1])
        self._seret = self._tekan = None
        self._besar = False
        self.unsetCursor()
        self.segarkan()

    def wheelEvent(self, kejadian):
        if not (self.terkunci or self.mode_kenali) and self._di_kenop(self._ke_gambar(kejadian)):
            self.putar(1 if kejadian.angleDelta().y() > 0 else -1)
