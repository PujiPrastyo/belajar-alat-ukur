"""Halaman lembar kerja: cetak, ukur dengan alat asli, lalu bandingkan dengan simulasi."""

from datetime import date
from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt
from PyQt5.QtWidgets import (QApplication, QFileDialog, QGridLayout, QHBoxLayout, QLineEdit,
                             QPushButton, QVBoxLayout, QWidget)

import lembar
import lembar_pdf
import satuan
from halaman import Halaman
from lab_halaman import pasang_papan
from osilo import VOLT_DIV
from setelan import siapkan_psu, siapkan_sfg
from skema import GambarSkema
from widget import Umpan, label, tombol

_SATUAN = {"R": "Ω", "C": "F", "Z": "V"}


class HalamanLembar(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.lembar, self.banding = None, None
        self.kolom, self.kolom_bahan, self.umpan_ukur = {}, {}, {}
        self._buat_daftar()
        self.kerja = None
        self.isi.addStretch()
        self._tulis_daftar()

    # --- Daftar ----------------------------------------------------------

    def _buat_daftar(self):
        self.daftar = QWidget()
        kolom = QVBoxLayout(self.daftar)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(7)
        kolom.addWidget(label("Lembar kerja alat asli", "judul"))
        kolom.addWidget(label("Cetak lembarnya, ukur dengan alat sungguhan, lalu ketik hasilnya di "
                              "sini untuk dibandingkan dengan simulasi."))
        self.tombol_lembar = {}
        for x in lembar.DAFTAR:
            t = QPushButton(objectName="pelajaran")
            t.setCursor(Qt.PointingHandCursor)
            t.setToolTip(x.tujuan)
            t.clicked.connect(lambda _, x=x: self.buka(x))
            self.tombol_lembar[x.kunci] = t
            kolom.addWidget(t)
        self.isi.addWidget(self.daftar)

    def _tulis_daftar(self):
        for i, x in enumerate(lembar.DAFTAR, 1):
            isi = self.kemajuan.data["lembar"].get(x.kunci, {})
            tanda = "✓" if isi.get("lengkap") else "…" if isi else f"{i}."
            self.tombol_lembar[x.kunci].setText(f"{tanda} {x.judul}")

    # --- Satu lembar -----------------------------------------------------

    @property
    def nomor(self):
        return lembar.DAFTAR.index(self.lembar) + 1

    @property
    def tersimpan(self):
        return self.kemajuan.data["lembar"].get(self.lembar.kunci)

    def buka(self, x):
        """Rangkaian yang sama juga dipasang di papan simulator, untuk berlatih lebih dulu."""
        self.lembar, self.banding = x, None
        self._pasang(x)
        self.daftar.hide()
        self._buat_kerja(x)
        isi = self.tersimpan
        if isi:
            for kunci, k in self.kolom.items():
                if kunci in isi["ukur"]:
                    u = next(u for u in x.ukur if u.kunci == kunci)
                    k.setText(satuan.tulis(isi["ukur"][kunci], u.satuan, 4))
            for nama, k in self.kolom_bahan.items():
                if nama in isi["bahan"]:
                    k.setText(satuan.tulis(isi["bahan"][nama], self._satuan(nama), 4))
            self.umpan.tampilkan("", f"Hasil {lembar_pdf.tanggal(isi['tanggal'])} masih ada di "
                                     "sini. Tekan Bandingkan untuk melihat selisihnya.")

    def _pasang(self, x):
        m = self.alat
        bentuk, f, besar, offset = x.g
        if x.bergenerator:
            siapkan_sfg(m.sfg, bentuk, f, besar, offset)
        else:
            siapkan_sfg(m.sfg)
        siapkan_psu(m.psu, x.catu, 0.05, keluar=x.catu > 0)
        pasang_papan(m, x.papan(), x.probe if any(x.probe) else ("B2", None),
                     autoset=x.bergenerator)
        if not x.bergenerator:               # tegangan DC: 5 V per kotak, nol dekat bawah layar
            k = m.o.kanal[0]
            k.i_volt, k.posisi = VOLT_DIV.index(0.5), -2.0
            m.segarkan()
        m.lihat("papan")

    def tutup(self):
        self.lembar = self.banding = None
        self._buang_kerja()
        self.daftar.show()
        self._tulis_daftar()

    def _buang_kerja(self):
        if self.kerja is not None:
            self.isi.removeWidget(self.kerja)
            self.kerja.hide()
            self.kerja.deleteLater()
            self.kerja = None

    def _buat_kerja(self, x):
        self._buang_kerja()
        self.kerja = QWidget()
        kolom = QVBoxLayout(self.kerja)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(8)
        kolom.addWidget(label(f"{self.nomor}. {x.judul}", "judul"))
        self.skema = GambarSkema()
        self.skema.tampilkan(x.skema, x.sumber)
        kolom.addWidget(self.skema)
        kolom.addWidget(label(x.tujuan))
        kolom.addWidget(tombol("Simpan PDF untuk dicetak", lambda: self._pilih_pdf(False)))
        kolom.addWidget(label("Hasil ukur alat asli", "tebal"))
        self.kolom, self.umpan_ukur = {}, {}
        for u in x.ukur:
            baris = QHBoxLayout()
            baris.setSpacing(8)
            baris.addWidget(label(u.nama), 1)
            self.kolom[u.kunci] = k = self._isian(u.satuan, u.nama)
            k.setFixedWidth(104)
            baris.addWidget(k)
            kolom.addLayout(baris)
            kolom.addWidget(label(u.cara, "redup"))
            self.umpan_ukur[u.kunci] = p = Umpan()
            kolom.addWidget(p)
        kolom.addWidget(label("Nilai komponennya jika Anda ukur. Boleh dikosongkan.", "redup"))
        kisi = QGridLayout()
        kisi.setHorizontalSpacing(8)
        self.kolom_bahan = {}
        for i, k in enumerate(x.komponen):
            self.kolom_bahan[k.nama] = w = self._isian(self._satuan(k.nama), k.nama)
            w.setPlaceholderText(satuan.tulis(x.isi[k.nomor][2], self._satuan(k.nama)))
            kisi.addWidget(label(k.nama), i // 2, i % 2 * 2)
            kisi.addWidget(w, i // 2, i % 2 * 2 + 1)
            kisi.setColumnStretch(i % 2 * 2 + 1, 1)
        kolom.addLayout(kisi)
        kolom.addWidget(tombol("Bandingkan", self.bandingkan))
        self.umpan = Umpan()
        kolom.addWidget(self.umpan)
        self.tombol_hasil = tombol("Simpan PDF beserta hasilnya", lambda: self._pilih_pdf(True),
                                   "kecil")
        self.tombol_hasil.hide()
        kolom.addWidget(self.tombol_hasil)
        kolom.addWidget(tombol("Kembali ke daftar", self.tutup, "kecil"))
        self.isi.insertWidget(0, self.kerja)

    def _isian(self, satu, nama):
        k = QLineEdit(placeholderText=satu)
        k.setAccessibleName(nama)
        k.returnPressed.connect(self.bandingkan)
        return k

    def _satuan(self, nama):
        k = next(k for k in self.lembar.komponen if k.nama == nama)
        return _SATUAN[self.lembar.isi[k.nomor][0]]

    # --- Membandingkan ---------------------------------------------------

    def _baca(self):
        """(hasil ukur, nilai komponen), atau None sambil menunjuk kolom yang salah tulis."""
        ukur, bahan = {}, {}
        semua = [(k, self.kolom[u.kunci], u.satuan, ukur, u.nama) for u in self.lembar.ukur
                 for k in (u.kunci,)]
        semua += [(n, k, self._satuan(n), bahan, n) for n, k in self.kolom_bahan.items()]
        for kunci, kolom, satu, tujuan, nama in semua:
            if not kolom.text().strip():
                continue
            try:
                x = satuan.baca(kolom.text(), satu)
                if tujuan is bahan and x <= 0:
                    raise ValueError(kolom.text())
            except ValueError:
                self.umpan.tampilkan("", f"{nama}: tulis angka dalam {satu}, misalnya "
                                         f"{_contoh(satu)}.")
                kolom.setFocus()
                return None
            tujuan[kunci] = x
        return ukur, bahan

    def bandingkan(self):
        for p in self.umpan_ukur.values():
            p.tampilkan()
        self.tombol_hasil.hide()
        isi = self._baca()
        if isi is None:
            return
        ukur, bahan = isi
        if not ukur:
            self.umpan.tampilkan("", "Isi sedikitnya satu hasil ukur dulu.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.banding = h = lembar.bandingkan(self.lembar, ukur, bahan)
        finally:
            QApplication.restoreOverrideCursor()
        for x in h.hasil:
            a, b = (satuan.tulis(v, x.ukur.satuan) for v in x.wajar)
            self.umpan_ukur[x.ukur.kunci].tampilkan(
                x.status, f"Simulasi {satuan.tulis(x.seharusnya, x.ukur.satuan)}, wajar {a} sampai "
                          f"{b}. {x.pesan}".rstrip())
        self._simpan(ukur, bahan)
        kurang = len(self.lembar.ukur) - len(ukur)
        if h.status == "tepat":
            self.umpan.tampilkan("tepat", f"{'Sejauh ini cocok' if kurang else 'Semuanya cocok'}. "
                                 + (f"Masih ada {kurang} yang belum diukur." if kurang else
                                    self.lembar.arti))
        elif h.dugaan:
            self.umpan.tampilkan(h.status, "Angka Anda cocok dengan rangkaian yang salah pasang:\n"
                                 + "\n".join(f"• {x}" for x in h.dugaan))
        else:
            self.umpan.tampilkan(h.status, "Periksa yang ditandai di atas. Mulai dari batas ukur, "
                                           "skala yang dibaca, lalu sambungannya.")
        self.tombol_hasil.show()

    def _simpan(self, ukur, bahan):
        baru = {"tanggal": date.today().isoformat(), "ukur": ukur, "bahan": bahan,
                "lengkap": len(ukur) == len(self.lembar.ukur) and self.banding.status != "salah"}
        if self.tersimpan != baru:
            self.kemajuan.data["lembar"][self.lembar.kunci] = baru
            self.kemajuan.hitung_hari()
            self.kemajuan._simpan()

    # --- PDF -------------------------------------------------------------

    def _pilih_pdf(self, berisi):
        folder = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        nama = f"{'Hasil' if berisi else 'Lembar'} {self.nomor} {self.lembar.judul}.pdf"
        berkas, _ = QFileDialog.getSaveFileName(self, "Simpan lembar kerja",
                                                str(Path(folder) / nama), "PDF (*.pdf)")
        if berkas:
            self.simpan_pdf(berkas, berisi)

    def simpan_pdf(self, berkas, berisi=False):
        try:
            lembar_pdf.simpan(berkas, self.nomor, self.lembar, *(
                (self.tersimpan, self.banding) if berisi else ()))
        except OSError:
            self.umpan.tampilkan("salah", "PDF-nya tidak bisa ditulis di sana. Mungkin berkasnya "
                                          "sedang dibuka di aplikasi lain.")
            return
        self.umpan.tampilkan("", f"Tersimpan: {Path(berkas).name}. " + (
            "" if berisi else "Cetak di kertas A4, lalu bawa ke meja kerja Anda."))

    # --- Halaman ---------------------------------------------------------

    def masuk(self):
        self._bebaskan()
        self.alat.lihat("papan")
        if self.lembar is not None:          # papannya mungkin sudah diganti di tab lain
            self._pasang(self.lembar)
        else:
            self._tulis_daftar()


def _contoh(satu):
    return {"V": "6,2 V", "A": "15 mA", "s": "1 ms", "Hz": "1 kHz", "Ω": "985 Ω",
            "F": "98 nF"}[satu]
