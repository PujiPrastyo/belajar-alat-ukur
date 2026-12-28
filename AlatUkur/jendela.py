"""Jendela gabungan: rel di kiri untuk berpindah antara beranda, tujuh alat, dan meja lab."""

import json
import math
from datetime import date, datetime
from pathlib import Path

from PyQt5.QtCore import QPointF, QRectF, QSettings, QSize, QStandardPaths, Qt, QTimer, QUrl
from PyQt5.QtGui import (QColor, QDesktopServices, QIcon, QKeySequence, QPainter, QPainterPath,
                         QPen, QPixmap, QTransform)
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFileDialog, QHBoxLayout,
                             QLabel, QMessageBox, QShortcut, QStackedWidget, QToolButton,
                             QVBoxLayout, QWidget)

import cadangan
import pencari
import potret
import terjemah
from beranda import Beranda
from hasil import kecil
from kotak_cari import KotakCari
from pemuat import Pemuat
from pencatat import Pencatat
from setelan import SAKLAR, UKURAN, Setelan
from tempat import FOLDER, folder_data, folder_kode

LEBAR_REL = 50
MUAT_ULANG = 1000                        # kode keluar: main.py membuka jendelanya lagi
CADANGAN_ULANG = "Sebelum diatur ulang *.zip"      # dibuat atur_ulang()
TINGGI_RAPAT, TOMBOL_RAPAT = 600, (35, 4)          # jendela pendek: ukuran tombol rel, dan jaraknya
LAMA_TUNJUK = 6000                       # milidetik, bagian alat hasil pencarian ditunjuk
PUNYA_ARUS = ("osiloskop", "lab")         # alat yang punya papan rakit
BAWAAN_MATI = ("terbuka",)                # saklar yang belum menyala jika belum pernah disetel
DAFTAR_ALAT = (("multimeter", "Multimeter analog", "YX360TRF"),
               ("digital", "Multimeter digital", "CD800a"),
               ("lcr", "LCR meter", "DE-5000"),
               ("osiloskop", "Osiloskop", "GDS-1022"),
               ("logika", "Logic analyzer", "8 kanal, PulseView"),
               ("pembangkit", "Pembangkit fungsi", "SFG-2110"),
               ("catudaya", "Catu daya", "GPP-4323"),
               ("lab", "Meja lab", "Enam alat sekaligus"))
GAYA = """
#rel { background: #232c33; }
QToolButton { background: transparent; border: none; border-radius: 9px; padding: 4px; }
QToolButton:hover { background: #36424b; }
QToolButton:checked { background: #0b5cad; }
#kabar { background: #1d2529; color: white; border-radius: 9px; padding: 10px 16px;
         font-family: "Segoe UI"; font-size: 14px; }
"""
# Meja lab memakai alat-alat lain. Yang disebut lebih dulu didahulukan.
FOLDER_LAB = ("lab", "pembangkit", "catudaya", "lcr", "logika", "osiloskop")


