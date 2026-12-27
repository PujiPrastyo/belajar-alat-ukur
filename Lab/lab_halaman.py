"""Halaman merakit bebas dan mencatat tanggapan frekuensi di meja lab."""

import tempfile
from dataclasses import dataclass
from pathlib import Path

from PyQt5.QtCore import QStandardPaths, Qt
from PyQt5.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit,
                             QTableWidget, QTableWidgetItem, QWidget)

import rakitan
import satuan
from grafik import Grafik
from halaman import Halaman
from halaman_rakit import HalamanRakit, atur_lambat
from kurva import Titik, batas_teori, tulis_csv
from lab import RakitanLab, tulis_wav
from osilo import BELUM_NYALA
from rangkaian import Papan, _rel
from setelan import potret, pulihkan, siapkan_psu, siapkan_sfg
from suara import winsound
from widget import Umpan, label, tombol


@dataclass(frozen=True)
class ContohLab(rakitan.Contoh):
    modus: str = ""
    dalam: float = 0.0
    meter: tuple = (None, None)
    batas: float = 0.1        # batas arus CH1 catu daya

    def siapkan(self, m):
        """Menyetel SFG dan catu daya seperti yang dibutuhkan contoh ini."""
        bentuk, frek, vpp, offset = self.g
        siapkan_sfg(m.sfg, bentuk, frek, vpp, offset, self.modus, self.dalam)
        rel = {k[0] for _, kaki, *_ in self.isi for k in kaki.split()}
        lain = {n: v for r, n, v in (("N", 2, self.catu_n), ("S", 3, self.catu_s)) if r in rel}
        siapkan_psu(m.psu, self.catu if "+" in rel else 0.0, self.batas, "+" in rel, lain)


RADIO = ContohLab(
    "radio", "Radio AM sederhana",
    "SFG mengirim pembawa 20 kHz yang tingginya naik-turun 400 kali per detik. Dioda dan "
    "kapasitor mengambil 400 Hz-nya kembali.", ("sinus", 20000.0, 12.0, 0.0), 0.0,
    (("D", "GEN B2", 0), ("C", "B2 -2", 2.2e-8), ("R", "B2 -4", 1e4)), ("GEN", "B2"),
    modus="am", dalam=0.6, meter=("B2", "-2"))
_METER = {"penyearah": ("B2", "-2"), "saklar": ("B3", "-3"), "penguat": ("A4", "-4"),
          "pelipat": ("B4", "-4"), "opamp": ("B4", "-5"), "kedip": ("C2", "-2"),
          "pwm": ("C4", "-4"), "pnp": ("A5", "-6")}
CONTOH = [ContohLab(c.kunci, c.judul, c.uraian, c.g, c.catu, c.isi, c.probe,
                    catu_n=c.catu_n, catu_s=c.catu_s, meter=_METER.get(c.kunci, (None, None))) for c in rakitan.CONTOH] + [RADIO]


def pasang_papan(m, papan, probe, meter=(None, None), autoset=True):
    """Memasang papan rakit di meja, lengkap dengan probe dan kabel multimeternya."""
    r = RakitanLab(papan, m.sfg, m.psu)
    r.segarkan()
    m.pakai(r)
    m.ganti_sumber(r)
    for i in (0, 1):
        m.pasang(i, None, langsung=True)
    m.o.awal()
    for i, k in enumerate(m.o.kanal):
        k.redam, k.probe, k.komp = 10, 10, 0.0
        k.nyala = i == 0 or probe[i] is not None
        if probe[i] in r.titik:
            m.pasang(i, r.titik.index(probe[i]), langsung=True)
    if autoset:
        m.o.autoset()
        m.o.pesan = ""
        if m.sfg.modus == "am":              # Autoset hanya melihat pembawanya
            atur_am(m.o)
        elif r.hasil.sendiri and r.frek < 20:
            atur_lambat(m.o, r)
    m.pasang_meter(*meter)
    m.segarkan()
    return r


