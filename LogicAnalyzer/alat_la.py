"""Meja logic analyzer: PulseView di atas, alat, kabel, dan papan ujinya di bawah."""

import math
from types import SimpleNamespace

from PyQt5.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QFrame, QVBoxLayout, QWidget

import gambar
import gambar_la as gla
from jalur import PAPAN, Papan, tetap
from logika import V_MINUS, V_PALING, Sesi, jalur_terpasang
from pulseview import KOLOM, PENGGARIS, PulseView

PESAN_TEGANGAN = ("Pin {} bertegangan {} V, padahal masukannya −0,5 sampai 5,25 V. Pada alat asli "
                  "kanalnya bisa rusak. Kabelnya dilepas lagi.")


class Bangku(QWidget):
    """Alat, kabel penjepit, dan papan ujinya. Kabelnya bisa diseret."""

    def __init__(self, meja):
        super().__init__(meja)
        self.meja = meja
        self.setMouseTracking(True)
        self._seret = None
        self.pose = dict(gla.PARKIR)
        self._animasi = {}

    @property
    def skala(self):
        return min(self.width() / gla.LEBAR, self.height() / gla.TINGGI) or 1.0

    @property
    def geser(self):
        return QPointF((self.width() - gla.LEBAR * self.skala) / 2, 0)

    def letak(self, k, pin):
        """Tempat penjepit k di pin ini. Beberapa kabel di satu pin berjajar."""
        x, y = gla.letak_pin(self.meja.papan)[pin]
        serumah = [j for j in gla.KABEL if self.meja.kabel.get(j) == pin and j != k]
        return x + (len([j for j in serumah if gla.KABEL.index(j) < gla.KABEL.index(k)])) * 17, y + 8

    def rapikan(self, animasi=True):
        for k in gla.KABEL:
            if k == self._seret:
                continue
            pin = self.meja.kabel.get(k)
            tujuan = self.letak(k, pin) if pin else gla.PARKIR[k]
            if self.pose[k] == tujuan:
                continue
            if animasi and self.isVisible():
                self._gerakkan(k, tujuan)
            else:
                self.pose[k] = tujuan
        self.update()

    def _gerakkan(self, k, tujuan):
        if k in self._animasi:
            self._animasi[k].stop()
        awal = self.pose[k]
        anim = QVariantAnimation(self, duration=260)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)

        def langkah(t):
            self.pose[k] = tujuan if t >= 1 else tuple(a + (b - a) * t for a, b in zip(awal, tujuan))
            self.update()
        anim.valueChanged.connect(langkah)
        self._animasi[k] = anim
        anim.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                         | QPainter.SmoothPixmapTransform)
        p.translate(self.geser)
        p.scale(self.skala, self.skala)
        self.gambar(p)

    def gambar(self, p):
        m = self.meja
        gla.alat(p, True, m.sesi.menunggu)
        gla.papan(p, m.papan)
        if self._seret is not None:
            for nama, xy in gla.letak_pin(m.papan).items():
                gla.titik_tempel(p, xy, m.kabel.get(self._seret) == nama)
        urut = sorted(gla.KABEL, key=lambda k: k == self._seret)
        for k in urut:
            gla.kabel(p, k, self.pose[k])
        for k in urut:
            gla.penjepit(p, k, self.pose[k], k == self._seret)

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - self.geser) / self.skala

    def penjepit_di(self, titik):
        dekat = min(gla.KABEL, key=lambda k: math.dist(self.pose[k], (titik.x(), titik.y())))
        return dekat if math.dist(self.pose[dekat], (titik.x(), titik.y())) < 16 else None

    def bagian_di(self, titik):
        k = self.penjepit_di(titik)
        if k is not None:
            return "GND" if k == "GND" else "kanal"
        return "alat" if gla.ALAT.contains(titik) else ""

    def mousePressEvent(self, kejadian):
        self.meja.pv.tutup()
        if kejadian.button() == Qt.LeftButton:
            self._seret = self.penjepit_di(self._ke_gambar(kejadian))
            if self._seret is not None:
                if self._seret in self._animasi:
                    self._animasi[self._seret].stop()
                self.setCursor(Qt.ClosedHandCursor)
                self.update()

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret is None:
            ada = self.penjepit_di(titik) is not None
            self.setCursor(Qt.PointingHandCursor if ada else Qt.ArrowCursor)
            return
        xy = (min(gla.LEBAR - 8, max(8, titik.x())), min(gla.TINGGI - 8, max(14, titik.y())))
        pin = gla.letak_pin(self.meja.papan)
        dekat = min(pin, key=lambda n: math.dist(pin[n], xy))
        tempat = dekat if math.dist(pin[dekat], xy) < gla.JARAK_TEMPEL else None
        k = self._seret
        self.pose[k] = self.letak(k, tempat) if tempat else xy
        if tempat != self.meja.kabel.get(k):
            if not self.meja.colok(k, tempat):
                self._seret = None
                self.unsetCursor()
        self.update()

    def mouseReleaseEvent(self, _):
        self._seret = None
        self.unsetCursor()
        self.rapikan()


