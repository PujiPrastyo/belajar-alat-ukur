"""Jendela aplikasi: multimeter di kiri, panel belajar di kanan."""

from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QMessageBox,
                             QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

import pelajaran
import peralihan
import ringkasan
import tema
from alat import Alat
from halaman import (BacaSkala, CariKerusakan, CobaBebas, HalamanKemajuan, Praktik,
                     UjiKomponen)
from halaman_belajar import Belajar, BukuCatatan, CekAlat, Kenali, Ujian
from halaman_lanjut import (HalamanDigital, HalamanKasus, HalamanMisi, Harian, PengaruhAlat,
                            Rakit)
from kemajuan import BERKAS, Kemajuan
from pengaturan import Pengaturan
from suara import Suara
from widget import GAYA, label, tombol


class Aplikasi(QWidget):
    tema_diganti = pyqtSignal(bool)  # True: gelap
    # Kelompok tab: tulisan, lalu (kunci, tulisan tab, kelas halaman).
    KELOMPOK = [
        ("Belajar", [("belajar", "Pelajaran", Belajar), ("harian", "Harian", Harian),
                     ("ujian", "Ujian", Ujian), ("kemajuan", "Kemajuan", HalamanKemajuan)]),
        ("Latihan", [("baca", "Baca skala", BacaSkala), ("praktik", "Praktik", Praktik),
                     ("cek", "Cek alat", CekAlat), ("komponen", "Komponen", UjiKomponen)]),
        ("Rangkaian", [("rangkaian", "Kerusakan", CariKerusakan), ("kasus", "Kasus", HalamanKasus),
                       ("beban", "Pengaruh", PengaruhAlat), ("rakit", "Rakit", Rakit)]),
        ("Alat", [("bebas", "Coba bebas", CobaBebas), ("misi", "Misi", HalamanMisi),
                  ("catatan", "Catatan", BukuCatatan), ("digital", "Digital", HalamanDigital)]),
    ]

    JUDUL, PDF = "Belajar Multimeter YX360TRF", "Ringkasan YX360TRF.pdf"
    PELAJARAN, KENALI = pelajaran.DAFTAR, Kenali
    # Kategori yang lemah -> halaman untuk melatihnya. Yang tidak disebut: baca skala.
    LATIH = {"batas": "praktik", "komponen": "komponen", "rangkaian": "rangkaian", "alat": "cek",
             "kasus": "kasus", "beban": "beban"}
    simpan_pdf = staticmethod(ringkasan.simpan)

    def _buat_alat(self):
        return Alat()

    def _buat_kemajuan(self, berkas):
        return Kemajuan(berkas)

    def __init__(self, berkas=BERKAS):
        super().__init__(objectName="jendela")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(self.JUDUL)
        self.alat = self._buat_alat()
        self.kemajuan = self._buat_kemajuan(berkas)
        tema.aktif = self.kemajuan.setelan("gelap", False) if tema.awal is None else tema.awal
        peralihan.aktif = (self.kemajuan.setelan("peralihan", True) if peralihan.awal is None
                           else peralihan.awal)
        self.setStyleSheet(tema.gaya(GAYA))
        self.suara = Suara(self.kemajuan.setelan("suara", True))
        self.pelajaran, self.benar = None, 0  # pelajaran yang latihannya sedang berjalan
        self.kunci = None                     # halaman yang sedang dibuka

        self.halaman, self._urutan = {}, []
        self.tumpukan = QStackedWidget()
        self.grup, self.tab = QButtonGroup(self), QButtonGroup(self)
        self.tab_kunci, self.terakhir = {}, {}  # tombol tiap halaman; halaman terakhir tiap grup
        self.baris_tab = QStackedWidget()
        baris_grup = QHBoxLayout()
        baris_grup.setSpacing(0)
        for i, (nama, daftar) in enumerate(self.KELOMPOK):
            baris_grup.addWidget(self._tombol_tab(nama, "grup", self.grup, i))
            wadah = QWidget()
            baris = QHBoxLayout(wadah)
            baris.setContentsMargins(0, 0, 0, 0)
            baris.setSpacing(5)
            for kunci, tulisan, kelas in daftar:
                self._tambah_halaman(kunci, kelas)
                t = self._tombol_tab(tulisan, "tab", self.tab, len(self._urutan) - 1)
                self.tab_kunci[kunci] = (i, t)
                baris.addWidget(t)
            self.baris_tab.addWidget(wadah)
            self.terakhir[i] = daftar[0][0]
        self.baris_tab.setFixedHeight(32)
        self._tambah_halaman("kenali", self.KENALI)  # hanya dibuka dari pelajaran 1

        self.grup.idClicked.connect(lambda i: self.pilih(self.terakhir[i]))
        self.tab.idClicked.connect(lambda i: self.pilih(self._urutan[i]))
        self.halaman["kemajuan"].latih.connect(self._latih)
        self.halaman["belajar"].mulai.connect(self._mulai_pelajaran)
        self.alat.terukur.connect(lambda b: self.sekarang.saat_terukur(b))
        self.alat.catatan.connect(lambda t: self.sekarang.saat_catatan(t))
        self.alat.bunyi.connect(self.suara.bunyikan)

        kartu = QFrame(objectName="panel")
        kartu.setFixedWidth(330)
        isi = QVBoxLayout(kartu)
        isi.setContentsMargins(18, 14, 18, 12)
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
        self.tombol_pdf = tombol("Ringkasan PDF", self._pilih_pdf, "kecil")
        kaki.addWidget(self.tombol_suara)
        kaki.addWidget(self.tombol_pdf)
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
        self.pilih("belajar")

    def _tombol_tab(self, tulisan, gaya, grup, nomor):
        t = QPushButton(tulisan, objectName=gaya, checkable=True)
        t.setCursor(Qt.PointingHandCursor)
        grup.addButton(t, nomor)
        return t

    def _tambah_halaman(self, kunci, kelas):
        halaman = kelas(self.alat, self.kemajuan)
        halaman.setObjectName("gulir")
        halaman.hasil.connect(lambda benar: self._saat_hasil(kunci, benar))
        gulir = QScrollArea(widgetResizable=True)
        gulir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        gulir.setWidget(halaman)
        self.tumpukan.addWidget(gulir)
        self.halaman[kunci] = halaman
        self._urutan.append(kunci)

    # --- Pindah halaman --------------------------------------------------

    @property
    def sekarang(self):
        """Halaman yang sedang dibuka."""
        return self.halaman[self.kunci]

    def pilih(self, kunci, untuk_pelajaran=False):
        if not untuk_pelajaran:
            self.pelajaran = None
            self.halaman["praktik"].atur_hanya(None)
        if self.kunci:
            self.sekarang.keluar()
        self.kunci = kunci
        i, t = self.tab_kunci["belajar" if kunci == "kenali" else kunci]
        t.setChecked(True)
        self.grup.button(i).setChecked(True)
        self.baris_tab.setCurrentIndex(i)
        if kunci != "kenali":
            self.terakhir[i] = kunci
        def buka():
            self.tumpukan.setCurrentIndex(self._urutan.index(kunci))
            self._tulis_spanduk()
            self.sekarang.masuk()

        peralihan.pudarkan(self.tumpukan, buka)

    def _latih(self, kategori):
        tujuan = self.LATIH.get(kategori, "baca")
        self.pilih(tujuan)
        if tujuan == "baca":
            self.sekarang.pilih_jenis("LAIN" if kategori == "lain" else kategori)

    def _saat_hasil(self, kunci, benar):
        self.suara.bunyikan("tepat" if benar else "salah")
        p = self.pelajaran
        if p is None or p.halaman != kunci or not benar or self.benar >= p.target:
            return
        self.benar += 1
        if self.benar == p.target:
            self.kemajuan.catat_lulus(p.kunci)
        self._tulis_spanduk()

    # --- Pelajaran yang sedang berjalan ----------------------------------

    def _buat_spanduk(self):
        self.spanduk = QFrame(objectName="spanduk")
        baris = QHBoxLayout(self.spanduk)
        baris.setContentsMargins(12, 8, 8, 8)
        self.teks_spanduk = label()
        self.tombol_spanduk = tombol("", self._tombol_spanduk, "kecil")
        baris.addWidget(self.teks_spanduk, 1)
        baris.addWidget(self.tombol_spanduk)
        return self.spanduk

    def _mulai_pelajaran(self, p):
        self.pelajaran, self.benar = p, 0
        if p.halaman == "praktik":
            self.halaman["praktik"].atur_hanya(p.pilihan)
        elif p.halaman == "baca" and hasattr(self.halaman["baca"], "pilih_jenis"):
            self.halaman["baca"].pilih_jenis(p.pilihan)
        self.pilih(p.halaman, untuk_pelajaran=True)

    def _tulis_spanduk(self):
        p = self.pelajaran
        self.spanduk.setVisible(p is not None)
        if p is None:
            return
        nomor = self.PELAJARAN.index(p) + 1
        lulus = self.benar >= p.target
        if lulus:
            self.teks_spanduk.setText(f"Pelajaran {nomor} lulus!")
            self.tombol_spanduk.setText("Lanjut" if nomor < len(self.PELAJARAN) else "Selesai")
        else:
            self.teks_spanduk.setText(f"Pelajaran {nomor}: {self.benar} dari {p.target} benar"
                                      if p.halaman != "ujian" else f"Pelajaran {nomor}")
            self.tombol_spanduk.setText("Materi")
        self.spanduk.setProperty("lulus", lulus)
        self.spanduk.style().unpolish(self.spanduk)
        self.spanduk.style().polish(self.spanduk)

    def _tombol_spanduk(self):
        """Kembali ke materi, atau membuka pelajaran berikutnya jika sudah lulus."""
        p, lulus = self.pelajaran, self.benar >= self.pelajaran.target
        nomor = self.PELAJARAN.index(p)
        self.pilih("belajar")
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
