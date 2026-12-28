"""Jalur belajar, latihan mengenal alat, cek alat, ujian, dan buku catatan."""

import random
from dataclasses import dataclass

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

import benda as bnd
import catatan
import gambar
import meter
import pelajaran
import soal
from halaman import NAMA_FUNGSI, Halaman, HalamanDiagnosis, tulis_fungsi
from harian import SoalSesi, acak_benda
from kemajuan import NILAI_LULUS
from tautan import PETUNJUK, Materi
from widget import Daftar, PilihanGanda, Umpan, label, tombol


# --- Jalur belajar -------------------------------------------------------

class Belajar(Halaman):
    DAFTAR, ISTILAH = pelajaran.DAFTAR, gambar.ISTILAH
    mulai = pyqtSignal(object)  # Pelajaran yang latihannya dibuka

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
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
        self.materi, self.petunjuk = Materi(alat, self.ISTILAH), label(PETUNJUK, "redup")
        self.target = label(nama="tebal")
        kotak.addWidget(self.materi)
        kotak.addWidget(self.petunjuk)
        kotak.addWidget(self.target)
        kotak.addWidget(tombol("Mulai latihan", lambda: self.mulai.emit(self.terbuka)))
        kotak.addWidget(tombol("Kembali ke daftar", self.masuk, "kecil"))
        self.isi.addWidget(self.rinci)
        self.isi.addStretch()
        self.terbuka = None

    def keluar(self):
        self.alat.tunjuk = None
        self.alat.update()

    def boleh(self, i):
        """Pelajaran terbuka jika sudah lulus, atau semua sebelumnya sudah lulus."""
        return self.kemajuan.setelan("terbuka", False) or self.kemajuan.lulus(
            self.DAFTAR[i].kunci) or all(
            self.kemajuan.lulus(p.kunci) for p in self.DAFTAR[:i])

    def masuk(self):
        self.alat.sorot(None)
        self.alat.putar(meter.INDEKS_OFF)
        self.alat.pasang(None)
        lulus = sum(self.kemajuan.lulus(p.kunci) for p in self.DAFTAR)
        self.judul.setText("Jalur belajar")
        self.status.setText(
            f"{lulus} dari {len(self.DAFTAR)} pelajaran lulus. Semuanya terbuka."
            if self.kemajuan.setelan("terbuka", False) else
            f"{lulus} dari {len(self.DAFTAR)} pelajaran lulus. Yang "
            "berikutnya terbuka setelah yang sebelumnya lulus.")
        for i, (p, t) in enumerate(zip(self.DAFTAR, self.tombol)):
            sudah, boleh = self.kemajuan.lulus(p.kunci), self.boleh(i)
            t.setText(f"{'✓' if sudah else '➤' if boleh else '○'}  {i + 1}. {p.judul}")
            t.setEnabled(boleh)
        self.rinci.hide()
        self.daftar.show()

    def buka(self, p):
        self.terbuka = p
        self.judul.setText(f"{self.DAFTAR.index(p) + 1}. {p.judul}")
        self.petunjuk.setVisible(self.materi.tulis(p.materi))
        self.target.setText(f"Untuk lulus: nilai {NILAI_LULUS} atau lebih."
                            if p.halaman == "ujian" else
                            f"Untuk lulus: {p.target} jawaban benar.")
        self.daftar.hide()
        self.rinci.show()


# --- Mengenal bagian alat ------------------------------------------------

