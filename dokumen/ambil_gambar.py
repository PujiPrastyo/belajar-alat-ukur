"""Mengambil ulang gambar untuk README. Jalankan: python dokumen/ambil_gambar.py

Tidak ada jendela yang muncul, dan kemajuan belajar tidak disentuh: aplikasinya dibuka di folder
sementara dengan kemajuan contoh. Tambahkan nama gambar untuk mengambil sebagian saja, misalnya
"kurva", dan --ke FOLDER untuk menyimpannya di tempat lain. Dengan --bahasa en, gambar untuk
README.en.md diambil ke dokumen/en. Teka-teki, tombol unduh, dan ubin alatnya ada di hiasan.py;
animasinya direkam oleh ambil_animasi.py.
"""

import argparse
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent / "AlatUkur"))
sys.dont_write_bytecode = True

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtGui import QImageWriter  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

import bahasa  # noqa: E402
import hiasan  # noqa: E402
import jendela  # noqa: E402
import terjemah  # noqa: E402
from pemuat import Pemuat  # noqa: E402

UKURAN, MUTU = (1324, 690), 92
# Pelajaran yang sudah lulus, dan kegiatan enam hari terakhir sampai hari ini.
LULUS = {"multimeter": 9, "digital": 2, "lcr": 3, "osiloskop": 7, "logika": 2,
         "pembangkit": 4, "catudaya": 3}
KEGIATAN = {"multimeter": (6, 4, 0, 5, 3, 2, 4), "digital": (0, 0, 0, 0, 0, 2, 3),
            "osiloskop": (0, 5, 3, 8, 4, 6, 5), "lcr": (0, 0, 0, 2, 0, 3, 2),
            "logika": (0, 0, 0, 0, 0, 1, 4),
            "pembangkit": (0, 0, 0, 0, 5, 7, 3), "catudaya": (0, 0, 0, 0, 0, 4, 6),
            "lab": (0, 0, 0, 0, 2, 0, 3)}


class Studio:
    """Jendela aplikasi dengan kemajuan contoh, dan cara memotretnya."""

    def __init__(self, data, tujuan):
        for nama in jendela.FOLDER:
            (data / nama).mkdir()
        self.tujuan, self.w, self.gelap = tujuan, jendela.Jendela(data), False
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.resize(*UKURAN)
        self._isi_kemajuan()
        for a in self.w.alat.values():
            a.pemuat.ambil("suara").winsound = None
        self.w.show()
        self.w.atur_saklar("peralihan", False)

    def _isi_kemajuan(self):
        def hari(n):
            return (date.today() - timedelta(n)).isoformat()

        for kunci, a in self.w.alat.items():
            k = a.kemajuan
            if kunci in LULUS:
                k.data["pelajaran"] = [p.kunci for p in a.pelajaran[:LULUS[kunci]]]
            else:
                k.data["proyek"] = {"led": hari(4), "adaptor": hari(0)}
            k.data["hari"] = {hari(6 - i): n for i, n in enumerate(KEGIATAN[kunci]) if n}
            k._simpan()

    def modul(self, alat, nama):
        return self.w.alat[alat].pemuat.ambil(nama)

    def buka(self, alat, halaman):
        """(jendela alatnya, halamannya), di tema terang kecuali self.gelap."""
        self.w.atur_tema(self.gelap)
        self.w.pilih(alat)
        j = self.w.alat[alat].jendela
        j.pilih(halaman)
        QTest.qWait(250)
        return j, j.halaman[halaman]

    def potret(self, nama, tunggu=900, potong=False):
        """potong: hanya alatnya, tanpa rel dan panel, supaya terbaca di galeri."""
        QTest.qWait(tunggu)
        g = self.w.grab()
        if potong:
            g = g.copy(jendela.LEBAR_REL, 0, 930, UKURAN[1])
        self.simpan(nama, g.toImage())

    def simpan(self, nama, citra):
        penulis = QImageWriter(str(self.tujuan / f"{nama}.webp"), b"webp")
        penulis.setQuality(MUTU)
        if not penulis.write(citra):
            raise OSError(penulis.errorString())


# --- Adegan --------------------------------------------------------------

def beranda(s):
    for nama, gelap in (("beranda-terang", False), ("beranda-gelap", True)):
        s.w.atur_tema(gelap)
        s.w.pilih("beranda")
        batas = 100                          # gambar alatnya dibuat satu per satu
        while batas and any(u.citra is None for u in s.w.beranda.ubin.values()):
            QTest.qWait(100)
            batas -= 1
        s.potret(nama, 1500)          # jarumnya sudah diam


