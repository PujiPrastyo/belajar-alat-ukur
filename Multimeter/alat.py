"""Widget multimeter: menyatukan gambar, animasi, pengukuran, dan mouse.

Ada dua cara pakai:
- peraga(): jarum digerakkan langsung, probe dan sakelar terkunci. Dipakai untuk
  latihan baca skala.
- pasang(): pengguna memegang sendiri probe, sakelar, dan kenop 0 ohm. Jarum
  mengikuti hasil hitungan ukur.py.

Selain itu ada mode_kenali: klik pada alat hanya memberi tahu bagian mana yang
diklik, untuk latihan mengenal alat.
"""

import math

from PyQt5.QtCore import (QEasingCurve, QElapsedTimer, QPointF, QRectF, Qt, QTimer,
                          QVariantAnimation, pyqtSignal)
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PyQt5.QtWidgets import QWidget

import gambar
import gambar_benda
import gambar_papan
import meter
from gambar_rangkaian import SAKELAR
from papan_ketik import Bagian, PapanKetik       # dipinjam dari folder osiloskop
from ukur import Bacaan, Setara, hambatan_arus, ukur
from perbesaran import Perbesaran

# Sifat jarum: seperti pegas dengan peredam, jadi sedikit berayun sebelum diam.
KEKAKUAN = 90.0
REDAMAN = 11.5
REDAMAN_ISI = 19.0    # saat kapasitor terisi: naik tanpa melewati puncaknya
PENAHAN_KIRI, PENAHAN_KANAN = -0.04, 1.04

LENSA_R, LENSA_ZOOM = 82, 2.2
PUTARAN_ADJ = 135     # derajat kenop 0 ohm dari tengah ke ujung
GESER_MEKANIK = 0.05  # jarum bergeser sejauh ini jika sekrup nol diputar penuh
DAYA_LEMAH = 0.8      # kekuatan baterai dalam saat gangguan "baterai"
JARAK_TEMPEL = 20     # ujung probe menempel jika sedekat ini dengan titik sentuh
TEMPAT_SATUKAN = (765, 356)
WARNA = ("hitam", "merah")


