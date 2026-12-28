"""Tampilan utama meja lab: satu rangkaian, enam alat."""

from PyQt5.QtCore import QEvent, QPoint, Qt, QTimer
from PyQt5.QtWidgets import QButtonGroup, QGridLayout, QPushButton, QWidget

import lab_ringkasan
import proyek
from alat_lab import LAIN, MejaLab
from kasus_halaman import HalamanKasusLab
from kemajuan import BERKAS
from kemajuan_lab import KemajuanLab
from lab_halaman import HalamanKurva, HalamanLab, pasang_papan
from lembar_halaman import HalamanLembar
from proyek_halaman import HalamanProyek
from rangkaian import Papan
from tampilan import Aplikasi as AplikasiOsiloskop

# (kunci, tulisannya, baris, kolom, lebarnya dalam kolom)
_LIHAT = (("papan", "Papan + GDS-1022", 0, 0, 6), ("sfg", "SFG-2110", 0, 6, 3),
          ("psu", "GPP-4323", 0, 9, 3), ("lcr", "DE-5000", 1, 0, 6),
          ("logika", "Logic analyzer", 1, 6, 6))


class Aplikasi(AplikasiOsiloskop):
    KELOMPOK = [("Meja lab", [("proyek", "Proyek", HalamanProyek),
                              ("kasus", "Kasus", HalamanKasusLab), ("lab", "Rakit", HalamanLab),
                              ("kurva", "Kurva", HalamanKurva),
                              ("lembar", "Lembar", HalamanLembar)])]
    JUDUL, PELAJARAN, TANPA_TAB = "Meja Lab", proyek.DAFTAR, ()
    AWAL, PDF, LATIH = "proyek", "Ringkasan mencari kerusakan.pdf", "proyek"
    simpan_pdf = staticmethod(lab_ringkasan.simpan)

    def __init__(self, berkas=BERKAS):
        self.dok = None
        super().__init__(berkas)
        self._pasang_meter()

    # --- Multimeter yang bisa digeser ------------------------------------

    def _pasang_meter(self):
        """Tempatnya di bawah panel, dan bisa diseret ke mana saja di jendela ini."""
        self.meter = m = self.alat.layar_meter
        m.setParent(self)
        self.dok = QWidget()                 # ruang kosong di panel untuk multimeternya
        self.dok.setFixedHeight(m.height() - 4)
        panel = self.tumpukan.parentWidget().layout()
        panel.insertWidget(panel.indexOf(self.tumpukan) + 1, self.dok)
        self.dok.installEventFilter(self)
        self.letak_meter = self.kemajuan.setelan("meter", None)      # None: di panel
        self.alat.ganti_meter(bool(self.kemajuan.setelan("meter_digital", False)))
        self.alat.meter_diganti.connect(
            lambda digital: self.kemajuan.ubah_setelan("meter_digital", digital))
        m.diseret.connect(self._meter_diseret)
        m.dilepas.connect(self._meter_dilepas)
        m.kembali.connect(lambda: self._taruh_meter(None))
        for kunci in ("proyek", "kasus"):
            self.halaman[kunci].butuh_meter.connect(self._atur_meter)
        self.alat.currentChanged.connect(lambda _: self._atur_meter())
        self._atur_meter()

    @property
    def _perlu_meter(self):
        """Di DE-5000 dan logic analyzer papannya tidak terlihat, jadi multimeternya tidak terpakai."""
        if self.alat.terlihat in LAIN:
            return False
        return self.kunci == "lab" or (self.kunci in ("proyek", "kasus")
                                       and self.sekarang.perlu_meter)

    def _atur_meter(self):
        """Di panel hanya saat dibutuhkan; yang sudah ditaruh di meja selalu terlihat."""
        if self.dok is None:
            return
        di_panel = self.letak_meter is None
        self.dok.setVisible(di_panel and self._perlu_meter)
        self.meter.setVisible(not di_panel or self._perlu_meter)
        if di_panel:
            self.meter.move(self.dok.mapTo(self, self.dok.rect().topLeft()) - QPoint(
                self.meter.TEPI, self.meter.TEPI))
        else:
            x, y = self.letak_meter
            self.meter.move(min(max(x, 0), max(self.width() - self.meter.width(), 0)),
                            min(max(y, 0), max(self.height() - self.meter.height(), 0)))
        self.meter.raise_()

    def _meter_diseret(self):
        if self.letak_meter is None and not self._di_panel():
            self.letak_meter = [self.meter.x(), self.meter.y()]
            self.dok.hide()

    def _di_panel(self):
        return self.meter.geometry().center().x() > self.alat.width()

    def _meter_dilepas(self):
        self._taruh_meter(None if self._di_panel() else [self.meter.x(), self.meter.y()])

    def _taruh_meter(self, letak):
        self.letak_meter = letak
        self.kemajuan.ubah_setelan("meter", letak)
        self._atur_meter()

    def eventFilter(self, benda, kejadian):
        if benda is self.dok and kejadian.type() in (QEvent.Move, QEvent.Resize, QEvent.Show):
            QTimer.singleShot(0, self._atur_meter)
        return super().eventFilter(benda, kejadian)

    def resizeEvent(self, kejadian):
        super().resizeEvent(kejadian)
        self._atur_meter()

    def pilih(self, kunci, untuk_pelajaran=False):
        super().pilih(kunci, untuk_pelajaran)
        self._atur_meter()

    def _buat_kemajuan(self, berkas):
        return KemajuanLab(berkas)

    def _buat_alat(self):
        alat = MejaLab(self.kemajuan.berkas.parent / "kartu_sd")
        alat.meja_psu.folder_usb = self.kemajuan.berkas.parent / "usb"
        alat.o.memori = self.kemajuan.data["memori"]
        alat.o.saat_memori = lambda: self.kemajuan.simpan_memori(alat.o.memori)
        return alat

    def _sambungkan(self):
        self.halaman["proyek"].ke_kurva.connect(self._ke_kurva)
        pasang_papan(self.alat, Papan(catu=0.0), (None, None), autoset=False)

    def _ke_kurva(self, pesan):
        self.pilih("kurva")
        self.sekarang.umpan.tampilkan("", pesan)

    def _buat_spanduk(self):
        """Pemilih alat yang terlihat, menggantikan spanduk pelajaran."""
        wadah = QWidget()
        kisi = QGridLayout(wadah)
        kisi.setContentsMargins(0, 0, 0, 0)
        kisi.setSpacing(6)
        for i in range(12):
            kisi.setColumnStretch(i, 1)
        self.grup_lihat, self.tombol_lihat = QButtonGroup(self), {}
        for kunci, nama, baris, kolom, lebar in _LIHAT:
            t = QPushButton(nama, objectName="tab", checkable=True)
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, k=kunci: self.alat.lihat(k))
            self.grup_lihat.addButton(t)
            self.tombol_lihat[kunci] = t
            kisi.addWidget(t, baris, kolom, 1, lebar)
        self.tombol_lihat["papan"].setChecked(True)
        self.alat.berpindah.connect(lambda k: self.tombol_lihat[k].setChecked(True))
        return wadah

    def _tulis_spanduk(self):
        """Meja lab tidak memakai pelajaran."""
