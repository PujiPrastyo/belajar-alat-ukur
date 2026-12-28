"""Halaman-halaman logic analyzer di panel kanan."""

from pathlib import Path

from PyQt5.QtWidgets import QFileDialog

import berkas_sr
import la_kasus
import la_lembar
import la_pelajaran
import la_soal
import la_ujian
import satuan
from halaman import Halaman, HalamanKemajuan, HalamanPelajaran, Kenali, Praktik
from halaman_kasus import HalamanKasusDasar
from halaman_lanjut import AlurHarian, HalamanMisi
from halaman_lembar import HalamanLembarAlat
from halaman_setel import HalamanSetelDasar
from halaman_ujian import HalamanUjian
from jalur import PAPAN
from logika import V_TINGGI
from widget import Daftar, Umpan, label, tombol


class PelajaranLa(HalamanPelajaran):
    DAFTAR, JUDUL = la_pelajaran.DAFTAR, "Jalur belajar logic analyzer"
    ISTILAH = la_pelajaran.ISTILAH


class KenaliLa(Kenali):
    BAGIAN, PERINTAH = la_pelajaran.BAGIAN, "Klik bagian ini di PulseView atau di alatnya:"

    def masuk(self):
        contoh_uart(self.alat)
        super().masuk()


class BacaHeks:
    """Kolom jawaban yang juga menerima byte heksadesimal."""

    def _baca_angka(self, satu):
        if satu == "hex":
            try:
                return la_soal.baca_heks(self.jawaban.text())
            except la_soal.BukanHeks:
                self.umpan.tampilkan("", "Tulis dua angka heksadesimal, misalnya 0x4A atau 4A.")
                return None
        if satu == "baud":
            teks = self.jawaban.text().lower().replace("baud", "").replace(".", "").strip()
            if teks.isdigit():
                return float(teks)
            self.umpan.tampilkan("", "Tulis baud rate-nya, misalnya 9600.")
            return None
        return super()._baca_angka(satu)


class PraktikLa(BacaHeks, Praktik):
    MODUL = la_pelajaran.ModulTugas
    SALAH_BACA = "Belum tepat. Baca sekali lagi di PulseView."

    def saat_dioperasikan(self):
        super().saat_dioperasikan()
        if self.alat.pesan and not self.selesai:
            self.umpan.tampilkan("salah", self.alat.pesan)


class HalamanBaca(BacaHeks, HalamanSetelDasar):
    """Rekaman acak: ukur atau tambahkan pembacanya, lalu tulis hasilnya."""
    MODUL = la_soal
    PETUNJUK = "Roda mouse memperbesar. Seret untuk menggeser."

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.insertLayout(self.isi.indexOf(self.pertanyaan) + 1,
                              self._kolom_angka(self._tombol_ditekan))

    def _tampilkan(self):
        siapkan_soal(self.alat, self.soal)
        self.satuan.setText(self.soal.satuan)
        super()._tampilkan()
        self.jawaban.setFocus()

    def soal_baru(self):
        self.jawaban.clear()
        super().soal_baru()

    def saat_dioperasikan(self):
        pass

    def _tombol_ditekan(self):
        if self.dijawab:
            self.soal_baru()
            return
        x = self._baca_angka(self.soal.satuan)
        if x is None:
            return
        status, pesan, kesalahan = la_soal.periksa(self.soal, x)
        self.dijawab = True
        self.kemajuan.catat_baca(self.soal.jenis, status == "tepat", kesalahan)
        self.kemajuan.catat_ulang(la_soal.kunci(self.soal), status == "tepat")
        self.umpan.tampilkan(status, pesan)
        self.penjelasan.setText("" if status == "tepat" else
                                "Urutannya:\n" + la_soal.langkah(self.soal))
        self.tombol.setText("Soal berikutnya")
        self.hasil.emit(status == "tepat", self.soal.jenis)


def siapkan_soal(alat, s):
    """Papan, kabel, dan rekaman untuk satu soal."""
    kabel, laju, banyak, pemicu = s.setelan()
    alat.awal(s.papan(), kabel, laju=laju, banyak=banyak, pemicu=dict(pemicu),
              tampil=set(range(len(kabel) - 1)))
    alat.rekam_diam()
    alat.pv.jejak.ke(-0.04 * s.lama, 1.08 * s.lama)      # langsung ke kirimannya


