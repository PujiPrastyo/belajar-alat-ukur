"""Widget osiloskop: menyatukan gambar, animasi, tombol, kenop, dan probe."""

import json
import math
from dataclasses import replace

from PyQt5.QtCore import (QEasingCurve, QElapsedTimer, QPointF, QRectF, Qt, QTimer,
                          QVariantAnimation, pyqtSignal)
from PyQt5.QtGui import QColor, QImage, QPainter, QPixmap
from PyQt5.QtWidgets import QWidget

import gambar
import gambar_papan
import layar
import sinyal
from bantuan import BAGIAN
from kemajuan import FOLDER
from klip import BAHAYA, KORSLET
from osilo import Osilo
from papan_ketik import Bagian, PapanKetik
from perbesaran import Perbesaran

# Derajat putaran mouse untuk satu langkah kenop.
_LANGKAH = {"volt1": 28, "volt2": 28, "waktu": 24}
JARAK_TEMPEL = 26
DAERAH_PAPAN = QRectF(0, 330, gambar.LEBAR, gambar.TINGGI - 330)     # papan rakit dan probenya
# Hanya tombol kanal dan MATH yang berlampu, seperti di foto alatnya.
_MENYALA = {"CH1": lambda o: o.kanal[0].nyala, "CH2": lambda o: o.kanal[1].nyala,
            "MATH": lambda o: o.math}