def atur_am(o):
    """TIME/DIV 500 us dan trigger dari CH2, supaya nada 400 Hz-nya terlihat diam."""
    while o.waktu_div < 4.9e-4:
        o.putar("waktu", -1)
    if o.kanal[1].nyala:
        o.picu = "CH2"
        o.tengahkan_level()


class Meja:
    """Isi meja milik satu halaman, supaya tetap sama setelah pindah halaman."""

    def __init__(self, m):
        self.r = m.r
        self.tempat = [t if isinstance(t, int) else None for t in m.tempat]
        self.meter = tuple(m.meter_lab.titik[w] for w in ("merah", "hitam"))
        self.nyala = [k.nyala for k in m.o.kanal]

    def kembalikan(self, m):
        if m.r is self.r:
            return
        for i in (0, 1):
            m.pasang(i, None, langsung=True)
        self.r.segarkan()
        m.pakai(self.r)
        m.ganti_sumber(self.r)
        for i in (0, 1):
            m.pasang(i, self.tempat[i], langsung=True)
            m.o.kanal[i].nyala = self.nyala[i]
        m.pasang_meter(*self.meter)
        m.o._ubah()
        m.segarkan()


def keadaan_meja(m):
    """(status, pesan) tentang rangkaian yang perlu diketahui pengguna."""
    r = m.r
    if m.gagal:
        return "salah", "Rangkaian ini tidak bisa dihitung dengan setelan sekarang."
    gawat = r.peringatan()
    if gawat:
        return "salah", gawat[0][1]
    if r.pesan or r.catatan:
        return "hampir", r.pesan or r.catatan
    for n in (1, 2, r.kanal_s):
        k = m.psu.kanal[n]
        if k.trip:
            return "hampir", (f"CH{n} catu daya diputus {k.trip}. Tekan On/Off untuk "
                              "menyalakannya lagi.")
        if k.keluar and k.cc:
            return "hampir", (f"CH{n} catu daya di batas arus {satuan.tulis(k.arus, 'A')}, jadi "
                              f"tegangannya turun ke {satuan.tulis(k.volt, 'V')}.")
    if m.psu.rangkai == "PAR" and any(k[0] == "N" for b in r.papan.bagian for k in b.kaki):
        return "hampir", "Pada mode Parallel, CH2 tergabung ke CH1, jadi rel N tidak bertegangan."
    return "", ""


class Pengeras(QWidget):
    """Tombol untuk mendengarkan titik yang disentuh probe."""

    def __init__(self, m, umpan):
        super().__init__()
        self.m, self.umpan, self.terakhir = m, umpan, None   # kanal yang terakhir didengar
        self._folder = None
        baris = QHBoxLayout(self)
        baris.setContentsMargins(0, 0, 0, 0)
        baris.setSpacing(6)
        for i in (0, 1):
            baris.addWidget(tombol(f"Dengarkan CH{i + 1}", lambda i=i: self.dengar(i), "kecil"))

    def dengar(self, i):
        self.m.tuntaskan()
        tempat = self.m.tempat[i]
        if not isinstance(tempat, int):
            self.umpan.tampilkan("", f"Pasang probe CH{i + 1} di titik yang ingin didengar.")
            return False
        if winsound:
            winsound.PlaySound(None, winsound.SND_PURGE)
        if self._folder is None:
            self._folder = tempfile.TemporaryDirectory(prefix="lab_", ignore_cleanup_errors=True)
        berkas = Path(self._folder.name) / "suara.wav"
        try:
            ada = tulis_wav(berkas, self.m.r, self.m.r.titik[tempat])
        except OSError:
            self.umpan.tampilkan("", "Berkas suaranya tidak bisa ditulis.")
            return False
        if not ada:
            self.umpan.tampilkan("", "Tidak ada yang bisa didengar di titik ini. Telinga hanya "
                                     "mendengar 20 Hz sampai 20 kHz.")
            return False
        if winsound:
            try:
                winsound.PlaySound(str(berkas), winsound.SND_FILENAME | winsound.SND_ASYNC
                                   | winsound.SND_NODEFAULT)
            except RuntimeError:
                self.umpan.tampilkan("", "Komputer ini tidak punya keluaran suara.")
                return False
        self.terakhir = i
        return True


