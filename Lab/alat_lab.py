"""Meja lab: osiloskop dan papan rakit, SFG-2110, dan GPP-4323 yang memakai rangkaian yang sama."""

import math

from PyQt5.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QLabel, QMenu, QStackedWidget, QWidget

import gambar
import gambar_lab as gl
import gambar_papan
import gambar_psu as gp
import gambar_sfg as gs
from alat import JARAK_TEMPEL, Osiloskop
from alat_psu import MejaPsu
from alat_sfg import MejaSfg
from cd_lab import MODE, MeterCd
import peralihan
from kurva import Kurva
from psu import Psu
from sfg import Sfg
from yx360 import BATAS, Meter

_GAYA_KABAR = ("background: #5a3a00; color: white; border-radius: 9px; padding: 9px 14px; "
               "font-family: 'Segoe UI'; font-size: 14px;")
LAIN = ("lcr", "logika")                     # tampilan yang baru dimuat saat dibuka
JEDA_HITUNG = 120                            # milidetik setelah setelan terakhir berubah


class PapanLab(Osiloskop):
    """Osiloskop, papan rakit, dan kabel multimeter."""
    buka = pyqtSignal(str)                   # "sfg" atau "psu": bagian itu diklik di papan
    meter_pindah = pyqtSignal()

    def __init__(self, kartu, meter):
        self.meter_lab, self._pose_meter = meter, dict(gl.SIMPAN_METER)
        super().__init__(kartu)

    def pasang_meter(self, merah, hitam):
        for w, t in (("merah", merah), ("hitam", hitam)):
            self.meter_lab.titik[w] = t
            self._pose_meter[w] = gl.pose_meter(w, t)
        self.update()
        self.meter_pindah.emit()

    def _semua_pose(self):
        return {**super()._semua_pose(), **self._pose_meter}

    def _gambar_probe(self, p):
        super()._gambar_probe(p)
        for w in ("hitam", "merah"):
            p.setOpacity(self._pudar.get(w, 1.0))
            gl.ujung_meter(p, w, self._pose_meter[w])
        p.setOpacity(1.0)
        if self._seret and self._seret[0] == "meter":
            gl.sasaran_meter(p, self.meter_lab.titik[self._seret[1]])

    def _ujung_di(self, titik):
        return next((w for w in ("merah", "hitam")
                     if gl.di_ujung(self._pose_meter[w], titik.x(), titik.y())), None)

    def _alat_di(self, titik):
        """Bagian papan yang membuka alat lain."""
        if not self._ada_papan or gambar_papan.lubang_di(titik.x(), titik.y()):
            return None
        return ("sfg" if gl.KOTAK_GEN.contains(titik) else
                "psu" if gl.KOTAK_CATU.contains(titik) or gl.KOTAK_N.contains(titik) else
                "rel_s" if gl.KOTAK_S.contains(titik) else None)

    def mousePressEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if (kejadian.button() == Qt.LeftButton and not self.terkunci
                and self._probe_di(titik) is None):
            warna = self._ujung_di(titik)
            if warna:
                x, y, _ = self._pose_meter[warna]
                self._seret = ("meter", warna, titik - QPointF(x, y))
                self.setCursor(Qt.ClosedHandCursor)
                return
            if self._alat_di(titik):
                self.buka.emit(self._alat_di(titik))
                return
        super().mousePressEvent(kejadian)

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret and self._seret[0] == "meter":
            self._seret_meter(titik)
            return
        super().mouseMoveEvent(kejadian)
        if not self._seret and not self.terkunci and self._probe_di(titik) is None:
            if self._ujung_di(titik):
                self.setCursor(Qt.OpenHandCursor)
            elif self._alat_di(titik):
                self.setCursor(Qt.PointingHandCursor)

    def _seret_meter(self, titik):
        _, warna, geser = self._seret
        x = min(max(titik.x() - geser.x(), 20), 900)
        y = min(max(titik.y() - geser.y(), 440), 685)
        dekat = min(gl.TEMPAT, key=lambda n: math.dist(gambar_papan.letak(n), (x, y)))
        tempat = dekat if math.dist(gambar_papan.letak(dekat), (x, y)) < JARAK_TEMPEL else None
        self._pose_meter[warna] = (gl.pose_meter(warna, tempat) if tempat else
                                   (x, y, gl.pose_meter(warna, "GEN")[2]))
        if tempat != self.meter_lab.titik[warna]:
            self.meter_lab.titik[warna] = tempat
            if tempat:
                self.bunyi.emit("tempel")
            self.meter_pindah.emit()
        self.update()

    def mouseReleaseEvent(self, kejadian):
        if self._seret and self._seret[0] == "meter":
            warna, self._seret = self._seret[1], None
            self._pose_meter[warna] = gl.pose_meter(warna, self.meter_lab.titik[warna])
            self.unsetCursor()
            self.update()
            return
        super().mouseReleaseEvent(kejadian)