def multimeter(s):
    """Mencari resistor yang rusak: jarumnya menunjuk tegangan di titik B."""
    _, h = s.buka("multimeter", "kasus")
    h.kasus = s.modul("multimeter", "kasus").DAFTAR[-1]
    h.benda = h.kasus.kelas("r1_naik")
    h._siapkan()
    h.alat.putar_ke(next(b for b in s.modul("multimeter", "meter").DCV if b.nilai == 10))
    QTest.qWait(500)
    h.alat.tempel("B", "C")
    s.potret("multimeter", 1800, potong=True)


def digital(s):
    """CD800a mengukur stopkontak di posisi AC."""
    j, h = s.buka("digital", "bebas")
    j.alat.goyang = False
    h.pilih.setCurrentIndex(2)
    h.ganti_benda()
    j.alat.ke_fungsi("ACV")
    j.alat.tempel()
    s.potret("digital", 1200, potong=True)


def lcr(s):
    """DE-5000 menunjukkan ESR elektrolit bekas."""
    j, h = s.buka("lcr", "bebas")
    a = j.alat
    a._bacaan.stop()
    a.ambil([k.kunci for k in a.rak].index("kering"))
    a.lcr.setel("C", 1e3, "ESR")
    a.ubah()
    s.potret("lcr", 1200, potong=True)


def logika(s):
    """PulseView membaca percakapan I²C."""
    j, h = s.buka("logika", "bebas")
    m = j.alat
    m.awal("i2c", {"GND": "GND", 0: "SCL", 1: "SDA"}, laju=4e6, banyak=10_000, pemicu={1: "f"})
    m.rekam()
    p = m.pv.tambah_pembaca("i2c")
    m.pv._ubah_pembaca(p, kanal={"scl": 0, "sda": 1})
    m.pv.tutup()
    m.pv.jejak.ke(-1.5e-5, 4.0e-4)
    s.potret("logika", 1200, potong=True)


def osiloskop(s):
    """Papan kipas yang MOSFET-nya putus: PWM dan gerbangnya masih benar."""
    _, h = s.buka("osiloskop", "kasus")
    h.kasus = next(k for k in s.modul("osiloskop", "kasus").DAFTAR if k.kunci == "kipas")
    h.rusak = "putus"
    h._siapkan()
    h.alat.pasang(0, 0)
    h.alat.pasang(1, 1)
    QTest.qWait(900)
    h.alat.tekan("CH2")
    h.alat.tekan("Autoset")
    s.potret("osiloskop", potong=True)


def pembangkit(s):
    """Sinyal AM di osiloskop."""
    j, _ = s.buka("pembangkit", "bebas")
    a = j.alat
    s.modul("lab", "setelan").siapkan_sfg(a.sfg, frek=2e4, vpp=8, modus="am", dalam=0.7)
    a.sfg_berubah()
    a.tekan("Autoset")
    a.o.i_waktu = s.modul("pembangkit", "osilo").WAKTU_DIV.index(5e-4)
    a.o._ubah()
    s.potret("pembangkit", potong=True)


def catudaya(s):
    """Keempat kanal menyala, dan CH1 menyalakan lampu 12 V."""
    j, h = s.buka("catudaya", "bebas")
    for n, volt, arus in ((1, 12, 2), (2, 24, 1), (3, 3.3, 0.8), (4, 9, 0.2)):
        j.alat.psu.setel(n, "v", volt)
        j.alat.psu.setel(n, "i", arus)
        j.alat.psu.kanal[n].keluar = True
    h.pilih.setCurrentIndex(h.pilih.findText("Lampu", Qt.MatchStartsWith))
    h._ganti()
    j.alat.pasang_kabel("1+", "1-")
    QTest.qWait(1200)                        # lampunya memanas perlahan
    j.alat.ubah()
    s.potret("catudaya", potong=True)


