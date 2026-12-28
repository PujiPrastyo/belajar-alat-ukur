"""Bagian atas beranda: satu alat besar, ajakan melanjutkannya, dan busur skala kemajuannya."""

from PyQt5.QtCore import QEasingCurve, QEvent, QPointF, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import (QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPen, QPixmap,
                         QRadialGradient, QRegion)
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QPushButton, QToolTip, QVBoxLayout, QWidget

from busur import SAPUAN, Busur

# Warna setiap alat: (tulisan, garis skala dan cahaya).
WARNA = {
    False: {"multimeter": ("#b3261e", "#d8453b"), "digital": ("#8f4400", "#e07b1c"),
            "lcr": ("#7a5200", "#d99a00"), "osiloskop": ("#0a6472", "#1192a6"),
            "logika": ("#1a4fa3", "#3b7ddd"), "pembangkit": ("#1b6e3c", "#2f9e55"),
            "catudaya": ("#5f3dc4", "#7c5ce0"), "lab": ("#99154f", "#d63384")},
    True: {"multimeter": ("#ff9d94", "#ff7466"), "digital": ("#ffb67a", "#f8913a"),
           "lcr": ("#ffd666", "#f3b91f"), "osiloskop": ("#7fdbe8", "#33b5c9"),
           "logika": ("#9cc3ff", "#5b9bf3"), "pembangkit": ("#7edca5", "#45c178"),
           "catudaya": ("#c3aef7", "#9a7df2"), "lab": ("#ff9dc8", "#ea62a4")},
}
# (latar atas, latar bawah, tulisan, redup, garis yang belum lulus, tombol utama, tulisannya)
LATAR = {False: ("#ffffff", "#d9e5ea", "#13232a", "#51656f", QColor(19, 35, 42, 44), "#13232a",
                 "#ffffff"),
         True: ("#23323a", "#121a1f", "#f3f6f8", "#a9b6be", QColor(255, 255, 255, 46), "#ffffff",
                "#13232a")}
GAYA = """
QLabel {{ background: transparent; color: {tinta}; font-family: "Segoe UI"; font-size: 14px; }}
#salam {{ color: {redup}; }}
#rinci {{ color: {redup}; font-size: 16px; }}
#alat {{ color: {warna}; font-size: 16px; font-weight: bold; }}
#ajakan, #runtun {{ font-family: "Bahnschrift SemiBold", "Segoe UI Semibold"; }}
#runtun {{ font-size: 17px; }}
QPushButton {{ font-family: "Segoe UI"; font-size: 15px; font-weight: bold; border-radius: 10px;
               padding: 10px 20px; }}
#utama {{ background: {tombol}; color: {balik}; border: 1px solid {tombol}; }}
#utama:hover {{ background: {warna}; border-color: {warna}; }}
#kedua {{ background: transparent; color: {tinta}; border: 1px solid {garis}; }}
#kedua:hover, #kecil:hover {{ border-color: {tinta}; }}
#kecil {{ background: transparent; color: {tinta}; border: 1px solid {garis}; font-size: 14px;
          font-weight: normal; border-radius: 8px; padding: 6px 14px; }}
QPushButton:focus {{ border: 2px solid {warna}; }}
"""
UKURAN_JUDUL = (46, 40, 34, 29, 25)
KIRI, ATAS = 44, 34


def muat(judul, lebar, kali=1.0):
    """(ukuran huruf, lebar) judulnya: tiga baris paling banyak, dan panjang barisnya seimbang."""
    for px in (round(x * kali) for x in UKURAN_JUDUL):
        huruf = QFont("Bahnschrift SemiBold")
        huruf.setPixelSize(px)
        m = QFontMetrics(huruf)

        def kotak(batas, m=m):
            return m.boundingRect(0, 0, batas, 9999, Qt.TextWordWrap, judul)

        penuh = kotak(lebar)
        if penuh.height() <= 3 * m.lineSpacing() and penuh.width() <= lebar:
            break
    sempit = lebar
    while sempit > 120:                      # sesempit mungkin tanpa menambah baris
        coba = kotak(sempit - 8)
        if coba.height() > penuh.height() or coba.width() > sempit - 8:
            break
        sempit -= 8
    return px, min(sempit + 6, lebar)