class Osiloskop(QWidget):
    dioperasikan = pyqtSignal()   # setiap kali pengguna mengubah sesuatu
    bagian = pyqtSignal(str)      # mode_kenali: bagian yang diklik
    catatan = pyqtSignal(str)
    bunyi = pyqtSignal(str)
    papan = pyqtSignal(float, float)  # papan rakit diklik di titik ini
    putar_papan = pyqtSignal(float, float, int)  # roda mouse diputar di atas papan rakit
    letak_berubah = pyqtSignal(list)  # komponen selesai digeser; isinya bagian papan sebelumnya
    mode_meter = pyqtSignal(str)  # sakelar DCV atau ACV pada multimeter kecil diklik

    def __init__(self, kartu=FOLDER / "kartu_sd"):
        super().__init__()
        self.setMinimumSize(640, 475)
        self.kartu = kartu          # folder yang berperan sebagai kartu SD
        self.setMouseTracking(True)
        self.o = Osilo()
        self.uji = sinyal.Kompensasi()
        self.o.uji = self.uji
        self.o.tulis_kartu = self._tulis_kartu
        self._tutup = False         # layar pembangkit digambar tertutup atau tidak
        self.pilih, self.terpilih = (), None  # tanda di papan rakit: lubang dan nomor komponen
        self.meter = None           # (mode, volt) jika multimeter kecil ada di meja
        self._jarum, self._kilat = 0.0, 0.0
        self._pose_klip = None      # letak klip yang sedang diseret
        self.sumber = sinyal.Pembangkit()
        self.terkunci = False       # panel dan probe tidak bisa disentuh
        self.dilarang = frozenset()  # tombol yang tidak boleh dipakai di sebuah tugas
        self.mode_kenali = False
        self.tunjuk = None
        self.tempat = [None, None]  # "uji", 0, 1, atau None
        self._pose = list(gambar.SIMPAN)
        self._sudut = {n: 37 * i % 360 for i, n in enumerate(gambar.KENOP)}
        self._tekan = None          # nama tombol yang sedang ditekan
        self._seret = None
        self._besar = False         # layar diperbesar selama ditahan
        self._animasi = {}
        self.arus_terlihat = True   # titik bergerak yang menunjukkan arus di papan rakit
        self.gerak_arus = gambar_papan.GerakArus()
        self._mouse = None          # letak mouse di atas papan rakit
        self._sorot, self._petunjuk = None, None    # sambungan yang menyala; tulisan di dekat mouse
        self._pudar = {}            # nama probe atau kabel -> keburaman yang sedang dipakai
        self._belakang = self._panel = None
        self._skala, self._geser = 1.0, QPointF()
        self.papan_ketik = PapanKetik(self)
        self.lensa = Perbesaran(self, gambar.LEBAR, gambar.TINGGI)
        self._jam = QElapsedTimer()
        self._jam.start()
        self.lensa.klik_kanan.connect(self._klik_kanan)
        self._detak = QTimer(self, interval=40, timerType=Qt.PreciseTimer)
        self._detak.timeout.connect(self._maju)
        self._detak.start()

    # --- Waktu -----------------------------------------------------------

    @property
    def kini(self):
        return 1.0 + self._jam.nsecsElapsed() * 1e-9

    def _maju(self):
        lama = self.o.siap
        if self.isVisible() and self._ada_papan:
            bergerak = self._majukan_papan()
            for kotak in () if bergerak else gambar_papan.daerah_led(self.sumber):
                self._perbarui(kotak)    # LED yang berkedip
        if self.isVisible() and self.o.maju(self.kini):
            if not lama:                 # layarnya baru aktif, jadi lampu tombolnya juga
                self._segarkan()
            self._perbarui(gambar.LAYAR if not self._besar else None)

    # --- Meja ------------------------------------------------------------

    def ganti_sumber(self, sumber):
        """Mengganti sinyal di meja. Probe yang terpasang di sana ikut terhubung."""
        self.sumber = sumber
        for i in (0, 1):
            if isinstance(self.tempat[i], int) and self.tempat[i] >= len(sumber.titik):
                self.pasang(i, None)
            elif isinstance(self.tempat[i], int):
                self._pose[i] = self._pose_di(i, self.tempat[i])
        self._hubungkan()
        self._segarkan()

    def atur_klip(self, i, titik):
        """Menjepitkan klip ground kanal i ke sebuah titik, atau None untuk melepasnya."""
        self.sumber.klip[i] = titik
        if titik is not None:
            gawat = self.sumber.keadaan in (KORSLET, BAHAYA)
            self.bunyi.emit("putus" if gawat else "tempel")
            if gawat:
                self._jalankan("kilat", 450, lambda t: setattr(self, "_kilat", 1 - t))
        self.o._ubah()
        self._selesai_ubah()

    def atur_meter(self, mode, volt):
        """Multimeter kecil di meja. volt None: jarumnya diam dan angkanya belum terlihat."""
        self.meter = (mode, volt)
        awal = self._jarum
        akhir = 0.0 if volt is None else abs(volt) / gambar.batas_meter(volt)
        self._jalankan("jarum", 520, lambda t: setattr(self, "_jarum", awal + (akhir - awal) * t))
        self.update()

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

    # --- Kartu SD --------------------------------------------------------

    def _tulis_kartu(self, jenis):
        """Menyimpan gambar layar, data, atau semuanya. Mengembalikan pesan untuk layar."""
        awalan = "A" if jenis == "semua" else "DS"
        akhiran = {"gambar": [".BMP"], "data": [".CSV"], "semua": [".BMP", ".CSV", ".SET"]}[jenis]
        try:
            self.kartu.mkdir(exist_ok=True)
            n = 1
            while any((self.kartu / f"{awalan}{n:04d}{x}").exists() for x in akhiran):
                n += 1
            for x in akhiran:
                berkas = self.kartu / f"{awalan}{n:04d}{x}"
                if x == ".BMP":
                    if not self._gambar_layar().save(str(berkas), "BMP"):
                        raise OSError(berkas)
                elif x == ".CSV":
                    berkas.write_text(self.o.data_csv(), encoding="ascii")
                else:
                    berkas.write_text(json.dumps(self.o.potret()), encoding="utf-8")
        except OSError:
            return "Kartu SD tidak bisa ditulis"
        return f"Tersimpan: {awalan}{n:04d}{akhiran[0] if len(akhiran) == 1 else ''}"

    def _gambar_layar(self):
        citra = QImage(layar.LEBAR * 2, layar.TINGGI * 2, QImage.Format_RGB32)
        p = QPainter(citra)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.scale(2, 2)
        pesan, self.o.pesan = self.o.pesan, ""
        layar.gambar(p, self.o)
        self.o.pesan = pesan
        p.end()
        if self.o.tinta_hemat:
            citra.invertPixels()
        return citra

    def pasang(self, i, tempat, langsung=False):
        """Memindahkan probe kanal i ke 'uji', titik 0, titik 1, atau None (lepas)."""
        self.tempat[i] = None
        self._hubungkan()
        tujuan = self._pose_di(i, tempat)

        def sampai():
            self._pose[i] = tujuan
            self.tempat[i] = tempat
            self._hubungkan()
            self.update()

        lama = self._animasi.get(i)
        if lama:
            lama.stop()
        if langsung or self._pose[i] == tujuan:
            sampai()
            return
        awal = self._pose[i]
        anim = QVariantAnimation(self, duration=420)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.InOutCubic)

        def langkah(t):
            self._pose[i] = tuple(a + (b - a) * t for a, b in zip(awal, tujuan))
            self.update()

        anim.valueChanged.connect(langkah)
        anim.finished.connect(sampai)
        self._animasi[i] = anim
        anim.start()

    def _pose_di(self, i, tempat):
        geser = -7 if i == 0 else 7
        if tempat is None:
            return (gambar.SIMPAN_PAPAN if self._ada_papan else gambar.SIMPAN)[i]
        if tempat == "uji":
            return (gambar.UJI[0] + geser * 0.6, gambar.UJI[1] + 2, 180 + 1.6 * geser)
        x, y = gambar.keluar(self.sumber)[tempat]
        if self._ada_papan:         # condong supaya papannya tidak tertutup
            return (x + geser * 0.2, y + 5, 28 + 18 * i if x < 200 else geser * 4)
        return (x + geser * 0.4, y + 5, geser)

    @property
    def _ada_papan(self):
        return hasattr(self.sumber, "papan")

    @property
    def _ada_kartu(self):
        """Sakelar x1/x10 dan sekrup kompensasi terlihat di meja."""
        return self.meter is None and not self._ada_papan

    def _hubungkan(self):
        for k, tempat in zip(self.o.kanal, self.tempat):
            k.sambung = (None if tempat is None else (self.uji, 0) if tempat == "uji"
                         else (self.sumber, tempat))

    def kirim_pulsa(self):
        self.sumber.tekan(self.kini)
        self.dioperasikan.emit()

    # --- Menggambar ------------------------------------------------------

    def _segarkan(self):
        """Panel berubah: gambar ulang tombol, kenop, dan meja."""
        self._panel = None
        self.update()

    segarkan = _segarkan

    def ganti_tema(self):
        """Warna mejanya berganti; alatnya tetap."""
        self.lensa.lupa()
        self._belakang = self._panel = None
        self.update()

    def _perbarui(self, kotak=None):
        if kotak is None:
            self.update()
            return
        s, g = self._skala, self._geser
        self.update(QRectF(kotak.x() * s + g.x(), kotak.y() * s + g.y(), kotak.width() * s,
                           kotak.height() * s).toAlignedRect().adjusted(-2, -2, 2, 2))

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
        o = self.o
        gambar.daya(p, o.hidup)
        for nama in gambar.TOMBOL:
            lampu = o.siap and _MENYALA.get(nama, lambda _: False)(o)
            gambar.tombol(p, nama, self._tekan == nama, lampu)
        for i in range(5):
            gambar.tombol_fungsi(p, i, self._tekan == i)
        for nama in gambar.KENOP:
            gambar.kenop(p, nama, self._sudut[nama])
        self._isi_meja(p)

    def _isi_meja(self, p):
        """Benda di bawah osiloskop."""
        if self._ada_papan:
            gambar_papan.papan(p, self.sumber, self.pilih, self.terpilih)
            return
        gambar.sumber(p, self.sumber, self._tekan == "pulsa", self.o.sembunyi)
        if self.meter is None:
            for i, k in enumerate(self.o.kanal):
                gambar.kartu(p, i, k)

    def _letak_klip(self, i):
        """Tempat klip ground kanal i digambar, atau None jika tidak terlihat."""
        if self._seret and self._seret[0] == "klip" and self._seret[1] == i:
            return self._pose_klip
        if hasattr(self.sumber, "klip"):
            titik = self.sumber.klip[i]
            if titik is None:
                q = gambar.letak_klip(self._pose[i])
                return q.x(), q.y()
            x, y = gambar.keluar(self.sumber)[titik]
            return x - 6 + 12 * i, y + 6
        if self.tempat[i] == "uji":
            return gambar.TANAH[0] - 6 + 12 * i, gambar.TANAH[1]
        if self.tempat[i] is None:
            return None
        if self._ada_papan:         # klip hitam selalu di rel ground, di dekat probenya
            kolom = min(8, max(1, round((self._pose[i][0] - 152) / 100) + 1))
            x, y = gambar_papan.letak(f"-{kolom}")
            return x + 24 + 12 * i, y + 4
        return gambar.GND[0] - 4 + 8 * i, gambar.GND[1] + 5

    def paintEvent(self, kejadian):
        if self._belakang is None:
            self._belakang = self._lapisan(gambar.bodi, meja=True)
        if self._panel is None or self._tutup != self.o.sembunyi:
            self._tutup = self.o.sembunyi
            self._panel = self._lapisan(self._isi_panel)
        p = QPainter(self)
        p.setClipRegion(kejadian.region())
        p.drawPixmap(0, 0, self._belakang)
        p.drawPixmap(0, 0, self._panel)
        self._siapkan(p)
        if not self._besar:
            gambar.isi_layar(p, self.o)
        self._gambar_kabel(p)
        if self._kilat:
            self._gambar_kilat(p)
        if self.tunjuk:
            self._gambar_penunjuk(p)
        if self._besar:
            self._gambar_besar(p)

    def _gambar_penunjuk(self, p):
        gambar.penunjuk(p, self.tunjuk)

    def _gambar_kabel(self, p):
        """Kabel, probe, dan benda lain di atas meja yang bisa bergerak."""
        if self._ada_papan:
            gambar_papan.led_bergerak(p, self.sumber, self.terpilih, self.kini)
            gambar_papan.sorot(p, self.sumber, self._sorot)
            if self.arus_terlihat:
                self.gerak_arus.gambar(p, self.sumber)
        self._gambar_probe(p)
        if self._ada_papan:         # nilai komponen selalu terbaca, di atas probe
            gambar_papan.label(p, self.sumber)
            if self._petunjuk:
                gambar_papan.petunjuk(p, *self._petunjuk)

    def _gambar_probe(self, p):
        for i in (1, 0):
            p.setOpacity(self._pudar.get(i, 1.0))
            gambar.kabel(p, i, self._pose[i])
        p.setOpacity(1.0)
        if self.o.ext:
            gambar.kabel_sync(p)
        if self.meter is not None:
            gambar.multimeter(p, *self.meter, self._jarum)
        if self._seret and self._seret[0] in ("probe", "klip"):
            self._gambar_sasaran(p)
        for i in (1, 0):
            p.setOpacity(self._pudar.get(i, 1.0))
            gambar.probe(p, i, self._pose[i], self._letak_klip(i))
        p.setOpacity(1.0)

    # --- Papan rakit: menggeser dan memutar komponen ---------------------

    def _bekukan(self):
        """Letak semua komponen dipertahankan, supaya yang lain tidak ikut bergeser."""
        bagian = self.sumber.papan.bagian
        for i, pusat in enumerate(gambar_papan.tata(self.sumber.papan).pusat):
            if pusat and bagian[i].letak != pusat:
                bagian[i] = replace(bagian[i], letak=pusat)

    def _pegang_komponen(self, titik):
        """Badan komponen ditekan. Baru dianggap digeser setelah mouse cukup jauh."""
        i = gambar_papan.bagian_di(self.sumber.papan, titik.x(), titik.y())
        if i is None or self.pilih or self.sumber.papan.bagian[i].jenis == "W":
            return
        x, y = gambar_papan.tengah(self.sumber.papan, i)
        self._seret = "komponen", i, (titik, QPointF(x, y) - titik), []

    def _seret_komponen(self, titik):
        _, i, (awal, geser), sebelum = self._seret
        if not sebelum and math.hypot(titik.x() - awal.x(), titik.y() - awal.y()) < 7:
            return
        bagian = self.sumber.papan.bagian
        if not sebelum:
            sebelum = list(bagian)
            self._seret = "komponen", i, (awal, geser), sebelum
            self.setCursor(Qt.ClosedHandCursor)
            self._bekukan()
        b, tuju = bagian[i], titik + geser
        letak = gambar_papan.di_kisi(b.jenis, tuju.x(), tuju.y(), b.letak[2])
        if letak != b.letak:
            bagian[i] = replace(b, letak=letak)
            self._segarkan()

    def _klik_kanan(self, titik):
        """Klik kanan di badan komponen memutarnya."""
        if not self._ada_papan or self.terkunci or self.pilih or self.mode_kenali:
            return
        bagian = self.sumber.papan.bagian
        i = gambar_papan.bagian_di(self.sumber.papan, titik.x(), titik.y())
        if i is None or bagian[i].jenis == "W":
            return
        sebelum = list(bagian)
        self._bekukan()
        b = bagian[i]
        arah = gambar_papan.putar(b.jenis, b.letak[2])
        if arah == b.letak[2]:
            bagian[:] = sebelum
            return
        bagian[i] = replace(b, letak=(*b.letak[:2], arah))
        self.bunyi.emit("tempel")
        self.letak_berubah.emit(sebelum)
        self._segarkan()

    # --- Papan rakit: arus, sorotan, dan probe yang memudar --------------

    def _semua_pose(self):
        """Pose semua benda yang bisa menutupi papan, menurut namanya."""
        return dict(enumerate(self._pose))

    def _majukan_papan(self):
        """Menggerakkan titik arus dan keburaman probe. True jika papannya perlu digambar ulang."""
        gerak = self.arus_terlihat and self.gerak_arus.maju(self.sumber, self.kini)
        for nama, pose in self._semua_pose().items():
            kini, tuju = self._pudar.get(nama, 1.0), self._keburaman(nama, pose)
            if abs(kini - tuju) > 0.02:
                self._pudar[nama], gerak = kini + (tuju - kini) * 0.35, True
            elif kini != tuju:
                self._pudar[nama], gerak = tuju, True
        if gerak:
            self._perbarui(DAERAH_PAPAN)
        return gerak

    def _keburaman(self, nama, pose):
        """Probe memudar saat mouse di dekatnya, supaya papan di bawahnya terlihat."""
        if self._mouse is None or self._seret:
            return 1.0
        x, y, a = pose[0], pose[1], math.radians(pose[2])
        badan = ((x, y), (x + 100 * math.sin(a), y - 100 * math.cos(a)))
        dekat = gambar_papan.ke_garis(badan, self._mouse.x(), self._mouse.y()) < 48
        return 0.22 if dekat else 1.0

    def _arahkan(self, titik):
        """Mouse bergerak: menyalakan sambungan di bawahnya dan menulis nama kaki IC."""
        di_papan = self._ada_papan and titik is not None and gambar_papan.PAPAN.contains(titik)
        self._mouse = titik if di_papan else None
        sorot = petunjuk = None
        if di_papan and not self._seret:
            x, y = titik.x(), titik.y()
            kaki = gambar_papan.kaki_di(self.sumber, x, y)
            if kaki:
                petunjuk = x, y, gambar_papan.nama_kaki(self.sumber, *kaki)
            if kaki or gambar_papan.bagian_di(self.sumber.papan, x, y) is None:
                sorot = gambar_papan.jaring_di(self.sumber, x, y)
        if (sorot, petunjuk) != (self._sorot, self._petunjuk):
            self._sorot, self._petunjuk = sorot, petunjuk
            self._perbarui(DAERAH_PAPAN)

    def leaveEvent(self, _):
        self._arahkan(None)

    def _gambar_kilat(self, p):
        for i in (0, 1):
            if hasattr(self.sumber, "klip") and self.sumber.klip[i] is not None:
                r = 18 + 60 * self._kilat
                p.setPen(Qt.NoPen)
                for kali, warna in ((1, (255, 170, 40, 90)), (0.6, (255, 226, 120, 150)),
                                    (0.3, (255, 255, 240, 255))):
                    p.setBrush(QColor(*warna[:3], round(warna[3] * self._kilat)))
                    p.drawEllipse(QPointF(*self._letak_klip(i)), r * kali, r * kali)

    def _gambar_besar(self, p):
        self.lensa.siapkan_dasar(p)
        p.fillRect(QRectF(0, 0, gambar.LEBAR, gambar.TINGGI), QColor(10, 16, 20, 150))
        lebar = 840
        kali = lebar / gambar.LAYAR.width()
        p.translate((gambar.LEBAR - lebar) / 2, (gambar.TINGGI - gambar.LAYAR.height() * kali) / 2)
        p.fillRect(QRectF(-8, -8, lebar + 16, gambar.LAYAR.height() * kali + 16),
                   QColor("#1d2226"))
        p.scale(kali, kali)
        p.translate(-gambar.LAYAR.topLeft())
        gambar.isi_layar(p, self.o)

    def _sasaran(self):
        hasil = dict(enumerate(gambar.keluar(self.sumber)))
        if self._seret and self._seret[0] == "klip":
            return hasil
        return {"uji": gambar.UJI, **hasil}

    def _gambar_sasaran(self, p):
        p.setBrush(Qt.NoBrush)
        jenis, i = self._seret[:2]
        for nama, (x, y) in self._sasaran().items():
            aktif = (self.sumber.klip if jenis == "klip" else self.tempat)[i] == nama
            pena = p.pen()
            pena.setColor(QColor("#0b5cad" if aktif else "#4f8fce"))
            pena.setWidthF(4 if aktif else 2)
            p.setPen(pena)
            p.drawEllipse(QPointF(x, y + (8 if nama != "uji" else 0)), 17, 17)

    # --- Papan ketik -----------------------------------------------------

    def bagian_ketik(self):
        """Bagian yang bisa dipilih dengan papan ketik, lihat papan_ketik.py."""
        hasil = [Bagian(n, gambar.daerah(n)) for n in (*gambar.TOMBOL, "POWER")]
        hasil += [Bagian(f"F{i}", QRectF(x - 24, y - 16, 48, 32))
                  for i, (x, y) in enumerate(gambar.FUNGSI, 1)]
        hasil += [Bagian(BAGIAN[n][0], gambar.daerah(n), True) for n in gambar.KENOP]
        hasil.append(Bagian(BAGIAN["layar"][0], gambar.LAYAR))
        for i in (0, 1):
            x, y, _ = self._pose[i]
            hasil.append(Bagian(f"Probe CH{i + 1}", QRectF(x - 16, y - 16, 32, 32), True,
                                putar=lambda arah, i=i: self._geser_probe(i, arah)))
            if self._ada_kartu:
                satu, sepuluh, sekrup = gambar.daerah_kartu(i)
                hasil += [Bagian(f"Probe CH{i + 1} ×1", satu), Bagian(f"Probe CH{i + 1} ×10", sepuluh),
                          Bagian(f"Kompensasi CH{i + 1}", QRectF(sekrup.x() - 20, sekrup.y() - 20, 40,
                                                                40), True)]
        return hasil

    def _geser_probe(self, i, arah):
        """Memindahkan probe ke titik ukur berikutnya. Yang pertama: terlepas."""
        semua = [None, *self._sasaran()]
        self.pasang(i, semua[(semua.index(self.tempat[i]) + arah) % len(semua)], langsung=True)
        self.bunyi.emit("tempel")
        self._selesai_ubah()

    # --- Mencari bagian di bawah mouse -----------------------------------

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - self._geser) / self._skala

    @staticmethod
    def _dekat(titik, x, y, r):
        return math.hypot(titik.x() - x, titik.y() - y) < r

    def _tombol_di(self, titik):
        """Nama tombol, nomor tombol fungsi (0-4), atau None."""
        if self._dekat(titik, *gambar.DAYA, 17):
            return "POWER"
        for nama, (x, y, _) in gambar.TOMBOL.items():
            if abs(titik.x() - x) < 23 and abs(titik.y() - y) < 13:
                return nama
        for i, (x, y) in enumerate(gambar.FUNGSI):
            if abs(titik.x() - x) < 23 and abs(titik.y() - y) < 16:
                return i
        return None

    def _kenop_di(self, titik):
        return next((n for n, (x, y, r, _) in gambar.KENOP.items()
                     if self._dekat(titik, x, y, r + 5)), None)

    def _probe_di(self, titik):
        for i in (0, 1):
            x, y, sudut = self._pose[i]
            a = math.radians(sudut)
            dx, dy = titik.x() - x, titik.y() - y
            sepanjang, samping = dx * math.sin(a) - dy * math.cos(a), dx * math.cos(a) + dy * math.sin(a)
            # Di papan rakit ujungnya dilewati supaya lubang di bawahnya tetap bisa diklik.
            if abs(samping) < 14 and (22 if self._ada_papan else -6) < sepanjang < (
                    gambar.PANJANG_PROBE):
                return i
        return None

    def _klip_di(self, titik):
        """Kanal yang klip ground-nya ada di bawah mouse, atau None."""
        if not hasattr(self.sumber, "klip"):
            return None
        for i in (0, 1):
            x, y = self._letak_klip(i)
            if self._dekat(titik, x, y - 6, 12):
                return i
        return None

    def bagian_di(self, titik):
        """Kunci di bantuan.BAGIAN untuk sebuah titik, atau teks kosong."""
        nama = self._tombol_di(titik)
        if nama is not None:
            return "F" if isinstance(nama, int) else nama
        nama = self._kenop_di(titik)
        if nama:
            return nama
        if gambar.LAYAR.contains(titik):
            return "layar"
        for nama, (x, y) in gambar.BNC.items():
            if self._dekat(titik, x, y, 24):
                return nama
        if self._dekat(titik, *gambar.TANAH, 17):
            return "tanah"
        return "uji" if self._dekat(titik, *gambar.UJI, 17) else ""

    # --- Mouse -----------------------------------------------------------

    def _selesai_ubah(self):
        self._segarkan()
        self.dioperasikan.emit()

    def tekan(self, nama):
        """Menekan tombol panel (nama) atau tombol fungsi (nomor 0-4)."""
        if nama in self.dilarang:
            self.catatan.emit(f"Di tugas ini {nama} tidak boleh dipakai. Atur sendiri kenopnya.")
            return
        self.catatan.emit("" if self.o.hidup or nama == "POWER" else
                          "Osiloskopnya mati. Tekan POWER di kiri bawah untuk menyalakannya.")
        self.bunyi.emit("klik")
        if isinstance(nama, int):
            self.o.tekan_f(nama)
        else:
            self.o.tekan(nama)
        self._selesai_ubah()

    def putar(self, nama, arah):
        self._sudut[nama] = (self._sudut[nama] + arah * _LANGKAH.get(nama, 12)) % 360
        if nama in _LANGKAH:
            self.bunyi.emit("klik")
        self.o.putar(nama, arah)
        self._selesai_ubah()

    def atur_redam(self, i, nilai):
        """Sakelar x1/x10 di badan probe."""
        if self.o.kanal[i].redam != nilai:
            self.o.kanal[i].redam = nilai
            self.bunyi.emit("klik")
            self.o._ubah()
            self._selesai_ubah()

    def atur_komp(self, i, nilai):
        self.o.kanal[i].komp = max(-1.0, min(1.0, nilai))
        self.o._ubah()
        self._selesai_ubah()

    @staticmethod
    def _sudut_ke(titik, x, y):
        return math.degrees(math.atan2(titik.x() - x, y - titik.y()))

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        titik = self._ke_gambar(kejadian)
        if self.mode_kenali:
            nama = self.bagian_di(titik)
            if nama:
                self.bagian.emit(nama)
            return
        if gambar.LAYAR.contains(titik):
            self._besar = self.o.siap
            self.update()
            return
        if self.terkunci:
            return
        i = self._klip_di(titik)
        if i is not None:
            x, y = self._letak_klip(i)
            self._pose_klip = (x, y)
            self._seret = ("klip", i, titik - QPointF(x, y))
            self.setCursor(Qt.ClosedHandCursor)
            self.update()
            return
        i = self._probe_di(titik)
        if i is not None:
            anim = self._animasi.get(i)
            if anim:
                anim.stop()
            x, y, _ = self._pose[i]
            self._seret = ("probe", i, titik - QPointF(x, y))
            self.setCursor(Qt.ClosedHandCursor)
            self.update()
            return
        nama = self._tombol_di(titik)
        if nama is not None:
            self._tekan = nama
            self.tekan(nama)
            return
        nama = self._kenop_di(titik)
        if nama:
            x, y, _, _ = gambar.KENOP[nama]
            self._seret = ("kenop", nama, self._sudut_ke(titik, x, y), 0.0)
            return
        if self.meter is not None:
            for kotak, mode in zip(gambar.tombol_meter(), ("DCV", "ACV")):
                if kotak.contains(titik):
                    self.bunyi.emit("klik")
                    self.mode_meter.emit(mode)
        if self._ada_papan and gambar_papan.PAPAN.contains(titik):
            self._pegang_komponen(titik)
            self.papan.emit(titik.x(), titik.y())
            return
        for i in (0, 1) if self._ada_kartu else ():
            satu, sepuluh, sekrup = gambar.daerah_kartu(i)
            if satu.contains(titik) or sepuluh.contains(titik):
                self.atur_redam(i, 1 if satu.contains(titik) else 10)
                return
            if self._dekat(titik, sekrup.x(), sekrup.y(), 23) and self.o.kanal[i].redam == 10:
                self._seret = ("sekrup", i, self._sudut_ke(titik, sekrup.x(), sekrup.y()), 0.0)
                return
        if hasattr(self.sumber, "tekan") and gambar.TOMBOL_PULSA.contains(titik):
            self._tekan = "pulsa"
            self.bunyi.emit("klik")
            self.kirim_pulsa()
            self._segarkan()

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        self._arahkan(titik)
        if self._seret:
            {"probe": self._seret_probe, "klip": self._seret_klip, "kenop": self._seret_kenop,
             "sekrup": self._seret_sekrup, "komponen": self._seret_komponen}[
                 self._seret[0]](titik)
            return
        if self._besar or self._tekan is not None:
            return
        if self.mode_kenali:
            bisa = bool(self.bagian_di(titik))
        elif gambar.LAYAR.contains(titik):
            self.setCursor(Qt.CrossCursor)
            return
        elif self.terkunci:
            bisa = False
        elif self._klip_di(titik) is not None or self._probe_di(titik) is not None:
            self.setCursor(Qt.OpenHandCursor)
            return
        else:
            bisa = (self._tombol_di(titik) is not None or self._kenop_di(titik)
                    or self.meter is not None and any(k.contains(titik)
                                                      for k in gambar.tombol_meter())
                    or self._ada_papan and (
                        gambar_papan.lubang_di(titik.x(), titik.y()) is not None
                        or gambar_papan.bagian_di(self.sumber.papan, titik.x(),
                                                  titik.y()) is not None)
                    or self._ada_kartu and any(satu.united(sepuluh).contains(titik)
                           or self._dekat(titik, s.x(), s.y(), 23)
                           for satu, sepuluh, s in map(gambar.daerah_kartu, (0, 1)))
                    or hasattr(self.sumber, "tekan") and gambar.TOMBOL_PULSA.contains(titik))
        self.setCursor(Qt.PointingHandCursor if bisa else Qt.ArrowCursor)

    def _putaran(self, titik, x, y):
        """Perubahan sudut sejak gerakan mouse sebelumnya."""
        jenis, nama, lama, sisa = self._seret
        baru = self._sudut_ke(titik, x, y)
        beda = (baru - lama + 180) % 360 - 180
        self._seret = (jenis, nama, baru, sisa + beda)
        return beda

    def _seret_kenop(self, titik):
        nama = self._seret[1]
        x, y, _, _ = gambar.KENOP[nama]
        self._putaran(titik, x, y)
        langkah = _LANGKAH.get(nama, 12)
        while abs(self._seret[3]) >= langkah:
            arah = 1 if self._seret[3] > 0 else -1
            self._seret = (*self._seret[:3], self._seret[3] - arah * langkah)
            self.putar(nama, arah)

    def _seret_sekrup(self, titik):
        i = self._seret[1]
        pusat = gambar.daerah_kartu(i)[2]
        beda = self._putaran(titik, pusat.x(), pusat.y())
        self.atur_komp(i, self.o.kanal[i].komp + beda / 120)

    def _terdekat(self, x, y):
        """Titik ukur terdekat yang masih dalam jangkauan tempel, atau None."""
        semua = self._sasaran()
        nama = min(semua, key=lambda n: math.dist(semua[n], (x, y)))
        return nama if math.dist(semua[nama], (x, y)) < JARAK_TEMPEL else None

    def _seret_klip(self, titik):
        _, i, geser = self._seret
        x = min(max(titik.x() - geser.x(), 20), 910)
        y = min(max(titik.y() - geser.y(), 400), 685)
        tempat = self._terdekat(x, y - 6)
        self._pose_klip = (x, y)
        if tempat is not None:
            tx, ty = self._sasaran()[tempat]
            self._pose_klip = (tx - 6 + 12 * i, ty + 6)
        if tempat != self.sumber.klip[i]:
            self.atur_klip(i, tempat)
        self.update()

    def _seret_probe(self, titik):
        _, i, geser = self._seret
        x = min(max(titik.x() - geser.x(), 20), 910)
        y = min(max(titik.y() - geser.y(), 380), 685)
        tempat = self._terdekat(x, y)
        if tempat is None:
            # Ujung probe berputar perlahan ke atas saat mendekati terminal sinyal uji.
            dekat = max(0.0, 1 - math.hypot(gambar.UJI[0] - x, gambar.UJI[1] - y) / 110)
            self._pose[i] = (x, y, 180 * dekat)
        else:
            self._pose[i] = self._pose_di(i, tempat)
        if tempat != self.tempat[i]:
            self.tempat[i] = tempat
            self._hubungkan()
            self.o._ubah()
            if tempat is not None:
                self.bunyi.emit("tempel")
            self.dioperasikan.emit()
        self.update()

    def mouseReleaseEvent(self, _):
        if self._seret:
            jenis, i = self._seret[:2]
            if jenis == "komponen" and self._seret[3]:
                self.letak_berubah.emit(self._seret[3])
            self._seret = None
            self.unsetCursor()
            if jenis == "probe" and self.tempat[i] is None:
                self.pasang(i, None)
        self._tekan, self._besar = None, False
        self._segarkan()

    def wheelEvent(self, kejadian):
        if self.terkunci or self.mode_kenali:
            return
        if self.meter is not None and gambar.METER.contains(self._ke_gambar(kejadian)):
            return
        titik, arah = self._ke_gambar(kejadian), 1 if kejadian.angleDelta().y() > 0 else -1
        nama = self._kenop_di(titik)
        if nama:
            self.putar(nama, arah)
            return
        if self._ada_papan:
            self.putar_papan.emit(titik.x(), titik.y(), arah)
            return
        for i in (0, 1):
            pusat = gambar.daerah_kartu(i)[2]
            if self._dekat(titik, pusat.x(), pusat.y(), 23) and self.o.kanal[i].redam == 10:
                self.atur_komp(i, round(self.o.kanal[i].komp + 0.04 * arah, 3))