class Tirai(QWidget):
    """Menutupi meja di latihan mengenal bagian: klik hanya memilih bagiannya."""

    def __init__(self, meja):
        super().__init__(meja)
        self.meja = meja
        self.setCursor(Qt.PointingHandCursor)
        self.hide()

    def mousePressEvent(self, kejadian):
        nama = self.meja.bagian_di(kejadian.pos())
        if nama and self.meja.mode_kenali:
            self.meja.bagian.emit(nama)

    def paintEvent(self, _):
        if self.meja.tunjuk:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor("#ffb300"), 4))
            p.drawRoundedRect(self.meja.letak_bagian(self.meja.tunjuk).adjusted(-3, -3, 3, 3), 7, 7)


class MejaLogika(QWidget):
    dioperasikan = pyqtSignal()
    bagian = pyqtSignal(str)
    catatan = pyqtSignal(str)
    bunyi = pyqtSignal(str)

    def __init__(self, acak=None):
        super().__init__()
        self.setMinimumSize(640, 475)
        self.sesi = Sesi(acak)
        self.o = SimpleNamespace(meja=self, sembunyi=False, ext=None)   # dipakai halaman bersama
        self.dilarang, self.meter = frozenset(), None
        self._terkunci = self._kenali = False
        self._tunjuk = None
        self.papan, self.kabel, self.pesan = PAPAN["uart"], {}, ""
        self.kabel_rekam = {}                    # kabel yang terpasang saat rekaman terakhir
        self.monitor = QFrame(self, objectName="monitor")
        self.monitor.setStyleSheet("#monitor { background: #1d2226; border-radius: 10px; }")
        isi = QVBoxLayout(self.monitor)
        isi.setContentsMargins(8, 8, 8, 8)
        self.pv = PulseView(self.sesi)
        isi.addWidget(self.pv)
        self.bangku = Bangku(self)
        self.tirai = Tirai(self)
        self.pv.berubah.connect(self._dioperasikan)
        self.pv.minta_rekam.connect(self.rekam)

    # --- Keadaan ---------------------------------------------------------

    def awal(self, papan="uart", kabel=None, tersambung=True, **setelan):
        """Menyiapkan meja. papan: kunci di PAPAN, atau sebuah Papan. kabel: {0..7 atau "GND": nama
        pin}. setelan: laju, banyak, pemicu, ..."""
        self.pv.tutup()
        self.sesi.awal(tersambung)
        for nama, x in setelan.items():
            setattr(self.sesi, nama, x)
        self.papan = papan if isinstance(papan, Papan) else PAPAN[papan]
        self.kabel, self.pesan = dict(kabel or {}), ""
        self.kabel_rekam = {}
        self.bangku.rapikan(False)
        self.pv.jejak.gulung = 0
        self.pv.jejak.muat()
        self.segarkan()

    def buka_berkas(self, isi, nama):
        """Menampilkan rekaman dari berkas .sr. Papannya kosong karena tidak ada yang diukur."""
        self.pv.tutup()
        self.sesi.buka_berkas(isi, nama)
        self.papan = Papan("berkas", "Rekaman dari berkas", ".sr", "", {"GND": tetap(0, 0.0)})
        self.kabel, self.kabel_rekam, self.pesan = {}, {}, ""
        self.bangku.rapikan()
        self.pv.jejak.muat()
        self.segarkan()

    def ganti_papan(self, kunci):
        """Papan lain. Semua kabelnya kembali ke tempatnya."""
        self.papan, self.kabel, self.pesan = PAPAN[kunci], {}, ""
        self.sesi.rekaman, self.sesi.menunggu, self.sesi.berkas = None, False, ""
        self.sesi.baca()
        self.bangku.rapikan()
        self.segarkan()

    def jalur(self):
        return jalur_terpasang(self.papan, self.kabel)

    def rekam_diam(self):
        """Merekam tanpa bunyi dan tanpa memberi tahu halamannya."""
        if self.sesi.rekam(self.jalur()):
            self.kabel_rekam = dict(self.kabel)
            self.pv.jejak.muat()
        self.segarkan()

    def rekam(self):
        self.bunyi.emit("klik")
        self.rekam_diam()
        self.dioperasikan.emit()

    def bahaya(self, pin):
        """Peringatan jika tegangan pin ini di luar batas masukannya, atau ""."""
        j = self.papan.pin[pin]
        v = j.volt if j.volt > V_PALING else j.rendah
        if V_MINUS <= v <= V_PALING:
            return ""
        return PESAN_TEGANGAN.format(pin, f"{v:.3g}".replace(".", ",").replace("-", "−"))

    def colok(self, k, pin):
        """Memindahkan satu kabel. False jika pinnya bertegangan terlalu tinggi dan ditolak."""
        self.pesan = ""
        if pin and k != "GND" and self.bahaya(pin):
            self.pesan = self.bahaya(pin)
            self.kabel[k] = None
            self.bunyi.emit("putus")
            self.bangku.rapikan()
            self.dioperasikan.emit()
            return False
        self.kabel[k] = pin
        if pin:
            self.bunyi.emit("tempel")
        if self.sesi.menunggu:
            self.rekam_diam()                    # mungkin pemicunya sekarang terpenuhi
        self.bangku.update()
        self.dioperasikan.emit()
        return True

    def pasang_kabel(self, **isi):
        """pasang_kabel(D0="TX", GND="GND")"""
        for nama, pin in isi.items():
            self.colok("GND" if nama == "GND" else int(nama[1:]), pin)
        self.bangku.rapikan(False)

    def _dioperasikan(self):
        self.dioperasikan.emit()

    @property
    def kanal_ke(self):
        """{nama pin: kanal} dari kabel yang terpasang."""
        return {pin: k for k, pin in self.kabel.items() if pin and k != "GND"}

    # Dipakai halaman bersama yang dibuat untuk osiloskop.
    meja = property(lambda self: self)
    sumber = property(lambda self: self)
    tempat = property(lambda self: [None, None])

    def ganti_sumber(self, _):
        pass

    def pasang(self, *_, **__):
        pass

    @property
    def terkunci(self):
        return self._terkunci

    @terkunci.setter
    def terkunci(self, ya):
        self._terkunci = ya
        self._atur_tirai()

    @property
    def mode_kenali(self):
        return self._kenali

    @mode_kenali.setter
    def mode_kenali(self, ya):
        self._kenali = ya
        self._atur_tirai()

    @property
    def tunjuk(self):
        return self._tunjuk

    @tunjuk.setter
    def tunjuk(self, nama):
        self._tunjuk = nama
        self._atur_tirai()
        self.tirai.update()

    def _atur_tirai(self):
        """Di luar latihan mengenal dan ujian, tirainya hanya menunjuk dan bisa ditembus mouse."""
        menutup = self._kenali or self._terkunci
        if menutup:
            self.pv.tutup()
        self.tirai.setVisible(menutup or bool(self._tunjuk))
        self.tirai.setAttribute(Qt.WA_TransparentForMouseEvents, not menutup)
        self.tirai.setCursor(Qt.PointingHandCursor if self._kenali else Qt.ArrowCursor)
        self.tirai.raise_()

    # --- Bagian-bagiannya ------------------------------------------------

    def _kotak_widget(self, w):
        return QRectF(w.rect()).translated(QPointF(w.mapTo(self, w.rect().topLeft())))

    def letak_bagian(self, nama):
        t, j = self.pv.tombol, self.pv.jejak
        widget = {"rekam": self.pv.tombol_rekam, "pilih_alat": self.pv.alat, "banyak": self.pv.banyak,
                  "laju": self.pv.laju, "muat": t["muat"], "kursor": t["kursor"], "probe": t["probe"],
                  "pembaca": t["pembaca"], "kunci": t["kunci"]}.get(nama)
        if widget:
            return self._kotak_widget(widget)
        if nama in ("perbesar",):
            return self._kotak_widget(t["tambah"]).united(self._kotak_widget(t["kurang"]))
        dasar = self._kotak_widget(j)
        if nama == "penggaris":
            return QRectF(dasar.left() + KOLOM, dasar.top(), dasar.width() - KOLOM, PENGGARIS)
        if nama == "label":
            return QRectF(dasar.left(), dasar.top() + PENGGARIS, KOLOM, dasar.height() - PENGGARIS)
        if nama == "jejak":
            return dasar.adjusted(KOLOM, PENGGARIS, 0, 0)
        b = self.bangku
        if nama == "alat":
            kotak = gla.ALAT
        else:
            titik = ([b.pose["GND"]] if nama == "GND" else
                     [b.pose[k] for k in range(8) if not self.kabel.get(k)])
            xs, ys = zip(*titik)
            kotak = QRectF(min(xs) - 13, min(ys) - 14, max(xs) - min(xs) + 26, max(ys) - min(ys) + 30)
        s = b.skala
        return QRectF(kotak.x() * s, kotak.y() * s, kotak.width() * s, kotak.height() * s).translated(
            b.geser + QPointF(b.pos()))

    BAGIAN = ("rekam", "pilih_alat", "banyak", "laju", "perbesar", "muat", "kursor", "probe", "pembaca",
              "kunci", "penggaris", "label", "jejak")

    def bagian_di(self, titik):
        if self.bangku.geometry().contains(titik):
            t = (QPointF(titik - self.bangku.pos()) - self.bangku.geser) / self.bangku.skala
            return self.bangku.bagian_di(t)
        return next((n for n in self.BAGIAN if self.letak_bagian(n).contains(QPointF(titik))), "")

    # --- Menggambar ------------------------------------------------------

    def segarkan(self):
        self.pv.segarkan()
        self.bangku.update()

    def ganti_tema(self):
        self.update()

    def resizeEvent(self, _):
        tinggi = min(round(self.width() * gla.TINGGI / gla.LEBAR), round(self.height() * 0.33))
        self.bangku.setGeometry(0, self.height() - tinggi - 4, self.width(), tinggi)
        self.monitor.setGeometry(12, 10, self.width() - 26, self.height() - tinggi - 18)
        self.tirai.setGeometry(self.rect())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        gambar.meja(p, QRectF(self.rect()))