class Alat:
    """Satu aplikasi. Tampilannya baru dimuat saat pertama kali dibuka."""

    def __init__(self, kunci, folder, berkas, halaman_pelajaran, awalan=""):
        """awalan: nama modul khusus alat ini, misalnya "sfg_" untuk sfg_tampilan."""
        self.pemuat = Pemuat(folder, kunci)
        self.berkas, self.halaman_pelajaran = berkas, halaman_pelajaran
        self.awalan = awalan
        self.jendela = None

    def ikon(self, ukuran):
        nama = f"gambar_{self.awalan.rstrip('_')}" if self.awalan else "gambar"
        return self.pemuat.ambil(nama).ikon(ukuran)

    @property
    def pelajaran(self):
        return self.pemuat.ambil(f"{self.awalan}pelajaran").DAFTAR

    def ringkas(self):
        """Kemajuan alat ini untuk beranda."""
        k, daftar = self.kemajuan, self.pelajaran
        belum = [p for p in daftar if not k.lulus(p.kunci)]
        terbuka = k.setelan("terbuka", False)
        return {"lulus": len(daftar) - len(belum), "semua": len(daftar), "apa": "pelajaran lulus",
                # Satu untuk setiap garis di busur skala: (judul, lulus, bisa dibuka).
                "isi": [(p.judul, p not in belum, terbuka or p not in belum[1:]) for p in daftar],
                "berikut": belum[0].judul if belum else "", "harian": k.harian_sudah(),
                "runtun": k.runtun(), "ulang": len(k.jatuh_tempo()), "per_hari": k.per_hari()}

    @property
    def kemajuan(self):
        if self.jendela is not None:
            return self.jendela.kemajuan
        return self._buat_kemajuan()

    def _buat_kemajuan(self):
        return self.pemuat.ambil("kemajuan").Kemajuan(self.berkas)

    def _bahan(self):
        """(modul soalnya, daftar tugas atau None, {kategori: namanya})"""
        ambil = self.pemuat.ambil
        if self.awalan:
            soal, tugas = ambil(f"{self.awalan}soal"), ambil(f"{self.awalan}pelajaran").TUGAS
        else:
            soal = ambil("soal")
            tugas = ambil("tugas").DAFTAR if "tugas" in self.kemajuan.data else None
        return soal, tugas, getattr(soal, "JENIS", None) or ambil("kemajuan").KATEGORI

    def hasil(self):
        """Hasil belajar alat ini untuk halaman Setelan."""
        k = self.kemajuan
        soal, tugas, jenis = self._bahan()
        lemah = k.terlemah()
        sering = sorted(k.data["kesalahan"].items(), key=lambda x: -x[1])[:2]
        lulus = [k.lulus(p.kunci) for p in self.pelajaran]
        return {"lulus": sum(lulus), "semua": len(lulus),
                "tugas": (len(k.data["tugas"]), len(tugas)) if tugas else None,
                "soal": k.jumlah_soal(), "ujian": [u["nilai"] for u in k.data["ujian"]],
                "terakhir": k.terakhir(), "ada": k.ada_hasil(),
                "jenis": [(nama, k.nilai(x) or 0, "{} dari {}".format(*k.jumlah(x))
                           if k.jumlah(x)[1] else "belum dicoba") for x, nama in jenis.items()],
                "terlemah": jenis.get(lemah, ""),
                "kesalahan": [(soal.KESALAHAN.get(x, x), n) for x, n in sering]}

    def ubah_setelan(self, kunci, nilai):
        """Berkasnya hanya ditulis jika pilihannya memang berubah."""
        k = self.kemajuan
        if k.setelan(kunci, kunci not in BAWAAN_MATI) != nilai:
            k.ubah_setelan(kunci, nilai)

    def tutup(self):
        """Membuang jendelanya. Kemajuan dibaca lagi dari berkas saat dibuka nanti."""
        if self.jendela is not None:
            self.jendela.hide()
            self.jendela.deleteLater()
            self.jendela = None

    def buka(self):
        if self.jendela is None:
            self.jendela = self.pemuat.ambil(f"{self.awalan}tampilan").Aplikasi(self.berkas)
        return self.jendela

    def _bagian(self):
        """[(kunci, nama, penjelasan)] bagian panel yang bisa ditunjuk."""
        ambil = self.pemuat.ambil
        modul = ambil(f"{self.awalan}pelajaran") if self.awalan else ambil("bantuan")
        return [(k, nama, isi) for k, (nama, isi) in modul.BAGIAN.items()]

    # Modul yang namanya tidak diawali awalan alatnya. CD800a memakai kasus multimeter analog.
    MODUL = {("multimeter", "lembar"): "mm_lembar", ("osiloskop", "lembar"): "osi_lembar",
             ("digital", "kasus"): "kasus"}

    def _daftar(self, apa):
        """Semua kasus atau lembar kerja alat ini."""
        nama = self.MODUL.get((self.pemuat.awalan, apa), f"{self.awalan}{apa}")
        return self.pemuat.ambil(nama).DAFTAR if nama in self.pemuat.nama else ()

    def materi(self):
        """[(jenis, kunci, judul, isi, nomor)] untuk pencarian."""
        hasil = [("pelajaran", p.kunci, p.judul, p.materi, i)
                 for i, p in enumerate(self.pelajaran, 1)]
        hasil += [("tugas", t.kunci, t.judul, t.uraian, 0) for t in self._bahan()[1] or ()]
        hasil += [("kasus", k.kunci, k.judul, k.cerita, 0) for k in self._daftar("kasus")]
        hasil += [("lembar", x.kunci, x.judul, x.tujuan, 0) for x in self._daftar("lembar")]
        return hasil + [("bagian", k, nama[0].upper() + nama[1:], isi, 0)
                        for k, nama, isi in self._bagian()]

    def buka_materi(self, jenis, kunci):
        """Membuka satu hasil pencarian. Jendelanya sudah tampil."""
        w = self.buka()
        if jenis == "pelajaran":
            w.pilih(self.halaman_pelajaran)
            w.halaman[self.halaman_pelajaran].buka(
                next(p for p in self.pelajaran if p.kunci == kunci))
        elif jenis == "tugas":
            w.pilih("praktik")
            w.halaman["praktik"].buka(kunci)
        elif jenis == "kasus":
            w.pilih("kasus")
            w.halaman["kasus"].mulai(next(k for k in self._daftar("kasus") if k.kunci == kunci))
        elif jenis == "lembar":
            w.pilih("lembar")
            w.halaman["lembar"].buka(next(x for x in self._daftar("lembar") if x.kunci == kunci))
        else:                                # ditunjuk beberapa saat di halaman Coba bebas
            w.pilih("bebas")
            w.alat.tunjuk = kunci
            w.alat.update()
            QTimer.singleShot(LAMA_TUNJUK, lambda: self._lepas_tunjuk(w, kunci))

    @staticmethod
    def _lepas_tunjuk(w, kunci):
        if w.kunci == "bebas" and w.alat.tunjuk == kunci:
            w.alat.tunjuk = None
            w.alat.update()

    def lanjutkan(self):
        """Membuka pelajaran pertama yang belum lulus."""
        w = self.buka()
        w.pilih(self.halaman_pelajaran)
        belum = next((p for p in self.pelajaran if not w.kemajuan.lulus(p.kunci)), None)
        if belum:
            w.halaman[self.halaman_pelajaran].buka(belum)


class AlatMultimeter(Alat):
    HALAMAN = "halaman_belajar", "Kenali"

    def _bagian(self):
        modul, kelas = self.HALAMAN
        k = getattr(self.pemuat.ambil(modul), kelas)
        return [(b, isi[0], k.KETERANGAN[b]) for b, isi in k.BAGIAN.items()]