class Kenali(Halaman):
    BAGIAN = gambar.BAGIAN
    KETERANGAN = {
        "papan": "Di sini semua hasil dibaca. Baris yang dipakai mengikuti posisi sakelar.",
        "sekrup": "Mengatur jarum supaya diam tepat di nol saat alat tidak mengukur.",
        "adj": "Dipakai untuk kalibrasi 0 Ω, dan untuk menengahkan jarum di ±DCV.",
        "sakelar": "Memilih apa yang diukur dan batas ukurnya.",
        "merah": "Untuk kutub plus. Di posisi Ω, justru probe ini yang minus.",
        "hitam": "Untuk kutub minus. Di posisi Ω, justru probe ini yang plus.",
        "DCV": "Untuk tegangan searah, seperti baterai.",
        "ACV": "Untuk tegangan bolak-balik, seperti listrik PLN.",
        "OHM": "Untuk hambatan dan menguji komponen.",
        "DCA": "Untuk arus searah, dipasang seri.",
        "OFF": "Kembalikan sakelar ke sini setelah selesai mengukur.",
    }

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.dicari = None
        self.isi.addWidget(label("Klik bagian ini pada alat:", "redup"))
        self.judul = label(nama="judul")
        self.isi.addWidget(self.judul)
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.penjelasan = label()
        self.isi.addWidget(self.penjelasan)
        self.tombol = tombol("Berikutnya", self.soal_baru)
        self.tombol_tunjuk = tombol("Tunjukkan letaknya", self._tunjukkan, "kecil")
        self.hitungan, self.benar, self.banyak = label(nama="redup"), 0, 0
        for w in (self.tombol, self.tombol_tunjuk, self.hitungan):
            self.isi.addWidget(w)
        self.isi.addStretch()
        alat.bagian.connect(self._diklik)

    def masuk(self):
        self.alat.sorot(None)
        self.alat.putar(meter.INDEKS_OFF)
        self.alat.pasang(None)
        self.alat.mode_kenali = True
        self.soal_baru()

    def keluar(self):
        self.alat.mode_kenali = False
        self.alat.tunjuk = None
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
        self.alat.tunjuk = self.dicari
        self.alat.update()
        self.penjelasan.setText(self.KETERANGAN[self.dicari])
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
        if benar:
            self.umpan.tampilkan("tepat", "Benar!")
        else:
            self.umpan.tampilkan("salah", f"Itu {self.BAGIAN[bagian][0]}. Yang dicari ada di "
                                          "dalam bingkai kuning.")
        self._selesai()
        self.hasil.emit(benar)


# --- Cek alat ------------------------------------------------------------

@dataclass(frozen=True)
class Gangguan:
    jenis: str  # "baik", "nol", "baterai", atau "kabel"


class CekAlat(HalamanDiagnosis):
    kategori = "alat"
    ada_tempel = False
    PILIHAN = {
        "baik": ("Alat siap dipakai", "Jarum diam di nol saat OFF, dan bisa tepat di 0 Ω "
                                      "setelah 0Ω ADJ diatur."),
        "nol": ("Nol jarum bergeser", "Saat OFF pun jarum tidak tepat di nol. Coba perbaiki: "
                                      "putar sekrup kecil di bawah kaca sampai jarum di nol."),
        "baterai": ("Baterai dalam lemah", "Jarum tidak sampai 0 Ω walaupun 0Ω ADJ sudah "
                                           "penuh ke kanan. Ganti dua baterai AA di dalamnya."),
        "kabel": ("Kabel probe atau sekring putus", "Ujung probe disatukan di Ω, tetapi jarum "
                                                    "tetap diam di ∞."),
    }

    def _buat(self):
        return Gangguan(random.choice([j for j in self.PILIHAN
                                       if not self.benda or j != self.benda.jenis]))

    def _siapkan(self):
        super()._siapkan()
        self.judul.setText("Apakah alat ini siap dipakai?")
        self.petunjuk.setText(
            "1. Lihat jarum saat sakelar OFF. Tepat di nol?\n"
            "2. Putar ke Ω ×1, tekan Satukan.\n"
            "3. Putar 0Ω ADJ. Bisakah jarum tepat di 0 Ω?")

    def _mulai(self, gangguan):
        super()._mulai(None)
        jenis = gangguan.jenis
        self.alat.pasang(None, jenis if jenis in ("baterai", "kabel") else None)
        self.alat.sekrup_bebas = True
        self.alat.setel_adj(random.uniform(-0.9, 0.0))
        self.alat.setel_mekanik(random.choice((-0.8, 0.8)) if jenis == "nol" else 0.0)

    def saat_terukur(self, bacaan):
        # Sengaja tanpa petunjuk: pengguna menyimpulkan sendiri dari gerak jarum.
        batas = self.alat.batas
        if self.alat.menyatu and batas and batas.fungsi == "OHM":
            self.sudah_ukur = True
            if not self.selesai:
                self.umpan.tampilkan()

    def _tombol_ditekan(self):
        if not self.selesai and not self.sudah_ukur:
            self.umpan.tampilkan("", "Uji dulu di Ω dengan ujung probe disatukan.")
            return
        super()._tombol_ditekan()

    def _daftar_pilihan(self):
        return [(k, nama) for k, (nama, _) in self.PILIHAN.items()]

    def _kunci(self):
        return self.benda.jenis

    def _penjelasan(self):
        return self.PILIHAN[self.benda.jenis][1]


# --- Ujian ---------------------------------------------------------------