class SfgLab(MejaSfg):
    """SFG-2110 dan osiloskop yang sama. Kabelnya tetap: OUTPUT ke papan, papan ke osiloskop."""
    ada_beban = False

    def __init__(self, kartu, sfg, papan):
        super().__init__(kartu, sfg)
        self.papan_lab, self.o, self._jam = papan, papan.o, papan._jam

    def _hubungkan(self):
        """Kanal osiloskop disambungkan oleh PapanLab."""

    def _probe_di(self, titik):
        return None

    def _isi_meja(self, p):
        super()._isi_meja(p)
        gs.kotak_uji(p, "Papan rakit", "")
        gl.papan_mini(p, QRectF(748, 508, 90, 46))
        gs.kabel_kotak(p)

    def _gambar_kabel(self, p):
        x, y = gs.KELUAR_KOTAK
        for i, tempat in enumerate(self.papan_lab.tempat):
            self._pose[i] = (*gs.SIMPAN[i], 0) if tempat is None else (x + (-10, 10)[i], y, 0)
        super()._gambar_kabel(p)


class PsuLab(MejaPsu):
    """GPP-4323 yang semua kanalnya tersambung ke papan rakit."""
    kanal_s = 3

    def sambung(self):
        """Rangkaiannya dihitung oleh MejaLab."""
        self._gerakkan_jarum()
        self.segarkan()

    def _kabel_di(self, titik):
        return None

    def _gambar_bawah(self, p):
        """Kotak papan rakit dan kabel tetapnya. Multimeternya ada di panel kanan."""
        gl.kotak_papan(p, self.kanal_s)
        kaki = {n: (x, 562) for n, x, _ in gl.KAKI_PAPAN}
        s, hitam = f"{self.kanal_s}", "#22262c"
        for terminal, ke, warna in (
                (f"{s}-", "−", hitam), ("2+", "−", hitam), ("1-", "−", hitam),
                ("1+", "+", "#d3262e"), ("2-", "N", "#7a4fc4"), (f"{s}+", "S", "#d98424")):
            gl.kabel_catu(p, gp.TITIK[terminal], kaki[ke], warna)


def _titip(nama):
    """Atribut yang diteruskan ke tampilan papan."""
    return property(lambda s: getattr(s.scope, nama), lambda s, x: setattr(s.scope, nama, x))


