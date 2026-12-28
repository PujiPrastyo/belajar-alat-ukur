"""Kartu satu alat di beranda: gambarnya, kemajuannya, dan langkah berikutnya."""

from PyQt5.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from gaya import label

# Setiap alat punya warnanya sendiri: (tulisan, batang, latar gambar atas, latar gambar bawah).
WARNA = {
    False: {"multimeter": ("#b3261e", "#d8453b", "#fdeeec", "#f8d9d5"),
            "digital": ("#8a4300", "#ef8a2b", "#fff0e2", "#fcd9b8"),
            "lcr": ("#99154f", "#d63384", "#fdebf3", "#f9cfe1"),
            "osiloskop": ("#855900", "#e2a51c", "#fef6e0", "#fbe6b0"),
            "logika": ("#1a4fa3", "#3b7ddd", "#e8f0fd", "#c9dcf9"),
            "pembangkit": ("#1b6e3c", "#2f9e55", "#e9f7ee", "#c9ebd6"),
            "catudaya": ("#5f3dc4", "#7c5ce0", "#f2edfd", "#ddd1f8"),
            "lab": ("#0a617a", "#1392b4", "#e5f5f9", "#c2e6f0")},
    True: {"multimeter": ("#ff9d94", "#e8685e", "#4a2b2c", "#33201f"),
           "digital": ("#ffb67a", "#ef8a2b", "#4b3220", "#332216"),
           "lcr": ("#ff9dc8", "#e5589a", "#4a2438", "#331b28"),
           "osiloskop": ("#f5c95f", "#e2a51c", "#463a1c", "#302813"),
           "logika": ("#9cc3ff", "#4d8fe8", "#22375a", "#1a2940"),
           "pembangkit": ("#7edca5", "#3fb56d", "#21422f", "#182e21"),
           "catudaya": ("#c3aef7", "#8f72ea", "#382f55", "#27213a"),
           "lab": ("#7fd3e8", "#2aa7c9", "#1d424e", "#152e37")},
}
JEJAK = {"multimeter": "#ff8d82", "digital": "#ffb067", "osiloskop": "#ffd45c",
         "lcr": "#ff9dc8", "logika": "#8fbcff",
         "pembangkit": "#7df0a6", "catudaya": "#c3aef7",
         "lab": "#7fe3f7"}                 # gelombang di ajakan utama
SUDUT, LEBAR_GAMBAR, LEBAR_RINGKAS = 16, 146, 106
# Lebar gambar terhadap tempatnya. Alat yang tinggi dipotong di bawah, yang lebar di kanan.
_BAGIAN = {"tegak": 0.8, "dekat": 1.75}


class Gambar(QWidget):
    """Sisi kiri kartu. Alatnya terangkat sedikit saat kartunya disorot."""

    def __init__(self, tampil):
        """tampil: kunci di _BAGIAN."""
        super().__init__()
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
        bentuk = QPainterPath()              # hanya sudut kirinya yang membulat
        bentuk.addRoundedRect(QRectF(0, 0, self.width() + SUDUT, self.height()), SUDUT, SUDUT)
        p.setClipPath(bentuk)
        latar = QLinearGradient(0, 0, 0, self.height())
        for letak, warna in enumerate(self.warna):
            latar.setColorAt(letak, QColor(warna))
        p.fillRect(self.rect(), latar)
        if self.peta is None:
            return
        rasio = self.peta.height() / self.peta.width()
        lebar = self.width() * _BAGIAN[self.tampil] * (1 + 0.035 * self._naik)
        x = 12 if self.tampil == "dekat" else (self.width() - lebar) / 2 + 2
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

    def __init__(self, kunci, judul, uraian, ringkas=False):
        """ringkas: untuk empat kartu sebaris, dengan gambar dan tulisan yang lebih kecil."""
        super().__init__(objectName="kartu")
        self.ringkas = ringkas
        self.kunci, self.halus = kunci, True
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)      # semua sama lebar
        self.setMinimumWidth(230 if ringkas else 262)
        self.setMaximumHeight(300)
        luar = QHBoxLayout(self)
        luar.setContentsMargins(1, 1, 1, 1)
        luar.setSpacing(0)
        self.gambar = Gambar("tegak" if kunci in ("multimeter", "digital", "lcr") else "dekat")
        self.gambar.setFixedWidth(LEBAR_RINGKAS if ringkas else LEBAR_GAMBAR)
        luar.addWidget(self.gambar)
        isi = QVBoxLayout()
        isi.setContentsMargins(*((12, 12, 11, 12) if ringkas else (14, 12, 14, 13)))
        isi.setSpacing(2)
        luar.addLayout(isi, 1)
        isi.addWidget(label(judul, "namaringkas" if ringkas else "namaalat"))
        isi.addWidget(label(uraian, "redup"))
        isi.addStretch(1)
        self.angka, self.batang = label(), Batang()
        isi.addWidget(self.angka)
        isi.addSpacing(3)
        isi.addWidget(self.batang)
        isi.addSpacing(6)
        self.berikut = label()
        self.berikut.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.berikut.setMinimumHeight(38)    # dua baris, supaya isi semua kartu sejajar
        isi.addWidget(self.berikut)
        isi.addSpacing(4)
        isi.addStretch(1)
        baris = QHBoxLayout()
        baris.setSpacing(6)
        if ringkas:
            self.setProperty("ringkas", True)
        self.tombol = QPushButton("Lanjutkan", objectName="lanjut")
        self.tombol_harian = QPushButton("Harian", objectName="kecil")
        for t, sinyal in ((self.tombol, self.buka), (self.tombol_harian, self.harian)):
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(lambda _, sinyal=sinyal: sinyal.emit())
            baris.addWidget(t, 1)
        isi.addLayout(baris)

    def isi(self, r):
        apa = r["apa"].replace("pelajaran ", "") if self.ringkas else r["apa"]
        self.angka.setText(f"{r['lulus']} dari {r['semua']} {apa}")
        self.batang.nilai = r["lulus"] / r["semua"]
        self.batang.update()
        berikut = r["berikut"] or (f"Kasus {r['kasus']}" if r.get("kasus") else "")
        self.berikut.setText(f"Berikutnya: <b>{berikut}</b>" if berikut
                             else f"Semua {r['apa']}.")
        lanjut = "Lanjut" if self.ringkas else "Lanjutkan"
        self.tombol.setText("Buka" if not berikut else lanjut if r["lulus"] else "Mulai")
        if r["harian"] is None:              # meja lab: kasus, bukan latihan harian
            self.tombol_harian.setText("Kasus" if r["kasus"] else "Kasus  ✓")
            self.tombol_harian.setToolTip("Cari satu komponen yang rusak. {} dari {} rangkaian "
                                          "sudah pernah ditemukan.".format(*r["kasus_selesai"]))
            return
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
