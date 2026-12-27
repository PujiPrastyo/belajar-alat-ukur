"""Kartu satu alat di beranda: gambarnya, kemajuannya, dan langkah berikutnya."""

from PyQt5.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from gaya import label

# Setiap alat punya warnanya sendiri: (tulisan, batang, latar gambar atas, latar gambar bawah).
WARNA = {
    False: {"multimeter": ("#b3261e", "#d8453b", "#fdeeec", "#f8d9d5"),
            "osiloskop": ("#855900", "#e2a51c", "#fef6e0", "#fbe6b0"),
            "pembangkit": ("#1b6e3c", "#2f9e55", "#e9f7ee", "#c9ebd6"),
            "catudaya": ("#5f3dc4", "#7c5ce0", "#f2edfd", "#ddd1f8"),
            "lab": ("#0a617a", "#1392b4", "#e5f5f9", "#c2e6f0")},
    True: {"multimeter": ("#ff9d94", "#e8685e", "#4a2b2c", "#33201f"),
           "osiloskop": ("#f5c95f", "#e2a51c", "#463a1c", "#302813"),
           "pembangkit": ("#7edca5", "#3fb56d", "#21422f", "#182e21"),
           "catudaya": ("#c3aef7", "#8f72ea", "#382f55", "#27213a"),
           "lab": ("#7fd3e8", "#2aa7c9", "#1d424e", "#152e37")},
}
JEJAK = {"multimeter": "#ff8d82", "osiloskop": "#ffd45c", "pembangkit": "#7df0a6",
         "catudaya": "#c3aef7", "lab": "#7fe3f7"}          # gelombang di ajakan utama
TINGGI_GAMBAR, SUDUT = 152, 16            # tinggi yang paling kecil, dan sudut kartunya
_BAGIAN = {"utuh": 0.94, "tegak": 0.74, "dekat": 1.7}      # lebar gambar terhadap kartunya


