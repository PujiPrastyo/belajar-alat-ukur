"""Jendela aplikasi: osiloskop di kiri, panel belajar di kanan."""

from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QMessageBox,
                             QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

import pelajaran
import peralihan
import ringkasan
import tema
from alat import Osiloskop
from halaman import (BacaLayar, Bebas, HalamanKemajuan, HalamanPelajaran, Kenali, Praktik)
from halaman_alat import HalamanCatatan, HalamanCocok, HalamanLembar, HalamanRekaman
from halaman_lanjut import HalamanGabungan, HalamanKasus, HalamanKlip, HalamanMisi, Harian
from halaman_rakit import HalamanRakit
from halaman_ujian import HalamanUjian
from kemajuan import BERKAS, Kemajuan
from pengaturan import Pengaturan
from suara import Suara
from widget import GAYA, label, tombol

LEBAR_PANEL = 330


class Aplikasi(QWidget):
    tema_diganti = pyqtSignal(bool)  # True: gelap
    # Kelompok tab: tulisan, lalu (kunci, tulisan tab, kelas halaman).
    KELOMPOK = [
        ("Belajar", [("pelajaran", "Pelajaran", HalamanPelajaran), ("harian", "Harian", Harian),
                     ("kemajuan", "Kemajuan", HalamanKemajuan)]),
        ("Latihan", [("baca", "Baca", BacaLayar), ("praktik", "Praktik", Praktik),
                     ("kenali", "Kenali", Kenali), ("ujian", "Ujian", HalamanUjian)]),
        ("Rangkaian", [("rakit", "Rakit", HalamanRakit), ("kasus", "Kasus", HalamanKasus),
                       ("klip", "Klip", HalamanKlip),
                       ("gabungan", "Gabungan", HalamanGabungan)]),
        ("Alat", [("bebas", "Coba bebas", Bebas)]),
        ("Alat asli", [("misi", "Misi", HalamanMisi), ("rekaman", "Rekaman", HalamanRekaman),
                       ("catatan", "Catatan", HalamanCatatan), ("lembar", "Lembar", HalamanLembar)]),
    ]

    JUDUL, PDF = "Belajar Osiloskop GDS-1022", "Ringkasan GDS-1022.pdf"
    PELAJARAN = pelajaran.DAFTAR
    TANPA_TAB = (("cocok", "misi", HalamanCocok),)   # (halaman, tab yang menyala, kelas)
    AWAL, TOMBOL_PDF = "pelajaran", "Ringkasan PDF"  # halaman pertama, dan tulisan tombolnya
    simpan_pdf = staticmethod(ringkasan.simpan)

    def _buat_kemajuan(self, berkas):
        return Kemajuan(berkas)

    def _buat_alat(self):
        alat = Osiloskop(self.kemajuan.berkas.parent / "kartu_sd")
        alat.o.memori = self.kemajuan.data["memori"]
        alat.o.saat_memori = lambda: self.kemajuan.simpan_memori(alat.o.memori)
        return alat

    def _sambungkan(self):
        """Sinyal antarhalaman yang khusus untuk aplikasi ini."""
        self.halaman["misi"].cocokkan.connect(lambda: self.pilih("cocok"))

    def __init__(self, berkas=BERKAS):
        super().__init__(objectName="jendela")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(self.JUDUL)
        self.kemajuan = self._buat_kemajuan(berkas)
        tema.aktif = self.kemajuan.setelan("gelap", False) if tema.awal is None else tema.awal
        peralihan.aktif = (self.kemajuan.setelan("peralihan", True) if peralihan.awal is None
                           else peralihan.awal)
        self.setStyleSheet(tema.gaya(GAYA))
        self.alat = self._buat_alat()
        self.suara = Suara(self.kemajuan.setelan("suara", True))
        self.pelajaran, self.benar = None, set()
        self.kunci = None

        self.halaman, self._urutan = {}, []
        self.tumpukan, self.baris_tab = QStackedWidget(), QStackedWidget()
        self.grup, self.tab = QButtonGroup(self), QButtonGroup(self)
        self.tab_kunci, self.terakhir = {}, {}  # tombol tiap halaman; halaman terakhir tiap grup
        baris_grup = QHBoxLayout()
        baris_grup.setSpacing(0)
        for i, (nama, daftar) in enumerate(self.KELOMPOK):
            baris_grup.addWidget(self._tombol_tab(nama, "grup", self.grup, i))
            wadah = QWidget()
            baris = QHBoxLayout(wadah)
            baris.setContentsMargins(0, 0, 0, 0)
            baris.setSpacing(6)
            for kunci, tulisan, kelas in daftar:
                self._tambah_halaman(kunci, kelas)
                t = self._tombol_tab(tulisan, "tab", self.tab, len(self._urutan) - 1)
                self.tab_kunci[kunci] = (i, t)
                baris.addWidget(t)
            self.baris_tab.addWidget(wadah)
            self.terakhir[i] = daftar[0][0]
        for kunci, tab, kelas in self.TANPA_TAB:
            self._tambah_halaman(kunci, kelas)
            self.tab_kunci[kunci] = self.tab_kunci[tab]
        self.grup.idClicked.connect(lambda i: self.pilih(self.terakhir[i]))
        self.tab.idClicked.connect(lambda i: self.pilih(self._urutan[i]))
        if "pelajaran" in self.halaman:
            self.halaman["pelajaran"].mulai.connect(self._mulai_pelajaran)
        if "kemajuan" in self.halaman:
            self.halaman["kemajuan"].latih.connect(self._latih)
        if "ujian" in self.halaman:
            self.halaman["ujian"].ulangi.connect(self._ulangi)
        self._sambungkan()
        self.alat.dioperasikan.connect(lambda: self.sekarang.saat_dioperasikan())
        self.alat.catatan.connect(lambda t: self.sekarang.saat_catatan(t))
        self.alat.bunyi.connect(self.suara.bunyikan)

        self.kartu = kartu = QFrame(objectName="panel")
        self.atur_ukuran()
        isi = QVBoxLayout(kartu)
        isi.setContentsMargins(18, 16, 18, 12)
        isi.setSpacing(12)
        kepala = QVBoxLayout()
        kepala.setSpacing(9)
        kepala.addLayout(baris_grup)
        kepala.addWidget(self.baris_tab)
        isi.addLayout(kepala)
        isi.addWidget(self._buat_spanduk())
        isi.addWidget(self.tumpukan, 1)
        kaki = QHBoxLayout()
        kaki.setSpacing(6)
        self.tombol_suara = tombol("", self._ganti_suara, "kecil")
        kaki.addWidget(self.tombol_suara)
        if self.TOMBOL_PDF:
            kaki.addWidget(tombol(self.TOMBOL_PDF, self._pilih_pdf, "kecil"))
        self.tombol_tema = tombol("", self.ganti_tema, "kecil")
        kaki.addWidget(self.tombol_tema)
        self.tombol_setelan = tombol("⚙", self._buka_setelan, "kecil")
        self.tombol_setelan.setToolTip("Setelan")
        self.tombol_setelan.setFixedWidth(38)
        self.tombol_setelan.setVisible(peralihan.awal is None)   # gabungan punya halamannya sendiri
        kaki.addWidget(self.tombol_setelan)
        isi.addLayout(kaki)
        self._tulis_suara()
        self.tombol_tema.setText("Terang" if tema.aktif else "Gelap")
        baris = QHBoxLayout(self)
        baris.setContentsMargins(0, 0, 14, 0)
        baris.setSpacing(0)
        baris.addWidget(self.alat, 1)
        kolom = QVBoxLayout()
        kolom.setContentsMargins(0, 14, 0, 14)
        kolom.addWidget(kartu)
        baris.addLayout(kolom)
        self.pilih(self.AWAL)

    def atur_ukuran(self):
        """Panelnya melebar mengikuti ukuran tulisan di tema.skala."""
        self.kartu.setFixedWidth(round(LEBAR_PANEL * tema.skala))
        self.baris_tab.setFixedHeight(round(32 * tema.skala))
        self.setStyleSheet(tema.gaya(GAYA))

    def _tombol_tab(self, tulisan, gaya, grup, nomor):
        t = QPushButton(tulisan, objectName=gaya, checkable=True)
        t.setCursor(Qt.PointingHandCursor)
        grup.addButton(t, nomor)
        return t

    def _tambah_halaman(self, kunci, kelas):
        halaman = kelas(self.alat, self.kemajuan)
        halaman.setObjectName("gulir")
        halaman.hasil.connect(lambda benar, soal: self._saat_hasil(kunci, benar, soal))
        gulir = QScrollArea(widgetResizable=True)
        gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        gulir.setWidget(halaman)
        self.tumpukan.addWidget(gulir)
        self.halaman[kunci] = halaman
        self._urutan.append(kunci)

    @property
    def sekarang(self):
        return self.halaman[self.kunci]

    def pilih(self, kunci, untuk_pelajaran=False):
        if not untuk_pelajaran:
            self.pelajaran = None
            for h in self.halaman.values():
                if hasattr(h, "atur_hanya"):
                    h.atur_hanya(())
        if self.kunci:
            self.sekarang.keluar()
        self.kunci = kunci
        i, t = self.tab_kunci[kunci]
        t.setChecked(True)
        self.grup.button(i).setChecked(True)
        self.baris_tab.setCurrentIndex(i)
        self.terakhir[i] = kunci
        def buka():
            self.tumpukan.setCurrentIndex(self._urutan.index(kunci))
            self._tulis_spanduk()
            self.sekarang.masuk()

        peralihan.pudarkan(self.tumpukan, buka)

    LATIH = "baca"                # halaman untuk melatih jenis soal yang paling lemah

    def _latih(self, jenis):
        self.pilih(self.LATIH)
        self.sekarang.pilih_jenis(jenis)

    def _ulangi(self, materi):
        """Membuka lagi pelajaran yang perlu diulang setelah ujian."""
        if materi == "kasus":
            self.pilih("kasus")
            return
        nomor = next(i for i, p in enumerate(self.PELAJARAN) if p.kunci == materi)
        self.pilih("pelajaran")
        if self.sekarang.boleh(nomor):
            self.sekarang.buka(self.PELAJARAN[nomor])

    # --- Pelajaran yang sedang berjalan ----------------------------------

    def _mulai_pelajaran(self, p):
        self.pelajaran, self.benar = p, set()
        if hasattr(self.halaman[p.halaman], "atur_hanya"):
            self.halaman[p.halaman].atur_hanya(p.pilihan)
        self.pilih(p.halaman, untuk_pelajaran=True)

    @property
    def _target(self):
        p = self.pelajaran
        return len(p.pilihan) if p.halaman == "praktik" else p.target

    def _saat_hasil(self, kunci, benar, soal):
        self.suara.bunyikan("tepat" if benar else "salah")
        p = self.pelajaran
        if p is None or p.halaman != kunci or not benar or len(self.benar) >= self._target:
            return
        if kunci == "praktik":
            if soal in p.pilihan:
                self.benar.add(soal)   # tugas yang sama tidak dihitung dua kali
        else:
            self.benar.add(len(self.benar))
        if len(self.benar) == self._target:
            self.kemajuan.catat("pelajaran", p.kunci)
        self._tulis_spanduk()

    def _buat_spanduk(self):
        self.spanduk = QFrame(objectName="spanduk")
        baris = QHBoxLayout(self.spanduk)
        baris.setContentsMargins(12, 8, 8, 8)
        self.teks_spanduk = label()
        self.tombol_spanduk = tombol("", self._tombol_spanduk, "kecil")
        baris.addWidget(self.teks_spanduk, 1)
        baris.addWidget(self.tombol_spanduk)
        return self.spanduk

    def _tulis_spanduk(self):
        p = self.pelajaran
        self.spanduk.setVisible(p is not None)
        if p is None:
            return
        nomor, lulus = self.PELAJARAN.index(p) + 1, len(self.benar) >= self._target
        apa = "tugas" if p.halaman == "praktik" else "benar"
        self.teks_spanduk.setText(f"Pelajaran {nomor} lulus!" if lulus else
                                  f"Pelajaran {nomor}: {len(self.benar)} dari {self._target} {apa}")
        self.tombol_spanduk.setText("Materi" if not lulus else
                                    "Lanjut" if nomor < len(self.PELAJARAN) else "Selesai")
        self.spanduk.setProperty("lulus", lulus)
        self.spanduk.style().unpolish(self.spanduk)
        self.spanduk.style().polish(self.spanduk)

    def _tombol_spanduk(self):
        p, lulus = self.pelajaran, len(self.benar) >= self._target
        nomor = self.PELAJARAN.index(p)
        self.pilih("pelajaran")
        if not lulus:
            self.sekarang.buka(p)
        elif nomor + 1 < len(self.PELAJARAN):
            self.sekarang.buka(self.PELAJARAN[nomor + 1])

    # --- Lembar ringkasan ------------------------------------------------

    def _pilih_pdf(self):
        dokumen = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        berkas, _ = QFileDialog.getSaveFileName(
            self, "Simpan ringkasan", str(Path(dokumen) / self.PDF),
            "PDF (*.pdf)")
        if not berkas:
            return
        try:
            self.simpan_pdf(berkas)
        except OSError:
            QMessageBox.warning(self, "Ringkasan", "Berkasnya tidak bisa disimpan di sana. Tutup "
                                "PDF yang sedang terbuka, atau pilih folder lain.")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(berkas))

    # --- Suara -----------------------------------------------------------

    # --- Tema ------------------------------------------------------------

    def atur_tema(self, gelap):
        """Memakai tema terang atau gelap. Warna alatnya tetap."""
        tema.aktif = gelap
        self.setStyleSheet(tema.gaya(GAYA))
        self.alat.ganti_tema()
        self.tombol_tema.setText("Terang" if gelap else "Gelap")

    def ganti_tema(self):
        gelap = not tema.aktif
        self.kemajuan.ubah_setelan("gelap", gelap)
        self.atur_tema(gelap)
        self.tema_diganti.emit(gelap)

    def _buka_setelan(self):
        Pengaturan(self).exec_()

    def atur_suara(self, nyala):
        self.suara.aktif = nyala
        self.kemajuan.ubah_setelan("suara", nyala)
        self._tulis_suara()

    def _ganti_suara(self):
        self.atur_suara(not self.suara.aktif)
        self.suara.bunyikan("klik")

    def _tulis_suara(self):
        self.tombol_suara.setText(f"Suara: {'nyala' if self.suara.aktif else 'mati'}")