class MejaLab(QStackedWidget):
    """Lima tampilan dari satu meja. Halaman bersama memakainya seperti osiloskop biasa."""
    dioperasikan = pyqtSignal()              # alat disentuh dan rangkaiannya sudah dihitung
    bagian = pyqtSignal(str)
    catatan = pyqtSignal(str)
    bunyi = pyqtSignal(str)
    papan = pyqtSignal(float, float)
    putar_papan = pyqtSignal(float, float, int)
    letak_berubah = pyqtSignal(list)
    berpindah = pyqtSignal(str)              # tampilan yang sedang terlihat
    meter_berubah = pyqtSignal()
    meter_diganti = pyqtSignal(bool)         # True: CD800a

    tempat, pilih, terpilih = _titip("tempat"), _titip("pilih"), _titip("terpilih")
    dilarang, mode_kenali = _titip("dilarang"), _titip("mode_kenali")
    arus_terlihat = _titip("arus_terlihat")
    tunjuk, meter = _titip("tunjuk"), _titip("meter")

    def __init__(self, kartu):
        super().__init__()
        self.sfg, self.psu, self.meter_lab = Sfg(), Psu(), Meter()
        self.kurva = Kurva()                 # titik ukur, dipakai halaman kurva dan proyek
        self.scope = PapanLab(kartu, self.meter_lab)
        self.meja_sfg = SfgLab(kartu, self.sfg, self.scope)
        self.meja_psu = PsuLab(self.psu)
        self.tampilan = {"papan": self.scope, "sfg": self.meja_sfg, "psu": self.meja_psu}
        self.o, self.r, self.gagal = self.scope.o, None, False
        self._keadaan = None
        self.didengar = set()                # kanal yang sudah didengarkan
        self._jeda = QTimer(self, singleShot=True, interval=JEDA_HITUNG)
        self._jeda.timeout.connect(self.hitung)
        for w in self.tampilan.values():
            self.addWidget(w)
            w.bunyi.connect(self.bunyi)
            w.catatan.connect(self.catatan)
        self.scope.papan.connect(self.papan)
        self.scope.putar_papan.connect(self.putar_papan)
        self.scope.letak_berubah.connect(self.letak_berubah)
        self.scope.buka.connect(self._dari_papan)
        self.scope.meter_pindah.connect(self._meter_ubah)
        self.scope.dioperasikan.connect(self.dioperasikan)
        self.kabar = QLabel(self, wordWrap=True, alignment=Qt.AlignCenter)
        self.kabar.setStyleSheet(_GAYA_KABAR)
        self.kabar.hide()
        self._jeda_kabar = QTimer(self, singleShot=True, interval=7000)
        self._jeda_kabar.timeout.connect(self.kabar.hide)
        self.layar_meter = LayarMeter(self)  # satu multimeter untuk semua halaman
        self.meja_sfg.dioperasikan.connect(self._jeda.start)
        self.meja_psu.dioperasikan.connect(self._jeda.start)

    @property
    def terkunci(self):
        return self.scope.terkunci

    @terkunci.setter
    def terkunci(self, x):
        for w in self.tampilan.values():
            w.terkunci = x

    @property
    def lensa(self):
        return self.scope.lensa

    # --- Tampilan --------------------------------------------------------

    @property
    def terlihat(self):
        return next(k for k, w in self.tampilan.items() if w is self.currentWidget())

    def _dari_papan(self, nama):
        if nama == "rel_s":
            self.ganti_rel_s()
        else:
            self.lihat(nama)

    def ganti_rel_s(self, kanal=None):
        """Rel S diisi CH3 atau CH4 catu daya. Tanpa kanal: bergantian."""
        if self.r is None:
            return
        self.r.kanal_s = self.meja_psu.kanal_s = kanal or 7 - self.r.kanal_s
        self.r.papan.kanal_s = self.r.kanal_s
        self._keadaan = None
        self.bunyi.emit("tempel")
        self.hitung()

    def _buat_tampilan(self, nama):
        """DE-5000 dan logic analyzer baru dimuat saat pertama kali dibuka."""
        from alat_lain import LcrLab, LogikaLab
        self.tampilan[nama] = w = LcrLab() if nama == "lcr" else LogikaLab()
        w.terkunci = self.terkunci
        w.bunyi.connect(self.bunyi)
        w.catatan.connect(self._kabari)
        w.dioperasikan.connect(self.dioperasikan)
        self.addWidget(w)

    def _kabari(self, pesan):
        """Pesan dari DE-5000 atau logic analyzer, di atas tampilannya selama beberapa detik."""
        self.kabar.setText(pesan)
        self.kabar.setFixedWidth(min(560, self.width() - 40))
        self.kabar.adjustSize()
        self.kabar.move((self.width() - self.kabar.width()) // 2, 14)
        self.kabar.show()
        self.kabar.raise_()
        self._jeda_kabar.start()

    def _muat_lain(self):
        """Komponen dan titik kedua alat itu mengikuti rangkaian sekarang."""
        w = self.tampilan.get(self.terlihat if self.terlihat in LAIN else "")
        if w is not None and self.r is not None:
            w.muat(self.r)

    def lihat(self, nama):
        if nama not in self.tampilan:
            self._buat_tampilan(nama)
        if nama in LAIN:
            self.tuntaskan()
            if self.r is not None:
                self.tampilan[nama].muat(self.r)
        if nama != self.terlihat:
            self.tampilan[nama].segarkan()   # lampu dan kenop osiloskop bisa berubah di tampilan lain
            self.kabar.hide()
            peralihan.pudarkan(self, lambda: self.setCurrentWidget(self.tampilan[nama]))
            self.berpindah.emit(nama)

    # --- Multimeter ------------------------------------------------------

    def _meter_ubah(self):
        """Kabel atau batasnya berganti: alat ini ikut membebani rangkaian."""
        if self.r is not None and self.meter_lab.bagian() != self.r.tambahan:
            self._jeda.start()
        self.meter_berubah.emit()

    def pilih_batas(self, batas=None, mode="DCV"):
        """batas None: otomatis pada mode ini."""
        if batas is None:
            self.meter_lab.mode = mode
        else:
            self.meter_lab.batas = batas
        self.bunyi.emit("klik")
        self._meter_ubah()

    def ganti_meter(self, digital):
        """Menukar YX360TRF dan CD800a. Kabelnya tetap menempel di tempat yang sama."""
        if digital != self.meter_lab.digital:
            baru = MeterCd() if digital else Meter()
            baru.titik = self.meter_lab.titik
            self.meter_lab = self.scope.meter_lab = baru
            self.bunyi.emit("tempel")
            self._meter_ubah()
            self.meter_diganti.emit(digital)

    def ganti_sekring(self):
        self.meter_lab.sekring = True
        self.bunyi.emit("tempel")
        self._meter_ubah()

    def _hitung_rangkaian(self):
        """Termasuk multimeternya. Sekring yang putus langsung melepasnya dari rangkaian."""
        self.r.tambahan = self.meter_lab.bagian()
        self.r.segarkan()
        if self.meter_lab.periksa(self.r):
            self.r.tambahan = []
            self.r.segarkan()
            self.bunyi.emit("salah")
            self.catatan.emit("Sekring multimeternya putus: arusnya lebih dari 0,5 A. Lepaskan "
                              "kabelnya, lalu klik multimeternya untuk mengganti sekringnya.")

    # --- Rangkaian -------------------------------------------------------

    def pakai(self, rakitan):
        """Memasang papan rakit yang sudah dihitung."""
        self.r = rakitan
        if self.meter_lab.bagian() != rakitan.tambahan:
            self._hitung_rangkaian()
        self.meja_psu.benda = rakitan.beban["+V"]
        self.meja_psu.kanal_s = rakitan.kanal_s
        self._keadaan = self._setelan()
        self._muat_lain()

    def _setelan(self):
        """Semua yang memengaruhi rangkaian di SFG dan catu daya."""
        s, p = self.sfg, self.psu
        return (s.gelombang()[0], s.nyala, s.modus, s.ext, s.am_dalam, s.fm_simpang, s.span, s.waktu,
                s.terpotong, p.nyala, p.rangkai, [k.setelan() + [k.keluar] for k in p.kanal.values()],
                self.meter_lab.bagian())

    def hitung(self):
        """Menghitung ulang rangkaian setelah SFG atau catu daya disentuh."""
        self._jeda.stop()
        baru = self._setelan()
        if self.r is not None and baru != self._keadaan:
            self._keadaan = baru
            try:
                self._hitung_rangkaian()
                self.gagal = False
            except (ArithmeticError, ValueError):
                self.gagal = True
            self._keadaan = self._setelan()  # OVP atau OCP bisa baru saja mematikan keluaran
        self.o._ubah()
        self.segarkan()
        self._muat_lain()
        self.dioperasikan.emit()

    def papan_berubah(self):
        """Komponen di papan diganti: hitung ulang setelah berhenti berubah."""
        self._keadaan = None
        self._jeda.start()

    def tuntaskan(self):
        """Menjalankan hitungan yang masih ditunda, supaya hasilnya pasti terbaru."""
        if self._jeda.isActive():
            self.hitung()

    def ganti_tema(self):
        for w in self.tampilan.values():
            w.ganti_tema()

    def segarkan(self):
        self.scope.segarkan()
        self.meja_sfg.segarkan()
        self.meja_psu.sambung()

    # --- Diteruskan ke tampilan papan ------------------------------------

    @property
    def sumber(self):
        return self.scope.sumber

    @property
    def kini(self):
        return self.scope.kini

    def ganti_sumber(self, sumber):
        self.scope.ganti_sumber(sumber)

    def pasang(self, i, tempat, langsung=False):
        self.scope.pasang(i, tempat, langsung)

    def pasang_meter(self, merah, hitam):
        self.scope.pasang_meter(merah, hitam)


class LayarMeter(QWidget):
    """YX360TRF kecil. Klik batas ukurnya untuk memilih, seret badannya untuk memindahkannya."""
    diseret = pyqtSignal()                   # sedang digeser oleh mouse
    dilepas = pyqtSignal()                   # selesai digeser
    kembali = pyqtSignal()                   # diklik dua kali

    SKALA, TEPI = 0.74, 8                    # tepinya tempat bayangan

    def __init__(self, meja):
        super().__init__(meja)
        self.meja, self._jarum, self._pegang = meja, 0.0, None
        self.bacaan = meja.meter_lab.bacaan(None)
        self.setFixedSize(round(gambar.METER.width() * self.SKALA) + 2 * self.TEPI,
                          round(gambar.METER.height() * self.SKALA) + 2 * self.TEPI)
        self.setMouseTracking(True)
        self.setToolTip("Klik batas ukurnya untuk memilih atau mengganti alatnya, atau putar roda mouse. Seret untuk "
                        "memindahkan, klik dua kali untuk mengembalikannya ke panel.")
        self._gerak = QTimer(self, interval=25)
        self._gerak.timeout.connect(self._maju)
        meja.meter_berubah.connect(self.segarkan)
        meja.dioperasikan.connect(self.segarkan)
        self.hide()

    @property
    def volt(self):
        """Hasil bacaannya: volt, ampere, atau ohm. None jika tidak ada yang bisa dibaca."""
        return self.bacaan.nilai

    def segarkan(self):
        m, r = self.meja.meter_lab, self.meja.r
        if r is None or m.bagian() == r.tambahan or not m.sekring:
            self.bacaan = m.bacaan(r)        # selain itu, tunggu rangkaiannya dihitung ulang
        self._gerak.start()
        self.update()

    def _maju(self):
        beda = self.bacaan.jarum - self._jarum
        self._jarum += beda * 0.25
        if abs(beda) < 0.002:
            self._jarum = self.bacaan.jarum
            self._gerak.stop()
        self.update()

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - QPointF(self.TEPI, self.TEPI)) / self.SKALA + (
            gambar.METER.topLeft())

    def _di_pemilih(self, kejadian):
        return gl.KOTAK_BATAS.contains(self._ke_gambar(kejadian))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.translate(self.TEPI, self.TEPI)
        p.scale(self.SKALA, self.SKALA)
        p.translate(-gambar.METER.topLeft())
        if self.meja.meter_lab.digital:
            gl.cd800a(p, self.meja.meter_lab, self.bacaan)
        else:
            gl.yx360(p, self.meja.meter_lab, self.bacaan, self._jarum)

    # --- Memilih batas ukur ----------------------------------------------

    def buat_menu(self):
        """Semua batas ukurnya, dikelompokkan seperti di sakelarnya."""
        menu, m = QMenu(self.parentWidget()), self.meja.meter_lab     # gayanya ikut panel lab
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.addAction(f"Ganti ke {'YX360TRF' if m.digital else 'CD800a'}").triggered.connect(
            lambda _: self.meja.ganti_meter(not m.digital))
        menu.addSeparator()
        if not m.sekring:
            menu.addAction("Ganti sekring 0,5 A").triggered.connect(
                lambda _: self.meja.ganti_sekring())
            menu.addSeparator()
        if m.digital:
            for mode, nama in MODE.items():
                aksi = menu.addAction(("● " if mode == m.mode else "") + nama)
                aksi.triggered.connect(lambda _, mode=mode: self.meja.pilih_batas(None, mode))
            return menu
        for mode in ("DCV", "ACV"):
            aksi = menu.addAction(f"{mode} otomatis")
            aksi.triggered.connect(lambda _, mode=mode: self.meja.pilih_batas(None, mode))
        menu.addSeparator()
        for fungsi, nama in (("DCV", "DCV"), ("ACV", "ACV"), ("DCA", "DCA"), ("OHM", "Ω")):
            anak = menu.addMenu(nama)
            for b in BATAS[fungsi]:
                aksi = anak.addAction(("● " if b == m.batas else "") + b.nama)
                aksi.triggered.connect(lambda _, b=b: self.meja.pilih_batas(b))
        return menu

    def _buka_menu(self):
        k = gl.KOTAK_BATAS.bottomLeft() - gambar.METER.topLeft()
        self.buat_menu().popup(self.mapToGlobal((k * self.SKALA).toPoint()
                                                + QPoint(self.TEPI, self.TEPI)))

    def wheelEvent(self, kejadian):
        if self.meja.meter_lab.geser(1 if kejadian.angleDelta().y() > 0 else -1):
            self.meja.pilih_batas(self.meja.meter_lab.batas)
        kejadian.accept()

    # --- Mouse -----------------------------------------------------------

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        if self._di_pemilih(kejadian):
            self._buka_menu()
            return
        self._pegang = kejadian.pos()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, kejadian):
        if self._pegang is None:
            self.setCursor(Qt.PointingHandCursor if self._di_pemilih(kejadian) else
                           Qt.OpenHandCursor)
            return
        induk = self.parentWidget()
        baru = self.pos() + kejadian.pos() - self._pegang
        self.move(min(max(baru.x(), 0), induk.width() - self.width()),
                  min(max(baru.y(), 0), induk.height() - self.height()))
        self.diseret.emit()

    def mouseReleaseEvent(self, _):
        if self._pegang is not None:
            self._pegang = None
            self.setCursor(Qt.OpenHandCursor)
            self.dilepas.emit()

    def mouseDoubleClickEvent(self, kejadian):
        if not self._di_pemilih(kejadian):
            self._pegang = None
            self.kembali.emit()
