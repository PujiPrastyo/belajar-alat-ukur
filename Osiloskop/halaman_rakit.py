"""Halaman papan rakit: memasang komponen sendiri lalu mengukurnya."""

from dataclasses import replace

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QInputDialog, QLineEdit,
                             QMenu, QPushButton, QSlider, QWidget)

import gambar_papan
import satuan
from halaman import Halaman
from osilo import VOLT_DIV, WAKTU_DIV
from rakitan import CONTOH, TANTANGAN
from rangkaian import (BATAS_NILAI, JENIS, KAKI, Bagian, Papan, Rakitan, baca_papan, titik_sah,
                       _rel)
from sinyal import Gelombang
from widget import Daftar, Umpan, label, tombol

PALING_BANYAK = 30
CONTOH_NILAI = {"R": "4,7k", "C": "100n", "Z": "5,1", "V": "10k", "I": "10m"}
# Kaki IC boleh memakai lubang yang sama, misalnya TRIG dan THRES pada 555.
KAKI_BOLEH_SAMA = "UT"
CATU = (("Catu +", "catu", "V", 0, 30), ("Catu −", "catu_n", "V", 0, 30),
        ("Catu S", "catu_s", "V", 0, 30))


def atur_lambat(o, r):
    """Setelan untuk sinyal di bawah 20 Hz, yang tidak dikenali Autoset."""
    o.i_waktu = min(range(len(WAKTU_DIV)), key=lambda i: abs(WAKTU_DIV[i] * r.frek * 4 - 1))
    puncak = max(r.papan.catu, r.papan.catu_s, 1.0)
    for i, k in enumerate(o.kanal):
        k.i_volt = next((n for n, x in enumerate(VOLT_DIV) if x * k.probe * 3.5 >= puncak), 10)
        k.posisi = 0.0 if i == 0 else -3.0
    o._ubah()