def contoh_uart(alat):
    alat.awal("uart", {"GND": "GND", 0: "TX", 1: "RX"}, laju=1e6, banyak=100_000)
    alat.rekam_diam()


class HarianLa(AlurHarian, HalamanBaca):
    PEMBUKA = "Lima rekaman setiap hari."
    MODUL_HARIAN = la_soal

    def masuk(self):
        if not self.berjalan:
            contoh_uart(self.alat)
        super().masuk()


def pasang_semua(alat, pilih=lambda j: True):
    """GND, dan semua pin yang tegangannya aman."""
    alat.colok("GND", "GND")
    aman = [n for n, j in alat.papan.pin.items() if n != "GND" and not alat.bahaya(n) and pilih(j)]
    for k in range(8):
        alat.colok(k, aman[k] if k < len(aman) else None)
    alat.bangku.rapikan()


class KasusLogika(HalamanKasusDasar):
    """Barang yang tidak bekerja: rekam jalurnya, lalu pilih perbaikannya."""
    DAFTAR = la_kasus.DAFTAR
    PETUNJUK = "Pasang kabelnya, tekan Run, lalu tambahkan pembaca protokolnya jika perlu."
    BERHASIL = "Berhasil. Tekan Run sekali lagi untuk melihat sinyal yang sehat."

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.insertWidget(self.isi.indexOf(self.pilihan),
                              tombol("Pasang semua kabelnya", lambda: pasang_semua(alat), "kecil"))

    def _pasang(self, rusak):
        self.direkam = set()
        self.alat.awal(self.kasus.papan(rusak), laju=1e6, banyak=100_000)

    def _keadaan(self):
        a = self.alat
        if a.sesi.rekaman is not None and a.kabel_rekam.get("GND") == "GND":
            self.direkam |= {pin for k, pin in a.kabel_rekam.items() if pin and k != "GND"}
        return "Sudah direkam: " + (", ".join(sorted(self.direkam)) or "belum ada") + "."

    def _kurang(self, _):
        if self.direkam:
            return ""
        return ("Pasang GND dan jalur sinyalnya, lalu tekan Run. Jangan menebak."
                if self.alat.kabel.get("GND") != "GND" else "Tekan Run dulu, jangan menebak.")

    def _tombol_ditekan(self):
        belum = not self.selesai
        super()._tombol_ditekan()
        if belum and self.selesai and self.umpan.property("status") == "tepat":
            self.alat.papan = self.kasus.papan()             # rekaman lamanya tetap terlihat
            self.alat.bangku.update()