class Panggung(QWidget):
    buka = pyqtSignal(str)               # halaman alatnya, atau "" untuk melanjutkan
    pelajaran = pyqtSignal(int)          # nomor garis skala yang diklik

    def __init__(self, sudut):
        """sudut: widget di kanan atas. Hanya yang sedang tampil yang ditata."""
        super().__init__(mouseTracking=True)
        self.setMinimumHeight(340)
        self.isi, self.ajakan, self.kunci = [], None, "multimeter"
        self.gelap, self.citra, self._peta, self._latar = False, {}, None, None
        self.berayun, self.halus, self._dari, self._ke = True, True, 0.0, 0.0
        self._ayun = self._gerak(1100, QEasingCurve.OutBack)
        self._ayun.valueChanged.connect(self._mengayun)
        self._masuk = self._gerak(260, QEasingCurve.OutCubic)
        self._masuk.valueChanged.connect(lambda _: self.update())
        self.salam = QLabel(self, objectName="salam")
        self.kolom = QWidget(self)
        kolom = QVBoxLayout(self.kolom)
        kolom.setContentsMargins(0, 0, 0, 0)
        kolom.setSpacing(6)
        self.alat, self.judul = QLabel(objectName="alat"), QLabel(objectName="ajakan", wordWrap=True)
        self.rinci = QLabel(objectName="rinci", wordWrap=True)
        self.utama, self.kedua = QPushButton(objectName="utama"), QPushButton(objectName="kedua")
        for w in (self.alat, self.judul, self.rinci):
            kolom.addWidget(w)
        baris = QHBoxLayout()
        baris.setContentsMargins(0, 16, 0, 0)
        baris.setSpacing(12)
        for t, saat in ((self.utama, lambda: self.buka.emit(self.ajakan.halaman)),
                        (self.kedua, lambda: self.buka.emit(self.halaman_kedua))):
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, saat=saat: saat())
            baris.addWidget(t)
        baris.addStretch()
        kolom.addLayout(baris)
        self.halaman_kedua, self.sudut = "harian", sudut
        for w in sudut:
            w.setParent(self)

    def _gerak(self, lama, lengkung):
        g = QVariantAnimation(self, duration=lama, easingCurve=QEasingCurve(lengkung))
        g.setStartValue(0.0)
        g.setEndValue(1.0)
        return g

    # --- Isi -------------------------------------------------------------

    def atur(self, kunci, nama, tipe, ajakan, r):
        """r: ringkasan alatnya, lihat Alat.ringkas."""
        ganti = kunci != self.kunci
        lama = self.jarum if self.isi else 0.0
        self.kunci, self.ajakan, self.isi = kunci, ajakan, r["isi"]
        self.alat.setText(f"{nama}  ·  {tipe}")
        self.judul.setText(ajakan.judul)
        self.rinci.setText(f"{ajakan.uraian.rstrip('.')}. {r['ulang']} soal ulangan menunggu."
                           if r["ulang"] else ajakan.uraian)
        self.utama.setText(ajakan.tombol)
        self._atur_kedua(r)
        belum = next((i for i, x in enumerate(self.isi) if not x[1]), len(self.isi) - 1)
        self._dari, self._ke = lama, belum / max(len(self.isi) - 1, 1)
        self._latar = self._peta = None
        self._warnai()
        self._tata()
        if self.isVisible():
            self._mulai_ayun()
            if ganti and self.halus:
                self._masuk.start()
        self.update()

    def _atur_kedua(self, r):
        """Latihan harian, atau kasus untuk Meja lab."""
        lab = r["harian"] is None
        self.halaman_kedua = "kasus" if lab else "harian"
        self.kedua.setVisible(self.ajakan.halaman != self.halaman_kedua)
        if lab:
            self.kedua.setText("Cari kerusakan" if r["kasus"] else "Cari kerusakan  ✓")
            self.kedua.setToolTip("Cari satu komponen yang rusak. {} dari {} rangkaian sudah pernah "
                                  "ditemukan.".format(*r["kasus_selesai"]))
            return
        self.kedua.setText("Latihan harian  ✓" if r["harian"] else "Latihan harian")
        self.kedua.setToolTip(
            ("Latihan harian sudah selesai." if r["harian"] else "Latihan harian, sekitar 5 menit.")
            + (f" Berturut-turut {r['runtun']} hari." if r["runtun"] else ""))

    def atur_gambar(self, kunci, citra):
        self.citra[kunci] = citra
        if kunci == self.kunci:
            self._peta = None
            self.update()

    def atur_gaya(self, gelap):
        self.gelap = gelap
        self._warnai()

    def _warnai(self):
        _, _, tinta, redup, garis, tombol, balik = LATAR[self.gelap]
        self.setStyleSheet(GAYA.format(
            tinta=tinta, redup=redup, warna=WARNA[self.gelap][self.kunci][0], tombol=tombol,
            balik=balik, garis=f"rgba({garis.red()}, {garis.green()}, {garis.blue()}, 110)"))
        self._latar = None
        self.update()

    # --- Tata letak ------------------------------------------------------

    @property
    def busur(self):
        return Busur(self.width(), self.height(), len(self.isi))

    def resizeEvent(self, kejadian):
        super().resizeEvent(kejadian)
        self._latar = self._peta = None
        self._tata()

    def _tata(self):
        lebar = max(int(self.busur.kiri - KIRI - 12), 250)
        self.salam.adjustSize()
        self.salam.move(KIRI, ATAS)
        u = self.busur.u                     # judulnya baru mengecil di jendela yang pendek
        px, lebar_judul = muat(self.judul.text(), lebar, u if u < 0.85 else min(max(u, 1.0), 1.4))
        self.judul.setStyleSheet(f"font-size: {px}px;")
        self.judul.setFixedWidth(lebar_judul)
        self.kolom.setFixedWidth(max(lebar, self.kolom.layout().minimumSize().width()))
        self.kolom.layout().activate()
        tinggi = self.kolom.layout().totalHeightForWidth(self.kolom.width())
        self.kolom.setGeometry(KIRI, max(int(self.height() * 0.53 - tinggi / 2), 64),
                               self.kolom.width(), tinggi)
        for w in self.sudut:
            w.adjustSize()
            w.move(self.width() - w.width() - 28, ATAS - 8)

    def event(self, kejadian):
        if kejadian.type() == QEvent.LayoutRequest:      # tulisan atau hurufnya berubah
            self._tata()
        return super().event(kejadian)

    # --- Jarum -----------------------------------------------------------

    @property
    def jarum(self):
        """Letak jarumnya sekarang, 0 sampai 1 sepanjang busur."""
        maju = self._ayun.currentValue() if self._ayun.state() == self._ayun.Running else 1.0
        return self._dari + (self._ke - self._dari) * (1.0 if maju is None else maju)

    def _mulai_ayun(self):
        self._ayun.stop()
        if self.berayun:
            self._ayun.start()

    def _mengayun(self, _):
        self.update()

    def atur_gerak(self, berayun, halus):
        self.berayun, self.halus = berayun, halus
        if not berayun:
            self._ayun.stop()
        if not halus:
            self._masuk.stop()
        self.update()

    def showEvent(self, kejadian):
        super().showEvent(kejadian)
        self._dari = 0.0
        self._mulai_ayun()

    def hideEvent(self, kejadian):
        super().hideEvent(kejadian)
        self._ayun.stop()
        self._masuk.stop()

    # --- Mouse -----------------------------------------------------------

    def _kotak_alat(self):
        citra = self.citra.get(self.kunci)
        return None if citra is None else QRectF(
            *self.busur.kotak_alat(citra.height() / citra.width()))

    def _di(self, letak):
        """"alat", nomor pelajaran, atau None."""
        kotak = self._kotak_alat()
        if kotak is not None and kotak.contains(QPointF(letak)):
            return "alat"
        nomor = self.busur.di(letak.x(), letak.y())
        return nomor if nomor is not None and nomor < len(self.isi) else None

    def mouseMoveEvent(self, kejadian):
        i = self._di(kejadian.pos())
        bisa = i == "alat" or i is not None and self.isi[i][2]
        self.setCursor(Qt.PointingHandCursor if bisa else Qt.ArrowCursor)
        if i is None or i == "alat":
            QToolTip.hideText()
            return
        judul, lulus, boleh = self.isi[i]
        arti = "lulus" if lulus else "bisa dibuka" if boleh else "terkunci"
        QToolTip.showText(kejadian.globalPos(), f"{i + 1}. {judul} ({arti})", self)

    def mouseReleaseEvent(self, kejadian):
        i = self._di(kejadian.pos())
        if kejadian.button() != Qt.LeftButton or i is None:
            return
        if i == "alat":
            self.buka.emit("")
        elif self.isi[i][2]:
            self.pelajaran.emit(i)

    # --- Gambar ----------------------------------------------------------

    def _buat_latar(self):
        rasio, b = self.devicePixelRatioF(), self.busur
        atas, bawah, _, redup, mati, _, _ = LATAR[self.gelap]
        tulisan, warna = (QColor(x) for x in WARNA[self.gelap][self.kunci])
        peta = QPixmap(self.size() * rasio)
        peta.setDevicePixelRatio(rasio)
        p = QPainter(peta)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        dasar = QLinearGradient(0, 0, 0, self.height())
        dasar.setColorAt(0, QColor(atas))
        dasar.setColorAt(1, QColor(bawah))
        p.fillRect(self.rect(), dasar)
        cahaya, tepi = QColor(warna), QColor(warna)
        cahaya.setAlpha(70 if self.gelap else 44)
        tepi.setAlpha(0)
        sinar = QRadialGradient(QPointF(b.x, b.y - 340 * b.u), 560 * b.u)
        sinar.setColorAt(0, cahaya)
        sinar.setColorAt(1, tepi)
        p.fillRect(self.rect(), sinar)
        p.setPen(QPen(mati, 2 * b.u))
        kotak = QRectF(b.x - b.jari, b.y - b.jari, 2 * b.jari, 2 * b.jari)
        p.drawArc(kotak, round((90 - SAPUAN) * 16), round(2 * SAPUAN * 16))
        berikut = next((i for i, x in enumerate(self.isi) if not x[1]), None)
        huruf = QFont("Bahnschrift")
        huruf.setPixelSize(max(round(15 * b.u), 12))
        for i, (_, lulus, _) in enumerate(self.isi):
            p.setPen(QPen(warna if lulus or i == berikut else mati, (7 if lulus else 4) * b.u,
                          Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(*b.titik(i, 10)), QPointF(*b.titik(i, 40 if i % 4 == 0 else 28)))
            huruf.setBold(i == berikut)
            p.setFont(huruf)
            p.setPen(tulisan if i == berikut else QColor(redup))
            x, y = b.titik(i, 62)
            p.drawText(QRectF(x - 24, y - 14, 48, 28), Qt.AlignCenter, str(i + 1))
        p.end()
        return peta

    def paintEvent(self, _):
        if self._latar is None:
            self._latar = self._buat_latar()
        b, p = self.busur, QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.drawPixmap(0, 0, self._latar)
        letak, kotak, maju = self.jarum * (b.banyak - 1), self._kotak_alat(), 1.0
        p.save()
        if kotak is not None:                # tidak terlihat di celah gambar alatnya
            tepi = kotak.adjusted(34 * b.u, 34 * b.u, -34 * b.u, 0).toRect()
            p.setClipRegion(QRegion(self.rect()) - QRegion(tepi))
        p.setPen(QPen(QColor(WARNA[self.gelap][self.kunci][1]), 3 * b.u, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(*b.titik(letak, -345)), QPointF(*b.titik(letak, 24)))
        p.restore()
        if kotak is None:
            return
        if self._masuk.state() == self._masuk.Running:
            maju = self._masuk.currentValue() or 0.0
        if self._peta is None:
            rasio = self.devicePixelRatioF()
            self._peta = QPixmap.fromImage(self.citra[self.kunci].scaled(
                kotak.size().toSize() * rasio, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
            self._peta.setDevicePixelRatio(rasio)
        p.setOpacity(maju)
        p.drawPixmap(QPointF(round(kotak.x()), round(kotak.y() + 26 * (1 - maju))), self._peta)
