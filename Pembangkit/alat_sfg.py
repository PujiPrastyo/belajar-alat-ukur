"""Meja berisi SFG-2110 dan GDS-1022 yang tersambung kabel BNC. Semuanya bisa dioperasikan."""

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtWidgets import QToolTip

import gambar_sfg as gs
from alat import Osiloskop
from papan_ketik import Bagian
from sfg import GERBANG, Meja, Sfg

KECIL = ("ampl", "offset", "cmos", "span", "waktu")     # kenop yang bisa ditarik


class MejaSfg(Osiloskop):
    ada_beban = True             # beban 50 ohm bisa dipasang di sebelah kanan

    def __init__(self, kartu, sfg=None):
        self.sfg = sfg or Sfg()
        self.meja = Meja(self.sfg)
        self._tekan_sfg, self._gerak, self._sudut_edit = None, 0.0, 40.0
        self._layar_lama = None
        self.pemberitahuan = ""
        super().__init__(kartu)
        self.judul_kotak = "Kotak uji"
        self._pose = [(*xy, 0) for xy in gs.SIMPAN]
        self.o.meja = self.meja
        self.sumber = self.meja
        self.atur_kabel()

    def atur_kabel(self):
        """Kabel BNC langsung, bukan probe: faktornya selalu 1."""
        for k in self.o.kanal:
            k.redam, k.probe, k.komp = 1, 1, 0.0

    def ganti_kotak(self, kotak, judul="Kotak uji"):
        """Memasang kotak uji di antara SFG dan osiloskop, atau None untuk mengambilnya."""
        if kotak is not None:
            self.meja.ganti_luar(None)       # keduanya memakai tempat yang sama
        self.meja.kotak, self.judul_kotak = kotak, judul
        if kotak is None:
            for i in (0, 1):
                if self.tempat[i] == 2:
                    self.pasang(i, None)
        self.o._ubah()
        self._segarkan()

    def sfg_berubah(self):
        self.o._ubah()
        self._selesai_ubah()

    # --- Letak ujung kabel -----------------------------------------------

    def _sasaran(self):
        hasil = dict(gs.KELUAR)
        if self.meja.kotak is not None:
            hasil[2] = gs.KELUAR_KOTAK
        return hasil

    def _pose_di(self, i, tempat):
        x, y = gs.SIMPAN[i] if tempat is None else {**gs.KELUAR, 2: gs.KELUAR_KOTAK}[tempat]
        # Dua kabel di colokan yang sama digambar bersebelahan, seperti memakai konektor T.
        lain = tempat is not None and self.tempat[1 - i] == tempat
        penuh = tempat == 0 and self.meja.kotak is not None
        return x + ((-10, 10)[i] if lain or penuh else 0), y + (12 if penuh else 0), 0

    def _letak_klip(self, i):
        return None

    def _klip_di(self, titik):
        return None

    def _probe_di(self, titik):
        return next((i for i in (0, 1) if self._dekat(titik, *self._pose[i][:2], 17)), None)

    @property
    def _ada_kartu(self):
        return False

    # --- Menggambar ------------------------------------------------------

    def _isi_meja(self, p):
        s, luar = self.sfg, self.meja.luar
        if luar is not None and luar.tujuan == "mod":
            gs.kabel_luar(p, "mod")
        gs.bodi(p)
        for nama in gs.TOMBOL:
            gs.tombol(p, nama, self._tekan_sfg == nama, nama == "SHIFT" and s.shift and s.nyala)
        gs.wave(p, self._tekan_sfg == "WAVE")
        gs.power(p, s.nyala)
        gs.kenop(p, "edit", self._sudut_edit)
        for nama in KECIL:
            gs.kenop(p, nama, self._sudut_kecil(nama), getattr(s, f"{nama}_tarik"))
        if self.ada_beban:
            gs.beban(p, self.meja.beban)
        if self.meja.kotak is not None:
            gs.kotak_uji(p, self.judul_kotak)
            gs.kabel_kotak(p)
        elif luar is not None:
            gs.sinyal_luar(p, luar)
            if luar.tujuan == "counter":
                gs.kabel_luar(p, "counter")

    def _sudut_kecil(self, nama):
        x = getattr(self.sfg, nama)
        return -135 + 270 * ((x + 1) / 2 if nama == "offset" else x)

    def _gambar_kabel(self, p):
        gs.isi_layar(p, self.sfg)
        for i in (1, 0):
            gs.kabel(p, i, self._pose[i])
        if self._seret and self._seret[0] == "probe":
            self._gambar_sasaran(p)
        for i in (1, 0):
            gs.colok(p, i, self._pose[i])

    def _gambar_sasaran(self, p):
        i = self._seret[1]
        p.setBrush(Qt.NoBrush)
        for nama, (x, y) in self._sasaran().items():
            pena = p.pen()
            pena.setColor(Qt.blue if self.tempat[i] == nama else Qt.darkCyan)
            pena.setWidthF(4 if self.tempat[i] == nama else 2)
            p.setPen(pena)
            p.drawEllipse(QPointF(x, y), 21, 21)

    def _gambar_penunjuk(self, p):
        gs.penunjuk(p, self.tunjuk)

    def _maju(self):
        super()._maju()
        self.sfg.detak(self.kini)
        baru = self.sfg.layar()
        if baru != self._layar_lama and self.isVisible():
            self._layar_lama = baru
            self._perbarui(gs.JENDELA)

    # --- Mouse -----------------------------------------------------------

    def tombol_sfg_di(self, titik):
        for nama, (x, y, *_) in gs.TOMBOL.items():
            if abs(titik.x() - x) < 16 and abs(titik.y() - y) < 11:
                return nama
        if abs(titik.x() - gs.WAVE[0]) < 19 and abs(titik.y() - gs.WAVE[1]) < 12:
            return "WAVE"
        return "POWER" if self._dekat(titik, *gs.POWER, 19) else None

    def kenop_sfg_di(self, titik):
        return next((n for n, (x, y, r) in gs.KENOP.items()
                     if self._dekat(titik, x, y, r + 5)), None)

    def bagian_ketik(self):
        kenop = {"edit": "kenop EDIT", "cmos": "kenop TTL/CMOS", "offset": "kenop OFFSET",
                 "ampl": "kenop AMPL", "span": "kenop SWEEP SPAN", "waktu": "kenop SWEEP TIME"}
        tombol = {"KIRI": "SFG ◀", "KANAN": "SFG ▶"}
        return (super().bagian_ketik()
                + [Bagian(tombol.get(n, f"SFG {n}"), self._kotak_tombol(n))
                   for n in (*gs.TOMBOL, "WAVE", "POWER")]
                + [Bagian(isi, gs.letak_bagian(n), True) for n, isi in kenop.items()])

    @staticmethod
    def _kotak_tombol(nama):
        if nama in ("KIRI", "KANAN"):
            x, y = gs.TOMBOL[nama][:2]
            return QRectF(x - 16, y - 11, 32, 22)
        return gs.letak_bagian(nama)

    def bagian_di(self, titik):
        """Kunci di BAGIAN untuk latihan mengenal panel."""
        nama = self.kenop_sfg_di(titik) or self.tombol_sfg_di(titik)
        if nama:
            return "kursor" if nama in ("KIRI", "KANAN") else nama
        for k, (x, y) in gs.KELUAR.items():
            if self._dekat(titik, x, y, 21):
                return ("keluar", "keluar_ttl")[k]
        if self._dekat(titik, *gs.COUNTER, 17):
            return "counter"
        return "layar" if gs.JENDELA.contains(titik) else ""

    def tekan_sfg(self, nama):
        self.bunyi.emit("klik")
        if self.sfg.shift and nama == "7" and self.sfg.duty_terkunci:
            self._beri_tahu(QPointF(*gs.TOMBOL[nama][:2]),
                            "Saat SWEEP atau FM menyala, duty selalu 50%.")
        self.sfg.tekan(nama)
        self.sfg_berubah()

    def _beri_tahu(self, titik, pesan):
        """Keterangan singkat di dekat bagian yang disentuh."""
        self.pemberitahuan = pesan
        tempat = titik * self._skala + self._geser
        QToolTip.showText(self.mapToGlobal(tempat.toPoint()), pesan, self)

    def ganti_luar(self, luar):
        """Memasang kotak sinyal luar (menggantikan kotak uji), atau None untuk mengambilnya."""
        if luar is not None and self.meja.kotak is not None:
            self.ganti_kotak(None)
        self.meja.ganti_luar(luar)
        self.o._ubah()
        self._segarkan()

    def sambung_luar(self, tujuan):
        self.bunyi.emit("tempel")
        self.meja.sambung_luar(tujuan)
        self.sfg_berubah()

    def atur_kenop(self, nama, nilai):
        self.sfg.atur(nama, nilai)
        self.sfg_berubah()

    def tarik_kenop(self, nama):
        self.bunyi.emit("tempel")
        self.sfg.tarik(nama)
        self.sfg_berubah()

    def putar_edit(self, arah):
        self._sudut_edit = (self._sudut_edit + 15 * arah) % 360
        self.sfg.putar(arah)
        if self.sfg.hitung and self.sfg.nyala:
            detik = f"{GERBANG[self.sfg.gerbang]:g}".replace(".", ",")
            self._beri_tahu(QPointF(*gs.KENOP["edit"][:2]), f"Gate time {detik} detik")
        self.sfg_berubah()

    def mousePressEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if (kejadian.button() != Qt.LeftButton or self.mode_kenali or self.terkunci
                or self._probe_di(titik) is not None):
            super().mousePressEvent(kejadian)
            return
        nama = self.kenop_sfg_di(titik)
        if nama:
            x, y, _ = gs.KENOP[nama]
            self._gerak = 0.0
            self._seret = ("putar", nama, self._sudut_ke(titik, x, y), 0.0)
            return
        nama = self.tombol_sfg_di(titik)
        if nama:
            self._tekan_sfg = nama
            self.tekan_sfg(nama)
            return
        if self.meja.luar is not None:
            for kotak, tujuan, _ in gs.tombol_luar():
                if kotak.contains(titik):
                    self.sambung_luar(tujuan)
                    return
        for kotak, pasang in zip(gs.tombol_beban(), (False, True)) if self.ada_beban else ():
            if kotak.contains(titik):
                if self.meja.beban != pasang:
                    self.bunyi.emit("tempel")
                    self.meja.beban = pasang
                    self.sfg_berubah()
                return
        super().mousePressEvent(kejadian)

    def mouseMoveEvent(self, kejadian):
        titik = self._ke_gambar(kejadian)
        if self._seret and self._seret[0] == "putar":
            nama = self._seret[1]
            x, y, _ = gs.KENOP[nama]
            beda = self._putaran(titik, x, y)
            self._gerak += abs(beda)
            if nama == "edit":
                while abs(self._seret[3]) >= 15:
                    arah = 1 if self._seret[3] > 0 else -1
                    self._seret = (*self._seret[:3], self._seret[3] - arah * 15)
                    self.putar_edit(arah)
            elif self._gerak > 6:
                rentang = 2.0 if nama == "offset" else 1.0
                self.atur_kenop(nama, getattr(self.sfg, nama) + beda / 270 * rentang)
            return
        if not (self._seret or self._besar or self.mode_kenali or self.terkunci
                or self._probe_di(titik) is not None) and (
                self.kenop_sfg_di(titik) or self.tombol_sfg_di(titik)
                or self.meja.luar is not None and any(k.contains(titik)
                                                      for k, *_ in gs.tombol_luar())
                or self.ada_beban and any(k.contains(titik) for k in gs.tombol_beban())):
            self.setCursor(Qt.PointingHandCursor)
            return
        super().mouseMoveEvent(kejadian)

    def mouseReleaseEvent(self, kejadian):
        if self._seret and self._seret[0] == "putar":
            nama = self._seret[1]
            self._seret = None
            if nama in KECIL and self._gerak <= 6:      # diklik, bukan diputar
                self.tarik_kenop(nama)
            self._segarkan()
            return
        self._tekan_sfg = None
        super().mouseReleaseEvent(kejadian)

    def wheelEvent(self, kejadian):
        if not (self.terkunci or self.mode_kenali):
            nama = self.kenop_sfg_di(self._ke_gambar(kejadian))
            arah = 1 if kejadian.angleDelta().y() > 0 else -1
            if nama == "edit":
                self.putar_edit(arah)
                return
            if nama:
                langkah = 0.005 if nama == "ampl" else 0.01     # AMPL sekitar 0,1 V per klik roda
                self.atur_kenop(nama, round(getattr(self.sfg, nama) + langkah * arah, 4))
                return
        super().wheelEvent(kejadian)
