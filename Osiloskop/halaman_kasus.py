"""Halaman kasus untuk alat yang memakai meja sendiri: LCR meter dan logic analyzer."""

import random

from halaman import Halaman
from widget import Daftar, Umpan, label, tombol


class HalamanKasusDasar(Halaman):
    """Keluhan sebuah barang, lalu pengguna mengukur dan memilih kerusakannya.

    DAFTAR berisi kasus dengan kunci, judul, cerita, tindakan {kerusakan: tulisannya}, dan
    bukti {kerusakan: yang terlihat}.
    """
    DAFTAR = ()
    PETUNJUK = ""
    BERHASIL = "Tepat."

    def _pasang(self, rusak):
        """Menyiapkan meja. rusak: kunci kerusakannya, atau None untuk yang sudah diperbaiki."""

    def _kurang(self, pilihan):
        """Yang belum dilakukan sebelum boleh menjawab, atau ""."""
        return ""

    def _keadaan(self):
        """Satu kalimat tentang yang sudah diperiksa."""
        return ""

    def _bukti(self):
        return self.kasus.bukti[self.rusak]

    def _bahaya(self):
        """Peringatan dari alatnya, misalnya masukan yang kelebihan tegangan."""
        return self.alat.pesan

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.kasus, self.rusak, self.selesai = None, None, False
        self.pilih = Daftar()
        self.pilih.activated.connect(lambda _: self._ganti())
        self.judul, self.cerita = label(nama="judul"), label()
        self.keadaan = label(nama="redup")
        self.pilihan = Daftar()
        self.tombol = tombol("Perbaiki", self._tombol_ditekan)
        self.umpan, self.bukti = Umpan(), label()
        self.ulang = tombol("Kasus lain", self.kasus_baru, "kecil")
        for w in (self.pilih, self.judul, self.cerita, self.keadaan, self.pilihan, self.tombol,
                  self.umpan, self.bukti, self.ulang, label(self.PETUNJUK, "redup")):
            self.isi.addWidget(w)
        self.isi.addStretch()
        self._tulis_daftar()

    def _tulis_daftar(self):
        """Tanda ✓ pada kasus yang pernah dipecahkan."""
        kini = self.pilih.currentData()
        self.pilih.clear()
        self.pilih.addItem("Kasus acak", "")
        for k in self.DAFTAR:
            sudah = self.kemajuan.jumlah_latihan(f"kasus_{k.kunci}")[0] > 0
            self.pilih.addItem(f"{'✓ ' if sudah else ''}{k.judul}", k.kunci)
        self.pilih.setCurrentIndex(max(0, self.pilih.findData(kini)))

    def masuk(self):
        self._bebaskan()
        if self.kasus is None:
            self.kasus_baru()
        else:
            self.mulai(self.kasus, self.rusak)

    def _ganti(self):
        kunci = self.pilih.currentData()
        if kunci:
            self.mulai(next(k for k in self.DAFTAR if k.kunci == kunci))
        else:
            self.kasus_baru()

    def kasus_baru(self):
        """Kasus acak, atau kerusakan lain pada kasus yang sedang dipilih."""
        kunci = self.pilih.currentData()
        calon = [k for k in self.DAFTAR if (k.kunci == kunci if kunci else k is not self.kasus)]
        k = random.choice(calon)
        self.mulai(k, random.choice([x for x in k.tindakan if (k, x) != (self.kasus, self.rusak)]))

    def mulai(self, k, rusak=None):
        self.kasus, self.selesai = k, False
        self.rusak = rusak or random.choice(list(k.tindakan))
        self.judul.setText(k.judul)
        self.cerita.setText(k.cerita)
        self.pilihan.clear()
        self.pilihan.addItem("Pilih kerusakannya…", None)
        for x in random.sample(list(k.tindakan), len(k.tindakan)):
            self.pilihan.addItem(k.tindakan[x], x)
        self.umpan.tampilkan()
        self.bukti.clear()
        self.tombol.setText("Perbaiki")
        self._pasang(self.rusak)
        self.saat_dioperasikan()

    def saat_catatan(self, teks):
        if teks and not self.selesai:
            self.umpan.tampilkan("", teks)

    def saat_dioperasikan(self):
        if self.kasus is None:
            return
        self.keadaan.setText(self._keadaan())
        pesan = self._bahaya()
        if pesan and not self.selesai:
            self.umpan.tampilkan("salah", pesan)

    def _tombol_ditekan(self):
        if self.selesai:
            self.kasus_baru()
            return
        pilihan = self.pilihan.currentData()
        if pilihan is None:
            self.umpan.tampilkan("", "Pilih dulu kerusakannya dari daftar.")
            return
        kurang = self._kurang(pilihan)
        if kurang:
            self.umpan.tampilkan("", kurang)
            return
        benar = pilihan == self.rusak
        self.selesai = True
        self.umpan.tampilkan(*(("tepat", self.BERHASIL) if benar else
                               ("salah",
                                f"Masih rusak. Yang benar: {self.kasus.tindakan[self.rusak]}.")))
        self.bukti.setText(self._bukti())
        self.tombol.setText("Kasus berikutnya")
        self.kemajuan.catat_latihan(f"kasus_{self.kasus.kunci}", benar)
        self._tulis_daftar()
        self.hasil.emit(benar, "kasus")
