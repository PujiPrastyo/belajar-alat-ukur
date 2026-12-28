"""Halaman-halaman di panel kanan. Semuanya memakai satu osiloskop yang sama."""

import random

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QHBoxLayout, QLineEdit, QProgressBar,
                             QVBoxLayout, QWidget)

import harian
import misi
import pelajaran
import rakitan
import satuan
import sinyal
import soal
import tugas
from bantuan import BAGIAN, ISTILAH
from osilo import BELUM_NYALA, VOLT_DIV
from tautan import PETUNJUK, Materi
from widget import Daftar, Umpan, label, tombol


class Halaman(QWidget):
    hasil = pyqtSignal(bool, str)  # benar atau tidak, dan kunci soal atau tugasnya

    def __init__(self, alat, kemajuan):
        super().__init__()
        self.alat, self.kemajuan = alat, kemajuan
        self.isi = QVBoxLayout(self)
        self.isi.setContentsMargins(0, 0, 0, 0)
        self.isi.setSpacing(9)

    def masuk(self):
        """Dipanggil setiap kali halaman ini dibuka."""

    def keluar(self):
        """Dipanggil saat pindah ke halaman lain."""

    def saat_dioperasikan(self):
        """Dipanggil setiap kali pengguna mengubah sesuatu di alat."""

    def saat_catatan(self, teks):
        """Pesan singkat dari alat."""

    def _bebaskan(self):
        """Alat kembali normal: tidak terkunci, tidak ada yang dilarang."""
        a = self.alat
        a.terkunci, a.dilarang, a.mode_kenali, a.tunjuk = False, frozenset(), False, None
        a.meter = None
        a.o.sembunyi, a.o.ext = False, None
        if not getattr(a.o, "siap", True):   # halaman baru dimulai dengan osiloskop menyala
            a.o.nyalakan()
            a.segarkan()

    def _kolom_angka(self, saat_enter):
        baris = QHBoxLayout()
        baris.setContentsMargins(0, 0, 0, 0)
        self.jawaban = QLineEdit(placeholderText="Jawaban Anda")
        self.jawaban.returnPressed.connect(saat_enter)
        self.satuan = label(nama="judul")
        self.satuan.setWordWrap(False)
        baris.addWidget(self.jawaban, 1)
        baris.addWidget(self.satuan)
        return baris

    def _baca_angka(self, satu):
        """Angka jawaban, atau None sambil menampilkan pesannya."""
        try:
            return satuan.baca(self.jawaban.text(), satu)
        except satuan.SatuanSalah:
            self.umpan.tampilkan("", f"Soal ini memakai satuan {satu}.")
        except ValueError:
            contoh = satuan.CONTOH.get(satu, "45")
            self.umpan.tampilkan("", f"Tulis angka, misalnya {contoh}.")
        return None


# --- Pelajaran -----------------------------------------------------------

class HalamanPelajaran(Halaman):
    mulai = pyqtSignal(object)
    DAFTAR, JUDUL = pelajaran.DAFTAR, "Jalur belajar osiloskop"
    ISTILAH = ISTILAH                    # tulisan di materi yang menunjuk ke alatnya

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.terbuka = None
        self.judul = label(nama="judul")
        self.isi.addWidget(self.judul)
        self.daftar = QWidget()
        kotak = QVBoxLayout(self.daftar)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(5)
        self.status = label(nama="redup")
        kotak.addWidget(self.status)
        self.tombol = []
        for p in self.DAFTAR:
            t = tombol("", lambda p=p: self.buka(p), "pelajaran")
            self.tombol.append(t)
            kotak.addWidget(t)
        self.isi.addWidget(self.daftar)
        self.rinci = QWidget()
        kotak = QVBoxLayout(self.rinci)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(12)
        self.materi, self.target = Materi(alat, self.ISTILAH), label(nama="tebal")
        self.petunjuk = label(PETUNJUK, "redup")
        kotak.addWidget(self.materi)
        kotak.addWidget(self.petunjuk)
        kotak.addWidget(self.target)
        kotak.addWidget(tombol("Mulai latihan", lambda: self.mulai.emit(self.terbuka)))
        kotak.addWidget(tombol("Kembali ke daftar", self.masuk, "kecil"))
        self.isi.addWidget(self.rinci)
        self.isi.addStretch()

    def keluar(self):
        self.alat.tunjuk = None
        self.alat.update()

    def boleh(self, i):
        d = self.DAFTAR
        return (self.kemajuan.setelan("terbuka", False) or self.kemajuan.lulus(d[i].kunci)
                or all(self.kemajuan.lulus(p.kunci) for p in d[:i]))

    def masuk(self):
        self._bebaskan()
        self.alat.segarkan()
        d = self.DAFTAR
        lulus = sum(self.kemajuan.lulus(p.kunci) for p in d)
        self.judul.setText(self.JUDUL)
        self.status.setText(
            f"{lulus} dari {len(d)} pelajaran lulus. Semuanya terbuka."
            if self.kemajuan.setelan("terbuka", False) else
            f"{lulus} dari {len(d)} pelajaran lulus. Yang berikutnya terbuka "
            "setelah yang sebelumnya lulus.")
        for i, (p, t) in enumerate(zip(d, self.tombol)):
            sudah, boleh = self.kemajuan.lulus(p.kunci), self.boleh(i)
            t.setText(f"{'✓' if sudah else '➤' if boleh else '○'}  {i + 1}. {p.judul}")
            t.setEnabled(boleh)
        self.rinci.hide()
        self.daftar.show()

    def buka(self, p):
        self.terbuka = p
        self.judul.setText(f"{self.DAFTAR.index(p) + 1}. {p.judul}")
        self.petunjuk.setVisible(self.materi.tulis(p.materi))
        self.target.setText(
            f"Untuk lulus: selesaikan {len(p.pilihan)} tugas." if p.halaman == "praktik"
            else f"Untuk lulus: {p.target} jawaban benar.")
        self.daftar.hide()
        self.rinci.show()