class HalamanLab(HalamanRakit):
    """Merakit bebas. Sinyalnya dari SFG-2110 dan tegangannya dari CH1 GPP-4323."""
    CONTOH, TANTANGAN, KOLOM = CONTOH, (), ()

    def _buat_pengatur(self):
        self.pengatur = QWidget()            # sumbernya diatur di alatnya sendiri
        self.pengatur.hide()
        self.meja, self._siapkan = None, None
        self.meter = self.alat.layar_meter
        self.pengeras = Pengeras(self.alat, self.umpan)
        self.pengeras.setParent(self)        # tombolnya ada di menu Lainnya
        self.pengeras.hide()

    MENU = (("dengar0", "Dengarkan CH1", "_dengar1"), ("dengar1", "Dengarkan CH2", "_dengar2"),
            None, *HalamanRakit.MENU)

    def _dengar1(self):
        self.pengeras.dengar(0)

    def _dengar2(self):
        self.pengeras.dengar(1)

    def _siapkan_menu(self):
        super()._siapkan_menu()
        for i in (0, 1):
            self.aksi[f"dengar{i}"].setEnabled(isinstance(self.alat.tempat[i], int))

    def _tulis_sumber(self):
        """Tidak ada kolom sumber di halaman ini."""

    _atur_sumber = _tulis_sumber

    def masuk(self):
        self._bebaskan()
        if self.r is None:
            super().masuk()
            return
        self.meja.kembalikan(self.alat)
        self._setelah_ubah()

    def keluar(self):
        self.alat.tuntaskan()
        self.meja = Meja(self.alat)
        self.alat.pilih, self.alat.terpilih = (), None

    def _buka(self, data):
        jenis, kunci = data
        self._probe_meter, self._kanal_s = (None, None), 3
        if jenis == "contoh":
            c = next(c for c in self.CONTOH if c.kunci == kunci)
            c.siapkan(self.alat)
            self._probe_meter = c.meter
        elif jenis == "saya":
            isi = self.kemajuan.data["rakitan"][kunci]
            try:
                pulihkan(isi, self.alat.sfg, self.alat.psu)
                self._kanal_s = 4 if isi.get("kanal_s") == 4 else 3
                m = isi["meter"]
                if len(m) == 2 and all(t is None or self._sah(t) for t in m):
                    self._probe_meter = tuple(m)
            except (ValueError, KeyError, TypeError):
                self._setelan_awal()
        else:
            self._setelan_awal()
        self.alat.lihat("papan")
        super()._buka(data)

    def _setelan_awal(self):
        siapkan_sfg(self.alat.sfg)
        siapkan_psu(self.alat.psu)

    @staticmethod
    def _sah(titik):
        from gambar_lab import TEMPAT
        return titik in TEMPAT

    def _pakai(self, papan, probe):
        self.pilih, self.terpilih, self.jejak = [], None, []
        papan.kanal_s = self._kanal_s
        self.r = pasang_papan(self.alat, papan, probe, self._probe_meter)
        for w in (self.tombol, self.tombol_petunjuk, self.petunjuk):
            w.hide()
        self._setelah_ubah()

    def _ulang(self):
        self.r.segarkan()
        self.alat.pakai(self.r)
        self.alat.segarkan()
        self.alat.meter_berubah.emit()

    def _setelah_ubah(self):
        super()._setelah_ubah()
        self.umpan.tampilkan(*keadaan_meja(self.alat))

    def saat_dioperasikan(self):
        status, pesan = keadaan_meja(self.alat)
        self.umpan.tampilkan(status, pesan)
        self.status.setText(self._tulisan())

    def simpan(self, nama):
        m = self.alat
        m.tuntaskan()
        self.kemajuan.simpan_rakitan(nama, {
            **Papan(self.r.papan.bagian, catu=self.r.papan.catu).tulis(), **potret(m.sfg, m.psu),
            "kanal_s": self.r.kanal_s,
            "probe": [self.r.titik[t] if isinstance(t, int) else None for t in m.tempat],
            "meter": [m.meter_lab.titik[w] for w in ("merah", "hitam")]})
        self._isi_daftar()
        self._pilih_di_daftar(("saya", nama))
        self.umpan.tampilkan("tepat", f"Tersimpan sebagai “{nama}”.")