class AlatDigital(AlatMultimeter):
    """CD800a memakai kerangka multimeter analog, dengan soal dan kategorinya sendiri."""
    HALAMAN = "cd_halaman", "KenaliCd"

    def _buat_kemajuan(self):
        return self.pemuat.ambil("cd_soal").KemajuanCd(self.berkas)

    def _bahan(self):
        soal = self.pemuat.ambil("cd_soal")
        return soal, None, soal.KATEGORI


class AlatLab(Alat):
    """Meja lab tidak punya pelajaran dan latihan harian, melainkan proyek."""

    @property
    def pelajaran(self):
        return self.pemuat.ambil("proyek").DAFTAR

    def _buat_kemajuan(self):
        return self.pemuat.ambil("kemajuan_lab").KemajuanLab(self.berkas)

    def materi(self):
        ambil = self.pemuat.ambil
        return ([("proyek", p.kunci, p.judul, p.tujuan, 0) for p in self.pelajaran]
                + [("kasus", k.kunci, k.judul, k.uraian, 0) for k in ambil("kasus_lab").DAFTAR]
                + [("lembar", x.kunci, x.judul, x.tujuan, 0) for x in ambil("lembar").DAFTAR])

    def buka_materi(self, jenis, kunci):
        daftar = {"proyek": self.pelajaran, "kasus": self.pemuat.ambil("kasus_lab").DAFTAR,
                  "lembar": self.pemuat.ambil("lembar").DAFTAR}[jenis]
        isi, w = next(x for x in daftar if x.kunci == kunci), self.buka()
        w.pilih(jenis)
        (w.sekarang.buka if jenis == "lembar" else w.sekarang.mulai)(isi)

    def hasil(self):
        k = self.kemajuan
        selesai = [p.kunci in k.data["proyek"] for p in self.pelajaran]
        lembar = [(x.judul, k.data["lembar"].get(x.kunci, {}).get("lengkap", False))
                  for x in self.pemuat.ambil("lembar").DAFTAR]
        kasus = [(f"Kasus: {kecil(x.judul)}", k.jumlah_latihan(x.kunci)[0] > 0)
                 for x in self.pemuat.ambil("kasus_lab").DAFTAR]
        return {"lulus": sum(selesai), "semua": len(selesai), "soal": k.jumlah_soal(),
                "tugas": (sum(ya for _, ya in lembar), len(lembar)),
                "ujian": [], "terakhir": k.terakhir(), "ada": k.ada_hasil(), "terlemah": "",
                "jenis": [(judul, ya, "selesai" if ya else "belum")
                          for judul, ya in [*((p.judul, y) for p, y in zip(
                              self.pelajaran, selesai)), *kasus, *lembar]], "kesalahan": []}

    def ringkas(self):
        k = self.kemajuan
        belum = [p for p in self.pelajaran if p.kunci not in k.data["proyek"]]
        kasus = self.pemuat.ambil("kasus_lab").DAFTAR
        sisa = [x for x in kasus if not k.jumlah_latihan(x.kunci)[0]]
        return {"lulus": len(self.pelajaran) - len(belum), "semua": len(self.pelajaran),
                "isi": [(p.judul, p not in belum, True) for p in self.pelajaran],
                "kasus": kecil(sisa[0].judul) if sisa else "",       # yang belum ditemukan
                "kasus_selesai": (len(kasus) - len(sisa), len(kasus)),
                "apa": "proyek selesai", "berikut": belum[0].judul if belum else "",
                "harian": None, "runtun": 0, "ulang": 0, "per_hari": k.per_hari()}

    def lanjutkan(self):
        """Proyek dulu, lalu kasus yang belum ditemukan."""
        r = self.ringkas()
        self.buka().pilih("proyek" if r["berikut"] or not r["kasus"] else "kasus")