# --- Mengenal panel ------------------------------------------------------

class Kenali(Halaman):
    BAGIAN, PERINTAH = BAGIAN, "Klik bagian ini pada osiloskop:"

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.dicari = None
        self.isi.addWidget(label(self.PERINTAH, "redup"))
        self.judul = label(nama="judul")
        self.umpan = Umpan()
        self.penjelasan = label()
        self.tombol = tombol("Berikutnya", self.soal_baru)
        self.tombol_tunjuk = tombol("Tunjukkan letaknya", self._tunjukkan, "kecil")
        self.hitungan, self.benar, self.banyak = label(nama="redup"), 0, 0
        for w in (self.judul, self.umpan, self.penjelasan, self.tombol, self.tombol_tunjuk,
                  self.hitungan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        alat.bagian.connect(self._diklik)

    def masuk(self):
        self._bebaskan()
        self.alat.mode_kenali = True
        self.soal_baru()

    def keluar(self):
        self.alat.mode_kenali, self.alat.tunjuk = False, None
        self.alat.update()

    def soal_baru(self):
        self.dicari = random.choice([b for b in self.BAGIAN if b != self.dicari])
        self.dijawab = False
        nama = self.BAGIAN[self.dicari][0]
        self.judul.setText(nama[0].upper() + nama[1:])
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.hide()
        self.tombol_tunjuk.show()
        self.alat.tunjuk = None
        self.alat.update()

    def _tunjukkan(self):
        """Yang belum tahu letaknya boleh melihatnya. Tidak dihitung benar atau salah."""
        self.dijawab = True
        self._selesai()

    def _selesai(self):
        self.penjelasan.setText(self.BAGIAN[self.dicari][1])
        self.alat.tunjuk = self.dicari
        self.alat.update()
        self.tombol_tunjuk.hide()
        self.tombol.show()
        self.tombol.setFocus()

    def _diklik(self, bagian):
        if self.dijawab:
            return
        self.dijawab = True
        benar = bagian == self.dicari
        self.benar, self.banyak = self.benar + benar, self.banyak + 1
        self.hitungan.setText(f"Benar: {self.benar} dari {self.banyak}.")
        self.umpan.tampilkan(*(("tepat", "Benar!") if benar else (
            "salah", f"Itu {self.BAGIAN[bagian][0]}. Yang dicari ada di dalam bingkai kuning.")))
        self._selesai()
        self.hasil.emit(benar, self.dicari)


# --- Baca layar ----------------------------------------------------------

class BacaLayar(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.dijawab = None, False
        self.hanya = ()  # jenis soal dari pelajaran yang sedang berjalan
        self.jenis = Daftar()
        for kunci, nama in soal.JENIS.items():
            self.jenis.addItem(nama, kunci)
        self.jenis.addItem("Campuran", "campur")
        self.jenis.activated.connect(lambda _: self._pilih_sendiri())
        self.isi.addWidget(self.jenis)
        self.mudah = QCheckBox("Mudah: tepat di garis kotak", checked=True)
        self.mudah.clicked.connect(lambda _: self.soal_baru())
        self.isi.addWidget(self.mudah)
        self.isi.addSpacing(4)
        self.pertanyaan = label(nama="judul")
        self.isi.addWidget(self.pertanyaan)
        self.isi.addLayout(self._kolom_angka(self._tombol_ditekan))
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan = Umpan()
        self.penjelasan = label()
        for w in (self.tombol, self.umpan, self.penjelasan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        self.isi.addWidget(label("Tahan klik di layar osiloskop untuk memperbesarnya.", "redup"))

    def masuk(self):
        self._bebaskan()
        if self.soal is None:
            self.soal_baru()
        else:
            self._tampilkan()

    def atur_hanya(self, jenis):
        """Membatasi jenis soal untuk sebuah pelajaran. () berarti bebas."""
        self.hanya = jenis
        if jenis:
            self.jenis.setCurrentIndex(self.jenis.findData(jenis[0]))
            self.mudah.setChecked(jenis != ("campur",))
            self.soal = None

    def _pilih_sendiri(self):
        self.hanya = ()
        self.soal_baru()

    def pilih_jenis(self, jenis):
        self.jenis.setCurrentIndex(self.jenis.findData(jenis))
        self._pilih_sendiri()

    def _ambil(self):
        """Soal berikutnya."""
        jenis = random.choice(self.hanya) if self.hanya else self.jenis.currentData()
        return soal.buat(jenis, self.mudah.isChecked())

    def soal_baru(self):
        lama = self.soal
        while self.soal == lama:
            self.soal = self._ambil()
        self.dijawab = False
        self.jawaban.clear()
        self.satuan.setText(self.soal.satuan)
        self.pertanyaan.setText(soal.TANYA[self.soal.jenis])
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Periksa")
        self._tampilkan()

    def _tampilkan(self):
        a = self.alat
        sumber = self.soal.pasang(a.o)
        a.ganti_sumber(sumber)
        a.terkunci = True
        for i in (0, 1):
            a.pasang(i, i if a.o.kanal[i].nyala else None)
            a.o.kanal[i].sambung = (sumber, i)
        a.o.sembunyi = not self.dijawab
        a.segarkan()
        self.jawaban.setFocus()

    def saat_dioperasikan(self):
        pass

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        x = self._baca_angka(self.soal.satuan)
        if x is None:
            return
        h = soal.periksa(self.soal, x)
        self.dijawab = True
        self.kemajuan.catat_baca(self.soal.jenis, h.status == "tepat", h.kesalahan)
        self.kemajuan.catat_ulang(harian.kunci(self.soal), h.status == "tepat")
        self.umpan.tampilkan(h.status, h.pesan)
        self.penjelasan.setText(soal.jelaskan(self.soal))
        self.tombol.setText("Soal berikutnya")
        self.alat.o.sembunyi = False
        self.hasil.emit(h.status == "tepat", self.soal.jenis)


# --- Praktik -------------------------------------------------------------

class Praktik(Halaman):
    MODUL = tugas             # yang berisi DAFTAR dan KUNCI tugas
    SALAH_BACA = "Belum tepat. Hitung lagi kotaknya, lalu kalikan dengan skalanya."

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.tugas, self.selesai, self.tahap = None, False, "setel"
        self.hanya = ()
        self.pilih = Daftar()
        for t in self.MODUL.DAFTAR:
            self.pilih.addItem(t.judul, t.kunci)
        self.pilih.activated.connect(lambda _: self.buka(self.pilih.currentData()))
        self.isi.addWidget(self.pilih)
        self.uraian = label()
        self.cara = label()
        self.tombol_cara = tombol("Tampilkan caranya", self._buka_cara, "kecil")
        self.tanya = label(nama="tebal")
        self.kotak = QWidget()
        self.kotak.setLayout(self._kolom_angka(self._periksa))
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.umpan = Umpan()
        self.setelah = label()
        self.catatan = label(nama="redup")
        self.catatan.hide()
        self.ulang = tombol("Ulangi dari awal", lambda: self.buka(self.tugas.kunci), "kecil")
        for w in (self.uraian, self.tombol_cara, self.cara, self.tanya, self.kotak,
                  self.tombol, self.umpan, self.setelah, self.catatan, self.ulang):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self._tandai()
        kunci = self.tugas.kunci if self.tugas else self.MODUL.DAFTAR[0].kunci
        if self.hanya:
            kunci = next((k for k in self.hanya if not self.kemajuan.selesai(k)), self.hanya[0])
        self.buka(kunci)

    def atur_hanya(self, kunci):
        self.hanya = kunci

    def _tandai(self):
        for i, t in enumerate(self.MODUL.DAFTAR):
            self.pilih.setItemText(i, f"{'✓ ' if self.kemajuan.selesai(t.kunci) else ''}{t.judul}")

    def buka(self, kunci):
        self.tugas = t = self.MODUL.KUNCI[kunci]
        self.pilih.setCurrentIndex(self.pilih.findData(kunci))
        self.selesai, self.tahap = False, "setel"
        self._bebaskan()
        a = self.alat
        sumber, satu, dua = t.siapkan(a.o)
        a.dilarang = frozenset(t.larang)
        a.ganti_sumber(sumber)
        for i, tempat in enumerate((satu, dua)):
            a.pasang(i, tempat, langsung=a.tempat[i] == tempat)
        a.segarkan()
        self.uraian.setText(t.uraian)
        self.cara.setText(t.cara)
        self.cara.hide()
        self.setelah.clear()
        self.tombol_cara.show()
        self.tanya.hide()
        self.kotak.hide()
        self.umpan.tampilkan()
        self.saat_catatan("")
        self.tombol.setText("Periksa")

    def _buka_cara(self):
        self.cara.show()
        self.tombol_cara.hide()

    def saat_catatan(self, teks):
        self.catatan.setText(teks)
        self.catatan.setVisible(bool(teks))

    def saat_dioperasikan(self):
        if not self.selesai and self.tahap == "setel":
            self.umpan.tampilkan()  # setelannya berubah, pesan lama tidak berlaku lagi
            s = self.alat.sumber
            if hasattr(s, "klip") and any(k is not None for k in s.klip):
                status, pesan = s.penjelasan()
                if status == "salah":
                    self.umpan.tampilkan(status, pesan)

    def _tombol_ditekan(self):
        if self.selesai:
            self._berikutnya()
        else:
            self._periksa()

    def _periksa(self):
        t, o = self.tugas, self.alat.o
        kurang = t.cek(o, self.alat.sumber) if getattr(o, "siap", True) else BELUM_NYALA
        if kurang:
            self.umpan.tampilkan("hampir", kurang)
            return
        if t.tanya and self.tahap == "setel":
            self.tahap = "tanya"
            self.umpan.tampilkan("tepat", "Setelannya benar. Sekarang baca hasilnya.")
            self.tanya.setText(t.tanya)
            self.satuan.setText(t.satuan)
            self.tanya.show()
            self.kotak.show()
            self.jawaban.clear()
            self.jawaban.setFocus()
            return
        if t.tanya:
            x = self._baca_angka(t.satuan)
            if x is None:
                return
            benar = t.jawaban(self.alat.sumber)
            if abs(x - benar) > t.toleransi * benar:
                self.umpan.tampilkan("salah", self.SALAH_BACA)
                return
        self.selesai = True
        self.kemajuan.catat("tugas", t.kunci)
        self._tandai()
        self.umpan.tampilkan("tepat", "Tugas selesai!")
        self.setelah.setText(t.setelah)
        self.tombol.setText("Tugas berikutnya")
        self.tombol.setFocus()
        self.hasil.emit(True, t.kunci)

    def _berikutnya(self):
        daftar = list(self.hanya) or [t.kunci for t in self.MODUL.DAFTAR]
        i = daftar.index(self.tugas.kunci) if self.tugas.kunci in daftar else -1
        self.buka(daftar[(i + 1) % len(daftar)])


# --- Coba bebas ----------------------------------------------------------

class Bebas(Halaman):
    BENTUK = (("Sinus", "sinus"), ("Kotak", "kotak"), ("Segitiga", "segitiga"),
              ("Gergaji", "gergaji"))
    KOLOM = (("Frekuensi", "frek", "Hz", 0.1, 25e6), ("Vpp", "vpp", "V", 0.001, 60),
             ("Offset", "offset", "V", -30, 30))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Coba bebas", "judul"))
        self.sumber = Daftar()
        self.buatan = {}
        for kelas in sinyal.SUMBER:
            self.sumber.addItem(kelas.nama, kelas)
        self.sumber.activated.connect(lambda _: self._ganti())
        self.keterangan = label()
        self.isi.addWidget(self.sumber)
        self.isi.addWidget(self.keterangan)

        self.pengatur = QWidget()
        kotak = QVBoxLayout(self.pengatur)
        kotak.setContentsMargins(0, 0, 0, 0)
        kotak.setSpacing(7)
        self.keluaran = Daftar()
        for i in (0, 1):
            self.keluaran.addItem(f"Atur OUT {i + 1}", i)
        self.keluaran.activated.connect(lambda _: self._tampilkan_pengatur())
        self.bentuk = Daftar()
        for nama, kunci in self.BENTUK:
            self.bentuk.addItem(nama, kunci)
        self.bentuk.activated.connect(lambda _: self._terapkan())
        kotak.addWidget(self.keluaran)
        kotak.addWidget(self.bentuk)
        self.kolom = {}
        for nama, kunci, *_ in self.KOLOM:
            baris = QHBoxLayout()
            baris.addWidget(label(nama), 2)
            isian = QLineEdit()
            isian.setAccessibleName(nama)
            isian.editingFinished.connect(self._terapkan)
            baris.addWidget(isian, 3)
            kotak.addLayout(baris)
            self.kolom[kunci] = isian
        self.isi.addWidget(self.pengatur)
        baris = QHBoxLayout()
        for i in (0, 1):
            baris.addWidget(tombol(f"Pasang probe CH{i + 1}", lambda i=i: self._pasang(i),
                                   "kecil"))
        self.isi.addLayout(baris)
        self.sync = QCheckBox("Kabel SYNC ke EXT TRIG")
        self.sync.clicked.connect(lambda _: self._atur_sync())
        self.isi.addWidget(self.sync)
        self.umpan = Umpan()
        self.catatan = label(nama="redup")
        self.isi.addWidget(self.umpan)
        self.isi.addWidget(self.catatan)
        self.isi.addWidget(label("Seret kenop, atau arahkan mouse ke kenop lalu putar rodanya. "
                                 "Tekan Help di panel untuk penjelasan tombol terakhir.", "redup"))
        self.isi.addStretch()
        self.sudah_dibuka = False

    def masuk(self):
        self._bebaskan()
        if not self.sudah_dibuka:
            self.sudah_dibuka = True
            self.alat.o.awal()
            for k in self.alat.o.kanal:
                k.redam, k.probe, k.komp = 10, 10, 0.0
        else:
            self.alat.o.pesan = ""
        self._ganti()

    def _ganti(self):
        kelas = self.sumber.currentData()
        s = self.buatan.setdefault(kelas, kelas())
        self.keterangan.setText(s.keterangan)
        self.pengatur.setVisible(kelas is sinyal.Pembangkit)
        self.alat.ganti_sumber(s)
        for i in (0, 1):
            if self.alat.tempat[i] is None and (i == 0 or self.alat.o.kanal[1].nyala):
                self.alat.pasang(i, i)
        self._tampilkan_pengatur()
        self._atur_sync()
        self.saat_dioperasikan()

    def _atur_sync(self):
        """EXT TRIG menerima gelombang kotak 0-5 V yang sefrekuensi dengan OUT 1."""
        self.alat.o.ext = self.alat.sumber if self.sync.isChecked() else None
        self.alat.o._ubah()
        self.alat.segarkan()

    def _pasang(self, i):
        self.alat.pasang(i, i)
        k = self.alat.o.kanal[i]
        if not k.nyala:
            self.alat.tekan(f"CH{i + 1}")

    def _tampilkan_pengatur(self):
        if self.sumber.currentData() is not sinyal.Pembangkit:
            return
        g = self.alat.sumber.g[self.keluaran.currentData()]
        self.bentuk.setCurrentIndex(self.bentuk.findData(g.bentuk))
        for _, kunci, satu, _, _ in self.KOLOM:
            self.kolom[kunci].setText(satuan.tulis(getattr(g, kunci), satu))

    def _terapkan(self):
        if self.sumber.currentData() is not sinyal.Pembangkit:
            return
        g = self.alat.sumber.g[self.keluaran.currentData()]
        g.bentuk = self.bentuk.currentData()
        for nama, kunci, satu, kecil, besar in self.KOLOM:
            try:
                x = satuan.baca(self.kolom[kunci].text(), satu)
            except ValueError:
                self.umpan.tampilkan("salah", f"{nama} harus berupa angka, misalnya "
                                              f"{'2 kHz' if satu == 'Hz' else '3,3 V'}.")
                return
            setattr(g, kunci, min(max(x, kecil), besar))
        self._tampilkan_pengatur()
        self.alat.o._ubah()
        self.alat.segarkan()
        self.saat_dioperasikan()

    def saat_catatan(self, teks):
        self.catatan.setText(teks)

    def saat_dioperasikan(self):
        """Peringatan untuk kesalahan yang paling sering terjadi."""
        for i, k in enumerate(self.alat.o.kanal):
            if not k.nyala or k.sambung is None:
                continue
            if k.probe != k.redam:
                self.umpan.tampilkan("hampir", f"Probe CH{i + 1} di ×{k.redam}, tetapi menunya "
                                               f"x{k.probe}. Tegangannya akan salah terbaca.")
                return
            lo, hi = k.ujung()
            if max(abs(lo), abs(hi)) / k.probe > 8 * VOLT_DIV[-1]:
                self.umpan.tampilkan("hampir", f"Sinyal CH{i + 1} terlalu besar untuk layar. "
                                               "Pakai probe ×10.")
                return
        self.umpan.tampilkan()


# --- Kemajuan ------------------------------------------------------------

class HalamanKemajuan(Halaman):
    JENIS, KESALAHAN = soal.JENIS, soal.KESALAHAN
    latih = pyqtSignal(str)

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Kemajuan Anda", "judul"))
        self.ringkasan = label()
        self.isi.addWidget(self.ringkasan)
        self.isi.addWidget(label("Batang menunjukkan 20 soal terakhir.", "redup"))
        self.baris = {}
        for kunci, nama in self.JENIS.items():
            atas = QHBoxLayout()
            angka = label(nama="redup")
            angka.setWordWrap(False)
            atas.addWidget(label(nama), 1)
            atas.addWidget(angka)
            batang = QProgressBar(textVisible=False, maximum=100)
            kotak = QVBoxLayout()
            kotak.setSpacing(3)
            kotak.addLayout(atas)
            kotak.addWidget(batang)
            self.isi.addLayout(kotak)
            self.baris[kunci] = (angka, batang)
        self.saran = label(nama="tebal")
        self.isi.addWidget(self.saran)
        self.tombol = tombol("Latih sekarang", lambda: self.latih.emit(self._terlemah))
        self.isi.addWidget(self.tombol)
        self.kesalahan = label()
        self.isi.addWidget(self.kesalahan)
        self.isi.addStretch()
        self.gagal = label("Kemajuan tidak bisa disimpan. Periksa izin tulis folder aplikasi.",
                           "redup")
        self.isi.addWidget(self.gagal)

    def _ringkas(self, k):
        return (
            f"Pelajaran lulus: {len(k.data['pelajaran'])} dari {len(pelajaran.DAFTAR)}.\n"
            f"Tugas praktik selesai: {len(k.data['tugas'])} dari {len(tugas.DAFTAR)}.\n"
            f"Misi alat asli: {len(k.data['misi'])} dari {len(misi.DAFTAR)}.\n"
            f"Tugas merakit: {len(k.data['tantangan'])} dari {len(rakitan.TANTANGAN)}.\n"
            + (f"Nilai ujian terakhir: {k.data['ujian'][-1]['nilai']}.\n" if k.data["ujian"]
               else "")
            + "\n".join((f"{nama}: {k.jumlah_latihan(x)[0]} benar dari {k.jumlah_latihan(x)[1]}."
                         if k.jumlah_latihan(x)[1] else f"{nama}: belum dicoba.")
                        for x, nama in (("klip", "Klip ground"), ("kasus", "Kasus perbaikan"),
                                        ("gabungan", "Meja gabungan"))))

    def masuk(self):
        k = self.kemajuan
        self._bebaskan()
        self.ringkasan.setText(self._ringkas(k))
        for kunci, (angka, batang) in self.baris.items():
            b, j = k.jumlah(kunci)
            angka.setText(f"{b} dari {j}" if j else "belum dicoba")
            batang.setValue(round(100 * (k.nilai(kunci) or 0)))
        self._terlemah = k.terlemah()
        self.saran.setText(f"Paling perlu dilatih: {self.JENIS[self._terlemah]}"
                           if self._terlemah else
                           "Kerjakan sedikitnya 3 soal per jenis untuk melihat saran.")
        self.tombol.setVisible(bool(self._terlemah))
        sering = sorted(k.data["kesalahan"].items(), key=lambda x: -x[1])[:2]
        self.kesalahan.setText("Kesalahan tersering:\n" + "\n".join(
            f"• {self.KESALAHAN.get(x, x)} ({n}×)" for x, n in sering) if sering else "")
        self.gagal.setVisible(k.gagal_simpan)