class BebasLa(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi.addWidget(label("Coba bebas", "judul"))
        self.isi.addWidget(label("Pilih papan, seret penjepitnya ke pin, lalu tekan Run. Klik nama "
                                 "kanal "
                                 "untuk pemicunya."))
        self.pilih = Daftar()
        for kunci, p in PAPAN.items():
            self.pilih.addItem(p.nama, kunci)
        self.pilih.activated.connect(lambda _: self._ganti())
        self.uraian = label()
        self.umpan = Umpan()
        for w in (self.pilih, self.uraian, tombol("Pasang semua kabelnya", self._pasang, "kecil"),
                  self.umpan):
            self.isi.addWidget(w)
        self.isi.addStretch()

    def masuk(self):
        self._bebaskan()
        self.alat.awal(self.pilih.currentData(), laju=1e6, banyak=100_000)
        self._ganti()

    def _ganti(self):
        self.alat.ganti_papan(self.pilih.currentData())
        self.uraian.setText(self.alat.papan.uraian)
        self.saat_dioperasikan()

    def _pasang(self):
        pasang_semua(self.alat, lambda j: j.tepi)

    def saat_dioperasikan(self):
        a, s = self.alat, self.alat.sesi
        ada = [k for k, pin in a.kabel.items() if pin and k != "GND"]
        if a.pesan:
            self.umpan.tampilkan("salah", a.pesan)
        elif ada and a.kabel.get("GND") != "GND":
            self.umpan.tampilkan("hampir", "GND belum tersambung, jadi yang terekam hanya derau.")
        elif s.menunggu:
            self.umpan.tampilkan("hampir", "Menunggu pemicunya terpenuhi. Tekan Stop untuk berhenti.")
        elif any(1e-9 < a.papan.pin[a.kabel[k]].volt < V_TINGGI for k in ada):
            self.umpan.tampilkan("hampir", "Sinyalnya di bawah 2,0 V, jadi selalu terbaca rendah.")
        elif s.rekaman is not None and any(self._kurang(k) for k in ada):
            self.umpan.tampilkan("hampir", "Ada sinyal yang lebih cepat daripada seperempat laju "
                                           "cupliknya. Yang terlihat bisa keliru.")
        else:
            self.umpan.tampilkan()

    def _kurang(self, k):
        """Pulsa tersempitnya kurang dari dua cuplikan."""
        tepi = self.alat.papan.pin[self.alat.kabel[k]].tepi
        sempit = min((b - a for a, b in zip(tepi, tepi[1:])), default=1.0)
        return sempit * self.alat.sesi.rekaman.laju < 2


class RekamanLa(Halaman):
    """Membuka rekaman dari PulseView asli, dan menyimpan rekaman simulator untuknya."""

    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.isi_berkas, self.nama = None, ""
        self.umpan, self.rinci, self.temuan = Umpan(), label(nama="tebal"), label()
        self.tebak = tombol("Cari UART dan I²C", self._tebak, "kecil")
        self.simpan = tombol("Simpan sebagai .sr…", lambda: self._berkas("simpan"), "kecil")
        for w in (label("Rekaman alat asli", "judul"),
                  label("Di PulseView, simpan rekaman Anda dengan tombol Save. Berkas .sr-nya bisa "
                        "dibuka di sini, lalu diukur dan dibaca seperti biasa."),
                  tombol("Buka berkas .sr…", lambda: self._berkas("buka")), self.umpan, self.rinci,
                  self.tebak, self.temuan, self.simpan,
                  label("Rekaman simulator yang disimpan dari sini juga bisa dibuka di PulseView asli.",
                        "redup")):
            self.isi.addWidget(w)
        self.isi.addStretch()
        alat.pv.minta_berkas.connect(self._dari_tombol)

    def masuk(self):
        self._bebaskan()
        if self.isi_berkas is not None:
            self.alat.buka_berkas(self.isi_berkas, self.nama)
        else:
            contoh_uart(self.alat)
        self.alat.pv.boleh_berkas = True
        self.alat.segarkan()
        self._tulis()

    def keluar(self):
        self.alat.pv.boleh_berkas = False

    def _dari_tombol(self, apa):
        if self.alat.pv.boleh_berkas:
            self._berkas(apa)

    def _berkas(self, apa):
        folder = self.kemajuan.setelan("folder_sr", "") or str(self.kemajuan.berkas.parent)
        saring = "Rekaman PulseView (*.sr);;Semua berkas (*)"
        if apa == "buka":
            berkas, _ = QFileDialog.getOpenFileName(self, "Buka rekaman", folder, saring)
        else:
            berkas, _ = QFileDialog.getSaveFileName(self, "Simpan rekaman",
                                                    str(Path(folder) / "rekaman.sr"), saring)
        if berkas:
            self.kemajuan.ubah_setelan("folder_sr", str(Path(berkas).parent))
            (self.buka if apa == "buka" else self.tulis)(berkas)

    def buka(self, berkas):
        try:
            isi = berkas_sr.baca(berkas)
        except berkas_sr.SrSalah as e:
            self.umpan.tampilkan("salah", str(e))
            return
        except OSError:
            self.umpan.tampilkan("salah", "Berkasnya tidak bisa dibuka.")
            return
        self.isi_berkas, self.nama = isi, Path(berkas).name
        self.temuan.clear()
        self.alat.buka_berkas(isi, self.nama)
        self.umpan.tampilkan("tepat", " ".join([f"{self.nama} terbuka.", *isi.catatan]))
        self._tulis()

    def tulis(self, berkas):
        try:
            berkas_sr.tulis(berkas, self.alat.sesi.rekaman, self.alat.sesi.nama)
        except OSError:
            self.umpan.tampilkan("salah", "Berkasnya tidak bisa ditulis di sana. Pilih folder lain.")
            return
        self.umpan.tampilkan("tepat", f"Tersimpan sebagai {Path(berkas).name}.")

    def _tulis(self):
        r, s = self.alat.sesi.rekaman, self.alat.sesi
        self.tebak.setEnabled(r is not None)
        self.simpan.setEnabled(r is not None)
        if r is None:
            self.rinci.clear()
            return
        ganti = [s.nama[i] for i in range(8) if r.kanal[i].tepi]
        self.rinci.setText(f"{satuan.tulis(r.laju, 'Hz')}, {satuan.tulis(r.lama, 's')}. Kanal yang "
                           f"berganti: {', '.join(ganti) or 'tidak ada'}.")

    def _tebak(self):
        """Memasang pembaca untuk protokol yang dikenali."""
        a, s = self.alat, self.alat.sesi
        hasil = berkas_sr.tebak(s.rekaman)
        s.pembaca.clear()
        baris = []
        for jenis, kanal, pilihan, _ in hasil:
            p = s.tambah_pembaca(jenis)
            p.kanal.update(kanal)
            p.pilihan.update(pilihan)
            letak = ", ".join(f"{k.upper()} = {s.nama[i]}" for k, i in kanal.items())
            baris.append(f"{p.nama}: {letak}" + (f", {pilihan['baud']} baud" if "baud" in pilihan else "")
                         + ".")
        s.baca()
        a.segarkan()
        a.pv.jejak.ke_bawah()
        self.temuan.setText("\n".join(baris) or "Tidak ada yang cocok. SPI perlu dipasang sendiri "
                                                "lewat "
                                                "tombol pembaca protokol.")


class LembarLa(HalamanLembarAlat):
    DAFTAR, ALAT = la_lembar.DAFTAR, "logic analyzer"

    def _pasang(self, lembar):
        """Contoh rekaman yang mirip dengan yang akan dibuat di alat aslinya."""
        a, kunci = self.alat, lembar.kunci if lembar else "uart"
        if kunci in ("pwm", "cuplik"):
            a.awal("pwm", {"GND": "GND", 0: "MOTOR"}, laju=1e6, banyak=10_000, tampil={0})
        elif kunci == "i2c":
            a.awal("i2c", {"GND": "GND", 0: "SCL", 1: "SDA"}, laju=4e6, banyak=10_000, pemicu={1: "f"},
                   tampil={0, 1})
        else:
            contoh_uart(a)
            return
        a.rekam_diam()


class MisiLa(HalamanMisi):
    MODUL, JUDUL = la_pelajaran.ModulMisi, "Misi dengan alat asli"
    COCOKKAN = False

    def masuk(self):
        contoh_uart(self.alat)
        super().masuk()

    def keluar(self):
        pass


class UjianLa(BacaHeks, HalamanUjian):
    MODUL, JUDUL = la_ujian, "Ujian logic analyzer"
    URAIAN = "teori dan membaca rekaman"

    def _siapkan_alat(self, b):
        if b.jenis == "baca":
            siapkan_soal(self.alat, b.isi)
        else:
            contoh_uart(self.alat)
            self.alat.terkunci = True

    def _jawab(self, b):
        if b.jenis != "baca":
            return super()._jawab(b)
        x = self._baca_angka(b.satuan)
        if x is None:
            return False
        b.jawab_angka(x, self.jawaban.text().strip())
        return True

    def _jadwalkan_ulang(self):
        for b in self.daftar:
            if b.jenis == "baca" and b.dijawab:
                self.kemajuan.catat_ulang(la_soal.kunci(b.isi), b.benar)


class KemajuanLa(HalamanKemajuan):
    JENIS, KESALAHAN = la_soal.JENIS, la_soal.KESALAHAN

    def _ringkas(self, k):
        d = k.data
        pecah = [x for x in la_kasus.DAFTAR if k.jumlah_latihan(f"kasus_{x.kunci}")[0]]
        return (f"Pelajaran lulus: {len(d['pelajaran'])} dari {len(la_pelajaran.DAFTAR)}.\n"
                f"Tugas praktik selesai: {len(d['tugas'])} dari {len(la_pelajaran.TUGAS)}.\n"
                f"Kasus dipecahkan: {len(pecah)} dari {len(la_kasus.DAFTAR)}.\n"
                f"Misi alat asli: {len(d['misi'])} dari {len(la_pelajaran.MISI)}."
                + (f"\nNilai ujian terakhir: {d['ujian'][-1]['nilai']}." if d["ujian"] else ""))
