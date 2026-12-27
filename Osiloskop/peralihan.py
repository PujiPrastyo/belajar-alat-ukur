"""Peralihan halus: tampilan yang lama memudar di atas yang baru."""

from PyQt5.QtCore import QEasingCurve, QPoint, QRect, Qt, QVariantAnimation
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QWidget

LAMA = 170                         # milidetik
aktif = True
awal = None                        # diisi aplikasi gabungan, yang menyimpan pilihannya sendiri


class Lapisan(QWidget):
    def __init__(self, wadah, gambar):
        super().__init__(wadah)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(wadah.rect())
        self.gambar, self.pekat = gambar, 1.0
        self.gerak = QVariantAnimation(self, startValue=1.0, endValue=0.0, duration=LAMA,
                                       easingCurve=QEasingCurve(QEasingCurve.OutQuad))
        self.gerak.valueChanged.connect(self._memudar)
        self.gerak.finished.connect(self.buang)
        self.show()
        self.raise_()
        self.gerak.start()

    def _memudar(self, nilai):
        self.pekat = nilai
        self.update()

    def buang(self):
        self.gerak.stop()
        self.hide()
        self.deleteLater()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setOpacity(self.pekat)
        p.drawPixmap(0, 0, self.gambar)


def pudarkan(wadah, ganti):
    """Menjalankan ganti(), lalu memudarkan tampilan wadah yang lama."""
    if not aktif or not wadah.isVisible():
        ganti()
        return
    for lama in wadah.findChildren(Lapisan, options=Qt.FindDirectChildrenOnly):
        lama.buang()
    # Dipotret dari jendelanya: wadah yang tembus pandang akan mendapat latar abu-abu.
    jendela = wadah.window()
    gambar = jendela.grab(QRect(wadah.mapTo(jendela, QPoint(0, 0)), wadah.size()))
    ganti()
    Lapisan(wadah, gambar)