def buat_ujian(acak=random):
    """Sepuluh soal: 6 baca skala, 2 pilih batas ukur, 2 teori."""
    baca = []
    while len(baca) < 6:
        s = soal.buat_soal("CAMPUR", acak.random() < 0.3, acak)
        if s not in baca:
            baca.append(s)
    benda = []
    while len(benda) < 2:
        b = acak_benda(acak)
        if all(b.fungsi != x.fungsi for x in benda):
            benda.append(b)
    daftar = ([SoalSesi("baca", s) for s in baca] + [SoalSesi("batas", b) for b in benda]
              + [SoalSesi("teori", t) for t in acak.sample(pelajaran.TEORI, 2)])
    acak.shuffle(daftar)
    return daftar


class SesiSoal(Halaman):
    """Deretan soal campuran satu per satu. Dipakai ujian dan latihan harian."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.soal, self.ke = [], 0
        self.berjalan = False
        self.baris_nomor = QWidget()
        atas = QHBoxLayout(self.baris_nomor)
        atas.setContentsMargins(0, 0, 0, 0)
        self.nomor = label(nama="redup")
        self.waktu = label(nama="tebal")
        self.waktu.setWordWrap(False)
        atas.addWidget(self.nomor, 1)
        atas.addWidget(self.waktu)
        self.isi.addWidget(self.baris_nomor)
        self.judul = label(nama="judul")
        self.isi.addWidget(self.judul)
        self.uraian = label()
        self.isi.addWidget(self.uraian)
        self.kotak_jawaban = QWidget()
        kotak = self._baris_jawaban()
        kotak.setContentsMargins(0, 0, 0, 0)
        self.kotak_jawaban.setLayout(kotak)
        self.isi.addWidget(self.kotak_jawaban)
        self.pilihan = PilihanGanda()
        self.isi.addWidget(self.pilihan)
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.tombol = tombol("Mulai", self._tombol_ditekan)
        self.isi.addWidget(self.tombol)
        self.pembahasan = label()
        self.isi.addWidget(self.pembahasan)
        self.isi.addStretch()

    def _awal(self):
        """Keadaan sebelum mulai dan sesudah selesai."""
        self.waktu.setText("")
        self.baris_nomor.hide()
        self.kotak_jawaban.hide()
        self.pilihan.hide()

    def masuk(self):
        if self.berjalan:
            self._tampilkan()
        else:
            self.alat.sorot(None)
            self.alat.putar(meter.INDEKS_OFF)
            self.alat.pasang(None)

    def _setelah_jawab(self, s):
        """Dipanggil setelah sebuah soal dijawab dan dinilai."""
        raise NotImplementedError

    def _tampilkan(self):
        s = self.soal[self.ke]
        self.nomor.setText(f"Soal {self.ke + 1} dari {len(self.soal)}")
        self.baris_nomor.show()
        self.umpan.tampilkan()
        self.tombol.setText("Jawab")
        self.uraian.setText("")
        self.kotak_jawaban.setVisible(s.jenis == "baca")
        self.pilihan.setVisible(s.jenis == "teori")
        self.alat.sorot(None)
        if s.jenis == "baca":
            batas = s.isi.batas
            self.judul.setText(f"Sakelar di {batas.nama}.\nBerapa hasil pengukurannya?")
            self.satuan.setText(batas.satuan)
            self.jawaban.clear()
            self.alat.peraga(bnd.Misteri(), batas, meter.posisi_jarum(batas, s.isi.nilai))
            self.jawaban.setFocus()
            return
        self.alat.putar(meter.INDEKS_OFF)
        if s.jenis == "batas":
            self.judul.setText("Putar sakelar ke batas ukur yang paling pas.")
            self.uraian.setText(f"Yang diukur: {self._nama_benda(s.isi)}.")
            self.alat.pajang(s.isi)
        else:
            self.judul.setText(s.isi.tanya)
            self.pilihan.isi(random.sample(s.isi.pilihan, 3))
            self.alat.pajang(None)

    @staticmethod
    def _nama_benda(b):
        nilai = meter.tulis_nilai(b.nilai, {"OHM": "Ω", "DCA": "A"}.get(b.fungsi, "V"))
        return f"{b.nama[0].lower()}{b.nama[1:]}, {NAMA_FUNGSI[b.fungsi]} sekitar {nilai}"

    def _jawab(self):
        s = self.soal[self.ke]
        if s.jenis == "baca":
            nilai = self._baca_jawaban(s.isi.batas)
            if nilai is None:
                return
            s.jawaban = meter.tulis_nilai(nilai, s.isi.batas.satuan)
            s.benar = soal.periksa(s.isi, nilai).status == "tepat"
        elif s.jenis == "batas":
            batas = meter.batas_di(self.alat.indeks, s.isi.fungsi)
            if batas is None:
                self.umpan.tampilkan("", "Sakelar masih di OFF.")
                return
            s.jawaban, s.benar = batas.nama, s.isi.cek_batas(batas)
        else:
            pilihan = self.pilihan.terpilih()
            if pilihan is None:
                self.umpan.tampilkan("", "Pilih dulu salah satu jawaban.")
                return
            s.jawaban = pilihan
            s.benar = pilihan.replace("\u00a0", " ") == s.isi.pilihan[0]
        self._setelah_jawab(s)

    def _bahas(self, s):
        if s.jenis == "baca":
            batas = s.isi.batas
            tanya = f"{batas.nama}, {batas.nama_baris}"
            benar = meter.tulis_nilai(s.isi.nilai, batas.satuan)
        elif s.jenis == "batas":
            saran = meter.saran_batas(s.isi.fungsi, s.isi.nilai)
            tanya, benar = f"Batas ukur untuk {self._nama_benda(s.isi)}", saran.nama
        else:
            tanya, benar = s.isi.tanya, f"{s.isi.pilihan[0]}. {s.isi.alasan}"
        return f"{tanya}\nJawaban Anda: {s.jawaban}.\nSeharusnya: {benar.rstrip('.')}."


class Ujian(SesiSoal):
    WAKTU = 8 * 60  # detik
    buat = staticmethod(buat_ujian)

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.sisa = 0
        self.jam = QTimer(self, interval=1000)
        self.jam.timeout.connect(self._detik)
        self._awal()

    def _awal(self):
        super()._awal()
        self.judul.setText("Ujian")
        self.uraian.setText(
            "Sepuluh soal campuran, waktunya 8 menit. Tidak ada petunjuk, dan pembahasan "
            f"muncul di akhir. Nilai lulus: {NILAI_LULUS}.\n\nWaktu tetap berjalan walaupun "
            "Anda membuka halaman lain.")

    def _tombol_ditekan(self):
        if self.berjalan:
            self._jawab()
        else:
            self.soal, self.ke, self.sisa = self.buat(), 0, self.WAKTU
            self.berjalan = True
            self.pembahasan.clear()
            self.jam.start()
            self._tulis_waktu()
            self._tampilkan()

    def _detik(self):
        self.sisa -= 1
        self._tulis_waktu()
        if self.sisa <= 0:
            self._selesai("Waktu habis.")

    def _tulis_waktu(self):
        self.waktu.setText(f"{max(self.sisa, 0) // 60}:{max(self.sisa, 0) % 60:02d}")

    def _setelah_jawab(self, s):
        self.ke += 1
        if self.ke == len(self.soal):
            self._selesai()
        else:
            self._tampilkan()

    def _selesai(self, awalan=""):
        self.jam.stop()
        self.berjalan = False
        nilai = round(100 * sum(s.benar for s in self.soal) / len(self.soal))
        self.kemajuan.catat_ujian(nilai, self.WAKTU - max(self.sisa, 0))
        for s in self.soal:
            self.kemajuan.catat_ulang(s.kunci, s.benar)
        lulus = nilai >= NILAI_LULUS
        self._awal()
        self.judul.setText(f"Nilai Anda {nilai}")
        self.uraian.setText(f"{awalan} {sum(s.benar for s in self.soal)} dari "
                            f"{len(self.soal)} soal benar.".strip())
        self.umpan.tampilkan(*(("tepat", "Lulus!") if lulus else
                               ("hampir", f"Belum lulus. Nilai lulus {NILAI_LULUS}.")))
        salah = [f"{i}. {self._bahas(s)}" for i, s in enumerate(self.soal, 1) if not s.benar]
        self.pembahasan.setText("Yang salah:\n\n" + "\n\n".join(salah) if salah
                                else "Semua jawaban benar.")
        self.tombol.setText("Ujian lagi")
        self.hasil.emit(lulus)


# --- Buku catatan alat asli ----------------------------------------------

class BukuCatatan(Halaman):
    TOLERANSI = [("Pasti (alat acuan yang baik)", 0.0), ("±1%", 0.01), ("±5% (gelang emas)", 0.05),
                 ("±10% (gelang perak)", 0.10), ("±20%", 0.20)]

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Buku catatan alat asli", "judul"))
        self.isi.addWidget(label("Ukur sesuatu dengan Sanwa Anda, lalu bandingkan dengan nilai "
                                 "yang seharusnya.", "redup"))
        self.batas = Daftar()
        for fungsi in catatan.FUNGSI:
            for b in meter.SEMUA[fungsi]:
                self.batas.addItem(f"{b.nama} · {NAMA_FUNGSI.get(fungsi, tulis_fungsi(fungsi))}",
                                   b)
        self.batas.setCurrentIndex(3)
        self.batas.activated.connect(lambda _: self._ganti_batas())
        self.acuan, self.hasil_ukur = QLineEdit(), QLineEdit()
        self.toleransi = Daftar()
        for teks, nilai in self.TOLERANSI:
            self.toleransi.addItem(teks, nilai)
        self.hasil_ukur.returnPressed.connect(self._bandingkan)
        for nama, w in (("Posisi sakelar", self.batas), ("Nilai seharusnya", self.acuan),
                        ("Ketelitian nilai itu", self.toleransi),
                        ("Hasil di alat Anda", self.hasil_ukur)):
            kotak = QVBoxLayout()
            kotak.setSpacing(3)
            kotak.addWidget(label(nama, "redup"))
            kotak.addWidget(w)
            w.setAccessibleName(nama)
            self.isi.addLayout(kotak)
        self.isi.addWidget(tombol("Bandingkan dan simpan", self._bandingkan))
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.penjelasan = label()
        self.isi.addWidget(self.penjelasan)
        self.riwayat = label()
        self.isi.addWidget(self.riwayat)
        self.tombol_hapus = tombol("Hapus catatan terakhir", self._hapus, "kecil")
        self.isi.addWidget(self.tombol_hapus)
        self.isi.addStretch()

    def masuk(self):
        self.umpan.tampilkan()
        self.penjelasan.clear()
        self._ganti_batas()
        self._tulis_riwayat()

    def _ganti_batas(self):
        batas = self.batas.currentData()
        for kolom in (self.acuan, self.hasil_ukur):
            kolom.setPlaceholderText(f"dalam {batas.satuan}")
        self.alat.sorot(None)
        self.alat.peraga(bnd.Misteri("?"), batas, 0.5 if batas.fungsi == "NULL" else 0.0)
        self.alat.simpan_probe()

    def _bandingkan(self):
        batas = self.batas.currentData()
        try:
            acuan = meter.baca_jawaban(self.acuan.text(), batas)
            hasil = meter.baca_jawaban(self.hasil_ukur.text(), batas)
        except ValueError:
            self.umpan.tampilkan("", f"Isi kedua nilai dengan angka, dalam {batas.satuan}.")
            return
        if batas.fungsi != "OHM" and abs(acuan) > batas.maks:
            self.umpan.tampilkan("hampir", f"Nilai seharusnya melebihi {batas.nama}. Pilih batas "
                                           "ukur yang lebih besar.")
            return
        toleransi = self.toleransi.currentData()
        wajar = catatan.periksa(batas, acuan, hasil, toleransi)
        bawah, atas = catatan.rentang(batas, acuan, toleransi)

        def tulis(x):
            return "∞" if x == float("inf") else meter.tulis_nilai(meter.bulatkan(x), batas.satuan)

        self.umpan.tampilkan(*(("tepat", "Masih dalam toleransi.") if wajar else
                               ("salah", "Di luar toleransi.")))
        saran = "" if wajar else ("\n\nUlangi dulu: cek nol jarum, kalibrasi 0 Ω, dan pembacaan "
                                  "barisnya. Jika tetap begini, alat atau bendanya bermasalah.")
        self.penjelasan.setText(f"Hasil yang wajar: {tulis(bawah)} sampai {tulis(atas)}. Jarum di "
                                f"gambar menunjukkan {tulis(acuan)}.{saran}")
        self.kemajuan.tambah_catatan({"batas": batas.nama, "acuan": tulis(acuan),
                                      "hasil": tulis(hasil), "wajar": wajar})
        self.alat.peraga(bnd.Misteri(tulis(acuan)), batas, meter.posisi_jarum(batas, acuan))
        self.alat.sorot(batas)
        self._tulis_riwayat()

    def _hapus(self):
        self.kemajuan.hapus_catatan_terakhir()
        self._tulis_riwayat()

    def _tulis_riwayat(self):
        daftar = self.kemajuan.data["catatan"]
        self.tombol_hapus.setVisible(bool(daftar))
        if not daftar:
            self.riwayat.setText("")
            return
        baris = [f"{'✓' if c['wajar'] else '✗'} {c['tanggal']}  {c['batas']}: {c['hasil']} "
                 f"(seharusnya {c['acuan']})" for c in reversed(daftar[-8:])]
        self.riwayat.setText(f"Catatan ({len(daftar)}):\n" + "\n".join(baris))
