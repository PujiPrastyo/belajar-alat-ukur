"""Halaman yang berhubungan dengan osiloskop asli: rekaman, catatan, dan pencocokan."""

import os
import shutil
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QDesktopServices, QPixmap
from PyQt5.QtWidgets import (QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QVBoxLayout, QWidget)

import cocok
import misi
import osi_lembar
import rekaman
import satuan
from halaman import Halaman
from halaman_lembar import HalamanLembarMisi
from osilo import VOLT_DIV, WAKTU_DIV
from widget import Umpan, label, tombol

TERBESAR = 30_000_000         # byte, batas berkas CSV


def _terdekat(daftar, x):
    return min(range(len(daftar)), key=lambda i: abs(daftar[i] - x))


# --- Rekaman alat asli ---------------------------------------------------

class HalamanRekaman(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.sumber, self.kanal, self.nama = None, [], ""
        self.isi.addWidget(label("Rekaman alat asli", "judul"))
        self.isi.addWidget(label(
            "Di GDS-1022, simpan gelombangnya ke kartu SD: Save/Recall → Save Waveform, atau Save "
            "All. Pindahkan kartunya ke komputer, lalu buka berkas CSV-nya di sini."))
        self.isi.addWidget(tombol("Buka berkas CSV…", self._pilih))
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.kurang = QWidget()
        kisi = QGridLayout(self.kurang)
        kisi.setContentsMargins(0, 0, 0, 0)
        kisi.setSpacing(6)
        self.volt, self.waktu = QLineEdit(), QLineEdit()
        self.label_volt, self.label_waktu = label("VOLTS/DIV"), label("TIME/DIV")
        for i, (nama, kolom) in enumerate(((self.label_volt, self.volt),
                                           (self.label_waktu, self.waktu))):
            kisi.addWidget(nama, i, 0)
            kisi.addWidget(kolom, i, 1)
            kolom.returnPressed.connect(self._lengkapi)
        kisi.addWidget(tombol("Pakai angka ini", self._lengkapi, "kecil"), 2, 0, 1, 2)
        self.isi.addWidget(self.kurang)
        self.hasil_ukur, self.catatan = label(nama="tebal"), label(nama="redup")
        self.isi.addWidget(self.hasil_ukur)
        self.isi.addWidget(self.catatan)
        self.isi.addStretch()
        self.kurang.hide()

    def masuk(self):
        self._bebaskan()
        if self.sumber is not None:
            self._pasang()
        else:
            self.alat.segarkan()

    def _pilih(self):
        awal = self.kemajuan.setelan("folder_csv", "") or str(self.alat.kartu)
        berkas, _ = QFileDialog.getOpenFileName(self, "Buka rekaman", awal,
                                                "Rekaman (*.csv *.CSV);;Semua berkas (*)")
        if berkas:
            self.kemajuan.ubah_setelan("folder_csv", str(Path(berkas).parent))
            self.buka(berkas)

    def buka(self, berkas):
        berkas = Path(berkas)
        self.kurang.hide()
        self.hasil_ukur.clear()
        self.catatan.clear()
        self.sumber = None
        try:
            if berkas.stat().st_size > TERBESAR:
                raise rekaman.CsvSalah("Berkasnya terlalu besar untuk sebuah rekaman osiloskop.")
            self.kanal = rekaman.baca(berkas.read_text(encoding="utf-8-sig", errors="replace"))
        except rekaman.CsvSalah as e:
            self.umpan.tampilkan("salah", str(e))
            return
        except OSError:
            self.umpan.tampilkan("salah", "Berkasnya tidak bisa dibuka.")
            return
        self.nama = berkas.name
        belum = rekaman.kurang(self.kanal)
        if belum:
            self.umpan.tampilkan("", "Skalanya tidak tertulis di berkas ini. Isi seperti yang "
                                     "terlihat di layar alat saat menyimpannya.")
            for nama, w in (("volt", (self.label_volt, self.volt)),
                            ("waktu", (self.label_waktu, self.waktu))):
                for x in w:
                    x.setVisible(nama in belum)
            self.volt.clear()
            self.waktu.clear()
            self.kurang.show()
            return
        self._siap()

    def _lengkapi(self):
        angka = {}
        for nama, kolom, satu, contoh in (("volt", self.volt, "V", "2 V atau 500 mV"),
                                          ("waktu", self.waktu, "s", "250 us")):
            if nama not in rekaman.kurang(self.kanal):
                continue
            try:
                angka[nama] = satuan.baca(kolom.text(), satu)
                if angka[nama] <= 0:
                    raise ValueError
            except ValueError:
                self.umpan.tampilkan("", f"Tulis skalanya, misalnya {contoh}.")
                return
        rekaman.isi_kurang(self.kanal, angka.get("volt"), angka.get("waktu"))
        self.kurang.hide()
        self._siap()

    def _siap(self):
        self.sumber = rekaman.Rekaman(self.nama, self.kanal)
        self.umpan.tampilkan("tepat", f"{self.nama} terbuka: {len(self.kanal[0].volt)} titik. "
                                      "Ukur seperti biasa dengan kenop dan tombolnya.")
        self.hasil_ukur.setText("\n".join(self.sumber.ringkas(i) for i in range(len(self.kanal))))
        catatan = dict.fromkeys(c for k in self.kanal for c in k.catatan)
        self.catatan.setText("\n".join((*catatan, "Bandingkan dengan angka Measure di alat Anda. "
                                        "Jika berbeda, simpan berkasnya sebagai contoh perbaikan.")))
        self._pasang()

    def _pasang(self):
        a, o = self.alat, self.alat.o
        for i in (0, 1):
            a.pasang(i, None, langsung=True)
        a.ganti_sumber(self.sumber)
        o.awal()
        for i, k in enumerate(o.kanal):
            k.redam, k.probe, k.komp, k.nyala = 10, 10, 0.0, i < len(self.kanal)
            if k.nyala:
                a.pasang(i, i, langsung=True)
        o.pesan = ""
        o.autoset()
        if o.pesan:
            o.pesan = ""
            for k, d in zip(o.kanal, self.kanal):
                puncak = max(map(abs, d.volt)) or 1.0
                k.i_volt = _terdekat(VOLT_DIV, puncak / 3 / k.probe)
        k = self.kanal[0]
        # Skala waktu mengikuti yang tertulis di berkas, jika ada.
        lama = k.waktu_div or len(k.volt) * k.dt / 10
        if k.waktu_div or not self.sumber.frekuensi(0):
            o.i_waktu = _terdekat(WAKTU_DIV, lama)
        o._ubah()
        a.segarkan()


# --- Buku catatan --------------------------------------------------------

class HalamanCatatan(Halaman):
    KOLOM = (("volt", "VOLTS/DIV", "V"), ("tinggi", "Tinggi (kotak)", "div"),
             ("waktu", "TIME/DIV", "s"), ("lebar", "Periode (kotak)", "div"))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.foto = None
        self.isi.addWidget(label("Catatan pengukuran", "judul"))
        self.isi.addWidget(label("Catat hasil dari alat asli. Isi skala dan jumlah kotaknya, lalu "
                                 "tegangan dan frekuensinya dihitungkan."))
        self.nama = QLineEdit(placeholderText="Yang diukur, misalnya adaptor 12 V")
        self.isi.addWidget(self.nama)
        kisi = QGridLayout()
        kisi.setSpacing(6)
        self.kolom = {}
        for i, (kunci, nama, _) in enumerate(self.KOLOM):
            w = QLineEdit()
            w.textChanged.connect(lambda _: self._hitung())
            self.kolom[kunci] = w
            tulisan = label(nama, "redup")
            kisi.addWidget(tulisan, i // 2 * 2, i % 2)
            kisi.addWidget(w, i // 2 * 2 + 1, i % 2)
        self.isi.addLayout(kisi)
        self.hitungan = label(nama="tebal")
        self.isi.addWidget(self.hitungan)
        self.tulisan = QLineEdit(placeholderText="Catatan tambahan")
        self.isi.addWidget(self.tulisan)
        baris = QHBoxLayout()
        self.tombol_foto = tombol("Tambah foto…", self._pilih_foto, "kecil")
        baris.addWidget(self.tombol_foto)
        self.isi.addLayout(baris)
        self.isi.addWidget(tombol("Simpan catatan", self._simpan))
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.wadah = QWidget()
        self.daftar = QVBoxLayout(self.wadah)
        self.daftar.setContentsMargins(0, 6, 0, 0)
        self.daftar.setSpacing(8)
        self.isi.addWidget(self.wadah)
        self.isi.addStretch()

    @property
    def folder(self):
        return self.kemajuan.berkas.parent / "catatan_foto"

    def masuk(self):
        self._bebaskan()
        self.alat.segarkan()
        self._tulis_daftar()

    def _angka(self):
        """Isi keempat kolom; None untuk yang kosong. ValueError jika salah tulis."""
        hasil = {}
        for kunci, nama, satu in self.KOLOM:
            isi = self.kolom[kunci].text().strip()
            hasil[kunci] = satuan.baca(isi, satu) if isi else None
            if hasil[kunci] is not None and hasil[kunci] <= 0:
                raise ValueError(nama)
        return hasil

    @staticmethod
    def hasil_teks(x):
        """Vpp dan frekuensi dari skala dan jumlah kotak."""
        bagian = []
        if x["volt"] and x["tinggi"]:
            bagian.append(f"{satuan.tulis(x['volt'] * x['tinggi'], 'V')}pp")
        if x["waktu"] and x["lebar"]:
            t = x["waktu"] * x["lebar"]
            bagian.append(f"{satuan.tulis(t, 's')} per gelombang = {satuan.tulis(1 / t, 'Hz')}")
        return ", ".join(bagian)

    def _hitung(self):
        try:
            self.hitungan.setText(self.hasil_teks(self._angka()))
        except ValueError:
            self.hitungan.setText("Ada angka yang belum terbaca. Contoh: 500 mV, 250 us, 4,2.")

    def _pilih_foto(self):
        berkas, _ = QFileDialog.getOpenFileName(self, "Pilih foto layar", "",
                                                "Gambar (*.jpg *.jpeg *.png *.bmp)")
        if berkas:
            self.pakai_foto(berkas)

    def pakai_foto(self, berkas):
        if QPixmap(str(berkas)).isNull():
            self.umpan.tampilkan("salah", "Berkas itu bukan gambar yang bisa dibuka.")
            return
        self.foto = Path(berkas)
        self.tombol_foto.setText(f"Foto: {self.foto.name}")

    def _simpan(self):
        nama = self.nama.text().strip()
        if not nama:
            self.umpan.tampilkan("", "Tulis dulu apa yang diukur.")
            return
        try:
            angka = self._angka()
        except ValueError:
            self.umpan.tampilkan("", "Betulkan dulu angka yang belum terbaca.")
            return
        saat = datetime.now()
        isi = {"tanggal": saat.strftime("%Y-%m-%d %H:%M"), "nama": nama, **angka,
               "catatan": self.tulisan.text().strip(), "foto": ""}
        if self.foto:
            try:
                self.folder.mkdir(exist_ok=True)
                tujuan = self.folder / f"{saat:%Y%m%d-%H%M%S-%f}{self.foto.suffix.lower()}"
                shutil.copyfile(self.foto, tujuan)
                isi["foto"] = tujuan.name
            except OSError:
                self.umpan.tampilkan("salah", "Fotonya tidak bisa disalin, jadi belum disimpan.")
                return
        self.kemajuan.tambah_catatan(isi)
        self.foto = None
        self.tombol_foto.setText("Tambah foto…")
        for w in (self.nama, self.tulisan, *self.kolom.values()):
            w.clear()
        self.umpan.tampilkan("tepat", "Tersimpan.")
        self._tulis_daftar()

    def _tulis_daftar(self):
        while self.daftar.count():
            w = self.daftar.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        for isi in reversed(self.kemajuan.data["catatan"]):
            self.daftar.addWidget(self._kartu(isi))

    def _kartu(self, isi):
        kartu = QFrame(objectName="spanduk")
        kotak = QVBoxLayout(kartu)
        kotak.setContentsMargins(10, 8, 10, 8)
        kotak.setSpacing(4)
        kotak.addWidget(label(isi["nama"], "tebal"))
        kotak.addWidget(label(isi["tanggal"], "redup"))
        for teks in (self.hasil_teks(isi), isi["catatan"]):
            if teks:
                kotak.addWidget(label(teks))
        baris = QHBoxLayout()
        foto = self.folder / isi["foto"] if isi["foto"] else None
        gambar = QPixmap(str(foto)) if foto else QPixmap()
        if not gambar.isNull():
            w = QLabel()
            w.setPixmap(gambar.scaled(240, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            kotak.addWidget(w)
            baris.addWidget(tombol("Buka foto", lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(foto))), "kecil"))
        baris.addWidget(tombol("Hapus", lambda: self._tanya_hapus(isi), "kecil"))
        kotak.addLayout(baris)
        return kartu

    def _tanya_hapus(self, isi):
        jawab = QMessageBox.question(self, "Hapus catatan",
                                     f"Hapus catatan “{isi['nama']}”? Ini tidak bisa dibatalkan.")
        if jawab == QMessageBox.Yes:
            self.hapus(isi)

    def hapus(self, isi):
        """Menghapus catatan beserta salinan fotonya. Foto aslinya tidak disentuh."""
        self.kemajuan.hapus_catatan(isi)
        if isi["foto"]:
            try:
                os.remove(self.folder / Path(isi["foto"]).name)
            except OSError:
                pass
        self._tulis_daftar()


# --- Mencocokkan simulator dengan alat asli ------------------------------

class HalamanCocok(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.ke = 0
        self.isi.addWidget(label("Cocokkan dengan alat Anda", "judul"))
        self.nomor = label(nama="redup")
        self.nama = label(nama="tebal")
        self.lihat = label()
        self.catatan = QLineEdit(placeholderText="Jika berbeda, tulis bedanya")
        baris = QHBoxLayout()
        baris.addWidget(tombol("Sama", lambda: self._jawab(True)))
        baris.addWidget(tombol("Berbeda", lambda: self._jawab(False)))
        self.umpan = Umpan()
        for w in (self.nomor, self.nama, self.lihat, self.catatan):
            self.isi.addWidget(w)
        self.isi.addLayout(baris)
        self.isi.addWidget(self.umpan)
        pindah = QHBoxLayout()
        pindah.addWidget(tombol("Sebelumnya", lambda: self._pindah(-1), "kecil"))
        pindah.addWidget(tombol("Lewati", lambda: self._pindah(1), "kecil"))
        self.isi.addLayout(pindah)
        self.ringkasan = label()
        self.isi.addWidget(self.ringkasan)
        self.isi.addWidget(tombol("Simpan laporan…", self._pilih_laporan, "kecil"))
        self.isi.addWidget(label("Laporan ini, ditambah foto layar yang berbeda, dipakai untuk "
                                 "menyamakan simulator dengan alat Anda.", "redup"))
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        belum = [i for i, x in enumerate(cocok.DAFTAR)
                 if x.kunci not in self.kemajuan.data["cocok"]]
        self.ke = belum[0] if belum else 0
        self.umpan.tampilkan()
        self._tampilkan()

    def _tampilkan(self):
        x, o = cocok.DAFTAR[self.ke], self.alat.o
        self.nomor.setText(f"Langkah {self.ke + 1} dari {len(cocok.DAFTAR)}")
        self.nama.setText(x.judul)
        urutan = " → ".join(f"F{t + 1}" if isinstance(t, int) else t.replace(" MENU", " MENU ")
                            .strip() for t in x.tombol)
        self.lihat.setText((f"Di alat asli, tekan {urutan}. " if urutan else "")
                           + f"Bandingkan dengan gambar di kiri: {x.lihat}")
        lama = self.kemajuan.data["cocok"].get(x.kunci)
        self.catatan.setText(lama["catatan"] if lama else "")
        o.awal()
        o.menu = ""
        for t in x.tombol:
            if isinstance(t, int):
                o.tekan_f(t)
            elif o.menu != t:
                o.tekan(t)
        self.alat.segarkan()
        data = self.kemajuan.data["cocok"]
        beda = [y.judul for y in cocok.DAFTAR if y.kunci in data and not data[y.kunci]["sama"]]
        self.ringkasan.setText(f"Sudah diperiksa: {len(data)} dari {len(cocok.DAFTAR)}."
                               + (f"\nBerbeda: {', '.join(beda)}." if beda else ""))

    def _jawab(self, sama):
        catatan = self.catatan.text().strip()
        if not sama and not catatan:
            self.umpan.tampilkan("", "Tulis dulu apa yang berbeda.")
            return
        self.kemajuan.catat_cocok(cocok.DAFTAR[self.ke].kunci, sama, "" if sama else catatan)
        self.umpan.tampilkan()
        if len(self.kemajuan.data["cocok"]) == len(cocok.DAFTAR):
            self.umpan.tampilkan("tepat", "Semua langkah sudah diperiksa. Simpan laporannya.")
            self._tampilkan()
        else:
            self._pindah(1)

    def _pindah(self, arah):
        self.ke = (self.ke + arah) % len(cocok.DAFTAR)
        self._tampilkan()

    def _pilih_laporan(self):
        berkas, _ = QFileDialog.getSaveFileName(
            self, "Simpan laporan", str(self.kemajuan.berkas.parent / "Laporan GDS-1022.txt"),
            "Teks (*.txt)")
        if berkas:
            self.simpan_laporan(berkas)

    def simpan_laporan(self, berkas):
        try:
            Path(berkas).write_text(cocok.laporan(self.kemajuan.data["cocok"]), encoding="utf-8")
        except OSError:
            self.umpan.tampilkan("salah", "Laporannya tidak bisa disimpan di sana.")
            return
        self.umpan.tampilkan("tepat", f"Tersimpan: {Path(berkas).name}.")


class HalamanLembar(HalamanLembarMisi):
    DAFTAR, ALAT, MISI = osi_lembar.DAFTAR, "GDS-1022", misi.DAFTAR
    CONTOH = {"uji": "uji", "riak": "riak", "dengung": "sentuh"}