class HalamanRakit(Halaman):
    CONTOH, TANTANGAN = CONTOH, TANTANGAN
    KOLOM = (("Frekuensi", "frek", "Hz", 1, 1e5), ("Vpp", "vpp", "V", 0.01, 40),
             ("Offset", "offset", "V", -20, 20))

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.r, self.pilih, self.terpilih = None, [], None
        self.tantangan, self.jejak = None, []
        self.isi.addWidget(label("Rakit rangkaian", "judul"))
        self.mulai = Daftar()
        self.mulai.setMaxVisibleItems(20)
        self.mulai.activated.connect(lambda _: self._buka(self.mulai.currentData()))
        self.uraian = label()
        baris = QHBoxLayout()
        self.jenis = Daftar()
        for kunci, (nama, *_) in JENIS.items():
            self.jenis.addItem(nama, kunci)
        self.jenis.activated.connect(lambda _: self._ganti_jenis())
        self.nilai = QLineEdit()
        self.nilai.setFixedWidth(92)
        self.nilai.editingFinished.connect(self._ganti_nilai)
        baris.addWidget(self.jenis, 1)
        baris.addWidget(self.nilai)
        self.geser = QSlider(Qt.Horizontal, minimum=0, maximum=100)
        self.geser.setAccessibleName("Putaran potensiometer")
        self.geser.setFixedHeight(18)
        self.geser.valueChanged.connect(self._geser_pot)
        self.geser.hide()
        self._pot = QTimer(self, singleShot=True, interval=140)      # hitung setelah berhenti
        self._pot.timeout.connect(self._terapkan_pot)
        self._sebelum = None                 # isi papan sebelum potensiometernya diputar
        self.status = label(nama="redup")
        alur = QHBoxLayout()
        alur.setSpacing(6)
        self.tombol_hapus = tombol("Hapus", self._hapus, "kecil")
        self.tombol_urung = tombol("Urungkan", self._urungkan, "kecil")
        self.tombol_lain = QPushButton("Lainnya  ▾", objectName="kecil")
        self.tombol_lain.setCursor(Qt.PointingHandCursor)
        self.tombol_lain.setMenu(self._buat_menu())
        for t in (self.tombol_hapus, self.tombol_urung, self.tombol_lain):
            alur.addWidget(t)
        self.umpan = Umpan()
        self.tombol = tombol("Periksa", self._periksa)
        self.tombol_petunjuk = tombol("Tampilkan petunjuk", self._petunjuk, "kecil")
        self.petunjuk = label(nama="redup")
        self.isi.addWidget(self.mulai)
        self.isi.addWidget(self.uraian)
        self.isi.addLayout(baris)
        self.isi.addWidget(self.geser)
        self.isi.addWidget(self.status)
        self.isi.addLayout(alur)
        for w in (self.tombol, self.umpan, self.tombol_petunjuk, self.petunjuk):
            self.isi.addWidget(w)
        self._buat_pengatur()
        alat.arus_terlihat = kemajuan.setelan("arus", True)
        self.isi.addStretch()
        alat.papan.connect(self._diklik)
        alat.putar_papan.connect(self._roda)
        alat.letak_berubah.connect(self._digeser)
        self._ganti_jenis()

    # Isi menu Lainnya: (kunci, tulisan, nama fungsinya). None: garis pemisah.
    MENU = (("rapikan", "Rapikan letak komponen", "_rapikan"),
            ("perbesar", "Perbesar papan", "_perbesar"),
            ("arus", "Tampilkan gerak arus", "_ganti_arus"), None,
            ("simpan", "Simpan rakitan…", "_simpan"),
            ("kosong", "Kosongkan papan", "_kosongkan"))

    def _buat_menu(self):
        """Yang jarang dipakai dikumpulkan di sini supaya panelnya tidak perlu digulir."""
        menu, self.aksi = QMenu(self), {}
        for isi in self.MENU:
            if isi is None:
                menu.addSeparator()
                continue
            kunci, tulisan, nama = isi
            self.aksi[kunci] = a = menu.addAction(tulisan)
            a.triggered.connect(lambda _, nama=nama: getattr(self, nama)())
        menu.aboutToShow.connect(self._siapkan_menu)
        return menu

    def _siapkan_menu(self):
        ada = self.r is not None and bool(self.r.papan.bagian)
        self.aksi["rapikan"].setEnabled(ada and any(b.letak for b in self.r.papan.bagian))
        self.aksi["perbesar"].setText("Ukuran semula" if self.alat.lensa.kali > 1 else
                                      "Perbesar papan (Ctrl + roda mouse)")
        self.aksi["arus"].setText("Sembunyikan gerak arus" if self.alat.arus_terlihat else
                                  "Tampilkan gerak arus")
        self.aksi["simpan"].setVisible(self.tantangan is None)
        self.aksi["kosong"].setEnabled(ada)

    def _perbesar(self):
        lensa = self.alat.lensa
        if lensa.kali > 1:
            lensa.semula()
        else:
            lensa.ke(gambar_papan.PAPAN.adjusted(0, 0, -250, 0))

    # --- Letak komponen --------------------------------------------------

    def _digeser(self, sebelum):
        """Komponen baru saja diseret atau diputar di papan."""
        if self.isVisible() and self.r is not None:
            self._terapkan_pot()
            self.jejak.append(sebelum)
            self._tandai()

    def _rapikan(self):
        """Semua letaknya kembali diatur otomatis."""
        daftar = self.r.papan.bagian
        self.jejak.append(list(daftar))
        daftar[:] = [replace(b, letak=None) for b in daftar]
        self._tandai()

    def _buat_pengatur(self):
        """Pembangkit dan catu daya. Tidak bisa diubah saat tantangan."""
        self.pengatur = QWidget()
        kisi = QGridLayout(self.pengatur)
        kisi.setContentsMargins(0, 4, 0, 0)
        kisi.setSpacing(6)
        self.bentuk = Daftar()
        for nama, kunci in (("Sinus", "sinus"), ("Kotak", "kotak"), ("Segitiga", "segitiga"),
                            ("Gergaji", "gergaji")):
            self.bentuk.addItem(nama, kunci)
        self.bentuk.activated.connect(lambda _: self._atur_sumber())
        kisi.addWidget(label("Pembangkit"), 0, 0)
        kisi.addWidget(self.bentuk, 0, 1)
        self.kolom = {}
        for i, (nama, kunci, *_) in enumerate((*self.KOLOM, *CATU), 1):
            self.kolom[kunci] = QLineEdit()
            self.kolom[kunci].editingFinished.connect(self._atur_sumber)
            kisi.addWidget(label(nama), i, 0)
            kisi.addWidget(self.kolom[kunci], i, 1)
        kisi.setColumnStretch(1, 1)
        self.isi.addWidget(self.pengatur)

    # --- Membuka papan ---------------------------------------------------

    def masuk(self):
        self._bebaskan()
        if self.r is None:
            self._isi_daftar()
            self._buka(("contoh", self.CONTOH[0].kunci))
        else:
            tempat = self.tempat
            self.alat.ganti_sumber(self.r)
            for i in (0, 1):
                self.alat.pasang(i, tempat[i], langsung=True)
            self._tandai()

    def keluar(self):
        self._terapkan_pot()
        self.tempat = [t if isinstance(t, int) else None for t in self.alat.tempat]
        self.alat.pilih, self.alat.terpilih = (), None
        for i in (0, 1):
            self.alat.pasang(i, None, langsung=True)

    def _isi_daftar(self):
        kini = self.mulai.currentData()
        self.mulai.clear()
        self.mulai.addItem("Papan kosong", ("kosong", ""))
        for c in self.CONTOH:
            self.mulai.addItem(f"Contoh: {c.judul}", ("contoh", c.kunci))
        for i, t in enumerate(self.TANTANGAN, 1):
            tanda = "✓" if t.kunci in self.kemajuan.data["tantangan"] else "○"
            self.mulai.addItem(f"{tanda} Tugas {i}: {t.judul}", ("tantangan", t.kunci))
        for nama in sorted(self.kemajuan.data["rakitan"]):
            self.mulai.addItem(f"Milik saya: {nama}", ("saya", nama))
        self._pilih_di_daftar(kini)

    def _pilih_di_daftar(self, data):
        for i in range(self.mulai.count()):
            if self.mulai.itemData(i) == data:
                self.mulai.setCurrentIndex(i)

    def _buka(self, data):
        jenis, kunci = data
        self._terapkan_pot()
        self._pilih_di_daftar(data)
        self.tantangan = next((t for t in self.TANTANGAN if jenis == "tantangan" and t.kunci == kunci),
                              None)
        probe = ("GEN", None)
        self.uraian.setText("Pilih komponen, lalu klik dua lubang di papan.")
        if jenis == "contoh":
            c = next(c for c in self.CONTOH if c.kunci == kunci)
            papan, probe = c.papan(), c.probe
            self.uraian.setText(c.uraian)
        elif self.tantangan:
            papan, probe = self.tantangan.papan(kosong=True), (None, "GEN")
            self.uraian.setText(self.tantangan.uraian)
        elif jenis == "saya":
            isi = self.kemajuan.data["rakitan"][kunci]
            try:
                papan = baca_papan(isi)
                probe = [t if t is None or titik_sah(t) or t == "+V" else None
                         for t in isi.get("probe", probe)]
                self.uraian.setText("Rakitan Anda sendiri.")
            except ValueError:
                papan = Papan()
                self.uraian.setText("Rakitan ini tidak bisa dibaca, jadi papannya kosong.")
        else:
            papan = Papan()
        self._pakai(papan, probe)

    def _rakitan(self, papan):
        return Rakitan(papan)

    def _ulang(self):
        self.r.ulang()

    def _pakai(self, papan, probe):
        self.r, self.pilih, self.terpilih, self.jejak = self._rakitan(papan), [], None, []
        a = self.alat
        for i in (0, 1):
            a.pasang(i, None, langsung=True)
        a.ganti_sumber(self.r)
        a.o.awal()
        for i, k in enumerate(a.o.kanal):
            k.redam, k.probe, k.komp = 10, 10, 0.0
            k.nyala = i == 0 or probe[i] is not None
            if probe[i] in self.r.titik:
                a.pasang(i, self.r.titik.index(probe[i]), langsung=True)
        a.o.autoset()
        a.o.pesan = ""
        if self.r.hasil.sendiri and self.r.frek < 20:
            atur_lambat(a.o, self.r)
        self.tombol.setVisible(self.tantangan is not None)
        self.tombol_petunjuk.setVisible(self.tantangan is not None)
        self.petunjuk.clear()
        self.pengatur.setVisible(self.tantangan is None)
        self._tulis_sumber()
        self._setelah_ubah()

    # --- Memasang komponen -----------------------------------------------

    def _ganti_jenis(self):
        """Komponen lain dipilih dari daftar, untuk dipasang berikutnya."""
        self.pilih, self.terpilih = [], None
        jenis = self.jenis.currentData()
        self.nilai.setVisible(bool(JENIS[jenis][1]))
        self.nilai.setText(satuan.tulis(JENIS[jenis][2], JENIS[jenis][1])
                           if JENIS[jenis][1] else "")
        self._tandai()

    def _baca_nilai(self, jenis):
        """Nilai di kolom, atau None sambil menampilkan pesannya."""
        satu = JENIS[jenis][1]
        if not satu:
            return 0.0
        try:
            x = satuan.baca(self.nilai.text(), satu)
        except ValueError:
            x = -1
        bawah, atas = BATAS_NILAI[jenis]
        if bawah * 0.999 <= x <= atas * 1.001:
            return x
        self.umpan.tampilkan("", f"Tulis nilai antara {satuan.tulis(bawah, satu)} dan "
                                 f"{satuan.tulis(atas, satu)}, misalnya {CONTOH_NILAI[jenis]}.")
        return None

    def _ganti_nilai(self):
        """Kolom nilai selesai diubah: berlaku untuk komponen yang ditandai."""
        if self.terpilih is None or not self.isVisible():
            return
        b = self.r.papan.bagian[self.terpilih]
        x = self._baca_nilai(b.jenis)
        if x is not None and abs(x - b.nilai) > 1e-6 * abs(b.nilai):
            self._ubah(lambda daftar: daftar.__setitem__(
                self.terpilih, replace(b, nilai=x)))

    def _diklik(self, x, y):
        if not self.isVisible() or self.r is None:
            return
        lubang = gambar_papan.lubang_di(x, y)
        nomor = None if self.pilih else gambar_papan.bagian_di(self.r.papan, x, y)
        if nomor is not None and lubang not in self.r.papan.bagian[nomor].kaki:
            lubang = None         # lubangnya tertutup badan komponen itu
        if lubang is None:
            self._pilih_bagian(nomor)
            return
        self.terpilih = None
        jenis = self.jenis.currentData()
        if lubang in self.pilih and jenis not in KAKI_BOLEH_SAMA:
            self.pilih.remove(lubang)
            self._tandai()
            return
        self.pilih.append(lubang)
        if len(self.pilih) == JENIS[jenis][3]:
            self._pasang(jenis, tuple(self.pilih))
        self._tandai()

    def _pilih_bagian(self, nomor):
        """Menandai sebuah komponen di papan, atau tidak satu pun."""
        self.pilih, self.terpilih = [], nomor
        if nomor is not None:
            b = self.r.papan.bagian[nomor]
            self.jenis.setCurrentIndex(self.jenis.findData(b.jenis))
            self.nilai.setVisible(bool(JENIS[b.jenis][1]))
            self.nilai.setText(gambar_papan.nilai_teks(b))
        self._tandai()

    def _pasang(self, jenis, kaki):
        self.pilih = []
        x = self._baca_nilai(jenis)
        if x is None:
            return
        if len({_rel(k) for k in kaki}) < (2 if jenis in KAKI_BOLEH_SAMA else len(kaki)):
            self.umpan.tampilkan("", "Lubang di rel yang sama sudah saling terhubung.")
            return
        if len(self.r.papan.bagian) >= PALING_BANYAK:
            self.umpan.tampilkan("", f"Papannya penuh: paling banyak {PALING_BANYAK} komponen.")
            return
        self.alat.bunyi.emit("tempel")
        self._ubah(lambda daftar: daftar.append(Bagian(jenis, kaki, x)))

    def _ubah(self, tindakan):
        """Mengubah isi papan lalu menghitung ulang. Dibatalkan jika hitungannya gagal."""
        self._terapkan_pot()
        papan = self.r.papan
        lama = list(papan.bagian)
        tindakan(papan.bagian)
        if not self._hitung():
            papan.bagian[:] = lama
            self._ulang()
            return
        self.jejak.append(lama)
        self._setelah_ubah()

    def _hitung(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)   # yang rumit bisa sampai tiga detik
        try:
            self._ulang()
        except (ArithmeticError, ValueError):
            self.umpan.tampilkan("", "Susunan ini tidak bisa dihitung, jadi dibatalkan.")
            return False
        finally:
            QApplication.restoreOverrideCursor()
        return True

    def _setelah_ubah(self):
        self.alat.o._ubah()
        gawat, catatan = self.r.peringatan(), self.r.catatan
        self.umpan.tampilkan("salah" if gawat else "hampir" if catatan else "",
                             gawat[0][1] if gawat else catatan)
        self._tandai()

    def _hapus(self):
        if self.terpilih is not None:
            i, self.terpilih = self.terpilih, None
            self._ubah(lambda daftar: daftar.pop(i))

    def _urungkan(self):
        if self.pilih:                       # kaki yang baru diklik dibatalkan satu per satu
            self.pilih.pop()
            self._tandai()
            return
        if self.jejak:
            self.r.papan.bagian[:] = self.jejak.pop()
            self.pilih, self.terpilih = [], None
            self._ulang()
            self._setelah_ubah()

    def _kosongkan(self):
        if self.r.papan.bagian:
            self.pilih, self.terpilih = [], None
            self._ubah(lambda daftar: daftar.clear())

    # --- Gerak arus ------------------------------------------------------

    def _ganti_arus(self):
        """Titik yang bergerak mengikuti arus. Sinyal yang cepat diperlambat."""
        self.alat.arus_terlihat = not self.alat.arus_terlihat
        self.kemajuan.ubah_setelan("arus", self.alat.arus_terlihat)
        self.alat.segarkan()

    # --- Potensiometer ---------------------------------------------------

    def _roda(self, x, y, arah):
        """Roda mouse di atas potensiometer memutar kenopnya."""
        if not self.isVisible() or self.r is None or self.pilih:
            return
        nomor = gambar_papan.bagian_di(self.r.papan, x, y)
        if nomor is not None and self.r.papan.bagian[nomor].jenis == "V":
            if self.terpilih != nomor:
                self._terapkan_pot()
                self._pilih_bagian(nomor)
            self.geser.setValue(self.geser.value() + 5 * arah)

    def _geser_pot(self, x):
        if self.terpilih is None:
            return
        daftar = self.r.papan.bagian
        b = daftar[self.terpilih]
        if b.jenis != "V" or round(b.posisi * 100) == x:
            return
        if self._sebelum is None:
            self._sebelum = list(daftar)
        daftar[self.terpilih] = replace(b, posisi=x / 100)
        self.alat.segarkan()
        self._pot.start()

    def _terapkan_pot(self):
        """Menghitung ulang setelah kenopnya berhenti diputar."""
        self._pot.stop()
        if self._sebelum is None:
            return
        lama, self._sebelum = self._sebelum, None
        if self._hitung():
            self.jejak.append(lama)
        else:
            self.r.papan.bagian[:] = lama
            self._ulang()
        self._setelah_ubah()

    # --- Tulisan ---------------------------------------------------------

    def _tandai(self):
        """Tanda di papan dan tulisan di panel mengikuti yang sedang dipilih."""
        self.alat.pilih, self.alat.terpilih = tuple(self.pilih), self.terpilih
        self.tombol_hapus.setEnabled(self.terpilih is not None)
        self.tombol_urung.setEnabled(bool(self.jejak or self.pilih))
        pot = self.terpilih is not None and self.r.papan.bagian[self.terpilih].jenis == "V"
        self.geser.setVisible(pot)
        if pot:
            self.geser.blockSignals(True)
            self.geser.setValue(round(self.r.papan.bagian[self.terpilih].posisi * 100))
            self.geser.blockSignals(False)
        self.status.setText(self._tulisan())
        if self.r is not None:
            self.alat.segarkan()

    def _tulisan(self):
        jenis = self.jenis.currentData()
        if self.terpilih is not None:
            b = self.r.papan.bagian[self.terpilih]
            nama = f"{JENIS[b.jenis][0]} {gambar_papan.nilai_teks(b)}".strip()
            if b.jenis == "W":
                return f"{nama} ditandai."
            puncak, rata, daya = self.r.ringkas(self.terpilih)
            return (f"{nama}: arus puncak {satuan.tulis(puncak, 'A')}, rata-rata "
                    f"{satuan.tulis(rata, 'A')}, daya {satuan.tulis(daya, 'W')}.")
        if jenis in KAKI:
            return f"Klik lubang untuk {KAKI[jenis][len(self.pilih) % len(KAKI[jenis])]}."
        return "Sekarang klik lubang kedua." if self.pilih else (
            "Klik dua lubang untuk memasang. Komponen: seret, atau klik kanan untuk memutar.")

    # --- Pembangkit dan catu daya ----------------------------------------

    def _tulis_sumber(self):
        g = self.r.papan.g
        self.bentuk.setCurrentIndex(self.bentuk.findData(g.bentuk))
        for _, kunci, satu, _, _ in self.KOLOM:
            self.kolom[kunci].setText(satuan.tulis(getattr(g, kunci), satu))
        for _, kunci, satu, _, _ in CATU:
            self.kolom[kunci].setText(satuan.tulis(getattr(self.r.papan, kunci), satu))

    def _atur_sumber(self):
        if self.r is None or self.tantangan or not self.isVisible():
            return
        papan, nilai = self.r.papan, {}
        for nama, kunci, satu, bawah, atas in (*self.KOLOM, *CATU):
            try:
                x = satuan.baca(self.kolom[kunci].text(), satu)
            except ValueError:
                x = None
            if x is None or not bawah <= x <= atas:
                self.umpan.tampilkan("", f"{nama}: antara {satuan.tulis(bawah, satu)} dan "
                                         f"{satuan.tulis(atas, satu)}.")
                return
            nilai[kunci] = x
        baru = Gelombang(self.bentuk.currentData(), nilai["frek"], nilai["vpp"], nilai["offset"],
                         0.0, papan.g.duty)
        catu = [nilai[k] for _, k, *_ in CATU]
        lama = papan.g, papan.catu, papan.catu_n, papan.catu_s
        if (baru, *catu) == lama:
            return
        papan.g, papan.catu, papan.catu_n, papan.catu_s = baru, *catu
        if not self._hitung():
            papan.g, papan.catu, papan.catu_n, papan.catu_s = lama
            self._ulang()
        self._tulis_sumber()
        self._setelah_ubah()

    # --- Tantangan dan rakitan sendiri -----------------------------------

    def _petunjuk(self):
        self.petunjuk.setText(self.tantangan.petunjuk)

    def _periksa(self):
        t, tempat = self.tantangan, self.alat.tempat[0]
        if not isinstance(tempat, int):
            self.umpan.tampilkan("", "Pasang probe CH1 di titik keluarannya dulu.")
            return
        gawat = self.r.peringatan()
        status, pesan = (("salah", gawat[0][1]) if gawat else
                         t.periksa(self.r, self.r.titik[tempat]))
        self.umpan.tampilkan(status, pesan)
        if status == "tepat":
            self.kemajuan.catat("tantangan", t.kunci)
            self._isi_daftar()
        self.hasil.emit(status == "tepat", t.kunci)

    def _simpan(self):
        nama, jadi = QInputDialog.getText(self, "Simpan rakitan", "Nama rakitan:")
        if jadi and nama.strip():
            self.simpan(nama.strip()[:40])

    def simpan(self, nama):
        titik = [self.r.titik[t] if isinstance(t, int) else None for t in self.alat.tempat]
        self.kemajuan.simpan_rakitan(nama, {**self.r.papan.tulis(), "probe": titik})
        self._isi_daftar()
        self._pilih_di_daftar(("saya", nama))
        self.umpan.tampilkan("tepat", f"Tersimpan sebagai “{nama}”.")