# --- Tanggapan frekuensi -------------------------------------------------

BANYAK_TEORI = 5               # titik ukur sebelum kurva hitungannya boleh dibuka


def baca_layar(m):
    """(Titik, "") dari kedua kanal osiloskop, atau (None, alasan)."""
    m.tuntaskan()
    o = m.o
    if not o.siap:
        return None, BELUM_NYALA
    for i, k in enumerate(o.kanal):
        nama = "masukan" if i == 0 else "keluaran"
        if not isinstance(m.tempat[i], int) or not k.nyala:
            return None, f"Pasang probe CH{i + 1} di {nama} rangkaian, dan nyalakan kanalnya."
        if k.kopling == "GND":
            return None, f"Kopling CH{i + 1} masih GND."
    if m.sfg.modus:
        return None, "Matikan SWEEP, AM, atau FM di SFG-2110 dulu."
    o._tangkap(segar=True)
    f = o.kanal[0].sumber[0].frekuensi(m.tempat[0])
    if not f:
        return None, "Tidak ada sinyal di CH1."
    for i, k in enumerate(o.kanal):
        r = o.rekam[i]
        atas, bawah = max(r.hi) / k.volt_div + k.posisi, min(r.lo) / k.volt_div + k.posisi
        if atas > 4.02 or bawah < -4.02:
            return None, f"Gelombang CH{i + 1} terpotong layar. Perbesar VOLTS/DIV-nya."
        if atas - bawah < 0.8:
            return None, (f"Gelombang CH{i + 1} terlalu kecil untuk diukur. Kecilkan VOLTS/DIV-nya, "
                          "atau tekan Autoset.")
    lama = o.waktu_div * 10
    if not 1.2 <= lama * f <= 60:
        return None, "Atur TIME/DIV supaya terlihat beberapa gelombang, atau tekan Autoset."
    a, b = (o.ukur(i)["Vpp"] for i in (0, 1))
    return Titik(f, a, b), ""


def tanda_tangan(r):
    """Ciri rangkaian dan titik ukurnya, supaya titik dari rangkaian lain tidak tercampur."""
    return [b.listrik for b in r.papan.bagian]