class Alat(QWidget):
    terukur = pyqtSignal(object)  # Bacaan, setiap kali hasil ukur berubah
    catatan = pyqtSignal(str)     # pesan singkat tentang cara memakai alat
    bagian = pyqtSignal(str)      # mode_kenali: nama bagian yang diklik
    bunyi = pyqtSignal(str)       # nama suara di suara.py
    ruas = pyqtSignal(object)     # mode_susun: ruas papan rakit yang diklik
    SIMPAN = gambar.SIMPAN        # tempat probe di laci

    def __init__(self):
        super().__init__()
        self.setMinimumSize(620, 460)
        self.setMouseTracking(True)
        self.indeks = meter.INDEKS_OFF
        self.adj = -0.6
        self.sekring = True
        self.benda = None
        self.bacaan = Bacaan("off")
        self.kontak = {w: None for w in WARNA}  # titik benda yang disentuh
        self.menyatu = False                    # kedua ujung probe saling menempel
        self.terkunci = False                   # sakelar tidak bisa diputar
        self.probe_bebas = False                # probe dan 0 ohm bisa digerakkan
        self.sorot_adj = False
        self.sekrup_bebas = False               # sekrup nol bisa diputar
        self.mode_kenali = False
        self.mode_susun = False                 # klik pada papan rakit memasang bagian
        self._ruas_sorot = None
        self.tunjuk = None                      # bagian alat yang diberi bingkai kuning
        self.gangguan = None                    # None, "baterai", "kabel", atau "nol"
        self.mekanik = 0.0                      # putaran sekrup nol, -1 sampai 1

        self._sudut = gambar.sudut_sakelar(self.indeks)
        self._posisi = self._tujuan = self._laju = 0.0
        self._ayunan = None                     # [sisa, tau, sedang naik] saat mengisi kapasitor
        self._batas_sorot, self._kuat_sorot = None, 0.0
        self._pose = dict(self.SIMPAN)
        self._pose_klip = dict(gambar_benda.KLIP_LEPAS)
        self._muncul = 0.0
        self._kilat = 0.0
        self._lensa = None
        self._memutar = False
        self._seret = None                      # (warna, geser) atau ("adj", sudut)

        self._animasi = {}
        self._jam = QElapsedTimer()
        self._detak = QTimer(self, interval=15, timerType=Qt.PreciseTimer)
        self._detak.timeout.connect(self._ayun)
        self._belakang = self._depan = self._peta_sorot = self._peta_lensa = None
        self._skala, self._geser = 1.0, QPointF()
        self.papan_ketik = PapanKetik(self)
        self.lensa = Perbesaran(self, gambar.LEBAR, gambar.TINGGI)

    # --- Sakelar ---------------------------------------------------------

    @property
    def batas(self):
        if self.benda is None:
            return meter.batas_di(self.indeks)
        return meter.batas_di(self.indeks, "CAP" if hasattr(self.benda, "farad")
                              else self.benda.fungsi)

    def putar(self, indeks):
        if indeks == self.indeks:
            return
        self.indeks = indeks
        self.bunyi.emit("klik")
        awal = self._sudut
        jarak = (gambar.sudut_sakelar(indeks) - awal + 180) % 360 - 180

        def langkah(t):
            self._sudut = awal + jarak * t
            self._perbarui(gambar.PANEL)

        self._jalankan("kenop", 260, QEasingCurve.OutBack, langkah)
        self._ukur()

    def putar_ke(self, batas):
        self.putar(meter.indeks_dari(batas))

    # --- Benda dan probe -------------------------------------------------

    def peraga(self, benda, batas, posisi, tempel=True, balik=False):
        """Menampilkan soal baca skala: semuanya terpasang, tidak bisa disentuh.

        tempel=False membiarkan probe di laci. balik=True menukar merah dan hitam.
        """
        self.mode_susun = False
        self.terkunci, self.probe_bebas, self.sorot_adj = True, False, False
        self.sekring, self.gangguan, self.mekanik = True, None, 0.0
        self._ayunan = None
        self._ganti_benda(benda)
        self.putar_ke(batas)
        if not tempel:
            if any(not self._di_laci(w) for w in WARNA) or any(self.kontak.values()):
                self.simpan_probe()
        else:
            merah, hitam = reversed(benda.utama) if balik else benda.utama
            if self.kontak != {"merah": merah, "hitam": hitam}:
                self.tempel(merah, hitam)
        self._arahkan(posisi)

    def gerakkan(self, posisi):
        """Mengubah posisi jarum saat mode peraga, misalnya untuk sinyal yang berubah."""
        self._arahkan(posisi)
        self.update()

    def pasang(self, benda, gangguan=None):
        """Menaruh benda untuk diukur sendiri. Probe kembali ke laci.

        gangguan: kerusakan pada alatnya sendiri, untuk latihan Cek alat.
        """
        self.terkunci, self.probe_bebas = False, True
        self.gangguan = gangguan
        self.mode_susun = False
        self.mekanik, self.sekrup_bebas = 0.0, False
        self.simpan_probe()
        self._ganti_benda(benda)
        self._ukur()

    def pajang(self, benda):
        """Menampilkan benda saja: hanya sakelar yang bisa diputar."""
        self.pasang(benda)
        self.probe_bebas = False
        self.sekring = True
        self._ayunan = None
        self._arahkan(0.0)

    def _ganti_benda(self, benda):
        jenis_lama = self.benda.kunci if self.benda else None
        self.benda = benda
        self._segarkan_klip()
        if benda is not None and benda.kunci != jenis_lama:
            self._muncul = 0.0

            def langkah(t):
                self._muncul = t
                self.update()

            self._jalankan("benda", 280, QEasingCurve.OutCubic, langkah)
        self.update()

    def titik(self, nama):
        return gambar_benda.TITIK[self.benda.kunci][nama]

    def tempel(self, merah=None, hitam=None):
        """Menempelkan probe ke dua titik benda (atau ke titik yang lazim)."""
        if self.benda is None:
            return
        if self.benda.kunci == "HFE" and merah is None:
            self.pasang_klip()
        merah, hitam = merah or self.benda.utama[0], hitam or self.benda.utama[1]
        self._pindah({"merah": self.titik(merah), "hitam": self.titik(hitam)},
                     {"merah": merah, "hitam": hitam})

    def tukar(self):
        """Menukar tempat probe merah dan hitam."""
        if all(self.kontak.values()):
            self.tempel(self.kontak["hitam"], self.kontak["merah"])

    def satukan(self):
        """Menyatukan kedua ujung probe untuk kalibrasi 0 ohm."""
        x, y = TEMPAT_SATUKAN
        self._pindah({"hitam": (x - 2, y), "merah": (x + 2, y)}, menyatu=True)

    def simpan_probe(self):
        self._pindah(None)

    def pasang_klip(self):
        """Memasang kedua klip HFE-6T di tempat yang benar."""
        self.benda.pasang_klip()
        self._segarkan_klip()
        self._ukur()

    def _segarkan_klip(self):
        """Letak klip mengikuti kaki transistor yang dijepitnya."""
        klip = getattr(self.benda, "klip", {})
        self._pose_klip = {w: gambar_benda.TITIK_KLIP[klip[w]] if klip.get(w)
                           else gambar_benda.KLIP_LEPAS[w] for w in WARNA}
        self.update()

    def _pindah(self, ujung, kontak=None, menyatu=False):
        """Menggerakkan probe. Kontak baru berlaku setelah probe sampai."""
        self._seret = None
        self._atur_kontak({w: None for w in WARNA}, False)
        if ujung is None:
            tujuan = dict(self.SIMPAN)
        else:
            tujuan = {w: (*ujung[w], self._miring(w, ujung[w], ujung[self._lawan(w)]))
                      for w in WARNA}
        awal = dict(self._pose)

        def langkah(t):
            for w in WARNA:
                self._pose[w] = tuple(a + (b - a) * t for a, b in zip(awal[w], tujuan[w]))
            self.update()

        def sampai():
            self._atur_kontak(kontak or {w: None for w in WARNA}, menyatu)

        self._jalankan("probe", 560, QEasingCurve.InOutCubic, langkah, sampai)

    @staticmethod
    def _lawan(warna):
        return "merah" if warna == "hitam" else "hitam"

    # CD800a punya probenya sendiri, jadi menggantikan tiga yang berikut ini.

    def _panjang_probe(self, warna):
        return gambar.PANJANG_PROBE

    def _gambar_probe(self, p, warna):
        gambar.probe(p, warna, *self._pose[warna])

    def _gambar_kabel(self, p, warna):
        gambar.kabel(p, warna, self._pose[warna], self.SIMPAN[warna])

    @staticmethod
    def _miring(warna, ujung, lawan):
        """Kemiringan supaya badan kedua probe saling menjauh."""
        arah = 1 if warna == "hitam" else -1
        k = arah if lawan is None else max(-1.0, min(1.0, (lawan[0] - ujung[0]) / 60))
        sudut = 6.0 * k + 9.0 * arah * (1 - abs(k))
        # Ekor probe jangan sampai keluar dari tepi kanan gambar.
        ruang = max(0.0, 915 - ujung[0]) / gambar.PANJANG_PROBE
        return max(sudut, -math.degrees(math.asin(min(1.0, ruang))))

    def _di_laci(self, warna):
        return self._pose[warna][0] < 600

    def _atur_kontak(self, kontak, menyatu):
        if kontak == self.kontak and menyatu == self.menyatu:
            return
        if menyatu or any(kontak[w] and kontak[w] != self.kontak[w] for w in WARNA):
            self.bunyi.emit("tempel")
        self.kontak, self.menyatu = dict(kontak), menyatu
        self._ukur()

    # --- Pengukuran ------------------------------------------------------

    def setel_adj(self, adj):
        self.adj = max(-1.0, min(1.0, adj))
        self._perbarui(gambar.DAERAH_ADJ)
        self._ukur()

    def setel_mekanik(self, nilai):
        """Memutar sekrup nol di bawah kaca."""
        self.mekanik = max(-1.0, min(1.0, nilai))
        self.update()
        self._ukur()

    def ganti_sekring(self):
        self.sekring = True
        self.simpan_probe()
        self._ukur()

    def atur_susun(self, aktif):
        """Papan rakit: True = menyusun bagian, False = mengukur."""
        self.mode_susun, self.probe_bebas = aktif, not aktif
        self._ruas_sorot = None
        if aktif:
            self.simpan_probe()
        self.segarkan()

    def segarkan(self):
        """Menghitung ulang setelah bendanya diubah dari luar."""
        self._ukur()
        self.update()

    def balik_sakelar(self, ruas=None):
        """Sakelar pada gambar rangkaian. ruas: letaknya di papan rakit."""
        if ruas:
            self.benda.balik_sakelar(ruas)
        else:
            self.benda.menyala = not self.benda.menyala
        self.bunyi.emit("klik")
        self._ukur()
        self.update()

    def _setara(self):
        if self.gangguan == "kabel":
            return None  # kabel probe putus: sentuhan apa pun tidak terasa
        merah, hitam = self.kontak["merah"], self.kontak["hitam"]
        if self.menyatu or (merah and merah == hitam):
            return Setara()
        if merah and hitam:
            return self.benda.setara(merah, hitam)
        return None

    def _ukur(self):
        if not self.probe_bebas:
            return  # mode peraga: jarum diatur langsung
        batas, setara = self.batas, self._setara()
        hasil = ukur(batas, setara, self.adj, self.sekring,
                     DAYA_LEMAH if self.gangguan == "baterai" else 1.0)
        if hasil.kode == "pas" and self.kontak["merah"] == self.kontak["hitam"]:
            hasil = Bacaan("nol" if batas.fungsi in ("OHM", "CAP") else "lepas",
                           hasil.posisi, hasil.nilai)
        if hasil.kode == "putus":
            self.sekring = False
            self.bunyi.emit("putus")
            self._nyalakan_kilat()
        mulai_isi = hasil.kode == "ayun" and (self.bacaan.kode, self.bacaan.tau) != (
            "ayun", hasil.tau)
        self.bacaan = hasil
        if hasil.kode != "ayun":
            self._ayunan = None
            # Setelah sekring putus, jarum menghentak dulu lalu jatuh ke nol.
            if hasil.kode == "putus":
                self._ayunan = [hasil.posisi, 0.25, False]
                self._arahkan(0.0)
            else:
                self._arahkan(hasil.posisi)
        elif mulai_isi:
            self._ayunan = [hasil.posisi, max(hasil.tau, 0.02), True]
            self._arahkan(0.0)
        self.update()
        self.terukur.emit(hasil)

    def _nyala(self):
        """Terang lampu pada rangkaian, atau None jika bendanya bukan rangkaian."""
        if not hasattr(self.benda, "nyala"):
            return None
        a, b = self.kontak["merah"], self.kontak["hitam"]
        batas = self.batas
        if a and b and a != b and self.sekring and batas and batas.fungsi == "DCA":
            return self.benda.nyala((a, b, hambatan_arus(batas)))
        return self.benda.nyala()

    # --- Jarum dan animasi -----------------------------------------------

    def _arahkan(self, posisi):
        posisi += GESER_MEKANIK * self.mekanik
        self._tujuan = min(max(posisi, PENAHAN_KIRI - 0.01), 1.03)
        if not self._detak.isActive():
            self._jam.start()
            self._detak.start()

    def _ayun(self):
        sisa = min(self._jam.restart() / 1000, 0.1)
        while sisa > 0:
            dt = min(sisa, 0.004)
            tujuan, redaman = self._tujuan, REDAMAN
            if self._ayunan:
                besar, tau, naik = self._ayunan
                tujuan += besar
                if naik:  # jarum benar-benar sampai ke puncak dulu, baru turun
                    redaman = REDAMAN_ISI
                    self._ayunan[2] = self._posisi < tujuan - 0.002
                else:
                    self._ayunan[0] = besar * math.exp(-dt / tau)
            self._laju += (KEKAKUAN * (tujuan - self._posisi) - redaman * self._laju) * dt
            self._posisi += self._laju * dt
            if not PENAHAN_KIRI <= self._posisi <= PENAHAN_KANAN:  # membentur penahan
                self._posisi = min(max(self._posisi, PENAHAN_KIRI), PENAHAN_KANAN)
                self._laju *= -0.25
            sisa -= dt
        if self._ayunan and self._ayunan[0] < 0.0003:
            self._ayunan = None
        akhir = min(max(self._tujuan, PENAHAN_KIRI), PENAHAN_KANAN)
        if (not self._ayunan and abs(akhir - self._posisi) < 0.0003
                and abs(self._laju) < 0.01):
            self._posisi, self._laju = akhir, 0.0
            self._detak.stop()
        self._perbarui(gambar.JENDELA)

    def sorot(self, batas):
        """Menandai skala yang harus dibaca. None = tanpa tanda."""
        if batas == self._batas_sorot:
            return
        self._batas_sorot = batas
        self._peta_sorot = None
        self._kuat_sorot = 0.0

        def langkah(t):
            self._kuat_sorot = t
            self._perbarui(gambar.JENDELA)

        self._jalankan("sorot", 300, QEasingCurve.OutCubic, langkah)

    def _nyalakan_kilat(self):
        def langkah(t):
            self._kilat = 1 - t
            self.update()

        self._jalankan("kilat", 420, QEasingCurve.OutQuad, langkah)

    def _jalankan(self, nama, durasi, kurva, langkah, selesai=None):
        if nama in self._animasi:
            self._animasi[nama].stop()
            self._animasi[nama].deleteLater()
        anim = QVariantAnimation(self, duration=durasi)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(kurva)
        anim.valueChanged.connect(langkah)
        if selesai:
            anim.finished.connect(selesai)  # tidak dipicu oleh stop()
        self._animasi[nama] = anim
        anim.start()

    # --- Menggambar ------------------------------------------------------

    def _perbarui(self, kotak):
        """Menggambar ulang satu bagian saja supaya animasi tetap ringan."""
        s, g = self._skala, self._geser
        self.update(QRectF(kotak.x() * s + g.x(), kotak.y() * s + g.y(),
                           kotak.width() * s, kotak.height() * s)
                    .toAlignedRect().adjusted(-4, -4, 4, 4))

    def ganti_tema(self):
        """Warna mejanya berganti; alatnya tetap."""
        self.lensa.lupa()
        self._belakang = self._depan = self._peta_sorot = self._peta_lensa = None
        self.update()

    def resizeEvent(self, _):
        self.lensa.lupa()
        self.lensa.terapkan()

    def lapisan_baru(self):
        """Ukuran atau letaknya berubah: semua lapisan digambar lagi."""
        self._belakang = self._depan = self._peta_sorot = self._peta_lensa = None
        self.update()

    def _siapkan(self, p, skala=True):
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                         | QPainter.SmoothPixmapTransform)
        if skala:
            p.translate(self._geser)
            p.scale(self._skala, self._skala)

    def _lapisan(self, *fungsi, meja=False):
        """Bagian yang tidak bergerak digambar sekali lalu disimpan."""
        dpr = self.devicePixelRatioF()
        peta = QPixmap(round(self.width() * dpr), round(self.height() * dpr))
        peta.setDevicePixelRatio(dpr)
        peta.fill(Qt.transparent)
        p = QPainter(peta)
        self._siapkan(p, skala=False)
        if meja:
            gambar.meja(p, QRectF(self.rect()))
        self._siapkan(p)
        for f in fungsi:
            f(p)
        p.end()
        return peta

    def paintEvent(self, kejadian):
        if self._belakang is None:
            self._belakang = self._lapisan(gambar.bodi, gambar.pelat, gambar.panel, meja=True)
            self._depan = self._lapisan(gambar.kaca)
        p = QPainter(self)
        p.setClipRegion(kejadian.region())
        p.drawPixmap(0, 0, self._belakang)
        self._siapkan(p)

        self._gambar_jarum(p)
        p.save()
        p.resetTransform()
        p.drawPixmap(0, 0, self._depan)
        p.restore()
        gambar.sekrup(p, self.mekanik * 80)
        gambar.kenop_adj(p, self.adj * PUTARAN_ADJ, self.sorot_adj)
        gambar.label_terpilih(p, self.indeks)
        gambar.kenop(p, self._sudut)

        self._gambar_benda(p)
        if self._kilat:
            self._gambar_kilat(p)
        if self.tunjuk:
            gambar.penunjuk(p, self.tunjuk)
        if self._lensa:
            self._gambar_lensa(p)

    def _gambar_benda(self, p):
        """Benda yang diukur, dengan kabel di belakangnya dan probe di depannya."""
        for warna in WARNA:
            self._gambar_kabel(p, warna)
        if self.benda:
            p.save()
            p.setOpacity(self._muncul)
            p.translate(0, -18 * (1 - self._muncul))
            gambar_benda.benda(p, self.benda, self._nyala(), self._ruas_sorot)
            if self.benda.kunci == "HFE":
                for warna in WARNA:
                    gambar_benda.klip(p, warna, *self._pose_klip[warna])
            p.restore()
        if self._seret and self._seret[0] not in ("adj", "sekrup"):
            self._gambar_sasaran(p)
        for warna in WARNA:
            self._gambar_probe(p, warna)

    def _gambar_jarum(self, p):
        p.save()
        p.setClipRect(gambar.JENDELA, Qt.IntersectClip)
        if self._batas_sorot:
            if self._peta_sorot is None:
                self._peta_sorot = self._lapisan(
                    lambda q: gambar.sorotan(q, self._batas_sorot))
            p.save()
            p.resetTransform()
            p.setOpacity(self._kuat_sorot)
            p.drawPixmap(0, 0, self._peta_sorot)
            p.restore()
        gambar.jarum(p, self._posisi)
        p.restore()

    def _gambar_sasaran(self, p):
        """Cincin di titik yang bisa disentuh, selama probe diseret."""
        p.setBrush(Qt.NoBrush)
        jenis = self._seret[0]
        if jenis in WARNA:
            dekat, sasaran = self.kontak[jenis], self._sasaran(jenis)
        else:
            dekat, sasaran = self.benda.klip[jenis[5:]], gambar_benda.TITIK_KLIP
        for nama, (x, y) in sasaran.items():
            aktif = nama == dekat or (nama is None and self.menyatu)
            p.setPen(QPen(QColor("#0b5cad" if aktif else "#4f8fce"), 4 if aktif else 2))
            p.drawEllipse(QPointF(x, y), 15, 15)

    def _gambar_kilat(self, p):
        """Percikan di ujung probe saat sekring putus."""
        for warna in WARNA:
            pusat = QPointF(*self._pose[warna][:2])
            r = 20 + 50 * self._kilat
            cahaya = QRadialGradient(pusat, r)
            cahaya.setColorAt(0, QColor(255, 255, 235, round(255 * self._kilat)))
            cahaya.setColorAt(0.3, QColor(255, 196, 60, round(200 * self._kilat)))
            cahaya.setColorAt(1, QColor(255, 150, 30, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(cahaya)
            p.drawEllipse(pusat, r, r)

    def _gambar_lensa(self, p):
        """Kaca pembesar, muncul selama tombol mouse ditahan di papan skala."""
        t = self._lensa
        lingkaran = QPainterPath()
        lingkaran.addEllipse(t, LENSA_R, LENSA_R)
        for lebar in (18, 13, 8):
            p.strokePath(lingkaran.translated(3, 6), QPen(QColor(0, 0, 0, 34), lebar))
        p.save()
        p.setClipPath(lingkaran, Qt.IntersectClip)
        p.fillPath(lingkaran, QColor("#e9e6dc"))
        p.translate(t)
        p.scale(LENSA_ZOOM, LENSA_ZOOM)
        p.translate(-t)
        p.drawPixmap(gambar.JENDELA, self._papan_besar(), QRectF(self._papan_besar().rect()))
        p.setClipRect(gambar.JENDELA, Qt.IntersectClip)
        gambar.jarum(p, self._posisi)
        p.restore()
        p.strokePath(lingkaran, QPen(QColor("#20262a"), 6))
        p.strokePath(lingkaran, QPen(QColor(255, 255, 255, 120), 1.5))

    def _papan_besar(self):
        """Papan skala yang sudah diperbesar, disimpan supaya lensa bergerak mulus."""
        kunci = (self._batas_sorot, self._skala)
        if self._peta_lensa is None or self._peta_lensa[0] != kunci:
            z = LENSA_ZOOM * self._skala * self.devicePixelRatioF()
            kotak = gambar.JENDELA
            peta = QPixmap(math.ceil(kotak.width() * z), math.ceil(kotak.height() * z))
            q = QPainter(peta)
            self._siapkan(q, skala=False)
            q.scale(peta.width() / kotak.width(), peta.height() / kotak.height())
            q.translate(-kotak.topLeft())
            gambar.pelat(q)
            if self._batas_sorot:
                gambar.sorotan(q, self._batas_sorot)
            q.end()
            self._peta_lensa = (kunci, peta)
        return self._peta_lensa[1]

    # --- Mouse -----------------------------------------------------------

    def _ke_gambar(self, kejadian):
        return (QPointF(kejadian.pos()) - self._geser) / self._skala

    def _indeks_di(self, titik):
        """Posisi sakelar terdekat, atau None jika di luar sakelar."""
        d = titik - gambar.KENOP
        if not 14 < math.hypot(d.x(), d.y()) < 134:
            return None
        arah = math.degrees(math.atan2(d.x(), -d.y()))
        return min(range(len(meter.POSISI_SAKELAR)),
                   key=lambda i: abs((arah - gambar.sudut_sakelar(i) + 180) % 360 - 180))

    @staticmethod
    def _di_adj(titik):
        d = titik - gambar.ADJ
        return math.hypot(d.x(), d.y()) < gambar.R_ADJ + 5

    def _probe_di(self, titik):
        """Warna probe di bawah mouse, atau None. Merah digambar paling atas."""
        for warna in reversed(WARNA):
            x, y, sudut = self._pose[warna]
            a = math.radians(sudut)
            dx, dy = titik.x() - x, titik.y() - y
            sepanjang = -dx * math.sin(a) + dy * math.cos(a)
            samping = dx * math.cos(a) + dy * math.sin(a)
            if abs(samping) < 15 and -8 < sepanjang < self._panjang_probe(warna):
                return warna
        return None

    def _di_sakelar_rangkaian(self, titik):
        return (self.benda is not None and self.benda.kunci in SAKELAR
                and SAKELAR[self.benda.kunci].contains(titik))

    def _saklar_papan_di(self, titik):
        """Ruas papan rakit di bawah mouse yang berisi sakelar, atau None."""
        if self.benda is None or self.benda.kunci != "RAKIT":
            return None
        ruas = gambar_papan.ruas_di(titik)
        return ruas if ruas and self.benda.isi.get(ruas, [""])[0] == "SAKLAR" else None

    @staticmethod
    def _di_sekrup(titik):
        d = titik - gambar.SEKRUP
        return math.hypot(d.x(), d.y()) < 17

    def _klip_di(self, titik):
        """Warna klip HFE-6T di bawah mouse, atau None."""
        if self.benda is None or self.benda.kunci != "HFE":
            return None
        for warna in reversed(WARNA):
            x, y = self._pose_klip[warna]
            if math.hypot(titik.x() - (x - 12), titik.y() - (y + 4)) < 16:
                return warna
        return None

    def bagian_ketik(self):
        """Bagian yang bisa dipilih dengan papan ketik, lihat papan_ketik.py."""
        kotak = {n: gambar.BAGIAN[n][1] for n in ("sakelar", "adj", "sekrup")}
        return [Bagian("Sakelar pemilih", kotak["sakelar"], True, gambar.KENOP + QPointF(0, -50)),
                Bagian("Kenop 0Ω ADJ", kotak["adj"], True),
                Bagian("Sekrup pengatur nol", kotak["sekrup"], True)]

    def bagian_di(self, titik):
        """Nama bagian alat (kunci di gambar.BAGIAN), atau teks kosong."""
        if self._di_adj(titik):
            return "adj"
        if self._di_sekrup(titik):
            return "sekrup"
        probe = self._probe_di(titik)
        if probe:
            return probe
        if gambar.JENDELA.contains(titik):
            return "papan"
        indeks = self._indeks_di(titik)
        d = titik - gambar.KENOP
        if math.hypot(d.x(), d.y()) < gambar.R_KENOP + 4:
            return "sakelar"
        if indeks is None:
            return ""
        batas = meter.batas_di(indeks)
        nama = "OFF" if batas is None else batas.fungsi
        return nama if nama in gambar.BAGIAN and indeks != meter.INDEKS_C else ""

    def _pilih(self, indeks):
        if indeks == self.indeks:
            return
        if (self.benda is not None and self.benda.bertegangan
                and all(self.kontak.values())):
            self.catatan.emit("Di alat asli, lepaskan probe dulu sebelum memutar sakelar.")
        else:
            self.catatan.emit("")
        self.putar(indeks)

    def _sasaran(self, warna):
        """Titik yang bisa disentuh probe ini. Kunci None = ujung probe lawan."""
        sasaran = dict(gambar_benda.TITIK[self.benda.kunci]) if self.benda else {}
        lawan = self._lawan(warna)
        if not self._di_laci(lawan) and self.kontak[lawan] is None:
            x, y, _ = self._pose[lawan]
            sasaran[None] = (x + (4 if warna == "merah" else -4), y)
        return sasaran

    def _seret_probe(self, titik):
        warna, geser = self._seret
        x = min(max(titik.x() - geser.x(), min(s[0] for s in self.SIMPAN.values()) - 8), 915)
        y = min(max(titik.y() - geser.y(), 40), 420)
        kontak, menyatu = dict(self.kontak), False
        kontak[warna] = None
        for nama, (tx, ty) in self._sasaran(warna).items():
            if math.hypot(tx - x, ty - y) < JARAK_TEMPEL:
                x, y = tx, ty
                kontak[warna], menyatu = nama, nama is None
                break
        lawan = self._lawan(warna)
        ujung_lawan = None if self._di_laci(lawan) else self._pose[lawan][:2]
        keluar = min(1.0, max(0.0, (x - 560) / 60))  # tegak selama masih di laci
        self._pose[warna] = (x, y, self._miring(warna, (x, y), ujung_lawan) * keluar)
        if ujung_lawan:
            self._pose[lawan] = (*ujung_lawan, self._miring(lawan, ujung_lawan, (x, y)))
        self._atur_kontak(kontak, menyatu)
        self.update()

    def _seret_klip(self, titik):
        warna, geser = self._seret[0][5:], self._seret[1]
        x = min(max(titik.x() - geser.x(), 625), 915)
        y = min(max(titik.y() - geser.y(), 40), 420)
        kaki = None
        for nama, (tx, ty) in gambar_benda.TITIK_KLIP.items():
            if math.hypot(tx - x, ty - y) < JARAK_TEMPEL:
                x, y, kaki = tx, ty, nama
                break
        self._pose_klip[warna] = (x, y)
        if kaki != self.benda.klip[warna]:
            self.benda.klip[warna] = kaki
            if kaki:
                self.bunyi.emit("tempel")
            self._ukur()
        self.update()

    def _lepas_probe(self, warna):
        """Dijatuhkan di atas bodi alat: kembali ke laci. Selain itu tetap di meja."""
        if not self._di_laci(warna):
            return
        awal, tujuan = self._pose[warna], self.SIMPAN[warna]

        def langkah(t):
            self._pose[warna] = tuple(a + (b - a) * t for a, b in zip(awal, tujuan))
            self.update()

        self._jalankan("probe", 260, QEasingCurve.OutCubic, langkah)

    @staticmethod
    def _sudut_putar(titik, pusat):
        d = titik - pusat
        return math.degrees(math.atan2(d.x(), -d.y()))

    def mousePressEvent(self, kejadian):
        if kejadian.button() != Qt.LeftButton:
            return
        titik = self._ke_gambar(kejadian)
        if self.mode_kenali:
            nama = self.bagian_di(titik)
            if nama:
                self.bagian.emit(nama)
            return
        if self.mode_susun:
            ruas = gambar_papan.ruas_di(titik)
            if ruas:
                self.ruas.emit(ruas)
                return
        if self.probe_bebas:
            if self._di_adj(titik):
                self._seret = ("adj", self._sudut_putar(titik, gambar.ADJ))
                return
            if self.sekrup_bebas and self._di_sekrup(titik):
                self._seret = ("sekrup", self._sudut_putar(titik, gambar.SEKRUP))
                return
            if self._tekan_benda(titik):
                return
        if gambar.JENDELA.contains(titik):
            self._lensa = titik
            self.update()
            return
        indeks = self._indeks_di(titik)
        if self.terkunci or indeks is None:
            return
        self._memutar = True
        self._pilih(indeks)

    def _tekan_benda(self, titik):
        """Memegang klip atau probe, atau menekan sakelar pada bendanya. True jika ada."""
        klip = self._klip_di(titik)
        if klip:
            self._seret = ("klip_" + klip, titik - QPointF(*self._pose_klip[klip]))
            self.setCursor(Qt.ClosedHandCursor)
            self.update()
            return True
        warna = self._probe_di(titik)
        if warna:
            animasi = self._animasi.get("probe")
            if animasi and animasi.state() == QVariantAnimation.Running:
                return True
            x, y, _ = self._pose[warna]
            self._seret = (warna, titik - QPointF(x, y))
            self.setCursor(Qt.ClosedHandCursor)
            self.update()
            return True
        saklar = self._saklar_papan_di(titik)
        if saklar or self._di_sakelar_rangkaian(titik):
            self.balik_sakelar(saklar)
            return True
        return False

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret:
            jenis = self._seret[0]
            if jenis in ("adj", "sekrup"):
                sudut = self._sudut_putar(titik, gambar.ADJ if jenis == "adj"
                                          else gambar.SEKRUP)
                beda = (sudut - self._seret[1] + 180) % 360 - 180
                self._seret = (jenis, sudut)
                if jenis == "adj":
                    self.setel_adj(self.adj + beda / PUTARAN_ADJ)
                else:
                    self.setel_mekanik(self.mekanik + beda / 160)
            elif jenis.startswith("klip_"):
                self._seret_klip(titik)
            else:
                self._seret_probe(titik)
            return
        if self._lensa:
            kotak = gambar.JENDELA
            self._lensa = QPointF(min(max(titik.x(), kotak.left()), kotak.right()),
                                  min(max(titik.y(), kotak.top()), kotak.bottom()))
            self.update()
            return
        ruas = gambar_papan.ruas_di(titik) if self.mode_susun else None
        if ruas != self._ruas_sorot:
            self._ruas_sorot = ruas
            self.update()
        indeks = self._indeks_di(titik)
        if self._memutar and indeks is not None:
            self._pilih(indeks)
        if self.mode_kenali:
            self.setCursor(Qt.PointingHandCursor if self.bagian_di(titik) else Qt.ArrowCursor)
        elif self.probe_bebas and (self._klip_di(titik) or self._probe_di(titik)):
            self.setCursor(Qt.OpenHandCursor)
        elif self.probe_bebas and (self._di_adj(titik)
                                   or self.sekrup_bebas and self._di_sekrup(titik)
                                   or self._di_sakelar_rangkaian(titik)
                                   or self._saklar_papan_di(titik)) or ruas:
            self.setCursor(Qt.PointingHandCursor)
        elif gambar.JENDELA.contains(titik):
            self.setCursor(Qt.CrossCursor)
        elif indeks is not None and not self.terkunci:
            self.setCursor(Qt.PointingHandCursor)
        else:
            self.unsetCursor()

    def mouseReleaseEvent(self, _):
        self._memutar = False
        if self._seret:
            nama, self._seret = self._seret[0], None
            if nama in WARNA:
                self._lepas_probe(nama)
            elif nama.startswith("klip_"):
                self._segarkan_klip()  # yang tidak menjepit kaki kembali ke kotaknya
            self.unsetCursor()
            self.update()
        if self._lensa:
            self._lensa = None
            self.update()

    def wheelEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        arah = 1 if kejadian.angleDelta().y() > 0 else -1
        if self.probe_bebas and self._di_adj(titik):
            self.setel_adj(self.adj + 0.02 * arah)
            return
        if self.sekrup_bebas and self._di_sekrup(titik):
            self.setel_mekanik(self.mekanik + 0.04 * arah)
            return
        if self.terkunci or self._indeks_di(titik) is None:
            return
        self._pilih((self.indeks - arah) % len(meter.POSISI_SAKELAR))
