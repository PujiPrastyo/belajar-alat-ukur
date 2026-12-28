"""Deretan semua alat di bagian bawah beranda. Yang dipilih tampil besar di panggung."""

from PyQt5.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QAbstractButton, QButtonGroup, QHBoxLayout, QSizePolicy, QWidget

from panggung import WARNA

# (latar, tulisan, redup, ruas yang belum lulus, ruas yang lulus, latar saat disorot)
TEMA = {False: ("#ffffff", "#13232a", "#51656f", QColor(19, 35, 42, 40), "#4d626c", "#f0f5f7"),
        True: ("#0d1317", "#f3f6f8", "#a3b1b9", QColor(255, 255, 255, 44), "#aebbc3", "#19232a")}


class Ubin(QAbstractButton):
    """Satu alat: gambarnya utuh, namanya, dan satu ruas untuk setiap pelajaran."""
    buka = pyqtSignal()

    def __init__(self, kunci, nama):
        super().__init__(checkable=True, cursor=Qt.PointingHandCursor)
        self.kunci, self.nama, self.angka, self.isi_pelajaran = kunci, nama, "", []
        self.ulang = 0                       # soal ulangan yang jatuh tempo
        self.gelap, self.halus, self.citra, self._peta = False, True, None, None
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.setMinimumWidth(104)
        self.setFocusPolicy(Qt.TabFocus)     # bingkai fokus hanya untuk papan ketik
        self._naik = QVariantAnimation(self, duration=140,
                                       easingCurve=QEasingCurve(QEasingCurve.OutCubic))
        self._naik.valueChanged.connect(lambda _: self.update())

    def sizeHint(self):
        return QSize(156, 196)

    def isi(self, r):
        self.isi_pelajaran = [x[1] for x in r["isi"]]
        self.angka = f"{r['lulus']} dari {r['semua']}"
        self.ulang = r["ulang"]
        ulang = f"{self.ulang} soal ulangan menunggu." if self.ulang else ""
        self.setAccessibleName(f"{self.nama}, {self.angka} {r['apa']}. {ulang}".strip())
        berikut = f"Berikutnya: {r['berikut']}" if r["berikut"] else f"Semua {r['apa']}."
        self.setToolTip(f"{berikut}\n{ulang}" if ulang else berikut)
        self.update()

    def atur_gambar(self, citra):
        self.citra, self._peta = citra, None
        self.update()

    def resizeEvent(self, _):
        self._peta = None

    # --- Mouse -----------------------------------------------------------

    def _angkat(self, ke):
        self._naik.stop()
        self._naik.setStartValue(float(self._naik.currentValue() or 0.0) if self.halus else ke)
        self._naik.setEndValue(ke)
        self._naik.setDuration(140 if self.halus else 0)
        self._naik.start()

    def enterEvent(self, _):
        self._angkat(1.0)

    def leaveEvent(self, _):
        self._angkat(0.0)

    def mouseDoubleClickEvent(self, kejadian):
        if kejadian.button() == Qt.LeftButton:
            self.buka.emit()

    # --- Gambar ----------------------------------------------------------

    def paintEvent(self, _):
        _, tinta, redup, mati, penuh, sorot = TEMA[self.gelap]
        tulisan, warna = WARNA[self.gelap][self.kunci]
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        l, t, naik = self.width(), self.height(), float(self._naik.currentValue() or 0.0)
        kotak = QRectF(3, 9, l - 6, t - 18)
        if self.isChecked() or self.underMouse():
            latar = QColor(warna if self.isChecked() else sorot)
            latar.setAlpha((44 if self.gelap else 30) if self.isChecked() else 255)
            p.setPen(Qt.NoPen)
            p.setBrush(latar)
            p.drawRoundedRect(kotak, 12, 12)
        if self.hasFocus():
            p.setPen(QPen(QColor(warna), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(kotak.adjusted(1, 1, -1, -1), 11, 11)
        self._gambar_alat(p, QRectF(16, 18, l - 32, t - 98), naik)
        if self.ulang:                       # jumlahnya di pojok, seperti pemberitahuan
            isi = str(self.ulang) if self.ulang < 100 else "99+"
            lebar = 12 + 8 * len(isi)
            pil = QRectF(l - lebar - 10, 15, lebar, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(warna))
            p.drawRoundedRect(pil, 10, 10)
            self._tulis(p, pil, isi, 12, "#13232a" if self.gelap else "#ffffff", True)
        bawah = t - 60
        self._tulis(p, QRectF(4, bawah - 10, l - 8, 20), self.nama, 14, tinta, True)
        self._tulis(p, QRectF(4, bawah + 9, l - 8, 18), self.angka, 12,
                    tulisan if self.isChecked() else redup)
        n = max(len(self.isi_pelajaran), 1)
        ruas = (l - 44 - 2 * (n - 1)) / n
        p.setPen(Qt.NoPen)
        for i, lulus in enumerate(self.isi_pelajaran):
            p.setBrush(mati if not lulus else QColor(warna if self.isChecked() else penuh))
            p.drawRoundedRect(QRectF(22 + i * (ruas + 2), bawah + 32, ruas, 4), 2, 2)

    def _gambar_alat(self, p, ruang, naik):
        if self.citra is None:
            return
        if self._peta is None:
            rasio = self.devicePixelRatioF()
            self._peta = QPixmap.fromImage(self.citra.scaled(
                ruang.size().toSize() * rasio, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self._peta.setDevicePixelRatio(rasio)
        ukuran = self._peta.size() / self._peta.devicePixelRatioF()
        p.drawPixmap(round(ruang.center().x() - ukuran.width() / 2 + 1),
                     round(ruang.center().y() - ukuran.height() / 2 - 4 * naik), self._peta)

    @staticmethod
    def _tulis(p, kotak, isi, px, warna, tebal=False):
        huruf = QFont("Segoe UI")
        huruf.setPixelSize(px)
        huruf.setWeight(QFont.DemiBold if tebal else QFont.Normal)
        p.setFont(huruf)
        p.setPen(QColor(warna))
        p.drawText(kotak, Qt.AlignCenter, isi)


class Pita(QWidget):
    dipilih, buka = pyqtSignal(str), pyqtSignal(str)

    def __init__(self, alat):
        """alat: daftar (kunci, nama)"""
        super().__init__()
        self.gelap, self.ubin, self._grup = False, {}, QButtonGroup(self)
        baris = QHBoxLayout(self)
        baris.setContentsMargins(12, 0, 12, 0)
        baris.setSpacing(0)
        for kunci, nama in alat:
            self.ubin[kunci] = u = Ubin(kunci, nama)
            self._grup.addButton(u)
            u.toggled.connect(lambda nyala, k=kunci: nyala and self.dipilih.emit(k))
            u.buka.connect(lambda k=kunci: self.buka.emit(k))
            baris.addWidget(u, 1)

    def atur_gaya(self, gelap):
        self.gelap = gelap
        for u in self.ubin.values():
            u.gelap = gelap
        self.update()

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(TEMA[self.gelap][0]))