def meja_lab(s):
    """Proyek lampu kedip IC 555, difoto saat LED-nya menyala."""
    j, h = s.buka("lab", "proyek")
    m = j.alat
    h.mulai(next(p for p in s.modul("lab", "proyek").DAFTAR if p.kunci == "kedip"))
    s.modul("lab", "setelan").siapkan_psu(m.psu, 9, 0.05, True)
    m.hitung()
    for jawaban in ("", "1,01"):             # sampai langkah mengukur periodenya
        h.jawaban.setText(jawaban)
        h.tombol.click()
        h.tombol.click()
    m.lihat("papan")
    for i, titik in enumerate(("C4", "C2")):
        m.scope.pasang(i, m.r.titik.index(titik))
    QTest.qWait(900)
    osilo = s.modul("lab", "osilo")
    m.o.i_waktu = osilo.WAKTU_DIV.index(0.25)
    for k, posisi in zip(m.o.kanal, (0.4, -3.4)):
        k.nyala, k.i_volt, k.posisi = True, osilo.VOLT_DIV.index(0.5), posisi
    m.o._ubah()
    QTest.qWait(3600)                        # layarnya bergulir sampai penuh
    led = next(i for i, b in enumerate(m.r.papan.bagian) if b.jenis == "L")
    for _ in range(60):                      # tepat setelah LED-nya menyala
        if m.r.arus_led(led, m.scope.kini) > 1e-3 > m.r.arus_led(led, m.scope.kini - 0.15):
            break
        QTest.qWait(40)
    s.potret("meja-lab", 60)


def kasus(s):
    """Penguat suara yang resistor basisnya putus, dengan nilai sehatnya terbuka."""
    for nama, s.gelap in (("kasus", False), ("kasus-gelap", True)):
        j, h = s.buka("lab", "kasus")
        h.mulai(s.modul("lab", "kasus_lab").PENGUAT, (1, "putus"))
        h.tombol_sehat.click()
        j.alat.pasang_meter("B2", "-2")
        s.potret(nama)
    s.gelap = False


def kurva(s):
    """Tapis RC yang titik ukurnya berimpit dengan hitungannya."""
    j, h = s.buka("lab", "proyek")
    m = j.alat
    h.mulai(next(p for p in s.modul("lab", "proyek").DAFTAR if p.kunci == "tapis"))
    m.scope.pasang(1, m.r.titik.index("B2"))
    m.o.kanal[1].nyala = True
    QTest.qWait(700)
    j.pilih("kurva")
    k = j.halaman["kurva"]
    for f in (100, 200, 500, 1000, 2000, 5000, 10000, 2100):
        s.modul("lab", "setelan").siapkan_sfg(m.sfg, frek=f, vpp=6)
        m.hitung()
        m.scope.tekan("Autoset")
        QTest.qWait(350)
        k._rekam()
    k.tombol_teori.click()
    s.potret("kurva")


ADEGAN = {"beranda": beranda, "multimeter": multimeter, "digital": digital, "lcr": lcr,
          "logika": logika,
          "osiloskop": osiloskop,
          "pembangkit": pembangkit, "catudaya": catudaya, "meja-lab": meja_lab, "kasus": kasus,
          "kurva": kurva,
          "tebak": hiasan.tebak, "unduh": hiasan.unduh, "ubin": hiasan.ubin}
INGGRIS = ("beranda", "kasus", "meja-lab", "tebak", "unduh")      # yang dipakai README.en.md


def main():
    p = argparse.ArgumentParser(description="Mengambil ulang gambar untuk README.")
    p.add_argument("nama", nargs="*", help=f"semua jika kosong: {', '.join(ADEGAN)}")
    p.add_argument("--bahasa", choices=("id", "en"), default="id")
    p.add_argument("--ke", type=Path, help="folder tujuannya")
    pilihan = p.parse_args()
    salah = set(pilihan.nama) - set(ADEGAN)
    if salah:
        p.error(f"tidak ada gambar bernama {', '.join(sorted(salah))}")
    inggris = pilihan.bahasa == "en"
    tujuan = pilihan.ke or (FOLDER / "en" if inggris else FOLDER)
    tujuan.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    if inggris:                              # teksnya diterjemahkan saat modulnya dimuat
        global jendela
        terjemah.atur("en")
        jendela = Pemuat(FOLDER.parent / "AlatUkur", "utama", ("pemuat", "terjemah")).ambil("jendela")
    else:
        bahasa.pasang(app)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        studio = Studio(Path(data), tujuan)
        for nama in pilihan.nama or (INGGRIS if inggris else ADEGAN):
            ADEGAN[nama](studio)
            print(nama, flush=True)


if __name__ == "__main__":
    main()