class HalamanKurva(Halaman):
    def __init__(self, alat, kemajuan):
        super().__init__(alat, kemajuan)
        self.kurva = alat.kurva
        self._ciri = None
        self.isi.addWidget(label("Tanggapan frekuensi", "judul"))
        self.arahan = label()
        self.isi.addWidget(self.arahan)
        self.isi.addWidget(tombol("Rekam titik dari layar", self._rekam))
        self.umpan = Umpan()
        self.isi.addWidget(self.umpan)
        self.grafik = Grafik(self.kurva)
        self.isi.addWidget(self.grafik)
        self.ringkas = label(nama="tebal")
        self.isi.addWidget(self.ringkas)
        self.tombol_teori = tombol("Bandingkan dengan hitungan", self._teori, "kecil")
        self.isi.addWidget(self.tombol_teori)
        self._buat_tabel()
        self._buat_isian()
        self.isi.addStretch()

    def _buat_tabel(self):
        self.tabel = t = QTableWidget(0, 4)
        t.setHorizontalHeaderLabels(["Frekuensi", "CH1", "CH2", "dB"])
        t.verticalHeader().hide()
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setSelectionMode(QAbstractItemView.SingleSelection)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        t.verticalHeader().setDefaultSectionSize(24)
        t.setFixedHeight(150)
        t.itemSelectionChanged.connect(self._tulis_tombol)
        self.isi.addWidget(t)
        baris = QHBoxLayout()
        baris.setSpacing(6)
        self.tombol_hapus = tombol("Hapus baris", self._hapus, "kecil")
        self.tombol_kosong = tombol("Kosongkan", self._kosongkan, "kecil")
        self.tombol_csv = tombol("Simpan CSV", self._pilih_csv, "kecil")
        for b in (self.tombol_hapus, self.tombol_kosong, self.tombol_csv):
            baris.addWidget(b)
        self.isi.addLayout(baris)

    def _buat_isian(self):
        """Untuk angka yang diukur dengan alat sungguhan."""
        self.isi.addWidget(label("Atau ketik hasil ukur alat asli Anda:", "redup"))
        baris = QHBoxLayout()
        baris.setSpacing(6)
        self.kolom = [QLineEdit(placeholderText=t) for t in ("1 kHz", "CH1", "CH2")]
        for k in self.kolom:
            k.returnPressed.connect(self._tambah)
            k.setMinimumWidth(40)
            baris.addWidget(k, 1)
        baris.addWidget(tombol("Tambah", self._tambah, "kecil"))
        self.isi.addLayout(baris)

    def masuk(self):
        self._bebaskan()
        if not self.alat.r.papan.bagian:     # papan kosong: mulai dari tapis lolos rendah
            c = CONTOH[0]
            c.siapkan(self.alat)
            pasang_papan(self.alat, c.papan(), c.probe)
        self.alat.lihat("papan")
        self.umpan.tampilkan()
        self._tulis()

    def saat_dioperasikan(self):
        self._tulis_arahan()

    # --- Titik -----------------------------------------------------------

    def _rekam(self):
        t, alasan = baca_layar(self.alat)
        if t is None:
            self.umpan.tampilkan("", alasan)
            return
        ciri = tanda_tangan(self.alat.r)
        if self.kurva.titik and self._ciri not in (None, ciri):
            self.umpan.tampilkan("", "Rangkaiannya sudah berubah sejak titik pertama. Tekan "
                                     "Kosongkan untuk mulai dari awal.")
            return
        self._ciri = ciri
        self.kurva.tambah(t)
        self.umpan.tampilkan()
        self._tulis()
        self.hasil.emit(True, "")

    def _tambah(self):
        try:
            f, a, b = (satuan.baca(k.text(), s) for k, s in zip(self.kolom, ("Hz", "V", "V")))
            if min(f, a, b) <= 0:
                raise ValueError
        except ValueError:
            self.umpan.tampilkan("", "Isi frekuensi, Vpp CH1, dan Vpp CH2, misalnya 1 kHz, 5, 3,5.")
            return
        self.kurva.tambah(Titik(f, a, b))
        for k in self.kolom:
            k.clear()
        self.kolom[0].setFocus()
        self.umpan.tampilkan()
        self._tulis()

    def _hapus(self):
        i = self.tabel.currentRow()
        if 0 <= i < len(self.kurva.titik):
            self.kurva.hapus(self.kurva.titik[i])
            self._tulis()

    def _kosongkan(self):
        self.kurva.titik, self._ciri, self.grafik.respon = [], None, None
        self.umpan.tampilkan()
        self._tulis()

    def _pilih_csv(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        berkas, _ = QFileDialog.getSaveFileName(self, "Simpan titik ukur",
                                                str(Path(folder) / "Tanggapan frekuensi.csv"),
                                                "CSV (*.csv)")
        if berkas:
            self.simpan_csv(berkas)

    def simpan_csv(self, berkas):
        try:
            tulis_csv(berkas, self.kurva)
        except OSError:
            self.umpan.tampilkan("salah", "Berkasnya tidak bisa ditulis. Tutup dulu jika sedang "
                                          "dibuka di Excel.")
            return
        self.umpan.tampilkan("tepat", f"Tersimpan: {berkas}")

    # --- Hitungan --------------------------------------------------------

    def _fungsi(self):
        """Penguatan hitungan antara titik CH2 dan CH1, atau None."""
        m = self.alat
        if m.r is None or not m.r.hitungan.lurus or not all(isinstance(t, int) for t in m.tempat):
            return None
        a, b = (m.r.titik[t] for t in m.tempat)
        if _rel(a) == _rel(b) or not m.r.respon(a, 1000.0):
            return None
        return lambda f: m.r.respon(b, f) / max(m.r.respon(a, f), 1e-9)

    def _teori(self):
        if self.grafik.respon:
            self.grafik.respon = None
        else:
            self.grafik.respon = self._fungsi()
            if self.grafik.respon is None:
                self.umpan.tampilkan("", "Hitungan hanya tersedia untuk rangkaian R dan C, dengan "
                                         "kedua probe terpasang.")
        self._tulis()

    # --- Tulisan ---------------------------------------------------------

    def _tulis_arahan(self):
        f, sekarang = self.kurva.saran(), self.alat.sfg.frek
        if f is None:
            self.arahan.setText("Titiknya sudah cukup rapat di sekitar batasnya.")
        elif abs(sekarang / f - 1) < 0.01:
            self.arahan.setText(f"SFG sudah {satuan.tulis(f, 'Hz')}. Tekan Autoset jika perlu, lalu "
                                "rekam.")
        else:
            self.arahan.setText(f"Berikutnya: setel SFG-2110 ke {satuan.tulis(f, 'Hz')}, CH1 di "
                                "masukan, CH2 di keluaran, lalu rekam.")

    def _tulis_tombol(self):
        ada = bool(self.kurva.titik)
        self.tombol_hapus.setEnabled(ada and bool(self.tabel.selectedItems()))
        self.tombol_kosong.setEnabled(ada)
        self.tombol_csv.setEnabled(ada)
        kurang = BANYAK_TEORI - len(self.kurva.titik)
        self.tombol_teori.setEnabled(kurang <= 0 or bool(self.grafik.respon))
        self.tombol_teori.setText("Sembunyikan hitungan" if self.grafik.respon else
                                  "Bandingkan dengan hitungan" if kurang <= 0 else
                                  f"Hitungan: {kurang} titik lagi")

    def _tulis(self):
        k = self.kurva
        self._tulis_arahan()
        self.tabel.setRowCount(len(k.titik))
        for i, t in enumerate(k.titik):
            db = f"{t.db:.1f}".replace("-", "−").replace(".", ",")
            for j, isi in enumerate((satuan.tulis(t.f, "Hz"), satuan.tulis(t.masuk, "V"),
                                     satuan.tulis(t.keluar, "V"), db)):
                self.tabel.setItem(i, j, QTableWidgetItem(isi))
        self.tabel.setVisible(bool(k.titik))
        baris = []
        if k.batas():
            baris.append(f"{k.jenis}, batas " + " dan ".join(satuan.tulis(f, "Hz")
                                                             for f, _ in k.batas()) + ".")
        elif len(k.titik) >= 3:
            baris.append("Belum turun 3 dB di rentang ini.")
        if self.grafik.respon and k.titik:
            teori = batas_teori(self.grafik.respon, k.titik[0].f / 3, k.titik[-1].f * 3)
            if teori:
                baris.append("Menurut hitungan " + " dan ".join(satuan.tulis(f, "Hz")
                                                                for f, _ in teori) + ".")
        self.ringkas.setText("\n".join(baris))
        self.ringkas.setVisible(bool(baris))
        self._tulis_tombol()
        self.grafik.update()