class Jendela(QWidget):
    def __init__(self, data=None):
        super().__init__()
        self.setWindowTitle("Belajar Alat Ukur")
        kode = folder_kode()
        self.data = data = Path(data) if data else folder_data()
        self.pencatat = Pencatat(data, self._tempat)
        self.pencatat.tercatat.connect(self._ada_galat)

        def berkas(folder, nama):
            return (data / folder if (data / folder).is_dir() else data) / nama

        self.alat = {
            # Modul yang tidak ada di folder pertamanya dipinjam dari folder berikutnya. Kedua
            # multimeter meminjam halaman lembar kerjanya dari osiloskop.
            "multimeter": AlatMultimeter("multimeter", (kode["multimeter"], kode["osiloskop"]),
                                         berkas("Multimeter", "kemajuan.json"), "belajar"),
            "digital": AlatDigital("digital", (kode["digital"], kode["multimeter"],
                                               kode["osiloskop"]),
                                   berkas("MultimeterDigital", "digital.json"), "belajar", "cd_"),
            # LCR meter, logic analyzer, pembangkit, dan catu daya memakai ulang kode osiloskop.
            "lcr": Alat("lcr", (kode["lcr"], kode["osiloskop"]),
                        berkas("LcrMeter", "lcr.json"), "pelajaran", "lcr_"),
            "osiloskop": Alat("osiloskop", kode["osiloskop"],
                              berkas("Osiloskop", "osiloskop.json"), "pelajaran"),
            "logika": Alat("logika", (kode["logika"], kode["osiloskop"]),
                           berkas("LogicAnalyzer", "logika.json"), "pelajaran", "la_"),
            "pembangkit": Alat("pembangkit", (kode["pembangkit"], kode["osiloskop"]),
                               berkas("Pembangkit", "pembangkit.json"), "pelajaran", "sfg_"),
            "catudaya": Alat("catudaya", (kode["catudaya"], kode["osiloskop"]),
                             berkas("CatuDaya", "catudaya.json"), "pelajaran", "psu_"),
            "lab": AlatLab("lab", tuple(kode[k] for k in FOLDER_LAB), berkas("Lab", "lab.json"),
                           "proyek", "lab_"),
        }
        self.beranda = Beranda([(k, nama, jenis, self.alat[k].ringkas)
                                for k, nama, jenis in DAFTAR_ALAT])
        self.beranda.buka.connect(self._dari_beranda)
        self.beranda.pelajaran.connect(self._pelajaran_beranda)
        self.beranda.tawaran.folder.connect(self._pilih_folder_lama)
        self.beranda.tawaran.cadangan.connect(self._pilih_cadangan_lama)
        self.beranda.tawaran.baru.connect(self._tutup_tawaran)
        self._potret = []                    # alat yang gambarnya belum ada
        for kunci, _, _ in DAFTAR_ALAT:
            citra = potret.siap(kunci)
            if citra is None:
                self._potret.append(kunci)
            else:
                self.beranda.atur_gambar(kunci, citra)
        self.setelan = Setelan([(k, nama, self.alat[k].ikon(48)) for k, nama, _ in DAFTAR_ALAT])
        self.setelan.hasil.ulang.connect(self._pilih_ulang)
        self.setelan.tema.connect(self.pilih_tema)
        self.setelan.saklar.connect(self.atur_saklar)
        self.setelan.bahasa.connect(self.pilih_bahasa)
        self.setelan.ukuran.connect(self.atur_ukuran)
        self.setelan.simpan_cadangan.connect(self._pilih_simpan)
        self.setelan.pulihkan_cadangan.connect(self._pilih_pulihkan)
        self.setelan.simpan_catatan.connect(self._pilih_catatan)
        self.setelan.buka_folder.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.data))))
        self.tumpukan = QStackedWidget()
        for w in (self.beranda, self.setelan):
            self.tumpukan.addWidget(w)
        rel = QWidget(objectName="rel")
        rel.setAttribute(Qt.WA_StyledBackground)
        rel.setStyleSheet(GAYA)
        rel.setFixedWidth(LEBAR_REL)
        rel.setMinimumHeight(12 * TOMBOL_RAPAT[0] + 11 * TOMBOL_RAPAT[1] + 12)
        isi = QVBoxLayout(rel)
        isi.setContentsMargins(5, 12, 5, 12)
        isi.setSpacing(8)
        self._isi_rel, self._rapat = isi, False
        self.grup, self.tombol = QButtonGroup(self), {}
        for kunci, nama, ikon in (("beranda", "Beranda", _ikon_rumah()),
                                  *((k, n, self.alat[k].ikon(64)) for k, n, _ in DAFTAR_ALAT),
                                  ("setelan", "Setelan", _ikon_gir(64))):
            if kunci == "setelan":
                isi.addStretch()
                self.tombol_cari = QToolButton(toolTip="Cari materi (Ctrl+K)")
                self.tombol_cari.setIcon(QIcon(_ikon_kaca()))
                self.tombol_cari.setIconSize(QSize(26, 26))
                self.tombol_cari.setFixedSize(40, 40)
                self.tombol_cari.setCursor(Qt.PointingHandCursor)
                self.tombol_cari.clicked.connect(lambda _: self.cari.buka())
                isi.addWidget(self.tombol_cari)
            t = QToolButton(toolTip=nama, checkable=True)
            t.setIcon(QIcon(ikon))
            t.setIconSize(QSize(30, 30))
            t.setFixedSize(40, 40)
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, k=kunci: self.pilih(k))
            self.grup.addButton(t)
            self.tombol[kunci] = t
            isi.addWidget(t)
        self.tombol_tema = QToolButton(toolTip="Tema gelap atau terang")
        self.tombol_tema.setIconSize(QSize(26, 26))
        self.tombol_tema.setFixedSize(40, 40)
        self.tombol_tema.setCursor(Qt.PointingHandCursor)
        self.tombol_tema.clicked.connect(lambda _: self.atur_tema(not self.gelap))
        isi.addWidget(self.tombol_tema)
        baris = QHBoxLayout(self)
        baris.setContentsMargins(0, 0, 0, 0)
        baris.setSpacing(0)
        baris.addWidget(rel)
        baris.addWidget(self.tumpukan, 1)
        self.kabar = QLabel(self, objectName="kabar")
        self.kabar.setStyleSheet(GAYA)
        self.kabar.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.kabar.hide()
        self._materi = None
        self.cari = KotakCari(self, self._daftar_materi, {k: n for k, n, _ in DAFTAR_ALAT},
                              {k: a.ikon(60) for k, a in self.alat.items()})
        self.cari.dipilih.connect(self.buka_temuan)
        for pintas in ("Ctrl+K", "Ctrl+F"):
            QShortcut(QKeySequence(pintas), self, self.cari.buka)
        self.tema = self.alat["osiloskop"].pemuat.ambil("tema")
        self.peralihan = self.alat["osiloskop"].pemuat.ambil("peralihan")
        self.gelombang = self._setelan("gelombang", True)
        # Yang mengatur ulang dengan versi 1.0.0 memang ingin mulai dari awal, jadi tidak ditawari.
        self.tawarkan_lama = self._setelan(
            "tawarkan_lama", not any(data.glob(CADANGAN_ULANG)))
        self.atur_peralihan(self._setelan("peralihan", True))
        ikut = self._setelan("ikut_windows", False)
        self.atur_tema(windows_gelap() if ikut else self._setelan("gelap", False), simpan=False)
        self.ikut_windows = ikut
        self.bahasa = terjemah.aktif
        self.atur_ukuran(self._setelan("ukuran", "biasa"), simpan=False)
        self.pilih("beranda")

    def resizeEvent(self, kejadian):
        """Di jendela yang pendek, tombol di rel kiri dirapatkan supaya semuanya tetap terlihat."""
        super().resizeEvent(kejadian)
        rapat = self.height() < TINGGI_RAPAT
        if rapat != self._rapat:
            self._rapat = rapat
            ukuran, jarak = TOMBOL_RAPAT if rapat else (40, 8)
            for t in (*self.tombol.values(), self.tombol_cari, self.tombol_tema):
                t.setFixedSize(40, ukuran)
            self._isi_rel.setSpacing(jarak)
            self._isi_rel.setContentsMargins(5, 6 if rapat else 12, 5, 6 if rapat else 12)

    def showEvent(self, kejadian):
        super().showEvent(kejadian)
        self.pencatat.pantau(self)
        QTimer.singleShot(0, self._pasang_potret)

    def _pasang_potret(self):
        """Gambar alat di beranda, satu per satu supaya jendelanya langsung tampil."""
        if self._potret and self.isVisible():
            kunci = self._potret.pop(0)
            citra = potret.ambil(kunci, self.alat[kunci].pemuat.ambil)
            self.beranda.atur_gambar(kunci, citra)
            QTimer.singleShot(0, self._pasang_potret)

    # --- Bahasa ----------------------------------------------------------

    def pilih_bahasa(self, bahasa):
        """Teksnya diganti saat kodenya dimuat, jadi main.py memuat semuanya dari awal."""
        if bahasa != self.bahasa:
            self.bahasa = bahasa
            self._simpan_setelan()
            QApplication.exit(MUAT_ULANG)

    # --- Ukuran tulisan --------------------------------------------------

    def atur_ukuran(self, ukuran, simpan=True):
        """Berlaku untuk panel semua alat, juga yang baru dibuka nanti."""
        kali = {k: x for k, _, x in UKURAN}
        self.ukuran = ukuran if ukuran in kali else "biasa"
        for a in self.alat.values():
            a.pemuat.ambil("tema").skala = kali[self.ukuran]
            if a.jendela is not None:
                a.jendela.atur_ukuran()
        self.setelan.atur_pilihan(self.bahasa, self.ukuran)
        if simpan:
            self._simpan_setelan()

    # --- Tema ------------------------------------------------------------

    def _setelan(self, kunci, bawaan):
        """Pilihan tampilan yang tersimpan, atau bawaannya jika jenisnya lain."""
        try:
            isi = json.loads((self.data / "tampilan.json").read_text("utf-8"))[kunci]
        except (OSError, ValueError, KeyError, TypeError):
            return bawaan
        return isi if isinstance(isi, type(bawaan)) else bawaan

    def _simpan_setelan(self):
        isi = {"gelap": self.gelap, "ikut_windows": self.ikut_windows,
               "peralihan": self.peralihan.aktif, "gelombang": self.gelombang,
               "tawarkan_lama": self.tawarkan_lama, "bahasa": self.bahasa,
               "ukuran": self.ukuran}
        try:
            (self.data / "tampilan.json").write_text(json.dumps(isi), "utf-8")
        except OSError:
            pass                             # tetap berlaku sampai aplikasi ditutup

    def atur_peralihan(self, nyala):
        """Peralihan halus untuk jendela ini dan semua alat."""
        for a in self.alat.values():
            modul = a.pemuat.ambil("peralihan")
            modul.aktif = modul.awal = nyala
        self.beranda.atur_gerak(self.gelombang, nyala)

    def _nyala(self, kunci):
        """Keadaan satu saklar di halaman Setelan."""
        if kunci in ("peralihan", "gelombang"):
            return self.peralihan.aktif if kunci == "peralihan" else self.gelombang
        alat = PUNYA_ARUS if kunci == "arus" else self.alat
        return all(self.alat[k].kemajuan.setelan(kunci, kunci not in BAWAAN_MATI) for k in alat)

    def atur_saklar(self, kunci, nyala):
        """Suara dan gerak arus berlaku untuk semua alat, juga yang belum dibuka."""
        if kunci in ("peralihan", "gelombang"):
            if kunci == "gelombang":
                self.gelombang = nyala
            self.atur_peralihan(nyala if kunci == "peralihan" else self.peralihan.aktif)
            self._simpan_setelan()
            return
        for k in (PUNYA_ARUS if kunci == "arus" else self.alat):
            a = self.alat[k]
            a.ubah_setelan(kunci, nyala)
            if a.jendela is not None and kunci == "suara":
                a.jendela.atur_suara(nyala)
            elif a.jendela is not None and kunci == "terbuka":
                if a.jendela.kunci in ("belajar", "pelajaran"):
                    a.jendela.sekarang.masuk()          # daftarnya sedang terbuka di belakang
            elif a.jendela is not None:
                a.jendela.alat.arus_terlihat = nyala
                a.jendela.alat.segarkan()

    def pilih_tema(self, pilihan):
        """pilihan: "terang", "gelap", atau "windows"."""
        self.atur_tema(windows_gelap() if pilihan == "windows" else pilihan == "gelap",
                       simpan=False)
        self.ikut_windows = pilihan == "windows"
        self._simpan_setelan()
        self._segarkan_setelan()

    def atur_tema(self, gelap, simpan=True):
        """Tema untuk semua halaman dan alat, juga yang baru dibuka nanti."""
        self.gelap, self.tema.aktif, self.ikut_windows = gelap, gelap, False
        for a in self.alat.values():         # yang belum dibuka langsung memakai tema ini
            a.pemuat.ambil("tema").awal = gelap
        def gaya(teks):                      # ukuran tulisannya tetap, hanya panel alat yang ikut
            return self.tema.gaya(teks, 1.0)

        self.beranda.atur_gaya(gaya, gelap)
        self.setelan.atur_gaya(gaya, gelap)
        self.cari.atur_gaya(gelap)
        self.tombol_tema.setIcon(QIcon(_ikon_matahari() if gelap else _ikon_bulan()))
        for a in self.alat.values():
            if a.jendela is not None:
                a.jendela.atur_tema(gelap)
        if simpan:
            self._simpan_setelan()
            self._segarkan_setelan()

    def _segarkan_setelan(self):
        self.setelan.isi({k: a.hasil() for k, a in self.alat.items()}, self.pencatat.ringkas())
        self.setelan.isi_tampilan(
            "windows" if self.ikut_windows else "gelap" if self.gelap else "terang",
            {kunci: self._nyala(kunci) for kunci, _, _ in SAKLAR})

    # --- Mencari materi --------------------------------------------------

    def _daftar_materi(self):
        """Semua butir yang bisa dicari. Disusun saat pertama kali dipakai."""
        if self._materi is None:
            self._materi = [pencari.butir(k, *x) for k, a in self.alat.items() for x in a.materi()]
        return self._materi

    def buka_temuan(self, t):
        self.pilih(t.alat)
        self.alat[t.alat].buka_materi(t.jenis, t.kunci)

    # --- Berpindah alat --------------------------------------------------

    @property
    def terbuka(self):
        return next(k for k, t in self.tombol.items() if t.isChecked())

    def _tempat(self):
        """Alat dan halaman yang terbuka, untuk catatan galat."""
        kunci = self.terbuka
        w = self.alat[kunci].jendela if kunci in self.alat else None
        return f"{kunci}, {w.kunci}" if w is not None else kunci

    def pilih(self, kunci):
        self.tombol[kunci].setChecked(True)
        if kunci == "beranda":
            self.beranda.segarkan()
            self.beranda.tawarkan(self.tawarkan_lama and not any(
                cadangan.ada_isi(a.kemajuan.data) for a in self.alat.values()))
            self._tampilkan(self.beranda)
            return
        if kunci == "setelan":
            self._segarkan_setelan()
            self._tampilkan(self.setelan)
            return
        baru = self.alat[kunci].jendela is None
        if baru:
            QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            w = self.alat[kunci].buka()
        finally:
            if baru:
                QApplication.restoreOverrideCursor()
        if self.tumpukan.indexOf(w) < 0:
            self.tumpukan.addWidget(w)
            w.tema_diganti.connect(self.atur_tema)
        self._tampilkan(w)

    def _tampilkan(self, w):
        if w is not self.tumpukan.currentWidget():
            self.peralihan.pudarkan(self.tumpukan, lambda: self.tumpukan.setCurrentWidget(w))

    def _dari_beranda(self, kunci, halaman):
        self.pilih(kunci)
        if halaman:
            self.alat[kunci].buka().pilih(halaman)
        else:
            self.alat[kunci].lanjutkan()

    def _pelajaran_beranda(self, kunci, nomor):
        """Garis skala di beranda yang diklik."""
        a = self.alat[kunci]
        self.pilih(kunci)
        a.buka_materi("proyek" if kunci == "lab" else "pelajaran", a.pelajaran[nomor].kunci)

    # --- Cadangan dan catatan masalah ------------------------------------

    @property
    def berkas(self):
        return {k: a.berkas for k, a in self.alat.items()}

    def kabari(self, pesan, lama=7000):
        """Pesan singkat di atas jendela."""
        self.kabar.setText(pesan)
        self.kabar.adjustSize()
        self.kabar.move((self.width() - self.kabar.width()) // 2, 16)
        self.kabar.show()
        self.kabar.raise_()
        QTimer.singleShot(lama, self.kabar.hide)

    def _ada_galat(self):
        self.kabari("Ada masalah yang tercatat. Aplikasinya tetap bisa dipakai. Catatannya ada di "
                    "Setelan.")

    @staticmethod
    def _dokumen(nama):
        return str(Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)) / nama)

    def _pilih_simpan(self):
        nama, _ = QFileDialog.getSaveFileName(
            self, "Simpan cadangan", self._dokumen(f"Kemajuan alat ukur {date.today()}.zip"),
            "Cadangan (*.zip)")
        if nama:
            self.simpan_cadangan(nama)

    def simpan_cadangan(self, nama):
        try:
            jumlah = cadangan.simpan(nama, self.berkas)
        except OSError:
            self.kabari("Cadangannya tidak bisa ditulis di sana. Pilih folder lain.")
            return
        self.kabari(f"Kemajuan {jumlah} alat tersimpan di {Path(nama).name}.")

    def _pilih_pulihkan(self):
        nama, _ = QFileDialog.getOpenFileName(self, "Pilih cadangan", self._dokumen(""),
                                              "Cadangan (*.zip)")
        if not nama:
            return
        try:
            waktu, isi = cadangan.periksa(nama, self.berkas)
        except cadangan.CadanganRusak:
            self.kabari("Berkas itu bukan cadangan aplikasi ini, atau isinya rusak.")
            return
        daftar = ", ".join(n for k, n, _ in DAFTAR_ALAT if k in isi).lower()
        jawab = QMessageBox.question(
            self.setelan, "Pulihkan kemajuan",
            f"Kemajuan {daftar} akan diganti dengan cadangan tanggal {waktu:%d-%m-%Y %H.%M}.\n\n"
            "Kemajuan yang sekarang disimpan dulu ke berkas terpisah. Lanjutkan?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if jawab == QMessageBox.Yes:
            self.pulihkan_cadangan(nama)

    def pulihkan_cadangan(self, nama):
        try:
            lama = cadangan.pulihkan(nama, self.berkas, self.data)
        except cadangan.CadanganRusak:
            self.kabari("Berkas itu bukan cadangan aplikasi ini, atau isinya rusak.")
            return
        except OSError:
            self.kabari("Kemajuannya tidak bisa ditulis. Tutup aplikasi lain yang membukanya.")
            return
        for a in self.alat.values():
            self._tutup(a)
        self.pilih("beranda")
        self.kabari(f"Kemajuan dipulihkan. Yang lama ada di {lama.name}.")

    def _tutup(self, a):
        """Jendela yang terbuka masih memegang kemajuan lama, jadi dibuka lagi dari awal."""
        if a.jendela is not None:
            self.tumpukan.removeWidget(a.jendela)
            a.tutup()

    # --- Kemajuan dari pemasangan sebelumnya ------------------------------

    def _tutup_tawaran(self):
        """Ditawarkan sekali saja, juga setelah aplikasinya dibuka lagi."""
        self.tawarkan_lama = False
        self._simpan_setelan()
        self.beranda.tawarkan(False)

    def _pilih_folder_lama(self):
        nama = QFileDialog.getExistingDirectory(self, "Pilih folder BelajarAlatUkur.exe yang lama",
                                                self._dokumen(""))
        if nama:
            self.salin_lama(nama)

    def _pilih_cadangan_lama(self):
        nama, _ = QFileDialog.getOpenFileName(self, "Pilih cadangan", self._dokumen(""),
                                              "Cadangan (*.zip)")
        if nama:
            self.salin_lama(nama)

    def salin_lama(self, asal):
        """asal: folder aplikasi yang lama, atau berkas cadangan. Yang asli tidak diubah."""
        folder = Path(asal).is_dir()
        try:
            isi = (cadangan.baca_folder(asal, self.berkas, dict(zip(self.alat, FOLDER))) if folder
                   else cadangan.periksa(asal, self.berkas)[1])
        except cadangan.CadanganRusak:
            self.kabari("Kemajuan di folder itu rusak atau tidak bisa dibaca." if folder else
                        "Berkas itu bukan cadangan aplikasi ini, atau isinya rusak.")
            return
        ada = cadangan.berisi(isi, self.berkas)
        if not ada:
            self.kabari(_kenapa_kosong(asal, folder, isi))
            return
        try:
            cadangan.tulis(isi, self.berkas)
        except OSError:
            self.kabari("Kemajuannya tidak bisa ditulis. Tutup aplikasi lain yang membukanya.")
            return
        for a in self.alat.values():
            self._tutup(a)
        self._tutup_tawaran()
        self.pilih("beranda")
        nama = [n.lower() for k, n, _ in DAFTAR_ALAT if k in ada]
        self.kabari(f"Kemajuan {_sebut(nama)} sudah disalin. Yang lama tetap ada di tempatnya.")

    # --- Mengatur ulang pembelajaran -------------------------------------

    def _tanya_ulang(self, nama):
        """(lanjut atau tidak, rakitan dan catatan ikut dihapus atau tidak)"""
        kotak = QMessageBox(QMessageBox.Question, "Atur ulang pembelajaran",
                            f"Pelajaran, latihan, ujian, dan nilai {nama} kembali ke awal.",
                            parent=self.setelan)
        kotak.setInformativeText("Kemajuan yang sekarang disimpan dulu sebagai cadangan, dan bisa "
                                 "dikembalikan lewat Pulihkan.")
        ikut = QCheckBox("Hapus juga rakitan dan catatan saya")
        kotak.setCheckBox(ikut)
        ya = kotak.addButton("Atur ulang", QMessageBox.AcceptRole)
        tidak = kotak.addButton("Batal", QMessageBox.RejectRole)
        kotak.setDefaultButton(tidak)
        kotak.setEscapeButton(tidak)
        kotak.exec_()
        return kotak.clickedButton() is ya, ikut.isChecked()

    def _pilih_ulang(self, kunci):
        """kunci: satu alat, atau "" untuk semuanya."""
        nama = next((n.lower() for k, n, _ in DAFTAR_ALAT if k == kunci), "semua alat")
        lanjut, semua = self._tanya_ulang(nama)
        if lanjut:
            self.atur_ulang([kunci] if kunci else list(self.alat), nama, semua)

    def atur_ulang(self, daftar, nama, semua=False):
        """Tidak ada yang dihapus sebelum cadangannya benar-benar tersimpan."""
        lama = self.data / f"Sebelum diatur ulang {datetime.now():%Y-%m-%d %H.%M.%S}.zip"
        try:
            cadangan.simpan(lama, self.berkas)
        except OSError:
            self.kabari("Cadangannya tidak bisa ditulis, jadi tidak ada yang diatur ulang.")
            return
        self._tutup_tawaran()                # memulai dari awal memang pilihannya sendiri
        gagal = False
        for kunci in daftar:
            a = self.alat[kunci]
            self._tutup(a)
            k = a.kemajuan
            if k.ada_hasil() or semua:
                k.atur_ulang(semua)
                gagal = gagal or k.gagal_simpan
        self._segarkan_setelan()
        self.kabari("Kemajuannya tidak bisa ditulis. Tutup aplikasi lain yang membukanya." if gagal
                    else f"Belajar {nama} dimulai dari awal. Yang lama ada di {lama.name}.")

    def _pilih_catatan(self):
        nama, _ = QFileDialog.getSaveFileName(
            self, "Simpan catatan masalah", self._dokumen("Catatan masalah alat ukur.txt"),
            "Teks (*.txt)")
        if nama:
            self.simpan_catatan(nama)

    def simpan_catatan(self, nama):
        try:
            self.pencatat.simpan(nama)
        except OSError:
            self.kabari("Catatannya tidak bisa ditulis di sana. Pilih folder lain.")
            return
        self.kabari(f"Tersimpan di {Path(nama).name}. Kirim berkas itu jika meminta bantuan.")


def _sebut(nama):
    """"a", "a dan b", atau "a, b, dan c"."""
    return " dan ".join(nama) if len(nama) < 3 else f"{', '.join(nama[:-1])}, dan {nama[-1]}"


def _kenapa_kosong(asal, folder, isi):
    """Penjelasan saat tidak ada kemajuan yang bisa disalin. isi: yang ditemukan di sana."""
    if not folder:
        return "Cadangan itu belum berisi kemajuan."
    if not isi:
        return ("Tidak ada kemajuan di folder itu. Pilih folder tempat BelajarAlatUkur.exe yang "
                "lama.")
    if any(Path(asal).glob(CADANGAN_ULANG)):
        return ("Kemajuan di folder itu sudah diatur ulang. Yang dulu ada di berkas “Sebelum "
                "diatur ulang”, buka lewat Pilih cadangan.")
    return "Kemajuan di folder itu masih kosong."


def windows_gelap():
    """Tema aplikasi yang dipilih di Setelan Windows."""
    nilai = QSettings(r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes"
                      r"\Personalize", QSettings.NativeFormat).value("AppsUseLightTheme", 1)
    return str(nilai) == "0"


def _ikon_gir(ukuran):
    """Roda gigi delapan."""
    peta = QPixmap(ukuran, ukuran)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ukuran / 64, ukuran / 64)
    p.translate(32, 32)
    gir, lubang = QPainterPath(), QPainterPath()
    gir.setFillRule(Qt.WindingFill)
    gir.addEllipse(QPointF(0, 0), 18, 18)
    for i in range(8):
        gigi = QPainterPath()
        gigi.addRoundedRect(QRectF(-5, -26, 10, 14), 2.5, 2.5)
        gir.addPath(QTransform().rotate(45 * i).map(gigi))
    lubang.addEllipse(QPointF(0, 0), 8, 8)
    p.fillPath(gir.simplified().subtracted(lubang), QColor("#dfe7ec"))
    p.end()
    return peta


