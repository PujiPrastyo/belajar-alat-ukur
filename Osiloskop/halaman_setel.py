"""Halaman latihan menyetel alat dari permintaan acak. Diwarisi SFG-2110 dan GPP-4323."""

from halaman import Halaman
from widget import Daftar, Umpan, label, tombol


class HalamanSetelDasar(Halaman):
    """Permintaan acak, misalnya 'Buat sinus 2,2 kHz, 3 Vpp'.

    MODUL berisi JENIS, buat(jenis), periksa(soal, meja), langkah(soal), dan kunci(soal).
    """
    MODUL, PETUNJUK = None, ""

    def _mulai(self):
        """Menyiapkan meja saat halaman dibuka."""

    def _bersih(self):
        """Membereskan meja saat halaman ditinggalkan."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.dijawab, self.hanya = None, False, ()
        self.jenis = Daftar()
        self.jenis.addItem("Campur", "campur")
        for kunci, nama in self.MODUL.JENIS.items():
            self.jenis.addItem(nama, kunci)
        self.jenis.activated.connect(lambda _: self._pilih_sendiri())
        self.mudah = label(self.PETUNJUK, "redup")
        self.pertanyaan = label(nama="judul")
        self.umpan = Umpan()
        self.tombol = tombol("Periksa", self._tombol_ditekan)
        self.penjelasan = label()
        for w in (self.jenis, self.pertanyaan, self.mudah, self.tombol, self.umpan,
                  self.penjelasan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        self._mulai()
        if self.soal is None:
            self.soal_baru()
        else:
            self._tampilkan()

    def keluar(self):
        self._bersih()

    def atur_hanya(self, jenis):
        self.hanya = jenis
        if jenis:
            self.soal = None

    def _pilih_sendiri(self):
        self.hanya = ()
        self.soal_baru()

    def pilih_jenis(self, jenis):
        self.jenis.setCurrentIndex(self.jenis.findData(jenis))
        self.soal_baru()

    def _ambil(self):
        return self.MODUL.buat(self.hanya[0] if self.hanya else self.jenis.currentData())

    def soal_baru(self):
        lama = self.soal
        while self.soal == lama:
            self.soal = self._ambil()
        self.dijawab = False
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self.tombol.setText("Periksa")
        self._tampilkan()

    def _tampilkan(self):
        self.pertanyaan.setText(self.soal.tanya)
        self.alat.segarkan()

    def saat_dioperasikan(self):
        """Setelah dinilai, perbaikannya langsung diperiksa sambil menyetel."""
        if self.dijawab and self.soal and self.umpan.property("status") != "tepat":
            if self.MODUL.periksa(self.soal, self.alat.meja)[0]:
                self.penjelasan.setText("Sekarang sudah tepat.")

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        benar, pesan, kesalahan = self.MODUL.periksa(self.soal, self.alat.meja)
        self.dijawab = True
        self.kemajuan.catat_baca(self.soal.jenis, benar, kesalahan)
        self.kemajuan.catat_ulang(self.MODUL.kunci(self.soal), benar)
        self.umpan.tampilkan("tepat" if benar else "salah", pesan)
        self.penjelasan.setText("" if benar else "Urutannya:\n" + self.MODUL.langkah(self.soal))
        self.tombol.setText("Permintaan berikutnya")
        self.hasil.emit(benar, self.soal.jenis)