class Gambar(QWidget):
    """Bagian atas kartu. Alatnya terangkat sedikit saat kartunya disorot."""

    def __init__(self, tampil):
        """tampil: "utuh", "tegak" (dipotong di bawah), atau "dekat" (dipotong di kanan)."""
        super().__init__()
        self.setMinimumHeight(TINGGI_GAMBAR)
        self.setMaximumHeight(300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.tampil, self.peta, self._naik = tampil, None, 0.0
        self.warna = ("#ffffff", "#ffffff")
        self._gerak = QVariantAnimation(self, duration=160,
                                        easingCurve=QEasingCurve(QEasingCurve.OutCubic))
        self._gerak.valueChanged.connect(self._bergeser)

    def atur(self, citra):
        self.peta = QPixmap.fromImage(citra)
        self.update()

    def _bergeser(self, x):
        self._naik = x
        self.update()

    def sorot(self, nyala, halus=True):
        self._gerak.stop()
        if not halus:
            self._bergeser(float(nyala))
            return
        self._gerak.setStartValue(self._naik)
        self._gerak.setEndValue(float(nyala))
        self._gerak.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        bentuk = QPainterPath()              # hanya sudut atasnya yang membulat
        bentuk.addRoundedRect(QRectF(0, 0, self.width(), self.height() + SUDUT), SUDUT, SUDUT)
        p.setClipPath(bentuk)
        latar = QLinearGradient(0, 0, 0, self.height())
        for letak, warna in enumerate(self.warna):
            latar.setColorAt(letak, QColor(warna))
        p.fillRect(self.rect(), latar)
        if self.peta is None:
            return
        rasio = self.peta.height() / self.peta.width()
        lebar = self.width() * _BAGIAN[self.tampil] * (1 + 0.035 * self._naik)
        if self.tampil == "utuh":
            lebar = min(lebar, (self.height() - 16) / rasio)
        x = 14 if self.tampil == "dekat" else (self.width() - lebar) / 2 + 2
        y = 14 if self.tampil == "tegak" else (self.height() - lebar * rasio) / 2 + 2
        p.drawPixmap(QRectF(QPointF(x, y - 5 * self._naik), QPointF(
            x + lebar, y - 5 * self._naik + lebar * rasio)), self.peta, QRectF(self.peta.rect()))


class Batang(QWidget):
    """Kemajuan: satu garis tipis dengan ujung membulat."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(6)
        self.nilai, self.warna, self.alur = 0.0, "#000000", "#e4eaee"

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for bagian, warna in ((1.0, self.alur), (self.nilai, self.warna)):
            if bagian > 0:
                p.setBrush(QColor(warna))
                p.drawRoundedRect(QRectF(0, 0, max(self.width() * bagian, 6), 6), 3, 3)


class KartuAlat(QFrame):
    buka, harian = pyqtSignal(), pyqtSignal()

    def __init__(self, kunci, judul, uraian):
        super().__init__(objectName="kartu")
        self.kunci, self.halus = kunci, True
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)      # semua sama lebar
        self.setMinimumWidth(196)
        self.setMaximumHeight(540)
        luar = QVBoxLayout(self)
        luar.setContentsMargins(1, 1, 1, 16)
        luar.setSpacing(0)
        self.gambar = Gambar({"multimeter": "tegak", "lab": "dekat"}.get(kunci, "utuh"))
        luar.addWidget(self.gambar, 3)
        isi = QVBoxLayout()
        isi.setContentsMargins(16, 12, 16, 0)
        isi.setSpacing(3)
        luar.addLayout(isi, 2)
        isi.addWidget(label(judul, "namaalat"))
        isi.addWidget(label(uraian, "redup"))
        isi.addSpacing(8)
        self.angka, self.batang = label(), Batang()
        isi.addWidget(self.angka)
        isi.addSpacing(3)
        isi.addWidget(self.batang)
        isi.addSpacing(9)
        self.berikut = label()
        self.berikut.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.berikut.setMinimumHeight(40)    # dua baris, supaya isi semua kartu sejajar
        isi.addWidget(self.berikut)
        isi.addSpacing(12)
        isi.addStretch()
        baris = QHBoxLayout()
        baris.setSpacing(6)
        self.tombol = QPushButton("Lanjutkan", objectName="lanjut")
        self.tombol_harian = QPushButton("Harian", objectName="kecil")
        for t, sinyal in ((self.tombol, self.buka), (self.tombol_harian, self.harian)):
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, sinyal=sinyal: sinyal.emit())
            baris.addWidget(t, 1)
        isi.addLayout(baris)

    def isi(self, r):
        self.angka.setText(f"{r['lulus']} dari {r['semua']} {r['apa']}")
        self.batang.nilai = r["lulus"] / r["semua"]
        self.batang.update()
        self.berikut.setText(f"Berikutnya: <b>{r['berikut']}</b>" if r["berikut"]
                             else f"Semua {r['apa']}.")
        self.tombol.setText("Buka" if not r["berikut"] else "Lanjutkan" if r["lulus"] else "Mulai")
        self.tombol_harian.setVisible(r["harian"] is not None)
        self.tombol_harian.setText("Harian  ✓" if r["harian"] else "Harian")
        ulang = f" {r['ulang']} soal ulangan menunggu." if r["ulang"] else ""
        self.tombol_harian.setToolTip(
            ("Latihan harian sudah selesai." if r["harian"] else "Latihan harian, sekitar 5 menit.")
            + ulang + (f" Berturut-turut {r['runtun']} hari." if r["runtun"] else ""))

    def atur_gaya(self, gelap):
        tulisan, batang, atas, bawah = WARNA[gelap][self.kunci]
        self.gambar.warna, self.batang.warna = (atas, bawah), batang
        self.batang.alur = "#3f4a53" if gelap else "#e4eaee"
        self.setStyleSheet(
            f"#kartu:hover {{ border: 1px solid {batang}; }}"
            f"#lanjut {{ background: {atas}; color: {tulisan}; border: 1px solid {atas}; }}"
            f"#lanjut:hover {{ background: {bawah}; border-color: {batang}; }}"
            f"#lanjut:focus {{ border-color: {batang}; }}")
        self.gambar.update()
        self.batang.update()

    # --- Seluruh kartunya bisa diklik ------------------------------------

    def enterEvent(self, _):
        self.gambar.sorot(True, self.halus)

    def leaveEvent(self, _):
        self.gambar.sorot(False, self.halus)

    def mouseReleaseEvent(self, kejadian):
        if kejadian.button() == Qt.LeftButton and self.rect().contains(kejadian.pos()):
            self.buka.emit()