def _ikon_kosong():
    peta = QPixmap(64, 64)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    return peta, p


def _ikon_bulan():
    peta, p = _ikon_kosong()
    bulan, tutup = QPainterPath(), QPainterPath()
    bulan.addEllipse(12, 10, 42, 42)
    tutup.addEllipse(26, 4, 40, 40)
    p.fillPath(bulan.subtracted(tutup), QColor("#dfe7ec"))
    p.end()
    return peta


def _ikon_matahari():
    peta, p = _ikon_kosong()
    p.setPen(QPen(QColor("#ffd45c"), 5, Qt.SolidLine, Qt.RoundCap))
    for k in range(8):
        a = math.pi / 4 * k
        p.drawLine(QPointF(32 + 20 * math.cos(a), 32 + 20 * math.sin(a)),
                   QPointF(32 + 26 * math.cos(a), 32 + 26 * math.sin(a)))
    p.setBrush(QColor("#ffd45c"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(21, 21, 22, 22)
    p.end()
    return peta


def _ikon_kaca():
    """Kaca pembesar."""
    peta, p = _ikon_kosong()
    p.setPen(QPen(QColor("#dfe7ec"), 6, Qt.SolidLine, Qt.RoundCap))
    p.drawEllipse(12, 12, 28, 28)
    p.drawLine(38, 38, 52, 52)
    p.end()
    return peta


def _ikon_rumah():
    peta = QPixmap(64, 64)
    peta.fill(Qt.transparent)
    p = QPainter(peta)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("white"), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for a, b, c, d in ((10, 32, 32, 12), (32, 12, 54, 32), (17, 30, 17, 53), (47, 30, 47, 53),
                       (17, 53, 47, 53)):
        p.drawLine(a, b, c, d)
    p.end()
    return peta
