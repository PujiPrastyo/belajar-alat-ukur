"""Memperbesar meja dengan Ctrl + roda mouse, lalu menggesernya dengan tombol kanan mouse."""

from PyQt5.QtCore import QEvent, QObject, QPoint, QPointF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QPixmap, QRegion
from PyQt5.QtWidgets import QPushButton, QWidget

PALING_BESAR = 3.5
_GAYA = """QPushButton { background: rgba(20, 26, 31, 215); color: white; border: none;
border-radius: 8px; padding: 5px 11px; font-family: "Segoe UI"; font-size: 13px; }
QPushButton:hover { background: #1b6cc2; }"""


class Perbesaran(QObject):
    """Mengatur _skala dan _geser sebuah kanvas selebar lebar x tinggi satuan gambar."""
    klik_kanan = pyqtSignal(QPointF)     # tombol kanan diklik tanpa digeser, dalam satuan gambar

    def __init__(self, kanvas, lebar, tinggi):
        super().__init__(kanvas)
        self.kanvas, self.lebar, self.tinggi = kanvas, lebar, tinggi
        self.kali, self.pusat = 1.0, QPointF(lebar / 2, tinggi / 2)
        self._pegang = self._bergeser = None
        # Menggambar ulang semua lapisan terlalu lambat untuk tiap gerakan mouse. Selama
        # bergerak yang ditampilkan salinan gambarnya, lalu dipertajam begitu mouse berhenti.
        self._utuh = self._tajam = None      # (gambar, skala, geser): seluruh meja dan yang terakhir
        self._diam = QTimer(self, interval=110, singleShot=True)
        self._diam.timeout.connect(self._pertajam)
        self.tombol = QPushButton(kanvas)
        self.tombol.setStyleSheet(_GAYA)
        self.tombol.setCursor(Qt.PointingHandCursor)
        self.tombol.setToolTip("Kembali ke ukuran semula")
        self.tombol.clicked.connect(lambda _: self.semula())
        self.tombol.hide()
        kanvas.installEventFilter(self)

    @property
    def dasar(self):
        """Skala saat seluruh mejanya terlihat."""
        k = self.kanvas
        return min(k.width() / self.lebar, k.height() / self.tinggi) or 1.0

    def geser_dasar(self):
        k, s = self.kanvas, self.dasar
        return QPointF(round((k.width() - self.lebar * s) / 2),
                       round((k.height() - self.tinggi * s) / 2))

    def terapkan(self):
        """Menghitung skala dan letaknya, lalu menggambar ulang."""
        k, s = self.kanvas, self.dasar * self.kali
        if self.kali <= 1.0:
            k._geser = self.geser_dasar()
        else:
            self.pusat = QPointF(*(
                min(max(x, u / s / 2), batas - u / s / 2) if u / s < batas else batas / 2
                for x, u, batas in ((self.pusat.x(), k.width(), self.lebar),
                                    (self.pusat.y(), k.height(), self.tinggi))))
            k._geser = QPointF(round(k.width() / 2 - self.pusat.x() * s),
                               round(k.height() / 2 - self.pusat.y() * s))
        k._skala = s
        if self.kali <= 1.0 and not self.bergerak:
            self._utuh = None
        k.lapisan_baru()
        self.tombol.setText(f"{self.kali * 100:.0f}%   ✕")
        self.tombol.adjustSize()
        self.tombol.move(k.width() - self.tombol.width() - 14, 12)
        self.tombol.setVisible(self.kali > 1.0)

    def atur(self, kali, titik=None):
        """titik: letak di kanvas (piksel) yang tidak bergeser saat diperbesar."""
        k = self.kanvas
        kali = min(max(kali, 1.0), PALING_BESAR)
        kali = 1.0 if kali < 1.03 else kali
        titik = QPointF(k.width() / 2, k.height() / 2) if titik is None else QPointF(titik)
        tetap = (titik - k._geser) / k._skala
        self.kali = kali
        tengah = QPointF(k.width() / 2, k.height() / 2)
        self.pusat = tetap + (tengah - titik) / (self.dasar * kali)
        self.terapkan()

    def ke(self, kotak):
        """Memperbesar sampai kotak ini memenuhi kanvas."""
        k = self.kanvas
        if self.kali <= 1.0:
            self._utuh = self._salin()
        s = min(k.width() / kotak.width(), k.height() / kotak.height())
        self.kali = min(max(s / self.dasar, 1.0), PALING_BESAR)
        self.pusat = kotak.center()
        self.terapkan()

    # --- Pratinjau selama bergerak ---------------------------------------

    @property
    def bergerak(self):
        return self._diam.isActive()

    def _salin(self):
        k = self.kanvas
        gambar = QPixmap(k.size() * k.devicePixelRatioF())
        gambar.setDevicePixelRatio(k.devicePixelRatioF())
        k.render(gambar, QPoint(), QRegion(), QWidget.DrawWindowBackground)
        return gambar, k._skala, QPointF(k._geser)

    def _mulai(self):
        """Dipanggil sebelum tiap gerakan. Gambarnya hanya disalin pada gerakan pertama."""
        if not self.bergerak:
            self._tajam = self._salin()
            if self.kali <= 1.0:
                self._utuh = self._tajam
        self._diam.start()

    def _pertajam(self):
        self._tajam = None
        if self.kali <= 1.0:
            self._utuh = None
        self.kanvas.update()

    def lupa(self):
        """Warna mejanya berganti: salinannya tidak berlaku lagi."""
        self._diam.stop()
        self._utuh = self._tajam = None

    def _pratinjau(self):
        k = self.kanvas
        p = QPainter(k)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for salinan in (self._utuh, self._tajam):
            if salinan is None:
                continue
            gambar, skala, geser = salinan
            kali = k._skala / skala
            p.resetTransform()
            p.translate(k._geser - geser * kali)
            p.scale(kali, kali)
            p.drawPixmap(0, 0, gambar)

    def semula(self):
        self.lupa()
        self.kali = 1.0
        self.terapkan()

    def siapkan_dasar(self, p):
        """Menggambar seolah tidak diperbesar, untuk layar yang ditahan dengan mouse."""
        p.resetTransform()
        p.translate(self.geser_dasar())
        p.scale(self.dasar, self.dasar)

    def eventFilter(self, _, kejadian):
        jenis = kejadian.type()
        if jenis == QEvent.Paint:
            if self.bergerak:
                self._pratinjau()
            return self.bergerak
        if jenis == QEvent.Wheel and kejadian.modifiers() & Qt.ControlModifier:
            self._mulai()
            self.atur(self.kali * 1.15 ** (kejadian.angleDelta().y() / 120), kejadian.pos())
            return True
        if jenis == QEvent.MouseButtonPress and kejadian.button() == Qt.RightButton:
            self._pegang, self._bergeser = QPointF(kejadian.pos()), False
            return True
        if jenis == QEvent.MouseMove and self._pegang is not None:
            self._geser(QPointF(kejadian.pos()))
            return True
        if jenis == QEvent.MouseButtonRelease and kejadian.button() == Qt.RightButton and (
                self._pegang is not None):
            titik, diam = self._pegang, not self._bergeser
            self._pegang = None
            self.kanvas.unsetCursor()
            if diam:
                self.klik_kanan.emit((titik - self.kanvas._geser) / self.kanvas._skala)
            return True
        return False

    def _geser(self, titik):
        beda = titik - self._pegang
        if not self._bergeser and beda.manhattanLength() < 5:
            return
        self._bergeser = True
        if self.kali > 1.0:
            self.kanvas.setCursor(Qt.ClosedHandCursor)
            self._mulai()
            self.pusat -= beda / self.kanvas._skala
            self._pegang = titik
            self.terapkan()
