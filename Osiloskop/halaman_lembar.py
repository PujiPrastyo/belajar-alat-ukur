"""Halaman lembar kerja satu alat: cetak, ukur dengan alat asli, lalu bandingkan hasilnya."""

from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt
from PyQt5.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

import lembar_alat
import lembar_alat_pdf
import satuan
from halaman import Halaman
from lembar_alat import tulis
from widget import Umpan, label, tombol


class HalamanLembarAlat(Halaman):
    DAFTAR = ()                              # daftar lembar_alat.Lembar
    ALAT = ""                                # nama alatnya di judul lembar cetak

    def _pasang(self, lembar):
        """Contoh di simulator untuk lembar ini, atau untuk daftarnya jika None."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.lembar, self.hasil_ukur, self.kerja = None, None, None
        self.kolom, self.umpan_ukur = {}, {}
        self.daftar = QWidget()
        kolom = QVBoxLayout(self.daftar)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(7)
        kolom.addWidget(label("Lembar kerja alat asli", "judul"))
        kolom.addWidget(label("Cetak lembarnya, ukur dengan alat sungguhan, lalu ketik hasilnya di "
                              "sini. Aplikasi menunjukkan mana yang wajar."))
        self.tombol_lembar = {}
        for x in self.DAFTAR:
            t = QPushButton(objectName="pelajaran", toolTip=x.tujuan)
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, x=x: self.buka(x))
            self.tombol_lembar[x.kunci] = t
            kolom.addWidget(t)
        self.isi.addWidget(self.daftar)
        self.isi.addStretch()
        self._tulis_daftar()

    def _tulis_daftar(self):
        for i, x in enumerate(self.DAFTAR, 1):
            isi = self.kemajuan.data["lembar"].get(x.kunci, {})
            tanda = "✓" if isi.get("lengkap") else "…" if isi else f"{i}."
            self.tombol_lembar[x.kunci].setText(f"{tanda} {x.judul}")

    @property
    def nomor(self):
        return self.DAFTAR.index(self.lembar) + 1

    @property
    def tersimpan(self):
        return self.kemajuan.data["lembar"].get(self.lembar.kunci)

    def masuk(self):
        self._bebaskan()
        self._pasang(self.lembar)
        if self.lembar is None:
            self._tulis_daftar()

    def tutup(self):
        self.lembar = self.hasil_ukur = None
        self._buang_kerja()
        self._tulis_daftar()
        self.daftar.show()
        self._pasang(None)

    def _buang_kerja(self):
        if self.kerja is not None:
            self.isi.removeWidget(self.kerja)
            self.kerja.hide()
            self.kerja.deleteLater()
            self.kerja = None

    # --- Satu lembar -----------------------------------------------------

    def buka(self, x):
        self.lembar, self.hasil_ukur = x, None
        self.daftar.hide()
        self._buang_kerja()
        self._buat_kerja(x)
        self._pasang(x)
        isi = self.tersimpan
        if isi:
            for nama, daftar in (("ukur", x.ukur), ("bahan", x.isian)):
                for b in daftar:
                    if b.kunci in isi[nama]:
                        self.kolom[b.kunci].setText(tulis(isi[nama][b.kunci], b.satuan))
            self.umpan.tampilkan("", f"Hasil {lembar_alat_pdf.tanggal(isi['tanggal'])} masih ada di "
                                     "sini. Tekan Bandingkan untuk melihat penilaiannya.")

    def _baris(self, kolom, b, petunjuk):
        baris = QHBoxLayout()
        baris.setSpacing(8)
        baris.addWidget(label(b.nama), 1)
        self.kolom[b.kunci] = k = QLineEdit(placeholderText=petunjuk)
        k.setAccessibleName(b.nama)
        k.setFixedWidth(112)
        k.returnPressed.connect(self.bandingkan)
        baris.addWidget(k)
        kolom.addLayout(baris)

    def _buat_kerja(self, x):
        self.kerja, self.kolom, self.umpan_ukur = QWidget(), {}, {}
        kolom = QVBoxLayout(self.kerja)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(8)
        kolom.addWidget(label(f"{self.nomor}. {x.judul}", "judul"))
        kolom.addWidget(label(x.tujuan))
        kolom.addWidget(tombol("Simpan PDF untuk dicetak", lambda: self._pilih_pdf(False)))
        if x.kode:
            kolom.addWidget(tombol("Salin program Arduino", self._salin, "kecil"))
        if x.isian:
            kolom.addWidget(label("Barang Anda", "tebal"))
            for i in x.isian:
                self._baris(kolom, i, tulis(i.bawaan, i.satuan))
        kolom.addWidget(label("Hasil ukur alat asli", "tebal"))
        for u in x.ukur:
            self._baris(kolom, u, u.satuan or "angka")
            kolom.addWidget(label(u.cara, "redup"))
            self.umpan_ukur[u.kunci] = p = Umpan()
            kolom.addWidget(p)
        kolom.addWidget(tombol("Bandingkan", self.bandingkan))
        self.umpan = Umpan()
        kolom.addWidget(self.umpan)
        self.tombol_hasil = tombol("Simpan PDF beserta hasilnya", lambda: self._pilih_pdf(True),
                                   "kecil")
        self.tombol_hasil.hide()
        kolom.addWidget(self.tombol_hasil)
        kolom.addWidget(tombol("Kembali ke daftar", self.tutup, "kecil"))
        self.isi.insertWidget(0, self.kerja)

    def _salin(self):
        QApplication.clipboard().setText(self.lembar.kode.strip() + "\n")
        self.umpan.tampilkan("", "Programnya sudah disalin. Tempelkan di Arduino IDE.")

    # --- Membandingkan ---------------------------------------------------

    def _baca(self, daftar):
        """{kunci: angka}, atau None sambil menunjuk kolom yang salah tulis."""
        hasil = {}
        for b in daftar:
            teks = self.kolom[b.kunci].text().strip()
            if not teks:
                continue
            try:
                hasil[b.kunci] = satuan.baca(teks, b.satuan)
            except ValueError:
                contoh = satuan.CONTOH.get(b.satuan, "45")
                self.umpan.tampilkan("", f"{b.nama}: tulis angkanya, misalnya {contoh}.")
                self.kolom[b.kunci].setFocus()
                return None
        return hasil

    def bandingkan(self):
        for p in self.umpan_ukur.values():
            p.tampilkan()
        self.tombol_hasil.hide()
        isian, ukur = self._baca(self.lembar.isian), self._baca(self.lembar.ukur)
        if isian is None or ukur is None:
            return
        if any(v <= 0 for v in isian.values()):
            self.umpan.tampilkan("", "Keterangan barangnya harus lebih besar dari nol.")
            return
        if not ukur:
            self.umpan.tampilkan("", "Isi sedikitnya satu hasil ukur dulu.")
            return
        self.hasil_ukur = h = lembar_alat.bandingkan(self.lembar, isian, ukur)
        for x in h:
            batas = "" if x.wajar is None else (
                f"Wajar {tulis(x.wajar[1], x.ukur.satuan)} sampai {tulis(x.wajar[2], x.ukur.satuan)}. ")
            self.umpan_ukur[x.ukur.kunci].tampilkan(x.status, (batas + x.pesan).strip())
        baru = lembar_alat.simpanan(self.lembar, isian, ukur, h)
        if self.tersimpan != baru:
            self.kemajuan.data["lembar"][self.lembar.kunci] = baru
            self.kemajuan.hitung_hari()
            self.kemajuan._simpan()
        kurang = len(self.lembar.ukur) - len(ukur)
        if lembar_alat.status(h) == "tepat":
            self.umpan.tampilkan("tepat", f"Sejauh ini wajar. Masih ada {kurang} yang belum diukur."
                                 if kurang else f"Semuanya wajar. {self.lembar.arti}")
        else:
            self.umpan.tampilkan(lembar_alat.status(h), "Periksa yang ditandai di atas.")
        self.tombol_hasil.show()

    # --- PDF -------------------------------------------------------------

    def _pilih_pdf(self, berisi):
        folder = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        nama = f"{'Hasil' if berisi else 'Lembar'} {self.ALAT} {self.nomor} {self.lembar.judul}.pdf"
        berkas, _ = QFileDialog.getSaveFileName(self, "Simpan lembar kerja", str(Path(folder) / nama),
                                                "PDF (*.pdf)")
        if berkas:
            self.simpan_pdf(berkas, berisi)

    def simpan_pdf(self, berkas, berisi=False):
        try:
            lembar_alat_pdf.simpan(berkas, self.ALAT, self.nomor, self.lembar, *(
                (self.tersimpan, self.hasil_ukur) if berisi else ()))
        except OSError:
            self.umpan.tampilkan("salah", "PDF-nya tidak bisa ditulis di sana. Mungkin berkasnya "
                                          "sedang "
                                          "dibuka di aplikasi lain.")
            return
        self.umpan.tampilkan("", f"Tersimpan: {Path(berkas).name}.")


class HalamanLembarMisi(HalamanLembarAlat):
    """Lembar yang contohnya diambil dari misi alat yang sama."""
    MISI = ()
    CONTOH = {}                              # {kunci lembar: kunci misi}

    def _pasang(self, lembar):
        kunci = self.CONTOH[(lembar or self.DAFTAR[0]).kunci]
        a = self.alat
        sumber, tempat = next(m for m in self.MISI if m.kunci == kunci).contoh(a.o)
        a.ganti_sumber(sumber)
        a.pasang(0, tempat)
        a.pasang(1, None)
        a.segarkan()
