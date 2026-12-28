"""Meja berisi DE-5000, kabel jepit TL-21, dan komponen yang diukur."""

import math
import random
from types import SimpleNamespace

from PyQt5.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPixmap
from PyQt5.QtWidgets import QWidget

import gambar
import gambar_lcr as gl
from de5000 import TAHAN_CAL, De5000
from papan_ketik import Bagian, PapanKetik
from perbesaran import Perbesaran

JARAK_TEMPEL = 26
MUATAN_AMAN = 1.0             # volt
PER_RAK = 6                   # sekat di kotak komponen
PESAN_MUATAN = ("Kapasitornya masih berisi {} V. Pada alat asli ini bisa merusak masukannya. "
                "Lepas, lalu tekan “Kosongkan lewat resistor”.")


class MejaLcr(QWidget):
    dioperasikan = pyqtSignal()
    bagian = pyqtSignal(str)
    catatan = pyqtSignal(str)
    bunyi = pyqtSignal(str)
    sebut_nama = False                       # nama komponennya ditulis di atasnya

    def __init__(self, alat=None):
        super().__init__()
        self.setMinimumSize(640, 475)
        self.setMouseTracking(True)
        self.lcr = alat or De5000()
        self.o = SimpleNamespace(meja=self, sembunyi=False, ext=None)   # dipakai halaman bersama
        self.terkunci, self.dilarang, self.mode_kenali = False, frozenset(), False
        self.tunjuk, self.meter = None, None
        self.komponen, self.muatan = None, 0.0       # yang di depan jepitan, dan isinya (volt)
        self.rak, self.ke_rak, self.pesan = [], 0, ""      # ke_rak: yang pertama terlihat
        self.jepit = {"merah": None, "hitam": None}  # "a", "b", atau None
        self.satu = False                            # kedua jepitan disatukan
        self._pose = dict(gl.BUKA)
        self._geser_angka, self._uji_layar = 0, False
        self._tekan = self._seret = None
        self._besar, self._percik, self._animasi = False, 0.0, {}
        self._belakang = self._panel = None
        self._skala, self._geser = 1.0, QPointF()
        self.papan_ketik = PapanKetik(self)
        self.lensa = Perbesaran(self, gl.LEBAR, gl.TINGGI)
        self._cal = QTimer(self, singleShot=True, interval=round(TAHAN_CAL * 1000))
        self._cal.timeout.connect(self._mulai_cal)
        self._mundur = QTimer(self, interval=90)     # hitungan mundurnya dipercepat
        self._mundur.timeout.connect(self._detak_cal)
        self._bacaan = QTimer(self, interval=830)    # 1,2 bacaan per detik
        self._bacaan.timeout.connect(self._baca_lagi)
        self._bacaan.start()
        self._semua = QTimer(self, singleShot=True, interval=1100)
        self._semua.timeout.connect(self._selesai_uji)
        self.hitung()

    # --- Mengukur --------------------------------------------------------

    @property
    def terpasang(self):
        """Komponen di antara kedua jepitan, atau None."""
        return self.komponen if set(self.jepit.values()) == {"a", "b"} else None

    def hitung(self):
        self.bacaan = self._ukur()

    def _ukur(self, geser=0):
        k = self.terpasang
        return self.lcr.ukur(k.dut if k else None, self.satu, geser)

    def _baca_lagi(self):
        """Angka terakhirnya sesekali bergerak seperti pada alat asli."""
        if not self.isVisible() or not self.lcr.nyala:
            return
        self._geser_angka = random.choice((-1, 0, 0, 0, 1)) if self.terpasang else 0
        self.bacaan = self._ukur(self._geser_angka)
        self.update()

    def ubah(self):
        self.hitung()
        self.segarkan()
        self.dioperasikan.emit()

    def awal(self, nyala=True, nol=True, komponen=None, rak=(), jepit=True):
        """Menyiapkan meja untuk sebuah soal."""
        for jam in (self._cal, self._mundur, self._semua):
            jam.stop()
        self._uji_layar = False
        self.lcr.awal(nyala, nol)
        self.rak, self.ke_rak = list(rak), 0
        self.ganti_komponen(komponen, jepit)

    # --- Komponen dan jepitan --------------------------------------------

    def ganti_komponen(self, k, jepit=True):
        """Memasang komponen baru. jepit=False: jepitannya dibiarkan terbuka."""
        self.komponen, self.muatan, self.pesan = k, k.muatan if k else 0.0, ""
        self.satu = False
        for w, t in (("merah", "a"), ("hitam", "b")):
            self.jepit[w] = t if jepit and k else None
            self._pose[w] = gl.KAKI[t] if jepit and k else gl.BUKA[w]
        self.hitung()
        self.segarkan()

    def isi_rak(self, daftar):
        self.rak, self.ke_rak = list(daftar), 0
        self.segarkan()

    @property
    def rak_penuh(self):
        """Lebih dari enam: sekat terakhirnya menjadi tombol untuk melihat yang lain."""
        return len(self.rak) > PER_RAK

    @property
    def rak_tampak(self):
        n = PER_RAK - 1 if self.rak_penuh else PER_RAK
        return self.rak[self.ke_rak:self.ke_rak + n]

    def geser_rak(self):
        self.ke_rak += PER_RAK - 1
        if self.ke_rak >= len(self.rak):
            self.ke_rak = 0
        self.bunyi.emit("klik")
        self.segarkan()

    def jepitan(self, cara):
        """cara: "lepas", "satukan", atau "pasang"."""
        if cara == "pasang" and self.komponen is None:
            return
        self.satu, tujuan = cara == "satukan", {"lepas": gl.BUKA, "satukan": gl.SATU}.get(cara)
        for w, t in (("merah", "a"), ("hitam", "b")):
            self.jepit[w] = t if cara == "pasang" else None
            self._gerakkan(w, tujuan[w] if tujuan else gl.KAKI[t])
        self.bunyi.emit("tempel")
        self._tersambung()

    def _tersambung(self):
        """Setelah jepitannya berpindah. Kapasitor yang masih berisi langsung dilepas lagi."""
        self.pesan = ""
        if self.terpasang and self.muatan > MUATAN_AMAN:
            self.pesan = PESAN_MUATAN.format(round(self.muatan))
            self.jepit = {"merah": None, "hitam": None}
            for w in self.jepit:
                self._gerakkan(w, gl.BUKA[w])
            self.bunyi.emit("putus")
            self._jalankan("percik", 700, lambda t: setattr(self, "_percik", 1 - t))
        self.ubah()

    def kosongkan(self):
        """Mengosongkan kapasitornya lewat resistor."""
        self.muatan, self.pesan = 0.0, ""
        self.bunyi.emit("klik")
        self.ubah()

    @property
    def bisa_kosongkan(self):
        """Tombolnya ada untuk setiap elektrolit, berisi atau tidak, supaya tidak membocorkan."""
        return bool(self.komponen and self.komponen.rupa["rupa"] == "elko" and not self.terkunci)

    def _gerakkan(self, warna, tujuan):
        awal = self._pose[warna]

        def langkah(t):
            self._pose[warna] = tuple(a + (b - a) * t for a, b in zip(awal, tujuan))
        if self.isVisible():
            self._jalankan(warna, 260, langkah)
        else:
            self._pose[warna] = tuple(tujuan)

    def _jalankan(self, nama, lama, langkah):
        if nama in self._animasi:
            self._animasi[nama].stop()
        anim = QVariantAnimation(self, duration=lama)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda t: (langkah(t), self.update()))
        self._animasi[nama] = anim
        anim.start()

    # --- Tombol alat -----------------------------------------------------

    def tekan(self, nama):
        mati = not self.lcr.nyala
        berfungsi = self.lcr.tekan(nama, self.bacaan)
        if berfungsi or not mati:
            self.bunyi.emit("bip" if berfungsi else "bip2")
        if nama == "POWER" and self.lcr.nyala and self.isVisible():
            self._uji_layar = True
            self._semua.start()
        if self.lcr.cal.isdigit():
            self._mundur.start()
        self.ubah()
        return berfungsi

    def _mulai_cal(self):
        self._tekan = None
        self.tekan("CAL_LAMA")

    def _detak_cal(self):
        terbuka = not self.satu and not self.terpasang
        if not self.lcr.detak_cal(terbuka, self.satu):
            self._mundur.stop()
            return
        if self.lcr.cal in ("PASS", "FAIL"):
            self._mundur.stop()
            self.bunyi.emit("bip")
            self.ubah()
            return
        self.hitung()
        self.update()

    def _selesai_uji(self):
        self._uji_layar = False
        self.update()

    # Dipakai halaman bersama yang dibuat untuk osiloskop.
    meja = property(lambda self: self)
    sumber = property(lambda self: self)
    tempat = property(lambda self: [None, None])

    def ganti_sumber(self, _):
        self.hitung()

    def pasang(self, *_, **__):
        pass

    # --- Menggambar ------------------------------------------------------

    def segarkan(self):
        self._panel = None
        self.update()

    def ganti_tema(self):
        """Warna mejanya berganti; alatnya tetap."""
        self.lensa.lupa()
        self.lapisan_baru()

    def resizeEvent(self, _):
        self.lensa.lupa()
        self.lensa.terapkan()

    def lapisan_baru(self):
        """Ukuran atau letaknya berubah: semua lapisan digambar lagi."""
        self._belakang = self._panel = None
        self.update()

    def _siapkan(self, p):
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                         | QPainter.SmoothPixmapTransform)
        p.translate(self._geser)
        p.scale(self._skala, self._skala)

    def _lapisan(self, isi, meja=False):
        dpr = self.devicePixelRatioF()
        peta = QPixmap(round(self.width() * dpr), round(self.height() * dpr))
        peta.setDevicePixelRatio(dpr)
        peta.fill(Qt.transparent)
        p = QPainter(peta)
        if meja:
            gambar.meja(p, QRectF(self.rect()))
        self._siapkan(p)
        isi(p)
        p.end()
        return peta

    def _isi_panel(self, p):
        for nama in gl.TOMBOL:
            gl.tombol(p, nama, self._tekan == nama)
        if self.mode_kenali:
            return
        gl.tl21(p)
        if self.rak:
            tampak = self.rak_tampak
            gl.rak(p, tampak, next((i for i, k in enumerate(tampak) if k is self.komponen), None),
                   self.rak_penuh)
        if self.komponen:
            gl.komponen(p, self.komponen.rupa)
        if self.sebut_nama:
            gl.nama_komponen(p, self.komponen.nama if self.komponen else
                             "Klik komponennya untuk melepasnya dari papan" if self.rak else
                             "Tidak ada resistor, kapasitor, atau induktor di papan")
        if self.terkunci:
            return
        keadaan = "satukan" if self.satu else "pasang" if self.terpasang else "lepas"
        for nama, kotak in gl.PIL.items():
            gl.pil(p, kotak, gl.TULISAN_PIL[nama], nama == keadaan,
                   nama != "pasang" or self.komponen is not None)
        if self.bisa_kosongkan:
            gl.pil(p, gl.KOSONGKAN, "Kosongkan lewat resistor", False, awas=self.pesan != "")

    def _isi_layar(self, p):
        gl.isi_layar(p, self.lcr, self.bacaan, self.lcr.lulus_sortir(self.bacaan), self._uji_layar)

    def paintEvent(self, _):
        if self._belakang is None:
            self._belakang = self._lapisan(gl.bodi, meja=True)
        if self._panel is None:
            self._panel = self._lapisan(self._isi_panel)
        p = QPainter(self)
        p.drawPixmap(0, 0, self._belakang)
        p.drawPixmap(0, 0, self._panel)
        self._siapkan(p)
        if not self._besar:
            self._isi_layar(p)
        if not self.mode_kenali:
            self._gambar_kabel(p)
        if self.tunjuk:
            gl.penunjuk(p, self.tunjuk)
        if self._besar:
            self._gambar_besar(p)

    def _gambar_kabel(self, p):
        if self._seret:
            for nama, xy in gl.KAKI.items():
                if self.komponen:
                    gl.titik_tempel(p, xy, self.jepit[self._seret] == nama)
        for w in ("hitam", "merah"):
            gl.kabel(p, w, self._pose[w])
        for w in ("hitam", "merah"):
            gl.jepitan(p, w, self._pose[w])
        if self._percik > 0:
            gl.percikan(p, self._percik)

    def _gambar_besar(self, p):
        self.lensa.siapkan_dasar(p)
        p.fillRect(QRectF(0, 0, gl.LEBAR, gl.TINGGI), QColor(10, 16, 20, 150))
        lebar = 760
        kali = lebar / gl.LAYAR.width()
        p.translate((gl.LEBAR - lebar) / 2, (gl.TINGGI - gl.LAYAR.height() * kali) / 2)
        p.fillRect(QRectF(-8, -8, lebar + 16, gl.LAYAR.height() * kali + 16), QColor("#1d2226"))
        p.scale(kali, kali)
        p.translate(-gl.LAYAR.topLeft())
        self._isi_layar(p)

    # --- Mouse -----------------------------------------------------------

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - self._geser) / self._skala

    def tombol_di(self, titik):
        return next((n for n in gl.TOMBOL
                     if gl.letak_bagian(n).adjusted(-5, -5, 5, 5).contains(titik)), None)

    def bagian_ketik(self):
        """Bagian yang bisa dipilih dengan papan ketik, lihat papan_ketik.py."""
        hasil = [Bagian(isi or "lampu", gl.letak_bagian(n)) for n, (_, _, isi) in gl.TOMBOL.items()]
        hasil.append(Bagian("Layar", gl.LAYAR))
        hasil += [Bagian(gl.TULISAN_PIL[n], kotak) for n, kotak in gl.PIL.items()]
        return hasil + [Bagian(k.nama, gl.rak_di(i)) for i, k in enumerate(self.rak_tampak)]

    def bagian_di(self, titik):
        """Kunci di BAGIAN untuk latihan mengenal panel."""
        nama = self.tombol_di(titik)
        if nama:
            return nama
        for nama in ("JACKGUARD", "JACK-", "JACK+", "SLOT", "layar2", "layar"):
            if gl.letak_bagian(nama).contains(titik):
                return nama
        return ""

    def _jepitan_di(self, titik):
        for w in ("merah", "hitam"):
            x, y = self._pose[w]
            if abs(titik.x() - x) < 16 and -14 < titik.y() - y < 92:
                return w
        return None

    def _pil_di(self, titik):
        if self.terkunci or self.mode_kenali:
            return ""
        if self.bisa_kosongkan and gl.KOSONGKAN.contains(titik):
            return "kosongkan"
        return next((n for n, k in gl.PIL.items() if k.contains(titik)), "")

    def _rak_di(self, titik):
        if self.terkunci or self.mode_kenali:
            return None
        ke = next((i for i in range(PER_RAK) if gl.rak_di(i).contains(titik)), None)
        if ke is None or ke < len(self.rak_tampak):
            return None if ke is None else self.ke_rak + ke
        return -1 if self.rak_penuh and ke == PER_RAK - 1 else None        # -1: tombol lainnya

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        titik = self._ke_gambar(kejadian)
        if self.mode_kenali:
            nama = self.bagian_di(titik)
            if nama:
                self.bagian.emit(nama)
            return
        if gl.LAYAR.contains(titik):
            self._besar = True
            self.update()
            return
        nama = self.tombol_di(titik)
        if nama:
            self._tekan_alat(nama)
            return
        if self.terkunci:
            return
        pil, ke = self._pil_di(titik), self._rak_di(titik)
        if pil == "kosongkan":
            self.kosongkan()
        elif pil:
            self.jepitan(pil)
        elif ke == -1:
            self.geser_rak()
        elif ke is not None:
            self.ambil(ke)
        else:
            self._seret = self._jepitan_di(titik)
            if self._seret:
                self.setCursor(Qt.ClosedHandCursor)

    def ambil(self, ke):
        """Mengambil komponen dari kotaknya dan langsung menjepitnya."""
        self.ganti_komponen(self.rak[ke], jepit=self.rak[ke].muatan <= MUATAN_AMAN)
        self.bunyi.emit("tempel")
        self.ubah()

    def _tekan_alat(self, nama):
        if self.dilarang and nama in self.dilarang:
            return
        self._tekan = nama
        if nama == "CAL" and self.lcr.nyala and not self.lcr.cal:
            self._cal.start()                # ditahan dua detik
            self.segarkan()
            return
        self.tekan(nama)

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret:
            self._seret_jepitan(titik)
            return
        if self._besar:
            return
        if self.mode_kenali:
            bisa = bool(self.bagian_di(titik))
        else:
            bisa = (self.tombol_di(titik) or self._pil_di(titik) or self._rak_di(titik) is not None
                    or not self.terkunci and self._jepitan_di(titik))
        self.setCursor(Qt.CrossCursor if gl.LAYAR.contains(titik) and not self.mode_kenali
                       else Qt.PointingHandCursor if bisa else Qt.ArrowCursor)

    def _seret_jepitan(self, titik):
        w, xy = self._seret, (titik.x(), titik.y() - 20)
        lain = "hitam" if w == "merah" else "merah"
        if w in self._animasi:
            self._animasi[w].stop()
        dekat = min(gl.KAKI, key=lambda n: math.dist(gl.KAKI[n], xy))
        tempat = None
        if (self.komponen and dekat != self.jepit[lain]
                and math.dist(gl.KAKI[dekat], xy) < JARAK_TEMPEL):
            tempat = dekat
        ujung = self._pose[lain]
        satu = self.jepit[lain] is None and math.dist(ujung, xy) < JARAK_TEMPEL + 6
        if satu:
            xy = (ujung[0] + (24 if xy[0] >= ujung[0] else -24), ujung[1])
        self._pose[w] = gl.KAKI[tempat] if tempat else xy
        if (tempat, satu) != (self.jepit[w], self.satu):
            self.jepit[w], self.satu = tempat, satu
            if tempat or satu:
                self.bunyi.emit("tempel")
            self._tersambung()
            if self.pesan:
                self._seret = None
        self.update()

    def mouseReleaseEvent(self, _):
        if self._cal.isActive():
            self._cal.stop()
            self.catatan.emit("Tahan tombol CAL selama dua detik untuk menolkan.")
        self._seret = self._tekan = None
        self._besar = False
        self.unsetCursor()
        self.segarkan()
